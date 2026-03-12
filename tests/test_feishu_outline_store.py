import tempfile
import unittest
from pathlib import Path

from scripts.feishu_outline_store import (
    append_material_to_topic,
    archive_material,
    ensure_series_heading,
    ensure_topic_heading,
)
from scripts.index_store import IndexStore
from scripts.material_normalize import normalize_material


class FakeFeishuClient:
    def __init__(self, *, fail_on_append: bool = False) -> None:
        self.fail_on_append = fail_on_append
        self.calls: list[tuple[str, str, list[dict]]] = []
        self.counter = 0

    def create_document(self, title: str) -> str:
        return "doc-test"

    def append_blocks(self, *, document_id: str, parent_block_id: str, children: list[dict]) -> list[str]:
        if self.fail_on_append:
            raise RuntimeError("append_failed")
        self.calls.append((document_id, parent_block_id, children))
        block_ids = []
        for _child in children:
            self.counter += 1
            block_ids.append(f"blk-{self.counter}")
        return block_ids


class TestFeishuOutlineStore(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = IndexStore(Path(self.tempdir.name) / "planner.sqlite")
        self.store.init_schema()
        self.client = FakeFeishuClient()
        self.document_id = "doc-root"

    def tearDown(self) -> None:
        self.store.close()
        self.tempdir.cleanup()

    def test_existing_series_returns_existing_heading(self):
        existing = self.store.upsert_series("AI / 产品", feishu_heading_key="blk-existing")
        result = ensure_series_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_name="AI / 产品",
        )
        self.assertEqual(result.feishu_heading_key, "blk-existing")
        self.assertEqual(self.client.calls, [])

    def test_missing_series_creates_heading(self):
        result = ensure_series_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_name="AI 产品实战",
        )
        self.assertEqual(result.feishu_heading_key, "blk-1")

    def test_special_chars_allowed_in_series_title(self):
        result = ensure_series_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_name="AI / 产品 & 增长",
        )
        self.assertEqual(result.name, "AI / 产品 & 增长")

    def test_append_failure_bubbles_up(self):
        failing = FakeFeishuClient(fail_on_append=True)
        with self.assertRaises(RuntimeError):
            ensure_series_heading(
                store=self.store,
                client=failing,
                document_id=self.document_id,
                series_name="AI 产品实战",
            )

    def test_existing_topic_returns_existing_heading(self):
        series = self.store.upsert_series("AI 产品实战", feishu_heading_key="blk-s")
        topic = self.store.upsert_topic(series_id=series.id, name="冷启动选题", feishu_heading_key="blk-t")
        result = ensure_topic_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_id=series.id,
            topic_name="冷启动选题",
        )
        self.assertEqual(result.id, topic.id)
        self.assertEqual(result.feishu_heading_key, "blk-t")

    def test_missing_topic_creates_heading(self):
        series = self.store.upsert_series("AI 产品实战", feishu_heading_key="blk-s")
        result = ensure_topic_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_id=series.id,
            topic_name="冷启动选题",
        )
        self.assertEqual(result.feishu_heading_key, "blk-1")

    def test_same_name_in_other_series_not_reused(self):
        s1 = self.store.upsert_series("A", feishu_heading_key="blk-a")
        s2 = self.store.upsert_series("B", feishu_heading_key="blk-b")
        self.store.upsert_topic(series_id=s1.id, name="冷启动选题", feishu_heading_key="blk-old")
        result = ensure_topic_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_id=s2.id,
            topic_name="冷启动选题",
        )
        self.assertNotEqual(result.feishu_heading_key, "blk-old")

    def test_append_text_material(self):
        series = ensure_series_heading(
            store=self.store, client=self.client, document_id=self.document_id, series_name="AI 产品实战"
        )
        topic = ensure_topic_heading(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_id=series.id,
            topic_name="冷启动选题",
        )
        material = append_material_to_topic(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            topic_id=topic.id,
            material=normalize_material("第一批用户不是流量，是验证器。"),
        )
        self.assertEqual(material.type, "text")

    def test_append_link_material(self):
        result = archive_material(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_name="AI 产品实战",
            topic_name="冷启动选题",
            material=normalize_material("这篇文章讲冷启动验证 https://example.com/a"),
        )
        self.assertEqual(result.material.type, "link")

    def test_append_multiple_material_lines(self):
        result = archive_material(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_name="AI 产品实战",
            topic_name="冷启动选题",
            material=normalize_material("第一段\n第二段"),
        )
        self.assertFalse(result.duplicate)
        self.assertGreaterEqual(len(self.client.calls[-1][2]), 2)

    def test_append_failure_does_not_write_material_row(self):
        failing = FakeFeishuClient(fail_on_append=True)
        with self.assertRaises(RuntimeError):
            archive_material(
                store=self.store,
                client=failing,
                document_id=self.document_id,
                series_name="AI 产品实战",
                topic_name="冷启动选题",
                material=normalize_material("第一段"),
            )
        series = self.store.get_series_by_name("AI 产品实战")
        if series:
            topics = self.store.list_topics_for_series(series.id)
            if topics:
                self.assertEqual(self.store.list_materials_for_topic(topics[0].id), [])

    def test_append_includes_source_and_timestamp_ready_fields(self):
        result = archive_material(
            store=self.store,
            client=self.client,
            document_id=self.document_id,
            series_name="AI 产品实战",
            topic_name="冷启动选题",
            material=normalize_material("https://example.com/a"),
        )
        self.assertIsNotNone(result.material.created_at)
        self.assertEqual(result.material.source_url, "https://example.com/a")


if __name__ == "__main__":
    unittest.main()
