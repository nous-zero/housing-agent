"""
AI 기반 청약 매칭 서비스
Claude API를 활용한 맞춤 추천
"""

import anthropic
import json
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_

from app.models.announcement import Announcement
from app.core.config import settings


class AIMatcherService:
    """Claude API를 활용한 청약 매칭 서비스"""
    
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    
    async def analyze_eligibility(
        self,
        user_profile: dict,
        announcement: dict
    ) -> dict:
        """사용자 프로필과 공고를 분석하여 자격 여부 판단"""
        
        prompt = f"""
당신은 한국 공공주택 청약 전문가입니다. 
사용자의 프로필과 공고 정보를 분석하여 청약 자격 여부를 판단해주세요.

## 사용자 프로필
- 월 소득: {user_profile.get('monthlyIncome', '미입력')}원
- 총 자산: {user_profile.get('totalAssets', '미입력')}원
- 자동차 보유: {'예' if user_profile.get('hasCar') else '아니오'}
- 자동차 가액: {user_profile.get('carValue', '없음')}원
- 가구원 수: {user_profile.get('householdCount', 1)}명
- 미성년 자녀: {user_profile.get('minorCount', 0)}명
- 65세 이상 부양: {user_profile.get('elderlyCount', 0)}명
- 혼인 여부: {'기혼' if user_profile.get('isMarried') else '미혼'}
- 혼인신고일: {user_profile.get('marriageDate', '미입력')}
- 무주택 여부: {'무주택' if user_profile.get('isHomeless') else '유주택'}
- 무주택 기간: {user_profile.get('homelessPeriodYears', '미입력')}년
- 과거 주택 소유: {'있음' if user_profile.get('hasOwnedHouse') else '없음'}
- 청약통장: {'있음' if user_profile.get('hasSubscriptionAccount') else '없음'}
- 청약통장 종류: {user_profile.get('subscriptionType', '미입력')}
- 청약통장 가입 기간: {user_profile.get('subscriptionStartDate', '미입력')}부터
- 납입 횟수: {user_profile.get('subscriptionPaymentCount', '미입력')}회
- 희망 지역: {', '.join(user_profile.get('preferredLocations', [])) or '미입력'}

## 공고 정보
- 공고명: {announcement.get('title', '')}
- 임대유형: {announcement.get('rental_type', '')}
- 지역: {announcement.get('region_sido', '')} {announcement.get('region_sigungu', '')}
- 접수기간: {announcement.get('apply_start_date', '')} ~ {announcement.get('apply_end_date', '')}
- 공급세대수: {announcement.get('supply_count', '')}세대
- 보증금: {announcement.get('parsed_content', {}).get('rent_deposit', '미정')}원
- 월임대료: {announcement.get('parsed_content', {}).get('monthly_rent', '미정')}원

## 분석 요청
다음 JSON 형식으로 응답해주세요:
{{
    "eligible": true/false,
    "confidence": 0-100,
    "reasons": ["자격 충족/미충족 이유 리스트"],
    "recommendations": ["추천 사항 또는 주의점"],
    "special_supply_types": ["신청 가능한 특별공급 유형"],
    "estimated_score": "예상 가점 (해당 시)",
    "summary": "전체 요약 (2-3문장)"
}}
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            response_text = message.content[0].text
            
            try:
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    result = json.loads(json_str)
                    return {"success": True, "analysis": result}
            except json.JSONDecodeError:
                return {"success": True, "analysis": {"summary": response_text}}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def get_recommendations(
        self,
        db: AsyncSession,
        user_profile: dict,
        limit: int = 5
    ) -> dict:
        """사용자 프로필 기반 맞춤 공고 추천"""
        
        # 희망 지역 가져오기
        preferred_locations = user_profile.get('preferredLocations', [])
        
        # 기본 쿼리: 활성 공고 조회
        query = select(Announcement).where(Announcement.status == "active")
        
        # 희망 지역 필터링
        if preferred_locations:
            location_filters = []
            for loc in preferred_locations:
                parts = loc.split(' ')
                if len(parts) >= 2:
                    sido = parts[0]
                    sigungu = parts[1]
                    # 조건 1: 시군구가 비어있으면 시/도만 일치해도 매칭 (전국/광역 공고)
                    # 조건 2: 시군구가 있으면 시/도 + 시군구 모두 일치해야 매칭
                    location_filters.append(
                        and_(
                            Announcement.region_sido.contains(sido),
                            or_(
                                Announcement.region_sigungu == "",
                                Announcement.region_sigungu == None,
                                Announcement.region_sigungu.contains(sigungu)
                            )
                        )
                    )
                elif len(parts) == 1:
                    sido = parts[0]
                    location_filters.append(Announcement.region_sido.contains(sido))
            
            if location_filters:
                query = query.where(or_(*location_filters))
        
        query = query.order_by(Announcement.apply_end_date.desc()).limit(20)
        
        result = await db.execute(query)
        announcements = result.scalars().all()
        
        if not announcements:
            return {
                "success": True,
                "recommendations": [],
                "message": "희망 지역에 해당하는 공고가 없습니다."
            }
        
        # Claude API로 추천 분석
        prompt = f"""
당신은 한국 공공주택 청약 전문가입니다.
사용자 프로필과 공고 목록을 분석하여 **자격 조건에 맞는 공고만** 추천해주세요.

## 사용자 프로필
- 생년월일: {user_profile.get('birthDate', '미입력')}
- 월 소득: {user_profile.get('monthlyIncome', '미입력')}원
- 총 자산: {user_profile.get('totalAssets', '미입력')}원
- 무주택 여부: {'무주택' if user_profile.get('isHomeless') else '유주택'}
- 가구원 수: {user_profile.get('householdCount', 1)}명
- 미성년 자녀 수: {user_profile.get('minorCount', 0)}명
- 만 65세 이상 부양: {user_profile.get('elderlyCount', 0)}명
- 혼인 여부: {'기혼' if user_profile.get('isMarried') else '미혼'}
- 혼인신고일: {user_profile.get('marriageDate', '미입력')}
- 청약통장: {'있음' if user_profile.get('hasSubscriptionAccount') else '없음'}
- 희망 지역: {', '.join(preferred_locations) or '전체'}

## 임대유형별 자격 조건 (반드시 준수)
1. **청년 전세임대**: 만 19-39세 미혼 무주택 청년 (기혼자는 신청 불가)
2. **신혼부부 전세임대**: 혼인신고일 기준 7년 이내 신혼부부
3. **다자녀 전세임대**: 미성년 자녀 2명 이상 (미성년 자녀가 없으면 신청 불가)
4. **고령자 전세임대**: 만 65세 이상
5. **국민임대**: 무주택 세대구성원, 소득/자산 기준 충족
6. **행복주택**: 청년, 신혼부부, 대학생, 사회초년생 등 계층별 자격
7. **영구임대**: 생계/의료급여 수급자, 국가유공자 등

## 중요 규칙
- 사용자가 자격 조건을 충족하지 못하는 공고는 **절대 추천하지 마세요**
- 기혼자에게 청년 전세임대를 추천하면 안 됩니다
- 미성년 자녀가 없는 사람에게 다자녀 전세임대를 추천하면 안 됩니다
- 자격 조건을 확인할 수 없는 경우, 적합도를 낮게 (50% 이하) 설정하세요

## 공고 목록
"""
        for i, ann in enumerate(announcements[:10]):
            parsed = ann.parsed_content or {}
            prompt += f"""
{i+1}. [{ann.rental_type}] {ann.title}
   - 지역: {ann.region_sido} {ann.region_sigungu}
   - 접수기간: {ann.apply_start_date} ~ {ann.apply_end_date}
   - 보증금: {parsed.get('rent_deposit', '미정')}원 / 월세: {parsed.get('monthly_rent', '미정')}원
"""

        prompt += """

## 요청
위 공고 중 사용자에게 가장 적합한 공고 상위 5개를 선정하고, 
다음 JSON 형식으로 응답해주세요:
{
    "recommendations": [
        {
            "rank": 1,
            "index": 공고번호(1부터),
            "match_score": 0-100,
            "reason": "추천 이유 (1-2문장)"
        }
    ],
    "overall_advice": "전체적인 청약 조언 (2-3문장)"
}
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            response_text = message.content[0].text
            
            try:
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    ai_result = json.loads(json_str)
                    
                    final_recommendations = []
                    for rec in ai_result.get('recommendations', [])[:limit]:
                        idx = rec.get('index', 1) - 1
                        if 0 <= idx < len(announcements):
                            ann = announcements[idx]
                            final_recommendations.append({
                                "id": ann.id,
                                "title": ann.title,
                                "rental_type": ann.rental_type,
                                "region": f"{ann.region_sido} {ann.region_sigungu}".strip(),
                                "apply_end_date": ann.apply_end_date,
                                "match_score": rec.get('match_score', 0),
                                "reason": rec.get('reason', '')
                            })
                    
                    return {
                        "success": True,
                        "recommendations": final_recommendations,
                        "overall_advice": ai_result.get('overall_advice', '')
                    }
            except json.JSONDecodeError:
                pass
            
            # JSON 파싱 실패 시 기본 추천
            basic_recommendations = []
            for ann in announcements[:limit]:
                basic_recommendations.append({
                    "id": ann.id,
                    "title": ann.title,
                    "rental_type": ann.rental_type,
                    "region": f"{ann.region_sido} {ann.region_sigungu}".strip(),
                    "apply_end_date": ann.apply_end_date,
                    "match_score": 70,
                    "reason": "희망 지역 공고"
                })
            
            return {
                "success": True,
                "recommendations": basic_recommendations,
                "overall_advice": response_text[:500] if response_text else ""
            }
                
        except Exception as e:
            # API 에러 시 기본 추천 반환
            basic_recommendations = []
            for ann in announcements[:limit]:
                basic_recommendations.append({
                    "id": ann.id,
                    "title": ann.title,
                    "rental_type": ann.rental_type,
                    "region": f"{ann.region_sido} {ann.region_sigungu}".strip(),
                    "apply_end_date": ann.apply_end_date,
                    "match_score": 50,
                    "reason": "희망 지역 공고"
                })
            
            return {
                "success": False,
                "error": str(e),
                "recommendations": basic_recommendations
            }