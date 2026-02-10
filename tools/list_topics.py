#!/usr/bin/env python3
"""列出 Forum Group 的所有 Topic（主題）

使用方式：
    python -m tools.list_topics -1001234567890
    python -m tools.list_topics --all
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from telethon.tl.functions.channels import GetForumTopicsRequest

from src.config import Config
from src.logger import create_logger
from src.userbot import UserBot

log = create_logger("Tools.ListTopics")


async def list_topics_for_group(bot: UserBot, group_id: int, group_name: str = "") -> list[dict]:
    """列出指定 forum group 的所有 topic"""
    try:
        entity = await bot.client.get_entity(group_id)

        if not getattr(entity, "forum", False):
            print(f"  ⚠️  {group_name or group_id} 不是 Forum 群組，跳過")
            return []

        result = await bot.client(GetForumTopicsRequest(
            channel=entity,
            offset_date=0,
            offset_id=0,
            offset_topic=0,
            limit=100,
        ))

        topics = []
        for topic in result.topics:
            topics.append({
                "id": topic.id,
                "title": topic.title,
                "icon_emoji": getattr(topic, "icon_emoji_id", None) or "",
            })

        return topics

    except Exception as e:
        print(f"  ❌ 取得 {group_name or group_id} 的 Topic 失敗：{e}")
        return []


async def run(group_id: int | None = None, show_all: bool = False) -> None:
    """主流程"""
    if not Config.API_ID or not Config.API_HASH:
        print("❌ 請先在 .env 中設定 TELEGRAM_API_ID 和 TELEGRAM_API_HASH")
        sys.exit(1)

    bot = UserBot()

    try:
        await bot.connect()

        if show_all:
            # 列出所有白名單中的 forum group
            whitelist = Config.get_whitelist()
            forum_groups = [
                w for w in whitelist
                if w.get("is_forum") or w.get("source_type") == "group"
            ]

            if not forum_groups:
                print("❌ 白名單中沒有群組")
                return

            # 先掃描哪些是 forum
            for group in forum_groups:
                gid = group["source_id"]
                gname = group.get("source_name", str(gid))
                topics = await list_topics_for_group(bot, gid, gname)
                if topics:
                    print_topics(gid, gname, topics)

        elif group_id:
            topics = await list_topics_for_group(bot, group_id)
            if topics:
                print_topics(group_id, str(group_id), topics)
            else:
                print(f"  查無 Topic 或此群組不是 Forum 群組")

        else:
            print("❌ 請指定群組 ID 或使用 --all")

    finally:
        await bot.disconnect()


def print_topics(group_id: int, group_name: str, topics: list[dict]) -> None:
    """格式化印出 topic 列表"""
    print(f"\n{'=' * 60}")
    print(f"📋 {group_name} ({group_id}) — Forum Topics")
    print(f"{'=' * 60}")
    print(f"  {'Topic ID':<12} {'名稱':<40}")
    print(f"  {'─'*10} {'─'*38}")

    for t in topics:
        print(f"  {t['id']:<12} {t['title']:<40}")

    print(f"\n  共 {len(topics)} 個 Topic")
    print(f"{'=' * 60}")
    print(f"\n💡 在 .env 中設定 REPORT_THREAD_ID=<Topic ID> 即可發送到指定 Topic\n")


def main():
    parser = argparse.ArgumentParser(
        description="列出 Forum Group 的所有 Topic ID"
    )
    parser.add_argument(
        "group_id", nargs="?", type=int, default=None,
        help="群組 ID（如 -1001234567890）",
    )
    parser.add_argument(
        "--all", action="store_true",
        help="列出白名單中所有 forum 群組的 Topic",
    )
    args = parser.parse_args()

    asyncio.run(run(group_id=args.group_id, show_all=args.all))


if __name__ == "__main__":
    main()
