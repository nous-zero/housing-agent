"""
User database model.
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Integer, Date, DateTime, Boolean, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    birth_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    
    # 소득 및 가구 정보
    income_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1~10 분위
    household_members: Mapped[Optional[dict]] = mapped_column(JSONB, default={})
    """
    household_members 구조:
    {
        "total_count": int,        # 총 가구원 수
        "minor_count": int,        # 미성년자 수
        "newlywed_status": bool,   # 신혼부부 여부
        "elderly_parent": bool,    # 노령 부모 동거 여부
        "pregnant_count": int      # 임신 중인 태아 수
    }
    """
    
    # 희망 거주지
    preferred_locations: Mapped[Optional[dict]] = mapped_column(JSONB, default={})
    """
    preferred_locations 구조:
    {
        "sido_list": list[str],        # 희망 시/도 목록
        "sigungu_list": list[str],     # 희망 시/군/구 목록
        "dong_list": list[str],        # 희망 읍/면/동 목록
        "priority_order": list[int],   # 지역 우선순위
        "max_commute_time": int,       # 최대 허용 통근시간 (분)
        "prefer_subway": bool,         # 지하철역 인근 선호
        "exclude_areas": list[str]     # 제외할 지역 목록
    }
    """
    
    # 주소 정보
    current_address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    workplace_address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # 상태 및 타임스탬프
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, name={self.name})>"
