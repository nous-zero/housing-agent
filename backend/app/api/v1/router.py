"""
API v1 Router - 모든 엔드포인트를 모아서 관리
"""
from fastapi import APIRouter

from app.api.v1.endpoints import auth, users

api_router = APIRouter()

# 인증 관련
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["인증"]
)

# 사용자 관련
api_router.include_router(
    users.router,
    prefix="/users",
    tags=["사용자"]
)

# TODO: Phase 1에서 추가 예정
# api_router.include_router(announcements.router, prefix="/announcements", tags=["공고"])

# TODO: Phase 2에서 추가 예정
# api_router.include_router(recommendations.router, prefix="/recommendations", tags=["추천"])
# api_router.include_router(risk_analysis.router, prefix="/risk-analysis", tags=["위험도 분석"])
# api_router.include_router(notifications.router, prefix="/notifications", tags=["알림"])
