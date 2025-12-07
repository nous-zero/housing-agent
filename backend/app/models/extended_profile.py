"""
확장된 사용자 프로필 DB 모델
- 기존 6개 → 20개 필드로 확장
- 공공임대주택 자격 판단에 필요한 상세 정보 포함

📄 파일명: extended_profile.py
📂 저장 경로: C:\Project\housing-agent\backend\app\models\
📍 전체 경로: C:\Project\housing-agent\backend\app\models\extended_profile.py

작성일: 2025-12-06
"""

from sqlalchemy import Column, Integer, String, Boolean, Date, Float, JSON, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class ExtendedProfile(Base):
    """확장된 사용자 프로필 테이블"""
    
    __tablename__ = "profiles"
    
    # ===== 기본 키 =====
    id = Column(Integer, primary_key=True, index=True)
    
    # ===== 기본 정보 (4개) =====
    name = Column(String(100), nullable=False, comment="이름")
    birth_date = Column(Date, nullable=False, comment="생년월일")
    residence_region = Column(String(50), nullable=False, comment="거주 시도")
    residence_district = Column(String(50), nullable=True, comment="거주 시군구")
    residence_start_date = Column(Date, nullable=True, comment="현 주소 거주 시작일")
    
    # ===== 무주택 정보 (3개) - 신규 =====
    is_homeless = Column(Boolean, default=True, nullable=False, comment="본인 무주택 여부")
    spouse_is_homeless = Column(Boolean, default=True, nullable=True, comment="배우자 무주택 여부")
    homeless_start_date = Column(Date, nullable=True, comment="무주택 시작일")
    
    # ===== 가족/세대 정보 (5개) - 확장 =====
    is_householder = Column(Boolean, default=True, nullable=False, comment="세대주 여부")
    marital_status = Column(String(20), default="SINGLE", nullable=False, 
                           comment="혼인상태 (SINGLE/MARRIED/DIVORCED/WIDOWED/ENGAGED)")
    marriage_date = Column(Date, nullable=True, comment="혼인신고일")
    household_members = Column(Integer, default=1, nullable=False, comment="총 가구원 수")
    children_info = Column(JSON, default=list, nullable=True, 
                          comment="자녀 정보 [{birth_date, is_adopted}, ...]")
    has_elderly_parent = Column(Boolean, default=False, nullable=False, 
                               comment="65세 이상 직계존속 부양 여부")
    elderly_parent_care_start = Column(Date, nullable=True, comment="부양 시작일")
    
    # ===== 소득/자산 정보 (5개) - 확장 =====
    monthly_income = Column(Integer, default=0, nullable=False, comment="본인 월소득 (원)")
    spouse_monthly_income = Column(Integer, default=0, nullable=True, comment="배우자 월소득 (원)")
    is_dual_income = Column(Boolean, default=False, nullable=False, comment="맞벌이 여부")
    total_assets = Column(Integer, default=0, nullable=False, comment="총자산 (원)")
    car_value = Column(Integer, default=0, nullable=False, comment="자동차 가액 (원)")
    
    # ===== 청약통장 정보 (2개) - 신규 =====
    subscription_start_date = Column(Date, nullable=True, comment="청약통장 가입일")
    subscription_deposit_count = Column(Integer, default=0, nullable=False, comment="청약통장 납입 횟수")
    
    # ===== 우선공급 자격 (3개) - 신규 =====
    is_welfare_recipient = Column(Boolean, default=False, nullable=False, 
                                 comment="기초생활수급자/차상위 여부")
    is_disabled = Column(Boolean, default=False, nullable=False, comment="장애인 등록 여부")
    disability_grade = Column(Integer, nullable=True, comment="장애 등급 (1~6)")
    
    # ===== 선호 조건 =====
    preferred_housing_types = Column(JSON, default=list, nullable=True,
                                    comment="선호 임대유형 [국민임대, 행복주택, ...]")
    preferred_regions = Column(JSON, default=list, nullable=True,
                              comment="선호 지역 [서울특별시, 경기도, ...]")
    max_deposit = Column(Integer, default=0, nullable=True, comment="최대 보증금 (원)")
    max_monthly_rent = Column(Integer, default=0, nullable=True, comment="최대 월세 (원)")
    
    # ===== 메타 정보 =====
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="생성일시")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment="수정일시")
    
    def __repr__(self):
        return f"<Profile(id={self.id}, name={self.name}, region={self.residence_region})>"
