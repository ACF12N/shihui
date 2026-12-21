"""claims 表：认领申请与三问特征问答快照（防冒领核心）。"""
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 被认领的物品（found 流）：删 item 时其 claims 跟随（外键级联）
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"), index=True
    )
    # 认领人
    claimant_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # 三问特征问答快照：[{question, reference, answer, correct}]（reference 仅服务端比对，不下发）
    qa_snapshot: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, default=list)
    # 凭证照片路径
    proof_image: Mapped[str | None] = mapped_column(String(255), default=None)
    # pending / rejected / pending_admin / granted
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    item = relationship("Item", back_populates="claims")
