"""
AI 매칭 API 엔드포인트
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from pydantic import BaseModel

from app.core.database import get_db
from app.models.announcement import Announcement
from app.services.ai_matcher import AIMatcherService


router = APIRouter(prefix="/ai", tags=["AI 매칭"])


# ============ Pydantic 스키마 ============

class UserProfile(BaseModel):
    """사용자 프로필"""
    name: Optional[str] = None
    monthlyIncome: Optional[str] = None
    totalAssets: Optional[str] = None
    hasCar: Optional[bool] = False
    carValue: Optional[str] = None
    householdCount: Optional[int] = 1
    minorCount: Optional[int] = 0
    elderlyCount: Optional[int] = 0
    isMarried: Optional[bool] = False
    marriageDate: Optional[str] = None
    isHomeless: Optional[bool] = True
    homelessPeriodYears: Optional[str] = None
    hasOwnedHouse: Optional[bool] = False
    hasSubscriptionAccount: Optional[bool] = False
    subscriptionType: Optional[str] = None
    subscriptionStartDate: Optional[str] = None
    subscriptionPaymentCount: Optional[str] = None
    preferredLocations: Optional[List[str]] = []
    currentAddress: Optional[str] = None
    workplaceAddress: Optional[str] = None


class EligibilityRequest(BaseModel):
    """자격 분석 요청"""
    profile: UserProfile
    announcement_id: int


class RecommendationRequest(BaseModel):
    """추천 요청"""
    profile: UserProfile
    limit: Optional[int] = 5


# ============ API 엔드포인트 ============

@router.post("/analyze", summary="청약 자격 분석")
async def analyze_eligibility(
    request: EligibilityRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    사용자 프로필과 특정 공고에 대한 청약 자격을 AI로 분석합니다.
    
    - **profile**: 사용자 프로필 정보
    - **announcement_id**: 분석할 공고 ID
    """
    # 공고 조회
    result = await db.execute(
        select(Announcement).where(Announcement.id == request.announcement_id)
    )
    announcement = result.scalar_one_or_none()
    
    if not announcement:
        raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다")
    
    # 공고 정보를 dict로 변환
    announcement_dict = {
        "id": announcement.id,
        "title": announcement.title,
        "rental_type": announcement.rental_type,
        "region_sido": announcement.region_sido,
        "region_sigungu": announcement.region_sigungu,
        "apply_start_date": announcement.apply_start_date,
        "apply_end_date": announcement.apply_end_date,
        "supply_count": announcement.supply_count,
        "parsed_content": announcement.parsed_content or {}
    }
    
    # AI 분석
    ai_service = AIMatcherService()
    analysis_result = await ai_service.analyze_eligibility(
        user_profile=request.profile.model_dump(),
        announcement=announcement_dict
    )
    
    return analysis_result


@router.post("/recommend", summary="맞춤 공고 추천")
async def get_recommendations(
    request: RecommendationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    사용자 프로필 기반으로 맞춤 공고를 AI가 추천합니다.
    
    - **profile**: 사용자 프로필 정보
    - **limit**: 추천 공고 수 (기본 5개)
    """
    ai_service = AIMatcherService()
    recommendations = await ai_service.get_recommendations(
        db=db,
        user_profile=request.profile.model_dump(),
        limit=request.limit
    )
    
    return recommendations


@router.get("/health", summary="AI 서비스 상태 확인")
async def health_check():
    """AI 서비스 상태를 확인합니다."""
    try:
        ai_service = AIMatcherService()
        return {"status": "healthy", "message": "AI 서비스가 정상 작동 중입니다"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}