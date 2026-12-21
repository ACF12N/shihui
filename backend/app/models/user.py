"""users 表：自建账号体系（合规：不存明文学号，仅存学号哈希）。"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 登录账号（演示环境一律使用虚构账号，如 stu_a / 20260001）
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    # 密码哈希（passlib bcrypt）
    password_hash: Mapped[str] = mapped_column(String(255))
    # 学号哈希（SHA-256；合规红线：不落明文学号）
    student_no_hash: Mapped[str] = mapped_column(String(64), default="")
    nickname: Mapped[str] = mapped_column(String(64), default="")
    # student / admin / collection_point
    role: Mapped[str] = mapped_column(String(20), default="student", index=True)
    # 信用分：默认 100，冒领/违规扣分
    credit_score: Mapped[int] = mapped_column(Integer, default=100)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
