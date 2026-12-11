"""标准开发文档模型的资产与 flow 行为测试。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402
import doc_common  # noqa: E402

KIT = kitpath.KIT_ROOT


def skeleton(rel):
    return os.path.join(KIT, "kit", "docs", "zh", *rel.split("/"))


def read(path):
    return doc_common.read_text(path)


class TestRequirementSkeleton(unittest.TestCase):
    def test_profiles_carry_requirement_paths(self):
        zh, en = doc_common.profile("zh"), doc_common.profile("en")
        self.assertEqual(zh["requirement_dir"], "需求分析")
        self.assertEqual(en["requirement_dir"], "requirements")
        self.assertEqual(zh["test_case_dir"], "详细设计/测试设计/用例")
        self.assertEqual(en["test_case_dir"], "detailed-design/test-design/cases")

    def test_requirement_index_has_columns(self):
        text = read(skeleton("需求分析/index.md"))
        for column in ("编号", "标题", "状态", "模块", "验收标准", "文档"):
            self.assertIn(column, text)

    def test_requirement_card_template_has_sections(self):
        text = read(skeleton("需求分析/_模板_需求卡.md"))
        for heading in ("## 背景", "## 目标", "## 范围", "## 验收标准", "## 变更记录"):
            self.assertIn(heading, text)

    def test_root_index_links_requirement_index(self):
        self.assertIn("需求分析/index.md", read(skeleton("index.md")))


class TestCaseSkeleton(unittest.TestCase):
    def test_case_template_columns(self):
        text = read(skeleton("详细设计/测试设计/用例/_模板_模块用例.md"))
        for column in ("编号", "关联需求", "前置条件", "步骤", "预期", "自动化"):
            self.assertIn(column, text)

    def test_test_design_mentions_case_directory(self):
        text = read(skeleton("详细设计/测试设计/README.md"))
        self.assertIn("用例/", text)
