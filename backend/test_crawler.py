"""
크롤러 디버깅 테스트 스크립트
각 API를 개별적으로 테스트하여 문제 원인 파악

실행 방법:
cd C:\Project\housing-agent\backend
python -m app.services.test_crawler

또는 직접 실행:
python test_crawler.py
"""

import asyncio
import httpx
from datetime import datetime, timedelta

# API 키 (실제 키로 교체)
API_KEY = "a1769b3a1d0d544aaa860303b6513bcc45ca122269356b4b1cfd8b62783f074c"


async def test_lh_direct_api():
    """LH 분양임대공고문 API 테스트"""
    print("\n" + "="*60)
    print("🔍 LH 분양임대공고문 API 테스트")
    print("="*60)
    
    BASE_URL = "http://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    
    # 날짜 설정
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y.%m.%d")
    end_date = (datetime.now() + timedelta(days=90)).strftime("%Y.%m.%d")
    
    params = {
        "serviceKey": API_KEY,
        "PG_SZ": 10,  # 테스트용 10개만
        "PAGE": 1,
        "PAN_NT_ST_DT": start_date,
        "CLSG_DT": end_date,
        "UPP_AIS_TP_CD": "02",  # 임대주택
    }
    
    print(f"📌 URL: {BASE_URL}")
    print(f"📌 파라미터: {params}")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print("\n⏳ 요청 중... (최대 60초)")
            response = await client.get(BASE_URL, params=params)
            
            print(f"✅ 응답 상태: {response.status_code}")
            print(f"📄 Content-Type: {response.headers.get('content-type', 'unknown')}")
            
            # 응답 내용 확인
            content = response.text[:2000]  # 처음 2000자만
            print(f"\n📋 응답 내용 (처음 2000자):\n{content}")
            
            # JSON 파싱 시도
            try:
                data = response.json()
                print(f"\n✅ JSON 파싱 성공!")
                
                if "dsList" in data:
                    items = data.get("dsList", [])
                    print(f"📊 공고 수: {len(items)}개")
                    if items:
                        print(f"📋 첫 번째 공고: {items[0].get('PAN_NM', 'N/A')}")
                else:
                    print(f"⚠️ dsList 없음. 키 목록: {list(data.keys())}")
                    
            except Exception as e:
                print(f"❌ JSON 파싱 실패: {e}")
                print("📋 XML 응답일 수 있음")
                
        except httpx.TimeoutException:
            print("❌ 타임아웃! (60초 초과)")
        except Exception as e:
            print(f"❌ 요청 실패: {e}")


async def test_myhome_api():
    """마이홈포털 API 테스트"""
    print("\n" + "="*60)
    print("🔍 마이홈포털 API 테스트")
    print("="*60)
    
    BASE_URL = "http://apis.data.go.kr/1613000/OpenAnnouncementApi/getAptAnnouncementList"
    
    params = {
        "serviceKey": API_KEY,
        "pageNo": 1,
        "numOfRows": 10,
        "type": "json",
    }
    
    print(f"📌 URL: {BASE_URL}")
    print(f"📌 파라미터: {params}")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print("\n⏳ 요청 중... (최대 60초)")
            response = await client.get(BASE_URL, params=params)
            
            print(f"✅ 응답 상태: {response.status_code}")
            print(f"📄 Content-Type: {response.headers.get('content-type', 'unknown')}")
            
            # 응답 내용 확인
            content = response.text[:2000]
            print(f"\n📋 응답 내용 (처음 2000자):\n{content}")
            
            if response.status_code == 500:
                print("\n❌ 서버 에러 500 - API 서버 문제 또는 요청 형식 오류")
                print("💡 해결 방법:")
                print("   1. 공공데이터포털에서 API 활용 신청 상태 확인")
                print("   2. API 키 만료 여부 확인")
                print("   3. 요청 파라미터 형식 확인")
                
            # JSON 파싱 시도
            try:
                data = response.json()
                print(f"\n✅ JSON 파싱 성공!")
                print(f"📋 응답 구조: {list(data.keys())}")
            except:
                print(f"❌ JSON 파싱 실패")
                
        except httpx.TimeoutException:
            print("❌ 타임아웃! (60초 초과)")
        except Exception as e:
            print(f"❌ 요청 실패: {e}")


async def test_sh_crawler():
    """SH 서울주택도시공사 웹 크롤링 테스트"""
    print("\n" + "="*60)
    print("🔍 SH 서울주택도시공사 웹 크롤링 테스트")
    print("="*60)
    
    BASE_URL = "https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/list.do"
    
    params = {
        "multi_itm_seq": "2",  # 주택임대
        "pageIndex": 1,
    }
    
    print(f"📌 URL: {BASE_URL}")
    print(f"📌 파라미터: {params}")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        try:
            print("\n⏳ 요청 중...")
            response = await client.get(BASE_URL, params=params)
            
            print(f"✅ 응답 상태: {response.status_code}")
            print(f"📄 Content-Type: {response.headers.get('content-type', 'unknown')}")
            print(f"📊 응답 크기: {len(response.text)} bytes")
            
            # HTML 내용에서 공고 개수 확인
            import re
            tbody_match = re.search(r'<tbody[^>]*>(.*?)</tbody>', response.text, re.DOTALL)
            if tbody_match:
                tr_count = len(re.findall(r'<tr[^>]*>', tbody_match.group(1)))
                print(f"✅ 테이블에서 {tr_count}개 행 발견")
            else:
                print("⚠️ tbody 태그를 찾을 수 없음")
                
        except Exception as e:
            print(f"❌ 요청 실패: {e}")


async def test_api_key():
    """API 키 유효성 테스트"""
    print("\n" + "="*60)
    print("🔑 API 키 유효성 테스트")
    print("="*60)
    
    print(f"📌 API 키 길이: {len(API_KEY)} 문자")
    print(f"📌 API 키 시작: {API_KEY[:20]}...")
    print(f"📌 API 키 끝: ...{API_KEY[-20:]}")
    
    # 간단한 API 호출로 키 확인
    test_url = "http://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(test_url, params={"serviceKey": API_KEY, "PG_SZ": 1, "PAGE": 1})
            
            if "SERVICE_KEY" in response.text.upper() and "ERROR" in response.text.upper():
                print("❌ API 키 오류! 키를 확인하세요.")
            elif response.status_code == 200:
                print("✅ API 키 정상!")
            else:
                print(f"⚠️ 응답 코드: {response.status_code}")
                
        except Exception as e:
            print(f"❌ 테스트 실패: {e}")


async def main():
    """모든 테스트 실행"""
    print("🚀 크롤러 디버깅 테스트 시작")
    print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. API 키 테스트
    await test_api_key()
    
    # 2. LH API 테스트
    await test_lh_direct_api()
    
    # 3. 마이홈포털 API 테스트
    await test_myhome_api()
    
    # 4. SH 웹 크롤링 테스트
    await test_sh_crawler()
    
    print("\n" + "="*60)
    print("✅ 모든 테스트 완료!")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
