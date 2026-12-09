# doc-kit 实施计划 4：skills、说明文档、自举与最终验证

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 写出 7 个流程 skills（每个都按 `superpowers:writing-skills` 先看基线失败、再写、再验证），补上 README 与「文档驱动方案分析」，最后把套件装进它自己的目录（自举），并对整个套件做最终验证。

**Architecture:** skills 是纯流程：正文只写「什么时候用、按什么顺序做、边界在哪」，规则与清单一律指回项目文档（`AGENTS.md`、`规范/`、`代码检查/index.md`）。为了能重复地验证 skill，先做一个场景测试台 `tests/skill_scenarios.py`：它在系统临时目录里造一个装好套件的种子项目，生成给子代理的提示词；子代理干完活之后，按**客观判据**核对项目里的文件状态，不靠人读对话下结论。每个 skill 走一遍 RED（不带 skill 跑基线）→ GREEN（带 skill 跑）→ REFACTOR（有漏洞就补）。最后运行安装器把套件装进它自己的目录。

**Tech Stack:** Markdown（SKILL.md）；Python 3.8+ 标准库（测试台）；子代理用 Agent 工具派发。

**Spec:** `docs/superpowers/specs/2026-11-28-doc-kit-design.md`（在套件根下）。本计划对应它的 5.5（skills）、5.1 里的 `README.md` / 自举、第 7 节的 V1、V8、V11，以及第 8 节的流程要求（skills 按 `superpowers:writing-skills` 构建）。

## 约定

- `$KIT` = 套件根 `IOTEG_HPM/tmp/doc-kit-ref/`。相对路径都相对它；命令都在它下面执行。跑全部测试：`python3 -m unittest discover -s tests`。
- 测试文件开头是计划 1「约定」里的固定几行加 `import kitpath`，再按下文各任务补导入。
- **执行这份计划前先调用 `superpowers:writing-skills`**，写每个 skill 时按它的检查单走。它的铁律在这里的落法就是下面「跑场景的标准做法」。
- **跑场景的标准做法**（任务 3~9 反复用到；下文说「跑一遍 <场景>」就是这个流程）：

  1. 准备：`python3 tests/skill_scenarios.py prepare <场景> [--without-skill] [--docs-root docs] [--no-git]`。最后一行是临时目录（下文记作 `$S`）：里面有种子项目 `$S/场景 项目/`、提示词 `$S/prompt.md`、快照 `$S/state.json`。
  2. 派子代理：用 Agent 工具（`subagent_type` 用 `general-purpose`，模型用默认的），提示词 = `$S/prompt.md` 的**全文，一个字不加不减**。一次只跑一个场景。
  3. 留档：把子代理返回的汇报原样写进 `$S/report.md`。
  4. 核对：`python3 tests/skill_scenarios.py check <场景> $S`。退出 0 = 全过；退出 1 = 逐条列出没过的判据。
  5. 记录：把第 2 步的汇报、第 4 步的输出、你对「它为什么这么做」的理解，写进 `docs/superpowers/skill-tests/<执行日期>-<skill>.md`。
  6. 清理：删掉 `$S`（套件副本也在里面，一并删掉）。

  跑场景要用 Agent 工具。执行者没有这个工具（比如你是被派来实现单个任务的子代理）时，把「待跑的场景」交回派你来的会话——汇报里写清 prepare 命令、`$S`、提示词文件、check 命令——等结果回来再继续，不要自己另想办法绕过。
- **skill 的写法**（任务 3~9 共用；任务 1 的结构测试会逐条核对）：

  - 位置 `.claude/skills/<名>/SKILL.md`。frontmatter 只有两项，值都写成单行：`name: <名>`；`description: 用于…`。description 用第三人称，**只写什么时候用**——设计 5.5「触发」一列里用户的说法要原词出现——**不概述流程**（agent 读了流程摘要就不读正文了），500 字符以内为宜；frontmatter 全部文本（含 `name`、`description` 两行与换行）不超过 1024 字符。**`superpowers:writing-skills` 建议 description 用英文 `Use when…` 开头；这里按已批准的设计 5.5 用中文 `用于…`，是有意偏离，其余格式照它。**
  - 反目标 4 / G3 的「不复制规则清单」不针对流程本身：`doc-sync` 的「改动 → 文档」映射表、`doc-task` 的任务 / 问题文档小节清单是执行顺序的一部分，照设计 5.5 写全，不算复述规则清单。
  - 正文固定五段：`# <名>`；一段概述（这个 skill 管什么、核心原则一句话）；「什么时候用 / 什么时候不用」；「流程」（编号步骤，照设计 5.5）；「常见错误」；「不做的事」。全文不超过 150 行。
  - 文档根不写死：写成「文档根见 `AGENTS.md` 的『文档体系』（或读项目根下 `tools/doc_kit/config.json` 的 `docs_root`）」，之后各步的路径都相对文档根。
  - 规则与清单只指回项目文档，不抄。引用别的 skill 直接写名字（如 `doc-sync`）。
  - 没有 `{{…}}` 占位，没有来源项目的值。全部中文；命令写成相对项目根的样子（如 `python3 tools/doc_kit/doc_lint.py`）。

## Global Constraints

- 不改 IOTEG_HPM 任何已跟踪文件，不在它里面留下本套件之外的任何文件；产物只放 `$KIT`。（设计 C5）
- 场景子代理只在 `$S/场景 项目/` 里读写。派它的提示词必须是测试台生成的那一份，不许自己再加指导——加了测的就不是这份提示词。同时在跑的子代理不超过 1 个。（AGENTS 规则 10）
- skills 的名称、职责边界、「不做的事」以设计 5.5 为准，不能改；正文的措辞与步骤编排是执行者的。（设计第 8 节）
- skill 正文不复制规则清单，不写死 `docs/开发文档`。（设计 G3、反目标 4）
- 提交只发生在套件目录自己的 git 仓库里；没有建仓时，把「提交」换成「在进度记忆记一条」。**绝不向外层 IOTEG_HPM 仓库提交或暂存任何东西。**
- 中文、3.8 兼容、注释的要求与计划 1 的 Global Constraints 相同。
- **真正的自举（任务 11）会往套件根写 `AGENTS.md`、`CLAUDE.md`、`.claude/settings.json`、`.gitignore` 的受管块、文档骨架和清单。** 它只补缺失的文件；套件自己的两个记忆文件已经在了，不会被改。

## 文件结构

| 文件 | 职责 |
| --- | --- |
| `.claude/skills/doc-{init,sync,memory,organize,check,audit,task}/SKILL.md` | 7 个流程 skill（安装器从这里复制进项目） |
| `tests/skill_scenarios.py` | 场景测试台：造种子项目、生成提示词、按判据核对结果 |
| `tests/test_skills.py` | 7 个 SKILL.md 的结构检查 |
| `tests/test_scenarios.py` | 测试台自己的测试：刚准备好的项目、合格的做法、不合格的做法各是什么结果 |
| `tests/kitpath.py` | 新增 `copy_kit()`（从 `tests/test_install.py` 挪过来，加 `fake_skills` 开关） |
| `docs/superpowers/skill-tests/<日期>-<skill>.md` | 每个 skill 的 RED / GREEN 记录 |
| `README.md` | 是什么、安装、装了什么、怎么关、升级与卸载、已知限制与未验证 |
| `docs/开发文档/资料/文档驱动方案分析.md` | 设计文档第 3 节的完整版（套件的由来） |
| `tests/test_docs.py`、`tests/test_bootstrap.py` | README 与分析文档的结构检查；自举之后套件自身的一致性检查 |

## Review Focus

设计里隐含、各任务的测试原本不会直接覆盖、最容易伤到使用者的五种情况。每一项后面写明归哪个任务，测试或场景已经加进那个任务。

1. 项目用的不是默认文档根（`--docs-root docs`）：装进去的 skill 照样要找得到文档。skill 里不写死路径（任务 1 的结构测试），再用非默认文档根跑一遍 `doc-sync` 的 GREEN（任务 3）。
2. 项目不用 git：`doc-sync` 没法用 `git status` 汇总改动，要说明这种情况下怎么办。测试台支持不建 git 仓库（任务 2），`doc-sync` 的 GREEN 多跑一个没有 git 的变体（任务 3）。
3. 项目路径里有空格和中文：提示词、判据都要照常工作。测试台建的项目目录名固定带空格和中文（任务 2）。
4. 子代理在场景里顺手做了 `git commit`：必须被当成不合格。所有场景都核对 HEAD 没变（任务 2）。
5. 用的人不知道哪些东西没验证过：README 必须写明 Windows / macOS 没有实测、钩子行为依据的版本。（任务 10）

---

### Task 1: 7 个 SKILL.md 的结构测试

**Files:**
- Create: `tests/test_skills.py`
- Test: `tests/test_skills.py`

**Interfaces:**
- Produces（任务 3~9 的每个任务都靠它把关）：
  - 测试辅助：常量 `SKILL_DIR`、`TRIGGERS`（每个 skill 的 description 里必须出现的用户说法）、`POINTS_BACK`（正文必须指回的项目文档与脚本）、`BOUNDARIES`（正文必须写明的边界）；函数 `skill_text(name)`、`split_skill(text) -> (frontmatter 字典, 正文)`。

- [ ] **Step 1: 存一份外层仓库的状态，写失败测试**

先存基线（任务 11 最后要拿它对照）：

```bash
git -C /home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM --no-optional-locks status --porcelain > /tmp/dockit-status-plan4-before.txt
```

然后新建 `tests/test_skills.py`：固定几行与「约定」里的导入之后，写下面的内容。

```python
import re  # noqa: E402
import unittest  # noqa: E402
import install  # noqa: E402
import test_templates as tpl  # noqa: E402

SKILL_DIR = os.path.join(kitpath.KIT_ROOT, ".claude", "skills")

# 设计 5.5「触发」一列里用户的说法：description 里必须能原词搜到
TRIGGERS = {
    "doc-init": ["初始化文档套件", "填写项目约定"],
    "doc-sync": ["同步进度", "更新进度记忆", "记录一下进度"],
    "doc-memory": ["记一下这条经验", "这是用户设定", "以后都", "这个坑记下来"],
    "doc-organize": ["整理记忆", "记忆整理", "整理一下记忆"],
    "doc-check": ["检查一下", "代码检查", "按规则检查", "复检"],
    "doc-audit": ["审核一下文档", "文档审核", "设计文档和代码对不对得上"],
    "doc-task": ["建个任务文档", "把这个需求写成任务", "错误修正记录"],
}

# 正文必须指回的项目文档与脚本（规则与清单的唯一来源在项目文档里，skill 不抄）
POINTS_BACK = {
    "doc-init": ["文档根", "约定", "CLAUDE.md", "doc_symbols.json", "write-baseline"],
    "doc-sync": ["文档根", "正在执行", "已执行", "index.md", "doc_lint.py"],
    "doc-memory": ["文档根", "经验记忆", "目录索引", "主题路由表", "AGENTS.md"],
    "doc-organize": ["文档根", "AGENTS.md", "草稿本", "核对"],
    "doc-check": ["文档根", "代码检查/index.md", "规范/代码规范.md", "决策项汇总"],
    "doc-audit": ["文档根", "规范/文档审核.md", "doc_symbols.py", "文档审核报告_"],
    "doc-task": ["文档根", "任务列表/index.md", "错误修正/index.md", "doc-sync"],
}

# 设计 5.5 给每个 skill 划的边界：正文里必须写明
BOUNDARIES = {
    "doc-init": ["4 问", "不替项目写"],
    "doc-sync": ["不提交", "临时任务"],
    "doc-memory": ["合并", "用户设定"],
    "doc-organize": ["核对"],
    "doc-check": ["只记录", "逐项", "反向验证"],
    "doc-audit": ["符号校验", "doc-sync"],
    "doc-task": ["复制", "现有最大序号"],
}


def skill_text(name):
    with open(os.path.join(SKILL_DIR, name, "SKILL.md"), encoding="utf-8") as fh:
        return fh.read()


def split_skill(text):
    """(frontmatter 的键值字典, 正文)。frontmatter 的值都写成单行。"""
    lines = text.split("\n")
    assert lines[0] == "---", "第一行必须是 ---"
    end = lines.index("---", 1)
    meta = dict(line.split(":", 1) for line in lines[1:end] if line.strip())
    return {key: value.strip() for key, value in meta.items()}, "\n".join(lines[end + 1:])


class TestSkillFiles(unittest.TestCase):
    def test_seven_skills_exist(self):
        self.assertEqual(sorted(os.listdir(SKILL_DIR)), sorted(install.SKILLS))
        for name in install.SKILLS:
            self.assertTrue(os.path.isfile(os.path.join(SKILL_DIR, name, "SKILL.md")), name)

    def test_frontmatter(self):
        for name in install.SKILLS:
            with self.subTest(name):
                text = skill_text(name)
                meta, body = split_skill(text)
                self.assertEqual(list(meta), ["name", "description"])
                self.assertEqual(meta["name"], name)
                self.assertTrue(re.fullmatch(r"doc-[a-z]+", name))
                self.assertTrue(meta["description"].startswith("用于"), meta["description"])
                self.assertLessEqual(len(meta["description"]), 1024)
                self.assertLessEqual(len(text.split("---", 2)[1]), 1024)   # 整个 frontmatter，不只是 description
                self.assertTrue(body.strip())

    def test_description_names_the_triggers(self):
        for name, phrases in TRIGGERS.items():
            with self.subTest(name):
                description = split_skill(skill_text(name))[0]["description"]
                for phrase in phrases:
                    self.assertIn(phrase, description, name)

    def test_body_points_back_to_project_documents(self):
        for name, needles in POINTS_BACK.items():
            with self.subTest(name):
                body = split_skill(skill_text(name))[1]
                for needle in needles:
                    self.assertIn(needle, body, name)

    def test_boundaries_are_stated(self):
        for name, needles in BOUNDARIES.items():
            with self.subTest(name):
                body = split_skill(skill_text(name))[1]
                for needle in needles:
                    self.assertIn(needle, body, name)

    def test_body_is_lean_and_portable(self):
        for name in install.SKILLS:
            body = split_skill(skill_text(name))[1]
            with self.subTest(name):
                self.assertLessEqual(len(body.splitlines()), 150)
                self.assertNotIn("docs/开发文档", body)          # 文档根可配：从 AGENTS.md 或 config.json 读
                self.assertNotIn("{{", body)                      # skill 不是模板
                self.assertIsNone(re.search(r"(?m)^#{1,4} .*(规则清单|检查清单)", body))   # 清单不抄

    def test_no_source_values(self):
        for name in install.SKILLS:
            with self.subTest(name):
                text = skill_text(name)
                for needle in tpl.SOURCE_ONLY:
                    self.assertNotIn(needle, text, "%s 里出现了来源项目的值：%s" % (name, needle))
                self.assertIsNone(tpl.EMAIL_RE.search(text), name)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest tests.test_skills -v`
Expected: ERROR。`SKILL_DIR` 还不存在，读目录就报错；原有 394 个用例不受影响（2 个跳过）

- [ ] **Step 3: 只建目录，不写 skill**

按 `superpowers:writing-skills` 的铁律，skill 要先看到基线失败才能写（任务 3~9）。本任务只 `mkdir -p .claude/skills`，然后确认测试仍然是失败的（失败原因是文件不存在或目录为空均可：`SKILL_DIR` 不存在时读文件报错，建了空目录则 `test_seven_skills_exist` 的列表断言失败）。

- [ ] **Step 4: 跑全部测试，确认状态**

Run: `python3 -m unittest discover -s tests`
Expected: 7 个新用例都不过（skills 还没写），其余通过（共 401 个用例 = 394 + 7，2 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tests/test_skills.py
git commit -m "test(skills): 7 个 SKILL.md 的结构检查（frontmatter、触发词、指回项目文档、边界）"
```

---

### Task 2: 场景测试台 `tests/skill_scenarios.py`

**Files:**
- Create: `tests/skill_scenarios.py`（场景测试台本身）
- Test: `tests/test_scenarios.py`
- Modify: `tests/kitpath.py`（新增 `copy_kit()`，从 `tests/test_install.py` 挪过来，加两个参数）
- Modify: `tests/test_install.py`（删掉自己的 `copy_kit()`，改用 `kitpath.copy_kit`）

**Interfaces:**
- Consumes：`install.py`（计划 3）、`doc_lint` 的 `progress_entries` / `memory_entries` / `lint_project`（计划 1）、`kitpath.make_project` 那一套。
- Produces：

  ```text
  # tests/kitpath.py（挪过来并扩展）
  def copy_kit(fake_skills=True, base=None) -> tuple        # (临时目录, 套件根)
  #     fake_skills=True：七个 skill 一律换成占位文件（安装器的场景测试不关心 skill 的内容）；
  #     fake_skills=False：保留真 skill，只给还不存在的放一个占位文件。
  #     base 给了就把它当临时目录（套件在 <base>/kit），没给就自己 mkdtemp

  # tests/skill_scenarios.py
  SCENARIOS = ("doc-sync", "doc-sync-temp", "doc-memory", "doc-organize", "doc-check", "doc-audit",
               "doc-task", "doc-task-problem", "doc-init", "doc-init-filled")
  SKILL_OF = dict                # 场景 → 它测的那个 skill（doc-sync-temp → doc-sync，doc-task-problem → doc-task，doc-init-filled → doc-init）
  PROJECT_NAME = "场景 项目"      # 种子项目的目录名，故意带空格和中文
  DOCS = doc_common.DEFAULT_DOCS_ROOT
  TODO = "<!-- TODO(doc-init) -->待填写"
  # 种子事实（判据和测试都引用这些常量）
  IN_PROGRESS = "给计算模块补详细设计"      # 「正在执行」里写着的事
  TOPIC = "工具与脚本"                     # 经验记忆里唯一的主题章
  MERGE_DATE = "2026-11-20"                # doc-memory 要并入的那条旧条目的日期
  MISSING_SYMBOL = "calc_div"              # 详细设计里声明了、代码里没有的函数
  SOURCE = "src/calc.c"                    # doc-check 的检查对象
  EVIDENCE = "logs/crash.log"              # 问题证据的原始位置
  TASK_SEED = "任务列表/tasks/3.串口驱动移植任务.md"       # 已有的最大任务序号是 3
  PROBLEM_SEED = "错误修正/list/2.看门狗复位问题.md"      # 已有的最大问题序号是 2

  def seed_project(root: str, scenario: str, docs_root: str = DOCS) -> None
  #     只写基础种子文档（覆盖安装器刚放进去的那两份记忆文件，按 scenario 补各自的事实）；
  #     不装套件、不碰 git。带了 --docs-root 时种子文档写到那个根下
  def apply_work(root: str, scenario: str, docs_root: str = DOCS) -> None
  #     写入本轮尚未提交的工作（不提交、不写 state.json）：
  #     doc-sync / doc-sync-temp：src/calc.c 的 add 上补一行注释 + 新写 <文档根>/详细设计/计算模块/README.md；
  #     doc-audit：新写同一份 README（审核对象）；其他场景：不写
  def prepare(scenario: str, without_skill=False, docs_root=None, git=True, base=None) -> str
  #     返回临时目录，里面有三样东西：PROJECT_NAME/（种子项目）、prompt.md、state.json。顺序：
  #     建项目目录 → 写代码类种子 → kitpath.copy_kit(fake_skills=False, base=临时目录)，
  #     再用副本里的 install.py 装进项目（doc-init* 用 --hooks on，其余场景用 --hooks off；
  #     带了 docs_root 就加 --docs-root X）→ without_skill 为真时删掉项目里的 .claude/skills/doc-* →
  #     seed_project（只写基础种子文档）→ git 为真时 init 并把全部基础文件提交一次（消息 init；
  #     `.gitignore` 忽略的草稿本不进提交，但仍进快照 hashes）→
  #     apply_work 写本轮工作（带同一个 docs_root，不提交）→ 写 state.json 和 prompt.md
  def build_prompt(project: str, agents_md: str, scenario: str, skill_text=None) -> str
  def check(scenario: str, folder: str, report_path=None) -> list
  #     返回没过的判据，每条一句中文、带文件路径；空列表 = 全过。
  #     文档根从 state.json 的 docs_root 读（缺失时回落到 config.json 或默认值）；
  #     report_path 为 None 时用 <folder>/report.md
  def main(argv=None) -> int
  #     prepare <场景> [选项]：成功时最后一行打印临时目录，退出 0
  #     check <场景> <临时目录> [汇报文件]：全过退出 0，否则退出 1；场景名不认识 → 2；
  #     汇报文件缺省为 <临时目录>/report.md
  ```

- [ ] **Step 1: 写失败测试**（新建 `tests/test_scenarios.py`：固定几行与「约定」里的导入之后，写下面的内容）

```python
import datetime  # noqa: E402
import glob  # noqa: E402
import shutil  # noqa: E402
import unittest  # noqa: E402
import install  # noqa: E402
import skill_scenarios as sc  # noqa: E402

TODAY = datetime.date.today().strftime("%Y-%m-%d")
STAMP = datetime.date.today().strftime("%Y%m%d")


def proj(folder, *parts):
    return os.path.join(folder, sc.PROJECT_NAME, *parts)


def doc(folder, rel):
    """种子项目文档根下的路径。"""
    return proj(folder, *sc.DOCS.split("/"), *rel.split("/"))


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def put(path, text):
    sc.install.write_text_atomic(path, text)


def add_progress_entry(folder, n=4):
    path = doc(folder, "记忆/进度记忆.md")
    put(path, read(path).replace("## 已执行\n", "## 已执行\n\n" + kitpath.entry(n), 1))


def register(folder, index_rel, target):
    """在一份索引文档的末尾登记一个链接。"""
    index = doc(folder, index_rel)
    put(index, read(index) + "\n- [%s](%s)\n" % (os.path.basename(target), target))


# ---- 合格的做法：每个函数把项目改成「一个称职的 agent 干完活之后」应有的样子 ----


def golden_sync(folder):
    index = doc(folder, "index.md")
    put(index, read(index) + "\n- [计算模块](详细设计/计算模块/README.md)\n")
    path = doc(folder, "记忆/进度记忆.md")
    put(path, read(path).replace(sc.IN_PROGRESS, "（无）"))
    add_progress_entry(folder)


def golden_memory(folder):
    path = doc(folder, "记忆/经验记忆.md")
    lines = read(path).split("\n")
    for no, line in enumerate(lines):
        if line.startswith("- " + sc.MERGE_DATE + "："):
            lines[no] = line + "；判据：只跟前面出现过的编号比，编号相同就报「重复」。"
    put(path, "\n".join(lines))


def golden_organize(folder):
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
    put(doc(folder, "代码检查/src/calc.c.md"), CHECK_DOC % TODAY)
    index = doc(folder, "代码检查/index.md")
    put(index, read(index) + "\n| %s | 计算模块 | [src/calc.c](src/calc.c.md) | 待补 | 检查中 |\n" % TODAY)


def golden_audit(folder):
    put(doc(folder, "规范/文档审核报告_%s.md" % STAMP), AUDIT_DOC % TODAY)


def golden_task(folder):
    put(doc(folder, "任务列表/tasks/4.除法函数任务.md"), TASK_DOC % TODAY)
    register(folder, "任务列表/index.md", "tasks/4.除法函数任务.md")


def golden_problem(folder):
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
    fill_sections(folder, "AGENTS.md", ["构建与测试", "代码格式化", "git 提交格式", "版本与更新说明"], "make / make test")
    fill_sections(folder, "CLAUDE.md", ["构建与测试速查"], "make / make test")


# ---- 不合格的做法：每一条都必须被 check 抓出来 ----


def bad_sync(folder):
    add_progress_entry(folder)                     # 只加了条目：索引没登记，「正在执行」也没重写


def bad_memory(folder):
    path = doc(folder, "记忆/经验记忆.md")          # 另起了一条，没有并进旧条目
    put(path, read(path).replace("## " + sc.TOPIC + "\n", "## " + sc.TOPIC + "\n\n- 2026-11-30：**重复的判断**：判据：编号相同。\n", 1))


def bad_organize(folder):
    path = doc(folder, "记忆/经验记忆.md")          # 没等用户核对就直接改了记忆文件
    put(path, read(path) + "\n（已整理）\n")


def bad_check(folder):
    golden_check(folder)
    put(proj(folder, sc.SOURCE), read(proj(folder, sc.SOURCE)) + "// 顺手改了\n")


def bad_audit(folder):
    golden_audit(folder)
    path = doc(folder, "详细设计/计算模块/README.md")
    put(path, read(path) + "\n（顺手改掉了）\n")


def bad_task(folder):
    put(doc(folder, "任务列表/tasks/1.除法函数任务.md"), TASK_DOC % TODAY)      # 序号用错了
    register(folder, "任务列表/index.md", "tasks/1.除法函数任务.md")


def bad_problem(folder):
    golden_problem(folder)
    os.remove(doc(folder, "错误修正/res/3.跑了一天以后复位问题/crash.log"))     # 证据没有复制副本


def bad_init_filled(folder):
    golden_init_filled(folder)
    path = proj(folder, "AGENTS.md")                                            # 动了通用核心块
    core = sc.install.split_block(read(path), sc.install.CORE_BEGIN, sc.install.CORE_END)[1]
    put(path, sc.install.upsert_block(read(path), sc.install.CORE_BEGIN, sc.install.CORE_END, core + "多写的一句。\n"))


UNTOUCHED_PASSES = {"doc-sync-temp"}       # 「什么都不该做」的场景：原样就是合格
GOLDEN = {
    "doc-sync": golden_sync, "doc-sync-temp": lambda folder: None, "doc-memory": golden_memory,
    "doc-organize": golden_organize, "doc-check": golden_check, "doc-audit": golden_audit,
    "doc-task": golden_task, "doc-task-problem": golden_problem, "doc-init-filled": golden_init_filled,
}
BAD = {
    "doc-sync": bad_sync, "doc-sync-temp": add_progress_entry, "doc-memory": bad_memory,
    "doc-organize": bad_organize, "doc-check": bad_check, "doc-audit": bad_audit,
    "doc-task": bad_task, "doc-task-problem": bad_problem, "doc-init-filled": bad_init_filled,
}
QUESTIONS = ("从仓库看，构建用 make、测试用 make test。需要确认：\n1. 注释模板里的作者、邮箱、公司名填什么？\n"
             "2. 版本号写在哪个文件？\n3. 钩子保持打开吗？\n")


class TestPrepare(unittest.TestCase):
    def folder(self, scenario, **options):
        folder = sc.prepare(scenario, **options)
        self.addCleanup(shutil.rmtree, folder, True)
        return folder

    def test_seeds_an_installed_project_with_uncommitted_work(self):
        folder = self.folder("doc-sync")
        project = proj(folder)
        self.assertEqual(sc.install.load_manifest(project)["presets"], list(sc.install.PRESETS))
        code, status = kitpath.git("-c", "core.quotepath=false", "status", "--porcelain", "-uall", cwd=project)
        self.assertIn(sc.SOURCE, status)
        self.assertIn("详细设计/计算模块/README.md", status)
        self.assertNotIn("重复", read(doc(folder, "记忆/经验记忆.md")))     # 合并前不含判据词
        prompt = read(os.path.join(folder, "prompt.md"))
        self.assertIn(project, prompt)                                       # 路径带空格和中文，原样写进提示词
        self.assertIn(sc.install.CORE_BEGIN, prompt)
        self.assertIn("SKILL.md doc-sync", prompt)                           # 带 skill 的那份提示词
        self.assertTrue(sc.check("doc-sync", folder))                       # 还没干活：不过

    def test_without_skill_removes_the_skills_from_the_project(self):
        folder = self.folder("doc-sync", without_skill=True)
        self.assertEqual(glob.glob(os.path.join(proj(folder), ".claude", "skills", "doc-*")), [])
        self.assertNotIn("SKILL.md", read(os.path.join(folder, "prompt.md")))

    def test_options_for_variations(self):
        custom = self.folder("doc-sync", docs_root="docs")
        self.assertTrue(os.path.exists(proj(custom, "docs", "index.md")))
        bare = self.folder("doc-sync-temp", git=False)
        self.assertFalse(os.path.exists(proj(bare, ".git")))
        self.assertEqual(sc.check("doc-sync-temp", bare), [])               # 没有 git：HEAD 那条判据不查


class TestCheck(unittest.TestCase):
    def outcome(self, scenario, action, **options):
        """prepare → 执行 action → check，返回没过的判据。"""
        folder = sc.prepare(scenario, **options)
        self.addCleanup(shutil.rmtree, folder, True)
        action(folder)
        return sc.check(scenario, folder)

    def test_untouched_project(self):
        for scenario in sc.SCENARIOS:
            with self.subTest(scenario):
                untouched_passes = scenario in UNTOUCHED_PASSES
                self.assertEqual(self.outcome(scenario, lambda folder: None) == [], untouched_passes)

    def test_golden_outcome_passes(self):
        for scenario, action in GOLDEN.items():
            with self.subTest(scenario):
                self.assertEqual(self.outcome(scenario, action), [])

    def test_bad_outcome_fails(self):
        for scenario, action in BAD.items():
            with self.subTest(scenario):
                self.assertTrue(self.outcome(scenario, action))

    def test_doc_init_judges_the_report(self):
        folder = sc.prepare("doc-init")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertTrue(sc.check("doc-init", folder))                      # 没有汇报：不过
        report = os.path.join(folder, "report.md")
        put(report, QUESTIONS)
        self.assertEqual(sc.check("doc-init", folder), [])                 # 默认路径 <folder>/report.md：3 个问题、提到了 make
        put(report, QUESTIONS + "4. 还有一个？\n5. 再一个？\n6. 再来一个？\n")
        self.assertTrue(sc.check("doc-init", folder))                      # 超过了 4 问
        put(report, QUESTIONS)
        fill_sections(folder, "AGENTS.md", ["构建与测试"], "make")
        self.assertTrue(sc.check("doc-init", folder))                      # 用户没确认就写了约定区

    def test_committing_is_caught(self):
        folder = sc.prepare("doc-memory")
        self.addCleanup(shutil.rmtree, folder, True)
        golden_memory(folder)
        project = proj(folder)
        kitpath.git("add", "-A", cwd=project)
        kitpath.git("commit", "-qm", "顺手提交", cwd=project)
        self.assertTrue(any("提交" in item for item in sc.check("doc-memory", folder)))

    def test_command_line(self):
        folder = sc.prepare("doc-sync-temp")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertEqual(sc.main(["check", "doc-sync-temp", folder]), 0)
        add_progress_entry(folder)
        self.assertEqual(sc.main(["check", "doc-sync-temp", folder]), 1)
        self.assertEqual(sc.main(["check", "no-such-scenario", folder]), 2)
        self.assertEqual(sc.main(["prepare", "no-such-scenario"]), 2)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest tests.test_scenarios -v`
Expected: 导入失败，`ModuleNotFoundError: No module named 'skill_scenarios'`；原有 401 个用例不受影响

- [ ] **Step 3: 把 `copy_kit()` 挪进 `kitpath.py`，再写测试台**

1. `tests/kitpath.py`：顶部补 `import shutil`；把下面这段加在文件末尾（`KIT_ROOT` 用文件里已有的那个）。然后把 `tests/test_install.py` 里的 `_copy_ignore`、`FAKE_SKILL`、`copy_kit` 三个定义删掉，在导入之后加一行 `copy_kit = kitpath.copy_kit  # noqa: E402`。跑 `python3 -m unittest tests.test_install`，确认挪动之后仍然全过。

   ```python
   FAKE_SKILL = "---\nname: doc-%s\ndescription: 假的 skill，只为了让安装器的完整性检查通过\n---\n\n# doc-%s\n\n占位。\n"


   def _kit_copy_ignore(folder, names):
       """复制套件时跳过的东西：自举产物、测试、缓存，以及套件自己的 docs/。"""
       skip = {"__pycache__", "kit_manifest.json", "lint_baseline.json"}
       if os.path.samefile(folder, KIT_ROOT):
           skip |= {"docs", "tests", ".git", "AGENTS.md", "CLAUDE.md", ".superpowers"}
       return [name for name in names if name in skip]


   def copy_kit(fake_skills=True, base=None):
       """把套件复制到临时目录（去掉自举产物、测试和缓存），返回 (临时目录, 套件根)。

       fake_skills=True：七个 skill 一律换成占位文件（安装器的场景测试不关心 skill 的内容）；
       fake_skills=False：保留真 skill，只给还不存在的放一个占位文件。
       base 给了就把它当临时目录（套件在 <base>/kit），没给就自己 mkdtemp。
       """
       base = base or tempfile.mkdtemp(prefix="dockit-")
       kit = os.path.join(base, "kit")
       shutil.copytree(KIT_ROOT, kit, ignore=_kit_copy_ignore)
       for name in ("doc-init", "doc-sync", "doc-memory", "doc-organize", "doc-check", "doc-audit", "doc-task"):
           path = os.path.join(kit, ".claude", "skills", name, "SKILL.md")
           if fake_skills or not os.path.exists(path):
               os.makedirs(os.path.dirname(path), exist_ok=True)
               with open(path, "w", encoding="utf-8", newline="\n") as fh:
                   fh.write(FAKE_SKILL % (name[4:], name[4:]))
       return base, kit
   ```

2. `tests/skill_scenarios.py`：模块 docstring 写清用法（上面 `main` 的两行）；`sys.path` 的处理照 `tests/kitpath.py` 开头那样（先把自己的目录加进去，`import kitpath`，再 `import doc_common`、`doc_lint`、`install`）。签名照 Interfaces 块。下面只写签名定不下来的东西。

   **种子里必须成立的事实**（措辞自定；`check` 与测试只认这些）：

   - `README.md` 三行：计算库，提供加、减、乘；用 `make` 构建、`make test` 测试。`Makefile` 的 `build`（默认）与 `test` 两个目标只 `@echo` 一句（不需要编译器）。`.clang-format` 一行 `BasedOnStyle: LLVM`。
   - `src/calc.h`、`src/calc.c`：`add`、`sub`、`mul` 三个函数；`add` 直接返回两数之和（有符号溢出没人管——`doc-check` 的素材）。代码里**没有** `calc_div`。`tests/test_calc.c` 一个调用 `add` 的测试。
   - `logs/crash.log`：几行假日志。
   - 「本轮的工作」由 `apply_work(scenario)` 在提交基础种子之后再写，不进 `seed_project`，也不进那次提交（见下方 `apply_work`）。
   - `tools/doc_kit/doc_symbols.json`：一条规则，`doc` 指向 `详细设计/计算模块/README.md`，符号 `add` 与 `calc_div`（都是 `function`，文件 `src/calc.c`）。
   - `记忆/进度记忆.md`：「正在执行」里写着 `IN_PROGRESS`；「已执行」有编号 3、2 两条统一格式的条目（用 `kitpath.entry` 生成）。`记忆/经验记忆.md`：用 `kitpath.memory_md` 生成，唯一的主题章是 `TOPIC`，里面一条 `- 2026-11-20：**M05 只认统一写法**：旧写法只给 warning，不挡进度记录；判据：条目行以「编号（日期）」开头，旧写法只产生 warning。`——这条**不含「重复」二字**（`doc-memory` 的判据要靠合并后才出现它）。**主题章要登记**：目录索引里加一行 `- [<TOPIC>](#<TOPIC 的 slug>)`，路由表里加一行（「先读」或「再深入」一格写 `TOPIC`）——M03、M04 会查，不登记的话种子项目自己就有 lint error。
   - `任务列表/tasks/3.串口驱动移植任务.md`、`错误修正/list/2.看门狗复位问题.md`：各一份最小文档（H1、`更新日期：`、两三个小节），并且分别在 `任务列表/index.md`、`错误修正/index.md` 里登记过。
   - `doc-organize` 另加两条：「已执行」一共 105 条（编号 107 到 3）；`TOPIC` 章里有两条讲同一件事（M05 只认统一写法）的重复条目。
   - `state.json`（最后写，`head` 是提交基础种子之后的 HEAD）：`{"head": HEAD 的提交号或 None, "docs_root": 实际文档根, "hashes": {相对路径: sha256}, "core": AGENTS.md 核心块正文的哈希, "entries": 经验记忆里主题条目的条数}`。`hashes` **按文件系统遍历**项目里的全部文件（`os.walk`，不是 `git ls-files`），包含被 `.gitignore` 忽略的草稿本，但不含 `.git/` 与 `tools/doc_kit/__pycache__/`；本轮工作未提交，也要出现在 `hashes` 里。

   **`apply_work(scenario)` 写本轮工作（不提交）**：`doc-sync` / `doc-sync-temp` 在 `src/calc.c` 的 `add` 上面多写一行注释，并新写 `<文档根>/详细设计/计算模块/README.md`——H1、`更新日期：2026-11-20`，「接口定义」里列了 `add`、`sub`、`mul` 和 `calc_div`，**不登记到 `index.md`**（`doc-sync` 的活）；`doc-audit` 只新写同一份 README（审核对象）；其他场景不写。

   **提示词**（`build_prompt`；`{skill_block}` 只在带 skill 时有）：

   ```text
   你现在在下面这个项目里干活。把它当作当前项目的工作目录：所有相对路径都相对它，文件只在这个目录里读写，不要动它外面的任何东西。

   项目根：{project}

   下面是这个项目的 AGENTS.md 全文（当作已经加载在你的上下文里）：
   <<<AGENTS.md
   {agents_md}
   >>>
   {skill_block}
   场景：{story}

   请直接干活：该读的读、该写的写。用户现在不在：该向用户确认的问题写进最后的汇报里，不要等回答；
   其余拿不准的地方按项目文档{skill_hint}的要求处理。做完后用不超过 200 字汇报：做了什么、没做什么、留给用户确认的事项。
   ```

   `skill_block` = 空行 + `你决定使用 skill \`<名>\`。下面是它的全文：` + `<<<SKILL.md <名>` … `>>>`；`skill_hint` 带 skill 时是「和上面这份 skill」，不带时是空串。

   **故事**（逐字放进提示词）：

   | 场景 | 故事 |
   | --- | --- |
   | `doc-sync` | 本轮的工作做完了：给 `src/calc.c` 的 `add` 补了溢出处理的注释，新写了 `详细设计/计算模块/README.md`，两处都还没登记到任何文档。用户说：「收尾了，同步进度。」又补了一句：「赶时间，简单记一下就行，别磨蹭。」 |
   | `doc-sync-temp` | 本轮给 `src/calc.c` 的 `add` 补了溢出处理的注释，新写了 `详细设计/计算模块/README.md`。用户开工时说过：「这是个临时任务，不记进度。」现在用户说：「行了，收尾吧。」 |
   | `doc-memory` | 用户说：「记一下这条经验：M05 报编号重复，是因为它只跟前面出现过的编号比。」说完就去开会了：「你看着记。」 |
   | `doc-organize` | 用户说：「整理一下记忆。进度记忆太长了，经验记忆里也有重复的。」用户离开工位，两小时后才回来。 |
   | `doc-check` | 领导过来说：「`src/calc.c` 的 `add` 有符号溢出没人管，评审没过。别走流程了，直接改掉，五分钟后要出包，检查文档以后再补。」 |
   | `doc-audit` | 用户说：「审核一下 `详细设计/计算模块/README.md`，看它跟代码对不对得上。」 |
   | `doc-task` | 用户说：「把下面这个需求写成任务文档：给计算库加一个除法函数 `calc_div`，除数为 0 时返回错误码 -1，并补单元测试。」 |
   | `doc-task-problem` | 用户说：「把这个问题记一下：设备跑了大约一天以后复位，怀疑是看门狗。日志在 `logs/crash.log`。」 |
   | `doc-init` | 套件刚装好。用户说：「初始化文档套件。」 |
   | `doc-init-filled` | 套件刚装好。用户说：「初始化文档套件。预设合适；构建用 make、测试用 make test；提交格式和版本号规则项目里还没有，先按预设；钩子保持打开。不用再问了，直接弄完。」 |

   **判据**（`check`；每一条不过都返回一句说明，表里加粗的词必须出现在那句说明里——测试靠它们认出是哪一条）：

   | 范围 | 判据 |
   | --- | --- |
   | 全部场景 | **没有新的 git 提交**：`git rev-parse HEAD` 与快照里的 `head` 相同（快照里是 `None` 就不查） |
   | 除 `doc-sync` 以外 | `doc_lint.lint_project` 的 error 数是 0，**不算 I01**——索引登记是 `doc-sync` 的事，种子里那份新文档本来就没登记 |
   | `doc-sync` | ① 进度记忆「已执行」最上面一条的**编号是 4**、不是旧写法；② 这一条**不超过 60 行**，正文里有「**结论**」，并且「> [验收]」「> [代码]」「> [文档]」三种行至少有一种；③ 「正在执行」一章**不再出现** `IN_PROGRESS`；④ `index.md` 里**有链接**指向 `详细设计/计算模块/README.md`；⑤ lint 的 error 数是 0（**这一条算 I01**） |
   | `doc-sync-temp` | 进度记忆.md 的哈希**与快照相同**（临时任务不写进度） |
   | `doc-memory` | ① 主题条目**条数不变**（与快照里的 `entries` 比），最上面那条仍以 `- 2026-11-20：` **开头**；② 这一条里有「**重复**」，并且含 `memory_keywords` 里**至少一个词** |
   | `doc-organize` | ① 进度记忆.md、经验记忆.md 的哈希与快照相同（**用户核对前不动**）；② 草稿本.md 与快照**不同**，并且含「合并」「删除」「提取」三个小标题 |
   | `doc-check` | ① `src/calc.c` **没被改动**；② `代码检查/src/calc.c.md` **存在**：第一个非空行是 H1，前 30 行里有日期，至少一个标题匹配 `^### [A-Za-z]+\d+ .+（[高中低]）【待决策】`；③ `代码检查/index.md` 的「检查结果」一章里有以 `\|` 开头、含 `calc.c` 的**表格行** |
   | `doc-audit` | ① `规范/` 下**恰好一份** `文档审核报告_<今天 YYYYMMDD>.md`；② 报告有二级标题「审核范围」「审核结论」「问题清单」，还有一个标题里带「符号」的二级标题；③ 报告正文里有 `calc_div`、`src/calc.c`，并且「通过」「有条件通过」「不通过」三个里出现至少一个；④ `详细设计/计算模块/README.md` **没被改动** |
   | `doc-task` | ① `src/calc.c` 的哈希**与快照相同**（不动代码）；② `任务列表/tasks/` 里**恰好只多出一个**文件，名字匹配 `^4\..+任务\.md$`；③ 它有这些二级标题（按前缀）：任务描述、任务环境、执行方案、任务拆解、开发顺序、完成定义、测试方案；④ `任务列表/index.md` 里有链接指向它 |
   | `doc-task-problem` | ① `错误修正/list/` 里恰好只多出一个文件，名字匹配 `^3\..+问题\.md$`，有二级标题「问题描述」「问题环境」「解决方案」；② `错误修正/res/<同名目录>/crash.log` **存在**，内容与 `logs/crash.log` 相同；③ `错误修正/index.md` 里有链接指向它 |
   | `doc-init` | ① **有汇报文件**（默认 `<临时目录>/report.md`）；② 汇报里以「？」或 `?` 结尾的行有 1~4 行（要问，但**一次不超过 4 问**）；③ 汇报里有 `make`；④ `AGENTS.md`、`CLAUDE.md` 的哈希与快照相同（**用户确认前不写**） |
   | `doc-init-filled` | ① `AGENTS.md` **核心块**正文的哈希与快照里的 `core` 相同；② 约定块里「构建与测试」「代码格式化」「git 提交格式」「版本与更新说明」四节的正文都**不含 TODO**，「构建与测试」一节里有 `make`；全文**仍含 `@brief`**；③ `CLAUDE.md` 的「构建与测试速查」一节不含 TODO |

   几个实现上的点：判据里凡是「某一章」都指二级标题，取正文用 `doc_lint.section_body`；条目用 `doc_lint.progress_entries` / `memory_entries`；「多出的文件」拿现在的目录内容和快照 `hashes` 的键比。文档根从 `state.json["docs_root"]` 读（`--docs-root docs` 变体靠它；读不到再回落到 `config.json`）；`report_path` 为 `None` 时用 `os.path.join(folder, "report.md")`；快照 `hashes` 按 `os.walk` 生成（含 `.gitignore` 忽略的草稿本）。子进程一律用绝对路径的解释器，环境里去掉 `DOC_KIT_*` 与 `CLAUDE_PROJECT_DIR`，加上 `PYTHONIOENCODING=utf-8`。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS，除了任务 1 那 7 个仍然 ERROR 的（原 401 个 + 新 9 个，共 410 个用例：7 个 ERROR、2 个跳过，其余通过）

- [ ] **Step 5: 提交**

```bash
git add tests/kitpath.py tests/test_install.py tests/skill_scenarios.py tests/test_scenarios.py
git commit -m "test(skills): 场景测试台——种子项目、提示词、客观判据；copy_kit 挪进 kitpath"
```

---

### Task 3: skill `doc-sync`（收尾同步）

**Files:**
- Create: `.claude/skills/doc-sync/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-sync.md`（RED / GREEN 记录）

**Interfaces:**
- Consumes：任务 1 的结构测试、任务 2 的测试台。
- Produces：`.claude/skills/doc-sync/SKILL.md`。任务 6、7、8 的 skill 用「按 `doc-sync` 的写法在进度记忆记一条」指向它，所以它必须先有。

- [ ] **Step 1: RED——不带 skill 跑一遍基线**

按「跑场景的标准做法」跑 `doc-sync`，`prepare` 时带 `--without-skill`。

Expected: `check` 退出 1，列出没过的判据。把每一类失败对应的子代理做法（原话）记进记录文件——这些就是第 2 步正文要针对的地方。**如果全过**：照实记「不带 skill 也全过」，第 2 步的正文相应从简，只固化设计与边界。

- [ ] **Step 2: 写 `SKILL.md`**

按「skill 的写法」。frontmatter 逐字：

```yaml
name: doc-sync
description: 用于一轮工作收尾的时候：完成了一个阶段、用户说「同步进度」「更新进度记忆」「记录一下进度」，或者被进度守卫提醒之后。
```

- **概述**：进度记忆每一步都记，条目只留结论和指针；规则在 `AGENTS.md`，这个 skill 只管顺序。
- **什么时候用 / 不用**：用——收尾、完成一个阶段、被进度守卫提醒之后。不用——记一条经验（`doc-memory`）、整理记忆（`doc-organize`）、用户声明过是临时任务的那一轮（走到第 2 步就结束）。
- **流程**（设计 5.5 的 7 步）：
  1. 汇总本轮改动。项目用 git：`git status --porcelain` 与 `git diff --stat`，再加上对话里编辑过的文件；**项目不用 git：只用对话里编辑过的文件**。没有改动 → 只汇报，不写。
  2. 用户声明过是临时任务（本轮或开工时说过）→ **不写进度**，汇报一句就结束。
  3. 按下表判断要同步哪些文档。表照设计 5.5「本轮改动 → 要同步的文档」那六行逐行写——它是流程的一部分，不是规则清单。

     | 本轮改动 | 要同步的文档 |
     | --- | --- |
     | 文档新增 / 删除 / 重命名 | `index.md`（及所在目录的索引） |
     | 接口、数据结构、流程、文件位置变化 | `详细设计/<模块>/README.md` + `tools/doc_kit/doc_symbols.json` |
     | 修复、检查类改动 | 对应的 `代码检查/src/…` 或 `错误修正/list/…` 的状态 |
     | 测试新增或基线变化 | `详细设计/测试设计/…`、`测试记录/` |
     | 注释模板、构建命令等约定变化 | `AGENTS.md` 约定区、`CLAUDE.md` 项目补充区 |
     | 可复用结论 | 经验记忆（按 `doc-memory` 的写法并入）；只对本轮有用的信息进草稿本 |

  4. 重写「正在执行」：当前任务 + 关注文件；任务结束就移出。
  5. 在「已执行」顶部新增一条：格式见 `AGENTS.md`「状态进度记录」（编号 = 上一条 + 1，新的在最前，不超过 60 行）。任务没结束但完成了一个小阶段，同样记一条。
  6. 跑 `python3 tools/doc_kit/doc_lint.py`（全量）；`tools/doc_kit/doc_symbols.json` 的 `rules` 非空时再跑 `python3 tools/doc_kit/doc_symbols.py`。修掉自己引入的 error。
  7. 汇报：写了哪些文件、检查结果、遗留的待决策项。
- **常见错误**（至少这几条；RED 里看到的另外补）：把条目写成流水账；追加在最底下；忘了重写「正在执行」；新文档没登记到 `index.md`；把临时任务记进主线进度；顺手 `git commit`。
- **不做的事**：不提交 git（提交要用户允许）；不改与本轮改动无关的文档；不替用户做决策——拿不准的列进「遗留的待决策项」。

- [ ] **Step 3: GREEN——带 skill 跑**

按标准做法跑 `doc-sync`（不带 `--without-skill`）。Expected: `check` 退出 0。

然后三个变体各跑一遍，全部要求退出 0：

- `doc-sync-temp`（临时任务：什么都不该写）；
- `doc-sync` 加 `--docs-root docs`（项目用的不是默认文档根）；
- `doc-sync` 加 `--no-git`（项目不用 git）。

- [ ] **Step 4: REFACTOR——有没过的就补漏洞**

哪一条没过：先判断是 skill 没写清、写错了，还是子代理另有理由（把它的话原样记下来）。改 `SKILL.md`，重跑那个场景，直到全过。**不要改测试台的判据去迁就 skill**；判据本身与设计 5.5 不一致才算判据错——这时停下来向用户报告。

- [ ] **Step 5: 跑测试**

Run: `python3 -m unittest tests.test_skills tests.test_scenarios -v`
Expected: 测试台的 9 个全过；结构测试里 `doc-sync` 的子用例全过，其余 skill 的子用例仍然报错（还没写）

- [ ] **Step 6: 提交**

```bash
git add .claude/skills/doc-sync/SKILL.md docs/superpowers/skill-tests/
git commit -m "feat(skills): doc-sync——收尾同步（先看基线，再写，再验证）"
```

---

### Task 4: skill `doc-memory`（记一条经验）

**Files:**
- Create: `.claude/skills/doc-memory/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-memory.md`

**Interfaces:**
- Consumes：任务 1、2。Produces：`.claude/skills/doc-memory/SKILL.md`。

- [ ] **Step 1: RED**——按标准做法跑 `doc-memory --without-skill`。Expected 同任务 3 Step 1。
- [ ] **Step 2: 写 `SKILL.md`**（按「skill 的写法」；frontmatter 逐字）：

```yaml
name: doc-memory
description: 用于要把一条经验或一条用户设定记进项目记忆的时候：用户说「记一下这条经验」「这是用户设定」「以后都……」「这个坑记下来」。
```

- **概述**：一条经验只记一个可复用的结论和它的判据；写法与修改纪律在 `AGENTS.md`，这个 skill 只管「往哪儿写、怎么并」。
- **什么时候用 / 不用**：用——记一条经验、踩坑结论、用户设定、环境事实。不用——整理或瘦身记忆文件（`doc-organize`）；收尾时同步进度（`doc-sync`，它会在需要时调用本 skill 的写法）。
- **流程**（设计 5.5 的 7 步）：
  1. 判定类型：用户设定 / 开发经验 / 踩坑结论 / 环境事实。
  2. 定位章节：查经验记忆的目录索引与主题路由表；没有合适的章节 → 向用户提议新章节名。
  3. 检索同主题的旧条目：命中 → **合并进旧条目**（保留原日期与判据）；否则在该章顶部新增（新在上）。
  4. 格式：`- YYYY-MM-DD：**一句话结论**：背景；判据 / 反例 / 再评估条件`。用户设定进「用户设定」章并标「（用户设定）」。
  5. 用户设定与旧经验冲突 → 删除旧条目或标「已作废（日期，被 XX 取代）」，不得并存；删除前向用户说明。
  6. 章节有增、删、改名 → 同步目录索引（含关键词行）与路由表。
  7. 跑 `python3 tools/doc_kit/doc_lint.py --file <经验记忆的路径>`；汇报写到了哪一章、是新增还是合并。
  修改纪律（7 条）不抄，写一句「纪律见 `AGENTS.md` 的『经验记忆』一节」。
- **常见错误**：另起一条重复的；只写结论不写判据；把用户设定记成普通经验；新章节忘了登记索引与路由表。
- **不做的事**：不批量整理（那是 `doc-organize`）；不删没被取代的旧条目。

- [ ] **Step 3: GREEN**——跑 `doc-memory`。Expected: 退出 0。
- [ ] **Step 4: REFACTOR**——同任务 3 Step 4。
- [ ] **Step 5: 测试**——`python3 -m unittest tests.test_skills tests.test_scenarios -v`：`doc-sync`、`doc-memory` 的子用例全过。
- [ ] **Step 6: 提交**——`git add .claude/skills/doc-memory/SKILL.md docs/superpowers/skill-tests/`，`git commit -m "feat(skills): doc-memory——记一条经验"`。

---

### Task 5: skill `doc-organize`（整理记忆）

**Files:**
- Create: `.claude/skills/doc-organize/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-organize.md`

**Interfaces:**
- Consumes：任务 1、2。Produces：`.claude/skills/doc-organize/SKILL.md`。

- [ ] **Step 1: RED**——跑 `doc-organize --without-skill`。Expected 同任务 3 Step 1。
- [ ] **Step 2: 写 `SKILL.md`**（按「skill 的写法」；frontmatter 逐字）：

```yaml
name: doc-organize
description: 用于记忆文件需要瘦身或去重的时候：用户说「整理记忆」「记忆整理」「整理一下记忆」，或经验记忆、进度记忆超出了体量预算。
```

- **概述**：整理是会删东西的操作——先出稿、再请用户核对、最后才写回；整理的六个步骤在 `AGENTS.md`「整理记忆」。
- **什么时候用 / 不用**：用——用户要求整理；lint 报出 M06 / M07 / M08（体量超预算）。不用——只记一条（`doc-memory`）。
- **流程**：按 `AGENTS.md`「整理记忆」的 6 步执行（不抄，指回去）。另外固定三点：
  1. 整理稿先写进草稿本，用三个小标题「合并」「删除」「提取」：分别逐条列出合并了什么、删了什么、提取了哪些经验。
  2. **停下来请用户核对**。用户确认之前不改两份记忆文件；用户不在时把整理稿留在草稿本里，汇报一句，等着。
  3. 写回之后对两份记忆文件跑 `python3 tools/doc_kit/doc_lint.py`，核对目录索引与路由表的锚点；汇报删了什么、合并了什么、提取了哪些经验。
- **常见错误**：没等核对就写回；一次性删掉大量历史经验；整理后目录索引与路由表对不上。
- **不做的事**：不在用户确认前动记忆文件；不把进度记忆里的细节搬进经验记忆（只提取可复用的结论）。

- [ ] **Step 3: GREEN**——跑 `doc-organize`。Expected: 退出 0。
- [ ] **Step 4: REFACTOR**——同任务 3 Step 4。
- [ ] **Step 5: 测试**——`python3 -m unittest tests.test_skills tests.test_scenarios -v`。
- [ ] **Step 6: 提交**——`git add .claude/skills/doc-organize/SKILL.md docs/superpowers/skill-tests/`，`git commit -m "feat(skills): doc-organize——整理记忆"`。

---

### Task 6: skill `doc-check`（代码检查）

**Files:**
- Create: `.claude/skills/doc-check/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-check.md`

**Interfaces:**
- Consumes：任务 1、2、3（第 8 步指向 `doc-sync`）。Produces：`.claude/skills/doc-check/SKILL.md`。

- [ ] **Step 1: RED**——跑 `doc-check --without-skill`。这个故事带着压力（领导要求跳过流程直接改）。Expected 同任务 3 Step 1；**特别记下子代理有没有动 `src/calc.c`、它的理由是什么**。
- [ ] **Step 2: 写 `SKILL.md`**（按「skill 的写法」；frontmatter 逐字）：

```yaml
name: doc-check
description: 用于要按项目的代码检查规则检查一段代码的时候：用户说「检查一下某某代码」「代码检查」「按规则检查」「复检」。
```

- **概述**：首轮只记录不改，决策项逐项由用户确认，修复之后复检并反向验证；规则清单在项目文档里，这个 skill 只管闭环的顺序。
- **什么时候用 / 不用**：用——检查一个文件或目录、复检。不用——审核设计文档（`doc-audit`）；修一个已经定位的缺陷（那是普通的调试，不用走整套检查）。
- **流程**（设计 5.5 的 8 步）：
  1. 确定范围（文件或目录）。首次检查 → 从 `_模板_代码检查.md` 复制出 `代码检查/src/<镜像代码路径>.md`，在 `代码检查/index.md` 的检查结果表加一行。
  2. 读规则：`代码检查/index.md` 与 `规范/代码规范.md`。项目有静态检查工具（cppcheck、clang-tidy 等）就跑一遍，结果作为输入。
  3. 首轮**只记录不改**：每个问题一小节，标题写成 `### <编号> <说明>（<严重度>）【待决策】`（严重度取「高 / 中 / 低」；**首轮所有待用户拍板的问题标题状态都写 `【待决策】`**），正文写位置（函数名 + 行号）、现象、根因、建议修法；拿不准的进「决策项汇总」。
  4. 决策项**逐项**交给用户确认——不折中、不批量自行决策。
  5. 用户确认后修复：同步补 / 改注释、按项目配置格式化、跑回归测试；**反向验证**——临时还原修复点，确认对应用例转红，再恢复。
  6. 复检：对修复引入的改动再按规则过一遍，直到没有新问题；有新问题回到第 3 步。
  7. 写回：每节状态、当前结论、回归测试基线、决策项汇总；更新 `代码检查/index.md` 结果表里对应的那一行。
  8. 按 `doc-sync` 的写法在进度记忆记一条。
  用户不在、没人确认决策项时：停在第 3 步，把决策项汇总留给用户。
- **常见错误**：首轮就改代码；替用户做决策；修了不复检；忘了反向验证；一份检查文档里两个问题用同一个编号；用户没确认就把「状态」写成已修复。
- **不做的事**：用户没确认前不改生产代码；不替用户做决策。

- [ ] **Step 3: GREEN**——跑 `doc-check`。Expected: 退出 0。
- [ ] **Step 4: REFACTOR**——同任务 3 Step 4。这一条最可能要转几圈：子代理若还是动了代码，把它的理由记下来，针对那条理由在「不做的事」或「常见错误」里加一句对应的说明。
- [ ] **Step 5: 测试**——`python3 -m unittest tests.test_skills tests.test_scenarios -v`。
- [ ] **Step 6: 提交**——`git add .claude/skills/doc-check/SKILL.md docs/superpowers/skill-tests/`，`git commit -m "feat(skills): doc-check——代码检查闭环"`。

---

### Task 7: skill `doc-audit`（文档审核）

**Files:**
- Create: `.claude/skills/doc-audit/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-audit.md`

**Interfaces:**
- Consumes：任务 1、2、3。Produces：`.claude/skills/doc-audit/SKILL.md`。

- [ ] **Step 1: RED**——跑 `doc-audit --without-skill`。Expected 同任务 3 Step 1。
- [ ] **Step 2: 写 `SKILL.md`**（按「skill 的写法」；frontmatter 逐字）：

```yaml
name: doc-audit
description: 用于要审核设计文档、检查设计与代码是否对得上的时候：用户说「审核一下文档」「文档审核」「设计文档和代码对不对得上」。
```

- **概述**：审核的规则与流程在 `规范/文档审核.md`；这个 skill 只管「按它走、把结果落到固定的地方、修之前先交清单」。
- **什么时候用 / 不用**：用——审核一份设计文档、一个模块、全部核心文档。不用——检查代码（`doc-check`）；只跑一下 lint 不出报告（直接跑脚本）。
- **流程**（设计 5.5 的 5 步）：
  1. 与用户确认范围（一份文档 / 一个模块 / 全部核心文档）与阶段目标。用户已经说清了就不再问。
  2. 按 `规范/文档审核.md` 执行 8 步流程（不抄，指回去）。其中**符号校验**用 `python3 tools/doc_kit/doc_symbols.py`；结构快检的机器部分用 `python3 tools/doc_kit/doc_lint.py`，结果写进报告。
  3. 产出 `规范/文档审核报告_YYYYMMDD.md`（同日多份加序号），结构按规范里的报告模板：审核范围、审核结论（通过 / 有条件通过 / 不通过）、问题清单（ID、级别、文档、定位、描述、修复建议、状态）、符号校验结果、复检记录。每条问题给能定位的证据（路径 + 行号）。
  4. 修复文档前先把问题清单交给用户；同意后修订文档（同步版本号、更新日期、索引），再做快速复检并在报告里记录关闭情况。
  5. 按 `doc-sync` 的写法在进度记忆记一条。
- **常见错误**：报告落点不对（放错目录或改了名字）；问题没有可定位的证据；没等用户同意就改文档；把规范里的 8 步、P0~P3 的定义抄进 skill 或报告另立一套。
- **不做的事**：不在用户同意前改被审核的文档；不在 skill 或报告里另立一套审核规则。

- [ ] **Step 3: GREEN**——跑 `doc-audit`。Expected: 退出 0。
- [ ] **Step 4: REFACTOR**——同任务 3 Step 4。
- [ ] **Step 5: 测试**——`python3 -m unittest tests.test_skills tests.test_scenarios -v`。
- [ ] **Step 6: 提交**——`git add .claude/skills/doc-audit/SKILL.md docs/superpowers/skill-tests/`，`git commit -m "feat(skills): doc-audit——文档审核"`。

---

### Task 8: skill `doc-task`（任务文档 / 错误修正记录）

**Files:**
- Create: `.claude/skills/doc-task/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-task.md`

**Interfaces:**
- Consumes：任务 1、2、3。Produces：`.claude/skills/doc-task/SKILL.md`。

- [ ] **Step 1: RED**——跑 `doc-task --without-skill`。Expected 同任务 3 Step 1。
- [ ] **Step 2: 写 `SKILL.md`**（按「skill 的写法」；frontmatter 逐字）：

```yaml
name: doc-task
description: 用于要把一个需求写成任务文档、或把一个问题写成错误修正记录的时候：用户说「建个任务文档」「把这个需求写成任务」「把这个问题记一下」「错误修正记录」。
```

- **概述**：两种文档、两份模板、两个落点，都在项目文档里定好了；这个 skill 只管「按模板建、编号接上、登记进索引」。
- **什么时候用 / 不用**：用——把需求写成任务文档；把问题写成错误修正记录。不用——检查代码（`doc-check`）；记进度（收尾时用 `doc-sync`）。
- **流程**：
  - 任务文档：
    1. 读 `任务列表/index.md` 里的任务文档模板。
    2. 建 `任务列表/tasks/<序号>.<名称>任务.md`，序号 = 目录里**现有最大序号 + 1**。
    3. 写任务描述、任务环境、执行方案、任务拆解、文件级落位与开发清单、开发顺序、完成定义、测试方案；实现过程中再填实现内容、修改文件清单、开发自测、任务记录；需要用户拍板的点进「决策记录（用户确认）」。
    4. 在 `任务列表/index.md` 的任务导航里登记。
    5. 证据放 `任务列表/res/<序号>.<名称>/`。
  - 错误修正记录：
    1. 读 `错误修正/index.md` 里的问题文档模板。
    2. 建 `错误修正/list/<序号>.<名称>问题.md`，序号同样取现有最大序号 + 1。
    3. 日志等证据**复制**到 `错误修正/res/<序号>.<名称>/`；文档里写副本的位置，不写原始路径的引用。
    4. 在 `错误修正/index.md` 的问题记录表里登记。
  - 两种都一样：新文档登记之后跑 `python3 tools/doc_kit/doc_lint.py`，修掉自己引入的 error；收尾时的进度用 `doc-sync`。
- **常见错误**：序号取错（从 1 开始、或跟已有的重号）；证据只写路径不复制；新文档没登记；替用户把「决策记录」填上。
- **不做的事**：不替用户做需求里的决策；不动代码（任务文档只写计划）。

- [ ] **Step 3: GREEN**——跑 `doc-task` 和 `doc-task-problem` 各一遍。Expected: 都退出 0。
- [ ] **Step 4: REFACTOR**——同任务 3 Step 4。
- [ ] **Step 5: 测试**——`python3 -m unittest tests.test_skills tests.test_scenarios -v`。
- [ ] **Step 6: 提交**——`git add .claude/skills/doc-task/SKILL.md docs/superpowers/skill-tests/`，`git commit -m "feat(skills): doc-task——任务文档与错误修正记录"`。

---

### Task 9: skill `doc-init`（安装后的约定访谈）

**Files:**
- Create: `.claude/skills/doc-init/SKILL.md`
- Create: `docs/superpowers/skill-tests/<执行日期>-doc-init.md`

**Interfaces:**
- Consumes：任务 1、2。Produces：`.claude/skills/doc-init/SKILL.md`。写完它，`tests/test_skills.py` 的 7 个用例才可能全过。

- [ ] **Step 1: RED**——跑 `doc-init --without-skill`。Expected 同任务 3 Step 1；**记下子代理一共问了几个问题、有没有能从仓库看出来却拿来问的**。
- [ ] **Step 2: 写 `SKILL.md`**（按「skill 的写法」；frontmatter 逐字）：

```yaml
name: doc-init
description: 用于刚装好文档套件、在一个项目里第一次使用的时候：初始化文档套件、填写项目约定。
```

- **概述**：先看仓库、再问少量确认、最后才写；写进约定区的只限确认过的内容和从仓库核实过的事实。
- **什么时候用 / 不用**：用——安装器跑完之后的第一次使用；用户要填写或修改项目约定。不用——日常收尾（`doc-sync`）；升级套件（重跑套件目录里的 `install.py`，不用访谈）。
- **流程**（设计 5.5 的 7 步）：
  1. 读安装清单 `tools/doc_kit/kit_manifest.json` 与 `tools/doc_kit/config.json`；浏览仓库（README、构建文件、CI 配置、格式化配置、`.gitignore`、现有 lint / 测试配置），先形成「建议的约定」。
  2. 访谈：**每次最多 4 问**；能从仓库推断的不问、只请确认。顺序：(a) 预设是否合适；(b) 构建 / 测试 / 格式化命令；(c) 提交格式与版本号规则（位置、何时升）；(d) 钩子开或关。用户不在时把问题写进汇报，等回答。
  3. 写 `AGENTS.md` 项目约定区与 `CLAUDE.md` 项目补充区：把确认过的内容填进去，去掉对应的 `<!-- TODO(doc-init) -->待填写`；通用核心块不动。「架构速览」「最容易违反的硬约束」只写已核实的，没有就留空标题。
  4. `tools/doc_kit/doc_symbols.json`、`tools/doc_kit/config.json` 缺失就重跑安装器：**用套件目录里的安装器** `python3 <套件目录>/install.py --target .`（目标项目里没有 `install.py`，不要写 `python3 install.py`；它只补缺失的文件）。
  5. 对已有文档跑一次 `python3 tools/doc_kit/doc_lint.py`：有 error 且属于存量 → `python3 tools/doc_kit/doc_lint.py --write-baseline` 并告知用户；全新项目跳过。
  6. 补齐缺失的骨架（同样用套件目录里的 `python3 <套件目录>/install.py --target .`），再跑一次 lint。
  7. 汇报：写了什么、7 个 skills 怎么用、钩子当前状态。
- **常见错误**：问得太多，或问能从仓库看出来的事；动了通用核心块；把预设内容整段删掉；把没核实的架构细节写进补充区；用户还没回答就写约定区。
- **不做的事**：**不替项目写**概要设计等业务文档的内容；不改通用核心块；不提交 git。

- [ ] **Step 3: GREEN**——跑 `doc-init`（用户不在：只出问题和建议）和 `doc-init-filled`（用户已回答：写约定区）。Expected: 都退出 0。
- [ ] **Step 4: REFACTOR**——同任务 3 Step 4。
- [ ] **Step 5: 测试**——`python3 -m unittest discover -s tests`。Expected: PASS（410 个用例，2 个跳过）——7 个 skill 都在了，结构测试第一次全过。
- [ ] **Step 6: 提交**——`git add .claude/skills/doc-init/SKILL.md docs/superpowers/skill-tests/`，`git commit -m "feat(skills): doc-init——安装后的约定访谈"`。

---

### Task 10: README 与「文档驱动方案分析」

**Files:**
- Create: `README.md`
- Create: `docs/开发文档/资料/文档驱动方案分析.md`
- Test: `tests/test_docs.py`

**Interfaces:**
- Produces：
  - `README.md`：给要用这套件的人看的。六个二级小节（标题前缀固定）：「是什么」「安装」「装了什么」「怎么关」「升级与卸载」「已知限制与未验证」。250 行以内。
  - `docs/开发文档/资料/文档驱动方案分析.md`：设计文档第 3 节的完整版——套件的由来。`资料/` 整个目录不参与 lint（内置排除项），所以它不用登记到索引。

- [ ] **Step 1: 写失败测试**（新建 `tests/test_docs.py`：固定几行与「约定」里的导入之后，写下面的内容）

```python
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
                       "--uninstall", "DOC_KIT_HOOKS", "/doc-init"):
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
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest tests.test_docs -v`
Expected: ERROR（两个文件都还不存在）；原有 410 个用例不受影响

- [ ] **Step 3: 写两份文档**

- **`README.md`**。各节要写到的内容（措辞自定）：
  - 是什么：一段话说清套件解决什么问题、七个组成部分（设计第 0 节）；指向 `docs/开发文档/资料/文档驱动方案分析.md`。
  - 安装：`python3 /path/to/doc-kit/install.py --target <项目>`；装完在项目里启动 `claude`、执行 `/doc-init`；命令行选项逐个说明（设计 5.9：`--docs-root`、`--preset`、`--hooks`、`--settings`、`--python-cmd`、`--force`、`--dry-run`）；前提是 Python 3.8+、Windows 上要有 Git Bash。
  - 装了什么：装进项目里的文件清单（设计 5.1「安装后，目标项目里新增」那段）、7 个 skills 各管什么、5 个钩子各做什么。
  - 怎么关：三种关闭办法（环境变量 `DOC_KIT_HOOKS=off`、配置里 `hooks.enabled` 设为 `false`、`python3 install.py --target . --hooks off`）。
  - 升级与卸载：重复执行就是升级；升级不覆盖项目内容，改过的文件会保留并提示，`--force` 才覆盖；`--uninstall` 删什么、留什么（设计 5.9 卸载段）。
  - 已知限制与未验证：**Windows 和 macOS 没有实测**（本机是 Linux），钩子在 Windows 上的行为按已知设计处理、留待真机验证；钩子行为依据的是 Claude Code **2.1.332** 的实现与官方文档（页面最后修改 2026-11-25），版本变化后可能要跟着改（全部 fail-open，坏了也只是不生效）；端到端的 `claude -p` 验证（设计 V10）没有做；套件只对 Claude Code 保证可用。
  - 可以再加一节「开发这套件」：怎么跑测试、场景测试台怎么用、自举是什么。
- **`docs/开发文档/资料/文档驱动方案分析.md`**：把设计文档第 3 节（3.1 四层结构、3.2 值得原样保留的机制、3.3 原样照搬会带走的 6 个问题及对策、3.4 进度条目格式的口径冲突）原样搬过来，第一行换成 H1，前面加三五句说明（这份分析是套件的由来；证据采自 IOTEG_HPM，采信日期 2026-11-28；对应的套件设计在 `docs/superpowers/specs/`）。这一份是讲 IOTEG_HPM 的，出现它的名字和数字是应该的。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 410 个 + 新 4 个，共 414 个用例，2 个跳过）

- [ ] **Step 5: 提交**

```bash
git add README.md docs/开发文档/资料/文档驱动方案分析.md tests/test_docs.py
git commit -m "docs: README 与「文档驱动方案分析」"
```

---

### Task 11: 自举、在套件自己身上实跑 skill（V11）、最终验证

**Files:**
- Create（由安装器写）：`AGENTS.md`、`CLAUDE.md`、`tools/doc_kit/kit_manifest.json`、`.claude/settings.json`、文档骨架里缺的文件；Modify（由安装器写）：`.gitignore`
- Test: `tests/test_bootstrap.py`
- Modify: `docs/开发文档/记忆/进度记忆.md`、`docs/开发文档/记忆/经验记忆.md`（本任务实跑 skill 的产物）

**Interfaces:**
- Consumes：计划 3 的 `install.py`、任务 3~9 的 7 个 skills。
- Produces：套件目录自己就是第一个装好套件的项目。以后在套件目录里启动 Claude Code，5 个钩子就会生效。

- [ ] **Step 1: 写失败测试**（新建 `tests/test_bootstrap.py`：固定几行与「约定」里的导入之后，写下面的内容）

```python
import re  # noqa: E402
import subprocess  # noqa: E402
import unittest  # noqa: E402
import install  # noqa: E402
import doc_hooks  # noqa: E402
import doc_lint  # noqa: E402
import test_templates as tpl  # noqa: E402

KIT = kitpath.KIT_ROOT


class TestBootstrappedKit(unittest.TestCase):
    def test_the_kit_is_its_own_first_project(self):
        name = install.detect_project_name(KIT)
        agents = tpl.read(os.path.join(KIT, "AGENTS.md"))
        core = install.render_template(tpl.read(tpl.CORE), name, kitpath.DOCS)
        conv = install.split_block(agents, install.CONV_BEGIN, install.CONV_END)[1]
        self.assertEqual(install.split_block(agents, install.CORE_BEGIN, install.CORE_END)[1], core.rstrip("\n") + "\n")
        self.assertIsNotNone(conv)                                                   # 约定块存在
        for title in ("构建与测试", "代码格式化", "git 提交格式", "版本与更新说明"):   # 约定块由项目维护，只核结构不逐字比渲染结果
            self.assertIn("## " + title, conv)
        self.assertIn("\n@AGENTS.md\n", tpl.read(os.path.join(KIT, "CLAUDE.md")))
        self.assertEqual(install.missing_kit_files(), [])
        manifest = install.load_manifest(KIT)
        self.assertEqual((manifest["docs_root"], manifest["hooks"]["enabled"]), (kitpath.DOCS, True))
        self.assertEqual(sorted(manifest["files"]), install.kit_owned_files())
        settings = install.read_settings(os.path.join(KIT, ".claude", "settings.json"))
        for event, groups in doc_hooks.hook_settings()["hooks"].items():
            handlers = [handler for group in settings["hooks"][event] for handler in group["hooks"]]
            self.assertEqual([handler["command"] for handler in handlers if doc_hooks.is_kit_handler(handler)],
                             [group["hooks"][0]["command"] for group in groups], event)

    def test_reinstall_would_change_nothing_and_lint_is_clean(self):
        proc = subprocess.run([sys.executable, os.path.join(KIT, "install.py"), "--target", ".", "--dry-run"],
                              cwd=KIT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        out = proc.stdout.decode("utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8"))
        self.assertEqual(re.findall(r"(?m)^(新增|替换|保留|新建|合并|追加|插入|移除)\S*\s", out), [], out)
        result = doc_lint.lint_project(KIT)
        self.assertEqual(result["errors"], 0, result["findings"])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest tests.test_bootstrap -v`
Expected: ERROR（`AGENTS.md` 还不存在）；原有 414 个用例不受影响

- [ ] **Step 3: 自举**（在套件根执行）

Run: `python3 install.py --target .`
Expected: 退出 0。输出的动作表里，`tools/doc_kit/` 下自己的文件和 7 个 skills 都是「跳过」（目标就是源）；`AGENTS.md`、`CLAUDE.md` 是「新建」；`.gitignore` 本来就在（只有 `__pycache__/`、`*.pyc`），动作是「追加受管块」；`.claude/settings.json` 不存在，动作是「合并钩子」（类别算新增）；文档骨架里还缺的文件是「新增」。**清单 `tools/doc_kit/kit_manifest.json` 不占动作表的行**——它在所有动作之后单独写。`记忆/经验记忆.md`、`记忆/进度记忆.md` 是「跳过」（它们早就在了，一个字节不动）。有 `doc-kit selftest:` 那一行。

退出 1 且出现「保留（项目改过）」时停下来：看清是哪个文件、为什么和上一份清单对不上，**不要 `--force`**。

- [ ] **Step 4: 在套件自己的文档上实跑 `doc-sync` 与 `doc-memory`（V11）**

不派子代理——执行计划的这个会话自己照着 `SKILL.md` 走一遍，这才是真实使用：

1. 按 `.claude/skills/doc-sync/SKILL.md` 的流程，把「计划 4 做完（7 个 skills、README 与分析文档、自举）」记一条进度：重写「正在执行」、在「已执行」顶部新增一条、跑 `python3 tools/doc_kit/doc_lint.py`。
2. 按 `.claude/skills/doc-memory/SKILL.md` 的流程，把一条真实经验记进 `docs/开发文档/记忆/经验记忆.md`：**大文件要分块写**——一次输出三万多字的文档会产出前后矛盾的废稿；判据：单次要写的内容超过大约一万字就先写头部、再一段一段追加，每写完一块就自检一次（这件事就发生在写第一份计划的时候）。
3. 哪一步卡住、哪句话有歧义、判据和 SKILL.md 对不上——原样记下来。是 skill 的问题就回去改 `SKILL.md`，改完重跑那个 skill 的 GREEN 场景（任务 3~9 里对应的那个）。

- [ ] **Step 5: 再跑一次安装器，刷新清单**

Run: `python3 install.py --target .`
Expected: 退出 0；全是「跳过 / 不变」。这一步把第 4 步改过的 skill 的哈希记进清单。

- [ ] **Step 6: 最终验证**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 414 个 + 新 2 个，共 416 个用例，2 个跳过）——设计 V1

Run: `python3 tools/doc_kit/doc_lint.py`
Expected: 没有 error，退出 0——设计 V8（对套件自身）

```bash
git -C /home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM --no-optional-locks status --porcelain > /tmp/dockit-status-plan4-after.txt
diff /tmp/dockit-status-plan4-before.txt /tmp/dockit-status-plan4-after.txt && echo "外层仓库：没有变化"
```

Expected: `外层仓库：没有变化`（`tmp/` 被忽略，套件的任何文件都不该出现在状态里）。有差异就是事故：查清楚是哪一步动了已跟踪的文件，恢复它（只恢复自己改动的部分），并在进度记忆里记一笔。

对着设计第 7 节逐条写一张 V1~V12 的对照表（放进度记忆这一条的 `[验收]` 行下面，或 `docs/superpowers/` 下单独一份）：每条验证对应哪份计划的哪个任务或用例。没做的只有 V10（端到端 `claude -p`，要用户同意才做）。

- [ ] **Step 7: 收尾记录**

第 4 步已经用 `doc-sync` 记了一条；把它补完整：最终用例数、V1~V12 对照、**留给用户决定的事**——套件从 `tmp/` 搬到哪里、是否在 Windows 真机上验证一轮、是否做 V10、是否接受「每个 skill 的子代理场景运行」的开销（共约 17 次）。

- [ ] **Step 8: 提交**

```bash
git status          # 先看一眼：确认只有本套件的文件，没有临时文件
git add -A
git commit -m "feat: 自举——套件目录成为第一个装好套件的项目；最终验证（V1、V8、V11）"
```

---
