"""訊息過濾模組 — 雜訊排除與去重

遵循需求文件 §8.2 雜訊排除能力：
- 過濾純表情符號訊息
- 過濾過短訊息（少於 5 個字元）
- 過濾系統通知訊息
- 訊息去重（相同 message_id + source_id）
"""

import re
import unicodedata
from typing import Any

from src.config import Config
from src.logger import create_logger

log = create_logger("Filter.NoiseFilter")

# 表情符號 pattern（匹配 Unicode emoji 區段）
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # 表情
    "\U0001F300-\U0001F5FF"  # 符號 & 象形文字
    "\U0001F680-\U0001F6FF"  # 交通 & 地圖
    "\U0001F1E0-\U0001F1FF"  # 旗幟
    "\U00002702-\U000027B0"  # 裝飾符號
    "\U000024C2-\U0001F251"  # 圈號字母
    "\U0001F900-\U0001F9FF"  # 補充表情
    "\U0001FA00-\U0001FA6F"  # 象棋
    "\U0001FA70-\U0001FAFF"  # 擴充表情
    "\U00002600-\U000026FF"  # 雜項符號
    "\U0000FE00-\U0000FE0F"  # 變體選擇器
    "\U0000200D"             # ZWJ
    "\U00000020"             # 空格
    "]+",
    flags=re.UNICODE,
)

# 系統訊息特徵（常見的 Telegram 系統通知文字）
SYSTEM_MESSAGE_PATTERNS = [
    r"^.+ joined the group$",
    r"^.+ left the group$",
    r"^.+ added .+$",
    r"^.+ removed .+$",
    r"^.+ changed the group .+$",
    r"^.+ pinned a message$",
    r"^The group photo was .+$",
    r"^.+ joined the group via invite link$",
    r"^.+已加入群組$",
    r"^.+已離開群組$",
    r"^.+已變更群組.+$",
    r"^.+釘選了一則訊息$",
]

SYSTEM_MSG_RE = [re.compile(p, re.IGNORECASE) for p in SYSTEM_MESSAGE_PATTERNS]


class NoiseFilter:
    """雜訊過濾器"""

    def __init__(self):
        cfg = Config.get_noise_filter()
        self._min_length = cfg.get("min_message_length", 5)
        self._filter_emoji = cfg.get("filter_emoji_only", True)
        self._filter_system = cfg.get("filter_system_messages", True)
        self._seen_ids: set[tuple[int, int]] = set()  # (message_id, source_id)

        log.tag("初始化").info(
            f"雜訊過濾器：最短 {self._min_length} 字, "
            f"過濾表情={self._filter_emoji}, 過濾系統訊息={self._filter_system}"
        )

    def filter_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """過濾訊息列表，移除雜訊並去重

        Args:
            messages: 原始訊息列表

        Returns:
            過濾後的訊息列表
        """
        original_count = len(messages)
        filtered = []

        for msg in messages:
            reason = self._should_filter(msg)
            if reason:
                log.tag("過濾").debug(
                    f"已過濾訊息 {msg.get('message_id')}: {reason}"
                )
                continue
            filtered.append(msg)

        removed = original_count - len(filtered)
        if removed > 0:
            log.tag("過濾").info(
                f"雜訊過濾完成：{original_count} → {len(filtered)} "
                f"（移除 {removed} 則）"
            )

        return filtered

    def _should_filter(self, msg: dict[str, Any]) -> str | None:
        """判斷訊息是否應被過濾

        Returns:
            過濾原因字串，或 None（不過濾）
        """
        content = msg.get("content", "")
        message_id = msg.get("message_id", 0)
        source_id = msg.get("source_id", 0)

        # 1. 去重
        key = (message_id, source_id)
        if key in self._seen_ids:
            return "重複訊息"
        self._seen_ids.add(key)

        # 2. 過短訊息
        text_stripped = content.strip()
        if len(text_stripped) < self._min_length:
            return f"過短訊息（{len(text_stripped)} 字 < {self._min_length}）"

        # 3. 純表情符號
        if self._filter_emoji and self._is_emoji_only(text_stripped):
            return "純表情符號訊息"

        # 4. 系統通知
        if self._filter_system and self._is_system_message(text_stripped):
            return "系統通知訊息"

        return None

    @staticmethod
    def _is_emoji_only(text: str) -> bool:
        """判斷是否為純表情符號訊息"""
        cleaned = EMOJI_PATTERN.sub("", text).strip()
        return len(cleaned) == 0

    @staticmethod
    def _is_system_message(text: str) -> bool:
        """判斷是否為系統通知訊息"""
        for pattern in SYSTEM_MSG_RE:
            if pattern.match(text):
                return True
        return False

    def reset_dedup(self) -> None:
        """重置去重記錄（每次批次開始時呼叫）"""
        self._seen_ids.clear()
        log.tag("去重").debug("已重置去重記錄")
