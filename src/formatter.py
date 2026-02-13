"""訊息格式化模組 — 遵循需求文件 §9 輸出格式

職責：
- 按來源分組訊息
- 時間排序
- 產生統計摘要
- 輸出 Telegram 可讀格式
"""

from collections import defaultdict
from datetime import datetime
from typing import Any

from src.logger import create_logger

log = create_logger("Formatter.MessageGrouper")

# 來源類型 emoji 對照
SOURCE_EMOJI = {
    "channel": "📢",
    "group": "👥",
    "user": "💬",
    "unknown": "❓",
}

SOURCE_LABEL = {
    "channel": "頻道",
    "group": "群組",
    "user": "私訊",
    "unknown": "未知",
}

SEPARATOR = "━" * 27


class MessageFormatter:
    """訊息格式化器 — 按來源分組的清單式輸出"""

    def format_report(
        self,
        messages_by_source: dict[str, list[dict[str, Any]]],
        window_start: datetime,
        window_end: datetime,
        whitelist_stats: dict[str, int] | None = None,
    ) -> str:
        """產生完整的監控報告

        Args:
            messages_by_source: {source_key: [messages]} 按來源分組的訊息
            window_start: 時間窗開始
            window_end: 時間窗結束
            whitelist_stats: 白名單統計 {type: count}

        Returns:
            格式化的報告文字
        """
        # 計算時間窗描述
        delta_hours = (window_end - window_start).total_seconds() / 3600
        window_desc = f"最近{int(delta_hours)}小時"
        time_str = window_end.strftime("%Y-%m-%d %H:%M")

        # 無訊息報告
        if not messages_by_source:
            return self._format_empty_report(
                time_str, window_desc, whitelist_stats
            )

        # 有訊息報告
        return self._format_full_report(
            messages_by_source, time_str, window_desc
        )

    def _format_full_report(
        self,
        messages_by_source: dict[str, list[dict[str, Any]]],
        time_str: str,
        window_desc: str,
    ) -> str:
        """產生有訊息的完整報告"""
        lines = [
            "📊 訊息監控報告",
            f"⏰ 統計時間：{time_str} ({window_desc})",
            "",
        ]

        # 統計
        type_counts: dict[str, int] = defaultdict(int)
        total_messages = 0

        # 按來源類型排序：channel → group → user
        sorted_sources = sorted(
            messages_by_source.items(),
            key=lambda x: self._source_sort_key(x[0]),
        )

        for source_key, messages in sorted_sources:
            # 解析 source_key (format: "type:id")
            parts = source_key.split(":", 1)
            source_type = parts[0] if len(parts) > 1 else "unknown"
            source_name = messages[0].get("source_name", "未知來源") if messages else "未知來源"

            emoji = SOURCE_EMOJI.get(source_type, "❓")
            label = SOURCE_LABEL.get(source_type, "未知")
            type_counts[source_type] += 1
            total_messages += len(messages)

            lines.append(SEPARATOR)
            lines.append(f"{emoji} 【{label}：{source_name}】")

            # 按時間排序訊息
            sorted_msgs = sorted(messages, key=lambda m: m.get("timestamp", ""))

            for msg in sorted_msgs:
                ts = self._format_time(msg.get("timestamp", ""))
                sender = msg.get("sender_name", "未知")
                content = self._truncate_content(msg.get("content", ""))
                tag_type = msg.get("tag_type", "")
                tag_label = self._tag_type_label(tag_type)
                lines.append(f"🕐 [{ts}] @{sender}{tag_label}")
                lines.append(content)
                lines.append("")

        # 統計摘要
        lines.append(SEPARATOR)
        lines.append("📊 統計摘要：")

        for stype in ("group", "channel", "user"):
            if stype in type_counts:
                emoji = SOURCE_EMOJI[stype]
                label = SOURCE_LABEL[stype]
                lines.append(f"- {emoji} {label}：{type_counts[stype]} 個")

        lines.append(f"- 📝 總訊息數：{total_messages} 則")

        report = "\n".join(lines)
        log.tag("格式化").info(
            f"報告產生完成：{len(messages_by_source)} 個來源, {total_messages} 則訊息"
        )
        return report

    def _format_empty_report(
        self,
        time_str: str,
        window_desc: str,
        whitelist_stats: dict[str, int] | None = None,
    ) -> str:
        """產生無訊息的報告"""
        lines = [
            "📊 訊息監控報告",
            f"⏰ 統計時間：{time_str} ({window_desc})",
            "",
            f"✨ {window_desc}內無新訊息",
            "",
        ]

        if whitelist_stats:
            lines.append("📍 監控中的來源：")
            for stype in ("group", "channel", "user"):
                count = whitelist_stats.get(stype, 0)
                if count > 0:
                    emoji = SOURCE_EMOJI.get(stype, "")
                    label = SOURCE_LABEL.get(stype, "")
                    lines.append(f"- {count} 個{label}")
            lines.append("- 運作正常 ✅")

        report = "\n".join(lines)
        log.tag("格式化").info("空報告產生完成（時間窗內無 tag 訊息）")
        return report

    @staticmethod
    def _format_time(timestamp_str: str) -> str:
        """格式化時間戳為 HH:MM"""
        try:
            if "T" in timestamp_str:
                dt = datetime.fromisoformat(timestamp_str)
            else:
                dt = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
            return dt.strftime("%H:%M")
        except (ValueError, TypeError):
            return "??:??"

    @staticmethod
    def _truncate_content(content: str, max_length: int = 500) -> str:
        """截斷過長訊息"""
        if len(content) <= max_length:
            return content
        return content[:max_length] + "..."

    @staticmethod
    def _tag_type_label(tag_type: str | None) -> str:
        """tag 類型標籤"""
        labels = {
            "mention": " 📌",
            "keyword": " 🔔",
            "reply": " ↩️",
        }
        return labels.get(tag_type or "", "")

    @staticmethod
    def _source_sort_key(source_key: str) -> tuple[int, str]:
        """來源排序鍵：channel=0, group=1, user=2"""
        order = {"channel": 0, "group": 1, "user": 2}
        parts = source_key.split(":", 1)
        stype = parts[0] if len(parts) > 1 else "unknown"
        return (order.get(stype, 9), source_key)
