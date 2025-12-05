"""
애플리케이션 설정
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """환경변수 설정"""
    
    # 앱 정보
    APP_NAME: str = "Housing Agent API"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = False
    
    # 데이터베이스
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/housing_agent"
    DATABASE_ECHO: bool = False
    
    # JWT 인증
    SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_SECRET_KEY: str = "your-jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # 공공데이터포털 API
    DATA_GO_KR_API_KEY: str = ""
    MYHOME_API_KEY: str = ""
    
    # Anthropic API (AI 기능용)
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # 카카오 OAuth
    KAKAO_CLIENT_ID: str = ""
    KAKAO_CLIENT_SECRET: str = ""
    KAKAO_REDIRECT_URI: str = "http://localhost:3000/auth/kakao/callback"
    
    # 네이버 OAuth
    NAVER_CLIENT_ID: str = ""
    NAVER_CLIENT_SECRET: str = ""
    NAVER_REDIRECT_URI: str = "http://localhost:3000/auth/naver/callback"
    
    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # 추가 환경변수 무시


settings = Settings()
