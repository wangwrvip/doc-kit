"""TASK-010 追溯文档守护：用例文档与代码审核记录必须存在、可解析、已登记。"""

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

ROOT = kitpath.KIT_ROOT
DOCS = os.path.join(ROOT, "docs", "开发文档")
CASE_DIR = os.path.join(DOCS, "详细设计", "测试设计", "用例")
CHECK_DIR = os.path.join(DOCS, "代码检查", "src")

# 模块 -> 代码路径 / 测试文件 / TC 前缀。七个运行模块一次定义，后续用例与审核
# 文档都按这份映射落位；新增模块时同步补一个条目和一对 test_* 方法。
MODULES = {
    "doc_common": {"code": "tools/doc_kit/doc_common.py",
                   "tests": ["tests/test_common.py"], "abbr": "common"},
    "doc_lint": {"code": "tools/doc_kit/doc_lint.py",
                 "tests": ["tests/test_lint.py", "tests/test_lint_en.py"], "abbr": "lint"},
    "doc_flow": {"code": "tools/doc_kit/doc_flow.py",
                 "tests": ["tests/test_flow.py"], "abbr": "flow"},
    "doc_hooks": {"code": "tools/doc_kit/doc_hooks.py",
                  "tests": ["tests/test_hooks.py"], "abbr": "hooks"},
    "doc_symbols": {"code": "tools/doc_kit/doc_symbols.py",
                    "tests": ["tests/test_symbols.py"], "abbr": "symbols"},
    "messages": {"code": "tools/doc_kit/messages.py",
                 "tests": ["tests/test_messages.py", "tests/test_i18n.py"], "abbr": "msg"},
    "install": {"code": "install.py",
                "tests": ["tests/test_install.py", "tests/test_bootstrap.py"], "abbr": "install"},
}

CASE_HEADER = "| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |"
REVIEW_SECTIONS = ("## 检查范围", "## 检查方法", "## 当前结论",
                   "## 修复轮复检", "## 已核实可接受")
# 自动化引用的形状：tests/xxx.py[::Class[.method]]；反引号可有可无。
TEST_REF = re.compile(
    r"`?(tests/[A-Za-z0-9_./-]+\.py)(?:::([A-Za-z0-9_]+)(?:\.([A-Za-z0-9_]+))?)?`?")


def read(rel):
    """按项目根读取 UTF-8 文本；文件不存在时由调用方看到 OSError。"""
    with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as fh:
        return fh.read()


class TestTraceabilityDocs(unittest.TestCase):
    """七个模块的用例文档、审核记录与两个索引必须互相对得上。"""

    def case_rel(self, module):
        return "docs/开发文档/详细设计/测试设计/用例/%s.md" % module

    def review_rel(self, module):
        return "docs/开发文档/代码检查/src/%s.md" % MODULES[module]["code"]

    def check_automation(self, row):
        """用例行的「自动化」列必须是真实测试引用，或明确写手工 / 待补。"""
        cell = row.strip("|").split("|")[-1].strip()
        if "手工" in cell or "待补" in cell:
            return
        match = TEST_REF.search(cell)
        self.assertIsNotNone(match, "无法解析自动化引用：%s" % cell)
        path, klass, method = match.groups()
        source = read(path)
        if klass:
            self.assertIn("class %s" % klass, source, path)
        if method:
            self.assertIn("def %s" % method, source, path)

    def check_case_doc(self, module, min_cases=8):
        """用例文档的公共断言：表头、TC 行数与自动化引用。"""
        text = read(self.case_rel(module))
        self.assertIn(CASE_HEADER, text, module)
        prefix = "| TC-%s-" % MODULES[module]["abbr"]
        rows = [line for line in text.splitlines() if line.startswith(prefix)]
        self.assertGreaterEqual(len(rows), min_cases, "%s 用例不足 %d 条" % (module, min_cases))
        for row in rows:
            self.check_automation(row)

    def check_review_doc(self, module):
        """审核记录的公共断言：模板章节、日期与检查方法都要填。"""
        text = read(self.review_rel(module))
        for section in REVIEW_SECTIONS:
            self.assertIn(section, text, module)
        self.assertRegex(text, r"\|\s*2026-\d{2}-\d{2}\s*\|", module)
        self.assertIn("检查方法", text)

    def test_case_doc_doc_common(self):
        self.check_case_doc("doc_common")

    def test_review_doc_doc_common(self):
        self.check_review_doc("doc_common")

    def test_case_doc_doc_lint(self):
        self.check_case_doc("doc_lint")

    def test_review_doc_doc_lint(self):
        self.check_review_doc("doc_lint")

    def test_case_doc_doc_flow(self):
        self.check_case_doc("doc_flow")

    def test_review_doc_doc_flow(self):
        self.check_review_doc("doc_flow")

    def test_case_doc_doc_hooks(self):
        self.check_case_doc("doc_hooks")

    def test_review_doc_doc_hooks(self):
        self.check_review_doc("doc_hooks")

    def test_case_doc_doc_symbols(self):
        self.check_case_doc("doc_symbols")

    def test_review_doc_doc_symbols(self):
        self.check_review_doc("doc_symbols")

    def test_case_doc_messages(self):
        self.check_case_doc("messages")

    def test_review_doc_messages(self):
        self.check_review_doc("messages")

    def test_case_doc_install(self):
        self.check_case_doc("install")

    def test_review_doc_install(self):
        self.check_review_doc("install")

    def test_indexes(self):
        """两个索引与任务导航都要指向新文档；Task 9 收口后全部通过。"""
        design = read("docs/开发文档/详细设计/测试设计/README.md")
        check = read("docs/开发文档/代码检查/index.md")
        nav = read("docs/开发文档/任务列表/index.md")
        for module in MODULES:
            self.assertIn("用例/%s.md" % module, design, module)
            self.assertIn("src/%s.md" % MODULES[module]["code"], check, module)
        self.assertIn("plans/TASK-010.md", nav)

    def test_no_template_placeholders(self):
        """最终文档不能残留模板占位。"""
        for module in MODULES:
            for rel in (self.case_rel(module), self.review_rel(module)):
                text = read(rel)
                for token in ("<模块名>", "<YYYY-MM-DD>", "<前缀>", "<序号>"):
                    self.assertNotIn(token, text, rel)

    def test_known_automation_mappings(self):
        """复核发现错配的几行必须指向真正覆盖该行为的测试。

        守护测试只能证明引用存在，证明不了「引用的测试覆盖了这一行的预期」；
        这里把复核确认过的关键映射钉死，防止再次错配。
        """
        expected = {
            ("doc_hooks", "TC-hooks-018"): "test_code_change_without_progress_is_blocked_once",
            ("doc_lint", "TC-lint-012"): "test_strip_code_keeps_line_numbers",
            ("doc_lint", "TC-lint-013"): "test_headings_skip_code_blocks",
            ("install", "TC-install-009"): "test_merge_h2_sections_fills_only_todo_sections",
        }
        for (module, tc), method in expected.items():
            text = read(self.case_rel(module))
            row = next(line for line in text.splitlines()
                       if line.startswith("| %s |" % tc))
            self.assertIn(method, row, "%s %s" % (module, tc))

    def test_messages_review_does_not_claim_typeerror(self):
        """审核记录不能把「多余键」说成 TypeError：mapping 格式化会忽略多余键。"""
        text = read(self.review_rel("messages"))
        self.assertNotIn("多个无关参数会抛 `TypeError`", text)
        self.assertIn("多余键会被 mapping 格式化忽略", text)

