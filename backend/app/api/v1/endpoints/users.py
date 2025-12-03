"""
User API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    현재 로그인한 사용자 정보 조회
    """
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    현재 로그인한 사용자 정보 수정
    
    - **name**: 이름
    - **phone**: 연락처
    - **birth_date**: 생년월일
    - **income_level**: 소득분위 (1~10)
    - **household_members**: 가구원 정보
    - **preferred_locations**: 희망 거주지
    - **current_address**: 현재 거주지
    - **workplace_address**: 직장/학교 주소
    """
    update_data = user_update.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        if value is not None:
            # Pydantic 모델을 dict로 변환
            if hasattr(value, "model_dump"):
                value = value.model_dump()
            setattr(current_user, field, value)
    
    await db.commit()
    await db.refresh(current_user)
    
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_user(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    현재 로그인한 사용자 계정 삭제 (비활성화)
    """
    current_user.is_active = False
    await db.commit()
    
    return None


@router.get("/me/profile-completion", response_model=dict)
async def get_profile_completion(
    current_user: User = Depends(get_current_user)
):
    """
    프로필 완성도 조회
    
    매칭에 필요한 필수 정보 입력 여부를 체크합니다.
    """
    checks = {
        "basic_info": bool(current_user.name and current_user.phone),
        "birth_date": bool(current_user.birth_date),
        "income_level": bool(current_user.income_level),
        "household_members": bool(current_user.household_members and current_user.household_members.get("total_count")),
        "preferred_locations": bool(current_user.preferred_locations and current_user.preferred_locations.get("sido_list")),
    }
    
    completed = sum(checks.values())
    total = len(checks)
    
    return {
        "completion_rate": round((completed / total) * 100),
        "completed_items": completed,
        "total_items": total,
        "details": checks,
        "is_ready_for_matching": all([
            checks["basic_info"],
            checks["income_level"],
            checks["household_members"],
            checks["preferred_locations"],
        ])
    }
