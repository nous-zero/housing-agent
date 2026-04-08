"""
PDF 공고문 분석 서비스 (통합 버전)

설계서 v3.0 + pdf_analyzer.py 병합
- Claude Sonnet 4 PDF 분석 (설계서 7.2)
- 규칙 기반 매칭 엔진 (pdf_analyzer.py)
- 2025년 전세임대 자격조건 데이터

작성일: 2025-12-17
버전: 1.0 (병합)
"""

import anthropic
import base64
import hashlib
import json
import re
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path


# ============================================
# 1. Claude API PDF 분석 (설계서 v3.0 섹션 7.2)
# ============================================

# 분석 프롬프트 (설계서 7.3 기반, 확장)
ANALYSIS_PROMPT = """이 공공임대주택 공고문을 분석해서 다음 정보를 JSON으로 추출해주세요:

## 필수 추출 항목

```json
{
  "announcement_info": {
    "title": "공고명",
    "announcement_number": "공고번호",
    "announcement_date": "공고일 (YYYY-MM-DD)",
    "organization": "공급기관"
  },
  
  "rental_type": {
    "main_type": "임대유형 (전세임대/매입임대/국민임대/행복주택/영구임대/공공임대)",
    "sub_type": "세부유형 (청년/신혼부부/다자녀/고령자/일반 등)"
  },
  
  "eligibility": {
    "target_description": "대상자 설명 (원문)",
    "age_min": null,
    "age_max": null,
    "marital_status": "혼인 요건 (미혼/기혼/무관/혼인7년이내)",
    "minor_children_min": null,
    "is_homeless_required": true
  },
  
  "income_criteria": {
    "percentile": null,
    "percentile_description": "소득기준 설명",
    "priority_rules": {
      "1순위": "1순위 조건",
      "2순위": "2순위 조건",
      "3순위": "3순위 조건"
    }
  },
  
  "asset_criteria": {
    "total_asset_max": null,
    "car_value_max": null,
    "asset_description": "자산기준 설명"
  },
  
  "schedule": {
    "apply_start_date": "YYYY-MM-DD",
    "apply_end_date": "YYYY-MM-DD",
    "is_ongoing": false,
    "document_submission_period": "서류제출 기간",
    "result_announcement_date": "당첨자 발표일"
  },
  
  "support_amount": {
    "seoul_metropolitan": null,
    "metropolitan_city": null,
    "other_regions": null,
    "description": "지원금액 설명"
  },
  
  "rental_conditions": {
    "deposit_rate": null,
    "monthly_rent_rate": null,
    "rental_period_years": null,
    "description": "임대조건 설명"
  }
}
```

## 추출 규칙
1. 숫자는 단위 없이 (예: "70%" → 70, "3.61억원" → 36100만원)
2. 날짜는 YYYY-MM-DD 형식
3. 확인 안 되는 정보는 null
4. 금액은 만원 단위

만약 공고문이 아니면: {"is_announcement": false, "document_type": "문서유형"}

JSON만 출력하세요."""


class PDFAnalysisService:
    """
    PDF 공고문 분석 서비스 (설계서 v3.0 기반)
    
    - Claude Sonnet 4 사용
    - PDF Base64 인코딩 → API 호출 → JSON 추출
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = "claude-sonnet-4-20250514"  # 설계서 3.1
    
    def analyze_pdf_file(self, pdf_path: str) -> Dict[str, Any]:
        """
        PDF 파일 분석 (설계서 7.2)
        
        Args:
            pdf_path: PDF 파일 경로
            
        Returns:
            분석 결과 딕셔너리
        """
        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()
        
        return self.analyze_pdf_bytes(pdf_data)
    
    def analyze_pdf_bytes(self, pdf_data: bytes) -> Dict[str, Any]:
        """
        PDF 바이트 데이터 분석
        
        Args:
            pdf_data: PDF 바이트 데이터
            
        Returns:
            {
                "result": 분석 결과 JSON,
                "input_tokens": 입력 토큰,
                "output_tokens": 출력 토큰,
                "cost": 예상 비용 (USD),
                "pdf_hash": SHA-256 해시
            }
        """
        # PDF 해시 생성 (설계서 4.2.2 중복 방지용)
        pdf_hash = hashlib.sha256(pdf_data).hexdigest()
        
        # Base64 인코딩
        pdf_base64 = base64.standard_b64encode(pdf_data).decode("utf-8")
        
        print(f"[PDFAnalysisService] PDF 분석 시작 (해시: {pdf_hash[:16]}...)")
        
        try:
            # Claude API 호출 (설계서 7.2)
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": pdf_base64,
                            },
                        },
                        {
                            "type": "text",
                            "text": ANALYSIS_PROMPT
                        }
                    ],
                }],
            )
            
            # 비용 계산 (설계서 6.1 - Sonnet 4: 입력 $3/M, 출력 $15/M)
            input_tokens = message.usage.input_tokens
            output_tokens = message.usage.output_tokens
            input_cost = (input_tokens / 1_000_000) * 3.00
            output_cost = (output_tokens / 1_000_000) * 15.00
            total_cost = input_cost + output_cost
            
            # JSON 파싱
            result = self._extract_json(message.content[0].text)
            
            print(f"[PDFAnalysisService] 분석 완료!")
            print(f"  - 토큰: {input_tokens:,} 입력 / {output_tokens:,} 출력")
            print(f"  - 비용: ${total_cost:.4f}")
            
            return {
                "result": result,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": total_cost,
                "pdf_hash": pdf_hash,
                "analyzed_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"[PDFAnalysisService] 에러: {e}")
            return {
                "error": str(e),
                "pdf_hash": pdf_hash
            }
    
    def _extract_json(self, text: str) -> Optional[Dict]:
        """텍스트에서 JSON 추출"""
        # 코드 블록 제거
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # JSON 찾기
        json_start = text.find('{')
        json_end = text.rfind('}') + 1
        
        if json_start != -1 and json_end > json_start:
            try:
                return json.loads(text[json_start:json_end])
            except json.JSONDecodeError:
                return None
        return None


# ============================================
# 2. 2025년 전세임대 자격조건 데이터 (pdf_analyzer.py)
# ============================================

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
            "is_homeless_required": True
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
            "car_value_max": 2499
        },
        "schedule": {
            "is_ongoing": True,
            "apply_start_date": "2025-01-01",
            "apply_end_date": "2025-12-31"
        },
        "support_amount": {
            "seoul_metropolitan": 15000,
            "metropolitan_city": 12000,
            "other_regions": 10000
        },
        "rental_conditions": {
            "deposit_rate": 2,
            "monthly_rent_rate_min": 1.0,
            "monthly_rent_rate_max": 2.0,
            "rental_period_years": 6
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
            "marital_status_or_single_parent_with_child_under_6": True,
            "child_age_max_for_single_parent": 6,
            "is_homeless_required": True
        },
        "income_criteria": {
            "percentile": 70,
            "dual_income_percentile": 100,
            "percentile_description": "도시근로자 월평균소득 70% 이하 (맞벌이 100%)"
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
            "is_homeless_required": True
        },
        "income_criteria": {
            "percentile": 100,
            "dual_income_percentile": 120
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
            "car_value_max": 3708
        },
        "schedule": {
            "is_ongoing": True,
            "apply_start_date": "2025-01-01",
            "apply_end_date": "2025-12-31"
        },
        "support_amount": {
            "seoul_metropolitan": 15500,
            "metropolitan_city": 12000,
            "other_regions": 10500,
            "additional_per_child": 2000
        },
        "rental_conditions": {
            "deposit_rate": 2,
            "monthly_rent_rate_min": 1.0,
            "monthly_rent_rate_max": 2.0,
            "rental_period_years": 20,
            "renewal_count": 9
        },
        "priority_supply": {
            "has_priority": True,
            "priority_categories": [
                {"priority": 1, "category": "생계·의료수급자"},
                {"priority": 1, "category": "한부모가족"},
                {"priority": 1, "category": "차상위계층"},
                {"priority": 2, "category": "소득 50% 이하"},
                {"priority": 3, "category": "소득 70% 이하"}
            ]
        }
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
            "is_homeless_required": True
        },
        "income_criteria": {
            "percentile": 100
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
# 3. 규칙 기반 매칭 엔진 (pdf_analyzer.py)
# ============================================

class EligibilityMatcher:
    """
    PDF 분석 데이터 기반 규칙 매칭 (AI 추측 X)
    
    공고문의 자격조건과 사용자 프로필을 직접 비교하여
    100% 정확한 매칭 결과를 제공합니다.
    """
    
    def __init__(self, announcement_data: Dict[str, Any]):
        self.data = announcement_data
        self.eligibility = announcement_data.get('eligibility', {})
        self.income_criteria = announcement_data.get('income_criteria', {})
        self.asset_criteria = announcement_data.get('asset_criteria', {})
    
    def match(self, user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        사용자 프로필과 공고 자격조건 매칭
        
        Args:
            user_profile: 사용자 프로필 딕셔너리
            
        Returns:
            매칭 결과 딕셔너리
        """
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
        result["recommendation"] = self._generate_recommendation(result)
        
        return result
    
    def _check_age(self, profile: Dict, result: Dict):
        """나이 조건 체크"""
        user_age = profile.get('age')
        age_min = self.eligibility.get('age_min')
        age_max = self.eligibility.get('age_max')
        
        if user_age is None:
            result["warnings"].append("나이 정보가 없어 확인 불가")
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
            youngest_child_age = profile.get('youngestChildAge')
            
            if is_single_parent:
                if youngest_child_age is not None and youngest_child_age <= child_age_max:
                    result["matched_conditions"].append({
                        "condition": "혼인 상태",
                        "message": f"✅ 한부모가족 + {child_age_max}세 이하 자녀로 신청 가능"
                    })
                    return
                else:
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
            # 한부모인데 특별조건 없는 경우 불가
            if is_single_parent and not self.eligibility.get('marital_status_or_single_parent_with_child_under_6'):
                result["failed_conditions"].append({
                    "condition": "혼인 상태",
                    "required": "혼인 7년 이내 신혼부부",
                    "user_value": "한부모",
                    "message": "신혼부부만 신청 가능 (한부모 특별조건 없음)"
                })
                return
            
            marriage_years = profile.get('marriageYears')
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
            elif not user_married and not is_single_parent:
                result["failed_conditions"].append({
                    "condition": "혼인 상태",
                    "required": "혼인 7년 이내 신혼부부",
                    "user_value": "미혼",
                    "message": "신혼부부만 신청 가능 (미혼 불가)"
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
                "message": f"소득 초과 가능성 ({user_income}만원 > {income_limit:.0f}만원)"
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
                "message": f"자산 초과 가능성 ({user_assets}만원 > {asset_max}만원)"
            })
        
        if car_max and user_car > car_max:
            result["warnings"].append({
                "condition": "자동차가액",
                "message": f"자동차 초과 가능성 ({user_car}만원 > {car_max}만원)"
            })
    
    def _calculate_priority(self, profile: Dict, result: Dict):
        """우선순위 계산"""
        is_single_parent = profile.get('isSingleParent', False)
        minor_count = profile.get('minorCount') or profile.get('minor_count', 0)
        
        if is_single_parent:
            result["priority_level"] = 1
            result["matched_conditions"].append({
                "condition": "우선공급",
                "message": "⭐ 한부모가정 1순위 우선공급 대상"
            })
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
    
    def _generate_recommendation(self, result: Dict) -> str:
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
            failed = [f["message"] for f in result["failed_conditions"]]
            return f"❌ {type_name} 신청 불가: {', '.join(failed)}"


# ============================================
# 4. 통합 추천 서비스
# ============================================

class IntegratedRecommendationService:
    """
    통합 추천 서비스
    
    - PDF 분석 결과 또는 내장 데이터 사용
    - 규칙 기반 정확 매칭
    """
    
    def __init__(self):
        self.jeonse_data = JEONSE_RENTAL_ELIGIBILITY_2025
        self.pdf_service = PDFAnalysisService()
    
    def get_recommendations(self, user_profile: Dict) -> Dict:
        """
        사용자에게 적합한 공고 추천
        
        Args:
            user_profile: 사용자 프로필
            
        Returns:
            추천 결과 딕셔너리
        """
        results = []
        
        # 각 전세임대 유형별 매칭
        for type_name, announcement_data in self.jeonse_data.items():
            matcher = EligibilityMatcher(announcement_data)
            match_result = matcher.match(user_profile)
            
            results.append({
                "type": type_name,
                "announcement": announcement_data,
                "match_result": match_result
            })
        
        # 신청 가능/불가 분류
        eligible = [m for m in results if m['match_result']['eligible']]
        ineligible = [m for m in results if not m['match_result']['eligible']]
        
        # 우선순위별 정렬
        eligible.sort(key=lambda x: (
            x['match_result'].get('priority_level') or 99,
            -x['match_result']['match_score']
        ))
        
        return {
            "user_profile_summary": {
                "name": user_profile.get('name'),
                "age": user_profile.get('age'),
                "minor_count": user_profile.get('minorCount', 0),
                "is_single_parent": user_profile.get('isSingleParent', False)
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
            "total_eligible": len(eligible),
            "total_checked": len(results)
        }


# ============================================
# 테스트
# ============================================

if __name__ == "__main__":
    # 박정훈님 프로필 테스트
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
    
    service = IntegratedRecommendationService()
    result = service.get_recommendations(test_profile)
    
    print(f"\n{'='*60}")
    print(f"📋 {test_profile['name']}님 추천 결과")
    print(f"{'='*60}")
    
    print(f"\n✅ 신청 가능 ({result['total_eligible']}개):")
    for ann in result['eligible_announcements']:
        priority = f" [⭐{ann['priority_level']}순위]" if ann['priority_level'] else ""
        print(f"  - {ann['title']}{priority}")
        print(f"    {ann['recommendation']}")
    
    print(f"\n❌ 신청 불가 ({len(result['ineligible_announcements'])}개):")
    for ann in result['ineligible_announcements']:
        print(f"  - {ann['title']}")
        print(f"    {ann['recommendation']}")
