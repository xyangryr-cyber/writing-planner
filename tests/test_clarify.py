import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.clarify as clarify
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "clarify.py"
    spec = importlib.util.spec_from_file_location("clarify", local)
    if spec is None or spec.loader is None:
        raise
    clarify = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = clarify
    spec.loader.exec_module(clarify)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.clarify = clarify
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.clarify"] = clarify


class TestClarify(unittest.TestCase):
    def test_two_close_candidates_generate_choice_question(self):
        result = clarify.build_clarification_question("讲第一批用户验证方式", ["冷启动选题", "选题方法论"])
        self.assertTrue(result.needs_confirmation)
        self.assertIn("冷启动选题 / 选题方法论", result.question)

    def test_no_candidates_asks_choose_or_create(self):
        result = clarify.build_clarification_question("讲内容分发复盘", [])
        self.assertEqual(result.action_hint, "choose_or_create_topic")

    def test_reply_choose_existing_topic(self):
        result = clarify.resolve_clarification_reply("归到冷启动选题", ["冷启动选题", "选题方法论"])
        self.assertTrue(result.resolved)
        self.assertEqual(result.topic_name, "冷启动选题")

    def test_reply_create_new_topic(self):
        result = clarify.resolve_clarification_reply("新建主题：内容分发复盘", [])
        self.assertTrue(result.resolved)
        self.assertEqual(result.resolution_type, "create_topic")
        self.assertEqual(result.topic_name, "内容分发复盘")

    def test_unresolved_reply_stays_pending(self):
        result = clarify.resolve_clarification_reply("你来定吧", ["冷启动选题", "选题方法论"])
        self.assertFalse(result.resolved)
        self.assertEqual(result.resolution_type, "unresolved_reply")


if __name__ == "__main__":
    unittest.main()
