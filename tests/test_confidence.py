import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.confidence as confidence
except ModuleNotFoundError:
    local = Path(__file__).resolve().parents[1] / "scripts" / "confidence.py"
    spec = importlib.util.spec_from_file_location("confidence", local)
    if spec is None or spec.loader is None:
        raise
    confidence = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = confidence
    spec.loader.exec_module(confidence)
    scripts_pkg = types.ModuleType("scripts")
    scripts_pkg.confidence = confidence
    sys.modules.setdefault("scripts", scripts_pkg)
    sys.modules["scripts.confidence"] = confidence


class TestConfidence(unittest.TestCase):
    def test_explicit_keywords_high_confidence(self):
        score = confidence.score_confidence(explicit_hits=3)
        self.assertGreaterEqual(score, 0.85)

    def test_ambiguous_short_phrase_low_confidence(self):
        score = confidence.score_confidence(explicit_hits=0, ambiguous=True)
        self.assertLessEqual(score, 0.1)

    def test_link_and_material_signal_high_confidence(self):
        score = confidence.score_confidence(explicit_hits=2, has_url=True)
        self.assertGreaterEqual(score, 0.75)

    def test_conflicting_signals_mid_low_confidence(self):
        score = confidence.score_confidence(explicit_hits=2, ambiguous=True, conflicting_signals=2)
        self.assertGreaterEqual(score, 0.1)
        self.assertLessEqual(score, 0.5)


if __name__ == "__main__":
    unittest.main()
