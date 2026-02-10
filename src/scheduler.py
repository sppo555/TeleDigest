"""排程與自動化模組 — 遵循需求文件 §5 時段與抓取頻率

時段規則：
- 白天（08:00-20:00）：每 1 小時，時間窗 1 小時
- 夜間（20:00-翌日08:00）：每 4 小時，時間窗 4 小時

執行時間點：
- 白天：08:00, 09:00, 10:00, ..., 19:00, 20:00
- 夜間：20:00, 00:00, 04:00, 08:00
"""

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from src.config import Config
from src.logger import create_logger

log = create_logger("Scheduler")


def get_time_window(now: datetime) -> tuple[datetime, datetime]:
    """根據當前時間計算對應的時間窗

    Args:
        now: 當前時間（帶時區）

    Returns:
        (window_start, window_end) 時間窗起訖
    """
    hour = now.hour

    if 8 <= hour < 20:
        # 白天：最近 1 小時
        window_end = now.replace(minute=0, second=0, microsecond=0)
        window_start = window_end - timedelta(hours=1)
    else:
        # 夜間：最近 4 小時
        window_end = now.replace(minute=0, second=0, microsecond=0)
        window_start = window_end - timedelta(hours=4)

    return window_start, window_end


class MonitorScheduler:
    """監控排程器 — 管理白天/夜間排程"""

    def __init__(self):
        self._tz = ZoneInfo(Config.TIMEZONE)
        self._scheduler = AsyncIOScheduler(timezone=self._tz)
        self._batch_callback = None
        log.tag("初始化").info(f"排程器初始化，時區：{Config.TIMEZONE}")

    def set_batch_callback(self, callback) -> None:
        """設定批次處理回呼函式

        callback 簽名：async def callback(window_start, window_end) -> None
        """
        self._batch_callback = callback

    def setup_schedules(self) -> None:
        """設定白天與夜間排程"""
        # 白天排程：08:00 ~ 20:00 每小時整點
        self._scheduler.add_job(
            self._trigger_batch,
            CronTrigger(hour="8-20", minute=0, timezone=self._tz),
            id="daytime_batch",
            name="白天批次（每小時）",
            replace_existing=True,
        )

        # 夜間排程：00:00, 04:00
        self._scheduler.add_job(
            self._trigger_batch,
            CronTrigger(hour="0,4", minute=0, timezone=self._tz),
            id="nighttime_batch",
            name="夜間批次（每4小時）",
            replace_existing=True,
        )

        log.tag("排程").info("排程設定完成：白天 08-20 每小時 / 夜間 00,04")

    async def _trigger_batch(self) -> None:
        """觸發批次處理"""
        now = datetime.now(self._tz)
        window_start, window_end = get_time_window(now)

        log.tag("觸發").info(
            f"排程觸發：{now.strftime('%H:%M')}, "
            f"時間窗 {window_start.strftime('%H:%M')}-{window_end.strftime('%H:%M')}"
        )

        if self._batch_callback:
            try:
                await self._batch_callback(window_start, window_end)
            except Exception as e:
                log.tag("觸發").error(f"批次處理失敗：{e}", exc_info=True)
        else:
            log.tag("觸發").warning("未設定批次回呼函式")

    def start(self) -> None:
        """啟動排程器"""
        self._scheduler.start()
        jobs = self._scheduler.get_jobs()
        log.tag("啟動").info(f"排程器已啟動，共 {len(jobs)} 個排程任務")
        for job in jobs:
            log.tag("排程").info(f"  - {job.name}: 下次執行 {job.next_run_time}")

    def stop(self) -> None:
        """停止排程器"""
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            log.tag("停止").info("排程器已停止")

    async def run_once(self) -> None:
        """立即執行一次批次（用於測試或手動觸發）"""
        log.tag("手動").info("手動觸發批次處理...")
        await self._trigger_batch()

    @property
    def is_running(self) -> bool:
        return self._scheduler.running
