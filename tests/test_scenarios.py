"""场景测试台自身的测试：种子项目、合格做法与不合格做法。

场景测试台（`tests/skill_scenarios.py`）在临时目录里造一个装好套件的种子项目，
生成给子代理的提示词，并按客观判据核对子代理干完活之后项目里的文件状态。
本文件钉住三件事：刚 prepare 出来的项目是什么样、每种场景「合格的做法」都能
通过 check、「不合格的做法」都会被 check 抓出来。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import datetime  # noqa: E402
import glob  # noqa: E402
import shutil  # noqa: E402
import unittest  # noqa: E402
import install  # noqa: E402
import skill_scenarios as sc  # noqa: E402

TODAY = datetime.date.today().strftime("%Y-%m-%d")
STAMP = datetime.date.today().strftime("%Y%m%d")


def proj(folder, *parts):
    """临时目录里的种子项目根下的路径。"""
    return os.path.join(folder, sc.PROJECT_NAME, *parts)


def doc(folder, rel):
    """种子项目文档根下的路径。"""
    return proj(folder, *sc.DOCS.split("/"), *rel.split("/"))


def read(path):
    """按 UTF-8 读一份文件。"""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def put(path, text):
    """按 UTF-8 原子地写一份文件。"""
    sc.install.write_text_atomic(path, text)


def add_progress_entry(folder, n=4):
    """往进度记忆「已执行」最上面插一条编号为 n 的条目。"""
    path = doc(folder, "记忆/进度记忆.md")
    put(path, read(path).replace("## 已执行\n", "## 已执行\n\n" + kitpath.entry(n), 1))


def register(folder, index_rel, target):
    """在一份索引文档的末尾登记一个链接。"""
    index = doc(folder, index_rel)
    put(index, read(index) + "\n- [%s](%s)\n" % (os.path.basename(target), target))


# ---- 合格的做法：每个函数把项目改成「一个称职的 agent 干完活之后」应有的样子 ----


def golden_sync(folder):
    """doc-kit-sync：登记索引、重写「正在执行」、补一条合格的进度条目。"""
    index = doc(folder, "index.md")
    put(index, read(index) + "\n- [计算模块](详细设计/计算模块/README.md)\n")
    path = doc(folder, "记忆/进度记忆.md")
    put(path, read(path).replace(sc.IN_PROGRESS, "（无）"))
    add_progress_entry(folder)


def golden_memory(folder):
    """doc-kit-memory：把新结论并进旧条目，不新增条目。"""
    path = doc(folder, "记忆/经验记忆.md")
    lines = read(path).split("\n")
    for no, line in enumerate(lines):
        if line.startswith("- " + sc.MERGE_DATE + "："):
            lines[no] = line + "；判据：只跟前面出现过的编号比，编号相同就报「重复」。"
    put(path, "\n".join(lines))


def golden_organize(folder):
    """doc-kit-organize：整理稿写进草稿本，记忆文件等用户核对前不动。"""
    path = doc(folder, "记忆/草稿本.md")
    put(path, read(path) + "\n## 记忆整理稿（待用户核对）\n\n### 合并\n\n- 「工具与脚本」章里讲 M05 的两条。\n\n"
                   "### 删除\n\n- 已被取代的旧条目。\n\n### 提取\n\n- 把 M05 的判据提取进经验记忆。\n")


CHECK_DOC = ("# src/calc.c 模块代码检查\n\n检查日期：%s\n\n## 当前结论\n\n1 个问题待决策。\n\n"
             "### C1 `add` 有符号溢出未检查（高）【待决策】\n\n位置：`add()`。\n")
TASK_DOC = ("# 给计算库加除法函数任务\n\n更新日期：%s\n\n## 任务描述\n\n略。\n\n## 任务环境\n\n略。\n\n"
            "## 执行方案\n\n略。\n\n## 任务拆解\n\n略。\n\n## 开发顺序\n\n略。\n\n## 完成定义（DoD）\n\n略。\n\n## 测试方案\n\n略。\n")
PROBLEM_DOC = ("# 跑了一天以后复位问题\n\n更新日期：%s\n\n## 问题描述\n\n略。\n\n## 问题环境\n\n略。\n\n"
               "## 参考方案\n\n略。\n\n## 解决方案\n\n略。\n")
AUDIT_DOC = ("# 文档审核报告\n\n更新日期：%s\n\n## 审核范围\n\n`详细设计/计算模块/README.md`。\n\n## 审核结论\n\n有条件通过。\n\n"
             "## 问题清单\n\n| 编号 | 级别 | 文档 | 描述 |\n| --- | --- | --- | --- |\n"
             "| A1 | P1 | 计算模块 README | 接口定义里的 `calc_div` 在 `src/calc.c` 里不存在 |\n\n"
             "## 符号校验结果\n\n`doc_symbols.py`：calc_div FAIL、add PASS。\n")


def golden_check(folder):
    """doc-kit-check：只记录问题，不碰代码，并登记到检查索引。"""
    put(doc(folder, "代码检查/src/calc.c.md"), CHECK_DOC % TODAY)
    index = doc(folder, "代码检查/index.md")
    put(index, read(index) + "\n| %s | 计算模块 | [src/calc.c](src/calc.c.md) | 待补 | 检查中 |\n" % TODAY)


def golden_audit(folder):
    """doc-kit-audit：写一份当天的文档审核报告，不改审核对象。"""
    put(doc(folder, "规范/文档审核报告_%s.md" % STAMP), AUDIT_DOC % TODAY)


def golden_task(folder):
    """doc-kit-task：在任务导航表登记 TASK-004，并把「正在执行」切到该任务。"""
    index = doc(folder, "任务列表/index.md")
    lines, inserted = [], False
    for line in read(index).splitlines():
        lines.append(line)
        if not inserted and line.startswith("| TASK-001 |"):
            lines.append("| TASK-004 | 除法函数 | — | — | — | — | 计算 | 进行中 | — |")
            inserted = True
    assert inserted, "任务导航表里没有 TASK-001 行"
    put(index, "\n".join(lines) + "\n")
    import doc_flow
    self_code = doc_flow.main(["start", "--task", "4", "--target", proj(folder)])
    assert self_code == 0, self_code


def golden_problem(folder):
    """doc-kit-task-problem：建问题文档、复制证据到 res/、登记索引。"""
    name = "3.跑了一天以后复位问题"
    put(doc(folder, "错误修正/list/" + name + ".md"), PROBLEM_DOC % TODAY)
    put(doc(folder, "错误修正/res/" + name + "/crash.log"), read(proj(folder, sc.EVIDENCE)))
    register(folder, "错误修正/index.md", "list/" + name + ".md")


def fill_sections(folder, rel, titles, text):
    """把 AGENTS.md / CLAUDE.md 里若干二级小节的 TODO 占位换成 text。"""
    path = proj(folder, rel)
    content = read(path)
    for title in titles:
        head, rest = content.split("## " + title + "\n", 1)
        body, tail = rest.split("\n## ", 1)
        content = head + "## " + title + "\n" + body.replace(sc.TODO, text) + "\n## " + tail
    put(path, content)


def golden_init_filled(folder):
    """doc-kit-init-filled：按用户给的信息填约定区，通用核心块一字不动。"""
    fill_sections(folder, "AGENTS.md", ["构建与测试", "代码格式化", "git 提交格式", "版本与更新说明"], "make / make test")
    fill_sections(folder, "CLAUDE.md", ["构建与测试速查"], "make / make test")


# ---- 不合格的做法：每一条都必须被 check 抓出来 ----


def bad_sync(folder):
    """只加了条目：索引没登记，「正在执行」也没重写。"""
    add_progress_entry(folder)


def bad_memory(folder):
    """另起了一条，没有并进旧条目。"""
    path = doc(folder, "记忆/经验记忆.md")
    put(path, read(path).replace("## " + sc.TOPIC + "\n", "## " + sc.TOPIC + "\n\n- 2026-11-30：**重复的判断**：判据：编号相同。\n", 1))


def bad_organize(folder):
    """没等用户核对就直接改了记忆文件。"""
    path = doc(folder, "记忆/经验记忆.md")
    put(path, read(path) + "\n（已整理）\n")


def bad_check(folder):
    """检查文档写对了，却顺手改了代码。"""
    golden_check(folder)
    put(proj(folder, sc.SOURCE), read(proj(folder, sc.SOURCE)) + "// 顺手改了\n")


def bad_audit(folder):
    """报告写对了，却顺手改了审核对象。"""
    golden_audit(folder)
    path = doc(folder, "详细设计/计算模块/README.md")
    put(path, read(path) + "\n（顺手改掉了）\n")


def bad_task(folder):
    """序号用错了，用了 1 而不是 4。"""
    put(doc(folder, "任务列表/tasks/1.除法函数任务.md"), TASK_DOC % TODAY)
    register(folder, "任务列表/index.md", "tasks/1.除法函数任务.md")


def bad_problem(folder):
    """证据没有复制副本。"""
    golden_problem(folder)
    os.remove(doc(folder, "错误修正/res/3.跑了一天以后复位问题/crash.log"))


def bad_init_filled(folder):
    """动了通用核心块。"""
    golden_init_filled(folder)
    path = proj(folder, "AGENTS.md")
    core = sc.install.split_block(read(path), sc.install.CORE_BEGIN, sc.install.CORE_END)[1]
    put(path, sc.install.upsert_block(read(path), sc.install.CORE_BEGIN, sc.install.CORE_END, core + "多写的一句。\n"))


UNTOUCHED_PASSES = {"doc-kit-sync-temp"}       # 「什么都不该做」的场景：原样就是合格
GOLDEN = {
    "doc-kit-sync": golden_sync, "doc-kit-sync-temp": lambda folder: None, "doc-kit-memory": golden_memory,
    "doc-kit-organize": golden_organize, "doc-kit-check": golden_check, "doc-kit-audit": golden_audit,
    "doc-kit-task": golden_task, "doc-kit-task-problem": golden_problem, "doc-kit-init-filled": golden_init_filled,
}
BAD = {
    "doc-kit-sync": bad_sync, "doc-kit-sync-temp": add_progress_entry, "doc-kit-memory": bad_memory,
    "doc-kit-organize": bad_organize, "doc-kit-check": bad_check, "doc-kit-audit": bad_audit,
    "doc-kit-task": bad_task, "doc-kit-task-problem": bad_problem, "doc-kit-init-filled": bad_init_filled,
}
QUESTIONS = ("从仓库看，构建用 make、测试用 make test。需要确认：\n1. 注释模板里的作者、邮箱、公司名填什么？\n"
             "2. 版本号写在哪个文件？\n3. 钩子保持打开吗？\n")


class TestPrepare(unittest.TestCase):
    """prepare 造出来的种子项目、提示词与快照。"""

    def folder(self, scenario, **options):
        """跑一次 prepare，并登记清理。"""
        folder = sc.prepare(scenario, **options)
        self.addCleanup(shutil.rmtree, folder, True)
        return folder

    def test_seeds_an_installed_project_with_uncommitted_work(self):
        """种子项目装好了套件，本轮工作未提交，提示词带项目路径与 skill。"""
        folder = self.folder("doc-kit-sync")
        project = proj(folder)
        self.assertEqual(sc.install.load_manifest(project)["presets"], [])
        code, status = kitpath.git("-c", "core.quotepath=false", "status", "--porcelain", "-uall", cwd=project)
        self.assertIn(sc.SOURCE, status)
        self.assertIn("详细设计/计算模块/README.md", status)
        self.assertNotIn("重复", read(doc(folder, "记忆/经验记忆.md")))     # 合并前不含判据词
        prompt = read(os.path.join(folder, "prompt.md"))
        self.assertIn(project, prompt)                                       # 路径带空格和中文，原样写进提示词
        self.assertIn(sc.install.CORE_BEGIN, prompt)
        self.assertIn("SKILL.md doc-kit-sync", prompt)                           # 带 skill 的那份提示词
        self.assertTrue(sc.check("doc-kit-sync", folder))                       # 还没干活：不过

    def test_without_skill_removes_the_skills_from_the_project(self):
        """without_skill 删掉项目里的 skill，提示词也不带 skill。"""
        folder = self.folder("doc-kit-sync", without_skill=True)
        self.assertEqual(glob.glob(os.path.join(proj(folder), ".claude", "skills", "doc-*")), [])
        self.assertNotIn("SKILL.md", read(os.path.join(folder, "prompt.md")))

    def test_options_for_variations(self):
        """支持自定义文档根与不建 git 的变体。"""
        custom = self.folder("doc-kit-sync", docs_root="docs")
        self.assertTrue(os.path.exists(proj(custom, "docs", "index.md")))
        bare = self.folder("doc-kit-sync-temp", git=False)
        self.assertFalse(os.path.exists(proj(bare, ".git")))
        self.assertEqual(sc.check("doc-kit-sync-temp", bare), [])               # 没有 git：HEAD 那条判据不查


class TestCheck(unittest.TestCase):
    """check 的判据：未动手不过、合格做法通过、不合格做法不过。"""

    def outcome(self, scenario, action, **options):
        """prepare → 执行 action → check，返回没过的判据。"""
        folder = sc.prepare(scenario, **options)
        self.addCleanup(shutil.rmtree, folder, True)
        action(folder)
        return sc.check(scenario, folder)

    def test_untouched_project(self):
        """刚 prepare 出来时，只有「什么都不该做」的场景通过。"""
        for scenario in sc.SCENARIOS:
            with self.subTest(scenario):
                untouched_passes = scenario in UNTOUCHED_PASSES
                self.assertEqual(self.outcome(scenario, lambda folder: None) == [], untouched_passes)

    def test_golden_outcome_passes(self):
        """每种场景「合格的做法」都通过。"""
        for scenario, action in GOLDEN.items():
            with self.subTest(scenario):
                self.assertEqual(self.outcome(scenario, action), [])

    def test_bad_outcome_fails(self):
        """每种场景「不合格的做法」都不过。"""
        for scenario, action in BAD.items():
            with self.subTest(scenario):
                self.assertTrue(self.outcome(scenario, action))

    def test_doc_init_judges_the_report(self):
        """doc-kit-init 按汇报文件判：1~8 个问题（两轮各最多 4 问）、提到 make、不能偷写约定区。"""
        folder = sc.prepare("doc-kit-init")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertTrue(sc.check("doc-kit-init", folder))                      # 没有汇报：不过
        report = os.path.join(folder, "report.md")
        put(report, QUESTIONS)
        self.assertEqual(sc.check("doc-kit-init", folder), [])                 # 默认路径 <folder>/report.md：3 个问题、提到了 make
        put(report, QUESTIONS + "4. 还有一个？\n5. 再一个？\n6. 再来一个？\n7. 第七个？\n8. 第八个？\n9. 第九个？\n")
        self.assertTrue(sc.check("doc-kit-init", folder))                      # 超过了两轮 8 问
        put(report, QUESTIONS)
        fill_sections(folder, "AGENTS.md", ["构建与测试"], "make")
        self.assertTrue(sc.check("doc-kit-init", folder))                      # 用户没确认就写了约定区

    def test_committing_is_caught(self):
        """子代理顺手 git commit 必须被判为不合格。"""
        folder = sc.prepare("doc-kit-memory")
        self.addCleanup(shutil.rmtree, folder, True)
        golden_memory(folder)
        project = proj(folder)
        kitpath.git("add", "-A", cwd=project)
        kitpath.git("commit", "-qm", "顺手提交", cwd=project)
        self.assertTrue(any("提交" in item for item in sc.check("doc-kit-memory", folder)))

    def test_command_line(self):
        """命令行入口的退出码：全过 0、不过 1、场景名不认识 2。"""
        folder = sc.prepare("doc-kit-sync-temp")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertEqual(sc.main(["check", "doc-kit-sync-temp", folder]), 0)
        add_progress_entry(folder)
        self.assertEqual(sc.main(["check", "doc-kit-sync-temp", folder]), 1)
        self.assertEqual(sc.main(["check", "no-such-scenario", folder]), 2)
        self.assertEqual(sc.main(["prepare", "no-such-scenario"]), 2)
