"""
profiles_schema.py
공공임대주택 AI 매칭 서비스 - 확장 프로필 스키마

생성일: 2025-12-07
목적: profiles 테이블 32개 컬럼에 맞춘 Pydantic 스키마

적용 방법:
1. 이 파일을 backend/app/schemas/profile.py 에 저장
2. 저장 후 docs/ 폴더에 복사하면 Git 자동 연동됨 (30초 내 Watchdog 감지)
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

    class Config:
        json_schema_extra = {
            "example": {
                "sido_list": ["서울특별시", "경기도"],
                "sigungu_list": ["강남구", "성남시"],
                "dong_list": [],
                "priority_order": [1, 2],
                "max_commute_time": 60,
                "prefer_subway": True,
                "exclude_areas": []
            }
        }


# ========================================
# 프로필 기본 모델
# ========================================

class ProfileBase(BaseModel):
    """프로필 기본 필드"""
    
    # 기본 정보
    name: str = Field(..., min_length=1, max_length=100, description="이름")
    birth_date: Optional[date] = Field(default=None, description="생년월일")
    phone: Optional[str] = Field(default=None, max_length=20, description="연락처")
    email: Optional[EmailStr] = Field(default=None, description="이메일")
    
    # 주소 정보
    current_address: Optional[str] = Field(default=None, max_length=500, description="현재 거주지 주소")
    workplace_address: Optional[str] = Field(default=None, max_length=500, description="직장/학교 주소")
    
    # 소득/자산 정보
    income_level: Optional[int] = Field(default=None, ge=1, le=10, description="소득분위 (1~10)")
    monthly_income: Optional[int] = Field(default=None, ge=0, description="월평균 소득 (만원)")
    total_assets: Optional[int] = Field(default=None, ge=0, description="총 자산 (만원)")
    
    # 주택 관련
    housing_status: Optional[str] = Field(
        default="homeless", 
        description="주택 소유 여부 (homeless/owner/renter)"
    )
    subscription_months: Optional[int] = Field(
        default=None, 
        ge=0, 
        description="청약통장 가입 기간 (개월)"
    )
    
    # 가구원 정보 (JSONB)
    household_members: Optional[HouseholdMembers] = Field(
        default_factory=HouseholdMembers,
        description="가구원 정보"
    )
    
    # 혼인 정보
    marriage_date: Optional[date] = Field(default=None, description="혼인 신고일")
    
    # 희망 지역 (JSONB)
    preferred_locations: Optional[PreferredLocations] = Field(
        default_factory=PreferredLocations,
        description="희망 거주지 정보"
    )
    
    # 특수 자격
    special_categories: List[str] = Field(
        default=[],
        description="특수 자격 카테고리 (newlywed, single_parent, multi_child, elderly_support, disabled, veteran, youth, senior)"
    )
    
    # 추가 메모
    notes: Optional[str] = Field(default=None, description="추가 메모")


class ProfileCreate(ProfileBase):
    """프로필 생성 요청"""
    pass


class ProfileUpdate(BaseModel):
    """프로필 수정 요청 (모든 필드 선택적)"""
    
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    birth_date: Optional[date] = None
    phone: Optional[str] = Field(default=None, max_length=20)
    email: Optional[EmailStr] = None
    current_address: Optional[str] = Field(default=None, max_length=500)
    workplace_address: Optional[str] = Field(default=None, max_length=500)
    income_level: Optional[int] = Field(default=None, ge=1, le=10)
    monthly_income: Optional[int] = Field(default=None, ge=0)
    total_assets: Optional[int] = Field(default=None, ge=0)
    housing_status: Optional[str] = None
    subscription_months: Optional[int] = Field(default=None, ge=0)
    household_members: Optional[HouseholdMembers] = None
    marriage_date: Optional[date] = None
    preferred_locations: Optional[PreferredLocations] = None
    special_categories: Optional[List[str]] = None
    notes: Optional[str] = None


class ProfileResponse(ProfileBase):
    """프로필 응답"""
    
    id: int = Field(..., description="프로필 ID")
    user_id: Optional[int] = Field(default=None, description="사용자 ID")
    created_at: datetime = Field(..., description="생성일시")
    updated_at: Optional[datetime] = Field(default=None, description="수정일시")
    
    class Config:
        from_attributes = True  # SQLAlchemy 모델 호환
        json_schema_extra = {
            "example": {
                "id": 1,
                "user_id": 1,
                "name": "홍길동",
                "birth_date": "1990-01-15",
                "phone": "010-1234-5678",
                "email": "hong@example.com",
                "current_address": "서울특별시 강남구 테헤란로 123",
                "workplace_address": "서울특별시 종로구 세종대로 209",
                "income_level": 4,
                "monthly_income": 350,
                "total_assets": 5000,
                "housing_status": "homeless",
                "subscription_months": 36,
                "household_members": {
                    "total_count": 3,
                    "minor_count": 1,
                    "newlywed_status": True
                },
                "marriage_date": "2023-03-15",
                "preferred_locations": {
                    "sido_list": ["서울특별시", "경기도"],
                    "max_commute_time": 60
                },
                "special_categories": ["newlywed", "youth"],
                "notes": "첫째 아이 출산 예정",
                "created_at": "2025-12-07T10:00:00",
                "updated_at": "2025-12-07T12:30:00"
            }
        }


class ProfileListResponse(BaseModel):
    """프로필 목록 응답"""
    
    items: List[ProfileResponse]
    total: int = Field(..., description="전체 프로필 수")
    page: int = Field(default=1, ge=1, description="현재 페이지")
    size: int = Field(default=10, ge=1, le=100, description="페이지당 항목 수")
    
    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 15,
                "page": 1,
                "size": 10
            }
        }


# ========================================
# AI 매칭용 요약 스키마
# ========================================

class ProfileSummaryForAI(BaseModel):
    """AI 추천 시 사용할 프로필 요약"""
    
    id: int
    name: str
    age: Optional[int] = Field(default=None, description="계산된 나이")
    income_level: Optional[int] = None
    housing_status: str = "homeless"
    is_newlywed: bool = False
    is_single_parent: bool = False
    is_multi_child: bool = False  # 3자녀 이상
    is_youth: bool = False  # 19~39세
    is_senior: bool = False  # 65세 이상
    has_elderly_parent: bool = False
    has_disabled: bool = False
    total_household: int = 1
    minor_count: int = 0
    preferred_regions: List[str] = []
    
    @classmethod
    def from_profile(cls, profile: ProfileResponse) -> "ProfileSummaryForAI":
        """ProfileResponse에서 AI용 요약 생성"""
        
        # 나이 계산
        age = None
        if profile.birth_date:
            today = date.today()
            age = today.year - profile.birth_date.year
            if today.month < profile.birth_date.month or \
               (today.month == profile.birth_date.month and today.day < profile.birth_date.day):
                age -= 1
        
        household = profile.household_members or HouseholdMembers()
        locations = profile.preferred_locations or PreferredLocations()
        special = profile.special_categories or []
        
        return cls(
            id=profile.id,
            name=profile.name,
            age=age,
            income_level=profile.income_level,
            housing_status=profile.housing_status or "homeless",
            is_newlywed=household.newlywed_status or "newlywed" in special,
            is_single_parent=household.single_parent or "single_parent" in special,
            is_multi_child=household.minor_count >= 3 or "multi_child" in special,
            is_youth="youth" in special or (age and 19 <= age <= 39),
            is_senior="senior" in special or (age and age >= 65),
            has_elderly_parent=household.elderly_parent or "elderly_support" in special,
            has_disabled=household.has_disabled or "disabled" in special,
            total_household=household.total_count,
            minor_count=household.minor_count,
            preferred_regions=locations.sido_list,
        )

# 기존 코드와 호환을 위한 alias
ProfileList = ProfileListResponse