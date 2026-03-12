import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.classify_input as classifier
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "classify_input.py"
    spec = importlib.util.spec_from_file_location("classify_input", local)
    if spec is None or spec.loader is None:
        raise
    classifier = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = classifier
    spec.loader.exec_module(classifier)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.classify_input = classifier
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.classify_input"] = classifier


class TestInputClassifier(unittest.TestCase):
    def test_series_creation_statement(self):
        result = classifier.classify_input("我想开一个新的公众号系列，叫 AI 产品实战")
        self.assertEqual(result.primary_type, "series")
        self.assertIn("series", result.detected_types)
        self.assertGreaterEqual(result.confidence, 0.8)

    def test_topic_creation_under_series(self):
        result = classifier.classify_input("在 AI 产品实战下面加一个主题：冷启动选题")
        self.assertEqual(result.primary_type, "topic")
        self.assertIn("topic", result.detected_types)

    def test_topic_idea_statement(self):
        result = classifier.classify_input("冷启动选题这个主题我有一个新想法")
        self.assertEqual(result.primary_type, "topic")
        self.assertIn("topic", result.detected_types)

    def test_material_statement(self):
        result = classifier.classify_input("这段文字是素材：用户真正买单的是确定性，不是复杂度。")
        self.assertEqual(result.primary_type, "material")
        self.assertIn("material", result.detected_types)

    def test_material_link_statement(self):
        result = classifier.classify_input("这个链接先作为素材 https://mp.weixin.qq.com/s/demo")
        self.assertEqual(result.primary_type, "material")
        self.assertIn("url_detected", result.reasons)

    def test_query_command_statement(self):
        result = classifier.classify_input("帮我列出 AI 产品实战下面有哪些主题")
        self.assertEqual(result.primary_type, "command")
        self.assertIn("command", result.detected_types)

    def test_move_topic_command_statement(self):
        result = classifier.classify_input("把主题 冷启动选题 移到系列 增长方法论")
        self.assertEqual(result.primary_type, "command")
        self.assertIn("topic", result.detected_types)

    def test_material_with_topic_context(self):
        result = classifier.classify_input(
            "这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。"
        )
        self.assertEqual(result.primary_type, "material")
        self.assertIn("topic", result.detected_types)
        self.assertIn("material", result.detected_types)

    def test_blank_input_returns_unknown(self):
        result = classifier.classify_input("   \n\t")
        self.assertEqual(result.primary_type, "unknown")
        self.assertEqual(result.detected_types, ("unknown",))

    def test_short_ambiguous_input_returns_unknown(self):
        result = classifier.classify_input("增长飞轮")
        self.assertEqual(result.primary_type, "unknown")
        self.assertIn("no_strong_signal", result.reasons)


if __name__ == "__main__":
    unittest.main()
