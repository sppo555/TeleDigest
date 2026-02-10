"""資料庫模組測試"""

import os
import tempfile
import unittest
from pathlib import Path

from src.database import Database


class TestDatabase(unittest.TestCase):
    """Database 測試"""

    def setUp(self):
        """每個測試前建立臨時資料庫"""
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = Database(db_path=Path(self.tmp.name))
        self.db.connect()
        self.db.init_schema()

    def tearDown(self):
        """每個測試後清理"""
        self.db.close()
        os.unlink(self.tmp.name)

    def test_init_schema(self):
        """測試資料庫結構初始化"""
        tables = self.db.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {t["name"] for t in tables}
        self.assertIn("messages", table_names)
        self.assertIn("whitelist_sources", table_names)
        self.assertIn("batch_runs", table_names)

    def test_insert_message(self):
        """測試訊息插入"""
        row_id = self.db.insert_message(
            message_id=1001,
            source_type="group",
            source_id=-100123,
            source_name="測試群組",
            content="測試訊息內容",
            sender_id=999,
            sender_name="張三",
            timestamp="2025-02-08 10:00:00",
            has_tag=True,
            tag_type="mention",
        )
        self.assertIsNotNone(row_id)

    def test_insert_message_dedup(self):
        """測試訊息去重（相同 message_id + source_id）"""
        kwargs = dict(
            message_id=2001,
            source_type="group",
            source_id=-100123,
            source_name="測試群組",
            content="重複訊息",
            sender_id=999,
            sender_name="張三",
            timestamp="2025-02-08 10:00:00",
            has_tag=False,
            tag_type=None,
        )
        first = self.db.insert_message(**kwargs)
        second = self.db.insert_message(**kwargs)
        self.assertIsNotNone(first)
        self.assertIsNone(second)

    def test_whitelist_crud(self):
        """測試白名單增刪查"""
        added = self.db.add_whitelist("group", -100123, "測試群組", "測試用")
        self.assertTrue(added)

        wl = self.db.get_whitelist()
        self.assertEqual(len(wl), 1)
        self.assertEqual(wl[0]["source_name"], "測試群組")

        self.assertTrue(self.db.is_whitelisted(-100123))
        self.assertFalse(self.db.is_whitelisted(-999999))

        removed = self.db.remove_whitelist("group", -100123)
        self.assertTrue(removed)
        self.assertEqual(len(self.db.get_whitelist()), 0)

    def test_batch_run_lifecycle(self):
        """測試批次記錄完整生命週期"""
        bid = self.db.start_batch_run("2025-02-08 09:00:00", "2025-02-08 10:00:00")
        self.assertIsNotNone(bid)

        self.db.complete_batch_run(bid, messages_fetched=5, sources_with_tags=2)

        runs = self.db.get_recent_batch_runs(limit=1)
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["status"], "completed")
        self.assertEqual(runs[0]["messages_fetched"], 5)

    def test_batch_run_failure(self):
        """測試批次失敗記錄"""
        bid = self.db.start_batch_run("2025-02-08 09:00:00", "2025-02-08 10:00:00")
        self.db.fail_batch_run(bid, "Connection timeout")

        runs = self.db.get_recent_batch_runs(limit=1)
        self.assertEqual(runs[0]["status"], "failed")
        self.assertEqual(runs[0]["error_message"], "Connection timeout")

    def test_get_messages_in_window(self):
        """測試時間窗查詢"""
        self.db.insert_message(
            message_id=3001, source_type="group", source_id=-100,
            source_name="G1", content="在窗內有 tag",
            sender_id=1, sender_name="A",
            timestamp="2025-02-08 09:30:00", has_tag=True, tag_type="mention",
        )
        self.db.insert_message(
            message_id=3002, source_type="group", source_id=-100,
            source_name="G1", content="在窗內無 tag",
            sender_id=2, sender_name="B",
            timestamp="2025-02-08 09:45:00", has_tag=False, tag_type=None,
        )

        tagged = self.db.get_messages_in_window(
            "2025-02-08 09:00:00", "2025-02-08 10:00:00", tagged_only=True
        )
        self.assertEqual(len(tagged), 1)

        all_msgs = self.db.get_messages_in_window(
            "2025-02-08 09:00:00", "2025-02-08 10:00:00", tagged_only=False
        )
        self.assertEqual(len(all_msgs), 2)

    def test_cleanup_old_messages(self):
        """測試過期訊息清理"""
        self.db.insert_message(
            message_id=4001, source_type="group", source_id=-100,
            source_name="G1", content="舊訊息",
            sender_id=1, sender_name="A",
            timestamp="2024-01-01 00:00:00", has_tag=False, tag_type=None,
        )
        self.db.insert_message(
            message_id=4002, source_type="group", source_id=-100,
            source_name="G1", content="新訊息",
            sender_id=1, sender_name="A",
            timestamp="2025-02-08 10:00:00", has_tag=False, tag_type=None,
        )
        count = self.db.cleanup_old_messages("2025-01-01 00:00:00")
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
