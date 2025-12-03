"""
Announcement (Housing Notice) database model.
"""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Integer, Date, DateTime, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Announcement(Base):
    __tablename__ = "announcements"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # 출처 정보
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # 'LH', 'SH', 'MYHOME'
    external_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # 원본 공고 ID
    
    # 기본 정보
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    rental_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    """rental_type: '영구임대', '국민임대', '행복주택', '공공임대(5년)', '공공임대(10년)', '매입임대', '전세임대'"""
    
    # 지역 정보
    region_sido: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    region_sigungu: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    region_dong: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # 일정 정보
    announcement_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)  # 공고일
    apply_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)   # 접수 시작일
    apply_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)  # 접수 마감일
    winner_announce_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)  # 당첨자 발표일
    
    # 공급 정보
    supply_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 공급 세대수
    
    # 원본 및 파싱 데이터
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    raw_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_content: Mapped[Optional[dict]] = mapped_column(JSONB, default={})
    """
    parsed_content 구조:
    {
        "eligibility": {...},       # 자격요건
        "supply_details": [...],    # 공급 상세 (면적, 타입별)
        "rental_conditions": {...}, # 임대조건 (보증금, 월세)
        "documents": [...],         # 필요서류
        "contact": {...}            # 담당부서 연락처
    }
    """
    
    # 상태
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    """status: 'active', 'closed', 'cancelled'"""
    
    # 타임스탬프
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Announcement(id={self.id}, title={self.title[:30]}..., source={self.source})>"


class UserFavorite(Base):
    """사용자 관심 공고"""
    __tablename__ = "user_favorites"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    announcement_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    memo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notify_enabled: Mapped[bool] = mapped_column(default=True)  # 알림 활성화 여부
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class RiskAnalysis(Base):
    """위험도 분석 결과"""
    __tablename__ = "risk_analyses"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    announcement_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    document_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # '등기부등본', '건축물대장'
    document_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    analysis_result: Mapped[Optional[dict]] = mapped_column(JSONB, default={})
    """
    analysis_result 구조:
    {
        "mortgage_ratio": float,      # 근저당 비율
        "jeonse_ratio": float,        # 전세가율
        "owner_info": {...},          # 소유자 정보
        "warnings": [...],            # 경고 사항
        "risk_factors": [...]         # 위험 요소 목록
    }
    """
    
    risk_grade: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    """risk_grade: '안전', '주의', '위험', '고위험'"""
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
