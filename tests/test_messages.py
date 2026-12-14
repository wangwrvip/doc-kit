"""双语消息目录的取词规则测试。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import ast  # noqa: E402
import messages  # noqa: E402


class TestMessages(unittest.TestCase):
    """每个键两种语言齐全；取词、格式化与回落行为固定。"""

    def test_every_key_has_both_languages(self):
        for key, values in messages.MESSAGES.items():
            for language in messages.LANGUAGES:
                self.assertIsInstance(values.get(language), str, key)
                self.assertTrue(values[language].strip(), key)

    def test_t_formats_named_placeholders(self):
        self.assertEqual(messages.t("test.greeting", "zh", name="世界"), "你好，世界")
        self.assertEqual(messages.t("test.greeting", "en", name="world"), "Hello, world")

    def test_unknown_language_falls_back_to_zh(self):
        self.assertEqual(messages.t("test.greeting", "fr", name="x"), "你好，x")

    def test_unknown_key_raises(self):
        with self.assertRaises(KeyError):
            messages.t("no.such.key", "zh")

    def test_format_error_names_the_key(self):
        """模板参数不匹配时，错误里要带消息键，便于直接定位调用点。"""
        with self.assertRaises(KeyError) as raised:
            messages.t("test.greeting", "zh", other="x")
        self.assertIn("test.greeting", str(raised.exception))

    def test_no_duplicate_keys_in_messages_literal(self):
        """字典字面量重复键会静默覆盖；用 AST 统计原始键，重复即失败。"""
        path = os.path.join(kitpath.KIT_ROOT, "tools", "doc_kit", "messages.py")
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            if not any(isinstance(target, ast.Name) and target.id == "MESSAGES"
                       for target in node.targets):
                continue
            keys = [key.value for key in node.value.keys
                    if isinstance(key, ast.Constant)]
            duplicates = {key for key in keys if keys.count(key) > 1}
            self.assertEqual(duplicates, set(), "MESSAGES 里有重复键")

    def test_language_constants_match_doc_common(self):
        import doc_common
        self.assertEqual(messages.LANGUAGES, doc_common.LANGUAGES)
        self.assertEqual(messages.DEFAULT_LANGUAGE, doc_common.DEFAULT_LANGUAGE)
