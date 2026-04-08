# -*- coding: utf-8 -*-
"""
공고 API 엔드포인트
수정일: 2025-12-10
수정내용: crawl_and_save 호출 시 service_key 전달 추가
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
from datetime import date

from app.core.database import get_db
from app.core.config import settings  # 추가: settings import
from app.models.announcement import Announcement
from app.services.crawler import LHAnnouncementCrawler, AnnouncementService, crawl_and_save
from pydantic import BaseModel


router = APIRouter(prefix="/announcements", tags=["공고"])


# ============ Pydantic 스키마 ============

class AnnouncementResponse(BaseModel):
    """공고 응답 스키마"""
    id: int
    source: str
    external_id: Optional[str]
    title: str
    rental_type: Optional[str]
    region_sido: Optional[str]
    region_sigungu: Optional[str]
    region_dong: Optional[str]
    apply_start_date: Optional[date]
    apply_end_date: Optional[date]
    status: Optional[str]
    
    class Config:
        from_attributes = True


class AnnouncementDetailResponse(BaseModel):
    """공고 상세 응답 스키마"""
    id: int
    source: str
    external_id: Optional[str]
    title: str
    rental_type: Optional[str]
    region_sido: Optional[str]
    region_sigungu: Optional[str]
    region_dong: Optional[str]
    address: Optional[str]
    announcement_date: Optional[str]
    apply_start_date: Optional[str]
    apply_end_date: Optional[str]
    winner_announce_date: Optional[str]
    supply_count: Optional[int]
    source_url: Optional[str]
    status: Optional[str]
    parsed_content: Optional[dict]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    class Config:
        from_attributes = True

class AnnouncementListResponse(BaseModel):
    """공고 목록 응답"""
    total: int
    page: int
    size: int
    items: List[AnnouncementResponse]


class CrawlResponse(BaseModel):
    """크롤링 결과 응답"""
    success: bool
    message: Optional[str] = None
    crawled: Optional[int] = None
    created: Optional[int] = None
    updated: Optional[int] = None
    skipped: Optional[int] = None
    error: Optional[str] = None
    # 추가: 상세 결과
    lh: Optional[dict] = None
    sh: Optional[dict] = None
    myhome: Optional[dict] = None


# ============ API 엔드포인트 ============

@router.get("", response_model=AnnouncementListResponse, summary="공고 목록 조회")
async def get_announcements(
    page: int = Query(1, ge=1, description="페이지 번호"),
    size: int = Query(20, ge=1, le=100, description="페이지 크기"),
    rental_type: Optional[str] = Query(None, description="임대유형 (국민임대, 행복주택 등)"),
    region_sido: Optional[str] = Query(None, description="시도"),
    region_sigungu: Optional[str] = Query(None, description="시군구"),
    status: str = Query("active", description="상태"),
    db: AsyncSession = Depends(get_db)
):
    """
    공고 목록을 조회합니다.
    
    - **page**: 페이지 번호 (1부터 시작)
    - **size**: 한 페이지에 보여줄 공고 수
    - **rental_type**: 임대유형 필터 (국민임대, 공공임대, 영구임대, 행복주택, 장기전세, 공공분양 등)
    - **region_sido**: 시도 필터 (서울특별시, 경기도 등)
    - **region_sigungu**: 시군구 필터
    """
    skip = (page - 1) * size
    
    # 기본 쿼리
    query = select(Announcement).where(Announcement.status == status)
    count_query = select(func.count(Announcement.id)).where(Announcement.status == status)
    
    # 필터 적용
    if rental_type:
        query = query.where(Announcement.rental_type == rental_type)
        count_query = count_query.where(Announcement.rental_type == rental_type)
    if region_sido:
        query = query.where(Announcement.region_sido.contains(region_sido))
        count_query = count_query.where(Announcement.region_sido.contains(region_sido))
    if region_sigungu:
        query = query.where(Announcement.region_sigungu.contains(region_sigungu))
        count_query = count_query.where(Announcement.region_sigungu.contains(region_sigungu))
    
    # 정렬 및 페이징
    query = query.order_by(Announcement.apply_end_date.desc().nullslast())
    query = query.offset(skip).limit(size)
    
    # 실행
    result = await db.execute(query)
    announcements = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return AnnouncementListResponse(
        total=total,
        page=page,
        size=size,
        items=announcements
    )


@router.get("/stats", summary="공고 통계 조회")
async def get_announcement_stats(
    db: AsyncSession = Depends(get_db)
):
    """
    공고 통계를 조회합니다.
    
    - 전체 공고 수
    - 임대유형별 공고 수
    - 시도별 공고 수
    """
    # 전체 공고 수
    total_result = await db.execute(
        select(func.count(Announcement.id)).where(Announcement.status == "active")
    )
    total = total_result.scalar()
    
    # 임대유형별 통계
    type_result = await db.execute(
        select(
            Announcement.rental_type,
            func.count(Announcement.id).label("count")
        )
        .where(Announcement.status == "active")
        .group_by(Announcement.rental_type)
    )
    by_type = {row[0] or "기타": row[1] for row in type_result.all()}
    
    # 시도별 통계
    region_result = await db.execute(
        select(
            Announcement.region_sido,
            func.count(Announcement.id).label("count")
        )
        .where(Announcement.status == "active")
        .group_by(Announcement.region_sido)
    )
    by_region = {row[0] or "기타": row[1] for row in region_result.all()}
    
    return {
        "total": total,
        "by_rental_type": by_type,
        "by_region": by_region
    }


@router.get("/{announcement_id}", response_model=AnnouncementDetailResponse, summary="공고 상세 조회")
async def get_announcement_detail(
    announcement_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    공고 상세 정보를 조회합니다.
    
    - **announcement_id**: 공고 ID
    """
    result = await db.execute(
        select(Announcement).where(Announcement.id == announcement_id)
    )
    announcement = result.scalar_one_or_none()
    
    if not announcement:
        raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다")
    
    return AnnouncementDetailResponse(
        id=announcement.id,
        source=announcement.source,
        external_id=announcement.external_id,
        title=announcement.title,
        rental_type=announcement.rental_type,
        region_sido=announcement.region_sido,
        region_sigungu=announcement.region_sigungu,
        region_dong=announcement.region_dong,
        address=announcement.address,
        announcement_date=announcement.announcement_date,
        apply_start_date=announcement.apply_start_date,
        apply_end_date=announcement.apply_end_date,
        winner_announce_date=announcement.winner_announce_date,
        supply_count=announcement.supply_count,
        source_url=announcement.source_url,
        status=announcement.status,
        parsed_content=announcement.parsed_content,
        created_at=str(announcement.created_at) if announcement.created_at else None,
        updated_at=str(announcement.updated_at) if announcement.updated_at else None
    )


@router.post("/crawl", response_model=CrawlResponse, summary="공고 크롤링 실행")
async def run_crawler(
    db: AsyncSession = Depends(get_db)
):
    """
    LH/SH에서 공고를 크롤링하여 DB에 저장합니다.
    
    - LH 분양임대공고문 API: 전국 공고 수집
    - SH 서울주택도시공사: 서울 공고 수집
    - 중복된 공고는 업데이트됩니다
    - 새로운 공고는 추가됩니다
    """
    try:
        # 수정: service_key 전달
        service_key = getattr(settings, 'DATA_GO_KR_API_KEY', None)
        
        if not service_key:
            return CrawlResponse(
                success=False,
                error="API 키가 설정되지 않았습니다. .env 파일의 DATA_GO_KR_API_KEY를 확인하세요."
            )
        
        result = await crawl_and_save(db, service_key=service_key)
        
        if result.get("success"):
            return CrawlResponse(
                success=True,
                message="크롤링이 완료되었습니다",
                crawled=result.get("total_created", 0) + result.get("total_updated", 0),
                created=result.get("total_created", 0),
                updated=result.get("total_updated", 0),
                lh=result.get("lh"),
                sh=result.get("sh"),
                myhome=result.get("myhome")
            )
        else:
            return CrawlResponse(
                success=False,
                error=result.get("error", "알 수 없는 오류"),
                lh=result.get("lh"),
                sh=result.get("sh"),
                myhome=result.get("myhome")
            )
            
    except Exception as e:
        return CrawlResponse(
            success=False,
            error=str(e)
        )


@router.get("/rental-types/list", summary="임대유형 목록 조회")
async def get_rental_types():
    """사용 가능한 임대유형 목록을 반환합니다."""
    return {
        "rental_types": [
            {"code": "01", "name": "국민임대"},
            {"code": "02", "name": "공공임대"},
            {"code": "03", "name": "영구임대"},
            {"code": "04", "name": "행복주택"},
            {"code": "05", "name": "장기전세"},
            {"code": "06", "name": "공공분양"},
            {"code": "07", "name": "신혼희망타운"},
            {"code": "08", "name": "공공지원민간임대"},
            {"code": "09", "name": "전세임대"},
            {"code": "10", "name": "매입임대"},
        ]
    }
