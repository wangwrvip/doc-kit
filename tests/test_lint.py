import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import contextlib
import datetime
import inspect
import io
import json
import shutil
import subprocess
import unittest
from unittest import mock

import doc_common  # noqa: E402
import doc_lint  # noqa: E402


class RuleCase:
    """按「名字 / 文档树 / 期望命中」逐条验证一个规则的混入类，本身不是测试用例。

    用法：class TestXxx(RuleCase, unittest.TestCase)。CASES 每项是 (名字, 文档树, 期望命中)
    或 (名字, 文档树, 期望命中, 配置字典)；期望命中是 (规则号, 行号)。
    """

    RULE = ""        # 子类填规则号
    LEVEL = "error"  # 子类填默认级别；None 表示规则本身分多种级别，另写测试断言
    CASES = []       # 子类覆盖

    def test_cases(self):
        for case in self.CASES:
            name, files, want = case[:3]
            config = case[3] if len(case) > 3 else None
            with self.subTest(name):
                root = kitpath.make_project(files, config)
                self.addCleanup(shutil.rmtree, root, True)
                res = doc_lint.lint_project(root, only={self.RULE})
                self.assertEqual(kitpath.hits(res), want)
                if self.LEVEL:
                    self.assertTrue({f["level"] for f in res["findings"]} <= {self.LEVEL}, res["findings"])


def run_cli(args):
    """跑命令行入口，返回 (退出码, 标准输出, 标准错误)。"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = doc_lint.main(args)
    return code, out.getvalue(), err.getvalue()


class TestFramework(unittest.TestCase):
    # 本类的调用一律带 only={"X99"}：后面任务加进来的规则（S01、S03 等）会对这里的简易夹具报问题，
    # 那与本类要验证的框架行为无关；「全部规则一起跑」由后面各个规则自己的测试类去验。
    def setUp(self):
        self.root = kitpath.make_project(
            {"index.md": "# 入口\nTODO-TEST 甲\n", "记忆/进度记忆.md": "TODO-TEST 乙\nTODO-TEST 丙\n",
             "资料/x.md": "TODO-TEST 丁\n"},
            {"rules": {"X99": "warning"}})

        def dummy(ctx, path=None):
            text = ctx.text(path)
            if text is None:
                return
            for no, line in enumerate(text.split("\n"), 1):
                if "TODO-TEST" in line:
                    yield (no, "发现 TODO-TEST", "error")

        self.saved = doc_lint.RULES.get("X99")
        doc_lint.RULES["X99"] = doc_lint.Rule("X99", "测试用规则", "error", "file", dummy)

    def tearDown(self):
        if self.saved is None:
            del doc_lint.RULES["X99"]
        else:
            doc_lint.RULES["X99"] = self.saved
        shutil.rmtree(self.root, True)

    def doc(self, rel):
        return kitpath.doc_path(self.root, rel)

    def test_project_mode_runs_file_rules_on_every_doc(self):
        res = doc_lint.lint_project(self.root, only={"X99"})
        self.assertEqual(kitpath.hits(res), [("X99", 2), ("X99", 1), ("X99", 2)])
        self.assertEqual((res["errors"], res["warnings"], res["suppressed"]), (0, 3, 0))
        self.assertEqual(res["findings"][0], {"rule": "X99", "level": "warning",
                                              "file": "docs/开发文档/index.md", "line": 2,
                                              "message": "发现 TODO-TEST"})

    def test_project_rule_and_findings_without_line(self):
        def whole(ctx, path=None):                 # project 规则：每份文档报一条，用四元组带自己的路径
            for p in ctx.md_files():
                yield (p, None, "整份文档的发现", "warning")
        doc_lint.RULES["X98"] = doc_lint.Rule("X98", "测试用整文件规则", "warning", "project", whole)
        self.addCleanup(doc_lint.RULES.pop, "X98", None)
        res = doc_lint.lint_project(self.root, only={"X98", "X99"})
        self.assertEqual(res["findings"][0]["file"], "docs/开发文档/index.md")
        self.assertEqual(kitpath.hits(res),                      # 没有行号的发现排在本文件最前面
                         [("X98", None), ("X99", 2), ("X98", None), ("X99", 1), ("X99", 2)])

    def test_file_mode_runs_only_the_given_file(self):
        res = doc_lint.lint_files(self.root, [self.doc("index.md")], only={"X99"})
        self.assertEqual(kitpath.hits(res), [("X99", 2)])

    def test_file_mode_skips_excluded_files(self):
        res = doc_lint.lint_files(self.root, [self.doc("资料/x.md"), self.doc("详细设计/_模板_模块README.md")],
                                  only={"X99"})
        self.assertEqual(res["findings"], [])

    def test_level_off_and_only(self):
        self.assertEqual(len(doc_lint.lint_project(self.root, only={"X99"})["findings"]), 3)
        with self.assertRaises(doc_common.ConfigError):
            doc_lint.lint_project(self.root, only={"NOPE"})
        kitpath.write_config(self.root, {"rules": {"X99": "off"}})
        self.assertEqual(doc_lint.lint_project(self.root, only={"X99"})["findings"], [])

    def test_baseline_suppresses_and_ignore_shows(self):
        self.assertEqual(len(doc_lint.lint_project(self.root, only={"X99"})["findings"]), 3)
        path = doc_lint.write_baseline(self.root)
        self.assertEqual(os.path.basename(path), "lint_baseline.json")
        res = doc_lint.lint_project(self.root, only={"X99"})
        self.assertEqual((res["findings"], res["suppressed"]), ([], 3))
        self.assertEqual(len(doc_lint.lint_project(self.root, only={"X99"}, ignore_baseline=True)["findings"]), 3)

    def test_baseline_ignores_line_numbers(self):
        doc_lint.write_baseline(self.root)
        with open(self.doc("index.md"), "w", encoding="utf-8") as fh:
            fh.write("\n# 入口\nTODO-TEST 甲\n")
        moved = doc_lint.lint_project(self.root, only={"X99"}, ignore_baseline=True)["findings"]
        self.assertEqual(moved[0]["line"], 3)
        self.assertEqual(doc_lint.lint_project(self.root, only={"X99"})["findings"], [])

    def test_corrupt_baseline_is_ignored_with_notice(self):
        with open(os.path.join(self.root, "tools", "doc_kit", "lint_baseline.json"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        code, out, err = run_cli(["--root", self.root, "--only", "X99"])
        self.assertEqual((code, "TODO-TEST" in out, "基线" in err), (0, True, True))

    def test_cli_exit_codes_and_json(self):
        self.assertEqual(run_cli(["--root", self.root, "--only", "X99"])[0], 0)             # X99 配成了 warning
        code, out, _ = run_cli(["--root", self.root, "--only", "X99", "--json"])
        data = json.loads(out)
        self.assertEqual((code, sorted(data)), (0, ["errors", "findings", "suppressed", "warnings"]))
        self.assertEqual(sorted(data["findings"][0]), ["file", "level", "line", "message", "rule"])
        self.assertEqual(run_cli(["--root", self.root, "--only", "X99", "--strict"])[0], 1)
        self.assertEqual(run_cli(["--root", self.root, "--only", "NOPE"])[0], 2)
        path = kitpath.write_config(self.root, {})
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{oops")
        code, _, err = run_cli(["--root", self.root])
        self.assertEqual((code, "配置" in err), (2, True))
        kitpath.write_config(self.root, {"rules": {"X99": "maybe"}})
        self.assertEqual(run_cli(["--root", self.root])[0], 2)
        kitpath.write_config(self.root, {"rules": {"NOPE": "error"}})
        code, _, err = run_cli(["--root", self.root])
        self.assertEqual((code, "NOPE" in err), (2, True))

    def test_cli_text_format(self):
        kitpath.write_config(self.root, {})                     # 不配置：取规则自己的默认级别 error
        code, out, _ = run_cli(["--root", self.root, "--only", "X99"])
        self.assertEqual(code, 1)
        self.assertIn("docs/开发文档/index.md:2: [X99 error] 发现 TODO-TEST", out)
        self.assertIn("汇总", out)
        kitpath.write_config(self.root, {"rules": {"X99": "warning"}})
        code, out, _ = run_cli(["--root", self.root, "--only", "X99", "--quiet-warnings"])
        self.assertEqual(code, 0)
        self.assertNotIn("index.md:2", out)                     # warning 行不列出
        self.assertIn("3 warning", out)                         # 汇总里仍然计数

    def test_undecodable_file_reports_read_warning(self):
        with open(self.doc("坏文件.md"), "wb") as fh:
            fh.write(b"\xff\xfe\x00")
        res = doc_lint.lint_project(self.root, only={"X99"})      # READ 伪规则不受 only 影响，照常登记
        self.assertIn(("READ", None), kitpath.hits(res))
        self.assertEqual(res["errors"], 0)


ALL_MD = {p: "# x\n" for p in doc_common.SKELETON_FILES if p.endswith(".md")}   # 18 份骨架文档


class TestS01(unittest.TestCase):
    def project(self, files, config=None):
        root = kitpath.make_project(files, config)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_missing_required_is_error_and_the_rest_is_warning(self):
        res = doc_lint.lint_project(self.project({"index.md": "# 入口\n"}), only={"S01"})
        got = {(f["level"], f["file"]) for f in res["findings"]}
        self.assertEqual({f for lv, f in got if lv == "error"},
                         {"docs/开发文档/记忆/经验记忆.md", "docs/开发文档/记忆/进度记忆.md"})
        self.assertIn(("warning", "docs/开发文档/概要设计.md"), got)
        self.assertIn(("warning", "docs/开发文档/记忆/草稿本.md"), got)
        self.assertEqual(len(res["findings"]), len(ALL_MD) - 1)
        self.assertTrue(all("重跑安装器" in f["message"] for f in res["findings"]))

    def test_missing_index_is_error(self):
        files = dict(ALL_MD)
        del files["index.md"]
        res = doc_lint.lint_project(self.project(files), only={"S01"})
        self.assertEqual([(f["level"], f["file"]) for f in res["findings"]],
                         [("error", "docs/开发文档/index.md")])

    def test_complete_skeleton_is_clean(self):
        self.assertEqual(doc_lint.lint_project(self.project(ALL_MD), only={"S01"})["findings"], [])

    def test_missing_templates_count_as_warning(self):
        files = {p: t for p, t in ALL_MD.items() if "_模板" not in p}
        res = doc_lint.lint_project(self.project(files), only={"S01"})
        self.assertEqual([f["file"] for f in res["findings"]],
                         ["docs/开发文档/代码检查/src/_模板_代码检查.md",
                          "docs/开发文档/详细设计/_模板_模块README.md",
                          "docs/开发文档/详细设计/测试设计/用例/_模板_模块用例.md",
                          "docs/开发文档/需求分析/_模板_需求卡.md"])
        self.assertEqual({f["level"] for f in res["findings"]}, {"warning"})

    def test_level_can_be_downgraded(self):
        res = doc_lint.lint_project(self.project({"index.md": "# 入口\n"}, {"rules": {"S01": "warning"}}),
                                    only={"S01"})
        self.assertEqual((res["errors"], res["warnings"]), (0, len(ALL_MD) - 1))


class TestS02(RuleCase, unittest.TestCase):
    RULE = "S02"
    CASES = [
        ("四章齐全", {"记忆/经验记忆.md": kitpath.memory_md()}, []),
        ("标题只写前缀也算", {"记忆/经验记忆.md": kitpath.memory_md().replace(
            "## 使用说明（先读这里）", "## 使用说明")}, []),
        ("缺用户设定", {"记忆/经验记忆.md": kitpath.memory_md().replace(
            "## 用户设定（优先级最高，冲突时以此为准）", "## 其它")}, [("S02", None)]),
        ("写成三级标题不算", {"记忆/经验记忆.md": kitpath.memory_md().replace("## 目录索引", "### 目录索引")},
         [("S02", None)]),
    ]

    def test_message_names_the_chapter(self):
        text = kitpath.memory_md().replace("## 目录索引", "### 目录索引")
        root = kitpath.make_project({"记忆/经验记忆.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        res = doc_lint.lint_project(root, only={"S02"})
        self.assertEqual([f["level"] for f in res["findings"]], ["error"])
        self.assertIn("目录索引", res["findings"][0]["message"])


class TestS03(RuleCase, unittest.TestCase):
    RULE = "S03"
    CASES = [
        ("三章齐全顺序正确", {"记忆/进度记忆.md": kitpath.progress_md()}, []),
        ("缺计划执行", {"记忆/进度记忆.md": "# 进度记忆\n\n## 正在执行\n\n## 已执行\n\n"}, [("S03", None)]),
        ("顺序颠倒", {"记忆/进度记忆.md": "# 进度记忆\n\n## 计划执行\n\n## 正在执行\n\n## 已执行\n\n"},
         [("S03", None)]),
    ]


class TestHeadings(unittest.TestCase):
    def test_strip_code_keeps_line_numbers(self):
        text = "正文 `代码` 正文\n```\n代码块\n```\n尾巴 {{x}}\n"
        self.assertEqual(doc_lint.strip_code(text), "正文      正文\n   \n   \n   \n尾巴 {{x}}\n")

    def test_headings_keep_inline_code_text(self):
        # CommonMark 的标题文字保留行内代码内容，锚点才与 GitHub 一致（反引号由 slugify 丢掉）。
        self.assertEqual(doc_lint.headings("## 函数 `foo()`\n"), [(2, "函数 `foo()`", 1)])
        self.assertEqual(doc_lint.heading_slugs("## 函数 `foo()`\n"), {"函数-foo": 1})

    def test_headings_skip_code_blocks(self):
        text = "# 一\n\n## 二 甲\n\n```\n## 代码里的标题\n```\n\n### 三 ##\n"
        self.assertEqual(doc_lint.headings(text), [(1, "一", 1), (2, "二 甲", 3), (3, "三", 9)])

    def test_section_body(self):
        text = "## 甲\n\n正文一\n正文二\n\n## 乙\n\n### 子\n内容\n"
        self.assertEqual(doc_lint.section_body(text, "甲"), (2, 5))
        self.assertEqual(doc_lint.section_body(text, "乙"), (7, 9))       # 三级标题「子」算在「乙」的正文里
        self.assertEqual(doc_lint.section_body(text, "子", level=3), (9, 9))
        self.assertEqual(doc_lint.section_body("## 空\n## 下一个\n", "空"), (2, 1))   # 正文为空
        self.assertEqual(doc_lint.section_body(text, "不存在"), None)


class TestParserEdges(unittest.TestCase):
    def test_fence_with_info_string_is_not_a_closing_fence(self):
        text = "```\nA\n```js\n# 标题\n```\n"
        self.assertEqual(doc_lint.headings(text), [])

    def test_inline_code_does_not_cross_blank_line(self):
        text = "a `x\n\n## 标题\n\nb` c"
        self.assertEqual(doc_lint.headings(text), [(2, "标题", 3)])

    def test_unclosed_fence_swallows_to_end(self):
        text = "## 前\n\n```\n## 代码\n"
        self.assertEqual(doc_lint.headings(text), [(2, "前", 1)])

    def test_tilde_fence_is_treated_like_backticks(self):
        text = "~~~\n## 代码\n~~~\n## 标题\n"
        self.assertEqual(doc_lint.headings(text), [(2, "标题", 4)])


class TestRuleSignatures(unittest.TestCase):
    def test_every_rule_takes_optional_path(self):
        for rule in doc_lint.RULE_TABLE:
            with self.subTest(rule.id):
                params = inspect.signature(rule.run).parameters
                self.assertEqual(list(params), ["ctx", "path"])
                self.assertIsNone(params["path"].default)


class TestIterLinks(unittest.TestCase):
    def test_skips_code_and_keeps_raw_targets(self):
        text = "\n".join([
            "[a](b.md)",
            "`[b](c.md)`",
            "```md",
            "[c](d.md)",
            "```",
            '[d](<e f.md#x> "标题")',
            "![图](g.png)",
            "[e](h%20i.md)",
        ])
        self.assertEqual([(lk.line, lk.target) for lk in doc_lint.iter_links(text)],
                         [(1, "b.md"), (6, "e f.md#x"), (7, "g.png"), (8, "h%20i.md")])

    def test_raw_target_is_preserved(self):
        link = doc_lint.iter_links("[a](<e f.md>)")[0]
        self.assertEqual((link.target, link.raw), ("e f.md", "<e f.md>"))


class TestSlugify(unittest.TestCase):
    def test_cases(self):
        cases = [("用户设定（优先级最高，冲突时以此为准）", "用户设定优先级最高冲突时以此为准"),
                 ("JS/脚本接口", "js脚本接口"),
                 ("主题路由表（按场景跳转）", "主题路由表按场景跳转"),
                 ("ISR/中断", "isr中断"),
                 ("带 `代码` 的标题", "带-代码-的标题")]
        for title, want in cases:
            with self.subTest(title):
                self.assertEqual(doc_lint.slugify(title), want)


class TestL01(RuleCase, unittest.TestCase):
    RULE = "L01"
    CASES = [
        ("目标存在", {"index.md": "[a](b.md)\n", "b.md": "# b\n"}, []),
        ("目标缺失", {"index.md": "[a](b.md)\n"}, [("L01", 1)]),
        ("平衡圆括号目标存在", {"index.md": "[a](foo_(bar).md)\n", "foo_(bar).md": ""}, []),
        ("平衡圆括号目标缺失", {"index.md": "[a](foo_(bar).md)\n"}, [("L01", 1)]),
        ("目标含空格未加尖括号", {"index.md": "[a](e f.md)\n", "e f.md": ""}, [("L01", 1)]),
        ("目标后的标题不算空格", {"index.md": '[a](b.md "标题")\n', "b.md": ""}, []),
        ("目录目标存在", {"index.md": "[a](dir/)\n", "dir/x.txt": "x\n"}, []),
        ("外部链接、邮件、纯锚点不查", {"index.md": "[a](https://x/y)\n[b](mailto:a@b.c)\n[c](#锚)\n"}, []),
        ("带锚点仍然查文件", {"index.md": "[a](b.md#锚)\n"}, [("L01", 1)]),
        ("百分号编码与尖括号目标", {"index.md": "[a](b%20c.md)\n[d](<e f.md>)\n", "b c.md": "", "e f.md": ""}, []),
        ("以斜杠开头的目标不查", {"index.md": "[a](/x.md)\n"}, []),
        ("解码后才是绝对路径的目标不查", {"index.md": "[a](%2Fetc%2Fx)\n"}, []),
        ("排除目录里的目标缺失照报", {"index.md": "[a](资料/x.md)\n"}, [("L01", 1)]),
        ("子目录文档的相对路径", {"详细设计/a/README.md": "[x](../../b.md)\n", "b.md": ""}, []),
        ("代码块里的链接不查", {"index.md": "```\n[a](b.md)\n```\n"}, []),
        ("行内代码里的链接不查", {"index.md": "`[a](b.md)`\n"}, []),
    ]

    def test_space_in_target_gets_encoding_hint(self):
        root = kitpath.make_project({"index.md": "[a](e f.md)\n", "e f.md": ""})
        self.addCleanup(shutil.rmtree, root, True)
        found = doc_lint.lint_project(root, only={"L01"})["findings"]
        self.assertEqual(len(found), 1)
        message = found[0]["message"]
        self.assertIn("尖括号", message)
        self.assertIn("%20", message)
        self.assertNotIn("不存在：e", message)   # 不能指向被空格截断后的路径


class TestL02(RuleCase, unittest.TestCase):
    RULE = "L02"
    CASES = [
        ("中文标点被去掉",
         {"index.md": "[x](#用户设定优先级最高冲突时以此为准)\n## 用户设定（优先级最高，冲突时以此为准）\n"}, []),
        ("锚点对不上", {"index.md": "[x](#不存在)\n## 标题\n"}, [("L02", 1)]),
        ("跨文件锚点", {"index.md": "[x](b.md#小节)\n", "b.md": "### 小节\n"}, []),
        ("跨文件锚点缺失", {"index.md": "[x](b.md#小节)\n", "b.md": "### 别的\n"}, [("L02", 1)]),
        ("重复标题依次编号", {"index.md": "[x](#重复-1)\n[y](#重复-2)\n## 重复\n## 重复\n"}, [("L02", 2)]),
        ("英文转小写、斜杠被去掉", {"index.md": "[x](#js脚本接口)\n### JS/脚本接口\n"}, []),
        ("带行内代码的标题锚点", {"index.md": "[x](#函数-foo)\n## 函数 `foo()`\n"}, []),
        ("目标文件不存在时只报 L01", {"index.md": "[x](b.md#锚)\n"}, []),
        ("目标是排除项时不核对锚点", {"index.md": "[x](资料/a.md#任意)\n", "资料/a.md": "# a\n"}, []),
        ("空锚点不查", {"index.md": "[x](b.md#)\n", "b.md": "# b\n"}, []),
    ]


class TestRealAnchors(unittest.TestCase):
    """V3：IOTEG_HPM 经验记忆.md 里真实存在的标题与锚点。标题行和链接行照抄自源文件。"""

    HEADINGS = ("## 主题路由表（按场景跳转）\n"
                "## 用户设定（优先级最高，冲突时以此为准）\n"
                "### JS/脚本接口\n"
                "### ISR/中断\n")
    LINKS = ("1. 任何任务开始：先读 [用户设定](#用户设定优先级最高冲突时以此为准)（硬约束，冲突时以此为准）\n"
             "2. 按任务场景查 [主题路由表](#主题路由表按场景跳转)，只读命中的二级章节\n"
             "  - ⭐⭐ [JS/脚本接口](#js脚本接口) — 调试会话、断点\n"
             "  - ⭐ [ISR/中断](#isr中断) — 32 位原子\n")

    def test_ioteg_anchors_resolve(self):
        root = kitpath.make_project({"记忆/经验记忆.md": self.LINKS + self.HEADINGS})
        self.addCleanup(shutil.rmtree, root, True)
        res = doc_lint.lint_project(root, only={"L01", "L02"})
        self.assertEqual([f for f in res["findings"] if f["rule"] == "L02"], [])


class TestLinkHelpers(unittest.TestCase):
    """任务 6 的 I01 会按字面复用这三个函数，这里直接钉住它们的语义。"""

    def test_split_target(self):
        self.assertEqual(doc_lint.split_target("#纯锚点"), ("", "纯锚点"))
        self.assertEqual(doc_lint.split_target("b.md#小节"), ("b.md", "小节"))
        self.assertEqual(doc_lint.split_target("  a.md  #  x  "), ("a.md", "x"))
        self.assertEqual(doc_lint.split_target("b.md"), ("b.md", ""))

    def test_is_external(self):
        self.assertTrue(doc_lint.is_external("#纯锚点"))
        self.assertTrue(doc_lint.is_external("mailto:a@b.c"))
        self.assertTrue(doc_lint.is_external("HTTPS://x/y"))
        self.assertFalse(doc_lint.is_external("b.md"))
        self.assertFalse(doc_lint.is_external("b.md#锚"))

    def test_resolve_target(self):
        src = os.path.join("tmp", "项目", "文档", "a.md")
        base = os.path.dirname(os.path.abspath(src))
        self.assertEqual(doc_lint.resolve_target(src, "b%20c.md"),
                         os.path.join(base, "b c.md"))
        self.assertIsNone(doc_lint.resolve_target(src, "/x.md"))
        self.assertIsNone(doc_lint.resolve_target(src, "%2Fetc%2Fx"))
        dir_target = doc_lint.resolve_target(src, "dir/")
        self.assertTrue(os.path.isabs(dir_target))
        self.assertTrue(dir_target.endswith(os.sep))
        self.assertEqual(dir_target, os.path.join(base, "dir") + os.sep)


class TestPathKey(unittest.TestCase):
    def test_normcase_makes_comparison_case_insensitive(self):
        # Windows 文件系统不区分大小写；_path_key 必须用 normcase 统一大小写。
        with mock.patch.object(doc_lint.os.path, "normcase", side_effect=str.lower):
            self.assertEqual(doc_lint._path_key("/A/B.md"), doc_lint._path_key("/a/b.md"))


class TestFenceIndent(unittest.TestCase):
    def test_three_space_fence_hides_links(self):
        text = "   ```\n\n[a](b.md)\n\n   ```\n"
        self.assertEqual(doc_lint.iter_links(text), [])

    def test_three_space_fence_hides_headings(self):
        text = "   ~~~\n## 代码里的标题\n   ~~~\n## 真正的标题\n"
        self.assertEqual(doc_lint.headings(text), [(2, "真正的标题", 4)])

    def test_closer_indent_is_independent_of_opener(self):
        text = "```\n## 代码里的标题\n  ```\n## 后面的标题\n"
        self.assertEqual(doc_lint.headings(text), [(2, "后面的标题", 4)])

    def test_four_space_fence_is_indented_code(self):
        headings = "    ```\n## 标题\n"
        self.assertEqual(doc_lint.headings(headings), [(2, "标题", 2)])
        links = "    ```\n    [a](b.md)\n"
        self.assertEqual([(lk.line, lk.target) for lk in doc_lint.iter_links(links)],
                         [(2, "b.md")])

    def test_four_space_indent_is_plain_text(self):
        headings = "    ~~~\n    ## 代码\n    ~~~\n## 标题\n"
        self.assertEqual(doc_lint.headings(headings), [(2, "标题", 4)])
        links = "    ~~~\n    [a](b.md)\n    ~~~\n"
        self.assertEqual([(lk.line, lk.target) for lk in doc_lint.iter_links(links)],
                         [(2, "b.md")])


class TestI01(unittest.TestCase):
    FILES = {"index.md": "[a](a.md)\n", "a.md": "[b](b.md)\n", "b.md": "# b\n", "c.md": "# c\n"}

    def project(self, files=None, config=None):
        root = kitpath.make_project(files or self.FILES, config)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_unreachable_doc_is_reported(self):
        res = doc_lint.lint_project(self.project(), only={"I01"})
        self.assertEqual([(f["rule"], f["file"]) for f in res["findings"]], [("I01", "docs/开发文档/c.md")])
        self.assertEqual(res["findings"][0]["level"], "error")

    def test_missing_index_reports_nothing(self):
        files = {"a.md": "# a\n"}
        self.assertEqual(doc_lint.lint_project(self.project(files), only={"I01"})["findings"], [])

    def test_unreadable_index_reports_no_unreachable_docs(self):
        root = self.project({"a.md": "# a\n"})
        with open(kitpath.doc_path(root, "index.md"), "wb") as fh:
            fh.write(b"\xff\xfe\x00")
        res = doc_lint.lint_project(root, only={"I01"})
        self.assertEqual([f for f in res["findings"] if f["rule"] == "I01"], [])
        self.assertEqual(kitpath.hits(res), [("READ", None)])   # READ 不受 only 影响，照常出现

    def test_readable_index_without_links_reports_all_docs(self):
        root = self.project({"index.md": "# 入口\n", "a.md": "# a\n"})
        self.assertEqual([(f["rule"], f["file"]) for f in doc_lint.lint_project(root, only={"I01"})["findings"]],
                         [("I01", "docs/开发文档/a.md")])

    def test_excluded_docs_are_not_checked(self):
        files = {"index.md": "# x\n", "详细设计/_模板_模块README.md": "# t\n", "资料/x.md": "",
                 "任务列表/res/1.a任务/x.md": "", "记忆/草稿本.md": ""}
        self.assertEqual(doc_lint.lint_project(self.project(files), only={"I01"})["findings"], [])

    def test_config_exclude(self):
        root = self.project({"index.md": "# x\n", "旧文档/a.md": ""}, {"exclude": ["旧文档/**"]})
        self.assertEqual(doc_lint.lint_project(root, only={"I01"})["findings"], [])

    def test_file_mode_reports_an_unlinked_file(self):
        root = self.project()
        self.assertEqual(kitpath.hits(doc_lint.lint_files(root, [kitpath.doc_path(root, "c.md")])), [("I01", None)])
        self.assertEqual(doc_lint.lint_files(root, [kitpath.doc_path(root, "index.md")])["findings"], [])
        self.assertEqual(doc_lint.lint_files(root, [kitpath.doc_path(root, "b.md")])["findings"], [])

    def test_file_mode_respects_i01_off(self):
        root = self.project({"index.md": "# x\n", "c.md": "# c\n"}, {"rules": {"I01": "off"}})
        self.assertEqual(doc_lint.lint_files(root, [kitpath.doc_path(root, "c.md")])["findings"], [])

    def test_file_mode_only_without_i01_skips_reminder(self):
        root = self.project()
        self.assertEqual(doc_lint.lint_files(root, [kitpath.doc_path(root, "c.md")], only={"L01"})["findings"], [])


class TestI02(RuleCase, unittest.TestCase):
    RULE, LEVEL = "I02", "warning"
    LONG = "x" * 201 + "\n"
    CASES = [
        ("单行超长按文件汇总一条", {"index.md": LONG * 3}, [("I02", None)]),
        ("不超长不报", {"index.md": "x" * 200 + "\n"}, []),
        ("只查 index.md", {"index.md": "# x\n", "记忆/进度记忆.md": LONG}, []),
        ("子目录的 index.md 也查", {"index.md": "# x\n", "代码检查/index.md": LONG}, [("I02", None)]),
        ("全文超预算另报一条", {"index.md": ("x" * 100 + "\n") * 250}, [("I02", None)]),
        ("上限可配", {"index.md": "x" * 11 + "\n"}, [("I02", None)], {"limits": {"index_line_chars": 10}}),
        ("全文上限可配", {"index.md": "x" * 11 + "\n"}, [("I02", None)], {"limits": {"index_file_chars": 10}}),
        ("任务导航数据行不参与行宽预算", {"index.md": "| TASK-001 | " + "x" * 220 + " |\n"}, []),
        ("TASK 行仍计入全文预算", {"index.md": "| TASK-001 | " + "x" * 200 + " |\n"},
         [("I02", None)], {"limits": {"index_file_chars": 100}}),
    ]


class TestI03(unittest.TestCase):
    """I03 归档阈值：任务索引与进度记忆超过阈值时提醒 AI 自动归档。"""

    INDEX_HEAD = (
        "# 任务列表\n\n## 任务导航\n\n"
        "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")

    def project(self, files, config=None):
        root = kitpath.make_project(files, config)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def findings(self, root):
        return doc_lint.lint_project(root, only={"I03"})["findings"]

    @staticmethod
    def entries(*numbers):
        return "".join("- %d（2026-12-0%d）**条%d**\n  **结论**：略。\n\n"
                       % (n, n, n) for n in numbers)

    def test_progress_over_retention_warns_with_command_hint(self):
        root = self.project(
            {"记忆/进度记忆.md": kitpath.progress_md(self.entries(3, 2, 1))},
            {"limits": {"progress_archive_keep": 2}})
        found = self.findings(root)
        self.assertEqual([(f["rule"], f["level"], f["file"]) for f in found],
                         [("I03", "warning", "docs/开发文档/记忆/进度记忆.md")])
        self.assertIn("flow archive --apply", found[0]["message"])

    def test_progress_at_retention_limit_is_clean(self):
        root = self.project(
            {"记忆/进度记忆.md": kitpath.progress_md(self.entries(2, 1))},
            {"limits": {"progress_archive_keep": 2}})
        self.assertEqual(self.findings(root), [])

    def test_task_older_than_days_warns(self):
        old = (datetime.date.today() - datetime.timedelta(days=120)).isoformat()
        index = self.INDEX_HEAD + "| TASK-001 | 旧任务 | — | — | — | — | m | 已完成 | — |\n"
        progress = kitpath.progress_md("- 1（%s）**旧任务 TASK-001**\n  **结论**：略。\n" % old)
        root = self.project({"任务列表/index.md": index, "记忆/进度记忆.md": progress})
        found = self.findings(root)
        self.assertEqual([(f["rule"], f["level"], f["file"]) for f in found],
                         [("I03", "warning", "docs/开发文档/任务列表/index.md")])
        self.assertIn("flow archive --apply", found[0]["message"])

    def test_task_count_over_limit_warns(self):
        index = self.INDEX_HEAD + "".join(
            "| TASK-%03d | 任务%d | — | — | — | — | m | 已完成 | — |\n" % (n, n)
            for n in (1, 2, 3))
        root = self.project({"任务列表/index.md": index},
                            {"limits": {"task_archive_keep": 2}})
        found = self.findings(root)
        self.assertEqual([(f["rule"], f["file"]) for f in found],
                         [("I03", "docs/开发文档/任务列表/index.md")])

    def test_undated_completed_task_under_count_is_clean(self):
        index = self.INDEX_HEAD + "| TASK-001 | 旧任务 | — | — | — | — | m | 已完成 | — |\n"
        root = self.project({"任务列表/index.md": index, "记忆/进度记忆.md": kitpath.progress_md()})
        self.assertEqual(self.findings(root), [])


OK_DOC = "# 标题\n\n更新日期：2026-11-30\n"


class TestD01(RuleCase, unittest.TestCase):
    RULE, LEVEL = "D01", "warning"
    CASES = [
        ("首行 H1 且 30 行内有日期", {"详细设计/a/README.md": OK_DOC}, []),
        ("没有日期", {"详细设计/a/README.md": "# 标题\n\n正文\n"}, [("D01", 1)]),
        ("日期在第 31 行不算", {"详细设计/a/README.md": "# 标题\n" + "\n" * 29 + "2026-11-30\n"}, [("D01", 1)]),
        ("首行不是 H1", {"详细设计/a/README.md": "## 标题\n2026-11-30\n"}, [("D01", 1)]),
        ("允许前面有空行", {"详细设计/a/README.md": "\n\n# 标题\n2026-11-30\n"}, []),
        ("允许 3 空格缩进的 H1", {"详细设计/a/README.md": "   # 标题\n2026-11-30\n"}, []),
        ("概要设计与规范要查", {"概要设计.md": OK_DOC, "规范/a.md": OK_DOC, "规范/代码规范.md": "正文\n"},
         [("D01", 1), ("D01", 1)]),                                      # 既没有 H1 也没有日期：报两条
        ("任务文档与问题文档要查", {"任务列表/tasks/1.x任务.md": OK_DOC, "错误修正/list/1.x问题.md": "正文\n"},
         [("D01", 1), ("D01", 1)]),
        ("检查文档要查", {"代码检查/src/x.md": "正文\n"}, [("D01", 1), ("D01", 1)]),
        ("不在范围内的文件不查",
         {"index.md": "正文\n", "记忆/经验记忆.md": "正文\n", "测试记录/README.md": "正文\n",
          "代码检查/index.md": "正文\n", "任务列表/index.md": "正文\n", "错误修正/index.md": "正文\n"}, []),
        ("模板不查", {"详细设计/_模板_模块README.md": "正文\n"}, []),
    ]


class TestT01(RuleCase, unittest.TestCase):
    RULE, LEVEL = "T01", "warning"
    CASES = [
        ("正文残留占位符", {"index.md": "项目 {{项目名}} 的文档\n"}, [("T01", 1)]),
        ("同一行两处报两条", {"index.md": "{{项目名}} {{文档根}}\n"}, [("T01", 1), ("T01", 1)]),
        ("代码块里不报", {"index.md": "```\n{{项目名}}\n```\n"}, []),
        ("行内代码里不报", {"index.md": "`{{项目名}}`\n"}, []),
        ("模板文件不报", {"详细设计/_模板_模块README.md": "{{项目名}}\n"}, []),
    ]

    def test_project_root_rule_files_are_checked(self):
        root = kitpath.make_project({"index.md": "# 入口\n"})
        self.addCleanup(shutil.rmtree, root, True)
        path = os.path.join(root, "AGENTS.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# 规则\n\n文档在 {{DOCS_ROOT}} 下\n")
        self.assertEqual(kitpath.hits(doc_lint.lint_files(root, [path])), [("T01", 3)])


ENTRY = "- 2026-11-27：**结论**：背景；判据：x\n"


def memory_with_index(index_line):
    """在目录索引末尾（「用户设定」那一行之后）插入一行。"""
    text = kitpath.memory_md(("开发经验", ENTRY))
    anchor = "- [用户设定](#用户设定优先级最高冲突时以此为准)\n"
    return text.replace(anchor, anchor + index_line)


def route_md(extra_row):
    """带路由表的经验记忆；extra_row 是追加在路由表末尾的一行。"""
    return kitpath.memory_md(("开发经验", ENTRY), route=kitpath.DEFAULT_ROUTE + "\n" + extra_row)


class TestM01(RuleCase, unittest.TestCase):
    RULE = "M01"
    BAD = "- 没有日期的条目\n"
    CASES = [
        ("带日期的条目", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", ENTRY))}, []),
        ("缺日期", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", BAD))},
         [("M01", kitpath.line_of(kitpath.memory_md(("开发经验", BAD)), "没有日期"))]),
        ("缩进续行不算条目", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", ENTRY + "  - 续行\n"))}, []),
        ("必备章里的列表不管",
         {"记忆/经验记忆.md": kitpath.memory_md().replace(
             "## 用户设定（优先级最高，冲突时以此为准）\n",
             "## 用户设定（优先级最高，冲突时以此为准）\n- 用户设定条目\n")}, []),
    ]


class TestM02(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M02", "warning"
    NO_CRITERION = "- 2026-11-27：**结论**：只有结论的条目\n"      # 八个默认关键词一个都不出现
    CASES = [
        ("没有判据", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", NO_CRITERION))},
         [("M02", kitpath.line_of(kitpath.memory_md(("开发经验", NO_CRITERION)), "**结论**"))]),
        ("判据在续行里", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", NO_CRITERION + "  - 触发条件：y\n"))}, []),
        ("判据关键词可配", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", "- 2026-11-27：**c**：何时\n"))},
         [], {"memory_keywords": ["何时"]}),
    ]


class TestM03(RuleCase, unittest.TestCase):
    RULE = "M03"
    CHAPTER_LINE = kitpath.line_of(memory_with_index(""), "## 开发经验")
    CASES = [
        ("目录索引里有链接", {"记忆/经验记忆.md": memory_with_index("- [开发经验](#开发经验)\n")}, []),
        ("目录索引里没有", {"记忆/经验记忆.md": memory_with_index("")}, [("M03", CHAPTER_LINE)]),
        ("链接的锚点对不上", {"记忆/经验记忆.md": memory_with_index("- [开发经验](#开发)\n")},
         [("M03", kitpath.line_of(memory_with_index("- [开发经验](#开发)\n"), "## 开发经验"))]),
    ]


class TestM04(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M04", "warning"
    BAD_ROW = "| 不存在的场景 | 无关内容 | 别的 |\n"
    ALIGNED_ROUTE = """| 你正在做 / 遇到 | 先读 | 再深入 |
|:---|:---:|---:|
| 任何任务 | 用户设定 | （无） |"""
    CASES = [
        ("每行都有能对上的单元格", {"记忆/经验记忆.md": route_md("| 改 lint 规则 | 使用说明 | 开发经验 |\n")}, []),
        ("有一行对不上", {"记忆/经验记忆.md": route_md(BAD_ROW)},
         [("M04", kitpath.line_of(route_md(BAD_ROW), "不存在的场景"))]),
        ("单元格里的章节名用顿号分隔也算", {"记忆/经验记忆.md": route_md("| x | 使用说明、开发经验 | y |\n")}, []),
        ("对齐分隔行不算数据行", {"记忆/经验记忆.md": kitpath.memory_md(
            ("开发经验", ENTRY), route=ALIGNED_ROUTE)}, []),
    ]


def done(*entries):
    """以给定条目为「已执行」正文的文档树。"""
    return {"记忆/进度记忆.md": kitpath.progress_md("".join(entries))}


def long_entry(lines):
    """一条 lines 行的进度条目（1 行标题 + lines − 1 行续行）。"""
    return "- 795（2026-11-27）**标题**\n" + "  续行\n" * (lines - 1)


ENTRY_LINE = kitpath.line_of(kitpath.progress_md(kitpath.entry(1)), "- 1（")   # 第一条的行号


def rule_hits(findings):
    """把发现列表压成 [(规则号, 行号), …]（TestM05 直接拿 findings 列表断言）。"""
    return [(f["rule"], f["line"]) for f in findings]


class TestM05(unittest.TestCase):
    def findings(self, text):
        root = kitpath.make_project({"记忆/进度记忆.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root, only={"M05"})["findings"]

    def test_descending_numbers_are_clean(self):
        self.assertEqual(self.findings(kitpath.progress_md(kitpath.entry(795) + kitpath.entry(794))), [])

    def test_half_width_parentheses_count_as_new_format(self):
        text = kitpath.progress_md("- 5 (2026-11-27)**标题**\n")
        entries = doc_lint.progress_entries(text)
        self.assertEqual([(n, old) for n, old, _s, _e in entries], [(5, False)])
        self.assertEqual(self.findings(text), [])

    def test_half_width_and_full_width_entries_are_both_recognized(self):
        # 两条编号相同：只要半角那条被识别，就会因为重复报一条 error；
        # 所以这条用例能区分「识别成功」与「根本没当成条目」。
        text = kitpath.progress_md("- 5 (2026-11-27)**甲**\n- 5（2026-11-27）**乙**\n")
        self.assertEqual([(n, old) for n, old, _s, _e in doc_lint.progress_entries(text)],
                         [(5, False), (5, False)])
        found = self.findings(text)
        self.assertEqual(rule_hits(found), [("M05", kitpath.line_of(text, "- 5（"))])
        self.assertEqual(found[0]["level"], "error")

    def test_duplicate_number_is_error(self):
        text = kitpath.progress_md(kitpath.entry(5) + kitpath.entry(5))
        found = self.findings(text)
        self.assertEqual(rule_hits(found), [("M05", kitpath.line_of(text, "- 5（", nth=2))])
        self.assertEqual(found[0]["level"], "error")

    def test_ascending_number_is_warning(self):
        text = kitpath.progress_md(kitpath.entry(1) + kitpath.entry(2))
        found = self.findings(text)
        self.assertEqual(rule_hits(found), [("M05", kitpath.line_of(text, "- 2（"))])
        self.assertEqual(found[0]["level"], "warning")

    def test_old_format_is_warning(self):
        text = kitpath.progress_md("-   168：2026-09-29 application.cpp 修复\n")
        found = self.findings(text)
        self.assertEqual(rule_hits(found), [("M05", kitpath.line_of(text, "-   168："))])
        self.assertEqual(found[0]["level"], "warning")


class TestM06(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M06", "warning"
    CASES = [
        ("正好 100 条", done(*[kitpath.entry(n) for n in range(100, 0, -1)]), []),
        ("101 条", done(*[kitpath.entry(n) for n in range(101, 0, -1)]), [("M06", None)]),
        ("上限可配", done(kitpath.entry(3), kitpath.entry(2), kitpath.entry(1)), [("M06", None)],
         {"limits": {"progress_entries": 2}}),
    ]


class TestM07(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M07", "warning"
    CASES = [
        ("60 行不报", done(long_entry(60)), []),
        ("61 行", done(long_entry(61)), [("M07", ENTRY_LINE)]),
    ]


SIX_CHAPTERS = [("章%d" % i, "x\n" * 380 + ENTRY) for i in range(6)]
LONG_CHAPTER = "x\n" * 401


class TestM08(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M08", "warning"
    CASES = [
        ("体量正常", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", ENTRY))}, []),
        ("单章超过 400 行", {"记忆/经验记忆.md": kitpath.memory_md(("长章", LONG_CHAPTER))},
         [("M08", kitpath.line_of(kitpath.memory_md(("长章", LONG_CHAPTER)), "## 长章"))]),
        ("全文超过 2000 行", {"记忆/经验记忆.md": kitpath.memory_md(*SIX_CHAPTERS)}, [("M08", None)]),
        ("上限可配", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", "x\n" * 30))},
         [("M08", kitpath.line_of(kitpath.memory_md(("开发经验", "")), "## 开发经验"))],
         {"limits": {"memory_chapter_lines": 20}}),
    ]


class TestM09(unittest.TestCase):
    def project(self, git=False):
        root = kitpath.make_project({"记忆/草稿本.md": "临时\n"}, git=git)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_not_a_git_repo_is_skipped(self):
        self.assertEqual(doc_lint.lint_project(self.project(), only={"M09"})["findings"], [])

    def test_tracked_draft_is_error(self):
        root = self.project(git=True)
        kitpath.git("add", "-A", cwd=root)
        kitpath.git("commit", "-qm", "init", cwd=root)
        found = doc_lint.lint_project(root, only={"M09"})["findings"]
        self.assertEqual(rule_hits(found), [("M09", None)])
        self.assertEqual(found[0]["level"], "error")

    def test_untracked_and_not_ignored_is_warning(self):
        found = doc_lint.lint_project(self.project(git=True), only={"M09"})["findings"]
        self.assertEqual([(f["rule"], f["level"]) for f in found], [("M09", "warning")])

    def test_ignored_draft_is_clean(self):
        root = self.project(git=True)
        with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("docs/开发文档/记忆/草稿本.md\n")
        self.assertEqual(doc_lint.lint_project(root, only={"M09"})["findings"], [])


CHECK_DOC = """# application.cpp 代码检查

## 决策项汇总

| 问题编号 | 问题 | 用户决定 |
| --- | --- | --- |
| N1 | 是否修 | 待定 |
| STM32 | 中断里的行为另议 |  |
- N9：是否处理未用参数

### N1 缺少判空（中）【待决策】

### N2 未用参数（低）【已修复（2026-11-30）】
"""


class TestC01(unittest.TestCase):
    def findings(self, text):
        root = kitpath.make_project({"代码检查/src/x.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root, only={"C01"})["findings"]

    def test_duplicate_number_is_error(self):
        text = CHECK_DOC + "\n### N1 重复编号（低）【待决策】\n"
        found = self.findings(text)
        self.assertEqual(rule_hits(found), [("C01", kitpath.line_of(text, "重复编号"))])
        self.assertEqual(found[0]["level"], "error")

    def test_distinct_numbers_are_clean(self):
        self.assertEqual(self.findings(CHECK_DOC), [])


class TestC02(unittest.TestCase):
    def findings(self, text):
        root = kitpath.make_project({"代码检查/src/x.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root, only={"C02"})["findings"]

    def test_reference_to_missing_number_is_warning(self):
        text = CHECK_DOC.replace("| STM32 | 中断里的行为另议 |  |", "| N3 | 另一件事 | 待定 |")
        found = self.findings(text)
        self.assertEqual(rule_hits(found),
                         [("C02", kitpath.line_of(text, "| N3 |")), ("C02", kitpath.line_of(text, "- N9："))])
        self.assertEqual({f["level"] for f in found}, {"warning"})

    def test_existing_number_and_plain_words_are_clean(self):
        text = CHECK_DOC.replace("- N9：是否处理未用参数", "- N2：是否处理未用参数")
        self.assertEqual(self.findings(text), [])

    def test_alignment_separator_row_is_skipped(self):
        text = (CHECK_DOC.replace("- N9：是否处理未用参数", "- N2：是否处理未用参数")
                .replace("| --- | --- | --- |", "|:---|:---:|---:|"))
        self.assertEqual(self.findings(text), [])

    def test_mentions_outside_leading_positions_are_ignored(self):
        text = CHECK_DOC.replace("### N1 缺少判空（中）【待决策】",
                                 "### N1 缺少判空（中）【待决策】\n\n关联 N9 与 STM32。")
        self.assertEqual(rule_hits(self.findings(text)), [("C02", kitpath.line_of(text, "- N9："))])


class TestCli(unittest.TestCase):
    def setUp(self):
        self.root = kitpath.make_project({"index.md": "[a](b.md)\n[c](缺失.md)\n", "b.md": "# b\n"}, git=True)

    def tearDown(self):
        shutil.rmtree(self.root, True)

    def test_file_option_checks_only_given_files(self):
        code, out, _ = run_cli(["--root", self.root, "--file", kitpath.doc_path(self.root, "b.md")])
        self.assertEqual((code, "L01" in out), (0, False))
        code, out, _ = run_cli(["--root", self.root, "--file", kitpath.doc_path(self.root, "index.md")])
        self.assertEqual((code, out.count("[L01 error]")), (1, 1))

    def test_staged_option_checks_only_staged_docs(self):
        kitpath.git("add", "docs/开发文档/b.md", cwd=self.root)
        code, out, _ = run_cli(["--root", self.root, "--staged"])
        self.assertEqual((code, "L01" in out), (0, False))
        kitpath.git("add", "docs/开发文档/index.md", cwd=self.root)
        code, out, _ = run_cli(["--root", self.root, "--staged"])
        self.assertEqual((code, "L01" in out), (1, True))

    def test_staged_outside_git_is_usage_error(self):
        root = kitpath.make_project({"index.md": "# x\n"})
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(run_cli(["--root", root, "--staged"])[0], 2)

    def test_file_and_staged_are_mutually_exclusive(self):
        code, _out, _err = run_cli(["--root", self.root, "--file",
                                    kitpath.doc_path(self.root, "index.md"), "--staged"])
        self.assertEqual(code, 2)

    def test_git_command_failure_is_reported(self):
        with mock.patch.object(doc_lint, "git_output", return_value=(127, "", "")):
            code, _out, err = run_cli(["--root", self.root, "--staged"])
        self.assertEqual(code, 2)
        self.assertIn("无法获取 git 暂存列表", err)

    def test_git_output_keeps_stderr(self):
        non_repo = kitpath.make_project({})
        self.addCleanup(shutil.rmtree, non_repo, True)
        code, _out, err = doc_lint.git_output(non_repo, "rev-parse", "--is-inside-work-tree")
        self.assertNotEqual(code, 0)
        self.assertTrue(err.strip())

    def test_not_a_repo_is_distinguished_from_git_failure(self):
        not_repo = (128, "", "fatal: not a git repository (or any of the parent directories): .git")
        with mock.patch.object(doc_lint, "git_output", return_value=not_repo):
            self.assertIsNone(doc_lint.staged_docs(self.root))
        broken = (128, "", "fatal: detected dubious ownership in repository at '/x'")
        with mock.patch.object(doc_lint, "git_output", return_value=broken):
            with self.assertRaises(doc_lint.GitCommandError) as raised:
                doc_lint.staged_docs(self.root)
        self.assertIn("dubious ownership", str(raised.exception))

    def test_empty_show_toplevel_is_not_reported_as_exit_zero_failure(self):
        responses = {("rev-parse", "--is-inside-work-tree"): (0, "true\n", ""),
                     ("rev-parse", "--show-toplevel"): (0, "", "")}
        with mock.patch.object(doc_lint, "git_output",
                               side_effect=lambda root, *args: responses[args]):
            with self.assertRaises(doc_lint.GitCommandError) as raised:
                doc_lint.staged_docs(self.root)
        self.assertNotIn("退出码 0", str(raised.exception))

    def test_write_baseline_failure_exits_2(self):
        root = kitpath.make_project({"index.md": "# x\n"})
        self.addCleanup(shutil.rmtree, root, True)
        os.makedirs(os.path.join(root, "tools"))          # 占住基线目录的位置
        with open(os.path.join(root, "tools", "doc_kit"), "w", encoding="utf-8") as fh:
            fh.write("x")
        code, _out, err = run_cli(["--root", root, "--write-baseline"])
        self.assertEqual(code, 2)
        self.assertIn("基线", err)

    def test_file_outside_docs_root_gets_stderr_hint(self):
        outside = os.path.join(self.root, "外部.md")
        with open(outside, "w", encoding="utf-8") as fh:
            fh.write("# x\n")
        code, _out, err = run_cli(["--root", self.root, "--file", outside])
        self.assertEqual(code, 0)
        self.assertIn("不在文档根下", err)

    def test_init_config_writes_defaults_once(self):
        root = kitpath.make_project({"index.md": "# x\n"})
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(run_cli(["init-config", "--root", root])[0], 0)
        path = os.path.join(root, "tools", "doc_kit", "config.json")
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["limits"]["index_line_chars"], 200)
        self.assertEqual(run_cli(["init-config", "--root", root])[0], 2)        # 已存在：不覆盖

    def test_windows_style_path_is_normalized(self):
        backslashed = kitpath.doc_path(self.root, "index.md").replace(os.sep, "\\")
        self.assertEqual(kitpath.hits(doc_lint.lint_files(self.root, [backslashed])), [("L01", 2)])

    def test_non_md_file_is_skipped(self):
        res = doc_lint.lint_files(self.root, [os.path.join(self.root, ".git", "config")])
        self.assertEqual(res["findings"], [])

    def test_kit_config_matches_defaults(self):
        """本仓库配置除自举项外必须与产品默认值一致。

        自举项有两处，且都只属于本仓库、不会随安装写进用户项目：
        - `flow.modules` 启用模块映射（产品默认空列表）；
        - `guard.ignore` 去掉 `tools/doc_kit/**`，让进度守卫与 flow 看到套件自身
          代码的改动（产品默认忽略整个套件目录）。
        其余键仍要求逐项相等，防止升级时默认配置漂移。
        """
        self.assertTrue(os.path.isfile(
            os.path.join(kitpath.KIT_ROOT, "tools", "doc_kit", "config.json")))
        config = doc_common.load_config(kitpath.KIT_ROOT)
        default = doc_common.default_config()
        self.assertTrue(config["flow"]["modules"])
        self.assertNotIn("tools/doc_kit/**", config["guard"]["ignore"])
        config["flow"]["modules"] = []
        config["guard"]["ignore"] = default["guard"]["ignore"]
        self.assertEqual(config, default)


# 英文剖面的自洽夹具：index 链接两份记忆，experience 四必备章齐全且 Contents
# 里有主题章节锚点，progress 的 Completed 下有一条半角括号条目。三份文档只
# 用英文路径与英文标题，用来验证规则确实按剖面取值，而不是碰巧放过中文。
INDEX_EN = """# Documentation

- [Experience](memory/experience.md)
- [Progress](memory/progress.md)
"""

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

PROGRESS_EN = """# Progress

## In progress

None.

## Planned

None.

## Completed

- 5 (2026-12-10) **Title**
  **Conclusion**: done.
"""

INDEX_ZH = """# 入口

- [经验](记忆/经验记忆.md)
- [进度](记忆/进度记忆.md)
"""


class TestConsoleEncoding(unittest.TestCase):
    """命令行在非 UTF-8 控制台（Windows cp1252）上打印中文不能崩。"""

    def test_cp1252_console_does_not_crash(self):
        root = kitpath.make_project({"index.md": "# 入口\n\n[缺失](没有.md)\n"}, git=False)
        self.addCleanup(shutil.rmtree, root, True)
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        proc = subprocess.run(
            [sys.executable, os.path.join(kitpath.KIT_ROOT, "tools", "doc_kit", "doc_lint.py"),
             "--root", root],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.assertEqual(proc.returncode, 1, proc.stderr.decode("utf-8", "replace"))
        self.assertNotIn(b"UnicodeEncodeError", proc.stderr)


class TestEnglishProfile(unittest.TestCase):
    """英文语言剖面：骨架、记忆章节、条目格式与检查范围都按英文取值。"""

    def _english_project(self):
        files = {"index.md": INDEX_EN, "memory/experience.md": EXPERIENCE_EN,
                 "memory/progress.md": PROGRESS_EN}
        root = kitpath.make_project(files, {"language": "en", "docs_root": "docs"})
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_en_profile_s01_uses_english_skeleton(self):
        # index / experience / progress 三份英文骨架都在，S01 不再报中文骨架缺失
        # 的 error；其余骨架文档缺失只是 warning（不是 error）。
        result = doc_lint.lint_project(self._english_project())
        errors = [finding for finding in result["findings"] if finding["level"] == "error"]
        self.assertEqual(errors, [])

    def test_en_profile_rules_are_not_skipped(self):
        # 正控：故意破坏英文结构，每条规则都必须在英文路径上命中，证明规则
        # 真的按剖面找到了英文文件，而不是「文件没被识别，所以没报错」。
        broken = {
            "S02": EXPERIENCE_EN.replace("## User settings", "## Other settings"),
            "S03": PROGRESS_EN.replace("## Planned", "## Later"),
            "M01": EXPERIENCE_EN.replace("- 2026-12-10:", "- not a date:"),
            "M03": EXPERIENCE_EN.replace(
                "- [Development experience](#development-experience)\n", ""),
            "M05": PROGRESS_EN + "- 5 (2026-12-11) **Duplicate**\n"
                   "  **Conclusion**: duplicate number.\n",
        }
        for rule, experience_or_progress in broken.items():
            with self.subTest(rule):
                if rule.startswith("M05") or rule == "S03":
                    files = {"index.md": INDEX_EN, "memory/experience.md": EXPERIENCE_EN,
                             "memory/progress.md": experience_or_progress}
                else:
                    files = {"index.md": INDEX_EN,
                             "memory/experience.md": experience_or_progress,
                             "memory/progress.md": PROGRESS_EN}
                root = kitpath.make_project(files, {"language": "en", "docs_root": "docs"})
                self.addCleanup(shutil.rmtree, root, True)
                result = doc_lint.lint_project(root, only={rule})
                self.assertTrue(result["findings"], "%s 没有在英文剖面上命中" % rule)

    def test_en_profile_clean_fixture_has_no_findings(self):
        # 净夹具：结构齐全时上述规则都不应报任何问题（含 M05 不把英文条目
        # 误判成旧写法）。
        result = doc_lint.lint_project(self._english_project())
        by_rule = {}
        for finding in result["findings"]:
            by_rule.setdefault(finding["rule"], []).append(finding)
        for rule in ("S02", "S03", "M01", "M03", "M05"):
            self.assertNotIn(rule, by_rule, by_rule.get(rule))

    def test_zh_structure_still_uses_chinese_paths(self):
        # 中文项目继续按中文路径与中文章节识别；语言剖面化不能改变中文行为。
        files = {"index.md": INDEX_ZH,
                 "记忆/经验记忆.md": kitpath.memory_md(),
                 "记忆/进度记忆.md": kitpath.progress_md(kitpath.entry(5))}
        root = kitpath.make_project(files)
        self.addCleanup(shutil.rmtree, root, True)
        result = doc_lint.lint_project(root)
        errors = [finding for finding in result["findings"] if finding["level"] == "error"]
        self.assertEqual(errors, [])


class TestMessages(unittest.TestCase):
    """规则、报告与 CLI 的消息都走双语目录：英文版本存在且不含 CJK。"""

    def test_all_lint_messages_have_english(self):
        import messages
        for key in messages.MESSAGES:
            if not key.startswith("lint."):
                continue
            with self.subTest(key):
                zh = messages.t(key, "zh")
                en = messages.t(key, "en")
                self.assertTrue(zh)
                self.assertTrue(en)
                self.assertNotRegex(en, r"[\u4e00-\u9fff]")

    def test_format_text_uses_language(self):
        result = {"errors": 0, "warnings": 0, "suppressed": 0, "findings": []}
        self.assertTrue(doc_lint.format_text(result, language="en").startswith("Summary:"))
        self.assertTrue(doc_lint.format_text(result).startswith("汇总："))

    def test_unknown_rule_error_is_english(self):
        root = kitpath.make_project({}, config={"language": "en", "docs_root": "docs"})
        self.addCleanup(shutil.rmtree, root, True)
        with self.assertRaises(doc_common.ConfigError) as cm:
            doc_lint.lint_project(root, only={"ZZ"})
        self.assertIn("Unknown rule id", str(cm.exception))
        self.assertNotRegex(str(cm.exception), r"[\u4e00-\u9fff]")

class TestPerformance(unittest.TestCase):
    ROOT = os.environ.get("DOC_KIT_PERF_ROOT")     # 指向 IOTEG_HPM 根目录时才跑，见 Step 5

    def test_full_run_under_5s_and_single_file_under_1s(self):
        if not self.ROOT:
            self.skipTest("没有设置 DOC_KIT_PERF_ROOT")
        import time
        start = time.time()
        res = doc_lint.lint_project(self.ROOT)
        elapsed = time.time() - start
        self.assertGreater(len(res["findings"]), 0)
        self.assertLess(elapsed, 5.0)
        target = os.path.join(self.ROOT, "docs", "开发文档", "记忆", "进度记忆.md")
        start = time.time()
        doc_lint.lint_files(self.ROOT, [target])
        self.assertLess(time.time() - start, 1.0)


class TestGitTimeout(unittest.TestCase):
    def test_git_timeout_returns_failure_code(self):
        """git 卡住时要按命令失败返回，而不是让 CLI 无限等待。"""
        with mock.patch("subprocess.run",
                        side_effect=subprocess.TimeoutExpired(["git"], 1)):
            code, out, _err = doc_lint.git_output("/tmp")
        self.assertEqual((code, out), (124, ""))


class TestFindChapterPublic(unittest.TestCase):
    def test_find_chapter_is_public(self):
        """hooks 不应依赖 doc_lint 的私有章节查找函数。"""
        text = "## 主题路由表（按场景跳转）\n\n正文\n"
        found = doc_lint.find_chapter(text, "主题路由表")
        self.assertEqual(found[0], "主题路由表（按场景跳转）")
        self.assertIsNotNone(found[2])
