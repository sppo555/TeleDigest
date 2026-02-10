"""訊息格式化模組測試"""

import unittest
from datetime import datetime

from src.formatter import MessageFormatter


class TestMessageFormatter(unittest.TestCase):
    """MessageFormatter 測試"""

    def setUp(self):
        self.fmt = MessageFormatter()

    def test_format_full_report(self):
        """測試完整報告產生"""
        messages_by_source = {
            "group:-100123": [
                {
                    "source_name": "Backend 開發討論",
                    "sender_name": "張三",
                    "content": "生產環境 API 響應時間異常",
                    "timestamp": "2025-02-08T09:30:00+08:00",
                    "has_tag": True,
                },
            ],
            "channel:-100456": [
                {
                    "source_name": "系統通知",
                    "sender_name": "趙六",
                    "content": "SSL 證書將在 3 天後到期",
                    "timestamp": "2025-02-08T09:45:00+08:00",
                    "has_tag": True,
                },
            ],
        }
        report = self.fmt.format_report(
            messages_by_source,
            datetime(2025, 2, 8, 9, 0),
            datetime(2025, 2, 8, 10, 0),
        )
        self.assertIn("訊息監控報告", report)
        self.assertIn("Backend 開發討論", report)
        self.assertIn("系統通知", report)
        self.assertIn("統計摘要", report)
        self.assertIn("總訊息數：2 則", report)

    def test_format_empty_report(self):
        """測試空報告"""
        report = self.fmt.format_report(
            {},
            datetime(2025, 2, 8, 9, 0),
            datetime(2025, 2, 8, 10, 0),
            whitelist_stats={"group": 5, "channel": 3, "user": 2},
        )
        self.assertIn("無新訊息", report)
        self.assertIn("運作正常", report)

    def test_truncate_content(self):
        """測試訊息截斷"""
        long_text = "A" * 600
        truncated = MessageFormatter._truncate_content(long_text, max_length=500)
        self.assertEqual(len(truncated), 503)  # 500 + "..."
        self.assertTrue(truncated.endswith("..."))

    def test_format_time(self):
        """測試時間格式化"""
        self.assertEqual(
            MessageFormatter._format_time("2025-02-08T09:30:00+08:00"), "09:30"
        )
        self.assertEqual(
            MessageFormatter._format_time("2025-02-08 09:30:00"), "09:30"
        )
        self.assertEqual(
            MessageFormatter._format_time("invalid"), "??:??"
        )


if __name__ == "__main__":
    unittest.main()
