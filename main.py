#!/usr/bin/env python3
"""TeleDigest — Telegram 唯讀型訊息監控助手

入口點：初始化系統並啟動排程
"""

import sys

from src import __version__
from src.config import Config
from src.database import Database
from src.logger import create_logger

log = create_logger("Main")


def init() -> Database:
    """系統初始化"""
    log.tag("啟動").info(f"TeleDigest v{__version__} 啟動中...")

    # 確保目錄存在
    Config.ensure_dirs()

    # 驗證設定
    missing = Config.validate()
    if missing:
        log.tag("設定").error(f"缺少必要設定：{', '.join(missing)}")
        log.tag("設定").error("請複製 .env.example 為 .env 並填入正確設定")
        sys.exit(1)

    # 初始化資料庫
    db = Database()
    db.connect()
    db.init_schema()

    # 同步白名單
    yaml_whitelist = Config.get_whitelist()
    if yaml_whitelist:
        db.sync_whitelist_from_yaml(yaml_whitelist)
        log.tag("白名單").info(f"已載入 {len(yaml_whitelist)} 筆白名單來源")
    else:
        log.tag("白名單").warning("config.yaml 中無白名單設定，請先執行頻道列表工具")

    log.tag("啟動").info("系統初始化完成")
    return db


def main() -> None:
    """主程式"""
    db = init()

    try:
        # v0.6.0 後會啟動排程器
        log.tag("排程").info("排程系統尚未實作（v0.6.0），目前僅完成初始化")
        log.tag("啟動").info("TeleDigest 系統就緒")
    except KeyboardInterrupt:
        log.tag("關閉").info("收到中斷信號，正在關閉...")
    finally:
        db.close()
        log.tag("關閉").info("TeleDigest 已停止")


if __name__ == "__main__":
    main()
