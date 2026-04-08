# -*- coding: utf-8 -*-
"""
SH HTML 상세 분석
"""

import asyncio
import aiohttp
import ssl
import re

async def test_sh_html():
    print("=" * 60)
    print("  SH HTML 상세 분석")
    print("=" * 60)
    
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    connector = aiohttp.TCPConnector(ssl=ssl_context)
    timeout = aiohttp.ClientTimeout(total=60)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    url = "https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/list.do"
    params = {"multi_itm_seq": "2", "nPage": "1"}
    
    async with aiohttp.ClientSession(timeout=timeout, headers=headers, connector=connector) as session:
        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # 테이블 내용 찾기
                    print("\n[1] <table> 내용 분석:")
                    tables = re.findall(r'<table[^>]*>(.*?)</table>', html, re.DOTALL | re.IGNORECASE)
                    for i, table in enumerate(tables):
                        print(f"\n--- Table {i+1} (처음 1000자) ---")
                        print(table[:1000])
                    
                    # <tr> 내용 찾기
                    print("\n\n[2] <tr> 태그 분석:")
                    trs = re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.DOTALL | re.IGNORECASE)
                    for i, tr in enumerate(trs[:5]):
                        print(f"\n--- TR {i+1} ---")
                        print(tr[:500])
                    
                    # <li> 목록 찾기 (게시판이 ul/li일 수 있음)
                    print("\n\n[3] <li> 목록 분석:")
                    lis = re.findall(r'<li[^>]*>(.*?)</li>', html, re.DOTALL | re.IGNORECASE)
                    print(f"총 <li> 개수: {len(lis)}")
                    for i, li in enumerate(lis[:10]):
                        if len(li) > 50:  # 내용이 있는 것만
                            print(f"\n--- LI {i+1} ---")
                            print(li[:300])
                    
                    # 공고 제목이 있을만한 패턴 찾기
                    print("\n\n[4] 공고 제목 패턴 찾기:")
                    
                    # 제목에 '공고', '모집', '임대' 등이 포함된 텍스트 찾기
                    titles = re.findall(r'>([^<]*(?:공고|모집|임대|분양)[^<]*)<', html)
                    print(f"공고/모집/임대/분양 포함 텍스트: {len(titles)}개")
                    for t in titles[:10]:
                        t = t.strip()
                        if len(t) > 5:
                            print(f"  - {t[:60]}")
                    
                    # href에 view나 detail이 포함된 링크 찾기
                    print("\n\n[5] 상세보기 링크 찾기:")
                    view_links = re.findall(r'href="([^"]*(?:view|detail|nttId)[^"]*)"', html, re.IGNORECASE)
                    print(f"view/detail/nttId 링크: {len(view_links)}개")
                    for link in view_links[:10]:
                        print(f"  - {link[:80]}")
                    
                    # onclick 이벤트 찾기
                    print("\n\n[6] onclick 이벤트 찾기:")
                    onclicks = re.findall(r'onclick="([^"]*)"', html)
                    print(f"onclick 이벤트: {len(onclicks)}개")
                    for oc in onclicks[:10]:
                        print(f"  - {oc[:80]}")
                    
                    # class에 item, post, article 등이 포함된 요소
                    print("\n\n[7] 게시물 관련 클래스 찾기:")
                    classes = re.findall(r'class="([^"]*)"', html)
                    post_classes = [c for c in classes if any(k in c.lower() for k in ['item', 'post', 'article', 'bbs', 'notice', 'list'])]
                    print(f"게시물 관련 클래스: {len(post_classes)}개")
                    for c in set(post_classes)[:20]:
                        print(f"  - {c}")
                        
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_sh_html())
