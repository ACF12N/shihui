"""users 表 CRUD。"""
from sqlalchemy.orm import Session

from ..models import User
from ..schemas.user import UserCreate
from ..core.security import hash_password
import hashlib


def get_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()


def create_user(db: Session, data: UserCreate, role: str = "student") -> User:
    """注册新用户；学生自注册角色固定 student，管理员/代收点由种子或管理端创建。

    合规：登录名即虚构学号位；学号哈希以 SHA-256 落库，不存明文。
    """
    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        student_no_hash=hashlib.sha256(data.username.encode()).hexdigest(),
        nickname=data.nickname or data.username,
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
