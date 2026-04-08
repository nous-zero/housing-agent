"""
공고 분석 API 라우터 (설계서 v3.0 섹션 7.1)

엔드포인트:
- POST /api/announcements/{id}/analyze - 공고 분석
- GET /api/announcements/{id}/analysis - 분석 결과 조회
- POST /api/recommendations - 사용자 맞춤 추천

작성일: 2025-12-17
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

# 서비스 임포트 (실제 경로에 맞게 수정)
# from app.services.announcement_service import AnnouncementAnalysisService
# from app.services.pdf_analysis_service import IntegratedRecommendationService
# from app.core.database import get_db

router = APIRouter(prefix="/api", tags=["분석"])


# ============================================
# 요청/응답 스키마
# ============================================

class AnalyzeRequest(BaseModel):
    pdf_url: Optional[str] = None


class AnalysisResponse(BaseModel):
    source: str  # 'cache', 'hash_match', 'new_analysis'
    result: Optional[Dict[str, Any]]
    cost: float
    tokens: Optional[Dict[str, int]] = None
    error: Optional[str] = None


class UserProfileRequest(BaseModel):
    name: Optional[str] = None
    age: int
    isSingleParent: bool = False
    isMultiChild: bool = False
    minorCount: int = 0
    householdCount: int = 1
    monthlyIncome: float = 0
    totalAssets: float = 0
    carValue: float = 0
    isHomeless: bool = True
    isMarried: bool = False
    marriageYears: Optional[int] = None
    youngestChildAge: Optional[int] = None


class RecommendationResponse(BaseModel):
    user_profile_summary: Dict[str, Any]
    eligible_announcements: List[Dict[str, Any]]
    ineligible_announcements: List[Dict[str, Any]]
    total_eligible: int
    total_checked: int


# ============================================
# 엔드포인트
# ============================================

@router.post("/announcements/{announcement_id}/analyze", response_model=AnalysisResponse)
async def analyze_announcement(
    announcement_id: int,
    request: AnalyzeRequest = None,
    # db: Session = Depends(get_db)
):
    """
    공고 PDF 분석 (설계서 7.1)
    
    - 이미 분석된 공고는 캐시에서 반환 (비용 0)
    - 동일 PDF는 해시 매칭으로 중복 분석 방지
    - 신규 분석 시 Claude Sonnet 4 사용
    """
    # TODO: 실제 DB 연동
    # service = AnnouncementAnalysisService(db)
    # result = await service.analyze_announcement(
    #     announcement_id=announcement_id,
    #     pdf_url=request.pdf_url if request else None
    # )
    # return AnalysisResponse(**result)
    
    return AnalysisResponse(
        source="mock",
        result={"message": "DB 연동 필요"},
        cost=0
    )


@router.get("/announcements/{announcement_id}/analysis")
async def get_analysis_result(
    announcement_id: int,
    # db: Session = Depends(get_db)
):
    """
    분석 결과 조회 (캐시만)
    
    - 분석 완료된 공고만 반환
    - 미분석 공고는 404
    """
    # TODO: 실제 DB 연동
    # service = AnnouncementAnalysisService(db)
    # result = service.get_analysis_result(announcement_id)
    # 
    # if not result:
    #     raise HTTPException(status_code=404, detail="분석 결과 없음")
    # 
    # return result
    
    raise HTTPException(status_code=404, detail="DB 연동 필요")


@router.post("/recommendations", response_model=RecommendationResponse)
async def get_recommendations(profile: UserProfileRequest):
    """
    사용자 맞춤 공고 추천
    
    - 2025년 전세임대 5종 자격조건 매칭
    - 규칙 기반 100% 정확 매칭
    - 우선순위 계산 포함
    """
    from .pdf_analysis_service import IntegratedRecommendationService
    
    service = IntegratedRecommendationService()
    result = service.get_recommendations(profile.dict())
    
    return RecommendationResponse(**result)


@router.get("/analysis/stats")
async def get_analysis_stats(
    # db: Session = Depends(get_db)
):
    """
    분석 통계
    
    - 총 분석 건수
    - 월간 비용
    - 캐시 히트율
    """
    # TODO: 실제 DB 연동
    return {
        "total_analyzed": 0,
        "pending": 0,
        "failed": 0,
        "monthly_cost_usd": 0,
        "cache_hit_rate": 0
    }


# ============================================
# 라우터 등록 (main.py에서 사용)
# ============================================

def include_router(app):
    """
    main.py에서 호출:
    
    ```python
    from app.api.v1.endpoints.analysis import include_router
    include_router(app)
    ```
    """
    app.include_router(router)
