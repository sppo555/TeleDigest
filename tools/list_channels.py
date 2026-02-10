#!/usr/bin/env python3
"""頻道列表工具 — 一次拉取個人帳號中所有對話

功能：
- 連線到你的 Telegram 帳號
- 列出所有頻道、群組、私訊的 ID 與名稱
- 輸出為表格格式方便查看
- 可選擇匯出為 CSV 或直接寫入 config.yaml 白名單

使用方式：
    python -m tools.list_channels
    python -m tools.list_channels --export csv
    python -m tools.list_channels --export yaml
"""

import argparse
import asyncio
import csv
import sys
from pathlib import Path

# 確保可以 import src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import Config
from src.logger import create_logger
from src.userbot import UserBot

log = create_logger("Tools.ListChannels")

# 類型顯示對照
TYPE_LABELS = {
    "channel": "📢 頻道",
    "group": "👥 群組",
    "user": "💬 私訊",
    "unknown": "❓ 未知",
}

TYPE_SORT_ORDER = {"channel": 0, "group": 1, "user": 2, "unknown": 3}


def print_table(dialogs: list[dict]) -> None:
    """以表格格式印出對話列表"""
    # 按類型排序
    dialogs.sort(key=lambda d: (TYPE_SORT_ORDER.get(d["type"], 9), d["name"]))

    print("\n" + "=" * 90)
    print("📋 Telegram 對話列表")
    print("=" * 90)

    current_type = None
    for d in dialogs:
        if d["type"] != current_type:
            current_type = d["type"]
            label = TYPE_LABELS.get(current_type, current_type)
            print(f"\n{'─' * 90}")
            print(f"  {label}")
            print(f"{'─' * 90}")
            print(f"  {'ID':<20} {'名稱':<30} {'Username':<20} {'成員數':<10}")
            print(f"  {'─'*18} {'─'*28} {'─'*18} {'─'*8}")

        username = f"@{d['username']}" if d["username"] else "-"
        members = str(d["members_count"]) if d["members_count"] else "-"
        name = d["name"][:28] if len(d["name"]) > 28 else d["name"]
        forum_tag = " [Topic]" if d.get("is_forum") else ""

        print(f"  {d['id']:<20} {name}{forum_tag:<30} {username:<20} {members:<10}")

    # 統計
    channels = [d for d in dialogs if d["type"] == "channel"]
    groups = [d for d in dialogs if d["type"] == "group"]
    users = [d for d in dialogs if d["type"] == "user"]

    print(f"\n{'=' * 90}")
    print(f"📊 統計：{len(channels)} 頻道 | {len(groups)} 群組 | {len(users)} 私訊 | 共 {len(dialogs)} 個")
    print(f"{'=' * 90}\n")


def export_csv(dialogs: list[dict], output_path: Path) -> None:
    """匯出為 CSV"""
    dialogs.sort(key=lambda d: (TYPE_SORT_ORDER.get(d["type"], 9), d["name"]))

    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "id", "name", "username", "members_count"])
        writer.writeheader()
        for d in dialogs:
            writer.writerow({
                "type": d["type"],
                "id": d["id"],
                "name": d["name"],
                "username": d["username"] or "",
                "members_count": d["members_count"] or "",
            })

    print(f"✅ 已匯出 CSV：{output_path}")


def export_yaml_whitelist(dialogs: list[dict], output_path: Path) -> None:
    """匯出為 config.yaml 白名單格式"""
    dialogs.sort(key=lambda d: (TYPE_SORT_ORDER.get(d["type"], 9), d["name"]))

    lines = [
        "# TeleDigest 白名單（由 list_channels 工具自動產生）",
        "# 請移除不需要監控的來源，保留需要的即可",
        "",
        "whitelist:",
    ]

    for d in dialogs:
        lines.append(f"  - source_type: {d['type']}")
        lines.append(f"    source_id: {d['id']}")
        lines.append(f"    source_name: \"{d['name']}\"")
        username_note = f"@{d['username']}" if d["username"] else "無 username"
        lines.append(f"    notes: \"{username_note}\"")
        lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"✅ 已匯出白名單 YAML：{output_path}")
    print("   請將需要的項目複製到 config.yaml 的 whitelist 區段")


async def run(export_mode: str | None = None) -> None:
    """主流程"""
    # 驗證設定
    if not Config.API_ID or not Config.API_HASH:
        print("❌ 請先在 .env 中設定 TELEGRAM_API_ID 和 TELEGRAM_API_HASH")
        print("   參考 .env.example 或 README 中的取得方式說明")
        sys.exit(1)

    bot = UserBot()

    try:
        await bot.connect()
        dialogs = await bot.list_all_dialogs()

        # 印出表格
        print_table(dialogs)

        # 匯出
        if export_mode == "csv":
            Config.ensure_dirs()
            output = Config.DATA_DIR / "channels_list.csv"
            export_csv(dialogs, output)

        elif export_mode == "yaml":
            Config.ensure_dirs()
            output = Config.DATA_DIR / "whitelist_generated.yaml"
            export_yaml_whitelist(dialogs, output)

    finally:
        await bot.disconnect()


def main():
    parser = argparse.ArgumentParser(
        description="列出 Telegram 帳號中所有頻道、群組、私訊的 ID 與名稱"
    )
    parser.add_argument(
        "--export",
        choices=["csv", "yaml"],
        default=None,
        help="匯出格式：csv（表格）或 yaml（白名單設定檔）",
    )
    args = parser.parse_args()

    asyncio.run(run(export_mode=args.export))


if __name__ == "__main__":
    main()
