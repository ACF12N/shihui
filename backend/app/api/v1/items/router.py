"""items 路由：双流发布（multipart）、筛选列表。"""
import logging
import os
from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from ....core.config import settings
from ....core.database import get_db
from ....core.security import get_current_user, require_role
from ....crud.item import create_item, distinct_categories, get_item, list_items
from ....models import Item, User
from ....schemas.item import ItemOut
from ....service.upload import save_upload_image

router = APIRouter(prefix="/items", tags=["items"])
logger = logging.getLogger(__name__)

VALID_TYPES = {"lost", "found"}


@router.post("", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def publish_item(
    type: str = Form(...),
    category: str = Form(""),
    brand: str = Form(""),
    color: str = Form(""),
    description: str = Form(""),
    location: str = Form(""),
    occurred_at: str = Form(...),
    image: UploadFile | None = File(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """双流发布：type=lost（我丢了）/ found（我捡到）。

    multipart 字段：type/category/brand/color/description/location/occurred_at/image(可选)。
    """
    if type not in VALID_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="type 仅支持 lost / found",
        )
    try:
        occurred_dt = datetime.fromisoformat(occurred_at)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"发生时间格式错误: {occurred_at}，需 ISO 格式如 2026-12-10T14:00",
        ) from exc

    upload_dir = os.path.abspath(settings.UPLOAD_DIR)
    image_path = save_upload_image(image, upload_dir)

    item = Item(
        user_id=user.id,
        type=type,
        category=category,
        brand=brand,
        color=color,
        description=description,
        image_path=image_path,
        location=location,
        occurred_at=occurred_dt,
        status=settings.ITEM_STATUS_PENDING,
    )
    created = create_item(db, user.id, item)
    # 阶段4.3：发布后立即与对侧流匹配，score>=0.75 双向推送（失败不阻塞发布）
    try:
        from ....service.matching import match_and_push

        match_and_push(db, created)
    except Exception as exc:  # pragma: no cover - 匹配属增强功能
        logger.warning("match after publish skipped: %s", exc)
    return created


@router.post("/detect")
def detect_preview(
    image: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    """拍照自动填表（阶段4.1）：YOLO+颜色直方图 → {category, color, conf}。

    识别失败/权重缺失 → 返回 null，前端回退手动填表，不报错。
    """
    import tempfile

    from ....service.detect import run_detect

    ext = os.path.splitext(image.filename or "")[1].lower()
    suffix = ext if ext in {".jpg", ".jpeg", ".png", ".webp"} else ".jpg"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(image.file.read())
        tmp_path = tmp.name
    try:
        return run_detect(tmp_path)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@router.get("", response_model=list[ItemOut])
def list_items_ep(
    type: str | None = None,
    category: str | None = None,
    location: str | None = None,
    q: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """列表筛选：type / category / 地点 / 关键词（阶段4 再叠加语义搜索）。"""
    return list_items(db, type=type, category=category, location=location, q=q, skip=skip, limit=limit)


@router.get("/search", response_model=list[ItemOut])
def search_items(
    q: str,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """智能搜索（阶段4.2 升级）：关键词命中优先，未命中走向量 Top-3。

    - 关键词命中（LIKE）→ 直接返回
    - 关键词未命中 → sentence-transformers 语义 Top-N（相似度分数见响应头 X-Search-Mode / 日志）
    - 模型不可用 → 降级纯关键词（结果可能为空）
    """
    if not q.strip():
        return []
    from ....service.semantic import smart_search

    items, mode, scores = smart_search(db, q.strip(), top_k=limit)
    logger.info("search q=%r mode=%s scores=%s", q, mode, scores)
    return items


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    """类别清单：库里出现过的全部类别（含用户自定义），按数量降序。

    供前端下拉动态化：自定义类别发布后自动进入选项池。
    """
    return {"categories": distinct_categories(db)}


@router.get("/{item_id}", response_model=ItemOut)
def get_item_ep(item_id: int, db: Session = Depends(get_db)):
    """物品详情。"""
    item = get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")
    return item


@router.post("/{item_id}/expire", response_model=ItemOut)
def expire_item(
    item_id: int,
    user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """超期入库（admin）：长期无人认领的 found 物品转入代收点库存。"""
    item = get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")
    if item.status not in (settings.ITEM_STATUS_PENDING, settings.ITEM_STATUS_CLAIMING):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"当前状态 {item.status} 不允许超期入库",
        )
    item.status = settings.ITEM_STATUS_EXPIRED
    db.commit()
    db.refresh(item)
    return item


@router.post("/{item_id}/donate", response_model=ItemOut)
def donate_item(
    item_id: int,
    user: User = Depends(require_role("admin", "collection_point")),
    db: Session = Depends(get_db),
):
    """已捐赠（admin/代收点）：超期入库物品转捐赠。"""
    item = get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")
    if item.status != settings.ITEM_STATUS_EXPIRED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"当前状态 {item.status} 不允许捐赠，需先超期入库",
        )
    item.status = settings.ITEM_STATUS_DONATED
    db.commit()
    db.refresh(item)
    return item
