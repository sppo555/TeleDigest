"""配置管理模組 — 載入環境變數與 YAML 設定檔"""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# 專案根目錄
BASE_DIR = Path(__file__).resolve().parent.parent

# 載入 .env
load_dotenv(BASE_DIR / ".env")


class Config:
    """集中管理所有配置"""

    # === Telegram Client API ===
    API_ID: int = int(os.getenv("TELEGRAM_API_ID", "0"))
    API_HASH: str = os.getenv("TELEGRAM_API_HASH", "")
    PHONE: str = os.getenv("TELEGRAM_PHONE", "")

    # === Telegram Bot API ===
    BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    REPORT_CHANNEL_ID: int = int(os.getenv("REPORT_CHANNEL_ID", "0"))
    REPORT_THREAD_ID: int | None = (
        int(os.getenv("REPORT_THREAD_ID")) if os.getenv("REPORT_THREAD_ID") else None
    )

    # === 監控設定 ===
    MONITOR_USERNAME: str = os.getenv("MONITOR_USERNAME", "")
    TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Taipei")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # === 路徑 ===
    DATA_DIR: Path = BASE_DIR / "data"
    LOG_DIR: Path = BASE_DIR / "logs"
    SESSION_DIR: Path = BASE_DIR / "session"
    DB_PATH: Path = DATA_DIR / "teledigest.db"
    CONFIG_YAML: Path = BASE_DIR / "config.yaml"

    # === YAML 設定 ===
    _yaml_config: dict | None = None

    @classmethod
    def ensure_dirs(cls) -> None:
        """確保所有必要目錄存在"""
        for d in (cls.DATA_DIR, cls.LOG_DIR, cls.SESSION_DIR):
            d.mkdir(parents=True, exist_ok=True)

    @classmethod
    def load_yaml(cls) -> dict[str, Any]:
        """載入 config.yaml"""
        if cls._yaml_config is None:
            if cls.CONFIG_YAML.exists():
                with open(cls.CONFIG_YAML, "r", encoding="utf-8") as f:
                    cls._yaml_config = yaml.safe_load(f) or {}
            else:
                cls._yaml_config = {}
        return cls._yaml_config

    @classmethod
    def get_tag_keywords(cls) -> list[str]:
        """取得 tag 關鍵字列表"""
        cfg = cls.load_yaml()
        return cfg.get("tag_keywords", [])

    @classmethod
    def get_whitelist(cls) -> list[dict]:
        """取得白名單來源列表"""
        cfg = cls.load_yaml()
        return cfg.get("whitelist", []) or []

    @classmethod
    def get_noise_filter(cls) -> dict:
        """取得雜訊過濾設定"""
        cfg = cls.load_yaml()
        return cfg.get("noise_filter", {
            "min_message_length": 5,
            "filter_emoji_only": True,
            "filter_system_messages": True,
        })

    @classmethod
    def get_data_retention(cls) -> dict:
        """取得資料保留設定"""
        cfg = cls.load_yaml()
        return cfg.get("data_retention", {
            "max_days": 90,
            "cleanup_interval_hours": 24,
        })

    @classmethod
    def validate(cls) -> list[str]:
        """驗證必要設定是否已填寫，回傳缺少項目列表"""
        missing = []
        if not cls.API_ID:
            missing.append("TELEGRAM_API_ID")
        if not cls.API_HASH:
            missing.append("TELEGRAM_API_HASH")
        if not cls.PHONE:
            missing.append("TELEGRAM_PHONE")
        if not cls.BOT_TOKEN:
            missing.append("TELEGRAM_BOT_TOKEN")
        if not cls.REPORT_CHANNEL_ID:
            missing.append("REPORT_CHANNEL_ID")
        if not cls.MONITOR_USERNAME:
            missing.append("MONITOR_USERNAME")
        return missing
