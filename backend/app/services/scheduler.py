"""
백그라운드 분석 스케줄러 (설계서 v3.0 섹션 8)

기존 main.py 호환 버전:
- start_scheduler()
- stop_scheduler()
- get_scheduler_status()

작성일: 2025-12-17
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

# 로깅 설정
logger = logging.getLogger(__name__)

# 전역 스케줄러 인스턴스
_scheduler = None
_is_running = False


# ============================================
# 기존 main.py 호환 함수
# ============================================

def start_scheduler():
    """
    스케줄러 시작 (기존 main.py 호환)
    """
    global _scheduler, _is_running
    
    if _is_running:
        logger.info("[Scheduler] 이미 실행 중")
        return
    
    _scheduler = BackgroundScheduler()
    
    # 크롤러 스케줄 (기존 유지 - 필요시 주석 해제)
    # _scheduler.add_job(
    #     run_crawler,
    #     trigger=IntervalTrigger(hours=12),
    #     id='crawler_job',
    #     name='공고 크롤링',
    #     replace_existing=True
    # )
    
    _scheduler.start()
    _is_running = True
    logger.info("[Scheduler] 스케줄러 시작됨")


def stop_scheduler():
    """
    스케줄러 중지 (기존 main.py 호환)
    """
    global _scheduler, _is_running
    
    if _scheduler and _is_running:
        _scheduler.shutdown(wait=False)
        _is_running = False
        logger.info("[Scheduler] 스케줄러 중지됨")


def get_scheduler_status() -> Dict[str, Any]:
    """
    스케줄러 상태 조회 (기존 main.py 호환)
    """
    global _scheduler, _is_running
    
    if not _scheduler:
        return {
            "running": False,
            "jobs": []
        }
    
    jobs = []
    for job in _scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run": str(job.next_run_time) if job.next_run_time else None
        })
    
    return {
        "running": _is_running,
        "jobs": jobs
    }


# ============================================
# PDF 분석 스케줄러 (설계서 8.1) - 향후 활성화
# ============================================

async def analyze_pending_announcements():
    """
    미분석 공고 일괄 분석 (설계서 8.1)
    
    TODO: DB 연동 후 활성화
    """
    logger.info("[Scheduler] 미분석 공고 분석 시작...")
    # TODO: 실제 구현
    logger.info("[Scheduler] 분석 완료")


def run_crawler():
    """
    크롤러 실행 (기존 함수)
    """
    logger.info("[Scheduler] 크롤러 실행...")
    # TODO: 기존 크롤러 호출


# ============================================
# 새 공고 즉시 분석 트리거 (설계서 8.2)
# ============================================

async def trigger_analysis(announcement_id: int):
    """새 공고 즉시 분석"""
    logger.info(f"[Scheduler] 즉시 분석: {announcement_id}")


async def on_new_announcement(announcement):
    """새 공고 등록 시 호출"""
    asyncio.create_task(trigger_analysis(announcement.id))
