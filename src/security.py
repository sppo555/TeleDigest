"""安全與合規模組 — 遵循需求文件 §10 安全與合規需求

職責：
- 唯讀模式驗證器
- 白名單強制執行
- API 憑證安全檢查
- 帳號風險控制（速率限制）
- 資料清理排程
"""

import os
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from src.config import Config
from src.logger import create_logger

log = create_logger("Security")


class RateLimiter:
    """API 呼叫速率限制器 — 避免觸發 Telegram 限制

    規則：
    - 每秒最多 N 次 API 呼叫
    - 超過限制時自動延遲
    """

    def __init__(self, max_calls_per_second: float = 1.0):
        self._min_interval = 1.0 / max_calls_per_second
        self._last_call_time: float = 0.0
        self._call_count: int = 0

    async def wait(self) -> None:
        """等待直到可以進行下一次呼叫"""
        import asyncio

        now = time.monotonic()
        elapsed = now - self._last_call_time
        if elapsed < self._min_interval:
            wait_time = self._min_interval - elapsed
            await asyncio.sleep(wait_time)

        self._last_call_time = time.monotonic()
        self._call_count += 1

    @property
    def total_calls(self) -> int:
        return self._call_count


class WhitelistEnforcer:
    """白名單強制執行器"""

    def __init__(self, whitelist_ids: set[int]):
        self._allowed_ids = whitelist_ids
        log.tag("白名單").info(f"白名單強制執行器初始化：{len(whitelist_ids)} 個允許來源")

    def is_allowed(self, source_id: int) -> bool:
        """檢查來源是否在白名單中"""
        allowed = source_id in self._allowed_ids
        if not allowed:
            log.tag("白名單").warning(f"拒絕非白名單來源：{source_id}")
        return allowed

    def filter_sources(self, source_ids: list[int]) -> list[int]:
        """過濾出白名單中的來源"""
        allowed = [sid for sid in source_ids if sid in self._allowed_ids]
        rejected = len(source_ids) - len(allowed)
        if rejected > 0:
            log.tag("白名單").info(f"白名單過濾：{len(allowed)} 允許, {rejected} 拒絕")
        return allowed


class CredentialChecker:
    """API 憑證安全檢查器"""

    @staticmethod
    def check_env_security() -> list[str]:
        """檢查環境變數安全性，回傳警告列表"""
        warnings = []

        # 檢查 .env 檔案權限
        env_path = Config.BASE_DIR / ".env"
        if env_path.exists():
            mode = oct(env_path.stat().st_mode)[-3:]
            if mode != "600" and mode != "400":
                warnings.append(
                    f".env 檔案權限過寬（{mode}），建議設為 600：chmod 600 .env"
                )

        # 檢查敏感值是否為預設
        if Config.API_HASH and Config.API_HASH == "your_api_hash_here":
            warnings.append("TELEGRAM_API_HASH 仍為預設值，請填入正確值")
        if Config.BOT_TOKEN and Config.BOT_TOKEN == "your_bot_token_here":
            warnings.append("TELEGRAM_BOT_TOKEN 仍為預設值，請填入正確值")

        # 檢查 session 目錄權限
        session_dir = Config.SESSION_DIR
        if session_dir.exists():
            mode = oct(session_dir.stat().st_mode)[-3:]
            if int(mode) > 700:
                warnings.append(
                    f"session/ 目錄權限過寬（{mode}），建議設為 700：chmod 700 session/"
                )

        if warnings:
            for w in warnings:
                log.tag("安全檢查").warning(w)
        else:
            log.tag("安全檢查").info("憑證安全檢查通過 ✅")

        return warnings


class DataCleaner:
    """資料清理器 — 定期清理過期資料"""

    def __init__(self, db):
        self._db = db
        retention = Config.get_data_retention()
        self._max_days = retention.get("max_days", 90)
        log.tag("初始化").info(f"資料清理器初始化：保留 {self._max_days} 天")

    def cleanup(self) -> int:
        """執行資料清理"""
        cutoff = datetime.utcnow() - timedelta(days=self._max_days)
        cutoff_str = cutoff.strftime("%Y-%m-%d %H:%M:%S")

        count = self._db.cleanup_old_messages(cutoff_str)
        log.tag("清理").info(
            f"資料清理完成：移除 {count} 筆過期訊息（早於 {self._max_days} 天）"
        )
        return count
