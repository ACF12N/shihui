"""API 路由聚合：/api/v1 下按模块挂载。"""
from fastapi import APIRouter

from ..api.v1.auth.router import router as auth_router
from ..api.v1.items.router import router as items_router
from ..api.v1.claims.router import router as claims_router
from ..api.v1.admin.router import router as admin_router
from ..api.v1.matches.router import router as matches_router
from ..api.v1.messages.router import router as messages_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(items_router)
api_router.include_router(claims_router)
api_router.include_router(admin_router)
api_router.include_router(matches_router)
api_router.include_router(messages_router)
