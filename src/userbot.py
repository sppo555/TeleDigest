"""Telegram UserBot 連線模組 — 使用 Telethon Client API

職責：
- 建立與管理個人帳號的 Telegram 連線
- 提供唯讀存取介面
- Session 檔案管理
"""

from pathlib import Path

from telethon import TelegramClient
from telethon.tl.types import (
    Channel,
    Chat,
    User,
    Dialog,
)

from src.config import Config
from src.logger import create_logger

log = create_logger("UserBot.Client")


class UserBot:
    """Telegram 個人帳號客戶端（唯讀模式）"""

    def __init__(self):
        Config.ensure_dirs()
        session_path = Config.SESSION_DIR / "teledigest_user"
        self.client = TelegramClient(
            str(session_path),
            Config.API_ID,
            Config.API_HASH,
        )
        self._connected = False

    async def connect(self) -> None:
        """連線並登入（首次需要輸入驗證碼）"""
        log.tag("連線").info("正在連線到 Telegram...")
        await self.client.start(phone=Config.PHONE)
        self._connected = True

        me = await self.client.get_me()
        log.tag("連線").info(
            f"已登入：{me.first_name} (@{me.username or 'N/A'}) [ID: {me.id}]"
        )

    async def disconnect(self) -> None:
        """斷開連線"""
        if self._connected:
            await self.client.disconnect()
            self._connected = False
            log.tag("連線").info("已斷開 Telegram 連線")

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def list_all_dialogs(self) -> list[dict]:
        """列出帳號中所有的對話（頻道、群組、私訊）

        Returns:
            list[dict]: 每個對話的資訊，包含：
                - id: 對話 ID
                - name: 名稱
                - type: 'channel' / 'group' / 'user'
                - username: @username（若有）
                - members_count: 成員數（若可取得）
                - unread_count: 未讀訊息數
        """
        log.tag("對話列表").info("正在獲取所有對話...")
        dialogs = await self.client.get_dialogs()

        result = []
        for dialog in dialogs:
            entity = dialog.entity
            is_forum = getattr(entity, "forum", False)
            info = {
                "id": dialog.id,
                "name": dialog.name or "(未命名)",
                "type": self._get_entity_type(entity),
                "username": getattr(entity, "username", None) or "",
                "members_count": getattr(entity, "participants_count", None) or 0,
                "unread_count": dialog.unread_count,
                "is_forum": bool(is_forum),
            }
            result.append(info)

        # 統計
        channels = [d for d in result if d["type"] == "channel"]
        groups = [d for d in result if d["type"] == "group"]
        users = [d for d in result if d["type"] == "user"]

        log.tag("對話列表").info(
            f"共取得 {len(result)} 個對話："
            f"{len(channels)} 頻道, {len(groups)} 群組, {len(users)} 私訊"
        )
        return result

    async def resolve_sources(self, source_ids: list[int]) -> list[dict]:
        """將 source ID 列表解析為完整的白名單資訊

        透過 Telegram API 取得每個 ID 的名稱、類型和 forum 狀態。
        用於支援 .env WHITELIST_SOURCE_IDS 的自動解析。

        Args:
            source_ids: 來源 ID 列表

        Returns:
            list[dict]: 完整白名單，每項包含 source_id, source_type, source_name, is_forum
        """
        resolved = []
        for sid in source_ids:
            try:
                entity = await self.client.get_entity(sid)
                stype = self._get_entity_type(entity)
                sname = getattr(entity, "title", None) or getattr(entity, "first_name", "") or str(sid)
                is_forum = bool(getattr(entity, "forum", False))
                resolved.append({
                    "source_id": sid,
                    "source_type": stype,
                    "source_name": sname,
                    "is_forum": is_forum,
                    "notes": f"auto-resolved from .env",
                })
                forum_tag = " [Topic]" if is_forum else ""
                log.tag("白名單").info(f"已解析：{sname}{forum_tag} ({stype}:{sid})")
            except Exception as e:
                log.tag("白名單").warning(f"無法解析 ID {sid}：{e}")
        return resolved

    @staticmethod
    def _get_entity_type(entity) -> str:
        """判斷對話類型"""
        if isinstance(entity, Channel):
            if entity.megagroup or entity.gigagroup:
                return "group"
            return "channel"
        elif isinstance(entity, Chat):
            return "group"
        elif isinstance(entity, User):
            return "user"
        return "unknown"
