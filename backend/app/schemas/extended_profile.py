"""
공공임대주택 사용자 프로필 확장 스키마 v2.0
- 기존 6개 → 20개 필드로 확장
- 정확한 자격 판단을 위한 상세 정보 포함
- 공공주택 특별법 시행규칙 기준 반영

작성일: 2025-12-05
출처: 국토교통부, LH청약플러스, 마이홈포털, 공공주택 특별법 시행규칙
"""

from datetime import datetime, date
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import json


# ============================================================
# 1. 열거형 정의
# ============================================================

class MaritalStatus(Enum):
    """혼인 상태"""
    SINGLE = "미혼"
    MARRIED = "기혼"
    DIVORCED = "이혼"
    WIDOWED = "사별"
    ENGAGED = "예비신혼"  # 1년 내 혼인 예정


class HousingType(Enum):
    """임대주택 유형"""
    PERMANENT = "영구임대"          # 50% 이하
    PURCHASE = "매입임대"           # 50% 이하
    JEONSE = "전세임대"             # 50% 이하
    NATIONAL = "국민임대"           # 70% 이하
    HAPPY = "행복주택"              # 100% 이하
    LONG_TERM_JEONSE = "장기전세"   # 100% 이하
    INTEGRATED = "통합공공임대"     # 중위소득 100~150%
    PUBLIC_5_10_50 = "5년10년50년공공임대"


class SpecialSupplyType(Enum):
    """특별공급 유형"""
    NONE = "해당없음"
    NEWLYWED = "신혼부부"
    MULTI_CHILD = "다자녀가구"
    ELDERLY_PARENT = "노부모부양"
    FIRST_TIME = "생애최초"
    SINGLE_PARENT = "한부모가족"
    YOUTH = "청년"
    SENIOR = "고령자"


# ============================================================
# 2. 도시근로자 월평균소득 (2024년 기준)
# ============================================================

URBAN_WORKER_INCOME_2024 = {
    1: 3_481_930,
    2: 5_415_712,
    3: 7_198_649,
    4: 8_248_467,
    5: 8_775_071,
    6: 9_563_282,
}

# 기준 중위소득 (2024년 기준)
MEDIAN_INCOME_2024 = {
    1: 2_228_445,
    2: 3_682_609,
    3: 4_714_657,
    4: 5_729_913,
    5: 6_695_735,
    6: 7_618_369,
}


# ============================================================
# 3. 확장된 사용자 프로필 (20개 필드)
# ============================================================

@dataclass
class ExtendedUserProfile:
    """
    확장된 사용자 프로필 (20개 핵심 필드)
    
    [기본 정보] 4개
    [무주택 정보] 3개  
    [가족/세대 정보] 5개
    [소득/자산 정보] 4개
    [청약통장 정보] 2개
    [우선공급 자격] 2개
    """
    
    # ===== 기본 정보 (4개) =====
    id: str                           # 사용자 ID
    name: str                         # 이름
    birth_date: str                   # 생년월일 (YYYY-MM-DD)
    residence_region: str             # 거주 시도 (예: "서울특별시")
    residence_district: str = ""      # 거주 시군구 (예: "강남구")
    residence_start_date: str = ""    # 현 주소 거주 시작일 (YYYY-MM-DD)
    
    # ===== 무주택 정보 (3개) =====
    is_homeless: bool = True          # 본인 무주택 여부
    spouse_is_homeless: bool = True   # 배우자 무주택 여부
    homeless_start_date: str = ""     # 무주택 시작일 (YYYY-MM-DD)
    
    # ===== 가족/세대 정보 (5개) =====
    is_householder: bool = True       # 세대주 여부
    marital_status: str = "SINGLE"    # 혼인상태 (SINGLE/MARRIED/DIVORCED/WIDOWED/ENGAGED)
    marriage_date: Optional[str] = None  # 혼인신고일 (YYYY-MM-DD)
    
    household_members: int = 1        # 총 가구원 수
    children_info: List[Dict] = field(default_factory=list)
    # 자녀 정보: [{"birth_date": "2020-01-01", "is_adopted": False}, ...]
    
    has_elderly_parent: bool = False  # 65세 이상 직계존속 부양 여부
    elderly_parent_care_start: str = ""  # 부양 시작일 (YYYY-MM-DD)
    
    # ===== 소득/자산 정보 (4개) =====
    monthly_income: int = 0           # 본인 월소득 (원)
    spouse_monthly_income: int = 0    # 배우자 월소득 (원)
    total_assets: int = 0             # 총자산 (원)
    car_value: int = 0                # 자동차 가액 (원)
    is_dual_income: bool = False      # 맞벌이 여부
    
    # ===== 청약통장 정보 (2개) =====
    subscription_start_date: str = "" # 청약통장 가입일 (YYYY-MM-DD)
    subscription_deposit_count: int = 0  # 납입 횟수
    
    # ===== 우선공급 자격 (2개) =====
    is_welfare_recipient: bool = False  # 기초생활수급자/차상위 여부
    is_disabled: bool = False           # 장애인 등록 여부
    disability_grade: Optional[int] = None  # 장애 등급 (1~6급)
    
    # ===== 선호 조건 =====
    preferred_housing_types: List[str] = field(default_factory=list)
    max_deposit: int = 0              # 최대 보증금 (원)
    max_monthly_rent: int = 0         # 최대 월세 (원)
    
    # ===== 계산된 속성들 =====
    
    def get_age(self) -> int:
        """만 나이 계산"""
        if not self.birth_date:
            return 0
        birth = datetime.strptime(self.birth_date, "%Y-%m-%d")
        today = datetime.now()
        return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    
    def is_adult(self) -> bool:
        """성년 여부 (만 19세 이상)"""
        return self.get_age() >= 19
    
    def get_marriage_years(self) -> Optional[float]:
        """혼인 기간 (년)"""
        if not self.marriage_date:
            return None
        marriage = datetime.strptime(self.marriage_date, "%Y-%m-%d")
        today = datetime.now()
        return round((today - marriage).days / 365.25, 1)
    
    def is_newlywed(self) -> bool:
        """신혼부부 여부 (혼인 7년 이내)"""
        if self.marital_status == "ENGAGED":
            return True
        years = self.get_marriage_years()
        return years is not None and years <= 7
    
    def get_children_count(self) -> int:
        """총 자녀 수"""
        return len(self.children_info)
    
    def get_minor_children_count(self) -> int:
        """미성년 자녀 수 (만 19세 미만)"""
        count = 0
        for child in self.children_info:
            birth = datetime.strptime(child.get("birth_date", "2000-01-01"), "%Y-%m-%d")
            age = (datetime.now() - birth).days / 365.25
            if age < 19:
                count += 1
        return count
    
    def get_young_children_count(self) -> int:
        """영유아 자녀 수 (6세 이하)"""
        count = 0
        for child in self.children_info:
            birth = datetime.strptime(child.get("birth_date", "2000-01-01"), "%Y-%m-%d")
            age = (datetime.now() - birth).days / 365.25
            if age <= 6:
                count += 1
        return count
    
    def get_infant_count(self) -> int:
        """2세 이하 자녀 수"""
        count = 0
        for child in self.children_info:
            birth = datetime.strptime(child.get("birth_date", "2000-01-01"), "%Y-%m-%d")
            age = (datetime.now() - birth).days / 365.25
            if age <= 2:
                count += 1
        return count
    
    def is_multi_child_family(self) -> bool:
        """다자녀가구 여부 (미성년 자녀 3명 이상)"""
        return self.get_minor_children_count() >= 3
    
    def is_single_parent(self) -> bool:
        """한부모가족 여부"""
        return (self.marital_status in ["DIVORCED", "WIDOWED", "SINGLE"] 
                and self.get_children_count() > 0)
    
    def get_household_income(self) -> int:
        """가구 총 소득"""
        return self.monthly_income + self.spouse_monthly_income
    
    def get_homeless_period_months(self) -> int:
        """무주택 기간 (개월)"""
        if not self.homeless_start_date:
            return 0
        start = datetime.strptime(self.homeless_start_date, "%Y-%m-%d")
        today = datetime.now()
        return max(0, (today.year - start.year) * 12 + (today.month - start.month))
    
    def get_homeless_period_years(self) -> float:
        """무주택 기간 (년) - 가점 산정용"""
        # 만 30세 기점, 30세 이전 혼인 시 혼인일 기점
        age = self.get_age()
        
        if age < 30 and self.marital_status == "SINGLE":
            return 0  # 30세 미만 미혼자는 무주택기간 0점
        
        if self.homeless_start_date:
            start = datetime.strptime(self.homeless_start_date, "%Y-%m-%d")
        elif self.marriage_date and self.get_age() < 30:
            # 30세 이전 혼인 시 혼인일부터 산정
            start = datetime.strptime(self.marriage_date, "%Y-%m-%d")
        else:
            # 30세 되는 날부터 산정
            birth = datetime.strptime(self.birth_date, "%Y-%m-%d")
            start = birth.replace(year=birth.year + 30)
        
        today = datetime.now()
        years = (today - start).days / 365.25
        return max(0, round(years, 1))
    
    def get_residence_period_years(self) -> float:
        """해당 지역 거주 기간 (년)"""
        if not self.residence_start_date:
            return 0
        start = datetime.strptime(self.residence_start_date, "%Y-%m-%d")
        today = datetime.now()
        return max(0, round((today - start).days / 365.25, 1))
    
    def get_subscription_months(self) -> int:
        """청약통장 가입 기간 (개월)"""
        if not self.subscription_start_date:
            return 0
        start = datetime.strptime(self.subscription_start_date, "%Y-%m-%d")
        today = datetime.now()
        return max(0, (today.year - start.year) * 12 + (today.month - start.month))
    
    def get_subscription_years(self) -> float:
        """청약통장 가입 기간 (년) - 가점 산정용"""
        return round(self.get_subscription_months() / 12, 1)
    
    def get_dependents_count(self) -> int:
        """부양가족 수 (가점 산정용)"""
        count = 0
        
        # 배우자
        if self.marital_status == "MARRIED":
            count += 1
        
        # 직계비속 (자녀)
        count += self.get_children_count()
        
        # 직계존속 (부모) - 3년 이상 부양 시
        if self.has_elderly_parent and self.elderly_parent_care_start:
            care_start = datetime.strptime(self.elderly_parent_care_start, "%Y-%m-%d")
            care_years = (datetime.now() - care_start).days / 365.25
            if care_years >= 3:
                count += 1  # 부모 1명 가정
        
        return count
    
    def get_elderly_care_years(self) -> float:
        """노부모 부양 기간 (년)"""
        if not self.elderly_parent_care_start:
            return 0
        start = datetime.strptime(self.elderly_parent_care_start, "%Y-%m-%d")
        today = datetime.now()
        return max(0, round((today - start).days / 365.25, 1))
    
    def is_youth(self) -> bool:
        """청년 여부 (만 19~39세, 미혼)"""
        age = self.get_age()
        return 19 <= age <= 39 and self.marital_status == "SINGLE"
    
    def is_senior(self) -> bool:
        """고령자 여부 (만 65세 이상)"""
        return self.get_age() >= 65


# ============================================================
# 4. 확장된 매칭 엔진
# ============================================================

@dataclass
class EligibilityResult:
    """자격 검증 결과"""
    item: str
    is_valid: bool
    detail: str
    priority: Optional[int] = None
    bonus_points: int = 0


@dataclass 
class MatchingResult:
    """매칭 결과"""
    user_id: str
    user_name: str
    is_eligible: bool
    eligibility_status: str
    priority: Optional[int]
    special_supply_types: List[str]
    total_bonus_points: int
    disqualification_reasons: List[str]
    eligibility_details: List[EligibilityResult]
    
    # 가점 상세
    homeless_period_score: float
    dependents_score: float
    subscription_score: float
    residence_score: float
    total_score: float
    
    recommendation_score: float
    recommendation_reason: str


class ExtendedMatchingEngine:
    """확장된 매칭 엔진"""
    
    def __init__(self, announcement: Dict):
        self.announcement = announcement
        self.eligibility = announcement.get("eligibility", {})
        
    def check_age(self, user: ExtendedUserProfile) -> EligibilityResult:
        """연령 요건 체크"""
        age = user.get_age()
        is_valid = user.is_adult()
        
        if is_valid:
            detail = f"만 {age}세 - 성년 요건 충족"
        else:
            detail = f"만 {age}세 - 미성년자 (만 19세 이상 필요)"
        
        return EligibilityResult("연령", is_valid, detail)
    
    def check_residence(self, user: ExtendedUserProfile) -> EligibilityResult:
        """거주지 요건 체크"""
        required_region = self.eligibility.get("residency_requirement", "")
        user_region = user.residence_region
        
        # 서울 거주 요건 체크
        is_valid = "서울" in user_region
        
        if is_valid:
            years = user.get_residence_period_years()
            detail = f"{user_region} {user.residence_district} 거주 ({years}년) - 요건 충족"
        else:
            detail = f"{user_region} 거주 - 서울 거주 요건 미충족"
        
        return EligibilityResult("거주지", is_valid, detail)
    
    def check_householder(self, user: ExtendedUserProfile) -> EligibilityResult:
        """세대주 요건 체크 (노부모부양 특공 등에 필요)"""
        is_valid = user.is_householder
        
        if is_valid:
            detail = "세대주 - 요건 충족"
        else:
            detail = "세대원 - 일부 특별공급은 세대주만 신청 가능"
        
        return EligibilityResult("세대주", is_valid, detail)
    
    def check_homeless(self, user: ExtendedUserProfile) -> EligibilityResult:
        """무주택 요건 체크 (본인 + 배우자)"""
        is_valid = user.is_homeless and user.spouse_is_homeless
        
        if is_valid:
            months = user.get_homeless_period_months()
            years = user.get_homeless_period_years()
            detail = f"무주택 {months}개월 ({years}년) - 무주택세대구성원 요건 충족"
        else:
            if not user.is_homeless:
                detail = "본인 유주택 - 무주택세대구성원 요건 미충족"
            else:
                detail = "배우자 유주택 - 무주택세대구성원 요건 미충족"
        
        return EligibilityResult("무주택", is_valid, detail)
    
    def check_income(self, user: ExtendedUserProfile) -> EligibilityResult:
        """소득 요건 체크"""
        household_size = user.household_members
        household_income = user.get_household_income()
        is_dual = user.is_dual_income
        
        # 기준 소득 (130%)
        base_income = URBAN_WORKER_INCOME_2024.get(min(household_size, 6), URBAN_WORKER_INCOME_2024[6])
        
        # 1인가구 +20%p, 2인가구 +10%p 가산
        if household_size == 1:
            base_income = int(base_income * 1.2)  # 90% → 실질 적용
        elif household_size == 2:
            base_income = int(base_income * 1.1)  # 80% → 실질 적용
        
        limit_130 = int(base_income * 1.3)
        
        # 맞벌이 완화 (200%)
        if is_dual:
            limit_130 = int(base_income * 2.0)
        
        if household_income <= limit_130:
            percent = round(household_income / base_income * 100, 1)
            detail = f"가구소득 {household_income:,}원 ≤ {limit_130:,}원 (130%{'맞벌이 200%' if is_dual else ''}) - 1순위"
            return EligibilityResult("소득", True, detail, priority=1)
        else:
            detail = f"가구소득 {household_income:,}원 > {limit_130:,}원 (130%) - 2순위"
            return EligibilityResult("소득", True, detail, priority=2)
    
    def check_assets(self, user: ExtendedUserProfile) -> EligibilityResult:
        """자산 요건 체크"""
        asset_limit = 361_000_000  # 3억 6,100만원
        car_limit = 36_830_000     # 3,683만원
        
        asset_ok = user.total_assets <= asset_limit
        car_ok = user.car_value <= car_limit
        
        is_valid = asset_ok and car_ok
        
        details = []
        if asset_ok:
            details.append(f"총자산 {user.total_assets:,}원 ≤ {asset_limit:,}원 ✓")
        else:
            details.append(f"총자산 {user.total_assets:,}원 > {asset_limit:,}원 ✗")
        
        if car_ok:
            details.append(f"자동차 {user.car_value:,}원 ≤ {car_limit:,}원 ✓")
        else:
            details.append(f"자동차 {user.car_value:,}원 > {car_limit:,}원 ✗")
        
        return EligibilityResult("자산", is_valid, " / ".join(details))
    
    def check_subscription(self, user: ExtendedUserProfile) -> EligibilityResult:
        """청약통장 요건 체크"""
        months = user.get_subscription_months()
        deposits = user.subscription_deposit_count
        
        # 일반적으로 6개월 이상, 6회 이상 납입 필요
        is_valid = months >= 6 and deposits >= 6
        
        if is_valid:
            detail = f"가입 {months}개월, 납입 {deposits}회 - 요건 충족"
        else:
            issues = []
            if months < 6:
                issues.append(f"가입기간 {months}개월 < 6개월")
            if deposits < 6:
                issues.append(f"납입횟수 {deposits}회 < 6회")
            detail = " / ".join(issues) + " - 요건 미충족"
        
        return EligibilityResult("청약통장", is_valid, detail)
    
    def check_special_supply(self, user: ExtendedUserProfile) -> Tuple[List[str], int, str]:
        """특별공급 자격 및 가점 체크"""
        special_types = []
        bonus_points = 0
        details = []
        
        # 1. 신혼부부 체크
        if user.is_newlywed():
            special_types.append("신혼부부")
            bonus_points += 1
            years = user.get_marriage_years()
            if years:
                details.append(f"신혼부부 (혼인 {years}년) +1점")
            else:
                details.append("예비신혼부부 +1점")
        
        # 2. 다자녀 체크
        if user.is_multi_child_family():
            special_types.append("다자녀가구")
            count = user.get_minor_children_count()
            details.append(f"다자녀가구 (미성년 {count}명)")
        
        # 3. 노부모부양 체크
        if user.has_elderly_parent:
            care_years = user.get_elderly_care_years()
            if care_years >= 3 and user.is_householder:
                special_types.append("노부모부양")
                details.append(f"노부모부양 (부양 {care_years}년)")
            elif not user.is_householder:
                details.append("노부모부양 - 세대주 아님 (미인정)")
            elif care_years < 3:
                details.append(f"노부모부양 - 부양기간 {care_years}년 < 3년 (미인정)")
        
        # 4. 한부모가족 체크
        if user.is_single_parent():
            young = user.get_young_children_count()
            if young > 0:
                special_types.append("한부모가족")
                details.append(f"한부모가족 (6세이하 {young}명)")
        
        # 5. 청년 체크
        if user.is_youth():
            special_types.append("청년")
            details.append(f"청년 (만 {user.get_age()}세, 미혼)")
        
        # 6. 고령자 체크
        if user.is_senior():
            special_types.append("고령자")
            details.append(f"고령자 (만 {user.get_age()}세)")
        
        # 7. 기초수급자/장애인 체크
        if user.is_welfare_recipient:
            special_types.append("기초수급자")
            details.append("기초생활수급자/차상위")
        
        if user.is_disabled:
            special_types.append("장애인")
            grade = user.disability_grade or "미등록"
            details.append(f"장애인 ({grade}급)")
        
        if not details:
            details.append("해당없음")
        
        return special_types, bonus_points, " / ".join(details)
    
    def calculate_scores(self, user: ExtendedUserProfile) -> Dict[str, float]:
        """가점 계산"""
        scores = {}
        
        # 1. 무주택 기간 점수 (최대 32점)
        homeless_years = user.get_homeless_period_years()
        if homeless_years < 1:
            scores["homeless"] = 2
        elif homeless_years < 2:
            scores["homeless"] = 4
        elif homeless_years < 3:
            scores["homeless"] = 6
        elif homeless_years < 4:
            scores["homeless"] = 8
        elif homeless_years < 5:
            scores["homeless"] = 10
        elif homeless_years < 6:
            scores["homeless"] = 12
        elif homeless_years < 7:
            scores["homeless"] = 14
        elif homeless_years < 8:
            scores["homeless"] = 16
        elif homeless_years < 9:
            scores["homeless"] = 18
        elif homeless_years < 10:
            scores["homeless"] = 20
        elif homeless_years < 11:
            scores["homeless"] = 22
        elif homeless_years < 12:
            scores["homeless"] = 24
        elif homeless_years < 13:
            scores["homeless"] = 26
        elif homeless_years < 14:
            scores["homeless"] = 28
        elif homeless_years < 15:
            scores["homeless"] = 30
        else:
            scores["homeless"] = 32
        
        # 2. 부양가족 수 점수 (최대 35점)
        dependents = user.get_dependents_count()
        scores["dependents"] = min(dependents * 5, 35)
        
        # 3. 청약통장 가입 기간 점수 (최대 17점)
        sub_years = user.get_subscription_years()
        if sub_years < 0.5:
            scores["subscription"] = 1
        elif sub_years < 1:
            scores["subscription"] = 2
        elif sub_years < 2:
            scores["subscription"] = 3
        elif sub_years < 3:
            scores["subscription"] = 4
        elif sub_years < 4:
            scores["subscription"] = 5
        elif sub_years < 5:
            scores["subscription"] = 6
        elif sub_years < 6:
            scores["subscription"] = 7
        elif sub_years < 7:
            scores["subscription"] = 8
        elif sub_years < 8:
            scores["subscription"] = 9
        elif sub_years < 9:
            scores["subscription"] = 10
        elif sub_years < 10:
            scores["subscription"] = 11
        elif sub_years < 11:
            scores["subscription"] = 12
        elif sub_years < 12:
            scores["subscription"] = 13
        elif sub_years < 13:
            scores["subscription"] = 14
        elif sub_years < 14:
            scores["subscription"] = 15
        elif sub_years < 15:
            scores["subscription"] = 16
        else:
            scores["subscription"] = 17
        
        # 4. 해당 지역 거주 기간 점수 (최대 15점)
        residence_years = user.get_residence_period_years()
        scores["residence"] = min(int(residence_years), 15)
        
        # 5. 총점
        scores["total"] = scores["homeless"] + scores["dependents"] + scores["subscription"] + scores["residence"]
        
        return scores
    
    def match(self, user: ExtendedUserProfile) -> MatchingResult:
        """매칭 실행"""
        disqualification_reasons = []
        eligibility_details = []
        
        # 1. 연령 체크
        age_result = self.check_age(user)
        eligibility_details.append(age_result)
        if not age_result.is_valid:
            disqualification_reasons.append(age_result.detail)
        
        # 2. 거주지 체크
        residence_result = self.check_residence(user)
        eligibility_details.append(residence_result)
        if not residence_result.is_valid:
            disqualification_reasons.append(residence_result.detail)
        
        # 3. 세대주 체크
        householder_result = self.check_householder(user)
        eligibility_details.append(householder_result)
        # 세대주 아니어도 일반공급 가능하므로 부적격 사유에 추가 안함
        
        # 4. 무주택 체크
        homeless_result = self.check_homeless(user)
        eligibility_details.append(homeless_result)
        if not homeless_result.is_valid:
            disqualification_reasons.append(homeless_result.detail)
        
        # 5. 소득 체크
        income_result = self.check_income(user)
        eligibility_details.append(income_result)
        priority = income_result.priority
        
        # 6. 자산 체크
        asset_result = self.check_assets(user)
        eligibility_details.append(asset_result)
        if not asset_result.is_valid:
            disqualification_reasons.append(asset_result.detail)
        
        # 7. 청약통장 체크
        subscription_result = self.check_subscription(user)
        eligibility_details.append(subscription_result)
        if not subscription_result.is_valid:
            disqualification_reasons.append(subscription_result.detail)
        
        # 8. 특별공급 체크
        special_types, bonus_points, special_detail = self.check_special_supply(user)
        eligibility_details.append(EligibilityResult("특별공급", len(special_types) > 0, special_detail, bonus_points=bonus_points))
        
        # 9. 가점 계산
        scores = self.calculate_scores(user)
        
        # 최종 적격 여부
        is_eligible = len(disqualification_reasons) == 0
        eligibility_status = "적격" if is_eligible else "부적격"
        
        # 추천 점수 (0~100)
        if is_eligible:
            # 순위 (40점)
            rec_score = 40 if priority == 1 else 20
            # 특별공급 가점 (20점)
            rec_score += bonus_points * 20
            # 가점 비율 (40점) - 총점 84점 기준
            rec_score += (scores["total"] / 84) * 40
            rec_score = round(min(rec_score, 100), 1)
            
            reasons = []
            if priority == 1:
                reasons.append("1순위")
            if special_types:
                reasons.append("+".join(special_types))
            if scores["homeless"] >= 20:
                reasons.append(f"무주택 {user.get_homeless_period_years()}년")
            
            recommendation_reason = ", ".join(reasons) if reasons else "기본 자격 충족"
        else:
            rec_score = 0.0
            recommendation_reason = "자격 미충족"
        
        return MatchingResult(
            user_id=user.id,
            user_name=user.name,
            is_eligible=is_eligible,
            eligibility_status=eligibility_status,
            priority=priority if is_eligible else None,
            special_supply_types=special_types,
            total_bonus_points=bonus_points,
            disqualification_reasons=disqualification_reasons,
            eligibility_details=eligibility_details,
            homeless_period_score=scores["homeless"],
            dependents_score=scores["dependents"],
            subscription_score=scores["subscription"],
            residence_score=scores["residence"],
            total_score=scores["total"],
            recommendation_score=rec_score,
            recommendation_reason=recommendation_reason
        )


# ============================================================
# 5. 테스트용 가상 사용자 (확장된 프로필)
# ============================================================

def create_test_users() -> List[ExtendedUserProfile]:
    """다양한 케이스의 테스트 사용자 생성"""
    
    users = [
        # 케이스 1: 1순위 적격 - 청년 1인 가구
        ExtendedUserProfile(
            id="USER_001",
            name="김청년",
            birth_date="1995-03-15",
            residence_region="서울특별시",
            residence_district="강남구",
            residence_start_date="2022-01-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2020-01-01",
            is_householder=True,
            marital_status="SINGLE",
            household_members=1,
            monthly_income=3_000_000,
            total_assets=50_000_000,
            car_value=0,
            subscription_start_date="2019-06-01",
            subscription_deposit_count=60,
        ),
        
        # 케이스 2: 1순위 + 신혼부부 가점
        ExtendedUserProfile(
            id="USER_002",
            name="이신혼",
            birth_date="1992-07-20",
            residence_region="서울특별시",
            residence_district="송파구",
            residence_start_date="2020-06-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2018-01-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2023-05-01",
            household_members=2,
            children_info=[],
            monthly_income=3_500_000,
            spouse_monthly_income=3_000_000,
            is_dual_income=True,
            total_assets=150_000_000,
            car_value=15_000_000,
            subscription_start_date="2018-01-01",
            subscription_deposit_count=72,
        ),
        
        # 케이스 3: 1순위 + 다자녀
        ExtendedUserProfile(
            id="USER_003",
            name="박다둥",
            birth_date="1985-11-08",
            residence_region="서울특별시",
            residence_district="노원구",
            residence_start_date="2015-03-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2012-01-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2012-03-15",
            household_members=5,
            children_info=[
                {"birth_date": "2013-05-01", "is_adopted": False},
                {"birth_date": "2016-08-15", "is_adopted": False},
                {"birth_date": "2020-02-20", "is_adopted": False},
            ],
            monthly_income=5_000_000,
            spouse_monthly_income=4_000_000,
            is_dual_income=True,
            total_assets=200_000_000,
            car_value=20_000_000,
            subscription_start_date="2010-01-01",
            subscription_deposit_count=150,
        ),
        
        # 케이스 4: 2순위 (소득 초과)
        ExtendedUserProfile(
            id="USER_004",
            name="최고소득",
            birth_date="1988-02-28",
            residence_region="서울특별시",
            residence_district="강서구",
            residence_start_date="2021-01-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2021-01-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2020-09-01",
            household_members=3,
            children_info=[
                {"birth_date": "2022-01-01", "is_adopted": False},
            ],
            monthly_income=8_000_000,
            spouse_monthly_income=4_000_000,
            is_dual_income=True,
            total_assets=300_000_000,
            car_value=30_000_000,
            subscription_start_date="2015-01-01",
            subscription_deposit_count=100,
        ),
        
        # 케이스 5: 부적격 - 유주택
        ExtendedUserProfile(
            id="USER_005",
            name="정유주택",
            birth_date="1980-06-10",
            residence_region="서울특별시",
            residence_district="마포구",
            residence_start_date="2010-01-01",
            is_homeless=False,  # 유주택!
            spouse_is_homeless=True,
            homeless_start_date="",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2010-04-20",
            household_members=4,
            children_info=[
                {"birth_date": "2012-05-01", "is_adopted": False},
                {"birth_date": "2015-08-15", "is_adopted": False},
            ],
            monthly_income=5_000_000,
            spouse_monthly_income=3_000_000,
            is_dual_income=True,
            total_assets=500_000_000,
            car_value=40_000_000,
            subscription_start_date="2005-01-01",
            subscription_deposit_count=200,
        ),
        
        # 케이스 6: 부적격 - 경기도 거주
        ExtendedUserProfile(
            id="USER_006",
            name="강경기",
            birth_date="1990-09-25",
            residence_region="경기도",  # 서울 아님!
            residence_district="성남시",
            residence_start_date="2018-01-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2018-01-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2022-01-01",
            household_members=2,
            monthly_income=3_000_000,
            spouse_monthly_income=2_000_000,
            is_dual_income=True,
            total_assets=100_000_000,
            car_value=0,
            subscription_start_date="2015-01-01",
            subscription_deposit_count=100,
        ),
        
        # 케이스 7: 부적격 - 자산 초과
        ExtendedUserProfile(
            id="USER_007",
            name="송부자",
            birth_date="1975-12-01",
            residence_region="서울특별시",
            residence_district="서초구",
            residence_start_date="2000-01-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2015-01-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2005-08-15",
            household_members=3,
            children_info=[
                {"birth_date": "2007-03-01", "is_adopted": False},
            ],
            monthly_income=4_000_000,
            spouse_monthly_income=3_000_000,
            is_dual_income=True,
            total_assets=400_000_000,  # 초과!
            car_value=50_000_000,      # 초과!
            subscription_start_date="2000-01-01",
            subscription_deposit_count=250,
        ),
        
        # 케이스 8: 1순위 + 노부모부양
        ExtendedUserProfile(
            id="USER_008",
            name="윤효도",
            birth_date="1982-04-18",
            residence_region="서울특별시",
            residence_district="동대문구",
            residence_start_date="2010-01-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2010-01-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2015-06-20",
            household_members=4,
            children_info=[
                {"birth_date": "2018-01-01", "is_adopted": False},
            ],
            has_elderly_parent=True,
            elderly_parent_care_start="2018-01-01",  # 7년 부양
            monthly_income=5_000_000,
            spouse_monthly_income=3_500_000,
            is_dual_income=True,
            total_assets=180_000_000,
            car_value=25_000_000,
            subscription_start_date="2008-01-01",
            subscription_deposit_count=180,
        ),
        
        # 케이스 9: 부적격 - 미성년자
        ExtendedUserProfile(
            id="USER_009",
            name="한미성년",
            birth_date="2008-08-08",  # 17세
            residence_region="서울특별시",
            residence_district="중구",
            residence_start_date="2020-01-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2020-01-01",
            is_householder=False,
            marital_status="SINGLE",
            household_members=3,
            monthly_income=0,
            total_assets=0,
            car_value=0,
            subscription_start_date="",
            subscription_deposit_count=0,
        ),
        
        # 케이스 10: 1순위 경계선 + 청약통장 미달
        ExtendedUserProfile(
            id="USER_010",
            name="임경계",
            birth_date="1993-01-30",
            residence_region="서울특별시",
            residence_district="영등포구",
            residence_start_date="2023-06-01",
            is_homeless=True,
            spouse_is_homeless=True,
            homeless_start_date="2023-06-01",
            is_householder=True,
            marital_status="MARRIED",
            marriage_date="2024-06-01",  # 신혼 6개월
            household_members=2,
            monthly_income=4_000_000,
            spouse_monthly_income=3_040_000,  # 합계 130% 정확히
            is_dual_income=True,
            total_assets=100_000_000,
            car_value=10_000_000,
            subscription_start_date="2025-01-01",  # 11개월
            subscription_deposit_count=4,  # 4회 (미달!)
        ),
    ]
    
    return users


# ============================================================
# 6. 메인 실행
# ============================================================

if __name__ == "__main__":
    from pprint import pprint
    
    # 공고 정보 (SH 장기미임대)
    announcement = {
        "announcement_info": {
            "title": "2025년 장기미임대 매입임대주택 수시 입주자 모집",
            "organization": "SH서울주택도시공사",
        },
        "eligibility": {
            "residency_requirement": "서울특별시 거주자",
        }
    }
    
    # 매칭 엔진 생성
    engine = ExtendedMatchingEngine(announcement)
    
    # 테스트 사용자 생성
    users = create_test_users()
    
    print("=" * 80)
    print("🏠 확장된 사용자 프로필 매칭 시뮬레이션 v2.0")
    print("=" * 80)
    
    for user in users:
        result = engine.match(user)
        
        status_emoji = "✅" if result.is_eligible else "❌"
        print(f"\n{status_emoji} [{result.user_id}] {result.user_name}")
        print(f"   나이: 만 {user.get_age()}세 | 거주: {user.residence_region} {user.residence_district}")
        print(f"   가구: {user.household_members}명 | 소득: {user.get_household_income():,}원/월 | 맞벌이: {'Y' if user.is_dual_income else 'N'}")
        print(f"   무주택: {user.get_homeless_period_years()}년 | 청약통장: {user.get_subscription_months()}개월/{user.subscription_deposit_count}회")
        print(f"   → 결과: {result.eligibility_status} | 순위: {result.priority or '-'}순위")
        print(f"   → 특별공급: {', '.join(result.special_supply_types) or '-'} | 가점: {result.total_bonus_points}점")
        print(f"   → 가점상세: 무주택{result.homeless_period_score} + 부양{result.dependents_score} + 통장{result.subscription_score} + 거주{result.residence_score} = {result.total_score}점")
        print(f"   → 추천점수: {result.recommendation_score}점 | 사유: {result.recommendation_reason}")
        
        if not result.is_eligible:
            print(f"   ⚠️ 부적격 사유:")
            for reason in result.disqualification_reasons:
                print(f"      - {reason}")
    
    # 요약
    print("\n" + "=" * 80)
    print("📊 요약")
    print("=" * 80)
    
    eligible = [u for u in users if engine.match(u).is_eligible]
    print(f"적격: {len(eligible)}명 / 부적격: {len(users) - len(eligible)}명")
