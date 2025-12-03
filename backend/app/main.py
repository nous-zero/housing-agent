"""
Housing Agent API - Main Application
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print(f"🚀 Starting {settings.APP_NAME}...")
    # await init_db()  # 개발 시 주석 해제하여 테이블 자동 생성
    yield
    # Shutdown
    print(f"👋 Shutting down {settings.APP_NAME}...")


# FastAPI 앱 생성
app = FastAPI(
    title=settings.APP_NAME,
    description="""
    ## 주거 에이전트 API
    
    공공임대주택 맞춤 추천 서비스를 위한 백엔드 API입니다.
    
    ### 주요 기능
    - 🔐 **인증**: 회원가입, 로그인, 토큰 갱신
    - 👤 **사용자**: 프로필 관리, 희망 거주지 설정
    - 🏠 **공고**: 공공임대주택 공고 조회 (개발 예정)
    - ⭐ **추천**: 맞춤형 공고 추천 (개발 예정)
    - ⚠️ **위험도 분석**: 전세사기 예방 분석 (개발 예정)
    """,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 라우터 등록
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# Health check
@app.get("/health", tags=["시스템"])
async def health_check():
    """서버 상태 확인"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": "0.1.0",
        "environment": settings.APP_ENV,
    }


@app.get("/", tags=["시스템"])
async def root():
    """API 루트"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs": "/docs",
        "health": "/health",
    }
