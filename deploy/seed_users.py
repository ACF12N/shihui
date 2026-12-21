"""阶段1 种子脚本：插入 1 个学生 stu_a、1 个管理员 admin、1 个代收点 cp_1。

- 密码统一 Passw0rd!，仅存 bcrypt 哈希（合规：不落明文）。
- 幂等：已存在的账号跳过，可重复运行。
- 用法：
    python deploy/seed_users.py                 # 默认 SQLite ./shihui.db（backend 目录下）
    $env:DATABASE_URL='mysql+pymysql://user:pass@localhost:3306/shihui?charset=utf8mb4'
    python deploy/seed_users.py
"""
import hashlib
import os
import sys

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

from passlib.context import CryptContext  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
import app.models  # noqa: F401,E402  注册全部模型
from app.models import User  # noqa: E402

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

SEED_PASSWORD = "Passw0rd!"

SEED_USERS = [
    # (username, role, nickname, 虚构学号→取哈希)
    ("stu_a", "student", "同学甲", "20260001"),
    ("admin", "admin", "管理员", ""),
    ("cp_1", "collection_point", "代收点1号", ""),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for username, role, nickname, student_no in SEED_USERS:
            if db.query(User).filter(User.username == username).first():
                print(f"skip  {username} (已存在)")
                continue
            db.add(
                User(
                    username=username,
                    password_hash=pwd_ctx.hash(SEED_PASSWORD),
                    student_no_hash=hashlib.sha256(student_no.encode()).hexdigest() if student_no else "",
                    nickname=nickname,
                    role=role,
                )
            )
            print(f"insert {username} role={role}")
        db.commit()

        total = db.query(User).count()
        roles = {r: db.query(User).filter(User.role == r).count() for r in ("student", "admin", "collection_point")}
        print(f"users count={total}")
        print(f"roles: student={roles['student']} admin={roles['admin']} collection_point={roles['collection_point']}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
