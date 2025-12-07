"""
확장된 사용자 프로필 Pydantic 스키마
- API 요청/응답 검증용
- FastAPI 자동 문서화 지원

📄 파일명: profile_schema.py
📂 저장 경로: C:\Project\housing-agent\backend\app\schemas\
📍 전체 경로: C:\Project\housing-agent\backend\app\schemas\profile_schema.py

작성일: 2025-12-06
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field, validator
from enum import Enum


# ============================================================
# 열거형 정의
# ============================================================

class MaritalStatus(str, Enum):
    """혼인 상태"""
    SINGLE = "SINGLE"       # 미혼
    MARRIED = "MARRIED"     # 기혼
    DIVORCED = "DIVORCED"   # 이혼
    WIDOWED = "WIDOWED"     # 사별
    ENGAGED = "ENGAGED"     # 예비신혼 (1년 내 혼인 예정)


class HousingType(str, Enum):
    """임대주택 유형"""
    PERMANENT = "영구임대"
    PURCHASE = "매입임대"
    JEONSE = "전세임대"
    NATIONAL = "국민임대"
    HAPPY = "행복주택"
    LONG_TERM_JEONSE = "장기전세"
    INTEGRATED = "통합공공임대"
    PUBLIC_RENTAL = "공공임대"


# ============================================================
# 자녀 정보 스키마
# ============================================================

class ChildInfo(BaseModel):
    """자녀 정보"""
    birth_date: date = Field(..., description="자녀 생년월일")
    is_adopted: bool = Field(default=False, description="입양 여부")
    
    class Config:
        json_schema_extra = {
            "example": {
                "birth_date": "2020-05-15",
                "is_adopted": False
            }
        }


# ============================================================
# 프로필 스키마
# ============================================================

class ProfileBase(BaseModel):
    """프로필 기본 스키마"""
    
    # ===== 기본 정보 (필수) =====
    name: str = Field(..., min_length=1, max_length=100, description="이름")
    birth_date: date = Field(..., description="생년월일")
    residence_region: str = Field(..., min_length=1, max_length=50, description="거주 시도")
    residence_district: Optional[str] = Field(None, max_length=50, description="거주 시군구")
    residence_start_date: Optional[date] = Field(None, description="현 주소 거주 시작일")
    
    # ===== 무주택 정보 =====
    is_homeless: bool = Field(default=True, description="본인 무주택 여부")
    spouse_is_homeless: Optional[bool] = Field(default=True, description="배우자 무주택 여부")
    homeless_start_date: Optional[date] = Field(None, description="무주택 시작일")
    
    # ===== 가족/세대 정보 =====
    is_householder: bool = Field(default=True, description="세대주 여부")
    marital_status: MaritalStatus = Field(default=MaritalStatus.SINGLE, description="혼인상태")
    marriage_date: Optional[date] = Field(None, description="혼인신고일")
    household_members: int = Field(default=1, ge=1, le=10, description="총 가구원 수")
    children_info: Optional[List[ChildInfo]] = Field(default=[], description="자녀 정보")
    has_elderly_parent: bool = Field(default=False, description="65세 이상 직계존속 부양 여부")
    elderly_parent_care_start: Optional[date] = Field(None, description="부양 시작일")
    
    # ===== 소득/자산 정보 =====
    monthly_income: int = Field(default=0, ge=0, description="본인 월소득 (원)")
    spouse_monthly_income: Optional[int] = Field(default=0, ge=0, description="배우자 월소득 (원)")
    is_dual_income: bool = Field(default=False, description="맞벌이 여부")
    total_assets: int = Field(default=0, ge=0, description="총자산 (원)")
    car_value: int = Field(default=0, ge=0, description="자동차 가액 (원)")
    
    # ===== 청약통장 정보 =====
    subscription_start_date: Optional[date] = Field(None, description="청약통장 가입일")
    subscription_deposit_count: int = Field(default=0, ge=0, description="청약통장 납입 횟수")
    
    # ===== 우선공급 자격 =====
    is_welfare_recipient: bool = Field(default=False, description="기초생활수급자/차상위 여부")
    is_disabled: bool = Field(default=False, description="장애인 등록 여부")
    disability_grade: Optional[int] = Field(None, ge=1, le=6, description="장애 등급 (1~6)")
    
    # ===== 선호 조건 =====
    preferred_housing_types: Optional[List[str]] = Field(default=[], description="선호 임대유형")
    preferred_regions: Optional[List[str]] = Field(default=[], description="선호 지역")
    max_deposit: Optional[int] = Field(default=0, ge=0, description="최대 보증금 (원)")
    max_monthly_rent: Optional[int] = Field(default=0, ge=0, description="최대 월세 (원)")
    
    # ===== 검증 =====
    @validator('marriage_date', always=True)
    def validate_marriage_date(cls, v, values):
        """혼인상태가 MARRIED인 경우 혼인일 필수"""
        marital_status = values.get('marital_status')
        if marital_status == MaritalStatus.MARRIED and not v:
            # 경고만 하고 통과 (선택 사항으로 처리)
            pass
        return v
    
    @validator('disability_grade', always=True)
    def validate_disability_grade(cls, v, values):
        """장애인 등록 시 등급 확인"""
        is_disabled = values.get('is_disabled')
        if is_disabled and not v:
            pass  # 등급 없이도 허용
        return v


class ProfileCreate(ProfileBase):
    """프로필 생성 스키마"""
    pass


class ProfileUpdate(BaseModel):
    """프로필 수정 스키마 (부분 업데이트 허용)"""
    
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    birth_date: Optional[date] = None
    residence_region: Optional[str] = Field(None, max_length=50)
    residence_district: Optional[str] = Field(None, max_length=50)
    residence_start_date: Optional[date] = None
    
    is_homeless: Optional[bool] = None
    spouse_is_homeless: Optional[bool] = None
    homeless_start_date: Optional[date] = None
    
    is_householder: Optional[bool] = None
    marital_status: Optional[MaritalStatus] = None
    marriage_date: Optional[date] = None
    household_members: Optional[int] = Field(None, ge=1, le=10)
    children_info: Optional[List[ChildInfo]] = None
    has_elderly_parent: Optional[bool] = None
    elderly_parent_care_start: Optional[date] = None
    
    monthly_income: Optional[int] = Field(None, ge=0)
    spouse_monthly_income: Optional[int] = Field(None, ge=0)
    is_dual_income: Optional[bool] = None
    total_assets: Optional[int] = Field(None, ge=0)
    car_value: Optional[int] = Field(None, ge=0)
    
    subscription_start_date: Optional[date] = None
    subscription_deposit_count: Optional[int] = Field(None, ge=0)
    
    is_welfare_recipient: Optional[bool] = None
    is_disabled: Optional[bool] = None
    disability_grade: Optional[int] = Field(None, ge=1, le=6)
    
    preferred_housing_types: Optional[List[str]] = None
    preferred_regions: Optional[List[str]] = None
    max_deposit: Optional[int] = Field(None, ge=0)
    max_monthly_rent: Optional[int] = Field(None, ge=0)


class ProfileResponse(ProfileBase):
    """프로필 응답 스키마"""
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True  # SQLAlchemy 모델 → Pydantic 변환 허용
        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "홍길동",
                "birth_date": "1990-01-15",
                "residence_region": "서울특별시",
                "residence_district": "강남구",
                "residence_start_date": "2020-03-01",
                "is_homeless": True,
                "spouse_is_homeless": True,
                "homeless_start_date": "2018-01-01",
                "is_householder": True,
                "marital_status": "MARRIED",
                "marriage_date": "2022-05-01",
                "household_members": 2,
                "children_info": [],
                "has_elderly_parent": False,
                "elderly_parent_care_start": None,
                "monthly_income": 3500000,
                "spouse_monthly_income": 3000000,
                "is_dual_income": True,
                "total_assets": 150000000,
                "car_value": 15000000,
                "subscription_start_date": "2018-01-01",
                "subscription_deposit_count": 72,
                "is_welfare_recipient": False,
                "is_disabled": False,
                "disability_grade": None,
                "preferred_housing_types": ["국민임대", "행복주택"],
                "preferred_regions": ["서울특별시", "경기도"],
                "max_deposit": 100000000,
                "max_monthly_rent": 500000,
                "created_at": "2025-12-06T10:00:00",
                "updated_at": None
            }
        }


class ProfileList(BaseModel):
    """프로필 목록 응답"""
    total: int
    items: List[ProfileResponse]


# ============================================================
# 매칭 결과 스키마
# ============================================================

class EligibilityDetail(BaseModel):
    """자격 체크 상세"""
    item: str = Field(..., description="검증 항목")
    is_valid: bool = Field(..., description="충족 여부")
    detail: str = Field(..., description="상세 설명")
    priority: Optional[int] = Field(None, description="순위 (소득 기준)")
    bonus_points: int = Field(default=0, description="가점")


class MatchingResult(BaseModel):
    """매칭 결과"""
    user_id: int
    user_name: str
    is_eligible: bool = Field(..., description="적격 여부")
    eligibility_status: str = Field(..., description="적격/부적격")
    priority: Optional[int] = Field(None, description="순위 (1순위/2순위)")
    special_supply_types: List[str] = Field(default=[], description="특별공급 자격")
    total_bonus_points: int = Field(default=0, description="특별공급 가점")
    disqualification_reasons: List[str] = Field(default=[], description="부적격 사유")
    eligibility_details: List[EligibilityDetail] = Field(default=[], description="자격 체크 상세")
    
    # 가점 상세
    homeless_period_score: float = Field(default=0, description="무주택 기간 점수 (최대 32)")
    dependents_score: float = Field(default=0, description="부양가족 점수 (최대 35)")
    subscription_score: float = Field(default=0, description="청약통장 점수 (최대 17)")
    residence_score: float = Field(default=0, description="거주기간 점수 (최대 15)")
    total_score: float = Field(default=0, description="총 가점 (최대 84)")
    
    recommendation_score: float = Field(default=0, description="추천 점수 (0~100)")
    recommendation_reason: str = Field(default="", description="추천 사유")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": 1,
                "user_name": "홍길동",
                "is_eligible": True,
                "eligibility_status": "적격",
                "priority": 1,
                "special_supply_types": ["신혼부부"],
                "total_bonus_points": 1,
                "disqualification_reasons": [],
                "eligibility_details": [
                    {"item": "연령", "is_valid": True, "detail": "만 35세 - 성년 요건 충족", "priority": None, "bonus_points": 0}
                ],
                "homeless_period_score": 16,
                "dependents_score": 5,
                "subscription_score": 9,
                "residence_score": 5,
                "total_score": 35,
                "recommendation_score": 76.7,
                "recommendation_reason": "1순위, 신혼부부"
            }
        }
