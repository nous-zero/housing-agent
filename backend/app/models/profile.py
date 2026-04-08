"""
사용자 프로필 DB 모델
- 새 테이블 구조 (2025-12-07 수정)
- 20개 컬럼 (2025-12-16 추가: homeless_period_years, marital_status)

📄 파일명: profile.py
📂 저장 경로: C:\Project\housing-agent\backend\app\models\
📍 전체 경로: C:\Project\housing-agent\backend\app\models\profile.py

수정일: 2025-12-16
수정내용: 
  - homeless_period_years (무주택 기간) 컬럼 추가
  - marital_status (혼인 상태) 컬럼 추가
  - to_dict()에 새 필드 추가
"""

from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, Text, ARRAY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

from app.core.database import Base


class Profile(Base):
    """사용자 프로필 테이블"""
    
    __tablename__ = "profiles"
    
    # ===== 기본 키 =====
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    
    # ===== 기본 정보 =====
    name = Column(String(100), nullable=False)
    birth_date = Column(Date, nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    
    # ===== 주소 정보 =====
    current_address = Column(String(500), nullable=True)
    workplace_address = Column(String(500), nullable=True)
    
    # ===== 소득/자산 정보 =====
    income_level = Column(Integer, nullable=True)  # 1~10 소득분위
    monthly_income = Column(Integer, nullable=True)  # 만원 단위
    total_assets = Column(Integer, nullable=True)  # 만원 단위
    
    # ===== 주택 관련 =====
    housing_status = Column(String(20), default="homeless", nullable=True)  # homeless/owner/renter
    subscription_months = Column(Integer, nullable=True)  # 청약통장 가입 개월수
    
    # ===== 무주택 기간 (2025-12-16 추가) =====
    homeless_period_years = Column(Integer, default=0, nullable=True)  # 무주택 기간 (년)
    
    # ===== 혼인 상태 (2025-12-16 추가) =====
    marital_status = Column(String(20), default="single", nullable=True)  # single/married
    
    # ===== 가구원 정보 (JSON) =====
    # {
    #   "total_count": 1,
    #   "minor_count": 0,
    #   "pregnant_count": 0,
    #   "newlywed_status": false,
    #   "elderly_parent": false,
    #   "single_parent": false,
    #   "has_disabled": false
    # }
    household_members = Column(JSONB, default={
        "total_count": 1,
        "minor_count": 0,
        "pregnant_count": 0,
        "newlywed_status": False,
        "elderly_parent": False,
        "single_parent": False,
        "has_disabled": False
    })
    
    # ===== 혼인 정보 =====
    marriage_date = Column(Date, nullable=True)
    
    # ===== 희망 지역 (JSON) =====
    # {
    #   "sido_list": ["서울특별시", "경기도"],
    #   "sigungu_list": ["강남구", "성남시"],
    #   "max_commute_time": 60,
    #   "prefer_subway": false,
    #   "exclude_areas": []
    # }
    preferred_locations = Column(JSONB, default={
        "sido_list": [],
        "sigungu_list": [],
        "max_commute_time": 60,
        "prefer_subway": False,
        "exclude_areas": []
    })
    
    # ===== 특수 자격 (배열) =====
    # ["newlywed", "youth", "multi_child", ...]
    special_categories = Column(ARRAY(Text), default=[])
    
    # ===== 추가 메모 =====
    notes = Column(Text, nullable=True)
    
    # ===== 타임스탬프 =====
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # ===== 관계 =====
    # user = relationship("User", back_populates="profile")
    
    def __repr__(self):
        return f"<Profile(id={self.id}, name={self.name})>"
    
    def to_dict(self):
        """딕셔너리로 변환"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "birth_date": self.birth_date.isoformat() if self.birth_date else None,
            "phone": self.phone,
            "email": self.email,
            "current_address": self.current_address,
            "workplace_address": self.workplace_address,
            "income_level": self.income_level,
            "monthly_income": self.monthly_income,
            "total_assets": self.total_assets,
            "housing_status": self.housing_status,
            "subscription_months": self.subscription_months,
            "homeless_period_years": self.homeless_period_years,  # 2025-12-16 추가
            "marital_status": self.marital_status,  # 2025-12-16 추가
            "household_members": self.household_members,
            "marriage_date": self.marriage_date.isoformat() if self.marriage_date else None,
            "preferred_locations": self.preferred_locations,
            "special_categories": self.special_categories,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
