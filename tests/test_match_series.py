import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.match_series as matcher
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "match_series.py"
    spec = importlib.util.spec_from_file_location("match_series", local)
    if spec is None or spec.loader is None:
        raise
    matcher = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = matcher
    spec.loader.exec_module(matcher)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.match_series = matcher
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.match_series"] = matcher


SERIES = [
    matcher.SeriesRecord("s1", "AI 产品实战", ("AI产品实战", "产品化实战")),
    matcher.SeriesRecord("s2", "增长方法论", ("增长体系",)),
    matcher.SeriesRecord("s3", "AI 产品增长", ("AI增长",)),
]


class TestMatchSeries(unittest.TestCase):
    def test_exact_match_existing_series(self):
        result = matcher.match_series("AI 产品实战", SERIES)
        self.assertEqual(result[0].series_id, "s1")
        self.assertEqual(result[0].matched_by, "exact")

    def test_alias_match_existing_series(self):
        result = matcher.match_series("产品化实战", SERIES)
        self.assertEqual(result[0].series_id, "s1")
        self.assertEqual(result[0].matched_by, "alias")

    def test_normalization_match_existing_series(self):
        result = matcher.match_series("AI产品实战", SERIES)
        self.assertEqual(result[0].series_id, "s1")

    def test_fuzzy_match_returns_ranked_candidates(self):
        result = matcher.match_series("AI 产品", SERIES)
        self.assertGreaterEqual(len(result), 2)
        self.assertGreaterEqual(result[0].score, result[1].score)

    def test_no_match_returns_empty(self):
        result = matcher.match_series("组织设计", SERIES)
        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
