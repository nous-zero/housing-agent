"""
LH 마이홈포털 공공주택 모집공고 크롤러 서비스
공공데이터포털 API 활용

- 마이홈포털 API: 전국 공공임대/분양 공고
- LH 분양임대공고문 API: LH 직접 제공 공고 (더 상세)
"""

import httpx
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.announcement import Announcement
from app.core.config import settings


class LHDirectCrawler:
    """LH 분양임대공고문 직접 조회 API 크롤러"""
    
    BASE_URL = "http://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
    DETAIL_URL = "http://apis.data.go.kr/B552555/lhLeaseNoticeDtlInfo1/getLeaseNoticeDtlInfo1"
    
    # 지역코드 매핑
    REGION_CODES = {
        "11": "서울특별시", "26": "부산광역시", "27": "대구광역시",
        "28": "인천광역시", "29": "광주광역시", "30": "대전광역시",
        "31": "울산광역시", "36": "세종특별자치시", "41": "경기도",
        "42": "강원특별자치도", "43": "충청북도", "44": "충청남도",
        "45": "전북특별자치도", "46": "전라남도", "47": "경상북도",
        "48": "경상남도", "50": "제주특별자치도"
    }
    
    # 공고유형코드 매핑
    TYPE_CODES = {
        "01": "분양주택",
        "02": "임대주택",
        "03": "토지",
        "04": "상가",
        "06": "주택매입",
    }
    
    def __init__(self, service_key: str = None):
        self.service_key = service_key or settings.DATA_GO_KR_API_KEY
        self.client = None
    
    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()
    
    async def get_announcements(
        self,
        page: int = 1,
        page_size: int = 100,
        pan_nm: Optional[str] = None,
        upp_ais_tp_cd: Optional[str] = None,  # 공고유형코드 (02=임대주택)
        cnp_cd: Optional[str] = None,  # 지역코드
        pan_ss: Optional[str] = None,  # 공고상태 (공고중, 접수중, 접수마감 등)
        start_date: Optional[str] = None,  # 공고게시일 (YYYY.MM.DD)
        end_date: Optional[str] = None,  # 공고마감일 (YYYY.MM.DD)
    ) -> dict:
        """
        LH 분양임대공고문 목록 조회
        
        Args:
            page: 페이지 번호
            page_size: 한 페이지 결과 수
            pan_nm: 공고명 검색
            upp_ais_tp_cd: 공고유형코드 (01=분양, 02=임대)
            cnp_cd: 지역코드
            pan_ss: 공고상태
            start_date: 공고게시일 시작 (YYYY.MM.DD)
            end_date: 공고마감일 종료 (YYYY.MM.DD)
        """
        # 기본값: 최근 1년
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y.%m.%d")
        if not end_date:
            end_date = (datetime.now() + timedelta(days=90)).strftime("%Y.%m.%d")
        
        params = {
            "serviceKey": self.service_key,
            "PG_SZ": page_size,
            "PAGE": page,
            "PAN_NT_ST_DT": start_date,
            "CLSG_DT": end_date,
        }
        
        if pan_nm:
            params["PAN_NM"] = pan_nm
        if upp_ais_tp_cd:
            params["UPP_AIS_TP_CD"] = upp_ais_tp_cd
        if cnp_cd:
            params["CNP_CD"] = cnp_cd
        if pan_ss:
            params["PAN_SS"] = pan_ss
        
        try:
            response = await self.client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"[LH API] HTTP 에러: {e.response.status_code}")
            return {"error": str(e), "status_code": e.response.status_code}
        except Exception as e:
            print(f"[LH API] 요청 실패: {e}")
            return {"error": str(e)}
    
    async def get_all_announcements(
        self,
        upp_ais_tp_cd: str = "02",  # 기본값: 임대주택
        max_pages: int = 10,
    ) -> List[dict]:
        """
        모든 공고를 페이지네이션하여 가져오기
        
        Args:
            upp_ais_tp_cd: 공고유형코드 (02=임대주택)
            max_pages: 최대 페이지 수
        """
        all_items = []
        page = 1
        
        while page <= max_pages:
            print(f"[LH API] 페이지 {page} 조회 중...")
            result = await self.get_announcements(
                page=page,
                page_size=100,
                upp_ais_tp_cd=upp_ais_tp_cd,
            )
            
            if "error" in result:
                print(f"[LH API] 에러 발생: {result['error']}")
                break
            
            items = result.get("dsList", [])
            if not items:
                print(f"[LH API] 더 이상 데이터 없음")
                break
            
            all_items.extend(items)
            print(f"[LH API] {len(items)}개 공고 수집 (총 {len(all_items)}개)")
            
            # 전체 건수 확인
            if items:
                total_cnt = items[0].get("ALL_CNT", 0)
                if len(all_items) >= int(total_cnt):
                    break
            
            page += 1
            await asyncio.sleep(0.5)  # API 부하 방지
        
        return all_items
    
    def parse_announcement(self, item: dict) -> dict:
        """
        LH API 응답 항목을 DB 저장 형식으로 변환
        """
        # 지역명에서 시도/시군구 분리
        region_name = item.get("CNP_CD_NM", "")
        sido, sigungu = self._parse_region(region_name)
        
        # 임대유형 추출
        rental_type = item.get("AIS_TP_CD_NM", "")  # 공고세부유형명 (행복주택, 국민임대 등)
        if not rental_type:
            rental_type = item.get("UPP_AIS_TP_NM", "")  # 공고유형명
        
        return {
            "source": "lh",
            "external_id": f"lh_{item.get('PAN_ID', item.get('RNUM', ''))}",
            "title": item.get("PAN_NM", ""),
            "rental_type": self._normalize_rental_type(rental_type),
            "region_sido": sido,
            "region_sigungu": sigungu,
            "region_dong": "",
            "apply_start_date": None,  # 상세 API에서 가져와야 함
            "apply_end_date": None,
            "parsed_content": {
                "announcement_type": item.get("UPP_AIS_TP_NM", ""),
                "announcement_type_detail": item.get("AIS_TP_CD_NM", ""),
                "announcement_status": item.get("PAN_SS", ""),
                "announcement_url": item.get("DTL_URL", ""),
                "region_code": item.get("CNP_CD", ""),
                "raw_data": item,
            },
            "status": "active" if item.get("PAN_SS") in ["공고중", "접수중"] else "closed",
        }
    
    def _parse_region(self, region_name: str) -> tuple:
        """지역명을 시도/시군구로 분리"""
        if not region_name:
            return "", ""
        
        # "전국"인 경우
        if region_name == "전국":
            return "", ""
        
        # 시도명 매칭
        for code, sido in self.REGION_CODES.items():
            if region_name.startswith(sido):
                sigungu = region_name.replace(sido, "").strip()
                return sido, sigungu
        
        return region_name, ""
    
    def _normalize_rental_type(self, rental_type: str) -> str:
        """임대유형 정규화"""
        type_map = {
            "행복주택": "행복주택",
            "국민임대": "국민임대",
            "영구임대": "영구임대",
            "공공임대": "공공임대",
            "장기전세": "장기전세",
            "매입임대": "매입임대",
            "전세임대": "전세임대",
            "공공분양": "공공분양",
            "통합공공임대": "공공임대",
            "10년공공임대": "공공임대",
            "5년공공임대": "공공임대",
        }
        
        for key, value in type_map.items():
            if key in rental_type:
                return value
        
        return rental_type if rental_type else "기타"


class SHWebCrawler:
    """SH 서울주택도시공사 웹 크롤러 (API 없어서 웹 크롤링)"""
    
    # 주택임대 공고 목록 URL
    BASE_URL = "https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/list.do"
    DETAIL_BASE_URL = "https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/view.do"
    
    def __init__(self):
        self.client = None
    
    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()
    
    async def get_announcements(self, page: int = 1, category: str = "2") -> List[dict]:
        """
        SH 공고 목록 크롤링
        
        Args:
            page: 페이지 번호
            category: 카테고리 (2=주택임대, 1=주택분양)
        """
        params = {
            "multi_itm_seq": category,
            "pageIndex": page,
        }
        
        try:
            response = await self.client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            html = response.text
            
            # HTML 파싱 (BeautifulSoup 없이 간단한 파싱)
            items = self._parse_list_html(html)
            return items
            
        except Exception as e:
            print(f"[SH 크롤러] 에러: {e}")
            return []
    
    def _parse_list_html(self, html: str) -> List[dict]:
        """HTML에서 공고 목록 파싱"""
        items = []
        
        # 테이블 행 패턴으로 파싱
        import re
        
        # tbody 내의 tr 태그들 찾기
        tbody_match = re.search(r'<tbody[^>]*>(.*?)</tbody>', html, re.DOTALL)
        if not tbody_match:
            return items
        
        tbody_content = tbody_match.group(1)
        
        # 각 tr 태그 파싱
        tr_pattern = re.compile(r'<tr[^>]*>(.*?)</tr>', re.DOTALL)
        for tr_match in tr_pattern.finditer(tbody_content):
            tr_content = tr_match.group(1)
            
            # td 태그들 추출
            td_pattern = re.compile(r'<td[^>]*>(.*?)</td>', re.DOTALL)
            tds = td_pattern.findall(tr_content)
            
            if len(tds) >= 5:
                # 링크와 제목 추출
                title_match = re.search(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>', tds[1], re.DOTALL)
                if title_match:
                    link = title_match.group(1)
                    title = title_match.group(2).strip()
                    
                    # seq 추출
                    seq_match = re.search(r'seq=(\d+)', link)
                    seq = seq_match.group(1) if seq_match else ""
                    
                    # 번호, 담당부서, 등록일, 조회수
                    num = re.sub(r'<[^>]+>', '', tds[0]).strip()
                    dept = re.sub(r'<[^>]+>', '', tds[2]).strip()
                    date = re.sub(r'<[^>]+>', '', tds[3]).strip()
                    views = re.sub(r'<[^>]+>', '', tds[4]).strip()
                    
                    items.append({
                        "num": num,
                        "seq": seq,
                        "title": title,
                        "department": dept,
                        "date": date,
                        "views": views,
                        "link": f"{self.DETAIL_BASE_URL}?seq={seq}",
                    })
        
        return items
    
    async def get_all_announcements(self, max_pages: int = 3) -> List[dict]:
        """모든 공고 페이지네이션 크롤링"""
        all_items = []
        
        for page in range(1, max_pages + 1):
            print(f"[SH 크롤러] 페이지 {page} 크롤링 중...")
            items = await self.get_announcements(page=page, category="2")
            
            if not items:
                break
            
            all_items.extend(items)
            print(f"[SH 크롤러] {len(items)}개 공고 수집 (총 {len(all_items)}개)")
            
            await asyncio.sleep(0.5)  # 서버 부하 방지
        
        return all_items
    
    def parse_announcement(self, item: dict) -> dict:
        """SH 공고를 DB 저장 형식으로 변환"""
        # 제목에서 임대유형 추출
        title = item.get("title", "")
        rental_type = self._extract_rental_type(title)
        
        # 날짜 파싱
        date_str = item.get("date", "")
        apply_date = self._parse_date(date_str)
        
        return {
            "source": "sh",
            "external_id": f"sh_{item.get('seq', '')}",
            "title": title,
            "rental_type": rental_type,
            "region_sido": "서울특별시",
            "region_sigungu": "",  # 상세 페이지에서 추출 필요
            "region_dong": "",
            "apply_start_date": apply_date,
            "apply_end_date": None,
            "parsed_content": {
                "department": item.get("department", ""),
                "views": item.get("views", ""),
                "announcement_url": item.get("link", ""),
                "raw_data": item,
            },
            "status": "active",
        }
    
    def _extract_rental_type(self, title: str) -> str:
        """제목에서 임대유형 추출"""
        type_keywords = {
            "국민임대": "국민임대",
            "영구임대": "영구임대",
            "행복주택": "행복주택",
            "공공임대": "공공임대",
            "장기전세": "장기전세",
            "매입임대": "매입임대",
            "전세임대": "전세임대",
            "역세권청년주택": "행복주택",
            "청년안심주택": "행복주택",
            "신혼부부": "공공임대",
            "희망하우징": "행복주택",
            "공공기숙사": "행복주택",
        }
        
        for keyword, rental_type in type_keywords.items():
            if keyword in title:
                return rental_type
        
        return "공공임대"  # 기본값
    
    def _parse_date(self, date_str: str) -> Optional[str]:
        """날짜 문자열 파싱 (YYYY-MM-DD 또는 YYYY.MM.DD)"""
        if not date_str:
            return None
        
        date_str = date_str.strip().replace(".", "-")
        
        # YYYY-MM-DD 형식 확인
        import re
        match = re.match(r'(\d{4})-(\d{2})-(\d{2})', date_str)
        if match:
            return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
        
        return None


class LHAnnouncementCrawler:
    """LH 마이홈포털 공공주택 모집공고 API 크롤러"""
    
    BASE_URL = "http://apis.data.go.kr/1613000/OpenAnnouncementApi"
    
    def __init__(self, service_key: str = None):
        """
        Args:
            service_key: 공공데이터포털 API 인증키 (설정 안하면 settings에서 가져옴)
        """
        self.service_key = service_key or settings.DATA_GO_KR_API_KEY
        self.client = None
    
    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()
    
    async def get_announcements(
        self,
        page_no: int = 1,
        num_of_rows: int = 100,
        pblanc_type: Optional[str] = None,
        sido: Optional[str] = None,
        signgu: Optional[str] = None,
    ) -> dict:
        """
        공공주택 모집공고 목록 조회
        
        Args:
            page_no: 페이지 번호
            num_of_rows: 한 페이지 결과 수 (최대 100)
            pblanc_type: 공고유형 코드
            sido: 시도명
            signgu: 시군구명
            
        공고유형 코드:
            01: 국민임대
            02: 공공임대
            03: 영구임대
            04: 행복주택
            05: 장기전세
            06: 공공분양
            07: 신혼희망타운
            08: 공공지원민간임대
            
        Returns:
            API 응답 데이터
        """
        params = {
            "serviceKey": self.service_key,
            "pageNo": page_no,
            "numOfRows": num_of_rows,
            "type": "json",
        }
        
        if pblanc_type:
            params["pblancType"] = pblanc_type
        if sido:
            params["sido"] = sido
        if signgu:
            params["signgu"] = signgu
        
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/getAptAnnouncementList",
                params=params
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"[크롤러] HTTP 에러: {e.response.status_code}")
            return {"error": str(e), "status_code": e.response.status_code}
        except Exception as e:
            print(f"[크롤러] 요청 실패: {e}")
            return {"error": str(e)}
    
    async def get_announcement_detail(self, pblanc_no: str) -> dict:
        """
        공고 상세 정보 조회
        
        Args:
            pblanc_no: 공고번호
            
        Returns:
            API 응답 데이터
        """
        params = {
            "serviceKey": self.service_key,
            "pblancNo": pblanc_no,
            "type": "json",
        }
        
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/getAptAnnouncementDetail",
                params=params
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"[크롤러] 상세 조회 실패: {e}")
            return {"error": str(e)}
    
    def parse_announcement(self, item: dict) -> dict:
        """
        API 응답 항목을 DB 저장 형식으로 변환
        
        Args:
            item: API 응답의 개별 공고 항목
            
        Returns:
            DB 저장용 딕셔너리
        """
        return {
            "source": "myhome",
            "external_id": str(item.get("pblancNo", "")),
            "title": item.get("pblancNm", ""),
            "rental_type": self._get_rental_type(item.get("pblancTy", "")),
            "region_sido": item.get("sido", ""),
            "region_sigungu": item.get("signgu", ""),
            "region_dong": item.get("dong", ""),
            "apply_start_date": self._parse_date(item.get("rceptBgnde")),
            "apply_end_date": self._parse_date(item.get("rceptEndde")),
            "parsed_content": {
                "announcement_type": item.get("pblancTy", ""),
                "announcement_type_name": item.get("pblancTyNm", ""),
                "supply_count": item.get("suplyHoCo", 0),
                "institution": item.get("brtcNm", ""),
                "announcement_url": item.get("pblancUrl", ""),
                "detail_url": item.get("dtlUrl", ""),
                "house_type": item.get("houseTy", ""),
                "raw_data": item,
            },
            "status": "active",
        }
    
    def _get_rental_type(self, pblanc_type: str) -> str:
        """공고유형 코드를 임대유형으로 변환"""
        type_map = {
            "01": "국민임대",
            "02": "공공임대",
            "03": "영구임대",
            "04": "행복주택",
            "05": "장기전세",
            "06": "공공분양",
            "07": "신혼희망타운",
            "08": "공공지원민간임대",
        }
        return type_map.get(pblanc_type, pblanc_type)
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[str]:
        """날짜 문자열 파싱 (YYYYMMDD -> YYYY-MM-DD)"""
        if not date_str:
            return None
        try:
            date_str = str(date_str).strip()
            if len(date_str) == 8 and date_str.isdigit():
                return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
            return date_str
        except:
            return None


class AnnouncementService:
    """공고 데이터 저장 및 관리 서비스"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def save_announcements(self, announcements: List[dict]) -> dict:
        """
        공고 목록을 DB에 저장 (중복 체크)
        
        Args:
            announcements: 파싱된 공고 목록
            
        Returns:
            저장 결과 통계
        """
        created = 0
        updated = 0
        skipped = 0
        
        for ann_data in announcements:
            try:
                # 기존 공고 확인
                result = await self.db.execute(
                    select(Announcement).where(
                        Announcement.source == ann_data["source"],
                        Announcement.external_id == ann_data["external_id"]
                    )
                )
                existing = result.scalar_one_or_none()
                
                if existing:
                    # 기존 공고 업데이트
                    for key, value in ann_data.items():
                        if key not in ["id", "created_at"]:
                            setattr(existing, key, value)
                    existing.updated_at = datetime.utcnow()
                    updated += 1
                else:
                    # 새 공고 생성
                    announcement = Announcement(**ann_data)
                    self.db.add(announcement)
                    created += 1
                    
            except Exception as e:
                print(f"[서비스] 공고 저장 실패: {e}")
                skipped += 1
        
        await self.db.commit()
        
        return {
            "created": created,
            "updated": updated,
            "skipped": skipped,
            "total": len(announcements)
        }
    
    async def get_announcements(
        self,
        skip: int = 0,
        limit: int = 20,
        rental_type: Optional[str] = None,
        region_sido: Optional[str] = None,
        status: str = "active"
    ) -> List[Announcement]:
        """
        공고 목록 조회
        
        Args:
            skip: 건너뛸 개수
            limit: 조회할 개수
            rental_type: 임대유형 필터
            region_sido: 시도 필터
            status: 상태 필터
            
        Returns:
            공고 목록
        """
        query = select(Announcement).where(Announcement.status == status)
        
        if rental_type:
            query = query.where(Announcement.rental_type == rental_type)
        if region_sido:
            query = query.where(Announcement.region_sido == region_sido)
        
        query = query.order_by(Announcement.apply_end_date.desc())
        query = query.offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_announcement_by_id(self, announcement_id: int) -> Optional[Announcement]:
        """ID로 공고 조회"""
        result = await self.db.execute(
            select(Announcement).where(Announcement.id == announcement_id)
        )
        return result.scalar_one_or_none()


async def crawl_and_save(db: AsyncSession, service_key: str = None) -> dict:
    """
    공고를 크롤링하고 DB에 저장하는 메인 함수
    
    Args:
        db: 데이터베이스 세션
        service_key: API 인증키 (옵션)
        
    Returns:
        크롤링 결과 통계
    """
    results = {
        "myhome": {"success": False},
        "lh": {"success": False},
        "sh": {"success": False},
        "total_created": 0,
        "total_updated": 0,
    }
    
    service = AnnouncementService(db)
    
    # 1. 마이홈포털 API 크롤링
    print("[크롤러] 마이홈포털 API 크롤링 시작...")
    async with LHAnnouncementCrawler(service_key) as crawler:
        result = await crawler.get_announcements(page_no=1, num_of_rows=100)
        
        if "error" not in result:
            try:
                body = result.get("response", {}).get("body", {})
                items = body.get("items", {})
                
                if items and items != "":
                    item_list = items.get("item", [])
                    if isinstance(item_list, dict):
                        item_list = [item_list]
                    
                    announcements = [crawler.parse_announcement(item) for item in item_list]
                    save_result = await service.save_announcements(announcements)
                    
                    results["myhome"] = {
                        "success": True,
                        "crawled": len(announcements),
                        **save_result
                    }
                    results["total_created"] += save_result.get("created", 0)
                    results["total_updated"] += save_result.get("updated", 0)
                else:
                    results["myhome"] = {"success": True, "crawled": 0, "message": "조회된 공고 없음"}
            except Exception as e:
                results["myhome"] = {"success": False, "error": str(e)}
        else:
            results["myhome"] = {"success": False, "error": result.get("error")}
    
    # 2. LH 분양임대공고문 API 크롤링
    print("[크롤러] LH 분양임대공고문 API 크롤링 시작...")
    async with LHDirectCrawler(service_key) as lh_crawler:
        try:
            # 임대주택 공고 조회 (UPP_AIS_TP_CD=02)
            lh_items = await lh_crawler.get_all_announcements(
                upp_ais_tp_cd="02",
                max_pages=5,
            )
            
            if lh_items:
                announcements = [lh_crawler.parse_announcement(item) for item in lh_items]
                save_result = await service.save_announcements(announcements)
                
                results["lh"] = {
                    "success": True,
                    "crawled": len(announcements),
                    **save_result
                }
                results["total_created"] += save_result.get("created", 0)
                results["total_updated"] += save_result.get("updated", 0)
            else:
                results["lh"] = {"success": True, "crawled": 0, "message": "조회된 공고 없음"}
        except Exception as e:
            results["lh"] = {"success": False, "error": str(e)}
    
    # 3. SH 서울주택도시공사 웹 크롤링
    print("[크롤러] SH 서울주택도시공사 크롤링 시작...")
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
            else:
                results["sh"] = {"success": True, "crawled": 0, "message": "조회된 공고 없음"}
        except Exception as e:
            results["sh"] = {"success": False, "error": str(e)}
    
    results["success"] = (
        results["myhome"].get("success") or 
        results["lh"].get("success") or
        results["sh"].get("success")
    )
    
    return results


async def crawl_lh_only(db: AsyncSession, service_key: str = None) -> dict:
    """
    LH API만 크롤링 (테스트용)
    """
    async with LHDirectCrawler(service_key) as crawler:
        items = await crawler.get_all_announcements(upp_ais_tp_cd="02", max_pages=3)
        
        if not items:
            return {"success": True, "crawled": 0, "message": "조회된 공고 없음"}
        
        announcements = [crawler.parse_announcement(item) for item in items]
        
        service = AnnouncementService(db)
        save_result = await service.save_announcements(announcements)
        
        return {
            "success": True,
            "crawled": len(announcements),
            **save_result
        }


async def crawl_sh_only(db: AsyncSession) -> dict:
    """
    SH 웹 크롤링만 실행 (테스트용)
    """
    async with SHWebCrawler() as crawler:
        items = await crawler.get_all_announcements(max_pages=3)
        
        if not items:
            return {"success": True, "crawled": 0, "message": "조회된 공고 없음"}
        
        announcements = [crawler.parse_announcement(item) for item in items]
        
        service = AnnouncementService(db)
        save_result = await service.save_announcements(announcements)
        
        return {
            "success": True,
            "crawled": len(announcements),
            **save_result
        }
