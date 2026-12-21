"""items 表：失物/拾物双流发布。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 发布人（users.id），用户注销时禁止残留孤儿数据
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # lost / found 双流
    type: Mapped[str] = mapped_column(String(10), index=True)
    category: Mapped[str] = mapped_column(String(50), default="")   # 类别：双肩包/雨伞/校园卡...
    brand: Mapped[str] = mapped_column(String(50), default="")      # 品牌
    color: Mapped[str] = mapped_column(String(20), default="")      # 主色
    description: Mapped[str] = mapped_column(Text, default="")      # 描述
    image_path: Mapped[str | None] = mapped_column(String(255), default=None)  # 图片路径
    location: Mapped[str] = mapped_column(String(100), default="")  # 地点
    occurred_at: Mapped[datetime] = mapped_column(DateTime)          # 发生时间
    # 待认领 / 认领中 / 已认领 / 超期入库 / 已捐赠
    status: Mapped[str] = mapped_column(String(20), default="待认领", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    claims = relationship(
        "Claim", back_populates="item", cascade="all, delete-orphan", passive_deletes=True
    )
