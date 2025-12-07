"""
프로필 API 라우터
- 프로필 CRUD (생성/조회/수정/삭제)
- 실제 DB 연결

📄 파일명: profiles.py
📂 저장 경로: C:\Project\housing-agent\backend\app\api\v1\endpoints\profiles.py

수정일: 2025-12-07
수정내용: 실제 DB 연결 (임시 저장소 제거)
"""

from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models.profile import Profile
from app.schemas.profile_schema import (
    ProfileCreate,
    ProfileUpdate,
    ProfileResponse,
    ProfileListResponse,
)

router = APIRouter()


# ============================================================
# 프로필 생성 (POST /api/v1/profiles)
# ============================================================

@router.post("", response_model=ProfileResponse, status_code=201)
async def create_profile(
    profile_data: ProfileCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    새 프로필 생성
    """
    
    # Pydantic 모델 → dict 변환
    data = profile_data.model_dump()
    
    # 중첩 객체를 dict로 변환
    if data.get('household_members'):
        if hasattr(data['household_members'], 'model_dump'):
            data['household_members'] = data['household_members'].model_dump()
    
    if data.get('preferred_locations'):
        if hasattr(data['preferred_locations'], 'model_dump'):
            data['preferred_locations'] = data['preferred_locations'].model_dump()
    
    # Profile 객체 생성
    new_profile = Profile(**data)
    
    db.add(new_profile)
    await db.commit()
    await db.refresh(new_profile)
    
    return new_profile


# ============================================================
# 프로필 목록 조회 (GET /api/v1/profiles)
# ============================================================

@router.get("", response_model=ProfileListResponse)
async def get_profiles(
    page: int = Query(1, ge=1, description="페이지 번호"),
    size: int = Query(10, ge=1, le=100, description="페이지당 개수"),
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 목록 조회
    """
    
    # 전체 개수
    count_query = select(func.count(Profile.id))
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # 페이지네이션
    offset = (page - 1) * size
    query = select(Profile).order_by(Profile.id.desc()).offset(offset).limit(size)
    result = await db.execute(query)
    profiles = result.scalars().all()
    
    return {
        "items": profiles,
        "total": total,
        "page": page,
        "size": size
    }


# ============================================================
# 프로필 상세 조회 (GET /api/v1/profiles/{profile_id})
# ============================================================

@router.get("/{profile_id}", response_model=ProfileResponse)
async def get_profile(
    profile_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 상세 조회
    """
    
    query = select(Profile).where(Profile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    return profile


# ============================================================
# 프로필 수정 (PUT /api/v1/profiles/{profile_id})
# ============================================================

@router.put("/{profile_id}", response_model=ProfileResponse)
async def update_profile(
    profile_id: int,
    profile_data: ProfileUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 수정 (부분 업데이트 지원)
    """
    
    # 기존 프로필 조회
    query = select(Profile).where(Profile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    # 변경된 필드만 업데이트
    update_data = profile_data.model_dump(exclude_unset=True)
    
    # 중첩 객체 변환
    if 'household_members' in update_data and update_data['household_members']:
        if hasattr(update_data['household_members'], 'model_dump'):
            update_data['household_members'] = update_data['household_members'].model_dump()
    
    if 'preferred_locations' in update_data and update_data['preferred_locations']:
        if hasattr(update_data['preferred_locations'], 'model_dump'):
            update_data['preferred_locations'] = update_data['preferred_locations'].model_dump()
    
    # 필드 업데이트
    for field, value in update_data.items():
        if hasattr(profile, field):
            setattr(profile, field, value)
    
    await db.commit()
    await db.refresh(profile)
    
    return profile


# ============================================================
# 프로필 삭제 (DELETE /api/v1/profiles/{profile_id})
# ============================================================

@router.delete("/{profile_id}", status_code=204)
async def delete_profile(
    profile_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 삭제
    """
    
    query = select(Profile).where(Profile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    await db.delete(profile)
    await db.commit()
    
    return None


# ============================================================
# 프로필 요약 정보 (AI 매칭용)
# ============================================================

@router.get("/{profile_id}/summary")
async def get_profile_summary(
    profile_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 요약 정보 (AI 매칭용)
    """
    
    query = select(Profile).where(Profile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    today = date.today()
    
    # 나이 계산
    age = None
    if profile.birth_date:
        age = today.year - profile.birth_date.year
        if (today.month, today.day) < (profile.birth_date.month, profile.birth_date.day):
            age -= 1
    
    # 가구원 정보
    household = profile.household_members or {}
    total_count = household.get('total_count', 1)
    minor_count = household.get('minor_count', 0)
    
    # 희망 지역
    locations = profile.preferred_locations or {}
    preferred_regions = locations.get('sido_list', [])
    
    # 특수 자격
    special_categories = profile.special_categories or []
    
    # 특별공급 자격 판단
    special_supply = []
    
    if household.get('newlywed_status') or 'newlywed' in special_categories:
        special_supply.append("신혼부부")
    
    if minor_count >= 3 or 'multi_child' in special_categories:
        special_supply.append("다자녀가구")
    
    if household.get('single_parent') or 'single_parent' in special_categories:
        special_supply.append("한부모가족")
    
    if household.get('elderly_parent') or 'elderly_support' in special_categories:
        special_supply.append("노부모부양")
    
    if household.get('has_disabled') or 'disabled' in special_categories:
        special_supply.append("장애인")
    
    if 'youth' in special_categories or (age and 19 <= age <= 39):
        special_supply.append("청년")
    
    if 'senior' in special_categories or (age and age >= 65):
        special_supply.append("고령자")
    
    return {
        "id": profile_id,
        "name": profile.name,
        "age": age,
        "income_level": profile.income_level,
        "housing_status": profile.housing_status,
        "total_household": total_count,
        "minor_count": minor_count,
        "preferred_regions": preferred_regions,
        "special_supply_types": special_supply,
        "is_eligible_basic": (age and age >= 19) and profile.housing_status == 'homeless',
    }
