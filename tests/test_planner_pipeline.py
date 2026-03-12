import tempfile
import unittest
from pathlib import Path

from scripts.index_store import IndexStore
from scripts.planner_pipeline import process_input


class FakeFeishuClient:
    def __init__(self) -> None:
        self.counter = 0

    def create_document(self, title: str) -> str:
        return "doc-root"

    def append_blocks(self, *, document_id: str, parent_block_id: str, children: list[dict]) -> list[str]:
        result = []
        for _child in children:
            self.counter += 1
            result.append(f"blk-{self.counter}")
        return result


class TestPlannerPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = IndexStore(Path(self.tempdir.name) / "planner.sqlite")
        self.store.init_schema()
        self.client = FakeFeishuClient()
        self.document_id = "doc-root"

    def tearDown(self) -> None:
        self.store.close()
        self.tempdir.cleanup()

    def test_process_create_series(self):
        result = process_input(
            store=self.store,
            document_id=self.document_id,
            raw_input="我想新建一个系列，叫 AI 产品实战",
            client=self.client,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["intent"], "create_series")

    def test_process_add_material_archives_to_feishu(self):
        process_input(
            store=self.store,
            document_id=self.document_id,
            raw_input="在 AI 产品实战下面加一个主题：冷启动选题",
            client=self.client,
        )
        result = process_input(
            store=self.store,
            document_id=self.document_id,
            raw_input="这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。",
            client=self.client,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["intent"], "add_material")

    def test_process_ambiguous_material_creates_pending_confirmation(self):
        result = process_input(
            store=self.store,
            document_id=self.document_id,
            raw_input="这是一段没有明确主题的素材：用户真正买单的是确定性。",
            client=self.client,
        )
        self.assertFalse(result["ok"])
        self.assertIn("question", result)


if __name__ == "__main__":
    unittest.main()
