import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.extract_entities as extractor
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "extract_entities.py"
    spec = importlib.util.spec_from_file_location("extract_entities", local)
    if spec is None or spec.loader is None:
        raise
    extractor = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = extractor
    spec.loader.exec_module(extractor)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.extract_entities = extractor
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.extract_entities"] = extractor


class TestEntityExtractor(unittest.TestCase):
    def test_extract_series_name_from_series_creation(self):
        result = extractor.extract_entities("我想开一个新的系列，叫 AI 产品实战")
        self.assertEqual(result.series_name, "AI 产品实战")
        self.assertIsNone(result.topic_name)

    def test_extract_series_and_topic_from_topic_creation(self):
        result = extractor.extract_entities("在 AI 产品实战下面加一个主题：冷启动选题")
        self.assertEqual(result.series_name, "AI 产品实战")
        self.assertEqual(result.topic_name, "冷启动选题")

    def test_extract_topic_and_material_text(self):
        result = extractor.extract_entities(
            "这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。"
        )
        self.assertEqual(result.topic_name, "冷启动选题")
        self.assertEqual(result.material_text, "第一批用户不是流量，是验证器")

    def test_extract_topic_and_material_url(self):
        result = extractor.extract_entities("这个链接放到主题 选题方法论：https://example.com/a")
        self.assertEqual(result.topic_name, "选题方法论")
        self.assertEqual(result.material_urls, ("https://example.com/a",))

    def test_extract_move_command_entities(self):
        result = extractor.extract_entities("把主题 冷启动选题 移到系列 增长方法论")
        self.assertEqual(result.topic_name, "冷启动选题")
        self.assertEqual(result.target_series_name, "增长方法论")

    def test_extract_multiple_urls(self):
        result = extractor.extract_entities(
            "这两个链接先收下 https://example.com/a https://example.com/b"
        )
        self.assertEqual(
            result.material_urls,
            ("https://example.com/a", "https://example.com/b"),
        )


if __name__ == "__main__":
    unittest.main()
