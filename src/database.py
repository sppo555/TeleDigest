"""SQLite 資料庫模組 — 遵循需求文件 §12 資料庫設計

提供非同步資料庫操作，包含：
- messages: 原始訊息表
- whitelist_sources: 白名單表
- batch_runs: 批次執行記錄
"""

import asyncio
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import Config
from src.logger import create_logger

log = create_logger("Database.Repository")

# DDL 語句
SCHEMA_SQL = """
-- 原始訊息表
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id BIGINT NOT NULL,
    source_type TEXT NOT NULL,
    source_id BIGINT NOT NULL,
    source_name TEXT,
    content TEXT NOT NULL,
    sender_id BIGINT,
    sender_name TEXT,
    timestamp DATETIME NOT NULL,
    has_tag BOOLEAN DEFAULT 0,
    tag_type TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
CREATE INDEX IF NOT EXISTS idx_messages_source ON messages(source_type, source_id);
CREATE INDEX IF NOT EXISTS idx_messages_has_tag ON messages(has_tag);
CREATE UNIQUE INDEX IF NOT EXISTS idx_messages_unique ON messages(message_id, source_id);

-- 白名單表
CREATE TABLE IF NOT EXISTS whitelist_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,
    source_id BIGINT NOT NULL,
    source_name TEXT,
    is_active BOOLEAN DEFAULT 1,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_type, source_id)
);

-- 批次執行記錄
CREATE TABLE IF NOT EXISTS batch_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_time DATETIME NOT NULL,
    end_time DATETIME,
    time_window_start DATETIME NOT NULL,
    time_window_end DATETIME NOT NULL,
    messages_fetched INTEGER DEFAULT 0,
    sources_with_tags INTEGER DEFAULT 0,
    status TEXT DEFAULT 'running',
    error_message TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


class Database:
    """SQLite 資料庫管理器"""

    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or Config.DB_PATH
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> None:
        """建立資料庫連線"""
        Config.ensure_dirs()
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        log.tag("連線").info(f"已連線至資料庫：{self.db_path}")

    def close(self) -> None:
        """關閉連線"""
        if self._conn:
            self._conn.close()
            self._conn = None
            log.tag("連線").info("資料庫連線已關閉")

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self.connect()
        return self._conn

    def init_schema(self) -> None:
        """初始化資料庫結構"""
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()
        log.tag("初始化").info("資料庫結構初始化完成")

    # ─── Messages ───────────────────────────────────────

    def insert_message(self, **kwargs) -> int | None:
        """插入訊息（忽略重複）"""
        sql = """
        INSERT OR IGNORE INTO messages
            (message_id, source_type, source_id, source_name,
             content, sender_id, sender_name, timestamp, has_tag, tag_type)
        VALUES
            (:message_id, :source_type, :source_id, :source_name,
             :content, :sender_id, :sender_name, :timestamp, :has_tag, :tag_type)
        """
        cursor = self.conn.execute(sql, kwargs)
        self.conn.commit()
        if cursor.lastrowid and cursor.rowcount > 0:
            log.tag("儲存").info(
                f"已儲存訊息：ID={kwargs.get('message_id')}, "
                f"來源={kwargs.get('source_name')}"
            )
            return cursor.lastrowid
        return None

    def get_messages_in_window(
        self, window_start: str, window_end: str, tagged_only: bool = True
    ) -> list[dict]:
        """取得時間窗內的訊息"""
        sql = """
        SELECT * FROM messages
        WHERE timestamp >= ? AND timestamp < ?
        """
        params: list[Any] = [window_start, window_end]
        if tagged_only:
            sql += " AND has_tag = 1"
        sql += " ORDER BY source_type, source_id, timestamp"
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_messages_by_source(
        self, source_id: int, limit: int = 100, offset: int = 0
    ) -> list[dict]:
        """按來源取得訊息"""
        sql = """
        SELECT * FROM messages
        WHERE source_id = ?
        ORDER BY timestamp DESC
        LIMIT ? OFFSET ?
        """
        rows = self.conn.execute(sql, (source_id, limit, offset)).fetchall()
        return [dict(r) for r in rows]

    def get_messages_by_sender(self, sender_name: str, limit: int = 100) -> list[dict]:
        """按發送者取得訊息"""
        sql = """
        SELECT * FROM messages
        WHERE sender_name LIKE ?
        ORDER BY timestamp DESC
        LIMIT ?
        """
        rows = self.conn.execute(sql, (f"%{sender_name}%", limit)).fetchall()
        return [dict(r) for r in rows]

    def get_messages_by_time_range(
        self, start: str, end: str, source_id: int | None = None
    ) -> list[dict]:
        """按時間範圍取得訊息"""
        sql = "SELECT * FROM messages WHERE timestamp >= ? AND timestamp < ?"
        params: list[Any] = [start, end]
        if source_id is not None:
            sql += " AND source_id = ?"
            params.append(source_id)
        sql += " ORDER BY timestamp"
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def cleanup_old_messages(self, before_date: str) -> int:
        """清理過期訊息"""
        sql = "DELETE FROM messages WHERE timestamp < ?"
        cursor = self.conn.execute(sql, (before_date,))
        self.conn.commit()
        count = cursor.rowcount
        if count > 0:
            log.tag("清理").info(f"已清理 {count} 筆過期訊息（早於 {before_date}）")
        return count

    # ─── Whitelist ──────────────────────────────────────

    def add_whitelist(
        self, source_type: str, source_id: int, source_name: str = "",
        notes: str = ""
    ) -> bool:
        """新增白名單來源"""
        sql = """
        INSERT OR IGNORE INTO whitelist_sources
            (source_type, source_id, source_name, notes)
        VALUES (?, ?, ?, ?)
        """
        cursor = self.conn.execute(sql, (source_type, source_id, source_name, notes))
        self.conn.commit()
        added = cursor.rowcount > 0
        if added:
            log.tag("白名單").info(f"已新增白名單：{source_name} ({source_type}:{source_id})")
        return added

    def remove_whitelist(self, source_type: str, source_id: int) -> bool:
        """移除白名單來源"""
        sql = "DELETE FROM whitelist_sources WHERE source_type = ? AND source_id = ?"
        cursor = self.conn.execute(sql, (source_type, source_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_whitelist(self, active_only: bool = True) -> list[dict]:
        """取得白名單列表"""
        sql = "SELECT * FROM whitelist_sources"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY source_type, source_name"
        rows = self.conn.execute(sql).fetchall()
        return [dict(r) for r in rows]

    def is_whitelisted(self, source_id: int) -> bool:
        """檢查來源是否在白名單中"""
        sql = """
        SELECT 1 FROM whitelist_sources
        WHERE source_id = ? AND is_active = 1
        LIMIT 1
        """
        row = self.conn.execute(sql, (source_id,)).fetchone()
        return row is not None

    def sync_whitelist_from_yaml(self, yaml_list: list[dict]) -> None:
        """從 YAML 設定同步白名單到資料庫"""
        for item in yaml_list:
            self.add_whitelist(
                source_type=item.get("source_type", ""),
                source_id=item.get("source_id", 0),
                source_name=item.get("source_name", ""),
                notes=item.get("notes", ""),
            )
        log.tag("同步").info(f"已從 config.yaml 同步 {len(yaml_list)} 筆白名單")

    # ─── Batch Runs ─────────────────────────────────────

    def start_batch_run(self, window_start: str, window_end: str) -> int:
        """記錄批次開始"""
        sql = """
        INSERT INTO batch_runs (start_time, time_window_start, time_window_end, status)
        VALUES (datetime('now'), ?, ?, 'running')
        """
        cursor = self.conn.execute(sql, (window_start, window_end))
        self.conn.commit()
        batch_id = cursor.lastrowid
        log.tag("批次").info(f"批次 #{batch_id} 開始：{window_start} ~ {window_end}")
        return batch_id

    def complete_batch_run(
        self, batch_id: int, messages_fetched: int, sources_with_tags: int
    ) -> None:
        """記錄批次完成"""
        sql = """
        UPDATE batch_runs
        SET end_time = datetime('now'),
            messages_fetched = ?,
            sources_with_tags = ?,
            status = 'completed'
        WHERE id = ?
        """
        self.conn.execute(sql, (messages_fetched, sources_with_tags, batch_id))
        self.conn.commit()
        log.tag("批次").info(
            f"批次 #{batch_id} 完成：{messages_fetched} 訊息, {sources_with_tags} 來源有 tag"
        )

    def fail_batch_run(self, batch_id: int, error_message: str) -> None:
        """記錄批次失敗"""
        sql = """
        UPDATE batch_runs
        SET end_time = datetime('now'),
            status = 'failed',
            error_message = ?
        WHERE id = ?
        """
        self.conn.execute(sql, (error_message, batch_id))
        self.conn.commit()
        log.tag("批次").error(f"批次 #{batch_id} 失敗：{error_message}")

    def get_recent_batch_runs(self, limit: int = 10) -> list[dict]:
        """取得最近的批次記錄"""
        sql = "SELECT * FROM batch_runs ORDER BY id DESC LIMIT ?"
        rows = self.conn.execute(sql, (limit,)).fetchall()
        return [dict(r) for r in rows]
