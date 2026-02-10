"""配置管理模組測試"""

import os
import unittest
from unittest.mock import patch

from src.config import Config


class TestConfig(unittest.TestCase):
    """Config 測試"""

    def test_ensure_dirs(self):
        """測試目錄建立"""
        Config.ensure_dirs()
        self.assertTrue(Config.DATA_DIR.exists())
        self.assertTrue(Config.LOG_DIR.exists())
        self.assertTrue(Config.SESSION_DIR.exists())

    def test_validate_missing_all(self):
        """測試驗證缺少所有設定"""
        with patch.object(Config, "API_ID", 0), \
             patch.object(Config, "API_HASH", ""), \
             patch.object(Config, "PHONE", ""), \
             patch.object(Config, "BOT_TOKEN", ""), \
             patch.object(Config, "REPORT_CHANNEL_ID", 0), \
             patch.object(Config, "MONITOR_USERNAME", ""):
            missing = Config.validate()
            self.assertEqual(len(missing), 6)

    def test_validate_all_present(self):
        """測試驗證所有設定齊全"""
        with patch.object(Config, "API_ID", 12345), \
             patch.object(Config, "API_HASH", "abc123"), \
             patch.object(Config, "PHONE", "+886912345678"), \
             patch.object(Config, "BOT_TOKEN", "token"), \
             patch.object(Config, "REPORT_CHANNEL_ID", -100123), \
             patch.object(Config, "MONITOR_USERNAME", "user"):
            missing = Config.validate()
            self.assertEqual(len(missing), 0)

    def test_load_yaml(self):
        """測試 YAML 載入"""
        cfg = Config.load_yaml()
        self.assertIsInstance(cfg, dict)

    def test_get_tag_keywords(self):
        """測試取得 tag 關鍵字"""
        keywords = Config.get_tag_keywords()
        self.assertIsInstance(keywords, list)

    def test_get_noise_filter(self):
        """測試取得雜訊過濾設定"""
        nf = Config.get_noise_filter()
        self.assertIn("min_message_length", nf)
        self.assertIn("filter_emoji_only", nf)


if __name__ == "__main__":
    unittest.main()
