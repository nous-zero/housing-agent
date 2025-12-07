"""
확장된 사용자 프로필 DB 모델
- 기존 profiles 테이블 사용 (새 테이블 생성 X)
- 확장된 20개 필드 지원

📄 파일명: extended_profile.py
📂 저장 경로: C:\Project\housing-agent\backend\app\models\
📍 전체 경로: C:\Project\housing-agent\backend\app\models\extended_profile.py

작성일: 2025-12-06
"""

from sqlalchemy import Column, Integer, String, Boolean, Date, JSON, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base


class ExtendedProfile(Base):
    """확장된 사용자 프로필 테이블"""
    
    __tablename__ = "profiles"
    
    # ===== 기본 키 =====
    id = Column(Integer, primary_key=True, index=True)
    
    # ===== 기본 정보 =====
    name = Column(String(100), nullable=False)
    birth_date = Column(Date, nullable=False)
    residence_region = Column(String(50), nullable=False)
    residence_district = Column(String(50), nullable=True)
    residence_start_date = Column(Date, nullable=True)
    
    # ===== 무주택 정보 =====
    is_homeless = Column(Boolean, default=True, nullable=False)
    spouse_is_homeless = Column(Boolean, default=True, nullable=True)
    homeless_start_date = Column(Date, nullable=True)
    
    # ===== 가족/세대 정보 =====
    is_householder = Column(Boolean, default=True, nullable=False)
    marital_status = Column(String(20), default="SINGLE", nullable=False)
    marriage_date = Column(Date, nullable=True)
    household_members = Column(Integer, default=1, nullable=False)
    children_info = Column(JSON, default=list, nullable=True)
    has_elderly_parent = Column(Boolean, default=False, nullable=False)
    elderly_parent_care_start = Column(Date, nullable=True)
    
    # ===== 소득/자산 정보 =====
    monthly_income = Column(Integer, default=0, nullable=False)
    spouse_monthly_income = Column(Integer, default=0, nullable=True)
    is_dual_income = Column(Boolean, default=False, nullable=False)
    total_assets = Column(Integer, default=0, nullable=False)
    car_value = Column(Integer, default=0, nullable=False)
    
    # ===== 청약통장 정보 =====
    subscription_start_date = Column(Date, nullable=True)
    subscription_deposit_count = Column(Integer, default=0, nullable=False)
    
    # ===== 우선공급 자격 =====
    is_welfare_recipient = Column(Boolean, default=False, nullable=False)
    is_disabled = Column(Boolean, default=False, nullable=False)
    disability_grade = Column(Integer, nullable=True)
    
    # ===== 선호 조건 =====
    preferred_housing_types = Column(JSON, default=list, nullable=True)
    preferred_regions = Column(JSON, default=list, nullable=True)
    max_deposit = Column(Integer, default=0, nullable=True)
    max_monthly_rent = Column(Integer, default=0, nullable=True)
    
    # ===== 메타 정보 =====
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Profile(id={self.id}, name={self.name}, region={self.residence_region})>"
