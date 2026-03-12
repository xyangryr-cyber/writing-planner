import importlib.util
import sys
import types
import unittest
from pathlib import Path

try:
    import scripts.classify_intent as classifier
except ModuleNotFoundError:
    skill_root = Path(__file__).resolve().parents[1]
    for module_name in ("classify_input", "extract_entities", "classify_intent"):
        local = skill_root / "scripts" / f"{module_name}.py"
        spec = importlib.util.spec_from_file_location(module_name, local)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load {module_name}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        scripts_pkg = sys.modules.setdefault("scripts", types.ModuleType("scripts"))
        setattr(scripts_pkg, module_name, module)
        sys.modules[f"scripts.{module_name}"] = module
    classifier = sys.modules["scripts.classify_intent"]


class TestIntentClassifier(unittest.TestCase):
    def test_create_series_intent(self):
        result = classifier.classify_intent("我想新建一个系列，叫 AI 产品实战")
        self.assertEqual(result.intent, "create_series")

    def test_create_topic_intent(self):
        result = classifier.classify_intent("在 AI 产品实战下面加一个主题：冷启动选题")
        self.assertEqual(result.intent, "create_topic")

    def test_add_material_intent(self):
        result = classifier.classify_intent(
            "这段文字放到主题 冷启动选题 下面：第一批用户不是流量，是验证器。"
        )
        self.assertEqual(result.intent, "add_material")

    def test_list_topics_intent(self):
        result = classifier.classify_intent("帮我列出 AI 产品实战下面有哪些主题")
        self.assertEqual(result.intent, "list_topics")

    def test_list_materials_intent(self):
        result = classifier.classify_intent("查看主题 冷启动选题 下面有哪些素材")
        self.assertEqual(result.intent, "list_materials")

    def test_move_topic_intent(self):
        result = classifier.classify_intent("把主题 冷启动选题 移到系列 增长方法论")
        self.assertEqual(result.intent, "move_topic")

    def test_confirmation_reply_intent(self):
        result = classifier.classify_intent("就放到冷启动选题")
        self.assertEqual(result.intent, "confirm_pending_material")


if __name__ == "__main__":
    unittest.main()
