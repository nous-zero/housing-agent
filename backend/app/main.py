# -*- coding: utf-8 -*-
"""
Housing Agent API 메인 애플리케이션

수정일: 2025-12-16
수정내용: CORS 설정 직접 지정 (OPTIONS 400 에러 해결)
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db
from app.api.v1.router import api_router
from app.services.scheduler import start_scheduler, stop_scheduler, get_scheduler_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 수명 주기 관리"""
    # 시작 시
    print("[START] Starting Housing Agent API...")
    await init_db()
    
    # 스케줄러 시작 (매일 06:00, 18:00 자동 크롤링)
    start_scheduler()
    
    yield
    
    # 종료 시
    print("[STOP] Shutting down Housing Agent API...")
    stop_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 주거 에이전트 API

공공임대주택 맞춤 추천 서비스를 위한 백엔드 API입니다.

### 주요 기능
- **인증**: 회원가입, 로그인, 토큰 갱신
- **사용자**: 프로필 관리, 희망 거주지 설정
- **공고**: 공공임대주택 공고 조회
- **추천**: 맞춤형 공고 추천
- **크롤링**: 자동 공고 수집 (매일 06:00, 18:00)
""",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS 설정 (직접 지정 - OPTIONS 400 에러 해결)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173", 
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "*"  # 개발 환경에서 모든 origin 허용
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# 라우터 등록
app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
async def root():
    """API 루트 엔드포인트"""
    return {
        "message": "Welcome to Housing Agent API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """헬스 체크 엔드포인트"""
    return {"status": "healthy"}


@app.get("/scheduler", tags=["Scheduler"])
async def scheduler_status():
    """스케줄러 상태 확인"""
    return get_scheduler_status()
