import json
import tempfile
import unittest
from pathlib import Path

from scripts.index_store import IndexStore
from scripts.query_commands import list_materials, list_pending_materials, list_recent_materials, list_topics, move_topic


class TestQueryCommands(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = IndexStore(Path(self.tempdir.name) / "planner.sqlite")
        self.store.init_schema()
        self.series = self.store.upsert_series("AI 产品实战")
        self.other_series = self.store.upsert_series("增长方法论")
        self.topic = self.store.upsert_topic(series_id=self.series.id, name="冷启动选题")
        self.store.add_material(
            topic_id=self.topic.id,
            material_type="text",
            source_text="A",
            source_url=None,
            title=None,
            summary=None,
            content_hash="hash-a",
        )
        self.store.add_material(
            topic_id=self.topic.id,
            material_type="link",
            source_text=None,
            source_url="https://example.com/a",
            title=None,
            summary=None,
            content_hash="hash-b",
        )
        self.store.save_pending_confirmation(
            material_summary="待归类素材",
            candidate_topics_json=json.dumps(["冷启动选题"], ensure_ascii=False),
            question="归到冷启动选题吗？",
        )

    def tearDown(self) -> None:
        self.store.close()
        self.tempdir.cleanup()

    def test_list_topics_for_series(self):
        self.assertEqual(list_topics(self.store, series_id=self.series.id), ["冷启动选题"])

    def test_list_materials_for_topic(self):
        result = list_materials(self.store, topic_id=self.topic.id)
        self.assertEqual(result, ["A", "https://example.com/a"])

    def test_list_recent_materials(self):
        result = list_recent_materials(self.store, limit=1)
        self.assertEqual(result, ["https://example.com/a"])

    def test_move_topic_to_other_series(self):
        move_topic(self.store, topic_id=self.topic.id, target_series_id=self.other_series.id)
        moved = self.store.get_topic_by_id(self.topic.id)
        self.assertEqual(moved.series_id, self.other_series.id)

    def test_list_pending_materials(self):
        result = list_pending_materials(self.store)
        self.assertEqual(result, ["归到冷启动选题吗？"])


if __name__ == "__main__":
    unittest.main()
