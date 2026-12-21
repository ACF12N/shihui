"""admin 路由：平台统计（总数、找回率、按类别统计）+ 物品管理（列表/删除）。仅 admin 可访问。"""
import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ....core.config import settings
from ....core.database import get_db
from ....core.security import require_role
from ....models import Item, Match, User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
def stats(
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """平台统计：物品总数、找回率、按类别统计、认领与匹配概况。"""
    total_items = db.query(func.count(Item.id)).scalar() or 0
    lost_count = db.query(func.count(Item.id)).filter(Item.type == "lost").scalar() or 0
    found_count = db.query(func.count(Item.id)).filter(Item.type == "found").scalar() or 0
    claimed_count = (
        db.query(func.count(Item.id))
        .filter(Item.type == "found", Item.status == "已认领")
        .scalar()
        or 0
    )
    recovery_rate = round(claimed_count / found_count, 4) if found_count else 0.0

    category_rows = (
        db.query(Item.category, func.count(Item.id))
        .group_by(Item.category)
        .order_by(func.count(Item.id).desc())
        .all()
    )
    status_rows = (
        db.query(Item.status, func.count(Item.id)).group_by(Item.status).all()
    )

    return {
        "total_items": total_items,
        "lost_count": lost_count,
        "found_count": found_count,
        "claimed_count": claimed_count,
        "recovery_rate": recovery_rate,
        "category_stats": [
            {"category": c or "未分类", "count": n} for c, n in category_rows
        ],
        "status_stats": [{"status": s, "count": n} for s, n in status_rows],
        "user_count": db.query(func.count(User.id)).scalar() or 0,
        "match_count": db.query(func.count(Match.id)).scalar() or 0,
    }


@router.get("/items")
def admin_list_items(
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """物品管理列表（含发布者用户名），供后台删除使用。"""
    rows = (
        db.query(Item, User.username)
        .join(User, User.id == Item.user_id)
        .order_by(Item.id.desc())
        .all()
    )
    return [
        {
            "id": it.id,
            "type": it.type,
            "category": it.category,
            "color": it.color,
            "location": it.location,
            "status": it.status,
            "image_path": it.image_path,
            "occurred_at": it.occurred_at.isoformat() if it.occurred_at else None,
            "created_at": it.created_at.isoformat() if it.created_at else None,
            "owner_username": username,
        }
        for it, username in rows
    ]


@router.delete("/items/{item_id}")
def admin_delete_item(
    item_id: int,
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """删除物品（仅 admin）：

    - 显式清理引用该物品的 matches（不依赖 SQLite PRAGMA 外键开关）
    - claims 由 ORM 级联（cascade="all, delete-orphan"）自动删除
    - 同步删除 uploads 目录下的物理图片文件（若存在）
    - 历史推送消息保留（作为通知记录，不回溯删除）
    """
    item = db.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"物品 #{item_id} 不存在")

    db.query(Match).filter(
        or_(Match.item_id_lost == item_id, Match.item_id_found == item_id)
    ).delete(synchronize_session=False)

    image_path = item.image_path
    db.delete(item)  # claims 随 ORM 级联删除
    db.commit()

    if image_path:
        filename = os.path.basename(image_path)  # 防路径穿越：仅取文件名
        target = os.path.join(os.path.abspath(settings.UPLOAD_DIR), filename)
        try:
            if os.path.exists(target):
                os.remove(target)
        except OSError:
            pass  # 文件清理失败不阻塞删除主流程

    return {"deleted": item_id}
