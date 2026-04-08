# -*- coding: utf-8 -*-
"""
SH 크롤러 디버깅 테스트
"""

import asyncio
import aiohttp
import ssl
import re

async def test_sh_crawler():
    print("=" * 60)
    print("  SH 서울주택도시공사 크롤러 디버깅")
    print("=" * 60)
    
    # SSL 설정
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    connector = aiohttp.TCPConnector(ssl=ssl_context)
    timeout = aiohttp.ClientTimeout(total=60)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    url = "https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/list.do"
    params = {"multi_itm_seq": "2", "nPage": "1"}
    
    async with aiohttp.ClientSession(timeout=timeout, headers=headers, connector=connector) as session:
        print(f"\n[1] URL 요청: {url}")
        print(f"[2] 파라미터: {params}")
        
        try:
            async with session.get(url, params=params) as response:
                print(f"[3] HTTP 상태: {response.status}")
                print(f"[4] Content-Type: {response.headers.get('Content-Type', 'N/A')}")
                
                if response.status == 200:
                    html = await response.text()
                    print(f"[5] HTML 크기: {len(html)} bytes")
                    
                    # HTML 샘플 출력
                    print(f"\n[6] HTML 샘플 (처음 2000자):")
                    print("-" * 40)
                    print(html[:2000])
                    print("-" * 40)
                    
                    # 테이블 찾기
                    print(f"\n[7] HTML 구조 분석:")
                    
                    # <table> 태그 개수
                    tables = re.findall(r'<table[^>]*>', html, re.IGNORECASE)
                    print(f"  - <table> 태그: {len(tables)}개")
                    
                    # <tr> 태그 개수
                    trs = re.findall(r'<tr[^>]*>', html, re.IGNORECASE)
                    print(f"  - <tr> 태그: {len(trs)}개")
                    
                    # <a> 링크 개수
                    links = re.findall(r'<a[^>]*href="([^"]*)"[^>]*>([^<]*)</a>', html)
                    print(f"  - <a> 링크: {len(links)}개")
                    
                    # nttInfoBtn 클래스 찾기
                    ntt_btns = re.findall(r'nttInfoBtn', html)
                    print(f"  - nttInfoBtn 클래스: {len(ntt_btns)}개")
                    
                    # 다른 패턴 찾기
                    board_items = re.findall(r'class="[^"]*board[^"]*"', html, re.IGNORECASE)
                    print(f"  - board 관련 클래스: {len(board_items)}개")
                    
                    list_items = re.findall(r'class="[^"]*list[^"]*"', html, re.IGNORECASE)
                    print(f"  - list 관련 클래스: {len(list_items)}개")
                    
                    # 공고 제목 패턴 찾기
                    print(f"\n[8] 링크 샘플 (처음 10개):")
                    for i, (href, text) in enumerate(links[:10]):
                        if text.strip():
                            print(f"  {i+1}. {text.strip()[:50]} -> {href[:50]}")
                    
                    # 날짜 패턴 찾기
                    dates = re.findall(r'\d{4}[-./]\d{2}[-./]\d{2}', html)
                    print(f"\n[9] 날짜 패턴: {len(dates)}개")
                    if dates:
                        print(f"  샘플: {dates[:5]}")
                    
                else:
                    print(f"[에러] HTTP {response.status}")
                    
        except Exception as e:
            print(f"[에러] {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(test_sh_crawler())
