import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.match_topic as matcher
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "match_topic.py"
    spec = importlib.util.spec_from_file_location("match_topic", local)
    if spec is None or spec.loader is None:
        raise
    matcher = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = matcher
    spec.loader.exec_module(matcher)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.match_topic = matcher
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.match_topic"] = matcher


TOPICS = [
    matcher.TopicRecord("t1", "s1", "冷启动选题", ("冷启动",), last_used_at=10),
    matcher.TopicRecord("t2", "s2", "冷启动选题", ("增长冷启动",), last_used_at=5),
    matcher.TopicRecord("t3", "s1", "选题方法论", ("选题方法",), last_used_at=20),
]


class TestMatchTopic(unittest.TestCase):
    def test_exact_match_within_series(self):
        result = matcher.match_topic("冷启动选题", TOPICS, series_id="s1")
        self.assertEqual(result[0].topic_id, "t1")
        self.assertEqual(result[0].matched_by, "exact")

    def test_same_name_across_series_returns_both_without_scope(self):
        result = matcher.match_topic("冷启动选题", TOPICS)
        self.assertEqual(len([item for item in result if item.name == "冷启动选题"]), 2)

    def test_alias_match(self):
        result = matcher.match_topic("选题方法", TOPICS, series_id="s1")
        self.assertEqual(result[0].topic_id, "t3")
        self.assertEqual(result[0].matched_by, "alias")

    def test_recent_topic_gets_priority_for_fuzzy_match(self):
        result = matcher.match_topic("选题", TOPICS, series_id="s1")
        self.assertEqual(result[0].topic_id, "t3")

    def test_no_match_returns_empty(self):
        result = matcher.match_topic("品牌设计", TOPICS, series_id="s1")
        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
