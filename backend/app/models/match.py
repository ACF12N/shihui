"""matches 表：五维匹配结果（score >= 0.75 触发双向推送）。"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    item_id_lost: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"), index=True
    )
    item_id_found: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"), index=True
    )
    # 五维加权得分
    score: Mapped[float] = mapped_column(Numeric(6, 4))
    # 算法版本（打分公式变更时升版）
    algo_version: Mapped[str] = mapped_column(String(20), default="v1")
    # 是否已推送
    pushed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
