# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""APScheduler 每日开奖后增量刷新。"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import SCHEDULE_HOUR, SCHEDULE_MINUTE
from .fetcher import service

logger = logging.getLogger("scheduler")
_scheduler: BackgroundScheduler | None = None


def _job():
    logger.info("定时增量抓取开始")
    try:
        service.update_all()
    except Exception as e:  # noqa: BLE001
        logger.error("定时抓取失败: %s", e)


def start_scheduler():
    global _scheduler
    if _scheduler is not None:
        return
    # 使用本机时区（用户在中国大陆运行即为东八区），避免依赖 pytz/tzdata
    _scheduler = BackgroundScheduler()
    # 直接传 CronTrigger 实例：避免依赖 entry_points 字符串发现（PyInstaller 打包后不可用）
    _scheduler.add_job(
        _job,
        CronTrigger(hour=SCHEDULE_HOUR, minute=SCHEDULE_MINUTE),
        id="daily_fetch",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("调度器已启动（每日 %02d:%02d 本地时间）", SCHEDULE_HOUR, SCHEDULE_MINUTE)


def stop_scheduler():
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None