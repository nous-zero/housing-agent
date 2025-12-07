"""
확장된 프로필 API 라우터
- 프로필 CRUD (생성/조회/수정/삭제)
- 확장된 20개 필드 지원

📄 파일명: profiles.py
📂 저장 경로: C:\Project\housing-agent\backend\app\api\v1\endpoints\
📍 전체 경로: C:\Project\housing-agent\backend\app\api\v1\endpoints\profiles.py

작성일: 2025-12-06
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.extended_profile import ExtendedProfile
from app.schemas.profile_schema import (
    ProfileCreate,
    ProfileUpdate,
    ProfileResponse,
    ProfileList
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
    
    - **name**: 이름 (필수)
    - **birth_date**: 생년월일 (필수)
    - **residence_region**: 거주 시도 (필수)
    - 기타 확장 필드는 선택 사항
    """
    
    # children_info를 dict 리스트로 변환
    children_data = []
    if profile_data.children_info:
        for child in profile_data.children_info:
            children_data.append({
                "birth_date": child.birth_date.isoformat(),
                "is_adopted": child.is_adopted
            })
    
    # 프로필 객체 생성
    new_profile = ExtendedProfile(
        name=profile_data.name,
        birth_date=profile_data.birth_date,
        residence_region=profile_data.residence_region,
        residence_district=profile_data.residence_district,
        residence_start_date=profile_data.residence_start_date,
        
        is_homeless=profile_data.is_homeless,
        spouse_is_homeless=profile_data.spouse_is_homeless,
        homeless_start_date=profile_data.homeless_start_date,
        
        is_householder=profile_data.is_householder,
        marital_status=profile_data.marital_status.value if profile_data.marital_status else "SINGLE",
        marriage_date=profile_data.marriage_date,
        household_members=profile_data.household_members,
        children_info=children_data,
        has_elderly_parent=profile_data.has_elderly_parent,
        elderly_parent_care_start=profile_data.elderly_parent_care_start,
        
        monthly_income=profile_data.monthly_income,
        spouse_monthly_income=profile_data.spouse_monthly_income,
        is_dual_income=profile_data.is_dual_income,
        total_assets=profile_data.total_assets,
        car_value=profile_data.car_value,
        
        subscription_start_date=profile_data.subscription_start_date,
        subscription_deposit_count=profile_data.subscription_deposit_count,
        
        is_welfare_recipient=profile_data.is_welfare_recipient,
        is_disabled=profile_data.is_disabled,
        disability_grade=profile_data.disability_grade,
        
        preferred_housing_types=profile_data.preferred_housing_types or [],
        preferred_regions=profile_data.preferred_regions or [],
        max_deposit=profile_data.max_deposit,
        max_monthly_rent=profile_data.max_monthly_rent,
    )
    
    db.add(new_profile)
    await db.commit()
    await db.refresh(new_profile)
    
    return new_profile


# ============================================================
# 프로필 목록 조회 (GET /api/v1/profiles)
# ============================================================

@router.get("", response_model=ProfileList)
async def get_profiles(
    skip: int = Query(0, ge=0, description="건너뛸 개수"),
    limit: int = Query(10, ge=1, le=100, description="조회 개수"),
    region: Optional[str] = Query(None, description="거주 지역 필터"),
    marital_status: Optional[str] = Query(None, description="혼인상태 필터"),
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 목록 조회
    
    - **skip**: 페이지네이션 오프셋
    - **limit**: 페이지당 개수 (최대 100)
    - **region**: 거주 지역 필터 (예: 서울특별시)
    - **marital_status**: 혼인상태 필터 (SINGLE/MARRIED/DIVORCED/WIDOWED/ENGAGED)
    """
    
    query = select(ExtendedProfile)
    
    # 필터 적용
    if region:
        query = query.where(ExtendedProfile.residence_region == region)
    if marital_status:
        query = query.where(ExtendedProfile.marital_status == marital_status)
    
    # 총 개수 조회
    count_query = select(ExtendedProfile)
    if region:
        count_query = count_query.where(ExtendedProfile.residence_region == region)
    if marital_status:
        count_query = count_query.where(ExtendedProfile.marital_status == marital_status)
    
    count_result = await db.execute(count_query)
    total = len(count_result.scalars().all())
    
    # 페이지네이션 적용
    query = query.offset(skip).limit(limit).order_by(ExtendedProfile.id.desc())
    result = await db.execute(query)
    profiles = result.scalars().all()
    
    return ProfileList(total=total, items=profiles)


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
    
    - **profile_id**: 프로필 ID
    """
    
    query = select(ExtendedProfile).where(ExtendedProfile.id == profile_id)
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
    
    - **profile_id**: 프로필 ID
    - 수정할 필드만 전송하면 됨
    """
    
    # 기존 프로필 조회
    query = select(ExtendedProfile).where(ExtendedProfile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    # 변경된 필드만 업데이트
    update_data = profile_data.model_dump(exclude_unset=True)
    
    # marital_status가 Enum이면 문자열로 변환
    if "marital_status" in update_data and update_data["marital_status"]:
        update_data["marital_status"] = update_data["marital_status"].value
    
    # children_info 변환
    if "children_info" in update_data and update_data["children_info"]:
        children_data = []
        for child in update_data["children_info"]:
            if hasattr(child, "birth_date"):
                children_data.append({
                    "birth_date": child.birth_date.isoformat(),
                    "is_adopted": child.is_adopted
                })
            else:
                children_data.append(child)
        update_data["children_info"] = children_data
    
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
    
    - **profile_id**: 프로필 ID
    """
    
    # 기존 프로필 조회
    query = select(ExtendedProfile).where(ExtendedProfile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    await db.delete(profile)
    await db.commit()
    
    return None


# ============================================================
# 프로필 요약 정보 조회 (GET /api/v1/profiles/{profile_id}/summary)
# ============================================================

@router.get("/{profile_id}/summary")
async def get_profile_summary(
    profile_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 요약 정보 조회 (매칭용)
    
    - 나이, 무주택 기간, 청약통장 정보 등 계산된 값 반환
    """
    
    from datetime import date
    
    query = select(ExtendedProfile).where(ExtendedProfile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    # 나이 계산
    today = date.today()
    birth = profile.birth_date
    age = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    
    # 무주택 기간 계산 (개월)
    homeless_months = 0
    if profile.homeless_start_date:
        start = profile.homeless_start_date
        homeless_months = (today.year - start.year) * 12 + (today.month - start.month)
    
    # 청약통장 가입 기간 계산 (개월)
    subscription_months = 0
    if profile.subscription_start_date:
        start = profile.subscription_start_date
        subscription_months = (today.year - start.year) * 12 + (today.month - start.month)
    
    # 거주 기간 계산 (개월)
    residence_months = 0
    if profile.residence_start_date:
        start = profile.residence_start_date
        residence_months = (today.year - start.year) * 12 + (today.month - start.month)
    
    # 자녀 수 계산
    children_count = len(profile.children_info) if profile.children_info else 0
    
    # 가구 총 소득
    household_income = (profile.monthly_income or 0) + (profile.spouse_monthly_income or 0)
    
    # 특별공급 자격 판단
    special_supply = []
    
    # 신혼부부
    if profile.marriage_date:
        marriage_years = (today - profile.marriage_date).days / 365.25
        if marriage_years <= 7:
            special_supply.append("신혼부부")
    
    # 다자녀
    if children_count >= 3:
        special_supply.append("다자녀가구")
    
    # 노부모부양
    if profile.has_elderly_parent and profile.elderly_parent_care_start:
        care_years = (today - profile.elderly_parent_care_start).days / 365.25
        if care_years >= 3 and profile.is_householder:
            special_supply.append("노부모부양")
    
    # 기초수급자
    if profile.is_welfare_recipient:
        special_supply.append("기초수급자")
    
    # 장애인
    if profile.is_disabled:
        special_supply.append("장애인")
    
    return {
        "id": profile.id,
        "name": profile.name,
        "age": age,
        "is_adult": age >= 19,
        "residence": f"{profile.residence_region} {profile.residence_district or ''}".strip(),
        "residence_months": residence_months,
        "is_homeless": profile.is_homeless and (profile.spouse_is_homeless or True),
        "homeless_months": homeless_months,
        "marital_status": profile.marital_status,
        "household_members": profile.household_members,
        "children_count": children_count,
        "household_income": household_income,
        "is_dual_income": profile.is_dual_income,
        "total_assets": profile.total_assets,
        "car_value": profile.car_value,
        "subscription_months": subscription_months,
        "subscription_deposit_count": profile.subscription_deposit_count,
        "special_supply_types": special_supply,
        "is_eligible_basic": age >= 19 and profile.is_homeless,
    }
