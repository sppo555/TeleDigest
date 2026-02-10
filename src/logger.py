"""統一日誌模組 — 遵循需求文件 §11 日誌格式規範

格式：[時間] [等級] [模組名稱] [功能] - 訊息內容
"""

import logging
import sys
from pathlib import Path

from src.config import Config


class TeleDigestFormatter(logging.Formatter):
    """自訂日誌格式化器"""

    def format(self, record: logging.LogRecord) -> str:
        # 從 extra 取得模組與功能標籤
        module_name = getattr(record, "module_name", record.name)
        function_tag = getattr(record, "function_tag", "")

        timestamp = self.formatTime(record, "%Y-%m-%d %H:%M:%S")
        level = record.levelname

        if function_tag:
            prefix = f"[{timestamp}] [{level}] [{module_name}] [{function_tag}]"
        else:
            prefix = f"[{timestamp}] [{level}] [{module_name}]"

        message = record.getMessage()
        formatted = f"{prefix} - {message}"

        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            formatted += f"\n{record.exc_text}"

        return formatted


def get_logger(module_name: str) -> logging.Logger:
    """取得指定模組的 logger

    Args:
        module_name: 模組名稱，例如 "UserBot.MessageFetcher"

    Returns:
        已配置的 Logger 實例
    """
    logger = logging.getLogger(f"teledigest.{module_name}")

    if not logger.handlers:
        logger.setLevel(getattr(logging, Config.LOG_LEVEL, logging.INFO))

        formatter = TeleDigestFormatter()

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # File handler
        Config.ensure_dirs()
        log_file = Config.LOG_DIR / "teledigest.log"
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        logger.propagate = False

    return logger


class LogAdapter(logging.LoggerAdapter):
    """日誌適配器 — 自動附加 module_name 和 function_tag"""

    def __init__(self, logger: logging.Logger, module_name: str):
        super().__init__(logger, {"module_name": module_name, "function_tag": ""})
        self._module_name = module_name

    def tag(self, function_tag: str) -> "LogAdapter":
        """設定功能標籤並回傳自身（鏈式呼叫）"""
        self.extra["function_tag"] = function_tag
        return self

    def process(self, msg, kwargs):
        kwargs.setdefault("extra", {})
        kwargs["extra"]["module_name"] = self._module_name
        kwargs["extra"]["function_tag"] = self.extra.get("function_tag", "")
        # 用完就重置
        self.extra["function_tag"] = ""
        return msg, kwargs


def create_logger(module_name: str) -> LogAdapter:
    """建立帶有模組標籤的日誌適配器

    Usage:
        log = create_logger("UserBot.MessageFetcher")
        log.tag("抓取訊息").info("開始抓取時間窗：09:00-10:00")
        log.info("一般訊息不帶功能標籤")
    """
    logger = get_logger(module_name)
    return LogAdapter(logger, module_name)
