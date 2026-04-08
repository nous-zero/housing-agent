# -*- coding: utf-8 -*-
"""
AI 기반 청약 매칭 서비스 v3.1
지역 매칭 로직 개선 (251215_지역매칭_로직.md 반영)

수정일: 2025-12-17
수정내용:
- 5가지 지역 유형 분류 적용
- 전세임대: 시도만 일치해도 OK
- 특정단지: 제목에서 시군구 추출 후 정확 매칭
- 전국 공고: 제목에 지역 있으면 해당 지역만
"""

import anthropic
import json
import re
from datetime import datetime, date
from typing import Optional, List, Tuple, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.announcement import Announcement
from app.core.config import settings


# ============================================
# 2025년 기준 상수 정의
# ============================================

INCOME_CRITERIA = {
    "전세임대_청년": 100,
    "전세임대_신혼1": 70,
    "전세임대_신혼2": 100,
    "전세임대_다자녀": 70,
    "전세임대_고령자": 100,
    "매입임대": 50,
    "매입임대_청년": 100,
    "국민임대": 70,
    "행복주택": 100,
    "공공분양_나눔": 100,
    "공공분양_선택": 150,
}

ASSET_CRITERIA_2025 = {
    "전세임대_청년": {"total": 19600, "car": 2499},
    "전세임대_신혼": {"total": 36100, "car": 3708},
    "전세임대_다자녀": {"total": 36100, "car": 3708},
    "전세임대_고령자": {"total": 19600, "car": 2499},
    "매입임대": {"total": 28800, "car": 3557},
    "매입임대_청년": {"total": 28800, "car": 3557},
    "국민임대": {"total": 36100, "car": 3683},
    "행복주택": {"total": 36100, "car": 3708},
    "공공분양_나눔": {"total": 21500, "car": 3500},
    "공공분양_선택": {"total": 36000, "car": 5000},
}

URBAN_WORKER_INCOME_2025 = {
    1: 431, 2: 602, 3: 762, 4: 858, 5: 903, 6: 970,
}


# ============================================
# 지역 매칭 유틸리티 (251215 문서 반영)
# ============================================

SIGUNGU_KEYWORDS = {
    # 경기도
    '양주': '양주시', '파주': '파주시', '시흥': '시흥시', '화성': '화성시',
    '고양': '고양시', '성남': '성남시', '수원': '수원시', '용인': '용인시',
    '안산': '안산시', '안양': '안양시', '부천': '부천시', '광명': '광명시',
    '평택': '평택시', '김포': '김포시', '군포': '군포시', '의왕': '의왕시',
    '하남': '하남시', '오산': '오산시', '이천': '이천시', '안성': '안성시',
    '광주': '광주시', '여주': '여주시', '양평': '양평군', '가평': '가평군',
    '연천': '연천군', '포천': '포천시', '동두천': '동두천시', '의정부': '의정부시',
    '구리': '구리시', '남양주': '남양주시',
    # 서울특별시
    '강남': '강남구', '강동': '강동구', '강북': '강북구', '강서': '강서구',
    '관악': '관악구', '광진': '광진구', '구로': '구로구', '금천': '금천구',
    '노원': '노원구', '도봉': '도봉구', '동대문': '동대문구', '동작': '동작구',
    '마포': '마포구', '서대문': '서대문구', '서초': '서초구', '성동': '성동구',
    '성북': '성북구', '송파': '송파구', '양천': '양천구', '영등포': '영등포구',
    '용산': '용산구', '은평': '은평구', '종로': '종로구', '중구': '중구',
    '중랑': '중랑구',
    # 기타 주요 도시
    '창원': '창원시', '김해': '김해시', '진주': '진주시', '양산': '양산시',
    '거제': '거제시', '통영': '통영시', '사천': '사천시', '밀양': '밀양시',
    '삼척': '삼척시', '정선': '정선군', '원주': '원주시', '춘천': '춘천시',
    '강릉': '강릉시', '속초': '속초시', '동해': '동해시', '태백': '태백시',
    '청주': '청주시', '충주': '충주시', '제천': '제천시', '천안': '천안시',
    '아산': '아산시', '서산': '서산시', '논산': '논산시', '당진': '당진시',
    '전주': '전주시', '익산': '익산시', '군산': '군산시', '정읍': '정읍시',
    '남원': '남원시', '김제': '김제시', '목포': '목포시', '여수': '여수시',
    '순천': '순천시', '나주': '나주시', '광양': '광양시', '포항': '포항시',
    '경주': '경주시', '구미': '구미시', '김천': '김천시', '안동': '안동시',
    '영주': '영주시', '영천': '영천시', '상주': '상주시', '문경': '문경시',
    '경산': '경산시', '제주': '제주시', '서귀포': '서귀포시',
}


def extract_regions_from_title(title: str) -> List[str]:
    """
    제목에서 시군구 추출 (251215 문서 패턴 적용)
    
    패턴 1: 괄호 안 지역 목록 - "경북서부지역(구미시,김천시)" → ["구미시", "김천시"]
    패턴 2: 단지명 - "양주회천 A25BL" → ["양주시"]
    패턴 3: 슬래시 구분 - "삼척도계/정선신동" → ["삼척시", "정선군"]
    """
    regions = []
    
    # 패턴 1: 괄호 안 지역 추출
    bracket_match = re.search(r'\(([^)]+)\)', title)
    if bracket_match:
        bracket_content = bracket_match.group(1)
        for region in bracket_content.split(','):
            region = region.strip()
            if '시' in region or '군' in region or '구' in region:
                regions.append(region)
    
    # 패턴 2 & 3: 키워드에서 추출
    for keyword, full_name in SIGUNGU_KEYWORDS.items():
        if keyword in title:
            if full_name not in regions:
                regions.append(full_name)
    
    return list(set(regions))


def classify_announcement_type(ann_sido: str, ann_sigungu: str, ann_title: str) -> Tuple[str, List[str]]:
    """
    공고 지역 유형 분류 (251215 문서 기반)
    
    Returns:
        (유형, 실제 적용 지역 리스트)
        유형: "single", "specific_district", "multi_region", "jeonse", "nationwide"
    """
    title_lower = ann_title.lower() if ann_title else ""
    
    # 유형 D: 전세임대 - 시도만 일치해도 OK
    if '전세임대' in title_lower or '기존주택전세' in title_lower:
        return ("jeonse", [])
    
    # 유형 E: 전국 공고
    if ann_sido in ['전국', '', None]:
        extracted = extract_regions_from_title(ann_title)
        if extracted:
            # 제목에 특정 지역이 있으면 해당 지역만
            return ("specific_district", extracted)
        return ("nationwide", [])
    
    # 유형 C: 복수지역 (OO시 외)
    if '외' in (ann_sido or ''):
        extracted = extract_regions_from_title(ann_title)
        if extracted:
            return ("multi_region", extracted)
        return ("nationwide", [])
    
    # 유형 A & B: 특정 시도
    if ann_sido:
        # 시군구가 있으면 단일지역 (유형 A)
        if ann_sigungu:
            return ("single", [ann_sigungu])
        
        # 시군구가 없으면 제목에서 추출 시도 (유형 B)
        extracted = extract_regions_from_title(ann_title)
        if extracted:
            return ("specific_district", extracted)
        
        # 추출 실패 → 시도 전체
        return ("sido_wide", [])
    
    return ("unknown", [])


def check_region_match(user_sido: str, user_sigungu: str, ann_sido: str, ann_sigungu: str, ann_title: str) -> Tuple[bool, str]:
    """
    지역 매칭 검사 (251215 문서 5가지 유형 완전 반영)
    
    Returns:
        (매칭 여부, 사유)
    """
    # 공고 유형 분류
    ann_type, target_regions = classify_announcement_type(ann_sido, ann_sigungu, ann_title)
    
    print(f"[지역매칭] 공고: {ann_title[:30]}... | 유형: {ann_type} | 대상지역: {target_regions}")
    
    # 유형별 매칭 처리
    
    # 1. 전세임대 (유형 D): 시도만 일치해도 OK
    if ann_type == "jeonse":
        if not ann_sido or ann_sido in ['전국', '']:
            return (True, "전국 전세임대")
        if user_sido and ann_sido and user_sido in ann_sido:
            return (True, f"{ann_sido} 전세임대 신청 가능")
        if '외' in (ann_sido or ''):
            return (True, "전국 전세임대 신청 가능")
        return (False, f"전세임대 지역 불일치 ({ann_sido})")
    
    # 2. 전국 공고 (유형 E)
    if ann_type == "nationwide":
        return (True, "전국 공고")
    
    # 3. 특정 단지 (유형 B, E의 일부)
    if ann_type == "specific_district":
        if user_sigungu and user_sigungu in target_regions:
            return (True, f"{user_sigungu} 공고")
        # 사용자 시군구가 대상에 없으면 제외
        return (False, f"해당 지역만 가능: {', '.join(target_regions)}")
    
    # 4. 복수지역 (유형 C)
    if ann_type == "multi_region":
        if user_sigungu and user_sigungu in target_regions:
            return (True, f"{user_sigungu} 포함 공고")
        return (False, f"해당 지역만 가능: {', '.join(target_regions)}")
    
    # 5. 단일지역 (유형 A)
    if ann_type == "single":
        if user_sigungu and target_regions and user_sigungu in target_regions:
            return (True, "정확히 일치")
        if user_sido and ann_sido and user_sido in ann_sido:
            # 시도는 일치하지만 시군구가 다름
            return (False, f"{ann_sigungu} 지역만 해당")
        return (False, "지역 불일치")
    
    # 6. 시도 전체 (유형 B의 일부)
    if ann_type == "sido_wide":
        if user_sido and ann_sido and user_sido in ann_sido:
            return (True, f"{ann_sido} 전체 공고")
        return (False, f"지역 불일치 ({ann_sido})")
    
    return (False, "지역 불일치")


# ============================================
# 공고 상태 판단
# ============================================

def get_announcement_status(apply_start_date, apply_end_date) -> Dict:
    """공고 신청 상태 판단"""
    today = date.today()
    
    def parse_date(d):
        if not d:
            return None
        if isinstance(d, date):
            return d
        for fmt in ['%Y-%m-%d', '%Y.%m.%d', '%Y/%m/%d']:
            try:
                return datetime.strptime(str(d), fmt).date()
            except:
                continue
        return None
    
    start_date = parse_date(apply_start_date)
    end_date = parse_date(apply_end_date)
    
    if end_date and end_date < today:
        return {
            "status": "closed",
            "status_text": "마감됨",
            "status_color": "red",
            "can_apply": False,
            "end_date": end_date.strftime('%Y-%m-%d')
        }
    elif start_date and start_date > today:
        days_until = (start_date - today).days
        return {
            "status": "upcoming",
            "status_text": f"신청전 (D-{days_until})",
            "status_color": "yellow",
            "can_apply": False,
            "start_date": start_date.strftime('%Y-%m-%d')
        }
    elif end_date:
        days_left = (end_date - today).days
        return {
            "status": "open",
            "status_text": f"신청가능 (D-{days_left})",
            "status_color": "green",
            "can_apply": True,
            "end_date": end_date.strftime('%Y-%m-%d')
        }
    else:
        return {
            "status": "ongoing",
            "status_text": "수시모집",
            "status_color": "blue",
            "can_apply": True
        }


# ============================================
# 자격 판단 로직
# ============================================

class EligibilityChecker:
    """자격 조건 검사기"""
    
    def __init__(self, profile: Dict):
        self.profile = profile
        self._parse_profile()
    
    def _parse_profile(self):
        """프로필 파싱 - 모든 필드명 지원"""
        
        print(f"[EligibilityChecker] === 받은 프로필 데이터 ===")
        for key, value in self.profile.items():
            if value is not None and value != [] and value != {}:
                print(f"  {key}: {value}")
        print(f"[EligibilityChecker] ========================")
        
        # 나이 계산
        self.age = self.profile.get('age')
        birth_date = self.profile.get('birthDate') or self.profile.get('birth_date')
        
        if birth_date and not self.age:
            if isinstance(birth_date, str):
                for fmt in ['%Y-%m-%d', '%Y.%m.%d', '%Y/%m/%d']:
                    try:
                        birth = datetime.strptime(birth_date, fmt).date()
                        today = date.today()
                        self.age = today.year - birth.year
                        if (today.month, today.day) < (birth.month, birth.day):
                            self.age -= 1
                        break
                    except:
                        continue
        
        if not self.age:
            self.age = 35
        
        # 소득/자산
        self.monthly_income = (
            self.profile.get('monthlyIncome') or 
            self.profile.get('monthly_income') or 0
        )
        self.total_assets = (
            self.profile.get('totalAssets') or 
            self.profile.get('total_assets') or 0
        )
        self.car_value = self.profile.get('carValue') or self.profile.get('car_value') or 0
        
        # 가구 정보
        self.total_household = (
            self.profile.get('householdCount') or 
            self.profile.get('household_count') or 1
        )
        self.minor_count = (
            self.profile.get('minorCount') or 
            self.profile.get('minor_count') or 0
        )
        
        # 혼인 상태
        self.is_married = self.profile.get('isMarried', False)
        marriage_date = self.profile.get('marriageDate') or self.profile.get('marriage_date')
        self.marriage_years = 0
        
        if marriage_date and self.is_married:
            if isinstance(marriage_date, str):
                for fmt in ['%Y-%m-%d', '%Y.%m.%d', '%Y/%m/%d']:
                    try:
                        m_date = datetime.strptime(marriage_date, fmt).date()
                        self.marriage_years = (date.today() - m_date).days // 365
                        break
                    except:
                        continue
        
        # 주거 상태
        self.is_homeless = self.profile.get('isHomeless', True)
        
        # 특별 자격 (프론트엔드 필드명 + 백엔드 필드명 모두 지원)
        self._is_single_parent = (
            self.profile.get('isSingleParent') or 
            self.profile.get('is_single_parent', False)
        )
        self._is_multi_child = (
            self.profile.get('isMultiChild') or 
            self.profile.get('is_multi_child', False)
        )
        self._is_newlywed = (
            self.profile.get('isNewlywed') or 
            self.profile.get('is_newlywed', False)
        )
        
        # 특별 카테고리
        self.special_categories = (
            self.profile.get('specialCategories') or 
            self.profile.get('special_categories') or []
        )
        
        # 희망 지역 파싱
        self._parse_locations()
        
        print(f"[EligibilityChecker] 파싱 결과:")
        print(f"  나이: {self.age}세")
        print(f"  가구원: {self.total_household}명")
        print(f"  미성년 자녀: {self.minor_count}명")
        print(f"  한부모: {self._is_single_parent}")
        print(f"  다자녀(flag): {self._is_multi_child}")
        print(f"  다자녀(계산): {self.minor_count >= 2}")
        print(f"  희망 시도: {self.sido_list}")
        print(f"  희망 시군구: {self.sigungu_list}")
    
    def _parse_locations(self):
        """희망 지역 파싱"""
        self.sido_list = []
        self.sigungu_list = []
        
        preferred = (
            self.profile.get('preferredLocations') or 
            self.profile.get('preferred_locations') or []
        )
        
        for loc in preferred:
            if isinstance(loc, str):
                parts = loc.replace(',', ' ').split()
                for part in parts:
                    part = part.strip()
                    if part.endswith(('시', '도')) and len(part) > 2:
                        if part not in self.sido_list:
                            self.sido_list.append(part)
                    elif part.endswith(('구', '군', '시')):
                        if part not in self.sigungu_list:
                            self.sigungu_list.append(part)
        
        # 현재 주소에서도 추출
        current_addr = self.profile.get('currentAddress') or ''
        if current_addr:
            for sido in ['서울특별시', '서울', '경기도', '경기', '인천광역시', '인천',
                        '부산광역시', '부산', '대구광역시', '대구', '광주광역시', '광주',
                        '대전광역시', '대전', '울산광역시', '울산', '세종특별자치시', '세종']:
                if sido in current_addr:
                    normalized = sido.replace('특별시', '').replace('광역시', '').replace('특별자치시', '')
                    if len(normalized) <= 2:
                        normalized = sido
                    if normalized not in self.sido_list:
                        self.sido_list.append(normalized)
                    break
    
    def is_youth(self) -> bool:
        """청년 여부 (19-39세 미혼)"""
        return 19 <= self.age <= 39 and not self.is_married
    
    def is_newlywed(self) -> bool:
        """신혼부부 여부 (혼인 7년 이내)"""
        if self._is_newlywed:
            return True
        return self.is_married and self.marriage_years <= 7
    
    def is_multi_child(self) -> bool:
        """다자녀 여부 (미성년 2명 이상)"""
        if self._is_multi_child:
            return True
        return self.minor_count >= 2
    
    def is_senior(self) -> bool:
        """고령자 여부 (65세 이상)"""
        return self.age >= 65
    
    def is_single_parent_family(self) -> bool:
        """한부모가정 여부"""
        if self._is_single_parent:
            return True
        if 'single_parent' in self.special_categories:
            return True
        return False
    
    def is_homeless(self) -> bool:
        """무주택 여부"""
        return self.is_homeless
    
    # ============================================
    # 자격 검사 메서드들
    # ============================================
    
    def check_jeonse_youth(self) -> Dict:
        """청년 전세임대 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0}
        
        if not self.is_homeless:
            result["reasons"].append("무주택자만 신청 가능")
            return result
        
        if self.is_married:
            result["reasons"].append("미혼자만 신청 가능")
            return result
        
        if not (19 <= self.age <= 39):
            result["reasons"].append(f"연령 미충족 (현재 {self.age}세, 요건: 19-39세)")
            return result
        
        result["eligible"] = True
        result["reasons"].append("청년 전세임대 신청 가능")
        
        # 우선순위
        if 'basic_livelihood' in self.special_categories:
            result["priority"] = 1
            result["reasons"].append("★ 1순위: 수급자")
        elif self.is_single_parent_family():
            result["priority"] = 1
            result["reasons"].append("★ 1순위: 한부모가족")
        
        return result
    
    def check_jeonse_newlywed(self) -> Dict:
        """신혼부부 전세임대 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0, "type": None}
        
        if not self.is_homeless:
            result["reasons"].append("무주택자만 신청 가능")
            return result
        
        # 한부모 + 6세 이하 자녀인 경우 특별 케이스
        youngest_child = self.profile.get('youngestChildAge')
        if self.is_single_parent_family():
            if youngest_child is not None and youngest_child <= 6:
                result["eligible"] = True
                result["type"] = "I"
                result["reasons"].append("신혼부부 전세임대 I 신청 가능 (6세 이하 자녀 한부모)")
                result["priority"] = 1
                return result
            else:
                result["reasons"].append("한부모의 경우 6세 이하 자녀 필요 (신혼부부 I)")
                return result
        
        if not self.is_newlywed():
            result["reasons"].append("혼인 7년 이내 신혼부부만 신청 가능")
            return result
        
        result["eligible"] = True
        result["type"] = "I"
        result["reasons"].append("신혼부부 전세임대 I 신청 가능")
        
        return result
    
    def check_jeonse_multichild(self) -> Dict:
        """다자녀 전세임대 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0}
        
        if not self.is_homeless:
            result["reasons"].append("무주택자만 신청 가능")
            return result
        
        if not self.is_multi_child():
            result["reasons"].append(f"미성년 자녀 2명 이상 필요 (현재 {self.minor_count}명)")
            return result
        
        result["eligible"] = True
        result["reasons"].append(f"다자녀 전세임대 신청 가능 (미성년 {self.minor_count}명)")
        
        # 우선순위
        if 'basic_livelihood' in self.special_categories:
            result["priority"] = 1
            result["reasons"].append("★ 1순위: 수급자")
        elif self.is_single_parent_family():
            result["priority"] = 1
            result["reasons"].append("★ 1순위: 한부모가족")
        elif 'near_poverty' in self.special_categories:
            result["priority"] = 1
            result["reasons"].append("★ 1순위: 차상위계층")
        
        return result
    
    def check_jeonse_senior(self) -> Dict:
        """고령자 전세임대 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0}
        
        if not self.is_homeless:
            result["reasons"].append("무주택자만 신청 가능")
            return result
        
        if not self.is_senior():
            result["reasons"].append(f"65세 이상만 신청 가능 (현재 {self.age}세)")
            return result
        
        result["eligible"] = True
        result["reasons"].append("고령자 전세임대 신청 가능")
        
        return result
    
    def check_maeiim(self) -> Dict:
        """매입임대 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0}
        
        if not self.is_homeless:
            result["reasons"].append("무주택세대만 신청 가능")
            return result
        
        result["eligible"] = True
        result["reasons"].append("매입임대 신청 가능")
        
        # 우선공급 대상
        priority_reasons = []
        if self.is_single_parent_family():
            priority_reasons.append("한부모가정")
        if self.is_multi_child():
            priority_reasons.append("다자녀")
        if self.is_senior():
            priority_reasons.append("고령자")
        
        if priority_reasons:
            result["priority"] = 1
            result["reasons"].append(f"★ 우선공급 대상: {', '.join(priority_reasons)}")
        
        return result
    
    def check_gukmin(self) -> Dict:
        """국민임대 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0}
        
        if not self.is_homeless:
            result["reasons"].append("무주택세대만 신청 가능")
            return result
        
        result["eligible"] = True
        result["reasons"].append("국민임대 신청 가능")
        
        special_supply = []
        if self.is_multi_child():
            special_supply.append("다자녀")
        if self.is_newlywed():
            special_supply.append("신혼부부")
        if 'disabled' in self.special_categories:
            special_supply.append("장애인")
        if 'veteran' in self.special_categories:
            special_supply.append("국가유공자")
        
        if special_supply:
            result["reasons"].append(f"★ 특별공급 대상: {', '.join(special_supply)}")
        
        return result
    
    def check_haengbok(self) -> Dict:
        """행복주택 자격 검사"""
        result = {"eligible": False, "reasons": [], "priority": 0, "category": None}
        
        if not self.is_homeless:
            result["reasons"].append("무주택자/무주택세대만 신청 가능")
            return result
        
        if self.is_youth():
            result["eligible"] = True
            result["category"] = "청년"
            result["reasons"].append("행복주택 청년계층 신청 가능")
        elif self.is_newlywed():
            result["eligible"] = True
            result["category"] = "신혼부부"
            result["reasons"].append("행복주택 신혼부부계층 신청 가능")
        elif self.is_senior():
            result["eligible"] = True
            result["category"] = "고령자"
            result["reasons"].append("행복주택 고령자계층 신청 가능")
        else:
            result["reasons"].append("청년/신혼부부/고령자 계층만 신청 가능")
        
        return result
    
    def get_all_eligible_types(self) -> List[Dict]:
        """신청 가능한 모든 주택 유형 반환"""
        eligible_types = []
        
        # 전세임대
        youth_result = self.check_jeonse_youth()
        if youth_result["eligible"]:
            eligible_types.append({"type": "청년전세임대", **youth_result})
        
        newlywed_result = self.check_jeonse_newlywed()
        if newlywed_result["eligible"]:
            eligible_types.append({"type": "신혼부부전세임대", **newlywed_result})
        
        multichild_result = self.check_jeonse_multichild()
        if multichild_result["eligible"]:
            eligible_types.append({"type": "다자녀전세임대", **multichild_result})
        
        senior_result = self.check_jeonse_senior()
        if senior_result["eligible"]:
            eligible_types.append({"type": "고령자전세임대", **senior_result})
        
        # 매입임대
        maeiim_result = self.check_maeiim()
        if maeiim_result["eligible"]:
            eligible_types.append({"type": "매입임대", **maeiim_result})
        
        # 국민임대
        gukmin_result = self.check_gukmin()
        if gukmin_result["eligible"]:
            eligible_types.append({"type": "국민임대", **gukmin_result})
        
        # 행복주택
        haengbok_result = self.check_haengbok()
        if haengbok_result["eligible"]:
            eligible_types.append({"type": "행복주택", **haengbok_result})
        
        return eligible_types
    
    def get_profile_summary(self) -> str:
        """프로필 요약 생성"""
        return f"""
## 사용자 프로필 요약

### 기본 정보
- 이름: {self.profile.get('name', '미입력')}
- 나이: {self.age}세

### 가구 정보
- 가구원 수: {self.total_household}명
- 미성년 자녀: {self.minor_count}명
- 한부모가정: {'해당' if self.is_single_parent_family() else '미해당'}

### 혼인 정보
- 혼인 상태: {'기혼' if self.is_married else '미혼'}
- 신혼부부: {'해당' if self.is_newlywed() else '미해당'}

### 자격 요건
- 청년 (19-39세 미혼): {'✅ 해당' if self.is_youth() else '❌ 미해당'}
- 신혼부부 (혼인7년): {'✅ 해당' if self.is_newlywed() else '❌ 미해당'}
- 다자녀 (미성년2명+): {'✅ 해당' if self.is_multi_child() else '❌ 미해당'}
- 고령자 (65세+): {'✅ 해당' if self.is_senior() else '❌ 미해당'}
- 한부모가정: {'✅ 해당' if self.is_single_parent_family() else '❌ 미해당'}
- 무주택: {'✅' if self.is_homeless else '❌'}

### 희망 지역
- 시도: {', '.join(self.sido_list) if self.sido_list else '미지정'}
- 시군구: {', '.join(self.sigungu_list) if self.sigungu_list else '미지정'}
"""


# ============================================
# AI 매칭 서비스
# ============================================

class AIMatchingService:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    
    async def get_recommendations(self, db: AsyncSession, user_profile: dict, limit: int = 5) -> dict:
        """AI 기반 공고 추천 (지역 매칭 개선)"""
        
        # 자격 검사기 생성
        checker = EligibilityChecker(user_profile)
        
        # 신청 가능한 유형 조회
        eligible_types = checker.get_all_eligible_types()
        
        if not eligible_types:
            return {
                "success": True, 
                "recommendations": [], 
                "message": "현재 조건에 맞는 신청 가능한 주택 유형이 없습니다.",
                "eligible_types": []
            }
        
        # 희망 지역 (복수 지역 지원)
        user_sido_list = checker.sido_list
        user_sigungu_list = checker.sigungu_list
        
        print(f"[AI 매칭] 희망 시도: {user_sido_list}")
        print(f"[AI 매칭] 희망 시군구: {user_sigungu_list}")
        
        # 공고 조회 (limit 제거 - 251215 문서)
        query = select(Announcement).where(Announcement.status == "active")
        query = query.order_by(Announcement.apply_end_date.desc())
        
        result = await db.execute(query)
        all_announcements = result.scalars().all()
        
        print(f"[AI 매칭] 총 공고 수: {len(all_announcements)}개")
        
        # 지역 매칭 (복수 지역 지원)
        matched_announcements = []
        excluded_reasons = {}
        
        for ann in all_announcements:
            matched = False
            match_reason = ""
            
            # 각 희망 시도에 대해 매칭 시도
            for user_sido in (user_sido_list or ['']):
                for user_sigungu in (user_sigungu_list or ['']):
                    is_match, reason = check_region_match(
                        user_sido, user_sigungu, 
                        ann.region_sido or "", ann.region_sigungu or "", 
                        ann.title or ""
                    )
                    if is_match:
                        matched = True
                        match_reason = reason
                        break
                if matched:
                    break
            
            if matched:
                status_info = get_announcement_status(
                    getattr(ann, 'apply_start_date', None),
                    ann.apply_end_date
                )
                matched_announcements.append((ann, match_reason, status_info))
                print(f"[AI 매칭] ✅ 매칭됨: {ann.title[:40]}... - {match_reason}")
            else:
                excluded_reasons[ann.title[:30]] = reason
        
        # 제외된 공고 일부 로깅
        excluded_sample = list(excluded_reasons.items())[:5]
        for title, reason in excluded_sample:
            print(f"[AI 매칭] ❌ 제외됨: {title}... - {reason}")
        
        print(f"[AI 매칭] 매칭된 공고: {len(matched_announcements)}개")
        
        if not matched_announcements:
            regions_str = ", ".join(user_sigungu_list) if user_sigungu_list else ", ".join(user_sido_list)
            return {
                "success": True, 
                "recommendations": [], 
                "message": f"희망 지역({regions_str})에 해당하는 공고가 없습니다.",
                "eligible_types": eligible_types
            }
        
        # AI 프롬프트 생성
        profile_summary = checker.get_profile_summary()
        eligible_types_str = "\n".join([f"- {t['type']}: {', '.join(t['reasons'])}" for t in eligible_types])
        eligible_type_names = [t['type'] for t in eligible_types]
        
        prompt = f"""
당신은 한국 공공주택 청약 전문가입니다.
사용자 프로필과 공고 목록을 분석하여 자격 조건에 맞는 공고만 추천해주세요.

{profile_summary}

## 신청 가능한 주택 유형 (시스템 검증 완료)
{eligible_types_str}

## 중요 자격 기준 (2025년)

### 전세임대 자격 (핵심!)
- 청년 전세임대: 19-39세 **미혼**만 가능
- 신혼부부 전세임대: 혼인 7년 이내 또는 6세 이하 자녀 한부모
- **다자녀 전세임대: 미성년 2명 이상 (나이 제한 없음! 한부모도 100% 해당!)**
- 고령자 전세임대: 65세 이상

### 전세임대 공고 매칭 규칙 (매우 중요!)
- "전세임대" 또는 "기존주택 전세임대" 공고는 청년/신혼/다자녀/고령자 모두 신청 가능
- 공고 제목에 "다자녀"가 명시되지 않아도, 다자녀 자격자는 전세임대 신청 가능
- 사용자가 다자녀 자격이면 → 모든 "전세임대" 공고 추천 필수!

### 매입임대/국민임대
- 소득/자산 기준 충족 시 대부분 신청 가능
- 한부모, 다자녀, 장애인 등 우선공급 대상

## 공고 목록
"""
        for i, (ann, match_reason, status_info) in enumerate(matched_announcements[:20]):
            end_date_str = "수시모집"
            if ann.apply_end_date:
                if hasattr(ann.apply_end_date, 'strftime'):
                    end_date_str = ann.apply_end_date.strftime('%Y-%m-%d')
                else:
                    end_date_str = str(ann.apply_end_date)
            
            start_date_str = ""
            if hasattr(ann, 'apply_start_date') and ann.apply_start_date:
                if hasattr(ann.apply_start_date, 'strftime'):
                    start_date_str = ann.apply_start_date.strftime('%Y-%m-%d')
                else:
                    start_date_str = str(ann.apply_start_date)
            
            status_text = status_info.get('status_text', '확인필요')
            
            schedule_str = ""
            if start_date_str and end_date_str != "수시모집":
                schedule_str = f"접수: {start_date_str} ~ {end_date_str}"
            elif end_date_str != "수시모집":
                schedule_str = f"마감: {end_date_str}"
            else:
                schedule_str = "수시모집 (상시접수)"
            
            prompt += f"\n{i+1}. [{ann.rental_type or '미분류'}] {ann.title}\n   - {schedule_str} ({status_text})"

        prompt += f"""

## 사용자 신청 가능 유형: {', '.join(eligible_type_names)}

## 응답 지시사항 (필수!)
1. **다자녀 자격자가 "전세임대" 공고를 신청할 수 있음을 반드시 인지하세요**
2. 공고 제목에 "다자녀"가 없어도, "전세임대"/"기존주택전세임대" 공고는 다자녀 자격으로 신청 가능
3. 신청 가능한 공고는 최대한 많이 추천하세요 (limit: {limit}개)
4. 각 공고의 정확한 일정(접수기간/마감일)을 명시하세요
5. "마감:미정"이 아닌 실제 일정을 표시하세요

JSON 형식으로 응답:
{{"recommendations": [{{"rank": 1, "index": 공고번호, "match_score": 0-100, "reason": "추천이유 (자격조건 포함)", "eligibility": "신청가능 (다자녀전세임대 자격)", "apply_status": "신청가능/신청전/마감", "schedule": "접수기간 또는 마감일"}}], "overall_advice": "종합 조언 (신청가능한 전세임대가 있다면 반드시 언급)"}}
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text
            
            clean_text = response_text.replace('```json', '').replace('```', '')
            json_start = clean_text.find('{')
            json_end = clean_text.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                ai_result = json.loads(clean_text[json_start:json_end])
                
                final_recommendations = []
                for rec in ai_result.get('recommendations', [])[:limit]:
                    idx = rec.get('index', 1) - 1
                    if 0 <= idx < len(matched_announcements):
                        ann, match_reason, status_info = matched_announcements[idx]
                        
                        end_date_str = "수시모집"
                        if ann.apply_end_date:
                            if hasattr(ann.apply_end_date, 'strftime'):
                                end_date_str = ann.apply_end_date.strftime('%Y-%m-%d')
                            else:
                                end_date_str = str(ann.apply_end_date)
                        
                        start_date_str = ""
                        if hasattr(ann, 'apply_start_date') and ann.apply_start_date:
                            if hasattr(ann.apply_start_date, 'strftime'):
                                start_date_str = ann.apply_start_date.strftime('%Y-%m-%d')
                            else:
                                start_date_str = str(ann.apply_start_date)
                        
                        if start_date_str and end_date_str != "수시모집":
                            schedule_str = f"{start_date_str} ~ {end_date_str}"
                        elif end_date_str != "수시모집":
                            schedule_str = f"~ {end_date_str}"
                        else:
                            schedule_str = "수시모집"
                        
                        final_recommendations.append({
                            "id": ann.id,
                            "title": ann.title,
                            "rental_type": ann.rental_type,
                            "region": f"{ann.region_sido} {ann.region_sigungu or ''}".strip(),
                            "apply_start_date": start_date_str or None,
                            "apply_end_date": end_date_str,
                            "schedule": rec.get('schedule', schedule_str),
                            "match_score": rec.get('match_score', 0),
                            "reason": rec.get('reason', ''),
                            "eligibility": rec.get('eligibility', ''),
                            "apply_status": rec.get('apply_status', status_info.get('status_text', '')),
                            "status": status_info.get('status', 'unknown'),
                            "status_text": status_info.get('status_text', '확인필요'),
                            "can_apply": status_info.get('can_apply', None)
                        })
                
                return {
                    "success": True, 
                    "recommendations": final_recommendations, 
                    "overall_advice": ai_result.get('overall_advice', ''),
                    "eligible_types": eligible_types
                }
        except Exception as e:
            print(f"[AI 매칭] 에러: {e}")
        
        return {
            "success": False, 
            "recommendations": [], 
            "overall_advice": "AI 분석 중 오류가 발생했습니다.",
            "eligible_types": eligible_types
        }
    
    async def analyze_eligibility(
        self, 
        user_profile: dict, 
        announcement: dict = None,
        db: AsyncSession = None,
        announcement_id: int = None
    ) -> dict:
        """특정 공고에 대한 자격 분석"""
        
        if announcement and isinstance(announcement, dict):
            ann_title = announcement.get('title', '')
            ann_rental_type = announcement.get('rental_type', '')
            ann_end_date = announcement.get('apply_end_date', '')
            ann_start_date = announcement.get('apply_start_date', '')
        elif announcement_id and db:
            result = await db.execute(select(Announcement).where(Announcement.id == announcement_id))
            ann_obj = result.scalar_one_or_none()
            if not ann_obj:
                return {"success": False, "error": "공고를 찾을 수 없습니다."}
            ann_title = ann_obj.title
            ann_rental_type = ann_obj.rental_type
            ann_end_date = ann_obj.apply_end_date
            ann_start_date = getattr(ann_obj, 'apply_start_date', None)
        else:
            return {"success": False, "error": "공고 정보가 필요합니다."}
        
        checker = EligibilityChecker(user_profile)
        eligible_types = checker.get_all_eligible_types()
        
        eligible = False
        eligibility_reason = ""
        applicable_types = []
        
        rental_type_lower = (ann_rental_type or "").lower()
        title_lower = ann_title.lower()
        
        for et in eligible_types:
            type_name = et['type'].lower()
            
            if '전세임대' in rental_type_lower or '전세임대' in title_lower:
                if '청년' in title_lower and '청년전세임대' in type_name:
                    eligible = True
                    applicable_types.append(et)
                elif '신혼' in title_lower and '신혼부부전세임대' in type_name:
                    eligible = True
                    applicable_types.append(et)
                elif '다자녀' in title_lower and '다자녀전세임대' in type_name:
                    eligible = True
                    applicable_types.append(et)
                elif '고령자' in title_lower and '고령자전세임대' in type_name:
                    eligible = True
                    applicable_types.append(et)
                # 일반 전세임대 공고도 다자녀 자격으로 신청 가능
                elif '다자녀전세임대' in type_name and '전세임대' in title_lower:
                    eligible = True
                    applicable_types.append(et)
            
            if '매입임대' in rental_type_lower or '매입임대' in title_lower:
                if '매입임대' in type_name:
                    eligible = True
                    applicable_types.append(et)
            
            if '국민임대' in rental_type_lower or '국민임대' in title_lower:
                if '국민임대' in type_name:
                    eligible = True
                    applicable_types.append(et)
            
            if '행복주택' in rental_type_lower or '행복주택' in title_lower:
                if '행복주택' in type_name:
                    eligible = True
                    applicable_types.append(et)
        
        status_info = get_announcement_status(ann_start_date, ann_end_date)
        
        return {
            "success": True,
            "eligible": eligible,
            "announcement_title": ann_title,
            "applicable_types": applicable_types,
            "eligibility_reason": eligibility_reason,
            "status": status_info.get('status', 'unknown'),
            "status_text": status_info.get('status_text', '확인필요'),
            "can_apply": status_info.get('can_apply', None),
            "profile_summary": checker.get_profile_summary()
        }


# 별칭 (기존 코드 호환성)
AIMatcherService = AIMatchingService

# 싱글톤 인스턴스
ai_matcher = AIMatchingService()
