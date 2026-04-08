# -*- coding: utf-8 -*-
"""
자격 기준 조회 서비스
DB에서 소득/자산 기준을 조회하여 정확한 자격 판단 지원

생성일: 2025-12-16
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from typing import Optional, Dict, List
from datetime import date


class EligibilityStandardsService:
    """소득/자산 기준 조회 서비스"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.current_year = date.today().year
    
    async def get_income_standard(
        self, 
        household_size: int, 
        percentile: int,
        year: int = None
    ) -> Optional[int]:
        """
        가구원 수와 분위에 따른 소득 기준 조회
        
        Args:
            household_size: 가구원 수 (1~6)
            percentile: 분위 (50, 70, 100, 120, 130, 140, 150)
            year: 기준 연도 (기본값: 현재 연도)
        
        Returns:
            월 소득 기준 (원), 없으면 None
        """
        year = year or self.current_year
        
        # 가구원 수 보정 (6명 초과는 6명 기준 적용)
        household_size = min(max(household_size, 1), 6)
        
        query = text("""
            SELECT monthly_income 
            FROM income_standards 
            WHERE year = :year 
              AND category = 'urban_worker'
              AND household_size = :household_size 
              AND percentile = :percentile
            LIMIT 1
        """)
        
        result = await self.db.execute(query, {
            "year": year,
            "household_size": household_size,
            "percentile": percentile
        })
        
        row = result.fetchone()
        return row[0] if row else None
    
    async def get_income_standards_for_household(
        self, 
        household_size: int,
        year: int = None
    ) -> Dict[int, int]:
        """
        특정 가구원 수에 대한 모든 분위별 소득 기준 조회
        
        Returns:
            {50: 1944429, 70: 2722201, 100: 3888858, ...}
        """
        year = year or self.current_year
        household_size = min(max(household_size, 1), 6)
        
        query = text("""
            SELECT percentile, monthly_income 
            FROM income_standards 
            WHERE year = :year 
              AND category = 'urban_worker'
              AND household_size = :household_size
            ORDER BY percentile
        """)
        
        result = await self.db.execute(query, {
            "year": year,
            "household_size": household_size
        })
        
        return {row[0]: row[1] for row in result.fetchall()}
    
    async def get_asset_standard(
        self, 
        supply_type: str,
        asset_type: str = 'total_asset',
        year: int = None
    ) -> Optional[int]:
        """
        공급유형별 자산 기준 조회
        
        Args:
            supply_type: 공급유형 (public_rental, newlywed, youth 등)
            asset_type: 자산 유형 (total_asset, car)
            year: 기준 연도
        
        Returns:
            자산 기준 (원), 없으면 None
        """
        year = year or self.current_year
        
        query = text("""
            SELECT max_amount 
            FROM asset_standards 
            WHERE year = :year 
              AND supply_type = :supply_type 
              AND asset_type = :asset_type
            LIMIT 1
        """)
        
        result = await self.db.execute(query, {
            "year": year,
            "supply_type": supply_type,
            "asset_type": asset_type
        })
        
        row = result.fetchone()
        return row[0] if row else None
    
    async def get_eligibility_rules(
        self, 
        supply_type: str
    ) -> List[Dict]:
        """
        공급유형별 자격 조건 규칙 조회
        
        Returns:
            [{"rule_type": "age", "operator": "between", "value_min": 19, "value_max": 39, ...}, ...]
        """
        query = text("""
            SELECT rule_type, operator, value_min, value_max, value_text, is_required, description
            FROM eligibility_rules 
            WHERE supply_type = :supply_type
            ORDER BY priority, id
        """)
        
        result = await self.db.execute(query, {"supply_type": supply_type})
        
        rules = []
        for row in result.fetchall():
            rules.append({
                "rule_type": row[0],
                "operator": row[1],
                "value_min": row[2],
                "value_max": row[3],
                "value_text": row[4],
                "is_required": row[5],
                "description": row[6]
            })
        
        return rules
    
    async def check_income_eligibility(
        self,
        monthly_income: int,  # 만원 단위
        household_size: int,
        percentile_limit: int,  # 허용 분위 (예: 130 = 130% 이하)
        year: int = None
    ) -> Dict:
        """
        소득 자격 충족 여부 확인
        
        Returns:
            {
                "eligible": True/False,
                "user_income": 250,
                "income_limit": 505,
                "percentile": 130,
                "margin": 255,
                "message": "소득 기준 충족 (130% 이하)"
            }
        """
        year = year or self.current_year
        
        # DB에서 기준 조회 (원 단위)
        income_limit_won = await self.get_income_standard(household_size, percentile_limit, year)
        
        if not income_limit_won:
            return {
                "eligible": None,
                "message": "소득 기준 정보를 찾을 수 없습니다."
            }
        
        # 만원 단위로 변환
        income_limit = income_limit_won // 10000
        user_income = monthly_income or 0
        
        eligible = user_income <= income_limit
        margin = income_limit - user_income
        
        return {
            "eligible": eligible,
            "user_income": user_income,
            "income_limit": income_limit,
            "income_limit_won": income_limit_won,
            "percentile": percentile_limit,
            "margin": margin,
            "message": f"소득 기준 {'충족' if eligible else '미충족'} (도시근로자 {percentile_limit}% = {income_limit}만원)"
        }
    
    async def check_asset_eligibility(
        self,
        total_assets: int,  # 만원 단위
        supply_type: str,
        year: int = None
    ) -> Dict:
        """
        자산 자격 충족 여부 확인
        """
        year = year or self.current_year
        
        # DB에서 기준 조회 (원 단위)
        asset_limit_won = await self.get_asset_standard(supply_type, 'total_asset', year)
        
        if not asset_limit_won:
            # 기본값 사용
            asset_limit_won = 361000000
        
        # 만원 단위로 변환
        asset_limit = asset_limit_won // 10000
        user_assets = total_assets or 0
        
        eligible = user_assets <= asset_limit
        
        return {
            "eligible": eligible,
            "user_assets": user_assets,
            "asset_limit": asset_limit,
            "asset_limit_won": asset_limit_won,
            "message": f"자산 기준 {'충족' if eligible else '미충족'} (기준: {asset_limit / 10000:.2f}억원)"
        }
    
    async def get_full_eligibility_check(
        self,
        user_profile: Dict,
        supply_type: str
    ) -> Dict:
        """
        전체 자격 조건 검사
        
        Returns:
            {
                "overall_eligible": True/False,
                "income_check": {...},
                "asset_check": {...},
                "rule_checks": [...],
                "confidence": 95,
                "summary": "..."
            }
        """
        household_size = user_profile.get('householdCount') or user_profile.get('household_count', 1)
        monthly_income = user_profile.get('monthlyIncome') or user_profile.get('monthly_income', 0)
        total_assets = user_profile.get('totalAssets') or user_profile.get('total_assets', 0)
        
        # 공급유형별 소득 기준 분위
        income_percentile_map = {
            'youth': 100,
            'newlywed': 130,
            'multi_child': 120,
            'single_parent': 70,
            'elderly_support': 120,
            'first_time': 130,
            'public_rental': 100,
            'general': 100
        }
        
        percentile = income_percentile_map.get(supply_type, 100)
        
        # 소득 검사
        income_check = await self.check_income_eligibility(
            monthly_income, household_size, percentile
        )
        
        # 자산 검사
        asset_check = await self.check_asset_eligibility(
            total_assets, supply_type
        )
        
        # 규칙 검사
        rules = await self.get_eligibility_rules(supply_type)
        rule_checks = []
        
        for rule in rules:
            check_result = self._check_rule(user_profile, rule)
            rule_checks.append(check_result)
        
        # 전체 결과
        overall_eligible = (
            income_check.get('eligible', False) and 
            asset_check.get('eligible', False) and
            all(r.get('met', False) for r in rule_checks if r.get('is_required', True))
        )
        
        # 신뢰도 계산
        confidence = 95 if overall_eligible else 90
        
        return {
            "overall_eligible": overall_eligible,
            "income_check": income_check,
            "asset_check": asset_check,
            "rule_checks": rule_checks,
            "confidence": confidence,
            "supply_type": supply_type,
            "summary": self._build_summary(overall_eligible, income_check, asset_check, rule_checks)
        }
    
    def _check_rule(self, user_profile: Dict, rule: Dict) -> Dict:
        """개별 규칙 검사"""
        rule_type = rule['rule_type']
        operator = rule['operator']
        value_min = rule.get('value_min')
        value_max = rule.get('value_max')
        description = rule.get('description', '')
        
        # 프로필에서 해당 값 추출
        user_value = None
        
        if rule_type == 'age':
            birth_date = user_profile.get('birthDate') or user_profile.get('birth_date')
            if birth_date:
                from datetime import datetime
                try:
                    for fmt in ['%Y-%m-%d', '%Y.%m.%d', '%Y/%m/%d']:
                        try:
                            bd = datetime.strptime(birth_date, fmt).date()
                            today = date.today()
                            user_value = today.year - bd.year
                            if (today.month, today.day) < (bd.month, bd.day):
                                user_value -= 1
                            break
                        except:
                            continue
                except:
                    pass
        
        elif rule_type == 'homeless':
            is_homeless = user_profile.get('isHomeless') or user_profile.get('housing_status') == 'homeless'
            user_value = 1 if is_homeless else 0
        
        elif rule_type == 'minor_count':
            user_value = user_profile.get('minorCount') or user_profile.get('minor_count', 0)
            hm = user_profile.get('household_members', {})
            if isinstance(hm, dict):
                user_value = hm.get('minor_count', user_value)
        
        elif rule_type == 'marriage_years':
            marriage_date = user_profile.get('marriageDate') or user_profile.get('marriage_date')
            if marriage_date:
                from datetime import datetime
                try:
                    for fmt in ['%Y-%m-%d', '%Y.%m.%d', '%Y/%m/%d']:
                        try:
                            md = datetime.strptime(marriage_date, fmt).date()
                            today = date.today()
                            user_value = today.year - md.year
                            if (today.month, today.day) < (md.month, md.day):
                                user_value -= 1
                            break
                        except:
                            continue
                except:
                    pass
        
        elif rule_type == 'single_parent':
            is_sp = user_profile.get('isSingleParent') or user_profile.get('is_single_parent', False)
            hm = user_profile.get('household_members', {})
            if isinstance(hm, dict):
                is_sp = is_sp or hm.get('single_parent', False)
            user_value = 1 if is_sp else 0
        
        elif rule_type == 'elderly_parent':
            hm = user_profile.get('household_members', {})
            has_elderly = hm.get('elderly_parent', False) if isinstance(hm, dict) else False
            user_value = 1 if has_elderly else 0
        
        # 조건 검사
        met = False
        if user_value is not None:
            if operator == '==':
                met = user_value == value_min
            elif operator == '>=':
                met = user_value >= value_min
            elif operator == '<=':
                met = user_value <= value_max if value_max else user_value <= value_min
            elif operator == 'between':
                met = value_min <= user_value <= value_max
        
        return {
            "rule_type": rule_type,
            "description": description,
            "user_value": user_value,
            "required_value": f"{value_min}~{value_max}" if operator == 'between' else str(value_min or value_max),
            "met": met,
            "is_required": rule.get('is_required', True)
        }
    
    def _build_summary(self, eligible: bool, income: Dict, asset: Dict, rules: List) -> str:
        """결과 요약 생성"""
        if eligible:
            return f"자격 조건을 충족합니다. 소득 {income.get('user_income', 0)}만원 (기준: {income.get('income_limit', 0)}만원 이하), 자산 {asset.get('user_assets', 0)}만원 (기준: {asset.get('asset_limit', 0)}만원 이하)"
        else:
            reasons = []
            if not income.get('eligible', True):
                reasons.append(f"소득 초과 ({income.get('user_income', 0)}만원 > {income.get('income_limit', 0)}만원)")
            if not asset.get('eligible', True):
                reasons.append(f"자산 초과")
            for r in rules:
                if r.get('is_required') and not r.get('met'):
                    reasons.append(r.get('description', r.get('rule_type')))
            
            return "자격 미충족: " + ", ".join(reasons) if reasons else "자격 조건을 충족하지 않습니다."
