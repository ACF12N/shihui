"""拾回 · 校园失物智能协寻平台 FastAPI 入口。

- 挂载 /api/v1 全部路由
- 启动时按 ORM 元数据自动建表（开发 SQLite；生产 MySQL 用 deploy/init.sql）
- /api/health 供 Docker healthcheck 使用
"""
import logging
import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  确保所有模型注册到 Base.metadata
from .core.config import settings
from .core.database import Base, engine
from .router import api_router

logger = logging.getLogger("shihui")


def _warmup_models() -> None:
    """后台预热 YOLO 与语义向量模型，避免首个请求现场加载卡顿。"""
    # 与 service 层一致：把项目根加入 sys.path，backend 才能导入 ai 包
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if root not in sys.path:
        sys.path.insert(0, root)
    try:
        from ai.detect import detector as _detect_mod

        _detect_mod._get_shared().load()
        logger.info("[warmup] YOLO 模型加载完成")
    except Exception as exc:
        logger.warning("[warmup] YOLO 加载失败（识别功能降级）: %s", exc)
    try:
        from ai.embed.embedder import _get_model

        _get_model()
        logger.info("[warmup] 语义向量模型加载完成")
    except Exception as exc:
        logger.warning("[warmup] 向量模型加载失败（语义搜索降级）: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if "pytest" in sys.modules or os.getenv("SHIHUI_NO_WARMUP") == "1":
        logger.info("[warmup] 跳过模型预热（pytest / SHIHUI_NO_WARMUP=1）")
    else:
        import threading

        threading.Thread(target=_warmup_models, name="model-warmup", daemon=True).start()
    yield


app = FastAPI(
    title="拾回 · 校园失物智能协寻平台",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 演示环境放开；生产收紧为前端域名
    allow_credentials=False,  # JWT 走 Authorization 头，不需要 cookie；与 "*" 源兼容
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

# 图片静态访问：/uploads/<文件名>
UPLOAD_DIR_ABS = os.path.abspath(settings.UPLOAD_DIR)
os.makedirs(UPLOAD_DIR_ABS, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR_ABS), name="uploads")


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}
