# -*- coding: utf-8 -*-
"""
통합 크롤러 서비스 v3
- LH 분양임대공고문 API (접수중 필터링 추가)
- SH 서울주택도시공사 웹 크롤러
- 마감 공고 자동 상태 변경

수정일: 2025-12-15
수정내용:
- LH API: PAN_SS="접수중" 필터링 추가 (핵심 수정!)
- 크롤링 시 상태별 카운트 로그 추가
- 마감된 공고 자동 closed 처리
- 예비당첨자/발표 공고 필터링
"""

import asyncio
import aiohttp
import json
import re
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.announcement import Announcement


# ============================================================
# LH 분양임대공고문 API 크롤러 (v3 - 접수중 필터링)
# ============================================================
class LHAnnouncementCrawler:
    """
    LH 분양임대공고문 API 크롤러
    End Point: apis.data.go.kr/B552555/lhLeaseNoticeInfo1
    
    수정사항 (2025-12-15):
    - PAN_SS 파라미터 추가: "접수중" 공고만 조회 가능
    - 불필요한 마감/발표 공고 수집 방지
    
    API 파라미터:
    - PAN_SS: 공고상태 (접수중, 공고중, 접수마감, 모집완료 등)
    - CNP_CD: 지역코드
    - PG_SZ: 페이지 크기
    - PAGE: 페이지 번호
    """
    
    BASE_URL = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    
    # 지역 코드 매핑 (시도)
    REGION_CODES = {
        "11": "서울특별시",
        "26": "부산광역시",
        "27": "대구광역시",
        "28": "인천광역시",
        "29": "광주광역시",
        "30": "대전광역시",
        "31": "울산광역시",
        "36": "세종특별자치시",
        "41": "경기도",
        "42": "강원특별자치도",
        "43": "충청북도",
        "44": "충청남도",
        "45": "전북특별자치도",
        "46": "전라남도",
        "47": "경상북도",
        "48": "경상남도",
        "50": "제주특별자치도",
    }
    
    # 제외할 공고 키워드 (예비당첨자, 발표 등)
    EXCLUDE_KEYWORDS = [
        "예비", "당첨자", "발표", "입주대상자", "선정결과", "선정자",
        "취소", "무효", "정정", "변경공고", "연기"
    ]
    
    def __init__(self, service_key: str = None):
        self.service_key = service_key
        self.session = None
    
    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=60)
        self.session = aiohttp.ClientSession(timeout=timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def get_announcements(
        self, 
        page_no: int = 1, 
        num_of_rows: int = 100, 
        pan_ss: str = None,  # 핵심: 공고상태 필터
        cnp_cd: str = None,  # 지역코드
        **kwargs
    ) -> Dict:
        """
        공고 목록 조회
        
        Args:
            page_no: 페이지 번호
            num_of_rows: 페이지당 건수
            pan_ss: 공고상태 ("접수중", "공고중" 등) ← 핵심 필터!
            cnp_cd: 지역코드 (11: 서울, 41: 경기 등)
        
        Returns:
            API 응답 (마이홈포털 형식으로 변환됨)
        """
        params = {
            "serviceKey": self.service_key,
            "PG_SZ": str(num_of_rows),
            "PAGE": str(page_no),
        }
        
        # 공고상태 필터 (핵심!)
        if pan_ss:
            params["PAN_SS"] = pan_ss
        
        # 지역 필터
        if cnp_cd:
            params["CNP_CD"] = cnp_cd
        
        try:
            print(f"    [LH API] 요청: page={page_no}, pan_ss={pan_ss}")
            
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    text = await response.text()
                    data = json.loads(text)
                    
                    # LH API 응답 형식 변환
                    # LH API: [{dsSch: [...]}, {dsList: [...]}]
                    # 변환 후: {"response": {"body": {"items": {"item": [...]}}}}
                    
                    if isinstance(data, list) and len(data) >= 2:
                        ds_list = data[1].get("dsList", [])
                        return {
                            "response": {
                                "header": {"resultCode": "00", "resultMsg": "OK"},
                                "body": {
                                    "items": {"item": ds_list} if ds_list else {},
                                    "totalCount": len(ds_list)
                                }
                            }
                        }
                    
                    return {"error": "Unexpected response format", "raw": data}
                else:
                    return {"error": f"HTTP {response.status}"}
        except asyncio.TimeoutError:
            return {"error": "Timeout"}
        except Exception as e:
            return {"error": str(e)}
    
    def is_valid_announcement(self, item: Dict) -> bool:
        """
        유효한 공고인지 확인 (예비당첨자, 발표 등 제외)
        """
        title = item.get("PAN_NM", "")
        pan_ss = item.get("PAN_SS", "")
        
        # 1. 제목에 제외 키워드가 있으면 제외
        for keyword in self.EXCLUDE_KEYWORDS:
            if keyword in title:
                return False
        
        # 2. 상태가 접수중/공고중이 아니면 제외
        if pan_ss not in ["접수중", "공고중"]:
            return False
        
        # 3. 마감일이 지났으면 제외
        end_date_str = item.get("CLSG_DT", "")
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str.replace(".", "-"), "%Y-%m-%d").date()
                if end_date < date.today():
                    return False
            except:
                pass
        
        return True
    
    def parse_announcement(self, item: Dict) -> Dict:
        """LH API 응답을 DB 스키마에 맞게 변환"""
        
        # 지역 파싱 (CNP_CD_NM: "서울특별시 외", "경기도" 등)
        region_raw = item.get("CNP_CD_NM", "")
        region_sido = region_raw.replace(" 외", "").strip() if region_raw else ""
        
        # "전국"인 경우 그대로 유지
        if region_raw == "전국":
            region_sido = "전국"
        
        # 임대유형 파싱 (AIS_TP_CD_NM: "전세임대", "국민임대" 등)
        rental_type = item.get("AIS_TP_CD_NM", "")
        
        # 날짜 파싱 (PAN_NT_ST_DT: "2025.12.10", CLSG_DT: "2025.12.31")
        start_date = item.get("PAN_NT_ST_DT", "").replace(".", "-")
        end_date = item.get("CLSG_DT", "").replace(".", "-")
        
        # 상태 결정
        pan_ss = item.get("PAN_SS", "")
        status = "active" if pan_ss in ["공고중", "접수중"] else "closed"
        
        return {
            "source": "lh_api",
            "external_id": f"lh_{item.get('PAN_ID', '')}",
            "title": item.get("PAN_NM", ""),
            "rental_type": rental_type,
            "region_sido": region_sido,
            "region_sigungu": "",
            "apply_start_date": start_date,
            "apply_end_date": end_date,
            "source_url": item.get("DTL_URL", ""),
            "parsed_content": {
                "pan_id": item.get("PAN_ID"),
                "pan_ss": pan_ss,
                "upp_ais_tp_cd": item.get("UPP_AIS_TP_CD"),
                "upp_ais_tp_nm": item.get("UPP_AIS_TP_NM"),
                "ais_tp_cd": item.get("AIS_TP_CD"),
                "all_cnt": item.get("ALL_CNT"),
            },
            "status": status,
        }


# 기존 코드 호환을 위한 별칭
LHDirectCrawler = LHAnnouncementCrawler


# ============================================================
# SH 서울주택도시공사 웹 크롤러
# ============================================================
class SHWebCrawler:
    """
    SH 서울주택도시공사 웹 크롤러
    공식 API 없음 - 웹페이지 직접 크롤링
    """
    
    BASE_URL = "https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/list.do"
    
    # 카테고리 코드
    CATEGORIES = {
        "rental": "2",  # 주택임대
        "sale": "1",    # 주택분양
    }
    
    # 제외 키워드
    EXCLUDE_KEYWORDS = [
        "예비", "당첨자", "발표", "입주대상자", "선정결과",
        "취소", "무효", "정정"
    ]
    
    def __init__(self):
        self.session = None
    
    async def __aenter__(self):
        import ssl
        
        timeout = aiohttp.ClientTimeout(total=60)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        # SSL 검증 비활성화 (SH 사이트 인증서 문제)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        self.session = aiohttp.ClientSession(
            timeout=timeout, 
            headers=headers,
            connector=connector
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def get_page(self, category: str = "rental", page: int = 1) -> str:
        """웹페이지 HTML 가져오기"""
        params = {
            "multi_itm_seq": self.CATEGORIES.get(category, "2"),
            "nPage": str(page),
        }
        
        try:
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    return ""
        except Exception as e:
            print(f"  [SH 크롤러] 에러: {e}")
            return ""
    
    def parse_html(self, html: str) -> List[Dict]:
        """HTML에서 공고 목록 추출"""
        items = []
        
        # 테이블 행 패턴
        row_pattern = r'<tr[^>]*>.*?</tr>'
        rows = re.findall(row_pattern, html, re.DOTALL)
        
        for row in rows:
            # getDetailView 패턴으로 링크 추출
            detail_match = re.search(r"getDetailView\('(\d+)'\)", row)
            if not detail_match:
                continue
            
            ntt_id = detail_match.group(1)
            
            # 제목 추출
            title_match = re.search(r'onclick="[^"]*getDetailView[^"]*"[^>]*>\s*(?:<[^>]*>)?\s*([^<]+)', row)
            if title_match:
                title = title_match.group(1).strip()
            else:
                title_match2 = re.search(r'class="ellipsis[^"]*"[^>]*>([^<]+)</a>', row)
                title = title_match2.group(1).strip() if title_match2 else ""
            
            # 날짜 추출
            date_matches = re.findall(r'(\d{4}-\d{2}-\d{2})', row)
            
            if title:
                items.append({
                    "ntt_id": ntt_id,
                    "title": title,
                    "detail_url": f"https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/view.do?nttId={ntt_id}",
                    "start_date": date_matches[0] if len(date_matches) > 0 else "",
                    "end_date": date_matches[1] if len(date_matches) > 1 else "",
                    "status": "진행중",
                })
        
        return items
    
    def is_valid_announcement(self, item: Dict) -> bool:
        """유효한 공고인지 확인"""
        title = item.get("title", "")
        
        # 제외 키워드 체크
        for keyword in self.EXCLUDE_KEYWORDS:
            if keyword in title:
                return False
        
        # 마감일 체크
        end_date_str = item.get("end_date", "")
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                if end_date < date.today():
                    return False
            except:
                pass
        
        return True
    
    async def get_all_announcements(self, max_pages: int = 3) -> List[Dict]:
        """전체 공고 수집 (유효한 것만)"""
        all_items = []
        
        for category in ["rental", "sale"]:
            print(f"  [SH 크롤러] {category} 카테고리 크롤링...")
            
            for page in range(1, max_pages + 1):
                html = await self.get_page(category=category, page=page)
                
                if not html:
                    break
                
                items = self.parse_html(html)
                
                if not items:
                    break
                
                # 유효한 공고만 필터링
                valid_items = [item for item in items if self.is_valid_announcement(item)]
                
                for item in valid_items:
                    item["category"] = category
                
                all_items.extend(valid_items)
                print(f"  [SH 크롤러] {category} 페이지 {page}: {len(items)}개 중 {len(valid_items)}개 유효")
                
                await asyncio.sleep(0.5)
        
        return all_items
    
    def parse_announcement(self, item: Dict) -> Dict:
        """SH 크롤링 결과를 DB 스키마에 맞게 변환"""
        
        # 제목에서 임대유형 추출
        title = item.get("title", "")
        rental_type = ""
        
        type_keywords = ["국민임대", "행복주택", "영구임대", "장기전세", "매입임대", "공공임대", "분양주택"]
        for keyword in type_keywords:
            if keyword in title:
                rental_type = keyword
                break
        
        return {
            "source": "sh_web",
            "external_id": f"sh_{hash(item.get('detail_url', ''))}",
            "title": title,
            "rental_type": rental_type,
            "region_sido": "서울특별시",
            "region_sigungu": "",
            "apply_start_date": item.get("start_date", ""),
            "apply_end_date": item.get("end_date", ""),
            "source_url": item.get("detail_url", ""),
            "parsed_content": {
                "category": item.get("category"),
                "status_text": item.get("status"),
            },
            "status": "active",
        }


# ============================================================
# 공고 저장 서비스
# ============================================================
class AnnouncementService:
    """공고 DB 저장 서비스"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def save_announcements(self, announcements: List[Dict]) -> Dict:
        """공고 목록 저장 (upsert)"""
        created = 0
        updated = 0
        
        for ann in announcements:
            try:
                # 기존 공고 확인
                result = await self.db.execute(
                    select(Announcement).where(
                        Announcement.external_id == ann["external_id"]
                    )
                )
                existing = result.scalar_one_or_none()
                
                if existing:
                    # 업데이트
                    await self.db.execute(
                        update(Announcement)
                        .where(Announcement.external_id == ann["external_id"])
                        .values(**ann, updated_at=datetime.utcnow())
                    )
                    updated += 1
                else:
                    # 신규 생성
                    new_ann = Announcement(**ann)
                    self.db.add(new_ann)
                    created += 1
                
            except Exception as e:
                print(f"  [저장 에러] {ann.get('title', '')[:30]}: {e}")
        
        await self.db.commit()
        
        return {"created": created, "updated": updated}
    
    async def update_expired_announcements(self) -> int:
        """마감된 공고 상태 업데이트"""
        today = date.today().isoformat()
        
        result = await self.db.execute(
            update(Announcement)
            .where(Announcement.status == "active")
            .where(Announcement.apply_end_date < today)
            .values(status="closed", updated_at=datetime.utcnow())
        )
        
        await self.db.commit()
        
        return result.rowcount


# ============================================================
# 통합 크롤링 함수
# ============================================================
async def crawl_and_save(db: AsyncSession, service_key: str = None) -> dict:
    """
    공고를 크롤링하고 DB에 저장하는 메인 함수
    
    v3 수정사항 (2025-12-15):
    - LH API 호출 시 pan_ss="접수중" 필터 적용
    - 예비당첨자/발표 공고 제외
    - 마감 공고 자동 closed 처리
    - 상태별 카운트 로그 추가
    """
    results = {
        "myhome": {"success": False, "message": "LH API로 대체됨"},
        "lh": {"success": False},
        "sh": {"success": False},
        "total_created": 0,
        "total_updated": 0,
        "expired_closed": 0,
    }
    
    service = AnnouncementService(db)
    
    # ========================================
    # 0. 마감된 공고 상태 업데이트
    # ========================================
    print("[크롤러] 마감된 공고 상태 업데이트 중...")
    expired_count = await service.update_expired_announcements()
    results["expired_closed"] = expired_count
    print(f"[크롤러] 마감 처리: {expired_count}개")
    
    # ========================================
    # 1. LH 분양임대공고문 API (접수중만!)
    # ========================================
    print("\n[크롤러] LH API 크롤링 시작 (접수중 필터 적용)...")
    
    async with LHAnnouncementCrawler(service_key) as crawler:
        try:
            all_items = []
            filtered_count = 0
            
            # 접수중 + 공고중 모두 조회 (더 많은 공고 수집)
            for pan_ss_filter in ["접수중", "공고중"]:
                print(f"\n  [LH API] '{pan_ss_filter}' 공고 조회 중...")
                
                for page in range(1, 4):  # 각 상태별 3페이지
                    print(f"    [LH API] 페이지 {page} 조회 중 (pan_ss={pan_ss_filter})...")
                    
                    result = await crawler.get_announcements(
                        page_no=page, 
                        num_of_rows=100,
                        pan_ss=pan_ss_filter
                    )
                
                    if "error" in result:
                        print(f"    [LH API] 에러: {result['error']}")
                        break
                    
                    body = result.get("response", {}).get("body", {})
                    items = body.get("items", {})
                    
                    if items and items != {}:
                        item_list = items.get("item", [])
                        if isinstance(item_list, dict):
                            item_list = [item_list]
                        
                        if not item_list:
                            print(f"    [LH API] 페이지 {page}: 데이터 없음, 종료")
                            break
                        
                        # 유효한 공고만 필터링 (예비당첨자 등 제외)
                        valid_items = []
                        for item in item_list:
                            if crawler.is_valid_announcement(item):
                                valid_items.append(item)
                            else:
                                filtered_count += 1
                        
                        all_items.extend(valid_items)
                        print(f"    [LH API] 페이지 {page}: {len(item_list)}개 중 {len(valid_items)}개 유효")
                        
                        if len(item_list) < 100:
                            break
                    else:
                        print(f"    [LH API] 페이지 {page}: 데이터 없음, 종료")
                        break
                    
                    await asyncio.sleep(0.5)
            
            if all_items:
                announcements = [crawler.parse_announcement(item) for item in all_items]
                save_result = await service.save_announcements(announcements)
                
                results["lh"] = {
                    "success": True,
                    "crawled": len(announcements),
                    "filtered": filtered_count,
                    **save_result
                }
                results["total_created"] += save_result.get("created", 0)
                results["total_updated"] += save_result.get("updated", 0)
                
                print(f"\n[크롤러] LH API 결과:")
                print(f"  - 수집: {len(announcements)}개")
                print(f"  - 제외(예비/발표): {filtered_count}개")
                print(f"  - 신규: {save_result['created']}개")
                print(f"  - 업데이트: {save_result['updated']}개")
            else:
                results["lh"] = {"success": True, "crawled": 0, "message": "접수중 공고 없음"}
                print("[크롤러] LH API: 접수중 공고 없음")
                
        except Exception as e:
            results["lh"] = {"success": False, "error": str(e)}
            print(f"[크롤러] LH API 에러: {e}")
    
    # ========================================
    # 2. SH 서울주택도시공사 웹 크롤링
    # ========================================
    print("\n[크롤러] SH 서울주택도시공사 크롤링 시작...")
    
    async with SHWebCrawler() as sh_crawler:
        try:
            sh_items = await sh_crawler.get_all_announcements(max_pages=3)
            
            if sh_items:
                announcements = [sh_crawler.parse_announcement(item) for item in sh_items]
                save_result = await service.save_announcements(announcements)
                
                results["sh"] = {
                    "success": True,
                    "crawled": len(announcements),
                    **save_result
                }
                results["total_created"] += save_result.get("created", 0)
                results["total_updated"] += save_result.get("updated", 0)
                
                print(f"\n[크롤러] SH 결과:")
                print(f"  - 수집: {len(announcements)}개")
                print(f"  - 신규: {save_result['created']}개")
                print(f"  - 업데이트: {save_result['updated']}개")
            else:
                results["sh"] = {"success": True, "crawled": 0, "message": "조회된 공고 없음"}
                print("[크롤러] SH: 조회된 공고 없음")
                
        except Exception as e:
            results["sh"] = {"success": False, "error": str(e)}
            print(f"[크롤러] SH 에러: {e}")
    
    # ========================================
    # 결과 정리
    # ========================================
    results["success"] = (
        results["lh"].get("success") or
        results["sh"].get("success")
    )
    
    print(f"\n{'='*50}")
    print(f"[크롤러] 완료!")
    print(f"  - 신규 생성: {results['total_created']}개")
    print(f"  - 업데이트: {results['total_updated']}개")
    print(f"  - 마감 처리: {results['expired_closed']}개")
    print(f"{'='*50}")
    
    return results
