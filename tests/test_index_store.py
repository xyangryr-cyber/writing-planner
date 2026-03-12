import tempfile
import unittest
from pathlib import Path

from scripts.index_store import IndexStore


class TestIndexStore(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "planner.sqlite"
        self.store = IndexStore(self.db_path)
        self.store.init_schema()

    def tearDown(self) -> None:
        self.store.close()
        self.tempdir.cleanup()

    def test_init_schema_is_idempotent(self):
        self.store.init_schema()
        row = self.store.upsert_series("AI 产品实战")
        self.assertGreater(row.id, 0)

    def test_insert_series(self):
        row = self.store.upsert_series("AI 产品实战")
        self.assertEqual(row.name, "AI 产品实战")

    def test_insert_topic_and_link_series(self):
        series = self.store.upsert_series("AI 产品实战")
        topic = self.store.upsert_topic(series_id=series.id, name="冷启动选题")
        self.assertEqual(topic.series_id, series.id)
        self.assertEqual(topic.name, "冷启动选题")

    def test_insert_material_and_link_topic(self):
        series = self.store.upsert_series("AI 产品实战")
        topic = self.store.upsert_topic(series_id=series.id, name="冷启动选题")
        material = self.store.add_material(
            topic_id=topic.id,
            material_type="text",
            source_text="第一批用户不是流量，是验证器。",
            source_url=None,
            title=None,
            summary="验证器",
            content_hash="hash-1",
        )
        self.assertEqual(material.topic_id, topic.id)

    def test_query_materials_for_topic(self):
        series = self.store.upsert_series("AI 产品实战")
        topic = self.store.upsert_topic(series_id=series.id, name="冷启动选题")
        self.store.add_material(
            topic_id=topic.id,
            material_type="text",
            source_text="A",
            source_url=None,
            title=None,
            summary=None,
            content_hash="hash-a",
        )
        self.store.add_material(
            topic_id=topic.id,
            material_type="text",
            source_text="B",
            source_url=None,
            title=None,
            summary=None,
            content_hash="hash-b",
        )
        result = self.store.list_materials_for_topic(topic.id)
        self.assertEqual([item.content_hash for item in result], ["hash-a", "hash-b"])

    def test_persist_and_reload(self):
        series = self.store.upsert_series("AI 产品实战")
        topic = self.store.upsert_topic(series_id=series.id, name="冷启动选题")
        self.store.add_material(
            topic_id=topic.id,
            material_type="link",
            source_text=None,
            source_url="https://example.com/a",
            title="标题",
            summary="摘要",
            content_hash="hash-c",
        )
        self.store.close()

        reopened = IndexStore(self.db_path)
        reopened.init_schema()
        result = reopened.list_materials_for_topic(topic.id)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].source_url, "https://example.com/a")
        reopened.close()


if __name__ == "__main__":
    unittest.main()
