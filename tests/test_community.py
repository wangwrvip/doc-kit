"""社区文件（LICENSE / CHANGELOG / CONTRIBUTING / 英文 README）的结构测试。

钉住 v1.0 A5 的交付：许可证可被 GitHub 识别、更新日志能对上版本号、贡献指南
给出真实的命令、英文 README 与中文 README 互相可达且不含中文。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import install  # noqa: E402
import test_templates as tpl  # noqa: E402

KIT = kitpath.KIT_ROOT
LICENSE = os.path.join(KIT, "LICENSE")
CHANGELOG = os.path.join(KIT, "CHANGELOG.md")
CONTRIBUTING = os.path.join(KIT, "CONTRIBUTING.md")
README_ZH = os.path.join(KIT, "README.md")
README_EN = os.path.join(KIT, "README.en.md")
CJK = re.compile(r"[一-鿿]")


class TestLicense(unittest.TestCase):
    def test_is_the_mit_text(self):
        text = tpl.read(LICENSE)
        self.assertTrue(text.startswith("MIT License\n"))
        self.assertIn("Copyright (c) 2026", text)
        for phrase in ("Permission is hereby granted", "THE SOFTWARE IS PROVIDED \"AS IS\""):
            self.assertIn(phrase, text)
        self.assertNotIn("GPL", text)


class TestChangelog(unittest.TestCase):
    def setUp(self):
        self.text = tpl.read(CHANGELOG)

    def test_uses_keep_a_changelog_shape(self):
        self.assertTrue(self.text.startswith("# 更新日志\n"))
        self.assertIn("## [Unreleased]", self.text)
        self.assertIn("Keep a Changelog", self.text)
        for version in ("0.4.1", "0.4.0", "0.3.0", "0.2.0"):
            with self.subTest(version):
                self.assertRegex(self.text, r"(?m)^## \[%s\] - \d{4}-\d{2}-\d{2}$" % re.escape(version))

    def test_the_current_version_has_an_entry(self):
        with open(os.path.join(KIT, "VERSION"), encoding="utf-8") as fh:
            version = fh.read().strip()
        self.assertIn("[%s]" % version, self.text)


class TestContributing(unittest.TestCase):
    def test_gives_the_real_commands_and_rules(self):
        text = tpl.read(CONTRIBUTING)
        for needle in ("python3 -m unittest discover -s tests", "doc_lint.py", "doc_symbols.py",
                       "Conventional Commits", "BREAKING CHANGE", "VERSION", "CHANGELOG.md"):
            with self.subTest(needle):
                self.assertIn(needle, text)
        self.assertGreater(len(text.splitlines()), 40)


class TestSdistManifest(unittest.TestCase):
    def test_community_files_are_shipped(self):
        """sdist 要带上许可证、更新日志、贡献指南与英文 README。"""
        text = tpl.read(os.path.join(KIT, "MANIFEST.in"))
        for name in ("README.md", "README.en.md", "LICENSE", "CHANGELOG.md",
                     "CONTRIBUTING.md", "VERSION"):
            with self.subTest(name):
                self.assertIn("include %s\n" % name, text)


class TestEnglishReadme(unittest.TestCase):
    def setUp(self):
        self.text = tpl.read(README_EN)

    @staticmethod
    def prose(text):
        """去掉代码块、行内代码与链接目标，只留英文说明文字。

        英文 README 必须引用中文的默认文档根与中文资料文件的真实路径；这些
        路径本身就是中文，不能因此判成「英文说明混进中文」。
        """
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"`[^`]*`", "", text)
        text = re.sub(r"\]\([^)]*\)", "]", text)
        return text

    def test_contains_no_chinese(self):
        self.assertIsNone(CJK.search(self.prose(self.text)))

    def test_mirrors_the_chinese_entry_points(self):
        for title in ("# doc-kit", "## Install", "## What gets installed",
                      "## Upgrade and uninstall", "## Known limitations"):
            with self.subTest(title):
                self.assertIn(title, self.text)
        self.assertIn("README.md", self.text)
        self.assertLessEqual(len(self.text.splitlines()), 300)

    def test_the_two_readmes_link_to_each_other(self):
        self.assertIn("README.en.md", tpl.read(README_ZH))

    def test_lists_every_skill(self):
        for name in install.SKILLS:
            with self.subTest(name):
                self.assertIn("`%s`" % name, self.text)
