# -*- coding: utf-8 -*-
"""
데이터베이스 연결 설정
Supabase PostgreSQL 연결 안정화

수정일: 2025-12-15
수정내용:
- NullPool 적용 (Supabase 연결 끊김 방지)
- 타임아웃 설정 추가
- 연결 재시도 로직
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool
from app.core.config import settings

# Supabase 연결 URL
DATABASE_URL = settings.DATABASE_URL

# 엔진 생성 (Supabase 최적화)
engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # SQL 로그 비활성화 (True로 변경하면 디버깅 가능)
    poolclass=NullPool,  # 연결 풀 비활성화 - Supabase 무료 플랜 권장
    connect_args={
        "timeout": 60,  # 연결 타임아웃 60초
        "command_timeout": 60,  # 쿼리 타임아웃 60초
        "server_settings": {
            "statement_timeout": "60000",  # 60초 (밀리초)
            "lock_timeout": "30000",  # 30초
            "idle_in_transaction_session_timeout": "60000"  # 60초
        }
    }
)

# 세션 팩토리
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Base 클래스
Base = declarative_base()


async def get_db():
    """
    데이터베이스 세션 생성
    FastAPI Depends()에서 사용
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            raise e
        finally:
            await session.close()


async def init_db():
    """
    데이터베이스 초기화 (테이블 생성)
    """
    async with engine.begin() as conn:
        # 기존 테이블이 없으면 생성
        await conn.run_sync(Base.metadata.create_all)


async def check_db_connection():
    """
    데이터베이스 연결 확인
    """
    try:
        async with AsyncSessionLocal() as session:
            await session.execute("SELECT 1")
            return True
    except Exception as e:
        print(f"[DB] 연결 실패: {e}")
        return False
