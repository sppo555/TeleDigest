#!/usr/bin/env python3
"""TeleDigest — Telegram 唯讀型訊息監控助手

入口點：初始化系統並啟動排程
"""

import argparse
import asyncio
import signal
import sys
from collections import defaultdict
from datetime import datetime, timedelta

from src import __version__
from src.bot_reporter import BotReporter
from src.config import Config
from src.database import Database
from src.fetcher import MessageFetcher
from src.filter import NoiseFilter
from src.formatter import MessageFormatter
from src.logger import create_logger
from src.scheduler import MonitorScheduler, get_time_window
from src.userbot import UserBot

log = create_logger("Main")


class TeleDigest:
    """TeleDigest 主控制器 — 串接所有模組"""

    def __init__(self):
        self.db = Database()
        self.userbot = UserBot()
        self.reporter = BotReporter()
        self.formatter = MessageFormatter()
        self.noise_filter = NoiseFilter()
        self.fetcher: MessageFetcher | None = None
        self.scheduler = MonitorScheduler()

    async def init(self) -> None:
        """系統初始化"""
        log.tag("啟動").info(f"TeleDigest v{__version__} 啟動中...")
        Config.ensure_dirs()

        # 驗證設定
        missing = Config.validate()
        if missing:
            log.tag("設定").error(f"缺少必要設定：{', '.join(missing)}")
            log.tag("設定").error("請複製 .env.example 為 .env 並填入正確設定")
            sys.exit(1)

        # 初始化資料庫
        self.db.connect()
        self.db.init_schema()

        # 連線 Telegram（需在白名單解析前完成）
        await self.userbot.connect()
        self.fetcher = MessageFetcher(self.userbot.client)

        # 同步白名單（優先 .env，回退 config.yaml）
        env_ids = Config.get_whitelist_source_ids()
        if env_ids:
            resolved = await self.userbot.resolve_sources(env_ids)
            if resolved:
                self.db.sync_whitelist_from_yaml(resolved)
                log.tag("白名單").info(
                    f"已從 .env 解析 {len(resolved)} 筆白名單來源"
                )
            else:
                log.tag("白名單").warning("WHITELIST_SOURCE_IDS 中的 ID 全部無法解析")
        else:
            yaml_whitelist = Config.get_whitelist()
            if yaml_whitelist:
                self.db.sync_whitelist_from_yaml(yaml_whitelist)
                log.tag("白名單").info(f"已從 config.yaml 載入 {len(yaml_whitelist)} 筆白名單來源")
            else:
                log.tag("白名單").warning(
                    "未設定白名單，請在 .env 設定 WHITELIST_SOURCE_IDS 或編輯 config.yaml"
                )

        # 測試 Bot 連線
        await self.reporter.test_connection()

        log.tag("啟動").info("系統初始化完成")

    async def shutdown(self) -> None:
        """系統關閉"""
        log.tag("關閉").info("正在關閉系統...")
        self.scheduler.stop()
        await self.userbot.disconnect()
        self.db.close()
        log.tag("關閉").info("TeleDigest 已停止")

    async def run_batch(self, window_start: datetime, window_end: datetime) -> None:
        """執行一次完整的批次處理流程

        流程：
        1. 取得來源（白名單或所有對話）
        2. 從來源抓取時間窗內的訊息
        3. 雜訊過濾
        4. 儲存到資料庫
        5. 格式化報告
        6. Bot 發送報告
        7. 記錄批次結果
        """
        batch_id = self.db.start_batch_run(
            window_start.isoformat(), window_end.isoformat()
        )

        try:
            # 1. 取得來源並抓取訊息
            self.noise_filter.reset_dedup()

            if Config.is_fetch_all():
                # FETCH_SOURCE=all：從所有聊天視窗抓取
                log.tag("批次").info("來源模式：所有聊天視窗")
                messages_by_source = await self.fetcher.fetch_from_all_dialogs(
                    window_start, window_end
                )
                whitelist = []  # 全域模式無白名單統計
            else:
                # FETCH_SOURCE=whitelist：從白名單來源抓取
                whitelist = self.db.get_whitelist(active_only=True)
                if not whitelist:
                    log.tag("批次").warning("白名單為空，跳過本次批次")
                    self.db.complete_batch_run(batch_id, 0, 0)
                    return
                messages_by_source = await self.fetcher.fetch_from_sources(
                    whitelist, window_start, window_end
                )

            # 3. 雜訊過濾
            filtered_by_source: dict[str, list] = {}
            total_messages = 0
            for source_key, messages in messages_by_source.items():
                filtered = self.noise_filter.filter_messages(messages)
                if filtered:
                    filtered_by_source[source_key] = filtered
                    total_messages += len(filtered)

            # 4. 儲存到資料庫
            for source_key, messages in filtered_by_source.items():
                for msg in messages:
                    self.db.insert_message(**msg)

            # 5. 計算白名單統計
            whitelist_stats: dict[str, int] = defaultdict(int)
            for src in whitelist:
                whitelist_stats[src.get("source_type", "unknown")] += 1

            # 6. 格式化報告
            report = self.formatter.format_report(
                filtered_by_source, window_start, window_end,
                whitelist_stats=dict(whitelist_stats),
            )

            # 7. 發送報告
            await self.reporter.send_report(report)

            # 8. 記錄批次完成
            self.db.complete_batch_run(
                batch_id, total_messages, len(filtered_by_source)
            )

            log.tag("完成").info(
                f"批次 #{batch_id} 完成：{total_messages} 訊息, "
                f"{len(filtered_by_source)} 個有 tag 來源"
            )

        except Exception as e:
            self.db.fail_batch_run(batch_id, str(e))
            log.tag("失敗").error(f"批次 #{batch_id} 失敗：{e}", exc_info=True)

    async def run_scheduler(self) -> None:
        """啟動排程模式"""
        self.scheduler.set_batch_callback(self.run_batch)
        self.scheduler.setup_schedules()
        self.scheduler.start()

        log.tag("啟動").info("TeleDigest 排程模式已啟動，等待排程觸發...")

        # 保持運行
        stop_event = asyncio.Event()

        def _signal_handler():
            log.tag("關閉").info("收到中斷信號...")
            stop_event.set()

        loop = asyncio.get_event_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, _signal_handler)

        await stop_event.wait()

    async def run_once(self) -> None:
        """立即執行一次批次（手動模式）

        手動模式以「現在」為 window_end，往前推 1 小時（白天）或 4 小時（夜間），
        確保能抓到最近剛發的訊息。
        """
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(Config.TIMEZONE)
        now = datetime.now(tz)
        hour = now.hour
        if 8 <= hour < 20:
            window_start = now - timedelta(hours=1)
        else:
            window_start = now - timedelta(hours=4)

        log.tag("手動").info(
            f"手動執行批次：{window_start.strftime('%H:%M')}-{now.strftime('%H:%M')}"
        )
        await self.run_batch(window_start, now)


async def async_main(mode: str) -> None:
    """非同步主程式"""
    app = TeleDigest()

    try:
        await app.init()

        if mode == "once":
            await app.run_once()
        else:
            await app.run_scheduler()

    except KeyboardInterrupt:
        log.tag("關閉").info("收到中斷信號...")
    finally:
        await app.shutdown()


def main() -> None:
    """主程式入口"""
    parser = argparse.ArgumentParser(
        description="TeleDigest — Telegram 唯讀型訊息監控助手"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="立即執行一次批次處理（不啟動排程）",
    )
    args = parser.parse_args()

    mode = "once" if args.once else "schedule"
    asyncio.run(async_main(mode))


if __name__ == "__main__":
    main()
