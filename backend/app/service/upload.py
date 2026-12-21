"""图片上传安全存储：扩展名白名单 + UUID 重命名 + 大小限制。"""
import os
import uuid

from fastapi import HTTPException, UploadFile, status

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5MB


def save_upload_image(image: UploadFile, upload_dir: str) -> str | None:
    """保存上传图片到 upload_dir，返回公开 URL 路径（/uploads/<uuid><ext>）。

    - 扩展名不在白名单 → 400
    - 超过 5MB → 413
    - 未提供文件 → None（回退无图发布）
    """
    if image is None or image.filename in (None, ""):
        return None
    ext = os.path.splitext(image.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的图片格式 {ext}，仅支持 jpg/png/webp",
        )
    content = image.file.read()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="图片超过 5MB 限制",
        )
    os.makedirs(upload_dir, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(upload_dir, name), "wb") as f:
        f.write(content)
    return f"/uploads/{name}"
