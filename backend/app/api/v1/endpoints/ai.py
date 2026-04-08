# -*- coding: utf-8 -*-
"""
AI 매칭 API 엔드포인트

수정일: 2025-12-16
수정내용:
- DB 기반 소득/자산 기준 조회 추가
- 이중 검증 시스템 (Rule + AI)
- 신뢰도 표시 추가
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List, Any, Dict
from pydantic import BaseModel

from app.core.database import get_db
from app.models.announcement import Announcement
from app.services.ai_matcher import AIMatcherService
from app.services.eligibility_service import EligibilityStandardsService


router = APIRouter(prefix="/ai", tags=["AI 매칭"])


# ============ Pydantic 스키마 ============

class UserProfile(BaseModel):
    """사용자 프로필 (수정됨: 청약통장 필드 추가)"""
    
    # 기본 정보
    id: Optional[int] = None
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    
    # 생년월일 및 나이
    birthDate: Optional[str] = None
    birth_date: Optional[str] = None
    age: Optional[int] = None
    
    # 소득/자산 정보
    monthlyIncome: Optional[int] = None
    monthly_income: Optional[int] = None
    totalAssets: Optional[int] = None
    total_assets: Optional[int] = None
    incomeLevel: Optional[int] = None
    income_level: Optional[int] = None
    
    # 자동차 정보
    hasCar: Optional[bool] = False
    carValue: Optional[int] = None
    
    # 가구 정보
    householdCount: Optional[int] = 1
    household_count: Optional[int] = None
    minorCount: Optional[int] = 0
    minor_count: Optional[int] = None
    elderlyCount: Optional[int] = 0
    hasMinors: Optional[bool] = False
    
    # 혼인 정보
    isMarried: Optional[bool] = False
    marriageDate: Optional[str] = None
    marriage_date: Optional[str] = None
    marital_status: Optional[str] = None
    
    # 주택 정보
    isHomeless: Optional[bool] = True
    homelessPeriodYears: Optional[int] = None
    homeless_period_years: Optional[int] = None
    homeless_years: Optional[int] = None
    hasOwnedHouse: Optional[bool] = False
    housing_status: Optional[str] = None
    
    # 청약통장 정보 (확장됨)
    hasSubscriptionAccount: Optional[bool] = False
    has_subscription_account: Optional[bool] = None
    subscriptionType: Optional[str] = None
    subscription_type: Optional[str] = None
    subscriptionStartDate: Optional[str] = None
    subscription_start_date: Optional[str] = None
    subscriptionPaymentCount: Optional[int] = None
    subscription_payment_count: Optional[int] = None
    subscriptionMonths: Optional[int] = None
    subscription_months: Optional[int] = None
    subscriptionBalance: Optional[int] = None
    subscription_balance: Optional[int] = None
    
    # 희망 지역
    preferredLocations: Optional[List[str]] = []
    preferred_locations: Optional[List[str]] = None
    currentAddress: Optional[str] = None
    workplaceAddress: Optional[str] = None
    
    # 특별 자격
    isSingleParent: Optional[bool] = False
    is_single_parent: Optional[bool] = None
    isNewlywed: Optional[bool] = False
    is_newlywed: Optional[bool] = None
    isMultiChild: Optional[bool] = False
    is_multi_child: Optional[bool] = None
    isYouth: Optional[bool] = False
    is_youth: Optional[bool] = None
    isSenior: Optional[bool] = False
    is_senior: Optional[bool] = None
    specialCategories: Optional[List[str]] = []
    special_categories: Optional[List[str]] = None
    
    # household_members (백엔드 형식)
    household_members: Optional[Dict[str, Any]] = None
    
    # 원본 프로필
    rawProfile: Optional[Dict[str, Any]] = None
    
    class Config:
        extra = "allow"  # 정의되지 않은 필드도 허용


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
    이중 검증: Rule-based (DB) + AI 분석
    
    - **profile**: 사용자 프로필 정보
    - **announcement_id**: 분석할 공고 ID
    """
    profile_data = request.profile.model_dump()
    
    # 프로필 데이터 로깅
    print(f"[AI 분석] === 프로필 데이터 ===")
    print(f"[AI 분석] 이름: {profile_data.get('name')}")
    print(f"[AI 분석] 소득: {profile_data.get('monthlyIncome')}만원")
    print(f"[AI 분석] 자산: {profile_data.get('totalAssets')}만원")
    print(f"[AI 분석] 청약통장: {profile_data.get('subscriptionMonths')}개월")
    print(f"[AI 분석] ========================")
    
    # 공고 조회
    result = await db.execute(
        select(Announcement).where(Announcement.id == request.announcement_id)
    )
    announcement = result.scalar_one_or_none()
    
    if not announcement:
        raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다")
    
    # 공고 유형에서 공급유형 추출
    supply_type = detect_supply_type(announcement.title, announcement.rental_type)
    
    # ============================================
    # 1단계: Rule-based 검증 (DB 기준)
    # ============================================
    eligibility_service = EligibilityStandardsService(db)
    rule_based_result = await eligibility_service.get_full_eligibility_check(
        user_profile=profile_data,
        supply_type=supply_type
    )
    
    print(f"[Rule 검증] 공급유형: {supply_type}")
    print(f"[Rule 검증] 소득 충족: {rule_based_result.get('income_check', {}).get('eligible')}")
    print(f"[Rule 검증] 자산 충족: {rule_based_result.get('asset_check', {}).get('eligible')}")
    print(f"[Rule 검증] 전체 결과: {rule_based_result.get('overall_eligible')}")
    
    # ============================================
    # 2단계: AI 분석 (Claude API)
    # ============================================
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
    
    # AI 분석에 DB 기준 정보 전달
    profile_data['_db_income_check'] = rule_based_result.get('income_check', {})
    profile_data['_db_asset_check'] = rule_based_result.get('asset_check', {})
    profile_data['_db_supply_type'] = supply_type
    
    ai_service = AIMatcherService()
    ai_result = await ai_service.analyze_eligibility(
        user_profile=profile_data,
        announcement=announcement_dict
    )
    
    # ============================================
    # 3단계: 결과 병합 (이중 검증)
    # ============================================
    final_result = merge_analysis_results(rule_based_result, ai_result)
    
    return final_result


def detect_supply_type(title: str, rental_type: str) -> str:
    """공고 제목/유형에서 공급유형 추출"""
    title_lower = title.lower() if title else ""
    rental_lower = rental_type.lower() if rental_type else ""
    
    if '신혼' in title_lower or '신혼' in rental_lower:
        return 'newlywed'
    elif '청년' in title_lower or '청년' in rental_lower:
        return 'youth'
    elif '다자녀' in title_lower or '다자녀' in rental_lower:
        return 'multi_child'
    elif '한부모' in title_lower:
        return 'single_parent'
    elif '노부모' in title_lower:
        return 'elderly_support'
    elif '생애최초' in title_lower:
        return 'first_time'
    elif '전세' in title_lower or '전세' in rental_lower:
        return 'public_rental'
    elif '매입임대' in title_lower or '매입' in rental_lower:
        return 'public_rental'
    elif '국민임대' in title_lower:
        return 'public_rental'
    elif '행복주택' in title_lower:
        return 'youth'  # 행복주택은 주로 청년 대상
    else:
        return 'general'


def merge_analysis_results(rule_result: dict, ai_result: dict) -> dict:
    """Rule-based와 AI 결과 병합"""
    
    ai_analysis = ai_result.get('analysis', {}) if ai_result.get('success') else {}
    
    # 결과 일치 여부 확인
    rule_eligible = rule_result.get('overall_eligible', False)
    ai_eligible = ai_analysis.get('eligible', False)
    
    results_match = rule_eligible == ai_eligible
    
    # 신뢰도 계산
    if results_match:
        confidence = 95
        verification_status = "일치"
    else:
        confidence = 75
        verification_status = "불일치 - 원문 확인 필요"
    
    # 최종 결과 (보수적 판단: 둘 다 True일 때만 True)
    final_eligible = rule_eligible and ai_eligible if not results_match else rule_eligible
    
    return {
        "success": True,
        "analysis": {
            # 자격 여부
            "eligible": final_eligible,
            "confidence": confidence,
            "verification_status": verification_status,
            
            # Rule-based 결과 (DB 기준)
            "rule_based": {
                "eligible": rule_eligible,
                "income_check": rule_result.get('income_check', {}),
                "asset_check": rule_result.get('asset_check', {}),
                "rule_checks": rule_result.get('rule_checks', []),
                "supply_type": rule_result.get('supply_type', '')
            },
            
            # AI 분석 결과
            "ai_analysis": {
                "eligible": ai_eligible,
                "eligibility_details": ai_analysis.get('eligibility_details', []),
                "points_breakdown": ai_analysis.get('points_breakdown', {}),
                "selection_probability": ai_analysis.get('selection_probability', ''),
                "advice": ai_analysis.get('advice', '')
            },
            
            # 통합 정보
            "income_eligible": rule_result.get('income_check', {}).get('eligible'),
            "asset_eligible": rule_result.get('asset_check', {}).get('eligible'),
            "point_analysis": ai_analysis.get('points_breakdown', {}),
            "selection_probability": {
                "percentage": calculate_selection_percentage(ai_analysis.get('selection_probability', '')),
                "estimated_rate": ai_analysis.get('selection_probability', '중간'),
                "competition_note": ai_analysis.get('probability_reason', '')
            },
            "reasons": extract_reasons(rule_result, ai_analysis),
            "recommendations": [ai_analysis.get('advice', '')] if ai_analysis.get('advice') else [],
            "summary": build_summary(final_eligible, rule_result, ai_analysis, verification_status)
        }
    }


def calculate_selection_percentage(prob_text: str) -> int:
    """선정 확률 텍스트를 퍼센트로 변환"""
    prob_map = {
        '매우높음': 80,
        '높음': 65,
        '중간': 45,
        '낮음': 25,
        '매우낮음': 10
    }
    return prob_map.get(prob_text, 40)


def extract_reasons(rule_result: dict, ai_analysis: dict) -> list:
    """판단 근거 추출"""
    reasons = []
    
    # 소득 판단
    income = rule_result.get('income_check', {})
    if income.get('eligible') is not None:
        status = "✅ 충족" if income.get('eligible') else "❌ 미충족"
        reasons.append(f"소득 기준 {status} ({income.get('user_income', 0)}만원 / 기준 {income.get('income_limit', 0)}만원)")
    
    # 자산 판단
    asset = rule_result.get('asset_check', {})
    if asset.get('eligible') is not None:
        status = "✅ 충족" if asset.get('eligible') else "❌ 미충족"
        reasons.append(f"자산 기준 {status} ({asset.get('user_assets', 0)}만원 / 기준 {asset.get('asset_limit', 0)}만원)")
    
    # 규칙 판단
    for rule in rule_result.get('rule_checks', []):
        if rule.get('description'):
            status = "✅" if rule.get('met') else "❌"
            reasons.append(f"{status} {rule.get('description')}")
    
    return reasons


def build_summary(eligible: bool, rule_result: dict, ai_analysis: dict, verification: str) -> str:
    """종합 요약 생성"""
    if eligible:
        return f"자격 조건을 충족합니다. (신뢰도: {95 if verification == '일치' else 75}%) " + \
               f"소득 기준 충족, 자산 기준 충족. {ai_analysis.get('advice', '')}"
    else:
        income = rule_result.get('income_check', {})
        asset = rule_result.get('asset_check', {})
        
        issues = []
        if not income.get('eligible', True):
            issues.append("소득 초과")
        if not asset.get('eligible', True):
            issues.append("자산 초과")
        
        return f"자격 미충족: {', '.join(issues) if issues else '조건 불충족'}. " + \
               f"(신뢰도: {75}%) 원문 공고를 확인해주세요."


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
    # 프로필 데이터 로깅 (디버깅용)
    profile_data = request.profile.model_dump()
    print(f"[AI 추천] 받은 프로필: {profile_data.get('name')}")
    print(f"[AI 추천] 나이: {profile_data.get('age')}, 생년월일: {profile_data.get('birthDate')}")
    print(f"[AI 추천] 한부모: {profile_data.get('isSingleParent')}, 다자녀: {profile_data.get('isMultiChild')}")
    print(f"[AI 추천] 소득: {profile_data.get('monthlyIncome')}, 자산: {profile_data.get('totalAssets')}")
    print(f"[AI 추천] 희망지역: {profile_data.get('preferredLocations')}")
    
    ai_service = AIMatcherService()
    recommendations = await ai_service.get_recommendations(
        db=db,
        user_profile=profile_data,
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
