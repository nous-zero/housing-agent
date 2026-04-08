# -*- coding: utf-8 -*-
"""
크롤러 테스트 스크립트 (이모지 제거 버전)
- LH API 테스트
- 마이홈포털 API 테스트
- 인코딩 문제 방지를 위해 이모지 제거

실행 방법:
python test_crawler_no_emoji.py
"""

import asyncio
import aiohttp
import json
from datetime import datetime

# API 설정
SERVICE_KEY = "a1769b3a...783f074c"  # 실제 키로 교체 필요

# ============================================================
# 1. LH 분양임대공고문 API 테스트
# ============================================================
async def test_lh_api():
    """LH 분양임대공고문 API 직접 테스트"""
    print("\n" + "=" * 60)
    print("[테스트 1] LH 분양임대공고문 API")
    print("=" * 60)
    
    base_url = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    
    params = {
        "serviceKey": SERVICE_KEY,
        "PG_SZ": "10",           # 한 페이지 크기
        "PAGE": "1",             # 페이지 번호
        "UPP_AIS_TP_CD": "02",   # 01: 분양, 02: 임대
        "CNP_CD": "",            # 지역코드 (빈값=전체)
    }
    
    print(f"[요청] URL: {base_url}")
    print(f"[요청] 파라미터: {json.dumps(params, ensure_ascii=False, indent=2)}")
    
    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            print("[상태] API 호출 중... (30초 타임아웃)")
            
            async with session.get(base_url, params=params) as response:
                print(f"[응답] HTTP 상태: {response.status}")
                print(f"[응답] Content-Type: {response.headers.get('Content-Type', 'N/A')}")
                
                if response.status == 200:
                    text = await response.text()
                    print(f"[응답] 데이터 길이: {len(text)} bytes")
                    
                    # 응답 내용 일부 출력
                    if len(text) > 500:
                        print(f"[응답] 내용 미리보기:\n{text[:500]}...")
                    else:
                        print(f"[응답] 전체 내용:\n{text}")
                    
                    # XML/JSON 파싱 시도
                    if text.strip().startswith("<"):
                        print("[분석] XML 응답으로 추정")
                        if "<errMsg>" in text:
                            print("[경고] 에러 메시지 포함됨")
                    else:
                        print("[분석] JSON 응답으로 추정")
                        try:
                            data = json.loads(text)
                            print(f"[분석] JSON 파싱 성공")
                        except:
                            print("[분석] JSON 파싱 실패")
                else:
                    error_text = await response.text()
                    print(f"[에러] 응답: {error_text[:300]}")
                    
    except asyncio.TimeoutError:
        print("[에러] 타임아웃 발생 (30초 초과)")
    except Exception as e:
        print(f"[에러] 예외 발생: {type(e).__name__}: {str(e)}")
    
    return None


# ============================================================
# 2. 마이홈포털 API 테스트
# ============================================================
async def test_myhome_api():
    """마이홈포털 공공임대주택 API 테스트"""
    print("\n" + "=" * 60)
    print("[테스트 2] 마이홈포털 API")
    print("=" * 60)
    
    base_url = "https://apis.data.go.kr/1613000/HWSPR02/rsdtRcritNtcList"
    
    params = {
        "serviceKey": SERVICE_KEY,
        "pageNo": "1",
        "numOfRows": "10",
        "type": "json",
    }
    
    print(f"[요청] URL: {base_url}")
    print(f"[요청] 파라미터: {json.dumps(params, ensure_ascii=False, indent=2)}")
    
    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            print("[상태] API 호출 중... (30초 타임아웃)")
            
            async with session.get(base_url, params=params) as response:
                print(f"[응답] HTTP 상태: {response.status}")
                print(f"[응답] Content-Type: {response.headers.get('Content-Type', 'N/A')}")
                
                if response.status == 200:
                    text = await response.text()
                    print(f"[응답] 데이터 길이: {len(text)} bytes")
                    
                    if len(text) > 500:
                        print(f"[응답] 내용 미리보기:\n{text[:500]}...")
                    else:
                        print(f"[응답] 전체 내용:\n{text}")
                        
                elif response.status == 500:
                    print("[에러] HTTP 500 서버 에러")
                    print("[원인 추정] API 서버 문제 또는 요청 형식 오류")
                    error_text = await response.text()
                    print(f"[에러 내용] {error_text[:300]}")
                else:
                    error_text = await response.text()
                    print(f"[에러] HTTP {response.status}: {error_text[:300]}")
                    
    except asyncio.TimeoutError:
        print("[에러] 타임아웃 발생 (30초 초과)")
    except Exception as e:
        print(f"[에러] 예외 발생: {type(e).__name__}: {str(e)}")
    
    return None


# ============================================================
# 3. 공공데이터포털 서비스키 검증
# ============================================================
async def test_service_key():
    """서비스키 유효성 간단 테스트"""
    print("\n" + "=" * 60)
    print("[테스트 0] 서비스키 검증")
    print("=" * 60)
    
    if SERVICE_KEY == "a1769b3a...783f074c" or len(SERVICE_KEY) < 50:
        print("[경고] 서비스키가 설정되지 않았거나 형식이 잘못됨")
        print("[안내] SERVICE_KEY 변수에 실제 API 키를 입력하세요")
        print(f"[현재 키] {SERVICE_KEY[:20]}... (총 {len(SERVICE_KEY)}자)")
        return False
    else:
        print(f"[확인] 서비스키 설정됨 (총 {len(SERVICE_KEY)}자)")
        return True


# ============================================================
# 메인 실행
# ============================================================
async def main():
    print("\n")
    print("=" * 60)
    print("  크롤러 API 테스트 시작")
    print(f"  실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 서비스키 확인
    key_valid = await test_service_key()
    
    if not key_valid:
        print("\n[중단] 서비스키를 먼저 설정해주세요.")
        print("[방법] 이 파일의 SERVICE_KEY 변수를 수정하세요.")
        return
    
    # LH API 테스트
    await test_lh_api()
    
    # 마이홈포털 API 테스트
    await test_myhome_api()
    
    print("\n" + "=" * 60)
    print("  테스트 완료")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
