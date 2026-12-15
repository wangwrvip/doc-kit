"""英文语言剖面的 lint 规则测试：每条规则至少一条英文用例。

覆盖范围：
- `doc_lint.RULES` 登记的全部规则（D01 / S01 / S02 / S03 / I01 / I02 / I03 / L01 / L02 /
  M01~M09 / C01 / C02 / T01），每个规则一条或若干条英文夹具；
- READ 伪规则（文件无法按 UTF-8 解码）的英文提示；
- 一份结构完整的英文项目作为「干净夹具」，确认上述规则不会误报。

所有夹具只使用英文文档根 `docs`、英文路径与英文章节名，断言里出现的也是
英文消息文本，不使用中文路径或中文章节名制造假阳性。每个临时项目都由
`kitpath.make_project` 建在系统临时目录，并通过 `addCleanup` 自动删除。

运行方式（仓库根目录）：

    python3 -m unittest tests.test_lint_en -v
"""
import os
import re
import shutil
import sys
import unittest

# 与其它测试一致：先把 tests/ 与 tools/doc_kit/ 加进 import 路径。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import doc_common  # noqa: E402
import doc_lint  # noqa: E402

# 英文项目的配置：文档根是 docs，语言剖面决定骨架、章节名、关键词与路径。
EN_CONFIG = {"language": "en", "docs_root": "docs"}

# 用来检查英文消息里没有混入中文；发现里出现中文说明即为失败。
CJK_RE = re.compile(r"[一-鿿]")

# 本文件覆盖的规则号。与 doc_lint.RULES 对齐，防止新增规则后漏测。
COVERED_RULES = frozenset({
    "D01", "S01", "S02", "S03", "I01", "I02", "I03", "L01", "L02",
    "M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09",
    "C01", "C02", "T01",
})

# 英文骨架里所有 .md 文件的内容（S01 只判断文件是否存在，内容不重要）。
EN_SKELETON_MD = {
    rel: "# %s\n" % rel
    for rel in doc_common.profile("en")["skeleton_files"]
    if rel.endswith(".md")
}

# 结构自洽的英文入口：链接到两份记忆文件，使 I01 能走通整棵树。
INDEX_EN = """# Documentation

- [Experience](memory/experience.md)
- [Progress](memory/progress.md)
"""

# 结构自洽的英文经验记忆：四个必备章齐全，目录索引登记了主题章节锚点，
# 路由表的每一行都能对上现有二级章节，主题条目带日期与判据关键词。
EXPERIENCE_EN = """# Experience

## How to use

Read this first.

## Contents

- [Topic routing](#topic-routing)
- [Development experience](#development-experience)

## Topic routing

| You are doing | Read first |
| --- | --- |
| Development experience | Read this first |

## User settings

- Keep entries short.

## Development experience

- 2026-12-10: **A fact**: criteria apply.
"""

# 结构自洽的英文进度记忆：三章顺序正确，Completed 下有一条半角括号条目。
PROGRESS_EN = """# Progress

## In progress

None.

## Planned

None.

## Completed

- 5 (2026-12-10) **Title**
  **Conclusion**: done.
"""

# 英文检查文档夹具：C01 用重复的三级标题编号，C02 用决策项汇总引用。
CHECK_DOC_EN = """# Check

## Decision log

| Issue | Decision |
| --- | --- |
| N1 | Fix it |

### N1 Something

### N1 Duplicate
"""

# C02 夹具：N3 与 N9 被引用，但文档只有 N1 的三级标题。
C02_DOC_EN = """# Check

## Decision log

| Issue | Decision |
| --- | --- |
| N3 | Later |
- N9: handle it

### N1 Something
"""


class EnglishRuleCase(unittest.TestCase):
    """英文规则用例的公共基类：建临时项目、跑指定规则、统一断言。

    子类只关心「构造什么夹具」与「期望哪条规则在哪一行命中」；临时目录的
    创建与清理、只跑单条规则、英文消息检查都集中在这里。
    """

    def project(self, files=None, config=None, git=False):
        """搭一个英文临时项目并返回项目根。

        参数：files  —— {相对文档根的路径: 内容}；None 表示不建文档
        参数：config —— 覆盖 EN_CONFIG 的配置字典（如 limits）
        参数：git    —— True 时先 git init（M09 用）
        返回：str，项目根绝对路径；测试结束自动删除
        """
        merged = dict(EN_CONFIG)
        if config:
            merged.update(config)
        root = kitpath.make_project(files, merged, git=git)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def findings(self, root, *rules):
        """只跑给定规则，返回发现列表（已按 file / line / rule 排序）。"""
        result = doc_lint.lint_project(root, only=set(rules))
        self.assert_english_findings(result["findings"])
        return result["findings"]

    def assert_english_findings(self, findings):
        """断言每条发现的说明都是英文（不含 CJK 字符）。"""
        for finding in findings:
            self.assertNotRegex(finding["message"], CJK_RE,
                                "英文项目的发现里混入了中文：%r" % finding["message"])

    def assert_single_rule(self, findings, rule):
        """断言发现非空且只属于给定规则，并检查说明为英文。"""
        self.assertTrue(findings, "%s 在英文夹具上没有命中" % rule)
        self.assertEqual({finding["rule"] for finding in findings}, {rule})
        self.assert_english_findings(findings)

    def assert_hits(self, findings, want):
        """断言 (规则号, 行号) 序列与期望一致。"""
        self.assertEqual([(finding["rule"], finding["line"]) for finding in findings], want)


class TestEnglishRules(EnglishRuleCase):
    """逐条规则的英文用例。方法名以规则号开头，便于 -v 输出对照规则清单。"""

    def test_rule_table_is_fully_covered(self):
        """本文件覆盖全部已登记规则；新增规则时这里会先失败。"""
        self.assertEqual(set(doc_lint.RULES), set(COVERED_RULES))

    def test_d01_missing_header_and_date(self):
        """D01：英文文档头缺一级标题与前 30 行日期时各报一条 warning。"""
        root = self.project({"detailed-design/a/README.md": "No heading here.\n"})
        findings = self.findings(root, "D01")
        self.assert_single_rule(findings, "D01")
        self.assertEqual([finding["line"] for finding in findings], [1, 1])
        messages = " ".join(finding["message"] for finding in findings)
        self.assertIn("missing a level-1 heading", messages)
        self.assertIn("no update date", messages)
        self.assertEqual({finding["level"] for finding in findings}, {"warning"})
        self.assertEqual(findings[0]["file"], "docs/detailed-design/a/README.md")

    def test_d01_clean_english_header_has_no_findings(self):
        """D01 反例：首行 H1 且带 YYYY-MM-DD 的英文文档不报。"""
        root = self.project({"standards/coding-standards.md": "# Coding\n\n2026-12-10\n"})
        self.assertEqual(self.findings(root, "D01"), [])

    def test_s01_missing_english_skeleton(self):
        """S01：英文骨架缺失时按英文路径报；入口与两份记忆缺失是 error。"""
        root = self.project({})
        findings = self.findings(root, "S01")
        self.assert_single_rule(findings, "S01")
        # 英文骨架共 27 项，其中 21 份 .md；6 个 .gitkeep 不算文档。
        self.assertEqual(len(findings), len(EN_SKELETON_MD))
        errors = {finding["file"] for finding in findings if finding["level"] == "error"}
        self.assertEqual(errors, {
            "docs/index.md",
            "docs/memory/experience.md",
            "docs/memory/progress.md",
        })
        self.assertTrue(all(finding["file"].startswith("docs/") for finding in findings))
        self.assertTrue(all(finding["file"].isascii() for finding in findings))
        required = [finding for finding in findings if finding["level"] == "error"]
        optional = [finding for finding in findings if finding["level"] == "warning"]
        self.assertTrue(all("Required skeleton document is missing" in f["message"] for f in required))
        self.assertTrue(all("Skeleton document is missing" in f["message"] for f in optional))
        self.assertEqual((len(required), len(optional)), (3, 18))

    def test_s01_complete_english_skeleton_is_clean(self):
        """S01 反例：21 份英文骨架齐全时不报。"""
        root = self.project(EN_SKELETON_MD)
        self.assertEqual(self.findings(root, "S01"), [])

    def test_s02_missing_english_chapter(self):
        """S02：英文经验记忆缺少 User settings 必备章时在英文路径上报 error。"""
        text = EXPERIENCE_EN.replace("## User settings", "## Other settings")
        root = self.project({"memory/experience.md": text})
        findings = self.findings(root, "S02")
        self.assert_single_rule(findings, "S02")
        self.assert_hits(findings, [("S02", None)])
        self.assertEqual(findings[0]["file"], "docs/memory/experience.md")
        self.assertEqual(findings[0]["level"], "error")
        self.assertIn('"User settings"', findings[0]["message"])

    def test_s03_missing_and_misordered_english_chapters(self):
        """S03：英文进度记忆缺章与章序颠倒各报一条 error。"""
        with self.subTest("missing chapter"):
            root = self.project({"memory/progress.md": PROGRESS_EN.replace("## Planned", "## Later")})
            findings = self.findings(root, "S03")
            self.assert_single_rule(findings, "S03")
            self.assert_hits(findings, [("S03", None)])
            self.assertIn('"Planned"', findings[0]["message"])

        with self.subTest("wrong order"):
            bad_order = """# Progress

## In progress

None.

## Completed

None.

## Planned

None.
"""
            root = self.project({"memory/progress.md": bad_order})
            findings = self.findings(root, "S03")
            self.assert_single_rule(findings, "S03")
            self.assert_hits(findings, [("S03", None)])
            self.assertIn("In progress", findings[0]["message"])
            self.assertIn("Completed", findings[0]["message"])

    def test_i01_unreachable_english_doc(self):
        """I01：英文 index.md 没有链接到的文档报 error。"""
        root = self.project({"index.md": "[A](a.md)\n", "a.md": "# A\n", "c.md": "# C\n"})
        findings = self.findings(root, "I01")
        self.assert_single_rule(findings, "I01")
        self.assert_hits(findings, [("I01", None)])
        self.assertEqual(findings[0]["file"], "docs/c.md")
        self.assertIn("not linked from index.md", findings[0]["message"])

    def test_i01_clean_english_tree_has_no_findings(self):
        """I01 反例：所有英文文档都能从 index.md 到达时不报。"""
        root = self.project({"index.md": "[A](a.md)\n[B](b.md)\n", "a.md": "# A\n", "b.md": "# B\n"})
        self.assertEqual(self.findings(root, "I01"), [])

    def test_i02_long_english_index_line(self):
        """I02：英文 index.md 的单行超过 200 字符时报 warning。"""
        root = self.project({"index.md": "# Index\n\n" + "x" * 201 + "\n"})
        findings = self.findings(root, "I02")
        self.assert_single_rule(findings, "I02")
        self.assert_hits(findings, [("I02", None)])
        self.assertEqual(findings[0]["file"], "docs/index.md")
        self.assertEqual(findings[0]["level"], "warning")
        self.assertIn("over 200 characters", findings[0]["message"])
        self.assertIn("longest: 201", findings[0]["message"])

    def test_i02_clean_english_index_has_no_findings(self):
        """I02 反例：200 字符整、全文未超预算的英文索引不报。"""
        root = self.project({"index.md": "# Index\n\n" + "x" * 200 + "\n"})
        self.assertEqual(self.findings(root, "I02"), [])

    def test_i03_english_progress_and_task_archive_thresholds(self):
        """I03：英文项目超过进度记忆保留数或任务保留数时各报一条 warning。"""
        progress = PROGRESS_EN.replace(
            "- 5 (2026-12-10) **Title**\n  **Conclusion**: done.\n",
            "- 3 (2026-12-10) **Three**\n- 2 (2026-12-09) **Two**\n"
            "- 1 (2026-12-08) **One**\n")
        findings = self.findings(
            self.project({"memory/progress.md": progress},
                         {"limits": {"progress_archive_keep": 2}}),
            "I03")
        self.assert_single_rule(findings, "I03")
        self.assert_hits(findings, [("I03", None)])
        self.assertEqual(findings[0]["file"], "docs/memory/progress.md")
        self.assertIn("flow archive --apply", findings[0]["message"])

        index = ("# Tasks\n\n## Task navigation\n\n"
                 "| ID | Title | Requirement | Design | Test case | Review | Module | Status | Document |\n"
                 "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                 "| TASK-001 | one | — | — | — | — | m | Completed | — |\n"
                 "| TASK-002 | two | — | — | — | — | m | Completed | — |\n"
                 "| TASK-003 | three | — | — | — | — | m | Completed | — |\n")
        findings = self.findings(
            self.project({"tasks/index.md": index},
                         {"limits": {"task_archive_keep": 2}}),
            "I03")
        self.assert_single_rule(findings, "I03")
        self.assert_hits(findings, [("I03", None)])
        self.assertEqual(findings[0]["file"], "docs/tasks/index.md")
        self.assertIn("flow archive --apply", findings[0]["message"])

    def test_l01_missing_and_unbracketed_english_targets(self):
        """L01：英文相对链接目标缺失与空格未加尖括号两种写法都要报。"""
        with self.subTest("missing target"):
            root = self.project({"index.md": "[Missing](missing.md)\n"})
            findings = self.findings(root, "L01")
            self.assert_single_rule(findings, "L01")
            self.assert_hits(findings, [("L01", 1)])
            self.assertEqual(findings[0]["file"], "docs/index.md")
            self.assertIn("Relative link target does not exist: missing.md",
                          findings[0]["message"])

        with self.subTest("unbracketed spaces"):
            root = self.project({"index.md": "[Spaced](e f.md)\n"})
            findings = self.findings(root, "L01")
            self.assert_single_rule(findings, "L01")
            self.assert_hits(findings, [("L01", 1)])
            self.assertIn("not wrapped in angle brackets", findings[0]["message"])

    def test_l01_clean_english_link_has_no_findings(self):
        """L01 反例：英文链接目标真实存在时不报。"""
        root = self.project({"index.md": "[A](a.md)\n", "a.md": "# A\n"})
        self.assertEqual(self.findings(root, "L01"), [])

    def test_l02_unresolved_english_anchor(self):
        """L02：英文纯锚点对不上本文件标题时在链接行报 error。"""
        root = self.project({"index.md": "# Index\n\n[Bad](#missing-anchor)\n\n## Title\n"})
        findings = self.findings(root, "L02")
        self.assert_single_rule(findings, "L02")
        self.assert_hits(findings, [("L02", 3)])
        self.assertIn("Anchor cannot be resolved: missing-anchor", findings[0]["message"])

    def test_l02_clean_english_anchor_has_no_findings(self):
        """L02 反例：英文标题 slug 与锚点一致时不报。"""
        root = self.project({"index.md": "# Index\n\n[Good](#title)\n\n## Title\n"})
        self.assertEqual(self.findings(root, "L02"), [])

    def test_m01_bad_english_entry(self):
        """M01：英文主题条目不以 `- YYYY-MM-DD:` 开头时报 error。"""
        text = EXPERIENCE_EN.replace("- 2026-12-10: **A fact**: criteria apply.",
                                     "- not a date: **A fact**: criteria apply.")
        root = self.project({"memory/experience.md": text})
        findings = self.findings(root, "M01")
        self.assert_single_rule(findings, "M01")
        self.assert_hits(findings, [("M01", kitpath.line_of(text, "- not a date"))])
        self.assertIn('"Development experience"', findings[0]["message"])
        self.assertIn('"- YYYY-MM-DD:"', findings[0]["message"])

    def test_m01_clean_english_entry_has_no_findings(self):
        """M01 反例：带日期的英文条目与必备章里的普通列表都不报。"""
        root = self.project({"memory/experience.md": EXPERIENCE_EN})
        self.assertEqual(self.findings(root, "M01"), [])

    def test_m02_english_entry_without_criteria(self):
        """M02：英文条目及其续行都没有判据关键词时报 warning。"""
        text = EXPERIENCE_EN.replace("- 2026-12-10: **A fact**: criteria apply.",
                                     "- 2026-12-10: **A fact**: plain statement.")
        root = self.project({"memory/experience.md": text})
        findings = self.findings(root, "M02")
        self.assert_single_rule(findings, "M02")
        self.assert_hits(findings, [("M02", kitpath.line_of(text, "- 2026-12-10: **A fact**: plain"))])
        self.assertIn("has no criteria", findings[0]["message"])

    def test_m02_clean_english_entry_has_no_findings(self):
        """M02 反例：条目正文含英文判据关键词 criteria 时不报。"""
        root = self.project({"memory/experience.md": EXPERIENCE_EN})
        self.assertEqual(self.findings(root, "M02"), [])

    def test_m03_topic_chapter_missing_from_contents(self):
        """M03：英文主题章节没有在 Contents 里登记锚点时在标题行报 error。"""
        text = EXPERIENCE_EN.replace(
            "- [Development experience](#development-experience)\n", "")
        root = self.project({"memory/experience.md": text})
        findings = self.findings(root, "M03")
        self.assert_single_rule(findings, "M03")
        self.assert_hits(findings, [("M03", kitpath.line_of(text, "## Development experience"))])
        self.assertIn('"Development experience"', findings[0]["message"])
        self.assertIn("#development-experience", findings[0]["message"])

    def test_m03_clean_english_contents_has_no_findings(self):
        """M03 反例：Contents 里登记了主题章节锚点时不报。"""
        root = self.project({"memory/experience.md": EXPERIENCE_EN})
        self.assertEqual(self.findings(root, "M03"), [])

    def test_m04_bad_english_routing_row(self):
        """M04：英文 Topic routing 表里有一行对不上现有二级章节时报 warning。"""
        text = EXPERIENCE_EN.replace(
            "| Development experience | Read this first |\n",
            "| Development experience | Read this first |\n"
            "| Nonexistent | unrelated |\n")
        root = self.project({"memory/experience.md": text})
        findings = self.findings(root, "M04")
        self.assert_single_rule(findings, "M04")
        self.assert_hits(findings, [("M04", kitpath.line_of(text, "| Nonexistent"))])
        self.assertIn("routing row", findings[0]["message"])

    def test_m04_clean_english_routing_has_no_findings(self):
        """M04 反例：路由表每一行都能对上英文二级章节时不报。"""
        root = self.project({"memory/experience.md": EXPERIENCE_EN})
        self.assertEqual(self.findings(root, "M04"), [])

    def test_m05_duplicate_and_increasing_english_numbers(self):
        """M05：英文进度条目的编号重复报 error，编号变大报 warning。"""
        with self.subTest("duplicate"):
            text = PROGRESS_EN + ("- 5 (2026-12-11) **Duplicate**\n"
                                  "  **Conclusion**: duplicate.\n")
            root = self.project({"memory/progress.md": text})
            findings = self.findings(root, "M05")
            self.assert_single_rule(findings, "M05")
            self.assert_hits(findings, [("M05", kitpath.line_of(text, "- 5 (2026-12-11)"))])
            self.assertEqual(findings[0]["level"], "error")
            self.assertIn("Duplicate progress entry number 5", findings[0]["message"])

        with self.subTest("increasing"):
            text = PROGRESS_EN + ("- 6 (2026-12-11) **Increasing**\n"
                                  "  **Conclusion**: increasing.\n")
            root = self.project({"memory/progress.md": text})
            findings = self.findings(root, "M05")
            self.assert_single_rule(findings, "M05")
            self.assert_hits(findings, [("M05", kitpath.line_of(text, "- 6 (2026-12-11)"))])
            self.assertEqual(findings[0]["level"], "warning")
            self.assertIn("greater than the previous 5", findings[0]["message"])

    def test_m06_too_many_english_progress_entries(self):
        """M06：英文 Completed 条目数超过配置上限时报一条无行号 warning。"""
        text = """# Progress

## In progress

None.

## Planned

None.

## Completed

- 3 (2026-12-10) **Three**
- 2 (2026-12-09) **Two**
- 1 (2026-12-08) **One**
"""
        root = self.project({"memory/progress.md": text},
                            {"limits": {"progress_entries": 2}})
        findings = self.findings(root, "M06")
        self.assert_single_rule(findings, "M06")
        self.assert_hits(findings, [("M06", None)])
        self.assertEqual(findings[0]["file"], "docs/memory/progress.md")
        self.assertEqual(findings[0]["level"], "warning")
        self.assertIn("has 3 entries, over the limit of 2", findings[0]["message"])

    def test_m07_overlong_english_progress_entry(self):
        """M07：英文单条进度条目超过配置行数上限时在条目首行报 warning。"""
        text = """# Progress

## In progress

None.

## Planned

None.

## Completed

- 7 (2026-12-10) **Long**
  continuation one
  continuation two
  continuation three
"""
        root = self.project({"memory/progress.md": text},
                            {"limits": {"progress_entry_lines": 3}})
        findings = self.findings(root, "M07")
        self.assert_single_rule(findings, "M07")
        self.assert_hits(findings, [("M07", kitpath.line_of(text, "- 7 (2026-12-10)"))])
        self.assertEqual(findings[0]["level"], "warning")
        self.assertIn("Progress entry 7 has 4 lines, over the limit of 3",
                      findings[0]["message"])

    def test_m08_overlong_english_memory_chapter(self):
        """M08：英文经验记忆的单章正文超过配置上限时在章节标题行报 warning。"""
        text = EXPERIENCE_EN + "\n## Long chapter\n\n" + "x\n" * 6
        root = self.project({"memory/experience.md": text},
                            {"limits": {"memory_chapter_lines": 5}})
        findings = self.findings(root, "M08")
        self.assert_single_rule(findings, "M08")
        self.assert_hits(findings, [("M08", kitpath.line_of(text, "## Long chapter"))])
        self.assertEqual(findings[0]["level"], "warning")
        self.assertIn('"Long chapter"', findings[0]["message"])
        self.assertIn("over the limit of 5", findings[0]["message"])

    def test_m08_clean_english_memory_has_no_findings(self):
        """M08 反例：默认预算下的英文经验记忆不报。"""
        root = self.project({"memory/experience.md": EXPERIENCE_EN})
        self.assertEqual(self.findings(root, "M08"), [])

    @unittest.skipIf(shutil.which("git") is None, "需要 git 才能验证草稿本的跟踪状态")
    def test_m09_english_scratchpad_git_states(self):
        """M09：英文草稿本被跟踪报 error，未忽略报 warning，已忽略不报。"""
        with self.subTest("tracked by git"):
            root = self.project({"memory/scratchpad.md": "temporary notes\n"}, git=True)
            self.assertEqual(kitpath.git("add", "-A", cwd=root)[0], 0)
            self.assertEqual(kitpath.git("commit", "-qm", "init", cwd=root)[0], 0)
            findings = self.findings(root, "M09")
            self.assert_single_rule(findings, "M09")
            self.assert_hits(findings, [("M09", None)])
            self.assertEqual(findings[0]["file"], "docs/memory/scratchpad.md")
            self.assertEqual(findings[0]["level"], "error")
            self.assertIn("tracked by git", findings[0]["message"])

        with self.subTest("untracked and not ignored"):
            root = self.project({"memory/scratchpad.md": "temporary notes\n"}, git=True)
            findings = self.findings(root, "M09")
            self.assert_single_rule(findings, "M09")
            self.assertEqual(findings[0]["level"], "warning")
            self.assertIn("not ignored by .gitignore", findings[0]["message"])

        with self.subTest("ignored by .gitignore"):
            root = self.project({"memory/scratchpad.md": "temporary notes\n"}, git=True)
            with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as fh:
                fh.write("docs/memory/scratchpad.md\n")
            self.assertEqual(self.findings(root, "M09"), [])

        with self.subTest("not a git work tree"):
            root = self.project({"memory/scratchpad.md": "temporary notes\n"})
            self.assertEqual(self.findings(root, "M09"), [])

    def test_c01_duplicate_english_issue_id(self):
        """C01：英文检查文档的三级标题出现重复编号时报 error。"""
        root = self.project({"code-review/src/x.md": CHECK_DOC_EN})
        findings = self.findings(root, "C01")
        self.assert_single_rule(findings, "C01")
        self.assert_hits(findings, [("C01", kitpath.line_of(CHECK_DOC_EN, "### N1 Duplicate"))])
        self.assertEqual(findings[0]["file"], "docs/code-review/src/x.md")
        self.assertEqual(findings[0]["level"], "error")
        self.assertIn("Issue id N1 is duplicated", findings[0]["message"])

    def test_c01_distinct_english_issue_ids_are_clean(self):
        """C01 反例：编号互不重复的英文检查文档不报。"""
        text = CHECK_DOC_EN.replace("### N1 Duplicate", "### N2 Duplicate")
        root = self.project({"code-review/src/x.md": text})
        self.assertEqual(self.findings(root, "C01"), [])

    def test_c02_missing_english_issue_reference(self):
        """C02：英文决策项汇总引用不存在的编号时逐行报 warning。"""
        root = self.project({"code-review/src/x.md": C02_DOC_EN})
        findings = self.findings(root, "C02")
        self.assert_single_rule(findings, "C02")
        self.assert_hits(findings, [
            ("C02", kitpath.line_of(C02_DOC_EN, "| N3 |")),
            ("C02", kitpath.line_of(C02_DOC_EN, "- N9:")),
        ])
        self.assertEqual({finding["level"] for finding in findings}, {"warning"})
        messages = " ".join(finding["message"] for finding in findings)
        self.assertIn("missing issue id N3", messages)
        self.assertIn("missing issue id N9", messages)

    def test_c02_existing_english_issue_reference_is_clean(self):
        """C02 反例：决策项只引用本文档存在的编号时不报。"""
        text = (C02_DOC_EN.replace("| N3 | Later |", "| N1 | Later |")
                .replace("- N9: handle it", "- N1: handle it"))
        root = self.project({"code-review/src/x.md": text})
        self.assertEqual(self.findings(root, "C02"), [])

    def test_t01_english_placeholder_remains(self):
        """T01：英文正文残留 `{{...}}` 占位符时按处报 warning。"""
        text = "# Documentation\n\nProject {{project_name}} docs\n"
        root = self.project({"index.md": text})
        findings = self.findings(root, "T01")
        self.assert_single_rule(findings, "T01")
        self.assert_hits(findings, [("T01", kitpath.line_of(text, "{{project_name}}"))])
        self.assertEqual(findings[0]["level"], "warning")
        self.assertIn("Template placeholder left: {{project_name}}", findings[0]["message"])

    def test_t01_english_placeholder_in_code_is_clean(self):
        """T01 反例：围栏代码块里的 `{{...}}` 不算残留。"""
        root = self.project({"index.md": "# Documentation\n\n```\n{{project_name}}\n```\n"})
        self.assertEqual(self.findings(root, "T01"), [])

    def test_read_pseudo_rule_message_is_english(self):
        """READ 伪规则：英文项目里无法解码的文件也要给出英文提示。"""
        root = self.project({"index.md": "# Index\n"})
        # 英文项目的文档根是 docs，不能沿用 doc_path 的中文默认文档根。
        with open(kitpath.doc_path(root, "index.md", "docs"), "wb") as fh:
            fh.write(b"\xff\xfe\x00")
        # I02 会读取每个 index.md，从而触发 READ 伪规则；READ 不受 only 影响。
        findings = self.findings(root, "I02")
        self.assertEqual([(finding["rule"], finding["file"]) for finding in findings],
                         [("READ", "docs/index.md")])
        self.assertEqual(findings[0]["level"], "warning")
        self.assertIn("cannot be decoded as UTF-8", findings[0]["message"])

    def test_clean_english_project_has_no_findings(self):
        """干净夹具反例：结构完整的英文项目除 S01 外全部规则都不报。"""
        root = self.project({
            "index.md": INDEX_EN,
            "memory/experience.md": EXPERIENCE_EN,
            "memory/progress.md": PROGRESS_EN,
        })
        # S01 会报其余 15 份英文骨架缺失；那是夹具刻意只放三份文档的结果，
        # 与本次要验证的「规则不误报」无关，所以排除它。
        only = set(doc_lint.RULES) - {"S01"}
        result = doc_lint.lint_project(root, only=only)
        self.assertEqual(result["findings"], [])
        self.assertEqual((result["errors"], result["warnings"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
