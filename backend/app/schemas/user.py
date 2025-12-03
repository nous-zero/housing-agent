"""
User Pydantic schemas for request/response validation.
"""
from datetime import datetime, date
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field


# === 가구원 정보 ===
class HouseholdMembers(BaseModel):
    total_count: int = Field(default=1, ge=1, description="총 가구원 수")
    minor_count: int = Field(default=0, ge=0, description="미성년자 수")
    newlywed_status: bool = Field(default=False, description="신혼부부 여부")
    elderly_parent: bool = Field(default=False, description="노령 부모 동거 여부")
    pregnant_count: int = Field(default=0, ge=0, description="임신 중인 태아 수")


# === 희망 거주지 ===
class PreferredLocations(BaseModel):
    sido_list: List[str] = Field(default=[], description="희망 시/도 목록")
    sigungu_list: List[str] = Field(default=[], description="희망 시/군/구 목록")
    dong_list: List[str] = Field(default=[], description="희망 읍/면/동 목록")
    priority_order: List[int] = Field(default=[], description="지역 우선순위")
    max_commute_time: Optional[int] = Field(default=None, description="최대 허용 통근시간 (분)")
    prefer_subway: bool = Field(default=False, description="지하철역 인근 선호")
    exclude_areas: List[str] = Field(default=[], description="제외할 지역 목록")


# === 사용자 기본 ===
class UserBase(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)


# === 회원가입 요청 ===
class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=100)
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "name": "홍길동",
                "phone": "010-1234-5678",
                "password": "securepassword123"
            }
        }


# === 프로필 업데이트 ===
class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    birth_date: Optional[date] = None
    income_level: Optional[int] = Field(default=None, ge=1, le=10)
    household_members: Optional[HouseholdMembers] = None
    preferred_locations: Optional[PreferredLocations] = None
    current_address: Optional[str] = Field(default=None, max_length=500)
    workplace_address: Optional[str] = Field(default=None, max_length=500)


# === 사용자 응답 ===
class UserResponse(UserBase):
    id: int
    birth_date: Optional[date] = None
    income_level: Optional[int] = None
    household_members: Optional[HouseholdMembers] = None
    preferred_locations: Optional[PreferredLocations] = None
    current_address: Optional[str] = None
    workplace_address: Optional[str] = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# === 간단한 사용자 정보 ===
class UserSimple(BaseModel):
    id: int
    email: EmailStr
    name: str
    
    class Config:
        from_attributes = True
