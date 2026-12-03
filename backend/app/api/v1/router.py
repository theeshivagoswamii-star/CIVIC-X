"""Versioned API v1 router."""

from fastapi import APIRouter

from .admin import router as admin_router
from .ai import router as ai_router
from .analytics import router as analytics_router
from .auth import router as auth_router
from .departments import router as departments_router
from .issues import router as issues_router
from .media import router as media_router
from .notifications import router as notifications_router
from .resolution import router as resolution_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(issues_router)
api_v1_router.include_router(resolution_router)
api_v1_router.include_router(ai_router)
api_v1_router.include_router(departments_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(media_router)

