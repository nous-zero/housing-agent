"""
프로필 등록 100개 무작위 테스트 스크립트
- 목적: 다양한 입력 조합으로 프로필 등록 API 테스트
- 실행: python test_profile_registration.py

작성일: 2025-12-16
"""

import requests
import random
import json
from datetime import datetime, timedelta
import time

# API 설정
API_BASE = "http://localhost:8000/api/v1"

# 테스트 데이터 풀
NAMES = ["김철수", "이영희", "박민수", "최지은", "정현우", "강수진", "조민호", "윤서연", "장동건", "한가인",
         "임꺽정", "홍길동", "성춘향", "이몽룡", "심청이", "흥부", "놀부", "콩쥐", "팥쥐", "선녀"]

SIDO_LIST = ['서울특별시', '부산광역시', '대구광역시', '인천광역시', '광주광역시',
             '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도']

SIGUNGU_MAP = {
    '서울특별시': ['강남구', '강동구', '강북구', '강서구', '관악구', '송파구', '마포구'],
    '부산광역시': ['해운대구', '수영구', '남구', '동래구'],
    '경기도': ['성남시', '수원시', '용인시', '고양시', '안양시'],
}

HOUSING_STATUS = ['homeless', 'owner', 'renter', None]

SPECIAL_CATEGORIES = ['newlywed', 'single_parent', 'multi_child', 'elderly_support', 
                      'disabled', 'veteran', 'youth', 'senior']

# 테스트 결과 저장
results = {
    "total": 0,
    "success": 0,
    "failed": 0,
    "errors": []
}


def generate_random_phone():
    """무작위 전화번호 생성"""
    return f"010{random.randint(10000000, 99999999)}"


def generate_random_date(start_year=1960, end_year=2005):
    """무작위 생년월일 생성"""
    year = random.randint(start_year, end_year)
    month = random.randint(1, 12)
    day = random.randint(1, 28)
    return f"{year}-{month:02d}-{day:02d}"


def generate_random_marriage_date():
    """무작위 혼인일 생성 (최근 7년 이내)"""
    days_ago = random.randint(0, 365 * 7)
    date = datetime.now() - timedelta(days=days_ago)
    return date.strftime("%Y-%m-%d")


def generate_test_profile(test_num):
    """무작위 테스트 프로필 생성"""
    
    # 기본 정보
    name = random.choice(NAMES) + str(test_num)
    phone = generate_random_phone()
    email = f"test{test_num}@example.com" if random.random() > 0.3 else None
    birth_date = generate_random_date() if random.random() > 0.2 else None
    
    # 주소
    current_address = f"서울시 강남구 테헤란로 {random.randint(1, 500)}" if random.random() > 0.5 else None
    workplace_address = f"서울시 종로구 세종대로 {random.randint(1, 200)}" if random.random() > 0.7 else None
    
    # 가구원 정보
    total_count = random.randint(1, 6) if random.random() > 0.2 else None
    minor_count = random.randint(0, 3) if random.random() > 0.3 else None
    
    # 특수 상태 (논리적 일관성 테스트)
    newlywed_status = random.random() > 0.7
    single_parent = random.random() > 0.8
    elderly_parent = random.random() > 0.8
    has_disabled = random.random() > 0.9
    
    household_members = {
        "total_count": total_count,
        "minor_count": minor_count,
        "pregnant_count": random.randint(0, 2) if random.random() > 0.9 else 0,
        "newlywed_status": newlywed_status,
        "single_parent": single_parent,
        "elderly_parent": elderly_parent,
        "has_disabled": has_disabled
    }
    
    # 소득/자산 정보
    monthly_income = random.randint(100, 1000) if random.random() > 0.2 else None
    total_assets = random.randint(1000, 50000) if random.random() > 0.3 else None
    income_level = random.randint(1, 10) if random.random() > 0.5 else None
    
    # 주택 상태
    housing_status = random.choice(HOUSING_STATUS)
    
    # 청약통장
    subscription_months = random.randint(0, 180) if random.random() > 0.3 else None
    
    # 무주택 기간
    homeless_period_years = random.randint(0, 20) if housing_status == 'homeless' and random.random() > 0.3 else None
    
    # 혼인 정보 (논리적 일관성 테스트)
    marriage_date = None
    marital_status = 'single'
    
    if newlywed_status:
        marriage_date = generate_random_marriage_date() if random.random() > 0.3 else None  # 일부러 누락 케이스
        marital_status = 'married'
    elif random.random() > 0.8:
        # 미혼인데 결혼일 있는 케이스 (에러 케이스)
        marriage_date = generate_random_marriage_date()
    
    # 희망 지역
    preferred_locations = None
    if random.random() > 0.3:
        selected_sido = random.sample(SIDO_LIST, random.randint(1, 3))
        selected_sigungu = []
        for sido in selected_sido:
            if sido in SIGUNGU_MAP and random.random() > 0.5:
                selected_sigungu.extend(random.sample(SIGUNGU_MAP[sido], 
                                        min(2, len(SIGUNGU_MAP[sido]))))
        
        preferred_locations = {
            "sido_list": selected_sido,
            "sigungu_list": selected_sigungu,
            "dong_list": [],
            "priority_order": list(range(1, len(selected_sido) + 1)),
            "max_commute_time": random.choice([30, 60, 90, None]),
            "prefer_subway": random.choice([True, False, None]),
            "exclude_areas": []
        }
    
    # 특별 카테고리
    special_categories = []
    if random.random() > 0.5:
        special_categories = random.sample(SPECIAL_CATEGORIES, random.randint(1, 3))
    
    # 프로필 데이터 구성
    profile = {
        "name": name,
        "phone": phone,
        "email": email,
        "birth_date": birth_date,
        "current_address": current_address,
        "workplace_address": workplace_address,
        "household_members": household_members,
        "monthly_income": monthly_income,
        "total_assets": total_assets,
        "income_level": income_level,
        "housing_status": housing_status,
        "subscription_months": subscription_months,
        "homeless_period_years": homeless_period_years,
        "marriage_date": marriage_date,
        "marital_status": marital_status,
        "preferred_locations": preferred_locations,
        "special_categories": special_categories
    }
    
    return profile


def test_profile_registration(profile, test_num):
    """프로필 등록 API 테스트"""
    try:
        response = requests.post(
            f"{API_BASE}/profiles",
            json=profile,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        return {
            "test_num": test_num,
            "status_code": response.status_code,
            "success": response.status_code in [200, 201],
            "response": response.json() if response.status_code != 500 else response.text[:500],
            "profile_summary": {
                "name": profile.get("name"),
                "housing_status": profile.get("housing_status"),
                "newlywed": profile.get("household_members", {}).get("newlywed_status"),
                "marriage_date": profile.get("marriage_date"),
                "marital_status": profile.get("marital_status"),
                "has_locations": profile.get("preferred_locations") is not None
            }
        }
    except requests.exceptions.ConnectionError:
        return {
            "test_num": test_num,
            "status_code": None,
            "success": False,
            "response": "Connection Error - 서버가 실행 중인지 확인하세요",
            "profile_summary": {"name": profile.get("name")}
        }
    except Exception as e:
        return {
            "test_num": test_num,
            "status_code": None,
            "success": False,
            "response": str(e),
            "profile_summary": {"name": profile.get("name")}
        }


def run_tests(num_tests=100):
    """테스트 실행"""
    print(f"\n{'='*60}")
    print(f"프로필 등록 테스트 시작 ({num_tests}개)")
    print(f"{'='*60}\n")
    
    results["total"] = num_tests
    error_details = []
    
    for i in range(1, num_tests + 1):
        profile = generate_test_profile(i)
        result = test_profile_registration(profile, i)
        
        if result["success"]:
            results["success"] += 1
            status = "✅"
        else:
            results["failed"] += 1
            status = "❌"
            error_details.append(result)
        
        # 진행 상황 출력 (10개마다)
        if i % 10 == 0:
            print(f"진행: {i}/{num_tests} (성공: {results['success']}, 실패: {results['failed']})")
        
        # API 부하 방지
        time.sleep(0.1)
    
    results["errors"] = error_details
    return results


def analyze_errors(results):
    """에러 분석"""
    print(f"\n{'='*60}")
    print("에러 분석 결과")
    print(f"{'='*60}\n")
    
    if not results["errors"]:
        print("🎉 모든 테스트 통과!")
        return
    
    # 에러 유형별 분류
    error_types = {}
    for error in results["errors"]:
        status_code = error.get("status_code")
        if status_code not in error_types:
            error_types[status_code] = []
        error_types[status_code].append(error)
    
    print(f"총 에러: {len(results['errors'])}건\n")
    
    for status_code, errors in error_types.items():
        print(f"\n📌 HTTP {status_code}: {len(errors)}건")
        print("-" * 40)
        
        # 샘플 에러 3개만 출력
        for error in errors[:3]:
            print(f"  테스트 #{error['test_num']}")
            print(f"  프로필: {error['profile_summary']}")
            
            response = error.get("response", {})
            if isinstance(response, dict) and "detail" in response:
                detail = response["detail"]
                if isinstance(detail, list):
                    for d in detail[:2]:
                        print(f"  에러: {d.get('loc', '?')} - {d.get('msg', '?')}")
                else:
                    print(f"  에러: {detail[:200]}")
            else:
                print(f"  응답: {str(response)[:200]}")
            print()


def print_summary(results):
    """결과 요약 출력"""
    print(f"\n{'='*60}")
    print("테스트 결과 요약")
    print(f"{'='*60}")
    print(f"""
총 테스트: {results['total']}건
✅ 성공: {results['success']}건 ({results['success']/results['total']*100:.1f}%)
❌ 실패: {results['failed']}건 ({results['failed']/results['total']*100:.1f}%)
""")


def save_results(results, filename="test_results.json"):
    """결과 저장"""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n📁 결과 저장: {filename}")


if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════╗
║          프로필 등록 무작위 테스트 (100개)                   ║
║                                                            ║
║  ⚠️  백엔드 서버가 실행 중이어야 합니다!                     ║
║     cd C:\\Project\\housing-agent\\backend                   ║
║     uvicorn app.main:app --reload                          ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    input("Enter를 눌러 테스트 시작...")
    
    # 테스트 실행
    results = run_tests(100)
    
    # 결과 출력
    print_summary(results)
    analyze_errors(results)
    
    # 결과 저장
    save_results(results)
