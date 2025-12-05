from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime

class AnnouncementBase(BaseModel):
    title: str
    rental_type: Optional[str] = None
    region_sido: Optional[str] = None
    region_sigungu: Optional[str] = None
    region_dong: Optional[str] = None
    address: Optional[str] = None
    announcement_date: Optional[str] = None
    apply_start_date: Optional[str] = None
    apply_end_date: Optional[str] = None
    winner_announce_date: Optional[str] = None
    supply_count: Optional[int] = None
    source_url: Optional[str] = None
    status: Optional[str] = "active"

class AnnouncementCreate(AnnouncementBase):
    source: str
    external_id: str

class AnnouncementResponse(AnnouncementBase):
    id: int
    source: str
    external_id: str
    raw_content: Optional[str] = None
    parsed_content: Optional[Any] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class AnnouncementListItem(BaseModel):
    id: int
    source: str
    external_id: str
    title: str
    rental_type: Optional[str] = None
    region_sido: Optional[str] = None
    region_sigungu: Optional[str] = None
    region_dong: Optional[str] = None
    apply_start_date: Optional[str] = None
    apply_end_date: Optional[str] = None
    status: Optional[str] = None

    class Config:
        from_attributes = True

class AnnouncementListResponse(BaseModel):
    total: int
    page: int
    size: int
    items: list[AnnouncementListItem]