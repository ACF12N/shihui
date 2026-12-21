"""全局配置：数据库连接、JWT 密钥、上传目录。

- 生产/演示用 MySQL：DATABASE_URL=mysql+pymysql://user:pass@host:3306/shihui?charset=utf8mb4
- 本地开发默认 SQLite（表结构与 MySQL 一致），走 DATABASE_URL 环境变量切换。
"""
import os


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./shihui.db",
    )
    SECRET_KEY: str = os.getenv("SECRET_KEY", "shihui-dev-secret-key-change-in-prod")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads")

    # 业务常量
    ITEM_STATUS_PENDING = "待认领"
    ITEM_STATUS_CLAIMING = "认领中"
    ITEM_STATUS_CLAIMED = "已认领"
    ITEM_STATUS_EXPIRED = "超期入库"
    ITEM_STATUS_DONATED = "已捐赠"
    ITEM_STATUSES = [
        ITEM_STATUS_PENDING,
        ITEM_STATUS_CLAIMING,
        ITEM_STATUS_CLAIMED,
        ITEM_STATUS_EXPIRED,
        ITEM_STATUS_DONATED,
    ]

    ROLE_STUDENT = "student"
    ROLE_ADMIN = "admin"
    ROLE_COLLECTION_POINT = "collection_point"
    ROLES = [ROLE_STUDENT, ROLE_ADMIN, ROLE_COLLECTION_POINT]


settings = Settings()
