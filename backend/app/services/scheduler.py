"""
크롤러 스케줄러
매일 정해진 시간에 공고를 자동으로 크롤링합니다.
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
from datetime import datetime

from app.core.database import AsyncSessionLocal
from app.services.crawler import crawl_and_save


# 스케줄러 인스턴스
scheduler = AsyncIOScheduler()


async def scheduled_crawl():
    """
    스케줄된 크롤링 작업
    """
    print(f"[스케줄러] 크롤링 시작: {datetime.now()}")
    
    async with AsyncSessionLocal() as db:
        try:
            result = await crawl_and_save(db)
            
            if result.get("success"):
                print(f"[스케줄러] 크롤링 완료: "
                      f"수집 {result.get('crawled', 0)}개, "
                      f"신규 {result.get('created', 0)}개, "
                      f"업데이트 {result.get('updated', 0)}개")
            else:
                print(f"[스케줄러] 크롤링 실패: {result.get('error')}")
                
        except Exception as e:
            print(f"[스케줄러] 크롤링 에러: {e}")


def setup_scheduler():
    """
    스케줄러 설정 및 시작
    
    기본 스케줄:
    - 매일 오전 6시, 12시, 18시에 크롤링 실행
    """
    
    # 매일 오전 6시
    scheduler.add_job(
        scheduled_crawl,
        CronTrigger(hour=6, minute=0),
        id="crawl_morning",
        name="Morning Crawl",
        replace_existing=True
    )
    
    # 매일 오후 12시
    scheduler.add_job(
        scheduled_crawl,
        CronTrigger(hour=12, minute=0),
        id="crawl_noon",
        name="Noon Crawl",
        replace_existing=True
    )
    
    # 매일 오후 6시
    scheduler.add_job(
        scheduled_crawl,
        CronTrigger(hour=18, minute=0),
        id="crawl_evening",
        name="Evening Crawl",
        replace_existing=True
    )
    
    print("[스케줄러] 크롤링 스케줄 설정 완료")
    print("  - 매일 06:00 크롤링")
    print("  - 매일 12:00 크롤링")
    print("  - 매일 18:00 크롤링")


def start_scheduler():
    """스케줄러 시작"""
    setup_scheduler()
    scheduler.start()
    print("[스케줄러] 시작됨")


def stop_scheduler():
    """스케줄러 중지"""
    scheduler.shutdown()
    print("[스케줄러] 중지됨")


# 수동 크롤링 실행 (테스트용)
async def run_manual_crawl():
    """수동으로 크롤링 실행"""
    await scheduled_crawl()


if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(run_manual_crawl())
