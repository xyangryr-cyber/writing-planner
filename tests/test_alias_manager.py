import tempfile
import unittest
from pathlib import Path

from scripts.alias_manager import add_series_alias, add_topic_alias, list_series_aliases, list_topic_aliases
from scripts.index_store import IndexStore


class TestAliasManager(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "planner.sqlite"
        self.store = IndexStore(self.db_path)
        self.store.init_schema()
        self.series = self.store.upsert_series("AI 产品实战")
        self.topic = self.store.upsert_topic(series_id=self.series.id, name="冷启动选题")

    def tearDown(self) -> None:
        self.store.close()
        self.tempdir.cleanup()

    def test_add_series_alias(self):
        add_series_alias(self.store, series_id=self.series.id, alias="AI产品实战")
        self.assertEqual(list_series_aliases(self.store, series_id=self.series.id), ["AI产品实战"])

    def test_add_topic_alias(self):
        add_topic_alias(self.store, topic_id=self.topic.id, alias="冷启动")
        self.assertEqual(list_topic_aliases(self.store, topic_id=self.topic.id), ["冷启动"])

    def test_old_name_still_available_after_rename_alias(self):
        add_topic_alias(self.store, topic_id=self.topic.id, alias="旧冷启动选题")
        self.assertIn("旧冷启动选题", list_topic_aliases(self.store, topic_id=self.topic.id))

    def test_duplicate_alias_not_duplicated(self):
        add_series_alias(self.store, series_id=self.series.id, alias="AI产品实战")
        add_series_alias(self.store, series_id=self.series.id, alias="AI产品实战")
        self.assertEqual(list_series_aliases(self.store, series_id=self.series.id), ["AI产品实战"])

    def test_alias_conflict_raises(self):
        other = self.store.upsert_series("增长方法论")
        add_series_alias(self.store, series_id=self.series.id, alias="统一别名")
        with self.assertRaises(Exception):
            add_series_alias(self.store, series_id=other.id, alias="统一别名")


if __name__ == "__main__":
    unittest.main()
