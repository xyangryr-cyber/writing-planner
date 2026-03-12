import tempfile
import unittest
from pathlib import Path

from scripts.dedup import compute_material_hash, detect_duplicate
from scripts.index_store import IndexStore


class TestDedup(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "planner.sqlite"
        self.store = IndexStore(self.db_path)
        self.store.init_schema()
        series = self.store.upsert_series("AI 产品实战")
        self.topic = self.store.upsert_topic(series_id=series.id, name="冷启动选题")

    def tearDown(self) -> None:
        self.store.close()
        self.tempdir.cleanup()

    def test_same_url_detected_as_duplicate(self):
        content_hash = compute_material_hash(source_text=None, source_url="https://example.com/a")
        self.store.add_material(
            topic_id=self.topic.id,
            material_type="link",
            source_text=None,
            source_url="https://example.com/a",
            title="A",
            summary=None,
            content_hash=content_hash,
        )
        duplicate = detect_duplicate(
            self.store, topic_id=self.topic.id, source_text=None, source_url="https://example.com/a"
        )
        self.assertIsNotNone(duplicate)

    def test_same_text_detected_as_duplicate(self):
        content_hash = compute_material_hash(source_text="第一批用户不是流量。", source_url=None)
        self.store.add_material(
            topic_id=self.topic.id,
            material_type="text",
            source_text="第一批用户不是流量。",
            source_url=None,
            title=None,
            summary=None,
            content_hash=content_hash,
        )
        duplicate = detect_duplicate(
            self.store, topic_id=self.topic.id, source_text="第一批用户不是流量。", source_url=None
        )
        self.assertIsNotNone(duplicate)

    def test_whitespace_differences_still_duplicate(self):
        first_hash = compute_material_hash(source_text="第一批用户不是流量。", source_url=None)
        second_hash = compute_material_hash(source_text="  第一批用户不是流量。  ", source_url=None)
        self.assertEqual(first_hash, second_hash)

    def test_different_links_not_duplicate(self):
        content_hash = compute_material_hash(source_text=None, source_url="https://example.com/a")
        self.store.add_material(
            topic_id=self.topic.id,
            material_type="link",
            source_text=None,
            source_url="https://example.com/a",
            title="A",
            summary=None,
            content_hash=content_hash,
        )
        duplicate = detect_duplicate(
            self.store, topic_id=self.topic.id, source_text=None, source_url="https://example.com/b"
        )
        self.assertIsNone(duplicate)

    def test_duplicate_hit_returns_existing_record(self):
        content_hash = compute_material_hash(source_text="A", source_url=None)
        created = self.store.add_material(
            topic_id=self.topic.id,
            material_type="text",
            source_text="A",
            source_url=None,
            title=None,
            summary=None,
            content_hash=content_hash,
        )
        duplicate = detect_duplicate(self.store, topic_id=self.topic.id, source_text="A", source_url=None)
        self.assertEqual(duplicate.id, created.id)


if __name__ == "__main__":
    unittest.main()
