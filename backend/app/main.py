"""
Housing Agent API 메인 애플리케이션
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db
from app.api.v1.router import api_router
# 스케줄러는 나중에 활성화
# from app.services.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 수명 주기 관리"""
    # 시작 시
    print("🚀 Starting Housing Agent API...")
    await init_db()
    
    # 스케줄러 임시 비활성화
    # if settings.DEBUG is False:
    #     start_scheduler()
    
    yield
    
    # 종료 시
    print("👋 Shutting down Housing Agent API...")
    # if settings.DEBUG is False:
    #     stop_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 주거 에이전트 API

공공임대주택 맞춤 추천 서비스를 위한 백엔드 API입니다.

### 주요 기능
- 🔐 **인증**: 회원가입, 로그인, 토큰 갱신
- 👤 **사용자**: 프로필 관리, 희망 거주지 설정
- 🏠 **공고**: 공공임대주택 공고 조회
- ⭐ **추천**: 맞춤형 공고 추천 (개발 예정)
- ⚠️ **위험도 분석**: 전세사기 예방 분석 (개발 예정)
""",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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

# 테스트 주석 - 자동 push 테스트