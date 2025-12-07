"""
API v1 라우터
"""
from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, announcements, ai
from app.api.v1.endpoints import profiles  # ← 1) 이 줄 추가

api_router = APIRouter()

# 인증 라우터
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["인증"]
)

# 사용자 라우터
api_router.include_router(
    users.router,
    prefix="/users",
    tags=["사용자"]
)

# 공고 라우터
api_router.include_router(
    announcements.router,
    tags=["공고"]
)

# AI 매칭 라우터
api_router.include_router(
    ai.router,
    tags=["AI 매칭"]
)

# 프로필 라우터  ← 2) 아래 4줄 추가
api_router.include_router(
    profiles.router,
    prefix="/profiles",
    tags=["프로필"]
)