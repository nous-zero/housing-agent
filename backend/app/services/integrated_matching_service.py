"""
공고 크롤러 + PDF 분석 통합 서비스

1. LH 청약사이트에서 공고 목록 수집
2. 각 공고의 PDF 다운로드
3. Claude AI로 PDF 분석
4. 구조화된 데이터 DB 저장
5. 사용자 프로필과 정확한 매칭

작성일: 2025-12-17
"""

import asyncio
import httpx
import json
import re
from datetime import datetime, date
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

# PDF 분석기 임포트
from pdf_analyzer import PDFAnalyzer, EligibilityMatcher, AnnouncementDataStore


# ============================================
# 1. LH 공고 크롤러
# ============================================

class LHAnnouncementCrawler:
    """LH 청약플러스 공고 크롤러"""
    
    def __init__(self):
        self.base_url = "https://apply.lh.or.kr"
        self.api_url = "https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancList.do"
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json, text/html, */*",
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancList.do"
        }
        
        # 임대유형 코드
        self.rental_type_codes = {
            "07": "국민임대",
            "08": "공공임대",
            "09": "영구임대",
            "10": "행복주택",
            "17": "전세임대",
            "26": "매입임대"
        }
    
    async def get_announcement_list(self, 
                                    rental_type: str = None,
                                    status: str = "접수",
                                    page: int = 1,
                                    page_size: int = 50) -> List[Dict]:
        """공고 목록 조회"""
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # POST 데이터 구성
                data = {
                    "pageIndex": page,
                    "pageSize": page_size,
                    "srchPanSs": status,  # 접수, 마감, 전체
                    "uppAisTpCd": "06" if rental_type in ["국민임대", "행복주택", "영구임대", "공공임대"] else "13"
                }
                
                if rental_type:
                    for code, name in self.rental_type_codes.items():
                        if name == rental_type:
                            data["aisTpCd"] = code
                            break
                
                response = await client.post(
                    self.api_url,
                    data=data,
                    headers=self.headers
                )
                
                if response.status_code == 200:
                    return self._parse_announcement_list(response.text)
                else:
                    print(f"[LHCrawler] 응답 에러: {response.status_code}")
                    return []
                    
        except Exception as e:
            print(f"[LHCrawler] 에러: {e}")
            return []
    
    def _parse_announcement_list(self, html: str) -> List[Dict]:
        """HTML에서 공고 목록 파싱"""
        announcements = []
        
        # panId 추출 패턴
        pan_id_pattern = r"panId=(\d+)"
        title_pattern = r'class="tit"[^>]*>([^<]+)</a>'
        
        # 간단한 파싱 (실제로는 BeautifulSoup 사용 권장)
        pan_ids = re.findall(pan_id_pattern, html)
        
        for pan_id in set(pan_ids):
            announcements.append({
                "pan_id": pan_id,
                "source": "LH",
                "crawled_at": datetime.now().isoformat()
            })
        
        return announcements
    
    def get_pdf_download_url(self, pan_id: str) -> str:
        """공고 PDF 다운로드 URL 생성"""
        # LH 공고문 PDF는 보통 첨부파일로 제공
        return f"{self.base_url}/lhapply/apply/wt/wrtanc/selectWrtancAttachFileDown.do?panId={pan_id}&fileSeq=1"
    
    def get_detail_url(self, pan_id: str) -> str:
        """공고 상세 페이지 URL"""
        return f"{self.base_url}/lhapply/apply/wt/wrtanc/selectWrtancInfo.do?panId={pan_id}&ccrCnntSysDsCd=03&uppAisTpCd=13&aisTpCd=17&mi=1026"


# ============================================
# 2. 전세임대 공고 데이터 (수동 입력 - 실제 공고문 기반)
# ============================================

# 2025년 전세임대 공고 자격조건 (공고문에서 추출)
JEONSE_RENTAL_ELIGIBILITY_2025 = {
    "청년": {
        "announcement_info": {
            "title": "2025년 청년 전세임대 1순위 입주자 수시모집",
            "pan_id": "2015122300019142"
        },
        "rental_type": {
            "main_type": "전세임대",
            "sub_type": "청년"
        },
        "eligibility": {
            "target_description": "만 19세 이상 39세 이하 무주택 청년",
            "age_min": 19,
            "age_max": 39,
            "marital_status": "미혼",
            "minor_children_min": None,
            "is_homeless_required": True,
            "special_categories": ["대학생", "취업준비생", "청년"]
        },
        "income_criteria": {
            "percentile": 100,
            "percentile_description": "도시근로자 월평균소득 100% 이하",
            "priority_rules": {
                "1순위": "수급자, 한부모가족, 차상위계층",
                "2순위": "소득 50% 이하",
                "3순위": "소득 100% 이하"
            }
        },
        "asset_criteria": {
            "total_asset_max": 19600,
            "car_value_max": 2499,
            "asset_description": "총자산 1.96억원 이하, 자동차 2,499만원 이하"
        },
        "schedule": {
            "apply_start_date": "2025-01-01",
            "apply_end_date": "2025-12-31",
            "is_ongoing": True,
            "schedule_description": "수시모집 (상시접수)"
        },
        "support_amount": {
            "seoul_metropolitan": 15000,
            "metropolitan_city": 12000,
            "other_regions": 10000,
            "support_description": "수도권 1.5억, 광역시 1.2억, 기타 1억"
        },
        "rental_conditions": {
            "deposit_rate": 2,
            "monthly_rent_rate_min": 1.0,
            "monthly_rent_rate_max": 2.0,
            "rental_period_years": 6,
            "renewal_count": 2
        }
    },
    
    "신혼부부_I": {
        "announcement_info": {
            "title": "2025년 신혼·신생아 전세임대 I 입주자 수시모집",
            "pan_id": "2015122300017958"
        },
        "rental_type": {
            "main_type": "전세임대",
            "sub_type": "신혼부부 I"
        },
        "eligibility": {
            "target_description": "혼인 7년 이내 신혼부부 또는 6세 이하 자녀가 있는 한부모가족",
            "age_min": None,
            "age_max": None,
            "marital_status": "혼인7년이내",
            "marital_status_or_single_parent_with_child_under_6": True,  # 한부모+6세이하 자녀
            "minor_children_min": None,
            "child_age_max_for_single_parent": 6,  # 한부모의 경우 6세 이하 자녀 필요
            "is_homeless_required": True,
            "special_categories": ["신혼부부", "예비신혼부부", "한부모가족(6세이하)"]
        },
        "income_criteria": {
            "percentile": 70,
            "dual_income_percentile": 100,
            "percentile_description": "도시근로자 월평균소득 70% 이하 (맞벌이 100%)",
            "priority_rules": {
                "1순위": "수급자, 한부모가족, 신생아(2년이내 출산)",
                "2순위": "소득 50% 이하",
                "3순위": "소득 70% 이하"
            }
        },
        "asset_criteria": {
            "total_asset_max": 36100,
            "car_value_max": 3708,
            "asset_description": "총자산 3.61억원 이하, 자동차 3,708만원 이하"
        },
        "schedule": {
            "apply_start_date": "2025-01-01",
            "apply_end_date": "2025-12-31",
            "is_ongoing": True
        },
        "support_amount": {
            "seoul_metropolitan": 24000,
            "metropolitan_city": 16000,
            "other_regions": 13000
        }
    },
    
    "신혼부부_II": {
        "announcement_info": {
            "title": "2025년 신혼·신생아 전세임대 II 입주자 수시모집",
            "pan_id": "2015122300017959"
        },
        "rental_type": {
            "main_type": "전세임대",
            "sub_type": "신혼부부 II"
        },
        "eligibility": {
            "target_description": "혼인 7년 이내 신혼부부 (소득 100-120%)",
            "marital_status": "혼인7년이내",
            "is_homeless_required": True,
            "special_categories": ["신혼부부", "예비신혼부부"]
        },
        "income_criteria": {
            "percentile": 100,
            "dual_income_percentile": 120,
            "percentile_description": "도시근로자 월평균소득 100% 이하 (맞벌이 120%)"
        },
        "asset_criteria": {
            "total_asset_max": 36100,
            "car_value_max": 3708
        },
        "schedule": {
            "is_ongoing": True
        },
        "support_amount": {
            "seoul_metropolitan": 24000,
            "metropolitan_city": 16000,
            "other_regions": 13000
        }
    },
    
    "다자녀": {
        "announcement_info": {
            "title": "2025 다자녀 전세임대 입주자 수시모집 공고",
            "pan_id": "2015122300017957"
        },
        "rental_type": {
            "main_type": "전세임대",
            "sub_type": "다자녀"
        },
        "eligibility": {
            "target_description": "미성년 자녀 2명 이상인 무주택세대구성원",
            "age_min": None,
            "age_max": None,
            "marital_status": "무관",
            "minor_children_min": 2,
            "minor_children_description": "미성년 자녀(만 19세 미만) 2명 이상",
            "is_homeless_required": True,
            "special_categories": ["다자녀", "한부모가족"]
        },
        "income_criteria": {
            "percentile": 70,
            "percentile_description": "도시근로자 월평균소득 70% 이하",
            "priority_rules": {
                "1순위": "수급자, 한부모가족, 차상위계층",
                "2순위": "소득 50% 이하",
                "3순위": "소득 70% 이하"
            }
        },
        "asset_criteria": {
            "total_asset_max": 36100,
            "car_value_max": 3708,
            "asset_description": "총자산 3.61억원 이하, 자동차 3,708만원 이하"
        },
        "schedule": {
            "apply_start_date": "2025-01-01",
            "apply_end_date": "2025-12-31",
            "is_ongoing": True,
            "schedule_description": "수시모집 (상시접수)"
        },
        "supply_info": {
            "total_units": None,
            "regions": ["전국"],
            "housing_size_max": 85,
            "housing_type": "전세 또는 보증부월세 주택"
        },
        "support_amount": {
            "seoul_metropolitan": 15500,
            "metropolitan_city": 12000,
            "other_regions": 10500,
            "additional_per_child": 2000,
            "support_description": "수도권 1.55억, 광역시 1.2억, 기타 1.05억 (자녀 2명 초과시 1인당 2천만원 추가)"
        },
        "rental_conditions": {
            "deposit_rate": 2,
            "monthly_rent_rate_min": 1.0,
            "monthly_rent_rate_max": 2.0,
            "rental_period_years": 20,
            "renewal_count": 9,
            "rental_description": "최장 20년 (2년 단위 9회 재계약)"
        },
        "priority_supply": {
            "has_priority": True,
            "priority_categories": [
                {"priority": 1, "category": "생계·의료수급자", "requirements": "국민기초생활보장법상 수급자"},
                {"priority": 1, "category": "한부모가족", "requirements": "한부모가족지원법상 한부모가족"},
                {"priority": 1, "category": "차상위계층", "requirements": "국민기초생활보장법상 차상위계층"},
                {"priority": 2, "category": "소득 50% 이하", "requirements": "도시근로자 월평균소득 50% 이하"},
                {"priority": 3, "category": "소득 70% 이하", "requirements": "도시근로자 월평균소득 70% 이하"}
            ]
        },
        "documents_required": [
            "주민등록등본",
            "가족관계증명서",
            "소득증명서 (건강보험자격득실확인서)",
            "무주택세대구성원 확약서",
            "개인정보수집이용동의서"
        ]
    },
    
    "고령자": {
        "announcement_info": {
            "title": "2025년 고령자 전세임대 입주자 수시모집",
            "pan_id": "2015122300017960"
        },
        "rental_type": {
            "main_type": "전세임대",
            "sub_type": "고령자"
        },
        "eligibility": {
            "target_description": "만 65세 이상 무주택 고령자",
            "age_min": 65,
            "age_max": None,
            "marital_status": "무관",
            "is_homeless_required": True,
            "special_categories": ["고령자", "노인"]
        },
        "income_criteria": {
            "percentile": 100,
            "percentile_description": "도시근로자 월평균소득 100% 이하"
        },
        "asset_criteria": {
            "total_asset_max": 36100,
            "car_value_max": 3708
        },
        "schedule": {
            "is_ongoing": True
        },
        "support_amount": {
            "seoul_metropolitan": 15000,
            "metropolitan_city": 12000,
            "other_regions": 10000
        }
    }
}


# ============================================
# 3. 통합 매칭 서비스
# ============================================

class IntegratedMatchingService:
    """PDF 기반 정확한 매칭 서비스"""
    
    def __init__(self):
        # 사전 정의된 전세임대 자격조건 데이터 로드
        self.jeonse_data = JEONSE_RENTAL_ELIGIBILITY_2025
    
    def get_all_eligible_announcements(self, user_profile: Dict) -> List[Dict]:
        """사용자에게 적합한 모든 공고 조회"""
        
        results = []
        
        print(f"\n{'='*60}")
        print(f"[IntegratedMatchingService] 사용자 프로필 분석")
        print(f"{'='*60}")
        print(f"  이름: {user_profile.get('name', 'N/A')}")
        print(f"  나이: {user_profile.get('age')}세")
        print(f"  미성년 자녀: {user_profile.get('minorCount', 0)}명")
        print(f"  한부모: {'예' if user_profile.get('isSingleParent') else '아니오'}")
        print(f"  혼인상태: {'기혼' if user_profile.get('isMarried') else '미혼'}")
        
        # 각 전세임대 유형별 매칭 검사
        for type_name, announcement_data in self.jeonse_data.items():
            matcher = EligibilityMatcher(announcement_data)
            match_result = matcher.match(user_profile)
            
            results.append({
                "type": type_name,
                "announcement": announcement_data,
                "match_result": match_result
            })
        
        return results
    
    def get_recommendations(self, user_profile: Dict) -> Dict:
        """최종 추천 결과 생성"""
        
        all_matches = self.get_all_eligible_announcements(user_profile)
        
        # 신청 가능한 공고 필터링
        eligible = [m for m in all_matches if m['match_result']['eligible']]
        ineligible = [m for m in all_matches if not m['match_result']['eligible']]
        
        # 우선순위별 정렬
        eligible.sort(key=lambda x: (
            x['match_result'].get('priority_level') or 99,
            -x['match_result']['match_score']
        ))
        
        # AI 조언 생성
        advice = self._generate_advice(user_profile, eligible, ineligible)
        
        return {
            "user_profile": {
                "name": user_profile.get('name'),
                "age": user_profile.get('age'),
                "minor_count": user_profile.get('minorCount', 0),
                "is_single_parent": user_profile.get('isSingleParent', False),
                "household_count": user_profile.get('householdCount', 1)
            },
            "eligible_announcements": [
                {
                    "type": m['type'],
                    "title": m['announcement']['announcement_info']['title'],
                    "pan_id": m['announcement']['announcement_info'].get('pan_id'),
                    "match_score": m['match_result']['match_score'],
                    "priority_level": m['match_result'].get('priority_level'),
                    "recommendation": m['match_result']['recommendation'],
                    "matched_conditions": m['match_result']['matched_conditions']
                }
                for m in eligible
            ],
            "ineligible_announcements": [
                {
                    "type": m['type'],
                    "title": m['announcement']['announcement_info']['title'],
                    "recommendation": m['match_result']['recommendation'],
                    "failed_conditions": m['match_result']['failed_conditions']
                }
                for m in ineligible
            ],
            "advice": advice,
            "total_eligible": len(eligible),
            "total_checked": len(all_matches)
        }
    
    def _generate_advice(self, profile: Dict, eligible: List, ineligible: List) -> str:
        """AI 조언 생성"""
        
        name = profile.get('name', '고객')
        age = profile.get('age', 0)
        minor_count = profile.get('minorCount', 0)
        is_single_parent = profile.get('isSingleParent', False)
        household_count = profile.get('householdCount', 1)
        
        advice_parts = []
        
        # 기본 정보
        family_type = ""
        if is_single_parent:
            family_type = "한부모가정"
        elif minor_count >= 2:
            family_type = f"다자녀가정({minor_count}명)"
        
        advice_parts.append(
            f"{name}님은 {age}세 {household_count}인 가구 {family_type}으로서"
        )
        
        # 신청 가능 공고 안내
        if eligible:
            best = eligible[0]
            advice_parts.append(
                f" **{best['announcement']['rental_type']['sub_type']} 전세임대**에서 "
                f"{'1순위 우선공급 대상' if best['match_result'].get('priority_level') == 1 else '신청 가능'}입니다."
            )
            
            # 추가 신청 가능 공고
            if len(eligible) > 1:
                other_types = [m['type'] for m in eligible[1:]]
                advice_parts.append(f" 추가로 {', '.join(other_types)} 전세임대도 신청 가능합니다.")
        
        # 신청 불가 사유
        if ineligible:
            reasons = []
            for m in ineligible:
                if m['match_result']['failed_conditions']:
                    reason = m['match_result']['failed_conditions'][0]['message']
                    reasons.append(f"{m['type']}({reason})")
            
            if reasons:
                advice_parts.append(f" 다만, {', '.join(reasons[:2])}은 조건에 해당되지 않습니다.")
        
        # 추천 행동
        if eligible:
            advice_parts.append(
                " 소득 및 자산 기준을 사전에 확인하시고, "
                "수시모집 공고에 신청하시기 바랍니다."
            )
        
        return "".join(advice_parts)


# ============================================
# 테스트
# ============================================

def test_matching():
    """매칭 테스트"""
    
    # 박정훈님 프로필
    profile = {
        "name": "박정훈",
        "age": 48,
        "isSingleParent": True,
        "isMultiChild": True,
        "minorCount": 3,
        "householdCount": 4,
        "monthlyIncome": 250,
        "totalAssets": 10000,
        "carValue": 500,
        "isHomeless": True,
        "isMarried": False
    }
    
    service = IntegratedMatchingService()
    result = service.get_recommendations(profile)
    
    print(f"\n{'='*60}")
    print(f"📋 최종 추천 결과")
    print(f"{'='*60}")
    
    print(f"\n✅ 신청 가능 공고 ({result['total_eligible']}개):")
    for ann in result['eligible_announcements']:
        priority = f" [⭐ {ann['priority_level']}순위]" if ann['priority_level'] else ""
        print(f"  - {ann['title']}{priority}")
        print(f"    점수: {ann['match_score']}점")
        print(f"    {ann['recommendation']}")
        for cond in ann['matched_conditions'][:3]:
            print(f"      • {cond['message']}")
    
    print(f"\n❌ 신청 불가 공고 ({len(result['ineligible_announcements'])}개):")
    for ann in result['ineligible_announcements']:
        print(f"  - {ann['title']}")
        print(f"    {ann['recommendation']}")
    
    print(f"\n💡 AI 조언:")
    print(f"  {result['advice']}")
    
    return result


if __name__ == "__main__":
    test_matching()
