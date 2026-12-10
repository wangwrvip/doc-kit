"""双语完整性：资产树对齐、消息键齐全、英文资产与运行时字符串不含 CJK。

这套用例是「同一改动必须同时更新两种语言资产」的机器防线：
- kit 下每个语言子树（agents / docs / skills / presets/*）去掉语言层后路径集合一致；
- messages.py 的每个键都有 zh 与 en，英文非空且不含 CJK；
- kit/**/en 的正文不含 CJK；
- install.py 与 tools/doc_kit/*.py 的运行时字符串（注释、docstring 之外）不含 CJK。

最后一条用 `ast` 解析，只把确有必要的中文常量按文件列进 ALLOWLIST；
messages.py 是唯一整文件豁免（它同时持有两种语言）。
"""
import ast
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402
import doc_common  # noqa: E402

KIT = kitpath.KIT_ROOT
CJK_RE = re.compile(r"[一-鿿]")

# 逐值 allowlist：运行时字符串里允许保留 CJK 的 (文件, 值) 与理由。
# 每条都必须命中真实字符串；代码里不再出现时，测试要求删除该条。
ALLOWLIST_PATH = os.path.join(KIT, "tools", "doc_kit", "lint_i18n_allowlist.json")


def load_allowlist():
    """读 allowlist JSON，返回 {(文件, 值): 理由}。"""
    import json
    with open(ALLOWLIST_PATH, encoding="utf-8") as fh:
        data = json.load(fh)
    return {(entry["file"], entry["value"]): entry["reason"]
            for entry in data["entries"]}


def runtime_cjk(path):
    """列出文件里注释 / docstring 之外的含 CJK 字符串常量。"""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            body = node.body
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                docstrings.add(id(body[0].value))
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and CJK_RE.search(node.value) and id(node) not in docstrings]


def language_paths(root):
    """某个语言子树里的文件相对路径（相对该子树，用 / 分隔）。"""
    found = []
    for folder, _dirs, names in os.walk(root):
        for name in names:
            path = os.path.join(folder, name)
            found.append(os.path.relpath(path, root).replace(os.sep, "/"))
    return sorted(found)


class TestAssetTrees(unittest.TestCase):
    def test_agent_trees_match(self):
        self.assertEqual(language_paths(os.path.join(KIT, "kit", "agents", "en")),
                         language_paths(os.path.join(KIT, "kit", "agents", "zh")))

    def test_skeleton_trees_match_by_profile(self):
        self.assertEqual(language_paths(os.path.join(KIT, "kit", "docs", "en")),
                         sorted(doc_common.profile("en")["skeleton_files"]))
        self.assertEqual(language_paths(os.path.join(KIT, "kit", "docs", "zh")),
                         sorted(doc_common.profile("zh")["skeleton_files"]))

    def test_skill_trees_match(self):
        self.assertEqual(language_paths(os.path.join(KIT, "kit", "skills", "en")),
                         language_paths(os.path.join(KIT, "kit", "skills", "zh")))

    def test_preset_trees_match(self):
        presets = os.path.join(KIT, "kit", "presets")
        for name in sorted(os.listdir(presets)):
            with self.subTest(name):
                self.assertEqual(language_paths(os.path.join(presets, name, "en")),
                                 language_paths(os.path.join(presets, name, "zh")))


class TestMessageCatalog(unittest.TestCase):
    def test_every_key_has_both_languages(self):
        import messages
        for key, values in messages.MESSAGES.items():
            with self.subTest(key):
                self.assertEqual(sorted(values), ["en", "zh"])
                self.assertTrue(values["zh"])
                self.assertTrue(values["en"])
                self.assertIsNone(CJK_RE.search(values["en"]))


class TestNoChineseInEnglish(unittest.TestCase):
    def test_english_assets_are_clean(self):
        for top in ("agents", "docs", "skills"):
            root = os.path.join(KIT, "kit", top, "en")
            for rel in language_paths(root):
                path = os.path.join(root, *rel.split("/"))
                with open(path, encoding="utf-8") as fh:
                    self.assertIsNone(CJK_RE.search(fh.read()), os.path.join(top, rel))

    def test_source_runtime_strings_are_clean(self):
        allowed = load_allowlist()
        roots = [os.path.join(KIT, "install.py")]
        tools = os.path.join(KIT, "tools", "doc_kit")
        roots += [os.path.join(tools, name) for name in sorted(os.listdir(tools))
                  if name.endswith(".py") and name != "messages.py"]
        for path in roots:
            rel = os.path.relpath(path, KIT).replace(os.sep, "/")
            for _line, value in runtime_cjk(path):
                with self.subTest(file=rel, value=value):
                    self.assertIn((rel, value), allowed,
                                  "未登记的 CJK 运行时字符串：%s %r" % (rel, value))

    def test_allowlist_entries_are_used_and_have_reasons(self):
        allowed = load_allowlist()
        used = set()
        roots = [os.path.join(KIT, "install.py")]
        tools = os.path.join(KIT, "tools", "doc_kit")
        roots += [os.path.join(tools, name) for name in sorted(os.listdir(tools))
                  if name.endswith(".py") and name != "messages.py"]
        for path in roots:
            rel = os.path.relpath(path, KIT).replace(os.sep, "/")
            used.update((rel, value) for _line, value in runtime_cjk(path))
        for key, reason in allowed.items():
            with self.subTest(file=key[0]):
                self.assertTrue(reason, "allowlist 缺少理由：%r" % (key,))
                self.assertIn(key, used, "allowlist 过期（代码里已没有该值）：%r" % (key,))
