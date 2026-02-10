"""Bot 報告發送模組 — 透過 Telegram Bot API 發送報告

職責：
- 將格式化後的報告發送到指定頻道
- 處理訊息長度限制（Telegram 單則上限 4096 字元）
- 錯誤重試機制
"""

import asyncio
from typing import Any

from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import RetryAfter, TelegramError

from src.config import Config
from src.logger import create_logger

log = create_logger("Bot.Reporter")

# Telegram 單則訊息上限
MAX_MESSAGE_LENGTH = 4096
# 最大重試次數
MAX_RETRIES = 3


class BotReporter:
    """Telegram Bot 報告發送器"""

    def __init__(self):
        self._bot = Bot(token=Config.BOT_TOKEN)
        self._channel_id = Config.REPORT_CHANNEL_ID
        self._thread_id = Config.REPORT_THREAD_ID
        thread_info = f", Topic ID：{self._thread_id}" if self._thread_id else ""
        log.tag("初始化").info(f"Bot Reporter 初始化，目標頻道：{self._channel_id}{thread_info}")

    async def send_report(self, report_text: str) -> bool:
        """發送報告到指定頻道

        Args:
            report_text: 格式化後的報告文字

        Returns:
            是否發送成功
        """
        if not report_text:
            log.tag("發送").warning("報告內容為空，跳過發送")
            return False

        # 分割過長訊息
        chunks = self._split_message(report_text)
        log.tag("發送").info(
            f"準備發送報告：{len(report_text)} 字, {len(chunks)} 則訊息"
        )

        success = True
        for i, chunk in enumerate(chunks):
            sent = await self._send_with_retry(chunk)
            if not sent:
                log.tag("發送").error(f"第 {i + 1}/{len(chunks)} 則發送失敗")
                success = False
                break

            # 多則訊息間延遲，避免限流
            if i < len(chunks) - 1:
                await asyncio.sleep(1)

        if success:
            log.tag("發送").info(f"報告已發送至頻道：{self._channel_id}")
        return success

    async def _send_with_retry(self, text: str) -> bool:
        """帶重試的訊息發送"""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                kwargs = {
                    "chat_id": self._channel_id,
                    "text": text,
                }
                if self._thread_id:
                    kwargs["message_thread_id"] = self._thread_id
                await self._bot.send_message(**kwargs)
                return True

            except RetryAfter as e:
                wait_time = e.retry_after
                log.tag("限流").warning(
                    f"觸發限流，等待 {wait_time}s 後重試 ({attempt}/{MAX_RETRIES})"
                )
                await asyncio.sleep(wait_time)

            except TelegramError as e:
                log.tag("發送").error(
                    f"發送失敗 ({attempt}/{MAX_RETRIES})：{e}"
                )
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)
                else:
                    return False

        return False

    @staticmethod
    def _split_message(text: str) -> list[str]:
        """將過長訊息分割為多則

        分割策略：
        1. 優先在分隔線處分割
        2. 其次在換行處分割
        3. 最後強制截斷
        """
        if len(text) <= MAX_MESSAGE_LENGTH:
            return [text]

        chunks = []
        remaining = text

        while remaining:
            if len(remaining) <= MAX_MESSAGE_LENGTH:
                chunks.append(remaining)
                break

            # 在限制長度內找最後一個分隔線
            cut_pos = remaining.rfind("━" * 5, 0, MAX_MESSAGE_LENGTH)
            if cut_pos > 0:
                chunks.append(remaining[:cut_pos].rstrip())
                remaining = remaining[cut_pos:]
                continue

            # 在限制長度內找最後一個換行
            cut_pos = remaining.rfind("\n", 0, MAX_MESSAGE_LENGTH)
            if cut_pos > 0:
                chunks.append(remaining[:cut_pos])
                remaining = remaining[cut_pos + 1:]
                continue

            # 強制截斷
            chunks.append(remaining[:MAX_MESSAGE_LENGTH])
            remaining = remaining[MAX_MESSAGE_LENGTH:]

        return chunks

    async def test_connection(self) -> bool:
        """測試 Bot 連線是否正常"""
        try:
            me = await self._bot.get_me()
            log.tag("測試").info(
                f"Bot 連線正常：@{me.username} ({me.first_name})"
            )
            return True
        except TelegramError as e:
            log.tag("測試").error(f"Bot 連線失敗：{e}")
            return False
