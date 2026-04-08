# -*- coding: utf-8 -*-
"""
크롤러 디버깅 테스트 스크립트 v2
- 환경변수/직접입력에서 서비스키 로드
- LH API 테스트
- 마이홈포털 API 테스트
- 이모지 제거 (cp949 호환)

사용법:
1. 환경변수 설정: export DATA_GO_KR_API_KEY="your_key"
2. 또는 아래 SERVICE_KEY에 직접 입력
3. 실행: python test_crawler_v2.py
"""

import asyncio
import aiohttp
import json
import os
from datetime import datetime

# ============================================================
# 서비스키 설정 (아래 방법 중 하나 선택)
# ============================================================

# 방법 1: 직접 입력 (여기에 실제 키 붙여넣기)
DIRECT_KEY = "a1769b3a1d0d544aaa860303b6513bcc45ca122269356b4b1cfd8b62783f074c"

# 방법 2: 환경변수에서 로드
ENV_KEY = os.environ.get("DATA_GO_KR_API_KEY", "")

# 최종 사용할 키 결정
SERVICE_KEY = DIRECT_KEY if DIRECT_KEY else ENV_KEY


# ============================================================
# 1. LH 분양임대공고문 API 테스트 (상세)
# ============================================================
async def test_lh_detailed():
    """LH API 상세 테스트 - 다양한 파라미터 조합"""
    print("\n" + "=" * 60)
    print("[테스트 1] LH 분양임대공고문 API 상세 테스트")
    print("=" * 60)
    
    base_url = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    
    # 테스트 케이스들
    test_cases = [
        {
            "name": "기본 조회 (임대)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "5",
                "PAGE": "1",
                "UPP_AIS_TP_CD": "02",  # 임대
            }
        },
        {
            "name": "기본 조회 (분양)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "5",
                "PAGE": "1",
                "UPP_AIS_TP_CD": "01",  # 분양
            }
        },
        {
            "name": "서울 지역만",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "5",
                "PAGE": "1",
                "UPP_AIS_TP_CD": "02",
                "CNP_CD": "11",  # 서울
            }
        },
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n--- 케이스 {i}: {test['name']} ---")
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                print(f"[요청] 파라미터: {json.dumps({k:v for k,v in test['params'].items() if k != 'serviceKey'}, ensure_ascii=False)}")
                
                async with session.get(base_url, params=test['params']) as response:
                    print(f"[응답] HTTP {response.status}")
                    
                    if response.status == 200:
                        text = await response.text()
                        print(f"[응답] 크기: {len(text)} bytes")
                        
                        # XML 응답 분석
                        if "<errMsg>" in text:
                            # 에러 메시지 추출
                            import re
                            err_match = re.search(r'<errMsg>([^<]+)</errMsg>', text)
                            if err_match:
                                print(f"[에러] {err_match.group(1)}")
                        elif "<item>" in text:
                            item_count = text.count("<item>")
                            print(f"[성공] 공고 {item_count}개 발견")
                        else:
                            print(f"[분석] 응답 미리보기: {text[:200]}")
                    else:
                        print(f"[실패] HTTP {response.status}")
                        
        except asyncio.TimeoutError:
            print("[에러] 타임아웃")
        except Exception as e:
            print(f"[에러] {type(e).__name__}: {str(e)}")
        
        # 요청 간 딜레이
        await asyncio.sleep(1)


# ============================================================
# 2. 마이홈포털 API 테스트 (상세)
# ============================================================
async def test_myhome_detailed():
    """마이홈포털 API 상세 테스트"""
    print("\n" + "=" * 60)
    print("[테스트 2] 마이홈포털 API 상세 테스트")
    print("=" * 60)
    
    # 공공임대 API
    rental_url = "https://apis.data.go.kr/1613000/HWSPR02/rsdtRcritNtcList"
    # 공공분양 API
    sale_url = "https://apis.data.go.kr/1613000/HWSPR02/ltRsdtRcritNtcList"
    
    test_cases = [
        {
            "name": "공공임대 (JSON)",
            "url": rental_url,
            "params": {
                "serviceKey": SERVICE_KEY,
                "pageNo": "1",
                "numOfRows": "5",
                "type": "json",
            }
        },
        {
            "name": "공공임대 (XML)",
            "url": rental_url,
            "params": {
                "serviceKey": SERVICE_KEY,
                "pageNo": "1",
                "numOfRows": "5",
                "type": "xml",
            }
        },
        {
            "name": "공공분양 (JSON)",
            "url": sale_url,
            "params": {
                "serviceKey": SERVICE_KEY,
                "pageNo": "1",
                "numOfRows": "5",
                "type": "json",
            }
        },
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n--- 케이스 {i}: {test['name']} ---")
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                print(f"[요청] URL: {test['url']}")
                
                async with session.get(test['url'], params=test['params']) as response:
                    print(f"[응답] HTTP {response.status}")
                    
                    if response.status == 200:
                        text = await response.text()
                        print(f"[응답] 크기: {len(text)} bytes")
                        
                        # JSON 파싱 시도
                        if test['params'].get('type') == 'json':
                            try:
                                data = json.loads(text)
                                body = data.get('response', {}).get('body', {})
                                total = body.get('totalCount', 0)
                                items = body.get('items', {})
                                
                                if items:
                                    item_list = items.get('item', [])
                                    if isinstance(item_list, dict):
                                        item_list = [item_list]
                                    print(f"[성공] 총 {total}개 중 {len(item_list)}개 조회")
                                else:
                                    print(f"[정보] 조회된 공고 없음 (총 {total}개)")
                            except json.JSONDecodeError as e:
                                print(f"[에러] JSON 파싱 실패: {e}")
                                print(f"[응답] {text[:200]}")
                        else:
                            # XML 분석
                            if "<item>" in text:
                                item_count = text.count("<item>")
                                print(f"[성공] 공고 {item_count}개 발견")
                            else:
                                print(f"[분석] {text[:200]}")
                                
                    elif response.status == 500:
                        print("[에러] HTTP 500 - 서버 내부 오류")
                        print("[원인 추정]")
                        print("  1. API 서버 점검 중")
                        print("  2. 잘못된 요청 파라미터")
                        print("  3. 서비스키 만료 또는 권한 문제")
                    else:
                        error_text = await response.text()
                        print(f"[에러] HTTP {response.status}: {error_text[:200]}")
                        
        except asyncio.TimeoutError:
            print("[에러] 타임아웃 (30초)")
        except Exception as e:
            print(f"[에러] {type(e).__name__}: {str(e)}")
        
        await asyncio.sleep(1)


# ============================================================
# 3. 네트워크 연결 테스트
# ============================================================
async def test_network():
    """기본 네트워크 연결 테스트"""
    print("\n" + "=" * 60)
    print("[테스트 0] 네트워크 연결 확인")
    print("=" * 60)
    
    test_urls = [
        ("공공데이터포털", "https://www.data.go.kr"),
        ("LH 공사", "https://www.lh.or.kr"),
        ("마이홈포털", "https://www.myhome.go.kr"),
    ]
    
    for name, url in test_urls:
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.head(url) as response:
                    status = "OK" if response.status < 400 else f"Error ({response.status})"
                    print(f"  [{status}] {name}: {url}")
        except Exception as e:
            print(f"  [FAIL] {name}: {type(e).__name__}")


# ============================================================
# 메인 실행
# ============================================================
async def main():
    print("\n")
    print("=" * 60)
    print("  크롤러 디버깅 테스트 v2")
    print(f"  실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 서비스키 확인
    print("\n[설정] 서비스키 확인")
    if not SERVICE_KEY:
        print("  [경고] 서비스키가 설정되지 않았습니다!")
        print("  [방법 1] 이 파일의 DIRECT_KEY 변수에 직접 입력")
        print("  [방법 2] 환경변수 설정: export DATA_GO_KR_API_KEY='your_key'")
        return
    else:
        masked = SERVICE_KEY[:10] + "..." + SERVICE_KEY[-10:]
        print(f"  [확인] 키 설정됨: {masked} (총 {len(SERVICE_KEY)}자)")
    
    # 네트워크 테스트
    await test_network()
    
    # LH API 테스트
    await test_lh_detailed()
    
    # 마이홈포털 API 테스트
    await test_myhome_detailed()
    
    print("\n" + "=" * 60)
    print("  테스트 완료")
    print("=" * 60)
    print("\n[다음 단계]")
    print("  1. 위 결과를 확인하고 문제 원인 파악")
    print("  2. 문제가 있는 API는 crawler.py에서 수정 필요")
    print("  3. 결과를 docs/ 폴더에 저장하여 Git 자동 연동")


if __name__ == "__main__":
    asyncio.run(main())
