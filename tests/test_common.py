import json
import os
import shutil
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402


class TestKitpath(unittest.TestCase):
    def test_make_project_writes_docs_and_config(self):
        root = kitpath.make_project({"index.md": "# 入口\n", "记忆/进度记忆.md": "x\n"},
                                    {"limits": {"index_line_chars": 50}})
        self.addCleanup(shutil.rmtree, root, True)
        with open(kitpath.doc_path(root, "记忆/进度记忆.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "x\n")
        with open(os.path.join(root, "tools", "doc_kit", "config.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["limits"]["index_line_chars"], 50)
        self.assertFalse(os.path.exists(os.path.join(root, ".git")))

    def test_memory_md_has_four_required_chapters(self):
        text = kitpath.memory_md(("开发经验", "- 2026-11-27：**c**：判据 x\n"))
        for title in ("## 使用说明", "## 目录索引", "## 主题路由表", "## 用户设定", "## 开发经验"):
            self.assertIn(title, text)
        self.assertEqual(kitpath.line_of(text, "判据 x"), kitpath.line_of(text, "## 开发经验") + 2)

    def test_progress_md_and_entry(self):
        text = kitpath.progress_md(kitpath.entry(795) + kitpath.entry(794))
        self.assertLess(text.index("## 正在执行"), text.index("## 计划执行"))
        self.assertLess(text.index("## 计划执行"), text.index("## 已执行"))
        self.assertEqual(kitpath.line_of(text, "- 794（"), kitpath.line_of(text, "- 795（") + 3)
