# -*- coding: utf-8 -*-
"""
API 응답 구조 상세 분석 테스트
- LH API 파라미터 조합 테스트
- 마이홈포털 API JSON 구조 전체 출력

실행: python test_api_detail.py
"""

import asyncio
import aiohttp
import json
import os
from datetime import datetime

# 서비스키 설정
DIRECT_KEY = "a1769b3a1d0d544aaa860303b6513bcc45ca122269356b4b1cfd8b62783f074c"
ENV_KEY = os.environ.get("DATA_GO_KR_API_KEY", "")
SERVICE_KEY = DIRECT_KEY if DIRECT_KEY else ENV_KEY


# ============================================================
# 1. LH API 상세 테스트 (파라미터 조합)
# ============================================================
async def test_lh_api_detail():
    """LH 분양임대공고문 API - 다양한 파라미터 테스트"""
    print("\n" + "=" * 70)
    print("[테스트 1] LH 분양임대공고문 API 상세 분석")
    print("End Point: apis.data.go.kr/B552555/lhLeaseNoticeInfo1")
    print("=" * 70)
    
    base_url = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    
    # 다양한 파라미터 조합 테스트
    test_cases = [
        {
            "name": "기본 조회 (파라미터 최소화)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "10",
                "PAGE": "1",
            }
        },
        {
            "name": "임대 (UPP_AIS_TP_CD=02)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "10",
                "PAGE": "1",
                "UPP_AIS_TP_CD": "02",
            }
        },
        {
            "name": "분양 (UPP_AIS_TP_CD=01)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "10",
                "PAGE": "1",
                "UPP_AIS_TP_CD": "01",
            }
        },
        {
            "name": "날짜 범위 넓게 (6개월)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "10",
                "PAGE": "1",
                "PAN_ST_DT": "20250601",
                "PAN_ED_DT": "20251231",
            }
        },
        {
            "name": "임대 + 날짜 범위 넓게",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "10",
                "PAGE": "1",
                "UPP_AIS_TP_CD": "02",
                "PAN_ST_DT": "20250101",
                "PAN_ED_DT": "20251231",
            }
        },
        {
            "name": "AIS_TP_CD 파라미터 테스트 (06=임대주택?)",
            "params": {
                "serviceKey": SERVICE_KEY,
                "PG_SZ": "10",
                "PAGE": "1",
                "AIS_TP_CD": "06",
            }
        },
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n--- 케이스 {i}: {test['name']} ---")
        params_display = {k:v for k,v in test['params'].items() if k != 'serviceKey'}
        print(f"[파라미터] {json.dumps(params_display, ensure_ascii=False)}")
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(base_url, params=test['params']) as response:
                    print(f"[응답] HTTP {response.status}")
                    
                    if response.status == 200:
                        text = await response.text()
                        print(f"[크기] {len(text)} bytes")
                        
                        try:
                            data = json.loads(text)
                            
                            # JSON 구조 분석
                            if isinstance(data, list) and len(data) >= 2:
                                # dsSch: 검색 조건
                                ds_sch = data[0].get("dsSch", [])
                                # dsList: 결과 목록
                                ds_list = data[1].get("dsList", [])
                                # resHeader: 응답 헤더
                                res_header = data[1].get("resHeader", [])
                                
                                print(f"[결과] dsList 개수: {len(ds_list)}")
                                
                                if ds_list:
                                    print(f"[샘플] 첫 번째 항목:")
                                    first_item = ds_list[0]
                                    for key, value in first_item.items():
                                        print(f"       {key}: {value}")
                                else:
                                    print(f"[정보] 조회된 공고 없음")
                                    if res_header:
                                        print(f"[헤더] {res_header}")
                            else:
                                print(f"[구조] 예상과 다른 JSON 구조")
                                print(f"[내용] {text[:500]}")
                                
                        except json.JSONDecodeError:
                            print(f"[형식] JSON 아님 (XML?)")
                            print(f"[내용] {text[:300]}")
                    else:
                        print(f"[에러] HTTP {response.status}")
                        
        except Exception as e:
            print(f"[에러] {type(e).__name__}: {str(e)}")
        
        await asyncio.sleep(1)


# ============================================================
# 2. 마이홈포털 API 상세 테스트
# ============================================================
async def test_myhome_api_detail():
    """마이홈포털 API - JSON 구조 전체 출력"""
    print("\n" + "=" * 70)
    print("[테스트 2] 마이홈포털 공공주택 모집공고 API 상세 분석")
    print("End Point: apis.data.go.kr/1613000/HWSPR02")
    print("=" * 70)
    
    # 공공임대 API
    rental_url = "https://apis.data.go.kr/1613000/HWSPR02/rsdtRcritNtcList"
    # 공공분양 API
    sale_url = "https://apis.data.go.kr/1613000/HWSPR02/ltRsdtRcritNtcList"
    
    test_cases = [
        {
            "name": "공공임대 (rsdtRcritNtcList)",
            "url": rental_url,
            "params": {
                "serviceKey": SERVICE_KEY,
                "pageNo": "1",
                "numOfRows": "5",
                "type": "json",
            }
        },
        {
            "name": "공공분양 (ltRsdtRcritNtcList)",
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
        print(f"[URL] {test['url']}")
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(test['url'], params=test['params']) as response:
                    print(f"[응답] HTTP {response.status}")
                    
                    if response.status == 200:
                        text = await response.text()
                        print(f"[크기] {len(text)} bytes")
                        
                        try:
                            data = json.loads(text)
                            
                            # 전체 구조 출력
                            print(f"\n[JSON 구조 분석]")
                            response_data = data.get("response", {})
                            header = response_data.get("header", {})
                            body = response_data.get("body", {})
                            
                            print(f"  header.resultCode: {header.get('resultCode')}")
                            print(f"  header.resultMsg: {header.get('resultMsg')}")
                            print(f"  body.totalCount: {body.get('totalCount')}")
                            print(f"  body.numOfRows: {body.get('numOfRows')}")
                            print(f"  body.pageNo: {body.get('pageNo')}")
                            
                            items = body.get("items", {})
                            print(f"  body.items 타입: {type(items)}")
                            print(f"  body.items 내용: {items}")
                            
                            # items가 문자열인지 dict인지 확인
                            if isinstance(items, str):
                                print(f"  [주의] items가 문자열임: '{items}'")
                            elif isinstance(items, dict):
                                item_list = items.get("item", [])
                                if isinstance(item_list, dict):
                                    item_list = [item_list]
                                print(f"  items.item 개수: {len(item_list)}")
                                
                                if item_list:
                                    print(f"\n[첫 번째 공고 상세]")
                                    first_item = item_list[0]
                                    for key, value in first_item.items():
                                        print(f"    {key}: {value}")
                            elif items is None:
                                print(f"  [주의] items가 None")
                            
                        except json.JSONDecodeError as e:
                            print(f"[에러] JSON 파싱 실패: {e}")
                            print(f"[내용] {text[:500]}")
                    else:
                        print(f"[에러] HTTP {response.status}")
                        error_text = await response.text()
                        print(f"[내용] {error_text[:300]}")
                        
        except Exception as e:
            print(f"[에러] {type(e).__name__}: {str(e)}")
        
        await asyncio.sleep(1)


# ============================================================
# 3. 참고문서 URL 출력
# ============================================================
def print_api_docs():
    """API 참고 문서 링크"""
    print("\n" + "=" * 70)
    print("[참고] API 문서 링크")
    print("=" * 70)
    print("""
LH 분양임대공고문 API:
  - 활용가이드: OpenAPI활용가이드_한국토지주택공사_분양임대공고조회_20241010.docx
  - 상세: https://www.data.go.kr/data/15058630/openapi.do

마이홈포털 API:
  - 요청파라미터: 별첨1_요청_파라미터_코드.xlsx
  - 상세: https://www.data.go.kr/data/15058893/openapi.do
""")


# ============================================================
# 메인 실행
# ============================================================
async def main():
    print("\n")
    print("=" * 70)
    print("  API 응답 구조 상세 분석")
    print(f"  실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    # 서비스키 확인
    if not SERVICE_KEY:
        print("\n[에러] 서비스키가 설정되지 않았습니다!")
        print("[방법] DIRECT_KEY 변수에 키 입력 또는 환경변수 설정")
        return
    else:
        masked = SERVICE_KEY[:10] + "..." + SERVICE_KEY[-10:]
        print(f"\n[설정] 서비스키: {masked}")
    
    # LH API 상세 테스트
    await test_lh_api_detail()
    
    # 마이홈포털 API 상세 테스트
    await test_myhome_api_detail()
    
    # 참고 문서 출력
    print_api_docs()
    
    print("\n" + "=" * 70)
    print("  테스트 완료")
    print("=" * 70)
    print("""
[결과 해석]
1. LH API에서 dsList가 비어있으면 -> 파라미터 조합 문제
2. 마이홈포털에서 items가 비어있으면 -> 현재 공고 없음 또는 파싱 문제
3. 데이터가 있는 케이스를 찾으면 -> crawler.py에 해당 파라미터 적용
""")


if __name__ == "__main__":
    asyncio.run(main())
