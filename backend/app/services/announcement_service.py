"""
공고 분석 서비스 (설계서 v3.0 섹션 7.1, 4.2.2)

- 해시 기반 중복 분석 방지
- DB 저장/조회
- API 엔드포인트용 함수

작성일: 2025-12-17
"""

import hashlib
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from .pdf_analysis_service import PDFAnalysisService


class AnnouncementAnalysisService:
    """
    공고 분석 서비스 (설계서 7.1 + 4.2.2)
    
    - 중복 분석 방지 (해시 체크)
    - 분석 결과 DB 저장
    - 비용 99% 절감
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.pdf_service = PDFAnalysisService()
    
    async def analyze_announcement(self, announcement_id: int, pdf_url: str = None) -> Dict[str, Any]:
        """
        공고 분석 (설계서 7.1)
        
        1. 이미 분석 완료 → 캐시 반환
        2. 해시 중복 체크 → 기존 결과 반환
        3. 신규 분석 → Claude API 호출 → DB 저장
        
        Args:
            announcement_id: 공고 ID
            pdf_url: PDF 다운로드 URL
            
        Returns:
            분석 결과 딕셔너리
        """
        # 1. 기존 분석 결과 확인 (설계서 4.2.2)
        announcement = self._get_announcement(announcement_id)
        
        if announcement and announcement.analysis_status == 'completed':
            print(f"[AnnouncementService] 캐시 히트: {announcement_id}")
            return {
                "source": "cache",
                "result": announcement.analysis_result,
                "cost": 0  # 캐시이므로 비용 0
            }
        
        # 2. PDF 다운로드
        if not pdf_url:
            pdf_url = self._get_pdf_url(announcement_id)
        
        pdf_data = await self._download_pdf(pdf_url)
        if not pdf_data:
            return {"error": f"PDF 다운로드 실패: {pdf_url}"}
        
        # 3. 해시 기반 중복 체크 (설계서 4.2.2)
        pdf_hash = hashlib.sha256(pdf_data).hexdigest()
        
        existing = self._find_by_hash(pdf_hash)
        if existing:
            print(f"[AnnouncementService] 해시 중복: {pdf_hash[:16]}...")
            # 현재 공고에도 결과 복사
            self._copy_analysis(existing, announcement_id)
            return {
                "source": "hash_match",
                "result": existing.analysis_result,
                "cost": 0
            }
        
        # 4. Claude API 분석 (설계서 7.2)
        analysis = self.pdf_service.analyze_pdf_bytes(pdf_data)
        
        if "error" in analysis:
            self._mark_as_failed(announcement_id, analysis["error"])
            return analysis
        
        # 5. DB 저장 (설계서 5.2)
        self._save_analysis(
            announcement_id=announcement_id,
            result=analysis["result"],
            pdf_hash=pdf_hash,
            input_tokens=analysis["input_tokens"],
            output_tokens=analysis["output_tokens"],
            cost=analysis["cost"]
        )
        
        return {
            "source": "new_analysis",
            "result": analysis["result"],
            "cost": analysis["cost"],
            "tokens": {
                "input": analysis["input_tokens"],
                "output": analysis["output_tokens"]
            }
        }
    
    def get_analysis_result(self, announcement_id: int) -> Optional[Dict]:
        """분석 결과 조회 (캐시만)"""
        announcement = self._get_announcement(announcement_id)
        
        if announcement and announcement.analysis_status == 'completed':
            return announcement.analysis_result
        
        return None
    
    def _get_announcement(self, announcement_id: int):
        """DB에서 공고 조회"""
        # TODO: 실제 DB 모델 연동
        # return self.db.query(Announcement).filter(
        #     Announcement.id == announcement_id
        # ).first()
        return None
    
    def _find_by_hash(self, pdf_hash: str):
        """해시로 기존 분석 결과 조회 (설계서 4.2.2)"""
        # TODO: 실제 DB 모델 연동
        # return self.db.query(Announcement).filter(
        #     Announcement.pdf_hash == pdf_hash,
        #     Announcement.analysis_status == 'completed'
        # ).first()
        return None
    
    def _get_pdf_url(self, announcement_id: int) -> str:
        """공고 ID로 PDF URL 생성"""
        # LH 공고문 PDF URL 패턴
        return f"https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancAttachFileDown.do?panId={announcement_id}&fileSeq=1"
    
    async def _download_pdf(self, url: str) -> Optional[bytes]:
        """PDF 다운로드"""
        import httpx
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, follow_redirects=True)
                if response.status_code == 200:
                    return response.content
        except Exception as e:
            print(f"[AnnouncementService] 다운로드 에러: {e}")
        
        return None
    
    def _save_analysis(self, announcement_id: int, result: Dict, 
                       pdf_hash: str, input_tokens: int, 
                       output_tokens: int, cost: float):
        """분석 결과 DB 저장 (설계서 5.2)"""
        # TODO: 실제 DB 모델 연동
        # announcement = self._get_announcement(announcement_id)
        # announcement.pdf_hash = pdf_hash
        # announcement.analysis_status = 'completed'
        # announcement.analysis_result = result
        # announcement.analyzed_at = datetime.now()
        # announcement.input_tokens = input_tokens
        # announcement.output_tokens = output_tokens
        # announcement.analysis_cost = cost
        # self.db.commit()
        print(f"[AnnouncementService] 분석 결과 저장: {announcement_id}")
    
    def _copy_analysis(self, source, target_id: int):
        """기존 분석 결과 복사"""
        # TODO: 실제 DB 모델 연동
        pass
    
    def _mark_as_failed(self, announcement_id: int, error: str):
        """분석 실패 표시"""
        # TODO: 실제 DB 모델 연동
        # announcement.analysis_status = 'failed'
        # announcement.analysis_error = error
        print(f"[AnnouncementService] 분석 실패: {announcement_id} - {error}")


# ============================================
# DB 스키마 마이그레이션 SQL (설계서 5.2)
# ============================================

DB_MIGRATION_SQL = """
-- 설계서 v3.0 섹션 5.2: DB 스키마 확장
-- announcements 테이블에 분석 관련 컬럼 추가

ALTER TABLE announcements ADD COLUMN IF NOT EXISTS pdf_hash VARCHAR(64);
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS analysis_status VARCHAR(20) DEFAULT 'pending';
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS analysis_result JSONB;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS analyzed_at TIMESTAMP;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS input_tokens INTEGER;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS output_tokens INTEGER;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS analysis_cost DECIMAL(10,4);

-- 자격조건 매칭용 컬럼 (설계서 5.3)
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS eligibility JSONB;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS income_criteria JSONB;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS asset_criteria JSONB;
ALTER TABLE announcements ADD COLUMN IF NOT EXISTS priority_supply JSONB;

-- 인덱스 생성 (해시 중복 체크 성능)
CREATE INDEX IF NOT EXISTS idx_announcements_pdf_hash ON announcements(pdf_hash);
CREATE INDEX IF NOT EXISTS idx_announcements_analysis_status ON announcements(analysis_status);

-- 분석 상태 체크 제약조건
ALTER TABLE announcements 
ADD CONSTRAINT chk_analysis_status 
CHECK (analysis_status IN ('pending', 'completed', 'failed'));
"""

def get_migration_sql() -> str:
    """마이그레이션 SQL 반환"""
    return DB_MIGRATION_SQL
