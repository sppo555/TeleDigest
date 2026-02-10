"""排程模組測試"""

import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from src.scheduler import get_time_window


class TestScheduler(unittest.TestCase):
    """Scheduler 測試"""

    def _dt(self, hour: int, minute: int = 0) -> datetime:
        """建立帶時區的 datetime"""
        tz = ZoneInfo("Asia/Taipei")
        return datetime(2025, 2, 8, hour, minute, tzinfo=tz)

    def test_daytime_window(self):
        """測試白天時間窗（1 小時）"""
        now = self._dt(10, 0)
        start, end = get_time_window(now)
        self.assertEqual(start.hour, 9)
        self.assertEqual(end.hour, 10)

    def test_nighttime_window_midnight(self):
        """測試夜間時間窗 00:00（4 小時）"""
        now = self._dt(0, 0)
        start, end = get_time_window(now)
        self.assertEqual(end.hour, 0)
        self.assertEqual(start.hour, 20)  # 前一天 20:00

    def test_nighttime_window_4am(self):
        """測試夜間時間窗 04:00（4 小時）"""
        now = self._dt(4, 0)
        start, end = get_time_window(now)
        self.assertEqual(end.hour, 4)
        self.assertEqual(start.hour, 0)

    def test_boundary_8am(self):
        """測試邊界：08:00 為白天"""
        now = self._dt(8, 0)
        start, end = get_time_window(now)
        # 白天：1 小時窗
        self.assertEqual(end.hour, 8)
        self.assertEqual(start.hour, 7)

    def test_boundary_20pm(self):
        """測試邊界：20:00 為夜間"""
        now = self._dt(20, 0)
        start, end = get_time_window(now)
        # 20:00 不在 8<=h<20 範圍，走夜間邏輯（4 小時）
        self.assertEqual(end.hour, 20)
        self.assertEqual(start.hour, 16)


if __name__ == "__main__":
    unittest.main()
