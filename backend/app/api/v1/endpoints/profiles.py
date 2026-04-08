"""
프로필 API 라우터
- 프로필 CRUD (생성/조회/수정/삭제)
- 중복 체크 (user_id 또는 phone 기준)
- 실제 DB 연결

📄 파일명: profiles.py
📂 저장 경로: C:\Project\housing-agent\backend\app\api\v1\endpoints\profiles.py

수정일: 2025-12-16
수정내용: 
- user_id 기반 프로필 조회/저장 추가
- GET /profiles/me (본인 프로필 조회)
- 프로필 저장 시 user_id 자동 연결
"""

from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.core.database import get_db
from app.core.security import get_current_user_id, get_current_user_id_required
from app.models.profile import Profile
from app.schemas.profile_schema import (
    ProfileCreate,
    ProfileUpdate,
    ProfileResponse,
    ProfileListResponse,
)

router = APIRouter()


# ============================================================
# 내 프로필 조회 (GET /api/v1/profiles/me) - 토큰 기반
# ============================================================

@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    user_id: int = Depends(get_current_user_id_required),
    db: AsyncSession = Depends(get_db)
):
    """
    현재 로그인한 사용자의 프로필 조회 (토큰 필수)
    """
    query = select(Profile).where(Profile.user_id == user_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다. 먼저 프로필을 등록해주세요.")
    
    return profile


# ============================================================
# 내 가점 계산 (GET /api/v1/profiles/me/points) - 토큰 기반
# ============================================================

def calculate_homeless_points(years: int) -> dict:
    """
    무주택 기간 가점 계산 (최대 32점)
    """
    if years is None or years < 0:
        return {"points": 0, "max": 32, "description": "미설정"}
    
    points_table = [
        (1, 2), (2, 4), (3, 6), (4, 8), (5, 10),
        (6, 12), (7, 14), (8, 16), (9, 18), (10, 20),
        (11, 22), (12, 24), (13, 26), (14, 28), (15, 32)
    ]
    
    points = 0
    for threshold, pts in points_table:
        if years >= threshold:
            points = pts
        else:
            break
    
    if years >= 15:
        points = 32
    
    description = f"{years}년" if years > 0 else "1년 미만"
    return {"points": points, "max": 32, "years": years, "description": description}


def calculate_dependent_points(total_count: int, include_self: bool = True) -> dict:
    """
    부양가족 수 가점 계산 (최대 35점)
    """
    dependents = max(0, total_count - 1) if include_self else total_count
    
    points_table = {0: 5, 1: 10, 2: 15, 3: 20, 4: 25, 5: 30}
    
    if dependents >= 6:
        points = 35
    else:
        points = points_table.get(dependents, 5)
    
    description = f"{dependents}명" if dependents > 0 else "본인만"
    return {"points": points, "max": 35, "dependents": dependents, "description": description}


def calculate_subscription_points(months: int) -> dict:
    """
    청약통장 가입 기간 가점 계산 (최대 17점)
    """
    if months is None or months < 0:
        return {"points": 0, "max": 17, "description": "미가입"}
    
    if months < 6:
        points = 1
    elif months < 12:
        points = 2
    else:
        years = months // 12
        points = min(2 + years, 17)
    
    if months >= 180:
        points = 17
    
    years = months // 12
    remaining_months = months % 12
    if years > 0:
        description = f"{years}년 {remaining_months}개월" if remaining_months > 0 else f"{years}년"
    else:
        description = f"{months}개월"
    
    return {"points": points, "max": 17, "months": months, "description": description}


@router.get("/me/points")
async def get_my_points(
    user_id: int = Depends(get_current_user_id_required),
    db: AsyncSession = Depends(get_db)
):
    """
    현재 로그인한 사용자의 가점 계산 (토큰 필수)
    """
    query = select(Profile).where(Profile.user_id == user_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다.")
    
    household = profile.household_members or {}
    total_count = household.get('total_count', 1)
    
    homeless_points = calculate_homeless_points(profile.homeless_period_years)
    dependent_points = calculate_dependent_points(total_count)
    subscription_points = calculate_subscription_points(profile.subscription_months)
    
    total_points = homeless_points["points"] + dependent_points["points"] + subscription_points["points"]
    max_points = 84
    
    return {
        "profile_id": profile.id,
        "name": profile.name,
        "homeless_period": homeless_points,
        "dependents": dependent_points,
        "subscription": subscription_points,
        "total_points": total_points,
        "max_points": max_points,
        "percentage": round((total_points / max_points) * 100, 1)
    }


# ============================================================
# 연락처로 프로필 조회 (GET /api/v1/profiles/by-phone/{phone})
# ============================================================

@router.get("/by-phone/{phone}", response_model=ProfileResponse)
async def get_profile_by_phone(
    phone: str,
    db: AsyncSession = Depends(get_db)
):
    """
    연락처로 프로필 조회 (중복 체크용)
    """
    # 연락처 정규화 (하이픈 제거)
    normalized_phone = phone.replace("-", "").replace(" ", "")
    
    query = select(Profile).where(
        or_(
            Profile.phone == phone,
            Profile.phone == normalized_phone
        )
    )
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    return profile


# ============================================================
# 이메일로 프로필 조회 (GET /api/v1/profiles/by-email/{email})
# ============================================================

@router.get("/by-email/{email}", response_model=ProfileResponse)
async def get_profile_by_email(
    email: str,
    db: AsyncSession = Depends(get_db)
):
    """
    이메일로 프로필 조회 (로그인 사용자 프로필 로드용)
    """
    query = select(Profile).where(Profile.email == email)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    return profile


# ============================================================
# 프로필 생성 또는 업데이트 (POST /api/v1/profiles)
# - user_id로 기존 프로필 확인 (우선)
# - 없으면 phone으로 확인
# - 둘 다 없으면 새로 생성
# ============================================================

@router.post("", response_model=ProfileResponse, status_code=201)
async def create_or_update_profile(
    profile_data: ProfileCreate,
    user_id: Optional[int] = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 생성 또는 업데이트 (Upsert)
    - 로그인 상태면 user_id로 기존 프로필 확인
    - user_id로 없으면 phone으로 확인
    - 둘 다 없으면 새로 생성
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
    
    existing_profile = None
    
    # 📌 1순위: user_id로 기존 프로필 확인 (로그인 상태)
    if user_id:
        query = select(Profile).where(Profile.user_id == user_id)
        result = await db.execute(query)
        existing_profile = result.scalar_one_or_none()
    
    # 📌 2순위: phone으로 기존 프로필 확인
    if not existing_profile and data.get('phone'):
        phone = data['phone'].replace("-", "").replace(" ", "")
        query = select(Profile).where(
            or_(
                Profile.phone == data['phone'],
                Profile.phone == phone
            )
        )
        result = await db.execute(query)
        existing_profile = result.scalar_one_or_none()
    
    if existing_profile:
        # ✅ 기존 프로필 업데이트
        for field, value in data.items():
            if hasattr(existing_profile, field) and value is not None:
                setattr(existing_profile, field, value)
        
        # 🔒 user_id 연결 (아직 연결 안 되어 있으면)
        if user_id and not existing_profile.user_id:
            existing_profile.user_id = user_id
        
        await db.commit()
        await db.refresh(existing_profile)
        return existing_profile
    else:
        # ✅ 새 프로필 생성
        # 🔒 user_id 자동 연결
        if user_id:
            data['user_id'] = user_id
        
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


# ============================================================
# 프로필 가점 계산 (GET /api/v1/profiles/{profile_id}/points)
# ============================================================

@router.get("/{profile_id}/points")
async def get_profile_points(
    profile_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    프로필 가점 계산 (청약 가점제 기준)
    """
    query = select(Profile).where(Profile.id == profile_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="프로필을 찾을 수 없습니다")
    
    household = profile.household_members or {}
    total_count = household.get('total_count', 1)
    
    homeless_points = calculate_homeless_points(profile.homeless_period_years)
    dependent_points = calculate_dependent_points(total_count)
    subscription_points = calculate_subscription_points(profile.subscription_months)
    
    total_points = homeless_points["points"] + dependent_points["points"] + subscription_points["points"]
    max_points = 84
    
    return {
        "profile_id": profile_id,
        "name": profile.name,
        "homeless_period": homeless_points,
        "dependents": dependent_points,
        "subscription": subscription_points,
        "total_points": total_points,
        "max_points": max_points,
        "percentage": round((total_points / max_points) * 100, 1)
    }
