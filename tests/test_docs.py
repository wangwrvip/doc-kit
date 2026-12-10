"""README 与「文档驱动方案分析」的结构测试。

钉住两件事：README 的六个固定小节与命令行选项、未验证事项的披露；
分析文档覆盖设计第 3 节的调研结论。两个文件在本任务写出来之前全部失败。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import re  # noqa: E402
import unittest  # noqa: E402
import test_templates as tpl  # noqa: E402

README = os.path.join(kitpath.KIT_ROOT, "README.md")
ANALYSIS = os.path.join(kitpath.KIT_ROOT, *kitpath.DOCS.split("/"), "资料", "文档驱动方案分析.md")


class TestReadme(unittest.TestCase):
    def setUp(self):
        self.text = tpl.read(README)

    def test_sections(self):
        titles = re.findall(r"^## (.+?)\s*$", self.text, flags=re.M)
        for prefix in ("是什么", "安装", "装了什么", "怎么关", "升级与卸载", "已知限制与未验证"):
            self.assertTrue(any(title.startswith(prefix) for title in titles), prefix)
        self.assertLessEqual(len(self.text.splitlines()), 250)

    def test_install_options_and_switches_are_documented(self):
        for needle in ("python3 install.py --target", "--hooks off", "--settings local", "--python-cmd",
                       "--uninstall", "DOC_KIT_HOOKS", "/doc-kit-init"):
            self.assertIn(needle, self.text)

    def test_unverified_things_are_stated(self):
        for needle in ("Windows", "macOS", "没有实测", "2.1.332"):
            self.assertIn(needle, self.text)


class TestAnalysis(unittest.TestCase):
    def test_covers_the_research_conclusions(self):
        text = tpl.read(ANALYSIS)
        self.assertTrue(text.lstrip().startswith("# "))
        for needle in ("四层结构", "规则层", "记忆层", "文档层", "闭环层", "值得原样保留", "进度条目",
                       "符号表", "自检靠自觉", "文档审核"):
            self.assertIn(needle, text)
