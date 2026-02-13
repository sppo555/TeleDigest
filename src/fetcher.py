"""訊息抓取模組 — 從白名單來源讀取訊息

職責：
- 根據時間窗從白名單來源抓取訊息
- Tag 偵測（@username、關鍵字、回覆偵測）
- 唯讀模式強制執行
- 指數退避重試機制
"""

import asyncio
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from telethon import TelegramClient
from telethon.tl.types import (
    Message,
    MessageEntityMention,
    MessageEntityMentionName,
    MessageService,
    PeerChannel,
    PeerChat,
    PeerUser,
)

from src.config import Config
from src.logger import create_logger

log = create_logger("UserBot.MessageFetcher")

# 最大重試次數
MAX_RETRIES = 3
# 基礎重試延遲（秒）
BASE_RETRY_DELAY = 2


class ReadOnlyViolationError(Exception):
    """唯讀模式違規例外"""
    pass


class MessageFetcher:
    """訊息抓取器（唯讀模式）"""

    # 禁止呼叫的方法名稱（唯讀強制執行）
    FORBIDDEN_METHODS = frozenset({
        "send_message",
        "edit_message",
        "delete_messages",
        "forward_messages",
        "send_file",
        "send_read_acknowledge",
    })

    def __init__(self, client: TelegramClient):
        self._client = client
        self._monitor_username = Config.MONITOR_USERNAME.lower().lstrip("@")
        self._tag_keywords = [kw.lower() for kw in Config.get_tag_keywords()]
        self._my_user_id: int | None = None
        log.tag("初始化").info(
            f"監控 username: @{self._monitor_username}, "
            f"tag 關鍵字: {self._tag_keywords}"
        )

    async def _ensure_my_user_id(self) -> int:
        """懶載入當前登入帳號的 user_id"""
        if self._my_user_id is None:
            me = await self._client.get_me()
            self._my_user_id = me.id
        return self._my_user_id

    async def fetch_messages_from_source(
        self,
        source_id: int,
        source_name: str,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        """從單一來源抓取時間窗內的訊息

        Args:
            source_id: 來源 ID（頻道/群組/私訊）
            source_name: 來源名稱（用於日誌）
            window_start: 時間窗開始（UTC）
            window_end: 時間窗結束（UTC）

        Returns:
            list[dict]: 訊息資料列表
        """
        log.tag("抓取訊息").info(
            f"開始抓取：{source_name} ({source_id}), "
            f"時間窗：{window_start.strftime('%H:%M')}-{window_end.strftime('%H:%M')}"
        )

        messages = []
        retry_count = 0

        while retry_count <= MAX_RETRIES:
            try:
                entity = await self._client.get_entity(source_id)

                async for msg in self._client.iter_messages(
                    entity,
                    offset_date=window_end,
                    reverse=False,
                ):
                    # 跳過時間窗外的訊息
                    if msg.date < window_start:
                        break
                    if msg.date >= window_end:
                        continue

                    # 跳過系統訊息
                    if isinstance(msg, MessageService):
                        continue

                    # 跳過無文字內容的訊息
                    if not msg.message:
                        continue

                    parsed = await self._parse_message(msg, source_id, source_name)
                    if parsed:
                        messages.append(parsed)

                log.tag("抓取訊息").info(
                    f"完成抓取：{source_name} → {len(messages)} 則訊息"
                )
                break  # 成功，跳出重試迴圈

            except Exception as e:
                retry_count += 1
                if retry_count > MAX_RETRIES:
                    log.tag("抓取訊息").error(
                        f"抓取失敗（已重試 {MAX_RETRIES} 次）：{source_name} - {e}"
                    )
                    raise
                delay = BASE_RETRY_DELAY * (2 ** (retry_count - 1))
                log.tag("重試").warning(
                    f"抓取失敗，{delay}s 後重試 ({retry_count}/{MAX_RETRIES})：{e}"
                )
                await asyncio.sleep(delay)

        return messages

    async def fetch_from_whitelist(
        self,
        whitelist: list[dict],
        window_start: datetime,
        window_end: datetime,
    ) -> dict[str, list[dict[str, Any]]]:
        """從所有白名單來源抓取訊息

        Args:
            whitelist: 白名單列表 [{source_type, source_id, source_name}]
            window_start: 時間窗開始
            window_end: 時間窗結束

        Returns:
            dict: {source_key: [messages]} 只包含有 tag 的來源
        """
        log.tag("批次抓取").info(
            f"開始批次抓取：{len(whitelist)} 個來源, "
            f"時間窗：{window_start.strftime('%H:%M')}-{window_end.strftime('%H:%M')}"
        )

        result: dict[str, list[dict]] = {}
        sources_with_tags = 0

        for source in whitelist:
            source_id = source["source_id"]
            source_name = source.get("source_name", str(source_id))
            source_type = source.get("source_type", "unknown")

            try:
                messages = await self.fetch_messages_from_source(
                    source_id=source_id,
                    source_name=source_name,
                    window_start=window_start,
                    window_end=window_end,
                )

                # 只保留有 tag 的來源
                tagged_messages = [m for m in messages if m["has_tag"]]
                if tagged_messages:
                    key = f"{source_type}:{source_id}"
                    result[key] = tagged_messages
                    sources_with_tags += 1
                    log.tag("Tag檢測").info(
                        f"來源 {source_name} 有 {len(tagged_messages)} 則含 tag 訊息"
                    )

                # 避免觸發 API 限流
                await asyncio.sleep(0.5)

            except Exception as e:
                log.tag("批次抓取").error(f"來源 {source_name} 抓取失敗：{e}")
                continue

        log.tag("批次抓取").info(
            f"批次抓取完成：{sources_with_tags}/{len(whitelist)} 個來源有 tag"
        )
        return result

    async def _parse_message(
        self, msg: Message, source_id: int, source_name: str
    ) -> dict[str, Any] | None:
        """解析單則訊息"""
        text = msg.message or ""
        sender_id = msg.sender_id
        sender_name = self._get_sender_name(msg)

        # 偵測 tag（含回覆偵測）
        has_tag, tag_type = await self._detect_tag(msg, text, source_id)

        return {
            "message_id": msg.id,
            "source_type": self._get_source_type(source_id, msg),
            "source_id": source_id,
            "source_name": source_name,
            "content": text,
            "sender_id": sender_id,
            "sender_name": sender_name,
            "timestamp": msg.date.isoformat(),
            "has_tag": has_tag,
            "tag_type": tag_type,
        }

    async def _detect_tag(
        self, msg: Message, text: str, source_id: int
    ) -> tuple[bool, str | None]:
        """偵測訊息中是否包含 tag

        檢測順序：
        1. @username entity 提及
        2. 文字中的 @username
        3. 預定義關鍵字（@all / @everyone）
        4. 回覆偵測（有人回覆我的訊息）

        Returns:
            (has_tag, tag_type): tag_type 為 'mention' / 'keyword' / 'reply' / None
        """
        my_user_id = await self._ensure_my_user_id()

        # 跳過自己發的訊息（不自觸發）
        if msg.sender_id == my_user_id:
            return False, None

        # 1. 檢查 Telegram entity 中的 mention
        if msg.entities:
            for entity in msg.entities:
                if isinstance(entity, MessageEntityMention):
                    # @username 形式
                    mention = text[entity.offset:entity.offset + entity.length]
                    if mention.lower().lstrip("@") == self._monitor_username:
                        return True, "mention"
                elif isinstance(entity, MessageEntityMentionName):
                    # 無 username 的用戶提及（透過 user_id）
                    if entity.user_id == my_user_id:
                        return True, "mention"

        # 2. 文字中搜尋 @username（備用）
        text_lower = text.lower()
        if f"@{self._monitor_username}" in text_lower:
            return True, "mention"

        # 3. 關鍵字檢測
        for keyword in self._tag_keywords:
            if keyword in text_lower:
                return True, "keyword"

        # 4. 回覆偵測 — 有人回覆我的訊息
        if msg.reply_to and getattr(msg.reply_to, "reply_to_msg_id", None):
            try:
                replied_msg = await self._client.get_messages(
                    source_id, ids=msg.reply_to.reply_to_msg_id
                )
                if replied_msg and replied_msg.sender_id == my_user_id:
                    return True, "reply"
            except Exception as e:
                log.tag("回覆偵測").debug(f"無法取得被回覆訊息：{e}")

        return False, None

    @staticmethod
    def _get_sender_name(msg: Message) -> str:
        """取得發送者名稱"""
        if msg.sender:
            if hasattr(msg.sender, "first_name"):
                name = msg.sender.first_name or ""
                if hasattr(msg.sender, "last_name") and msg.sender.last_name:
                    name += f" {msg.sender.last_name}"
                return name.strip()
            if hasattr(msg.sender, "title"):
                return msg.sender.title or "(頻道)"
        return "(未知)"

    @staticmethod
    def _get_source_type(source_id: int, msg: Message) -> str:
        """判斷來源類型"""
        if msg.peer_id:
            if isinstance(msg.peer_id, PeerChannel):
                return "channel"
            elif isinstance(msg.peer_id, PeerChat):
                return "group"
            elif isinstance(msg.peer_id, PeerUser):
                return "user"
        # 根據 ID 正負判斷
        if source_id < 0:
            return "group"
        return "user"

    def __getattr__(self, name: str):
        """攔截禁止的方法呼叫（唯讀模式強制執行）"""
        if name in self.FORBIDDEN_METHODS:
            raise ReadOnlyViolationError(
                f"❌ 唯讀模式違規：禁止呼叫 {name}()"
            )
        raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")
