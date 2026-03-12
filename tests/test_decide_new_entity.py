import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.decide_new_entity as decision
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "decide_new_entity.py"
    spec = importlib.util.spec_from_file_location("decide_new_entity", local)
    if spec is None or spec.loader is None:
        raise
    decision = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decision
    spec.loader.exec_module(decision)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.decide_new_entity = decision
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.decide_new_entity"] = decision


class TestNewEntityDecision(unittest.TestCase):
    def test_explicit_new_series_should_create(self):
        result = decision.decide_new_entity(
            intent="create_series",
            explicit_new=True,
            extracted_series_name="AI 产品实战",
            best_series_score=0.9,
        )
        self.assertTrue(result.should_create)
        self.assertEqual(result.entity_type, "series")

    def test_explicit_new_topic_should_create(self):
        result = decision.decide_new_entity(
            intent="create_topic",
            explicit_new=True,
            extracted_topic_name="冷启动选题",
            extracted_series_name="AI 产品实战",
        )
        self.assertTrue(result.should_create)
        self.assertEqual(result.entity_type, "topic")
        self.assertEqual(result.target_series_name, "AI 产品实战")

    def test_high_similarity_topic_should_not_auto_create(self):
        result = decision.decide_new_entity(
            intent="create_topic",
            explicit_new=False,
            extracted_topic_name="冷启动选题",
            extracted_series_name="AI 产品实战",
            best_topic_score=0.91,
        )
        self.assertFalse(result.should_create)
        self.assertEqual(result.reason, "similar_topic_exists")

    def test_new_series_name_should_create(self):
        result = decision.decide_new_entity(
            intent="create_series",
            explicit_new=False,
            extracted_series_name="创作者经营",
            best_series_score=0.3,
        )
        self.assertTrue(result.should_create)

    def test_new_topic_needs_target_series(self):
        result = decision.decide_new_entity(
            intent="create_topic",
            explicit_new=False,
            extracted_topic_name="内容分发复盘",
            target_series_name="增长方法论",
            best_topic_score=0.2,
        )
        self.assertTrue(result.should_create)
        self.assertEqual(result.target_series_name, "增长方法论")


if __name__ == "__main__":
    unittest.main()
