"""12 个 SKILL.md 的结构测试。

钉住设计 5.5 的约定：frontmatter 只有 name / description、description
原词包含用户的触发说法、正文指回项目文档而不抄写规则、写明各自的边界、
正文精简可移植、不出现来源项目的具体值。这些用例在任务 3~9 写 skill
之前全部失败，写完一个就绿一个。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import install  # noqa: E402
import test_templates as tpl  # noqa: E402

SKILL_DIR = os.path.join(kitpath.KIT_ROOT, ".claude", "skills")

# 设计 5.5「触发」一列里用户的说法：description 里必须能原词搜到
TRIGGERS = {
    "doc-kit-init": ["初始化文档套件", "填写项目约定"],
    "doc-kit-sync": ["同步进度", "更新进度记忆", "记录一下进度"],
    "doc-kit-memory": ["记一下这条经验", "这是用户设定", "以后都", "这个坑记下来"],
    "doc-kit-organize": ["整理记忆", "记忆整理", "整理一下记忆"],
    "doc-kit-check": ["检查一下", "代码检查", "按规则检查", "复检"],
    "doc-kit-audit": ["审核一下文档", "文档审核", "设计文档和代码对不对得上"],
    "doc-kit-task": ["建个任务文档", "把这个需求写成任务", "错误修正记录"],
    "doc-kit-plan": ["写实施计划", "把任务拆成计划", "导入计划", "计划关联任务"],
    "doc-kit-resume": ["恢复工作", "接着上次", "上次做到哪", "恢复会话"],
    "doc-kit-i18n": ["改一下英文资产", "同步英文", "双语同步", "检查英文骨架", "i18n"],
    "doc-kit-triage": ["分流 lint 发现", "哪些要修", "处理基线", "存量问题怎么办", "triage"],
    "doc-kit-release": ["发版", "发布新版本", "升版本号", "写更新说明", "打 tag"],
}

# 正文必须指回的项目文档与脚本（规则与清单的唯一来源在项目文档里，skill 不抄）
POINTS_BACK = {
    "doc-kit-init": ["文档根", "约定", "CLAUDE.md", "doc_symbols.json", "write-baseline"],
    "doc-kit-sync": ["文档根", "正在执行", "已执行", "index.md", "doc_lint.py"],
    "doc-kit-memory": ["文档根", "经验记忆", "目录索引", "主题路由表", "AGENTS.md"],
    "doc-kit-organize": ["文档根", "AGENTS.md", "草稿本", "核对"],
    "doc-kit-check": ["文档根", "代码检查/index.md", "规范/代码规范.md", "决策项汇总"],
    "doc-kit-audit": ["文档根", "规范/文档审核.md", "doc_symbols.py", "文档审核报告_"],
    "doc-kit-task": ["文档根", "任务列表/index.md", "错误修正/index.md", "doc-kit-sync", "正在执行"],
    "doc-kit-plan": ["任务列表/index.md", "superpowers:writing-plans", "plans/", "双向链接"],
    "doc-kit-resume": ["进度记忆", "经验记忆", "任务列表/index.md", "plans/"],
    "doc-kit-i18n": ["kit/**/en", "messages.py", "allowlist", "doc_lint.py"],
    "doc-kit-triage": ["doc_lint.py", "--write-baseline", "基线"],
    "doc-kit-release": ["VERSION", "CHANGELOG.md", "release.yml", "doc_lint.py"],
}

# 设计 5.5 给每个 skill 划的边界：正文里必须写明
BOUNDARIES = {
    "doc-kit-init": ["4 问", "不替项目写"],
    "doc-kit-sync": ["不提交", "临时任务"],
    "doc-kit-memory": ["合并", "用户设定"],
    "doc-kit-organize": ["核对"],
    "doc-kit-check": ["只记录", "逐项", "反向验证"],
    "doc-kit-audit": ["符号校验", "doc-kit-sync"],
    "doc-kit-task": ["复制", "现有最大序号", "是否现在开工"],
    "doc-kit-plan": ["不替代", "双向链接"],
    "doc-kit-resume": ["只读", "不替用户"],
    "doc-kit-i18n": ["不翻译", "只动套件源"],
    "doc-kit-triage": ["替用户决定", "不自动提交"],
    "doc-kit-release": ["单独征得", "不自动提交"],
}


def skill_text(name):
    """读某个 skill 的 SKILL.md 全文。

    :param name: skill 目录名（install.SKILLS 里的一个）
    :return: 文件文本
    """
    with open(os.path.join(SKILL_DIR, name, "SKILL.md"), encoding="utf-8") as fh:
        return fh.read()


def split_skill(text):
    """(frontmatter 的键值字典, 正文)。frontmatter 的值都写成单行。

    :param text: SKILL.md 全文
    :return: 二元组，第一项是 frontmatter 键值字典，第二项是第二个 `---` 之后的正文
    """
    lines = text.split("\n")
    assert lines[0] == "---", "第一行必须是 ---"
    end = lines.index("---", 1)
    meta = dict(line.split(":", 1) for line in lines[1:end] if line.strip())
    return {key: value.strip() for key, value in meta.items()}, "\n".join(lines[end + 1:])


class TestSkillFiles(unittest.TestCase):
    """9 个 skill 文件的存在性、frontmatter、触发词、指回、边界与精简度。"""

    def test_all_skills_exist(self):
        """skills 目录下恰好是 install.SKILLS 里的 12 个目录，每个都有 SKILL.md。"""
        self.assertEqual(sorted(os.listdir(SKILL_DIR)), sorted(install.SKILLS))
        for name in install.SKILLS:
            self.assertTrue(os.path.isfile(os.path.join(SKILL_DIR, name, "SKILL.md")), name)

    def test_tables_cover_all_skills(self):
        """触发词、指回、边界三张表的键集合都等于 install.SKILLS，避免漏测某个 skill。"""
        expected = set(install.SKILLS)
        self.assertEqual(set(TRIGGERS), expected)
        self.assertEqual(set(POINTS_BACK), expected)
        self.assertEqual(set(BOUNDARIES), expected)

    def test_frontmatter(self):
        """frontmatter 只有 name / description；name 是 doc-kit-小写字母；description 以「用于」开头且不超 1024 字符。"""
        for name in install.SKILLS:
            with self.subTest(name):
                text = skill_text(name)
                meta, body = split_skill(text)
                self.assertEqual(list(meta), ["name", "description"])
                self.assertEqual(meta["name"], name)
                self.assertTrue(re.fullmatch(r"doc-kit-[a-z0-9]+", name))
                self.assertTrue(meta["description"].startswith("用于"), meta["description"])
                self.assertLessEqual(len(meta["description"]), 1024)
                self.assertLessEqual(len(text.split("---", 2)[1]), 1024)   # 整个 frontmatter，不只是 description
                self.assertTrue(body.strip())

    def test_description_names_the_triggers(self):
        """description 原词包含设计 5.5 列出的用户触发说法。"""
        for name, phrases in TRIGGERS.items():
            with self.subTest(name):
                description = split_skill(skill_text(name))[0]["description"]
                for phrase in phrases:
                    self.assertIn(phrase, description, name)

    def test_body_points_back_to_project_documents(self):
        """正文指回项目文档、脚本与索引，而不是抄写规则。"""
        for name, needles in POINTS_BACK.items():
            with self.subTest(name):
                body = split_skill(skill_text(name))[1]
                for needle in needles:
                    self.assertIn(needle, body, name)

    def test_boundaries_are_stated(self):
        """正文写明设计 5.5 给该 skill 划的边界。"""
        for name, needles in BOUNDARIES.items():
            with self.subTest(name):
                body = split_skill(skill_text(name))[1]
                for needle in needles:
                    self.assertIn(needle, body, name)

    def test_body_is_lean_and_portable(self):
        """正文不超过 150 行，不写死默认文档根，不含模板占位符，不抄规则 / 检查清单。"""
        for name in install.SKILLS:
            with self.subTest(name):
                body = split_skill(skill_text(name))[1]
                self.assertLessEqual(len(body.splitlines()), 150)
                self.assertNotIn("docs/开发文档", body)          # 文档根可配：从 AGENTS.md 或 config.json 读
                self.assertNotIn("{{", body)                      # skill 不是模板
                self.assertIsNone(re.search(r"(?m)^#{1,4} .*(规则清单|检查清单)", body))   # 清单不抄

    def test_no_source_values(self):
        """skill 里不出现来源项目的具体值（项目名、主机、人员、内部路径）。"""
        for name in install.SKILLS:
            with self.subTest(name):
                text = skill_text(name)
                for needle in tpl.SOURCE_ONLY:
                    self.assertNotIn(needle, text, "%s 里出现了来源项目的值：%s" % (name, needle))
                self.assertIsNone(tpl.EMAIL_RE.search(text), name)


EN_TRIGGERS = {
    "doc-kit-init": ["initialize the documentation kit", "fill in project conventions"],
    "doc-kit-sync": ["sync progress", "update progress memory", "record progress"],
    "doc-kit-memory": ["remember this lesson", "this is a user setting", "from now on",
                   "note this pitfall"],
    "doc-kit-organize": ["organize memory", "tidy the memory"],
    "doc-kit-check": ["check this code", "code review", "check against the rules", "re-check"],
    "doc-kit-audit": ["audit the documentation", "docs audit", "design docs match the code"],
    "doc-kit-task": ["create a task document", "turn this request into a task", "bug-fix record"],
    "doc-kit-plan": ["write an implementation plan", "turn this task into a plan",
                      "import a plan", "link the plan to the task"],
    "doc-kit-resume": ["resume work", "pick up where we left off",
                        "where did we leave off", "resume the session"],
    "doc-kit-i18n": ["update the English assets", "sync English", "bilingual sync",
                 "check the English skeleton", "i18n"],
    "doc-kit-triage": ["triage lint findings", "which ones must we fix", "handle the baseline",
                   "what about existing issues", "triage"],
    "doc-kit-release": ["cut a release", "publish a new version", "bump the version",
                        "write release notes", "tag it"],
}
EN_SKILL_DIR = os.path.join(kitpath.KIT_ROOT, "kit", "skills", "en")


class TestEnglishSkills(unittest.TestCase):
    """英文 skill 与中文一一对应：同名、Use when 描述、触发词、无 CJK、精简。"""

    def text(self, name):
        with open(os.path.join(EN_SKILL_DIR, name, "SKILL.md"), encoding="utf-8") as fh:
            return fh.read()

    def test_files_match_skill_names(self):
        self.assertEqual(sorted(os.listdir(EN_SKILL_DIR)), sorted(install.SKILLS))

    def test_frontmatter_and_triggers(self):
        for name in install.SKILLS:
            with self.subTest(name):
                meta, body = split_skill(self.text(name))
                self.assertEqual(list(meta), ["name", "description"])
                self.assertEqual(meta["name"], name)
                self.assertTrue(meta["description"].startswith("Use when "), name)
                for phrase in EN_TRIGGERS[name]:
                    self.assertIn(phrase, meta["description"], name)
                self.assertTrue(body.strip())

    def test_no_cjk_and_no_chinese_paths(self):
        for name in install.SKILLS:
            with self.subTest(name):
                text = self.text(name)
                self.assertIsNone(re.search(r"[\u4e00-\u9fff]", text), name)
                self.assertNotIn("docs/开发文档", text)
                self.assertNotIn("{{", text)

    def test_body_is_lean(self):
        for name in install.SKILLS:
            with self.subTest(name):
                body = split_skill(self.text(name))[1]
                self.assertLessEqual(len(body.splitlines()), 150, name)
