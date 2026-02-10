#!/usr/bin/env python3
"""歷史訊息查詢工具 — 遵循需求文件 §9.4 歷史查詢支援

功能：
- 按來源查詢歷史訊息
- 按時間範圍查詢
- 按發送者查詢

使用方式：
    python -m tools.query_history --source -1001234567890
    python -m tools.query_history --sender "張三"
    python -m tools.query_history --from "2025-02-01" --to "2025-02-08"
    python -m tools.query_history --source -1001234567890 --from "2025-02-07" --to "2025-02-08"
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import Config
from src.database import Database

# 類型標籤
TYPE_EMOJI = {"channel": "📢", "group": "👥", "user": "💬"}


def print_messages(messages: list[dict], title: str) -> None:
    """格式化印出訊息列表"""
    print(f"\n{'=' * 70}")
    print(f"📋 {title}")
    print(f"{'=' * 70}")

    if not messages:
        print("\n  ✨ 查無符合條件的訊息\n")
        return

    current_source = None
    for msg in messages:
        source_key = f"{msg['source_type']}:{msg['source_id']}"
        if source_key != current_source:
            current_source = source_key
            emoji = TYPE_EMOJI.get(msg["source_type"], "❓")
            print(f"\n{'─' * 70}")
            print(f"  {emoji} {msg.get('source_name', '未知來源')} ({msg['source_id']})")
            print(f"{'─' * 70}")

        ts = msg.get("timestamp", "")[:16]
        sender = msg.get("sender_name", "未知")
        content = msg.get("content", "")
        if len(content) > 100:
            content = content[:100] + "..."
        tag_mark = " 🏷️" if msg.get("has_tag") else ""

        print(f"  [{ts}] @{sender}{tag_mark}")
        print(f"    {content}")
        print()

    print(f"{'=' * 70}")
    print(f"📊 共 {len(messages)} 則訊息")
    print(f"{'=' * 70}\n")


def main():
    parser = argparse.ArgumentParser(
        description="查詢 TeleDigest 歷史訊息"
    )
    parser.add_argument(
        "--source", type=int, default=None,
        help="來源 ID（頻道/群組/私訊）",
    )
    parser.add_argument(
        "--sender", type=str, default=None,
        help="發送者名稱（模糊搜尋）",
    )
    parser.add_argument(
        "--from", dest="from_date", type=str, default=None,
        help="起始日期（YYYY-MM-DD）",
    )
    parser.add_argument(
        "--to", dest="to_date", type=str, default=None,
        help="結束日期（YYYY-MM-DD）",
    )
    parser.add_argument(
        "--limit", type=int, default=50,
        help="最大筆數（預設 50）",
    )
    parser.add_argument(
        "--tagged-only", action="store_true",
        help="只顯示有 tag 的訊息",
    )
    args = parser.parse_args()

    # 至少要有一個查詢條件
    if not any([args.source, args.sender, args.from_date]):
        parser.print_help()
        print("\n❌ 請至少指定一個查詢條件（--source / --sender / --from）")
        sys.exit(1)

    db = Database()
    db.connect()

    try:
        if args.sender:
            title = f"發送者搜尋：{args.sender}"
            messages = db.get_messages_by_sender(args.sender, limit=args.limit)

        elif args.from_date:
            from_dt = args.from_date + " 00:00:00"
            to_dt = (args.to_date or args.from_date) + " 23:59:59"
            title = f"時間範圍：{args.from_date} ~ {args.to_date or args.from_date}"
            messages = db.get_messages_by_time_range(
                from_dt, to_dt, source_id=args.source
            )

        elif args.source:
            title = f"來源 ID：{args.source}"
            messages = db.get_messages_by_source(
                args.source, limit=args.limit
            )

        else:
            messages = []
            title = "查詢結果"

        if args.tagged_only:
            messages = [m for m in messages if m.get("has_tag")]
            title += "（僅含 tag）"

        print_messages(messages, title)

    finally:
        db.close()


if __name__ == "__main__":
    main()
