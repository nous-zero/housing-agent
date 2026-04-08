"""
profile_schema.py
공공임대주택 AI 매칭 서비스 - 확장 프로필 스키마 v5.0

수정일: 2025-12-16
수정내용:
- 예산 범위 (budget) 추가
- 자동차 가액 (car_value) 추가
- 세대주 여부 (is_household_head) 추가
- 세대원 전원 무주택 (all_members_homeless) 추가
- 현재 거주지 (residence) 추가
- 청약통장 상세 (납입횟수, 잔액) 추가
- 직장 정보 (employment) 추가
- 특수 자격 확장

저장 경로: C:\Project\housing-agent\backend\app\schemas\profile_schema.py
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import date, datetime


# ========================================
# 중첩 모델 정의
# ========================================

class HouseholdMembers(BaseModel):
    """가구원 정보 구조"""
    total_count: int = Field(default=1, ge=1, le=20, description="총 가구원 수")
    minor_count: int = Field(default=0, ge=0, le=20, description="미성년자 수 (만 19세 미만)")
    pregnant_count: int = Field(default=0, ge=0, le=5, description="임신 중 태아 수")
    newlywed_status: bool = Field(default=False, description="신혼부부 여부 (혼인 7년 이내)")
    elderly_parent: bool = Field(default=False, description="노령 부모 동거 여부 (만 65세 이상)")
    single_parent: bool = Field(default=False, description="한부모가정 여부")
    has_disabled: bool = Field(default=False, description="장애인 가구원 여부")

    class Config:
        json_schema_extra = {
            "example": {
                "total_count": 3,
                "minor_count": 1,
                "pregnant_count": 0,
                "newlywed_status": True,
                "elderly_parent": False,
                "single_parent": False,
                "has_disabled": False
            }
        }


class PreferredLocations(BaseModel):
    """희망 거주지 정보 구조"""
    sido_list: List[str] = Field(default=[], description="희망 시/도 목록")
    sigungu_list: List[str] = Field(default=[], description="희망 시/군/구 목록")
    dong_list: List[str] = Field(default=[], description="희망 읍/면/동 목록")
    priority_order: List[int] = Field(default=[], description="지역 우선순위")
    max_commute_time: Optional[int] = Field(default=60, ge=0, le=180, description="최대 허용 통근시간 (분)")
    prefer_subway: bool = Field(default=False, description="지하철역 인근 선호 여부")
    exclude_areas: List[str] = Field(default=[], description="제외할 지역 목록")


# ========================================
# 신규 중첩 모델 (v5.0)
# ========================================

class Budget(BaseModel):
    """예산 범위 정보"""
    deposit_min: Optional[int] = Field(default=None, ge=0, description="보증금 최소 (만원)")
    deposit_max: Optional[int] = Field(default=None, ge=0, description="보증금 최대 (만원)")
    monthly_rent_max: Optional[int] = Field(default=None, ge=0, description="월세 최대 (만원)")
    include_loan: bool = Field(default=False, description="전세자금 대출 포함 여부")
    total_with_loan: Optional[int] = Field(default=None, ge=0, description="대출 포함 최대 예산 (만원)")
    receive_rent_support: bool = Field(default=False, description="월세 지원금 수령 가능 여부")
    rent_support_amount: Optional[int] = Field(default=None, ge=0, description="월세 지원금 (만원/월)")

    class Config:
        json_schema_extra = {
            "example": {
                "deposit_min": 1000,
                "deposit_max": 5000,
                "monthly_rent_max": 30,
                "include_loan": True,
                "total_with_loan": 10000
            }
        }


class Residence(BaseModel):
    """현재 거주지 정보"""
    sido: Optional[str] = Field(default=None, max_length=50, description="현재 거주 시/도")
    sigungu: Optional[str] = Field(default=None, max_length=50, description="현재 거주 시/군/구")
    address_detail: Optional[str] = Field(default=None, max_length=500, description="상세 주소")
    duration_months: Optional[int] = Field(default=None, ge=0, description="거주 기간 (개월)")
    move_in_date: Optional[date] = Field(default=None, description="전입신고일")

    class Config:
        json_schema_extra = {
            "example": {
                "sido": "서울특별시",
                "sigungu": "강남구",
                "address_detail": "테헤란로 123 OO아파트",
                "duration_months": 24,
                "move_in_date": "2023-01-15"
            }
        }


class Employment(BaseModel):
    """직장 정보"""
    type: Optional[str] = Field(
        default=None, 
        description="고용 형태 (employed, contract, self_employed, freelancer, job_seeker, student, homemaker, retired)"
    )
    sido: Optional[str] = Field(default=None, max_length=50, description="직장 소재지 시/도")
    sigungu: Optional[str] = Field(default=None, max_length=50, description="직장 소재지 시/군/구")
    duration_months: Optional[int] = Field(default=None, ge=0, description="재직 기간 (개월)")

    class Config:
        json_schema_extra = {
            "example": {
                "type": "employed",
                "sido": "서울특별시",
                "sigungu": "종로구",
                "duration_months": 36
            }
        }


# ========================================
# 프로필 기본 모델
# ========================================

class ProfileBase(BaseModel):
    """프로필 기본 필드 (v5.0 확장)"""
    
    # 기본 정보
    name: str = Field(..., min_length=1, max_length=100, description="이름")
    birth_date: Optional[date] = Field(default=None, description="생년월일")
    phone: Optional[str] = Field(default=None, max_length=20, description="연락처")
    email: Optional[EmailStr] = Field(default=None, description="이메일")
    
    # 가구 정보
    is_household_head: Optional[bool] = Field(default=True, description="세대주 여부")
    all_members_homeless: Optional[bool] = Field(default=True, description="세대원 전원 무주택 여부")
    household_members: Optional[HouseholdMembers] = Field(default_factory=HouseholdMembers, description="가구원 정보")
    marriage_date: Optional[date] = Field(default=None, description="혼인 신고일")
    marital_status: Optional[str] = Field(default="single", description="혼인 상태 (single/married)")
    
    # 소득/자산 정보
    income_level: Optional[int] = Field(default=None, ge=1, le=10, description="소득분위 (1~10)")
    monthly_income: Optional[int] = Field(default=None, ge=0, description="월평균 소득 (만원)")
    total_assets: Optional[int] = Field(default=None, ge=0, description="총 자산 (만원)")
    car_value: Optional[int] = Field(default=0, ge=0, description="자동차 가액 (만원)")
    
    # 예산 범위 (신규)
    budget: Optional[Budget] = Field(default_factory=Budget, description="예산 범위")
    
    # 주택/청약 정보
    housing_status: Optional[str] = Field(default="homeless", description="주택 소유 여부 (homeless/owner/renter)")
    homeless_period_years: Optional[int] = Field(default=None, ge=0, description="무주택 기간 (년)")
    subscription_type: Optional[str] = Field(default="none", description="청약통장 유형")
    subscription_months: Optional[int] = Field(default=None, ge=0, description="청약통장 가입 기간 (개월)")
    subscription_payment_count: Optional[int] = Field(default=None, ge=0, description="청약통장 납입 횟수")
    subscription_balance: Optional[int] = Field(default=None, ge=0, description="청약통장 잔액 (만원)")
    
    # 현재 거주지 (신규)
    residence: Optional[Residence] = Field(default_factory=Residence, description="현재 거주지 정보")
    
    # 희망 지역
    preferred_locations: Optional[PreferredLocations] = Field(default_factory=PreferredLocations, description="희망 거주지 정보")
    
    # 직장 정보 (신규)
    employment: Optional[Employment] = Field(default_factory=Employment, description="직장 정보")
    
    # 특수 자격
    special_categories: List[str] = Field(
        default=[],
        description="특수 자격 카테고리"
    )
    
    # 주소 정보 (기존 호환)
    current_address: Optional[str] = Field(default=None, max_length=500, description="현재 거주지 주소")
    workplace_address: Optional[str] = Field(default=None, max_length=500, description="직장/학교 주소")
    
    # 추가 메모
    notes: Optional[str] = Field(default=None, description="추가 메모")


class ProfileCreate(ProfileBase):
    """프로필 생성 요청"""
    pass


class ProfileUpdate(BaseModel):
    """프로필 수정 요청 (모든 필드 선택적)"""
    
    # 기본 정보
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    birth_date: Optional[date] = None
    phone: Optional[str] = Field(default=None, max_length=20)
    email: Optional[EmailStr] = None
    
    # 가구 정보
    is_household_head: Optional[bool] = None
    all_members_homeless: Optional[bool] = None
    household_members: Optional[HouseholdMembers] = None
    marriage_date: Optional[date] = None
    marital_status: Optional[str] = None
    
    # 소득/자산 정보
    income_level: Optional[int] = Field(default=None, ge=1, le=10)
    monthly_income: Optional[int] = Field(default=None, ge=0)
    total_assets: Optional[int] = Field(default=None, ge=0)
    car_value: Optional[int] = Field(default=None, ge=0)
    
    # 예산 범위
    budget: Optional[Budget] = None
    
    # 주택/청약 정보
    housing_status: Optional[str] = None
    homeless_period_years: Optional[int] = Field(default=None, ge=0)
    subscription_type: Optional[str] = None
    subscription_months: Optional[int] = Field(default=None, ge=0)
    subscription_payment_count: Optional[int] = Field(default=None, ge=0)
    subscription_balance: Optional[int] = Field(default=None, ge=0)
    
    # 현재 거주지
    residence: Optional[Residence] = None
    
    # 희망 지역
    preferred_locations: Optional[PreferredLocations] = None
    
    # 직장 정보
    employment: Optional[Employment] = None
    
    # 특수 자격
    special_categories: Optional[List[str]] = None
    
    # 주소 정보
    current_address: Optional[str] = Field(default=None, max_length=500)
    workplace_address: Optional[str] = Field(default=None, max_length=500)
    
    # 메모
    notes: Optional[str] = None


class ProfileResponse(ProfileBase):
    """프로필 응답"""
    
    id: int = Field(..., description="프로필 ID")
    user_id: Optional[int] = Field(default=None, description="사용자 ID")
    created_at: datetime = Field(..., description="생성일시")
    updated_at: Optional[datetime] = Field(default=None, description="수정일시")
    
    class Config:
        from_attributes = True


class ProfileListResponse(BaseModel):
    """프로필 목록 응답"""
    
    items: List[ProfileResponse]
    total: int = Field(..., description="전체 프로필 수")
    page: int = Field(default=1, ge=1, description="현재 페이지")
    size: int = Field(default=10, ge=1, le=100, description="페이지당 항목 수")


# 기존 코드와 호환을 위한 alias
ProfileList = ProfileListResponse
