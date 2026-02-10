"""雜訊過濾模組測試"""

import unittest

from src.filter import NoiseFilter


class TestNoiseFilter(unittest.TestCase):
    """NoiseFilter 測試"""

    def setUp(self):
        self.f = NoiseFilter()

    def test_filter_short_message(self):
        """測試過濾過短訊息"""
        messages = [
            {"message_id": 1, "source_id": -100, "content": "hi", "has_tag": True},
            {"message_id": 2, "source_id": -100, "content": "這是一則正常長度的訊息", "has_tag": True},
        ]
        result = self.f.filter_messages(messages)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["message_id"], 2)

    def test_filter_emoji_only(self):
        """測試過濾純表情訊息"""
        messages = [
            {"message_id": 1, "source_id": -100, "content": "😀😂🎉🔥", "has_tag": True},
            {"message_id": 2, "source_id": -100, "content": "好的 👍 收到", "has_tag": True},
        ]
        result = self.f.filter_messages(messages)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["message_id"], 2)

    def test_filter_system_message(self):
        """測試過濾系統通知"""
        messages = [
            {"message_id": 1, "source_id": -100, "content": "Alice joined the group", "has_tag": False},
            {"message_id": 2, "source_id": -100, "content": "Bob left the group", "has_tag": False},
            {"message_id": 3, "source_id": -100, "content": "請幫忙看一下這個問題", "has_tag": True},
        ]
        result = self.f.filter_messages(messages)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["message_id"], 3)

    def test_dedup(self):
        """測試去重"""
        messages = [
            {"message_id": 1, "source_id": -100, "content": "正常訊息內容一", "has_tag": True},
            {"message_id": 1, "source_id": -100, "content": "正常訊息內容一", "has_tag": True},
        ]
        result = self.f.filter_messages(messages)
        self.assertEqual(len(result), 1)

    def test_reset_dedup(self):
        """測試重置去重記錄"""
        msg = {"message_id": 1, "source_id": -100, "content": "正常訊息內容二", "has_tag": True}
        self.f.filter_messages([msg])
        self.f.reset_dedup()
        result = self.f.filter_messages([msg])
        self.assertEqual(len(result), 1)


if __name__ == "__main__":
    unittest.main()
