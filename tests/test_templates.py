"""模板与安装器的结构测试。

本文件还向后面的任务提供公共测试辅助（常量与 read / kit_files），
其它测试文件按同样的方式引入 kitpath 后即可复用。
"""
import os
import re
import shutil
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402
import doc_common  # noqa: E402
import doc_lint  # noqa: E402
import install  # noqa: E402

KIT = kitpath.KIT_ROOT
AGENTS_DIR = os.path.join(KIT, "kit", "agents", "zh")
CORE = os.path.join(AGENTS_DIR, "core.md")
# 以下路径与常量在任务 2、3、5、6 里追加用例时使用
CONVENTIONS = os.path.join(AGENTS_DIR, "conventions.md")
CLAUDE_TMPL = os.path.join(AGENTS_DIR, "CLAUDE.md.tmpl")
GITIGNORE = os.path.join(AGENTS_DIR, "gitignore.txt")
PRESETS = os.path.join(KIT, "kit", "presets")
SKELETON = os.path.join(KIT, "kit", "docs", "zh")
CONVENTION_SECTIONS = ["注释模板", "代码格式化", "构建与测试", "git 提交格式", "版本与更新说明",
                       "平台执行规范", "临时目录"]
CHAPTERS = ["基本规则", "文档体系", "经验记忆", "状态进度记录", "草稿本", "整理记忆", "任务流程", "工具", "钩子"]

# 来源项目的具体值，模板里一个都不许出现（设计 1.4 的反目标）
SOURCE_ONLY = ("HPM", "STM32", "IOTEG", "Compilers", "192.168.", "10.22.22.22", "LiteOS", "FreeRTOS", "SEGGER",
               "Platform.sh", "exa-web", "deepsee", "CXS", "Four-Faith")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
TODO = "<!-- TODO(doc-init) -->待填写"


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def kit_files(*parts):
    """kit/ 下（或它的某个子目录下）的全部文件：相对套件根、用 / 分隔、已排序。"""
    found = []
    for folder, _dirs, names in os.walk(os.path.join(KIT, *parts)):
        found += [os.path.relpath(os.path.join(folder, name), KIT).replace(os.sep, "/") for name in names]
    return sorted(found)


class TestCore(unittest.TestCase):
    def test_chapters_in_order(self):
        self.assertEqual(re.findall(r"^## (.+?)\s*$", read(CORE), flags=re.M), CHAPTERS)

    def test_ten_rules_in_order(self):
        numbers = [int(n) for n in re.findall(r"^### 规则 (\d+)：", read(CORE), flags=re.M)]
        self.assertEqual(numbers, list(range(1, 11)))

    def test_stays_within_budget(self):
        self.assertLessEqual(len(read(CORE).splitlines()), 200)

    def test_paths_use_the_docs_root_placeholder(self):
        text = read(CORE)
        for rel in ("index.md", "记忆/进度记忆.md", "记忆/经验记忆.md", "记忆/草稿本.md"):
            self.assertIn("{{DOCS_ROOT}}/" + rel, text)
        self.assertNotIn("docs/开发文档", text)          # 文档根可配，不能写死

    def test_tools_and_hooks_chapters(self):
        text = read(CORE)
        for name in ("doc-kit-init", "doc-kit-sync", "doc-kit-memory", "doc-kit-organize", "doc-kit-check", "doc-kit-audit", "doc-kit-task",
                     "doc_lint.py", "doc_symbols.py", "DOC_KIT_HOOKS"):
            self.assertIn(name, text)

    def test_keeps_the_generic_sentences(self):
        text = read(CORE)
        for needle in ("请优先使用中文进行思考和推理", "重试策略", "暴露冲突", "时间充足，不要着急",
                       "禁止自动提交", "不要超过 5 个", "当前环境可用的联网搜索工具"):
            self.assertIn(needle, text)

    def test_project_specific_parts_moved_out(self):
        text = read(CORE)
        self.assertNotIn("@author", text)                 # Doxygen 模板在约定区
        self.assertIn("项目约定", text)                    # 核心里指回约定区
        for moved in ("Invoke-Expression", "-LiteralPath", "[M:<模块/任务>]", "make_linux.sh", "build_linux.sh"):
            self.assertNotIn(moved, text)

    def test_progress_entry_format_is_the_unified_one(self):
        text = read(CORE)
        self.assertIn("- N（YYYY-MM-DD）**一句话标题**", text)
        self.assertIn("> [验收]", text)
        self.assertNotIn("<序号> <日期>：", text)          # 旧的「已执行」写法不再出现


class TestNoSourceValues(unittest.TestCase):
    # 本任务提交时 kit/ 里只有 core.md、install.py 尚不存在：现在只扫描 core.md，
    # 从任务 2 起扫描范围扩展到其它模板与安装器；最终修复波再加上 skills 与
    # 套件 README（文件还不存在就跳过，计划 4 写完 skills 后自动纳入扫描）。
    def test_templates_and_installer(self):
        paths = kit_files("kit") + kit_files(".claude", "skills") + ["install.py", "README.md"]
        scanned = 0
        for rel in paths:
            path = os.path.join(KIT, *rel.split("/"))
            if not os.path.exists(path):
                continue
            scanned += 1
            text = read(path)
            for needle in SOURCE_ONLY:
                self.assertNotIn(needle, text, "%s 里出现了来源项目的值：%s" % (rel, needle))
            self.assertIsNone(EMAIL_RE.search(text), "%s 里出现了邮箱地址" % rel)
        self.assertGreater(scanned, 0)                    # 至少扫到 kit/ 下的模板，不能空跑


class TestCoreMatchesSource(unittest.TestCase):
    """「保留原文」的核对：需要环境变量 DOC_KIT_SOURCE_AGENTS 指向来源项目的 AGENTS.md，否则跳过。"""

    SOURCE = os.environ.get("DOC_KIT_SOURCE_AGENTS")
    VERBATIM_RULES = (1, 2, 3, 4, 5, 7, 10)               # 设计 5.3 标「保留原文」的规则

    def section(self, text, number):
        match = re.search(r"^### 规则 %d[：:\s].*?$(.*?)(?=^#{1,3} |\Z)" % number, text, flags=re.M | re.S)
        return match.group(1) if match else ""

    def test_verbatim_rules_are_kept(self):
        if not self.SOURCE:
            self.skipTest("没有设置 DOC_KIT_SOURCE_AGENTS")
        source, core = read(self.SOURCE), read(CORE)
        for number in self.VERBATIM_RULES:
            lines = [line.strip() for line in self.section(source, number).splitlines() if line.strip()]
            self.assertTrue(lines, "来源里找不到规则 %d" % number)
            for line in lines:
                with self.subTest(rule=number, line=line[:30]):
                    self.assertIn(line, self.section(core, number))


def h2(text):
    """文本里围栏代码块之外的二级标题（按出现顺序）。

    逐行扫描：以 ``` 开头的行切换「在围栏内」状态，围栏内的 `## 标题`
    一律跳过（例如审核报告模板这类整段放进围栏的 Markdown 样例）。
    返回 list[str]，每项是标题文字（不含行首的 `## `）。
    """
    titles = []
    in_fence = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^## (.+?)\s*$", line)
        if match:
            titles.append(match.group(1))
    return titles


class TestConventions(unittest.TestCase):
    def test_seven_placeholder_sections(self):
        text = read(CONVENTIONS)
        self.assertEqual(h2(text), CONVENTION_SECTIONS)
        self.assertEqual(text.count(TODO), len(CONVENTION_SECTIONS))
        for section in CONVENTION_SECTIONS:                 # 每个小节里正好一个占位
            body = text.split("## " + section + "\n", 1)[1].split("\n## ", 1)[0]
            self.assertEqual(body.count(TODO), 1, section)

    def test_sections_carry_no_content_of_their_own(self):
        text = read(CONVENTIONS)                           # 除了占位和注释，底稿小节里不放任何正文
        for section in CONVENTION_SECTIONS:
            body = text.split("## " + section + "\n", 1)[1].split("\n## ", 1)[0]
            extra = [line for line in body.split("\n")
                     if line.strip() and line.strip() != TODO and not line.strip().startswith("<!--")]
            self.assertEqual(extra, [], section)


class TestClaudeTemplate(unittest.TestCase):
    def test_sections(self):
        text = read(CLAUDE_TMPL)
        self.assertEqual(h2(text), ["构建与测试速查", "架构速览", "最容易违反的硬约束"])
        self.assertEqual(text.count(TODO), 3)
        self.assertIn("{{项目名}}", text)
        self.assertNotIn("doc-kit:", text)                  # 引用块由安装器插入，模板里不带


class TestGitignoreTemplate(unittest.TestCase):
    def test_single_line(self):
        self.assertEqual(read(GITIGNORE).strip(), "{{DOCS_ROOT}}/记忆/草稿本.md")


class TestScanCoverage(unittest.TestCase):
    def test_kit_files_are_not_empty(self):
        # 从本任务起 kit/ 里已有 core.md 与新增的三个模板；来源值扫描必须真的扫到东西
        self.assertGreater(len(kit_files("kit")), 0)


class TestPresets(unittest.TestCase):
    def test_conventions_fit_the_conventions_area(self):
        names = sorted(os.listdir(PRESETS))
        self.assertEqual(names, ["c-cpp-embedded", "windows-powershell"])
        for name in names:
            text = read(os.path.join(PRESETS, name, "zh", "conventions.md"))
            with self.subTest(name):
                self.assertTrue(h2(text))
                self.assertLessEqual(set(h2(text)), set(CONVENTION_SECTIONS))
                self.assertNotIn(TODO, text)

    def test_cpp_preset_uses_placeholders_for_people_and_company(self):
        text = read(os.path.join(PRESETS, "c-cpp-embedded", "zh", "conventions.md"))
        self.assertEqual(h2(text), ["注释模板", "代码格式化", "git 提交格式", "版本与更新说明"])
        for tag in ("@brief", "@param", "@return", "@file", "@par 修改日志"):
            self.assertIn(tag, text)
        for placeholder in ("<作者>", "<邮箱>", "<公司名>"):
            self.assertIn(placeholder, text)
        self.assertIn("clang-format", text)
        self.assertIn("[M:<模块/任务>]", text)

    def test_cpp_preset_check_rules(self):
        text = read(os.path.join(PRESETS, "c-cpp-embedded", "zh", "check-rules.md"))
        self.assertEqual(re.findall(r"^### (C\d) ", text, flags=re.M), ["C1", "C2", "C3", "C4", "C5", "C6"])
        bodies = re.split(r"^### C\d .+$", text, flags=re.M)[1:]
        self.assertEqual(len(bodies), 6)
        self.assertTrue(all(body.strip() for body in bodies))

    def test_powershell_preset(self):
        text = read(os.path.join(PRESETS, "windows-powershell", "zh", "conventions.md"))
        self.assertEqual(h2(text), ["平台执行规范"])
        for needle in ("-LiteralPath", "-Encoding utf8", "Invoke-Expression", "-WhatIf", "$LASTEXITCODE"):
            self.assertIn(needle, text)

    def test_cpp_preset_claude_extra(self):
        text = read(os.path.join(PRESETS, "c-cpp-embedded", "zh", "claude-extra.md"))
        self.assertEqual(re.findall(r"^### (.+?)\s*$", text, flags=re.M),
                         ["构建与测试速查", "架构速览", "最容易违反的硬约束"])


# 每个骨架文档的二级标题：按前缀匹配，顺序固定，不能多也不能少（设计 5.4 的「固定结构」）
SKELETON_H2 = {
    "概要设计.md": ["系统概述", "模块划分", "关键流程", "数据流", "外部接口"],
    "记忆/草稿本.md": ["临时信息", "临时决策", "用户临时输入"],
    "记忆/经验记忆.md": ["使用说明（先读这里）", "目录索引", "主题路由表（按场景跳转）",
                       "用户设定（优先级最高，冲突时以此为准）"],
    "记忆/进度记忆.md": ["正在执行", "计划执行", "已执行"],
}


def skeleton(rel):
    """骨架文档的绝对路径（rel 相对 kit/docs，用 / 分隔）。"""
    return os.path.join(SKELETON, *rel.split("/"))


class TestSkeletonStructure(unittest.TestCase):
    def test_second_level_headings(self):
        for rel, prefixes in sorted(SKELETON_H2.items()):
            with self.subTest(rel):
                titles = h2(read(skeleton(rel)))
                self.assertEqual(len(titles), len(prefixes), titles)
                for title, prefix in zip(titles, prefixes):
                    self.assertTrue(title.startswith(prefix), "%s 不是以「%s」开头" % (title, prefix))

    def test_first_non_empty_line_is_h1(self):
        for rel in SKELETON_H2:
            with self.subTest(rel):
                self.assertTrue(read(skeleton(rel)).lstrip().startswith("# "), rel)


class TestSkeletonIndex(unittest.TestCase):
    LINKS = ["概要设计.md", "记忆/经验记忆.md", "记忆/进度记忆.md", "详细设计/测试设计/README.md",
             "代码检查/index.md", "任务列表/index.md", "错误修正/index.md", "规范/文档审核.md",
             "规范/代码规范.md", "测试记录/README.md", "资料/"]

    def test_links_to_every_entry_document(self):
        text = read(skeleton("index.md"))
        targets = [doc_lint.split_target(link.target)[0] for link in doc_lint.iter_links(text)]
        for rel in self.LINKS:
            self.assertIn(rel, targets)
        for needle in ("{{项目名}}", "{{文档根}}", "必须同步本索引"):
            self.assertIn(needle, text)


SKELETON_H2.update({
    "详细设计/_模板_模块README.md": ["模块概述", "职责与边界", "接口定义", "数据结构", "流程", "依赖", "测试要点",
                                   "修改日志"],
    "详细设计/测试设计/README.md": ["分层与目录", "编写顺序", "模块索引", "通过准则", "执行入口"],
    "规范/文档审核.md": ["目的", "适用范围", "角色与职责", "输入与输出", "审核流程", "核心检查清单", "跨文档一致性优先级",
                       "问题分级", "结论标准", "报告模板", "阶段门禁", "执行要求", "文档维护"],
    "规范/代码规范.md": ["命名", "注释", "格式", "语言特定规则"],
    "代码检查/src/_模板_代码检查.md": ["状态日志", "检查范围", "检查方法", "当前结论", "高", "中", "低", "修复轮复检",
                                    "已核实可接受（不列为问题）", "回归测试", "决策项汇总"],
})


class TestSkeletonTemplates(unittest.TestCase):
    TEMPLATES = ("详细设计/_模板_模块README.md", "代码检查/src/_模板_代码检查.md")

    def test_dates_are_placeholders(self):
        for rel in self.TEMPLATES:
            with self.subTest(rel):
                text = read(skeleton(rel))
                self.assertIn("<YYYY-MM-DD>", text)              # 复制时要换成真实日期，否则 D01 会报
                self.assertIsNone(re.search(r"\d{4}-\d{2}-\d{2}", text))

    def test_check_template_does_not_occupy_issue_ids(self):
        text = read(skeleton("代码检查/src/_模板_代码检查.md"))
        # check_issue_ids 返回 [(编号, 行号), …]，不是编号字符串列表；空列表 = 示例小节没有占用真实编号（C01）
        self.assertEqual(doc_lint.check_issue_ids(text), [])
        self.assertIn("### <前缀><序号> <标题>（<严重度>）【<状态>】", text)


class TestTaskIndexTemplate(unittest.TestCase):
    """任务索引模板只保留主表，并引导用 flow task 查询而不是 grep / 整篇读。"""

    def test_chinese_template_has_single_view(self):
        text = read(skeleton("任务列表/index.md"))
        for heading in ("### 按实施顺序", "### 按模块", "### 按阶段"):
            self.assertNotIn(heading, text)
        self.assertIn("flow task", text)
        self.assertNotIn("三种视图", text)

    def test_english_template_has_single_view(self):
        path = os.path.join(KIT, "kit", "docs", "en", "tasks", "index.md")
        text = read(path)
        for heading in ("### By implementation order", "### By module", "### By phase"):
            self.assertNotIn(heading, text)
        self.assertIn("flow task", text)
        self.assertNotIn("three views", text)


SKELETON_H2.update({
    "代码检查/index.md": ["纪律", "规则清单", "需要进行复检", "检查结果"],
    "任务列表/index.md": ["命名与证据目录", "任务导航"],
    "错误修正/index.md": ["命名与证据目录", "问题文档模板", "问题记录表"],
    "测试记录/README.md": ["记录文件表", "总体进展", "环境信息", "测试入口"],
})


class TestSkeletonCheckIndex(unittest.TestCase):
    def test_generic_rules_then_the_preset_marker(self):
        text = read(skeleton("代码检查/index.md"))
        self.assertEqual(re.findall(r"^### (G\d) ", text, flags=re.M), ["G%d" % n for n in range(1, 9)])
        self.assertEqual(text.count("<!-- doc-kit:preset-check-rules -->"), 1)
        self.assertLess(text.index("### G8 "), text.index("<!-- doc-kit:preset-check-rules -->"))


class TestSkeletonDirectories(unittest.TestCase):
    def test_test_records_link_to_each_other(self):
        text = read(skeleton("测试记录/README.md"))
        targets = [doc_lint.split_target(link.target)[0] for link in doc_lint.iter_links(text)]
        for name in ("测试日志.md", "用例执行记录.md", "缺陷与异常.md", "测试报告.md"):
            self.assertIn(name, targets)

    def test_gitkeep_placeholders_are_empty(self):
        keeps = [p for p in doc_common.SKELETON_FILES if p.endswith(".gitkeep")]
        self.assertEqual(len(keeps), 6)
        for rel in keeps:
            self.assertEqual(read(skeleton(rel)), "")


def rendered(text):
    """骨架文档安装后的样子：安装器的 render_template 做的就是这三步替换。"""
    for key, value in (("{{项目名}}", "示例项目"), ("{{PROJECT_NAME}}", "示例项目"),
                       ("{{文档根}}", kitpath.DOCS), ("{{DOCS_ROOT}}", kitpath.DOCS)):
        text = text.replace(key, value)
    return text


class TestSkeletonRendered(unittest.TestCase):
    def test_file_list_matches_the_skeleton_constant(self):
        self.assertEqual(kit_files("kit", "docs", "zh"),
                         sorted("kit/docs/zh/" + p
                                for p in doc_common.profile("zh")["skeleton_files"]))
        self.assertEqual(kit_files("kit", "docs", "en"),
                         sorted("kit/docs/en/" + p
                                for p in doc_common.profile("en")["skeleton_files"]))

    def test_only_the_three_placeholders_are_used(self):
        allowed = {"{{项目名}}", "{{PROJECT_NAME}}", "{{文档根}}", "{{DOCS_ROOT}}"}
        for rel in kit_files("kit"):
            found = set(re.findall(r"\{\{[^{}]*\}\}", read(os.path.join(KIT, *rel.split("/")))))
            self.assertLessEqual(found, allowed, rel)

    def lint(self, files):
        files = dict(files)
        for rel in doc_common.SKELETON_FILES:
            if rel.endswith(".gitkeep"):
                files[rel] = ""          # 安装器（Task 11）装完后的真实状态：空文件
        root = kitpath.make_project(files)
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root)["findings"]

    def test_rendered_skeleton_lints_clean(self):
        files = {rel: rendered(read(skeleton(rel))) for rel in doc_common.SKELETON_FILES if rel.endswith(".md")}
        self.assertEqual(self.lint(files), [])

    def test_templates_pass_lint_when_copied_as_real_documents(self):
        files = {rel: rendered(read(skeleton(rel))) for rel in doc_common.SKELETON_FILES if rel.endswith(".md")}
        for rel, template in (("详细设计/示例模块/README.md", "详细设计/_模板_模块README.md"),
                              ("代码检查/src/示例模块.md", "代码检查/src/_模板_代码检查.md")):
            files[rel] = rendered(read(skeleton(template))).replace("<YYYY-MM-DD>", "2026-11-30")
        files["index.md"] += "\n- [示例模块](详细设计/示例模块/README.md)\n- [示例模块的检查](代码检查/src/示例模块.md)\n"
        self.assertEqual(self.lint(files), [])


class TestEnglishAssets(unittest.TestCase):
    """英文资产与中文一一对应：文件名相同、章节数相同、内容不含 CJK。"""

    EN_AGENTS = os.path.join(KIT, "kit", "agents", "en")
    CJK_RE = re.compile(r"[\u4e00-\u9fff]")

    def test_agent_files_have_the_same_names(self):
        zh = sorted(os.listdir(AGENTS_DIR))
        en = sorted(os.listdir(self.EN_AGENTS))
        self.assertEqual(en, zh)
        for name in zh:
            self.assertFalse(self.CJK_RE.search(read(os.path.join(self.EN_AGENTS, name))), name)

    def test_core_has_ten_rules_and_the_same_chapters(self):
        text = read(os.path.join(self.EN_AGENTS, "core.md"))
        numbers = [int(n) for n in re.findall(r"^### Rule (\d+)[:：]", text, flags=re.M)]
        self.assertEqual(numbers, list(range(1, 11)))
        self.assertEqual(len(re.findall(r"^## (.+?)\s*$", text, flags=re.M)), len(CHAPTERS))

    def test_conventions_are_todo_templates(self):
        text = read(os.path.join(self.EN_AGENTS, "conventions.md"))
        titles = re.findall(r"^## (.+?)\s*$", text, flags=re.M)
        self.assertEqual(titles, ["Comment template", "Code formatting", "Build and test",
                                  "Git commit format", "Version and release notes",
                                  "Platform rules", "Temporary directories"])
        self.assertEqual(text.count("<!-- TODO(doc-init) -->To be filled"), 7)

    def test_presets_have_the_same_files(self):
        for name in ("c-cpp-embedded", "windows-powershell"):
            zh = kit_files("kit", "presets", name, "zh")
            en = kit_files("kit", "presets", name, "en")
            self.assertEqual([rel.split("/")[-1] for rel in en],
                             [rel.split("/")[-1] for rel in zh], name)
            for rel in en:
                self.assertFalse(self.CJK_RE.search(read(os.path.join(KIT, rel))), rel)

    def test_presets_fill_english_conventions(self):
        """英文约定底稿的 To be filled 也要被预设正文替换，不能整块留在 TODO。"""
        text = install.build_conventions(["c-cpp-embedded"], language="en")
        # 预设提供的四节必须被填上；底稿里没有预设片段的章节保留占位。
        for title in ("Comment template", "Code formatting", "Git commit format",
                      "Version and release notes"):
            section = text.split("## " + title, 1)[1].split("\n## ", 1)[0]
            self.assertNotIn("To be filled", section, title)
        self.assertIsNone(re.search(r"[\u4e00-\u9fff]", text))

    def test_claude_reference_body_follows_language(self):
        self.assertEqual(install.claude_ref_body(language="zh"), install.CLAUDE_REF_BODY)
        en = install.claude_ref_body(language="en")
        self.assertIn("@AGENTS.md", en)
        self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en))

    def test_render_template_accepts_both_aliases(self):
        text = install.render_template(
            "{{PROJECT_NAME}}|{{DOCS_ROOT}}|{{项目名}}|{{文档根}}", "proj", "docs")
        self.assertEqual(text, "proj|docs|proj|docs")


EN_HEADINGS = {
    "index.md": ["# Documentation", "## Contents"],
    "overview-design.md": ["# Overview Design"],
    "memory/experience.md": ["# Experience", "## How to use", "## Contents",
                             "## Topic routing", "## User settings",
                             "## Development experience"],
    "memory/progress.md": ["# Progress", "## In progress", "## Planned", "## Completed"],
    "memory/scratchpad.md": ["# Scratchpad"],
    "detailed-design/_template_module-README.md": [
        "# <Module> Design", "## Overview", "## Interfaces", "## Data flow", "## Change log"],
    "detailed-design/test-design/README.md": ["# Test Design"],
    "code-review/index.md": ["# Code Review", "## Rules", "## Results", "## Decisions"],
    "code-review/src/_template_code-review.md": [
        "# Code Review: <Module>", "## Current conclusion", "## Findings",
        "## Decision log", "## Regression baseline"],
    "tasks/index.md": ["# Tasks", "## Naming and evidence", "## Task navigation"],
    "bug-fixes/index.md": ["# Bug Fixes", "## Records"],
    "standards/doc-review.md": ["# Documentation Review", "## Steps", "## Report template"],
    "standards/coding-standards.md": ["# Coding Standards"],
    "test-records/README.md": ["# Test Records", "## Files", "## Overall progress",
                               "## Environment", "## Test entry"],
    "test-records/test-log.md": ["# Test Log"],
    "test-records/case-execution.md": ["# Case Execution"],
    "test-records/defects.md": ["# Defects"],
    "test-records/report.md": ["# Test Report"],
}


class TestEnglishSkeleton(unittest.TestCase):
    """24 份英文骨架：路径与剖面一致、标题按附录 A、无 CJK、装上后 lint 干净。"""

    EN = os.path.join(KIT, "kit", "docs", "en")

    def test_headings_match_appendix_a(self):
        for rel, expected in EN_HEADINGS.items():
            with self.subTest(rel):
                found = re.findall(r"^#{1,2} .+?\s*$", read(os.path.join(self.EN, rel)), flags=re.M)
                self.assertEqual([line.strip() for line in found if line.strip() in expected],
                                 expected)

    def test_test_log_table_columns(self):
        text = read(os.path.join(self.EN, "test-records", "test-log.md"))
        for column in ("Date", "Scope", "Action", "Observation", "Notes"):
            self.assertIn(column, text)

    def test_gitkeep_files_are_empty(self):
        for rel in ("tasks/list/.gitkeep", "tasks/res/.gitkeep", "bug-fixes/list/.gitkeep",
                    "bug-fixes/res/.gitkeep", "test-records/evidence/.gitkeep",
                    "references/.gitkeep"):
            self.assertEqual(read(os.path.join(self.EN, rel)), "", rel)

    def test_no_cjk(self):
        for rel in kit_files("kit", "docs", "en"):
            self.assertFalse(re.search(r"[\u4e00-\u9fff]", read(os.path.join(KIT, rel))), rel)

    def test_rendered_skeleton_lints_clean(self):
        files = {}
        for rel in doc_common.profile("en")["skeleton_files"]:
            path = os.path.join(self.EN, *rel.split("/"))
            files[rel] = "" if rel.endswith(".gitkeep") else rendered(read(path))
        root = kitpath.make_project(files, {"language": "en", "docs_root": "docs"})
        self.addCleanup(shutil.rmtree, root, True)
        result = doc_lint.lint_project(root)
        self.assertEqual(result["findings"], [])
