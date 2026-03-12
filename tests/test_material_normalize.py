import unittest

from scripts.material_normalize import normalize_material


class TestMaterialNormalize(unittest.TestCase):
    def test_plain_text_becomes_text_material(self):
        result = normalize_material("第一批用户不是流量，是验证器。")
        self.assertEqual(result.material_type, "text")
        self.assertEqual(result.source_text, "第一批用户不是流量，是验证器。")

    def test_single_link_becomes_link_material(self):
        result = normalize_material("https://example.com/a")
        self.assertEqual(result.material_type, "link")
        self.assertEqual(result.source_url, "https://example.com/a")

    def test_link_with_description_preserves_both(self):
        result = normalize_material("这篇文章讲冷启动验证 https://example.com/a")
        self.assertEqual(result.material_type, "link")
        self.assertEqual(result.source_url, "https://example.com/a")
        self.assertIn("这篇文章讲冷启动验证", result.source_text)

    def test_multi_paragraph_text_keeps_newlines(self):
        result = normalize_material("第一段\n\n第二段")
        self.assertEqual(result.source_text, "第一段\n\n第二段")

    def test_trim_whitespace_noise(self):
        result = normalize_material("  第一批用户不是流量。  ")
        self.assertEqual(result.source_text, "第一批用户不是流量。")


if __name__ == "__main__":
    unittest.main()
