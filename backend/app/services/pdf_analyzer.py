"""
PDF 공고문 분석 시스템
- LH 청약사이트에서 PDF 다운로드
- Claude AI로 공고문 분석
- 구조화된 자격조건 데이터 추출
- DB 저장

작성일: 2025-12-17
"""

import anthropic
import httpx
import base64
import json
import re
import os
from datetime import datetime, date
from typing import Optional, Dict, List, Any
from pathlib import Path


# ============================================
# 1. PDF 다운로드 모듈
# ============================================

class PDFDownloader:
    """LH 청약사이트에서 PDF 공고문 다운로드"""
    
    def __init__(self, save_dir: str = "./pdfs"):
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(exist_ok=True)
        self.base_url = "https://apply.lh.or.kr"
        
        # LH 사이트 접속용 헤더
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/pdf,*/*",
            "Referer": "https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancList.do"
        }
    
    async def download_pdf(self, pdf_url: str, filename: str) -> Optional[str]:
        """PDF 파일 다운로드"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(pdf_url, headers=self.headers, follow_redirects=True)
                
                if response.status_code == 200:
                    filepath = self.save_dir / filename
                    with open(filepath, 'wb') as f:
                        f.write(response.content)
                    print(f"[PDFDownloader] 다운로드 완료: {filepath}")
                    return str(filepath)
                else:
                    print(f"[PDFDownloader] 다운로드 실패: {response.status_code}")
                    return None
        except Exception as e:
            print(f"[PDFDownloader] 에러: {e}")
            return None
    
    def get_pdf_url_from_announcement(self, pan_id: str) -> str:
        """공고 ID로 PDF URL 생성"""
        # LH 공고문 PDF URL 패턴
        return f"{self.base_url}/lhapply/apply/wt/wrtanc/selectWrtancPdfDown.do?panId={pan_id}"


# ============================================
# 2. Claude AI PDF 분석 모듈
# ============================================

class PDFAnalyzer:
    """Claude AI를 사용한 PDF 공고문 분석"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(api_key=api_key)
        
        # 분석 프롬프트 템플릿
        self.analysis_prompt = """
당신은 한국 공공임대주택 공고문 분석 전문가입니다.
이 PDF 공고문을 분석하여 아래 JSON 형식으로 정확하게 추출해주세요.

**중요: 공고문에 명시된 내용만 추출하고, 추측하지 마세요.**

추출할 정보:

```json
{
  "announcement_info": {
    "title": "공고 제목",
    "announcement_number": "공고번호 (예: 제2025-123호)",
    "announcement_date": "공고일 (YYYY-MM-DD)",
    "organization": "공급기관 (예: LH한국토지주택공사)"
  },
  
  "rental_type": {
    "main_type": "임대유형 (전세임대/매입임대/국민임대/행복주택/영구임대/공공임대)",
    "sub_type": "세부유형 (청년/신혼부부/다자녀/고령자/일반 등)",
    "supply_type": "공급유형 (수시모집/정기모집/예비입주자모집)"
  },
  
  "eligibility": {
    "target_description": "대상자 설명 (원문 그대로)",
    "age_min": null,
    "age_max": null,
    "marital_status": "혼인상태 요건 (미혼/기혼/무관/혼인7년이내 등)",
    "minor_children_min": null,
    "minor_children_description": "자녀 요건 설명",
    "is_homeless_required": true,
    "homeless_period_years": null,
    "special_categories": ["해당되는 특별 카테고리 목록"]
  },
  
  "income_criteria": {
    "percentile": null,
    "percentile_description": "소득기준 설명 (예: 도시근로자 월평균소득 70% 이하)",
    "dual_income_percentile": null,
    "priority_rules": {
      "1순위": "1순위 소득기준",
      "2순위": "2순위 소득기준",
      "3순위": "3순위 소득기준"
    }
  },
  
  "asset_criteria": {
    "total_asset_max": null,
    "car_value_max": null,
    "asset_description": "자산기준 설명"
  },
  
  "schedule": {
    "apply_start_date": "YYYY-MM-DD 또는 null",
    "apply_end_date": "YYYY-MM-DD 또는 null",
    "is_ongoing": false,
    "document_submission_start": "YYYY-MM-DD 또는 null",
    "document_submission_end": "YYYY-MM-DD 또는 null",
    "result_announcement_date": "YYYY-MM-DD 또는 null",
    "schedule_description": "일정 설명"
  },
  
  "supply_info": {
    "total_units": null,
    "regions": ["공급 지역 목록"],
    "housing_size_max": null,
    "housing_type": "주택유형 (아파트/다세대/단독주택 등)"
  },
  
  "support_amount": {
    "seoul_metropolitan": null,
    "metropolitan_city": null,
    "other_regions": null,
    "additional_per_child": null,
    "support_description": "지원금액 설명"
  },
  
  "rental_conditions": {
    "deposit_rate": null,
    "monthly_rent_rate": null,
    "rental_period_years": null,
    "renewal_count": null,
    "rental_description": "임대조건 설명"
  },
  
  "priority_supply": {
    "has_priority": true,
    "priority_categories": [
      {
        "priority": 1,
        "category": "우선공급 카테고리명",
        "requirements": "요건 설명",
        "supply_ratio": "공급비율 (%)"
      }
    ]
  },
  
  "documents_required": [
    "필요 서류 목록"
  ],
  
  "contact_info": {
    "department": "담당부서",
    "phone": "연락처",
    "website": "관련 웹사이트"
  },
  
  "notes": [
    "기타 중요 사항"
  ]
}
```

**추출 규칙:**
1. 숫자는 단위 없이 순수 숫자로 (예: "70%" → 70, "3.61억원" → 36100)
2. 날짜는 YYYY-MM-DD 형식
3. 확인되지 않은 정보는 null로 표시
4. 금액은 만원 단위로 통일 (예: 1.5억 → 15000)
5. 원문의 표현을 최대한 보존

JSON만 출력하세요. 다른 설명은 불필요합니다.
"""
    
    def analyze_pdf_file(self, pdf_path: str) -> Dict[str, Any]:
        """PDF 파일을 분석하여 구조화된 데이터 추출"""
        
        # PDF 파일 읽기 및 base64 인코딩
        with open(pdf_path, 'rb') as f:
            pdf_data = base64.standard_b64encode(f.read()).decode('utf-8')
        
        print(f"[PDFAnalyzer] PDF 분석 시작: {pdf_path}")
        
        try:
            # Claude API 호출 (PDF 직접 분석)
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=8000,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "document",
                                "source": {
                                    "type": "base64",
                                    "media_type": "application/pdf",
                                    "data": pdf_data
                                }
                            },
                            {
                                "type": "text",
                                "text": self.analysis_prompt
                            }
                        ]
                    }
                ]
            )
            
            response_text = message.content[0].text
            
            # JSON 추출
            result = self._extract_json(response_text)
            
            if result:
                print(f"[PDFAnalyzer] 분석 완료!")
                return result
            else:
                print(f"[PDFAnalyzer] JSON 파싱 실패")
                return {"error": "JSON 파싱 실패", "raw_response": response_text}
                
        except Exception as e:
            print(f"[PDFAnalyzer] API 에러: {e}")
            return {"error": str(e)}
    
    def analyze_pdf_bytes(self, pdf_bytes: bytes) -> Dict[str, Any]:
        """PDF 바이트 데이터를 직접 분석"""
        
        pdf_data = base64.standard_b64encode(pdf_bytes).decode('utf-8')
        
        print(f"[PDFAnalyzer] PDF 바이트 분석 시작 ({len(pdf_bytes)} bytes)")
        
        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=8000,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "document",
                                "source": {
                                    "type": "base64",
                                    "media_type": "application/pdf",
                                    "data": pdf_data
                                }
                            },
                            {
                                "type": "text",
                                "text": self.analysis_prompt
                            }
                        ]
                    }
                ]
            )
            
            response_text = message.content[0].text
            result = self._extract_json(response_text)
            
            if result:
                print(f"[PDFAnalyzer] 분석 완료!")
                return result
            else:
                return {"error": "JSON 파싱 실패", "raw_response": response_text}
                
        except Exception as e:
            print(f"[PDFAnalyzer] API 에러: {e}")
            return {"error": str(e)}
    
    def _extract_json(self, text: str) -> Optional[Dict]:
        """텍스트에서 JSON 추출"""
        
        # 1. 코드 블록 제거
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # 2. JSON 시작/끝 찾기
        json_start = text.find('{')
        json_end = text.rfind('}') + 1
        
        if json_start != -1 and json_end > json_start:
            try:
                return json.loads(text[json_start:json_end])
            except json.JSONDecodeError as e:
                print(f"[PDFAnalyzer] JSON 디코딩 에러: {e}")
                return None
        
        return None


# ============================================
# 3. 자격 매칭 엔진 (규칙 기반)
# ============================================

class EligibilityMatcher:
    """PDF 분석 데이터 기반 규칙 매칭 (AI 추측 X)"""
    
    def __init__(self, announcement_data: Dict[str, Any]):
        self.data = announcement_data
        self.eligibility = announcement_data.get('eligibility', {})
        self.income_criteria = announcement_data.get('income_criteria', {})
        self.asset_criteria = announcement_data.get('asset_criteria', {})
    
    def match(self, user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """사용자 프로필과 공고 자격조건 매칭"""
        
        result = {
            "eligible": True,
            "match_score": 100,
            "matched_conditions": [],
            "failed_conditions": [],
            "warnings": [],
            "priority_level": None,
            "recommendation": ""
        }
        
        # 1. 나이 체크
        self._check_age(user_profile, result)
        
        # 2. 미성년 자녀 수 체크
        self._check_minor_children(user_profile, result)
        
        # 3. 혼인 상태 체크
        self._check_marital_status(user_profile, result)
        
        # 4. 무주택 체크
        self._check_homeless(user_profile, result)
        
        # 5. 소득 체크
        self._check_income(user_profile, result)
        
        # 6. 자산 체크
        self._check_assets(user_profile, result)
        
        # 7. 우선순위 계산
        self._calculate_priority(user_profile, result)
        
        # 최종 점수 계산
        if result["failed_conditions"]:
            result["eligible"] = False
            result["match_score"] = max(0, 100 - len(result["failed_conditions"]) * 25)
        
        # 추천 메시지 생성
        result["recommendation"] = self._generate_recommendation(user_profile, result)
        
        return result
    
    def _check_age(self, profile: Dict, result: Dict):
        """나이 조건 체크"""
        user_age = profile.get('age')
        age_min = self.eligibility.get('age_min')
        age_max = self.eligibility.get('age_max')
        
        if user_age is None:
            result["warnings"].append("나이 정보가 없어 나이 조건을 확인할 수 없습니다")
            return
        
        if age_min and user_age < age_min:
            result["failed_conditions"].append({
                "condition": "최소 나이",
                "required": f"{age_min}세 이상",
                "user_value": f"{user_age}세",
                "message": f"연령 미달 ({user_age}세 < {age_min}세)"
            })
        elif age_max and user_age > age_max:
            result["failed_conditions"].append({
                "condition": "최대 나이",
                "required": f"{age_max}세 이하",
                "user_value": f"{user_age}세",
                "message": f"연령 초과 ({user_age}세 > {age_max}세)"
            })
        else:
            if age_min or age_max:
                result["matched_conditions"].append({
                    "condition": "나이",
                    "message": f"✅ 나이 조건 충족 ({user_age}세)"
                })
    
    def _check_minor_children(self, profile: Dict, result: Dict):
        """미성년 자녀 수 체크"""
        user_minors = profile.get('minorCount') or profile.get('minor_count', 0)
        required_minors = self.eligibility.get('minor_children_min')
        
        if required_minors is not None:
            if user_minors < required_minors:
                result["failed_conditions"].append({
                    "condition": "미성년 자녀 수",
                    "required": f"{required_minors}명 이상",
                    "user_value": f"{user_minors}명",
                    "message": f"미성년 자녀 수 부족 ({user_minors}명 < {required_minors}명)"
                })
            else:
                result["matched_conditions"].append({
                    "condition": "미성년 자녀 수",
                    "message": f"✅ 미성년 자녀 {user_minors}명 충족 (요건: {required_minors}명 이상)"
                })
    
    def _check_marital_status(self, profile: Dict, result: Dict):
        """혼인 상태 체크"""
        required_status = self.eligibility.get('marital_status')
        user_married = profile.get('isMarried', False)
        is_single_parent = profile.get('isSingleParent', False)
        
        # 신혼부부 전세임대 특별 조건: 한부모+6세이하 자녀
        if self.eligibility.get('marital_status_or_single_parent_with_child_under_6'):
            child_age_max = self.eligibility.get('child_age_max_for_single_parent', 6)
            youngest_child_age = profile.get('youngestChildAge')  # 막내 자녀 나이
            
            # 한부모이면서 6세 이하 자녀가 있는 경우
            if is_single_parent:
                if youngest_child_age is not None and youngest_child_age <= child_age_max:
                    result["matched_conditions"].append({
                        "condition": "혼인 상태",
                        "message": f"✅ 한부모가족 + {child_age_max}세 이하 자녀로 신청 가능"
                    })
                    return
                else:
                    # 6세 이하 자녀 정보가 없으면 확인 필요
                    result["warnings"].append(
                        f"한부모가족의 경우 {child_age_max}세 이하 자녀가 있어야 합니다. 자녀 나이 확인 필요."
                    )
                    # 일단 불가로 처리
                    result["failed_conditions"].append({
                        "condition": "혼인 상태",
                        "required": f"혼인 7년 이내 또는 한부모+{child_age_max}세이하 자녀",
                        "user_value": "한부모 (자녀 나이 미확인)",
                        "message": f"한부모가족의 경우 {child_age_max}세 이하 자녀 필요"
                    })
                    return
        
        if required_status == '미혼' and user_married:
            result["failed_conditions"].append({
                "condition": "혼인 상태",
                "required": "미혼",
                "user_value": "기혼",
                "message": "미혼자만 신청 가능"
            })
        elif required_status == '기혼' and not user_married:
            result["failed_conditions"].append({
                "condition": "혼인 상태",
                "required": "기혼",
                "user_value": "미혼",
                "message": "기혼자만 신청 가능"
            })
        elif required_status == '혼인7년이내':
            marriage_years = profile.get('marriageYears')
            
            # 한부모인데 특별조건(6세이하 자녀)이 없는 경우 - 불가
            if is_single_parent and not self.eligibility.get('marital_status_or_single_parent_with_child_under_6'):
                result["failed_conditions"].append({
                    "condition": "혼인 상태",
                    "required": "혼인 7년 이내 신혼부부",
                    "user_value": "한부모",
                    "message": "신혼부부만 신청 가능 (한부모 특별조건 없음)"
                })
                return
            
            if user_married and marriage_years is not None:
                if marriage_years > 7:
                    result["failed_conditions"].append({
                        "condition": "혼인 기간",
                        "required": "혼인 7년 이내",
                        "user_value": f"혼인 {marriage_years}년",
                        "message": f"혼인 7년 초과 ({marriage_years}년)"
                    })
                else:
                    result["matched_conditions"].append({
                        "condition": "혼인 상태",
                        "message": f"✅ 혼인 {marriage_years}년 (7년 이내)"
                    })
            elif not user_married:
                # 미혼인데 혼인7년이내 요건 - 한부모 조건이 아니면 불가
                if not is_single_parent:
                    result["failed_conditions"].append({
                        "condition": "혼인 상태",
                        "required": "혼인 7년 이내 신혼부부",
                        "user_value": "미혼",
                        "message": "신혼부부만 신청 가능 (미혼 불가)"
                    })
        elif required_status and required_status not in ['무관', None]:
            result["matched_conditions"].append({
                "condition": "혼인 상태",
                "message": f"✅ 혼인 상태 조건 충족"
            })
    
    def _check_homeless(self, profile: Dict, result: Dict):
        """무주택 체크"""
        required_homeless = self.eligibility.get('is_homeless_required', True)
        user_homeless = profile.get('isHomeless', True)
        
        if required_homeless and not user_homeless:
            result["failed_conditions"].append({
                "condition": "무주택 요건",
                "required": "무주택세대구성원",
                "user_value": "주택 소유",
                "message": "무주택세대구성원만 신청 가능"
            })
        elif required_homeless:
            result["matched_conditions"].append({
                "condition": "무주택",
                "message": "✅ 무주택 요건 충족"
            })
    
    def _check_income(self, profile: Dict, result: Dict):
        """소득 조건 체크"""
        income_percentile = self.income_criteria.get('percentile')
        user_income = profile.get('monthlyIncome') or profile.get('monthly_income', 0)
        household_count = profile.get('householdCount') or profile.get('household_count', 1)
        
        if income_percentile is None:
            result["warnings"].append("소득 기준이 명시되지 않았습니다. 공고문에서 확인 필요")
            return
        
        # 2025년 도시근로자 월평균소득 기준 (만원)
        URBAN_WORKER_INCOME_2025 = {
            1: 431, 2: 602, 3: 762, 4: 858, 5: 903, 6: 970
        }
        
        base_income = URBAN_WORKER_INCOME_2025.get(min(household_count, 6), 970)
        income_limit = base_income * (income_percentile / 100)
        
        if user_income > income_limit:
            result["warnings"].append({
                "condition": "소득 기준",
                "required": f"도시근로자 월평균소득 {income_percentile}% 이하 (약 {income_limit:.0f}만원)",
                "user_value": f"{user_income}만원",
                "message": f"소득 초과 가능성 (확인 필요)"
            })
        else:
            result["matched_conditions"].append({
                "condition": "소득 기준",
                "message": f"✅ 소득 요건 충족 ({user_income}만원 ≤ {income_limit:.0f}만원)"
            })
    
    def _check_assets(self, profile: Dict, result: Dict):
        """자산 조건 체크"""
        asset_max = self.asset_criteria.get('total_asset_max')
        car_max = self.asset_criteria.get('car_value_max')
        user_assets = profile.get('totalAssets') or profile.get('total_assets', 0)
        user_car = profile.get('carValue') or profile.get('car_value', 0)
        
        if asset_max and user_assets > asset_max:
            result["warnings"].append({
                "condition": "총자산",
                "required": f"{asset_max}만원 이하",
                "user_value": f"{user_assets}만원",
                "message": f"자산 초과 가능성 (확인 필요)"
            })
        
        if car_max and user_car > car_max:
            result["warnings"].append({
                "condition": "자동차가액",
                "required": f"{car_max}만원 이하",
                "user_value": f"{user_car}만원",
                "message": f"자동차 가액 초과 가능성 (확인 필요)"
            })
    
    def _calculate_priority(self, profile: Dict, result: Dict):
        """우선순위 계산"""
        priority_supply = self.data.get('priority_supply', {})
        priority_categories = priority_supply.get('priority_categories', [])
        
        is_single_parent = profile.get('isSingleParent', False)
        minor_count = profile.get('minorCount') or profile.get('minor_count', 0)
        
        # 한부모가정 우선순위
        if is_single_parent:
            result["priority_level"] = 1
            result["matched_conditions"].append({
                "condition": "우선공급",
                "message": "⭐ 한부모가정 1순위 우선공급 대상"
            })
        # 다자녀 우선순위
        elif minor_count >= 3:
            result["priority_level"] = 1
            result["matched_conditions"].append({
                "condition": "우선공급",
                "message": "⭐ 다자녀(3명 이상) 1순위 우선공급 대상"
            })
        elif minor_count >= 2:
            result["priority_level"] = 2
            result["matched_conditions"].append({
                "condition": "우선공급",
                "message": "⭐ 다자녀(2명) 일반공급 대상"
            })
    
    def _generate_recommendation(self, profile: Dict, result: Dict) -> str:
        """추천 메시지 생성"""
        rental_type = self.data.get('rental_type', {})
        type_name = f"{rental_type.get('main_type', '')} {rental_type.get('sub_type', '')}".strip()
        
        if result["eligible"]:
            priority_msg = ""
            if result["priority_level"] == 1:
                priority_msg = " (1순위 우선공급 대상)"
            elif result["priority_level"] == 2:
                priority_msg = " (일반공급 대상)"
            
            return f"✅ {type_name} 신청 가능{priority_msg}"
        else:
            failed_reasons = [f["message"] for f in result["failed_conditions"]]
            return f"❌ {type_name} 신청 불가: {', '.join(failed_reasons)}"


# ============================================
# 4. 데이터 저장 모듈
# ============================================

class AnnouncementDataStore:
    """분석된 공고 데이터 저장"""
    
    def __init__(self, supabase_url: str = None, supabase_key: str = None):
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
    
    def save_to_json(self, data: Dict, filename: str):
        """JSON 파일로 저장"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[DataStore] JSON 저장 완료: {filename}")
    
    def prepare_db_record(self, analysis_result: Dict, pan_id: str) -> Dict:
        """DB 저장용 레코드 생성"""
        
        ann_info = analysis_result.get('announcement_info', {})
        rental_type = analysis_result.get('rental_type', {})
        eligibility = analysis_result.get('eligibility', {})
        income = analysis_result.get('income_criteria', {})
        asset = analysis_result.get('asset_criteria', {})
        schedule = analysis_result.get('schedule', {})
        supply = analysis_result.get('supply_info', {})
        support = analysis_result.get('support_amount', {})
        priority = analysis_result.get('priority_supply', {})
        
        return {
            # 기본 정보
            "pan_id": pan_id,
            "title": ann_info.get('title'),
            "announcement_number": ann_info.get('announcement_number'),
            "announcement_date": ann_info.get('announcement_date'),
            "organization": ann_info.get('organization'),
            
            # 임대 유형
            "rental_type": rental_type.get('main_type'),
            "rental_sub_type": rental_type.get('sub_type'),
            "supply_type": rental_type.get('supply_type'),
            
            # 자격 조건 (JSONB)
            "eligibility": json.dumps(eligibility, ensure_ascii=False),
            
            # 소득/자산 기준 (JSONB)
            "income_criteria": json.dumps(income, ensure_ascii=False),
            "asset_criteria": json.dumps(asset, ensure_ascii=False),
            
            # 일정
            "apply_start_date": schedule.get('apply_start_date'),
            "apply_end_date": schedule.get('apply_end_date'),
            "is_ongoing": schedule.get('is_ongoing', False),
            
            # 공급 정보 (JSONB)
            "supply_info": json.dumps(supply, ensure_ascii=False),
            
            # 지원 금액 (JSONB)
            "support_amount": json.dumps(support, ensure_ascii=False),
            
            # 우선공급 (JSONB)
            "priority_supply": json.dumps(priority, ensure_ascii=False),
            
            # 필요 서류
            "documents_required": analysis_result.get('documents_required', []),
            
            # 메타 정보
            "pdf_analyzed": True,
            "pdf_analyzed_at": datetime.now().isoformat(),
            "raw_analysis": json.dumps(analysis_result, ensure_ascii=False)
        }


# ============================================
# 5. 통합 서비스
# ============================================

class PDFAnalysisService:
    """PDF 분석 통합 서비스"""
    
    def __init__(self, api_key: str = None):
        self.downloader = PDFDownloader()
        self.analyzer = PDFAnalyzer(api_key=api_key)
        self.data_store = AnnouncementDataStore()
    
    async def analyze_announcement(self, pan_id: str, pdf_url: str = None) -> Dict[str, Any]:
        """공고 PDF 분석 전체 파이프라인"""
        
        print(f"\n{'='*60}")
        print(f"[PDFAnalysisService] 공고 분석 시작: {pan_id}")
        print(f"{'='*60}")
        
        # 1. PDF URL 생성 (제공되지 않은 경우)
        if not pdf_url:
            pdf_url = self.downloader.get_pdf_url_from_announcement(pan_id)
        
        # 2. PDF 다운로드
        filename = f"announcement_{pan_id}.pdf"
        pdf_path = await self.downloader.download_pdf(pdf_url, filename)
        
        if not pdf_path:
            return {"error": f"PDF 다운로드 실패: {pdf_url}"}
        
        # 3. PDF 분석
        analysis_result = self.analyzer.analyze_pdf_file(pdf_path)
        
        if "error" in analysis_result:
            return analysis_result
        
        # 4. DB 저장용 레코드 생성
        db_record = self.data_store.prepare_db_record(analysis_result, pan_id)
        
        # 5. JSON 파일로 저장
        json_filename = f"./pdfs/analysis_{pan_id}.json"
        self.data_store.save_to_json(analysis_result, json_filename)
        
        print(f"\n[PDFAnalysisService] 분석 완료!")
        print(f"  - 공고명: {analysis_result.get('announcement_info', {}).get('title', 'N/A')}")
        print(f"  - 임대유형: {analysis_result.get('rental_type', {}).get('main_type', 'N/A')}")
        print(f"  - 분석 파일: {json_filename}")
        
        return {
            "success": True,
            "analysis": analysis_result,
            "db_record": db_record,
            "json_file": json_filename
        }
    
    def match_user(self, analysis_result: Dict, user_profile: Dict) -> Dict:
        """사용자와 공고 매칭"""
        
        matcher = EligibilityMatcher(analysis_result)
        return matcher.match(user_profile)


# ============================================
# 테스트 코드
# ============================================

if __name__ == "__main__":
    import asyncio
    
    async def test():
        # 테스트: 박정훈님 프로필
        test_profile = {
            "name": "박정훈",
            "age": 48,
            "isSingleParent": True,
            "isMultiChild": True,
            "minorCount": 3,
            "householdCount": 4,
            "monthlyIncome": 250,
            "totalAssets": 10000,
            "isHomeless": True,
            "isMarried": False
        }
        
        # 다자녀 전세임대 공고 데이터 (수동 입력 테스트)
        test_announcement = {
            "announcement_info": {
                "title": "2025 다자녀 전세임대 입주자 수시모집 공고"
            },
            "rental_type": {
                "main_type": "전세임대",
                "sub_type": "다자녀"
            },
            "eligibility": {
                "minor_children_min": 2,
                "is_homeless_required": True,
                "marital_status": "무관"
            },
            "income_criteria": {
                "percentile": 70
            },
            "asset_criteria": {
                "total_asset_max": 36100,
                "car_value_max": 3708
            },
            "priority_supply": {
                "has_priority": True,
                "priority_categories": [
                    {"priority": 1, "category": "한부모가족"}
                ]
            }
        }
        
        print("\n" + "="*60)
        print("박정훈님 프로필 vs 다자녀 전세임대 매칭 테스트")
        print("="*60)
        
        matcher = EligibilityMatcher(test_announcement)
        result = matcher.match(test_profile)
        
        print(f"\n📋 매칭 결과:")
        print(f"  신청 가능: {'✅ 예' if result['eligible'] else '❌ 아니오'}")
        print(f"  매칭 점수: {result['match_score']}점")
        print(f"  우선순위: {result['priority_level']}순위")
        
        print(f"\n✅ 충족 조건:")
        for cond in result['matched_conditions']:
            print(f"  - {cond['message']}")
        
        if result['failed_conditions']:
            print(f"\n❌ 미충족 조건:")
            for cond in result['failed_conditions']:
                print(f"  - {cond['message']}")
        
        if result['warnings']:
            print(f"\n⚠️ 확인 필요:")
            for warn in result['warnings']:
                if isinstance(warn, dict):
                    print(f"  - {warn['message']}")
                else:
                    print(f"  - {warn}")
        
        print(f"\n💡 추천: {result['recommendation']}")
    
    asyncio.run(test())
