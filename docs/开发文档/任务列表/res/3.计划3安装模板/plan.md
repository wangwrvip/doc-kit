# doc-kit 实施计划 3：模板与安装器（kit/ 与 install.py）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 做出套件的全部模板（`AGENTS.md` 通用核心、`CLAUDE.md` 模板、两份预设、文档骨架）和安装器 `install.py`（安装 / 升级 / 卸载 / 自举），装进任何项目都不覆盖项目已有的内容。

**Architecture:** 模板都在 `kit/` 下，是「渲染源」，不含脚本本体。带 `{{…}}` 占位符的只有 `{{项目名}}`、`{{文档根}}`（骨架与 `CLAUDE.md` 模板）和 `{{DOCS_ROOT}}`（通用核心），其余占位一律写成 `<…>`。安装器是套件根下的单文件脚本：一组纯函数负责文本装配（受管块、按二级标题合并约定区、钩子设置的合并），`run_install` / `run_uninstall` 把流程串起来。装了什么、每个文件的哈希是多少，记在项目里的清单 `tools/doc_kit/kit_manifest.json`，升级和卸载都靠它判断「项目改过没有」。套件目录自己也是第一个被安装的项目（目标就是套件目录时跳过复制）。

**Tech Stack:** Python 3.8+ 标准库；测试用 `unittest`、`subprocess`、`tempfile`。

**Spec:** `docs/superpowers/specs/2026-11-28-doc-kit-design.md`（在套件根下）。本计划对应它的 5.1~5.5（目录布局、受管块、通用核心对照表、文档骨架、预设）、5.9（安装器），以及第 7 节的 V6、V8。

## 约定

- `$KIT` = 套件根 `IOTEG_HPM/tmp/doc-kit-ref/`；`$SRC` = 来源项目根 `/home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM`（**只读**）。相对路径都相对 `$KIT`，命令都在它下面执行。
- 测试文件开头是计划 1「约定」里的固定几行加 `import kitpath`。`tests/test_templates.py` 再导入 `re`、`shutil`、`unittest`、`doc_common`、`doc_lint`；`tests/test_install.py` 再导入 `argparse`、`contextlib`、`hashlib`、`io`、`json`、`re`、`shutil`、`subprocess`、`sys`、`tempfile`、`unittest`、`doc_common`、`doc_hooks`、`doc_lint`、`install`，以及 `import test_templates as tpl`（复用模板测试里的常量和 `h2`、`read`）。都在 `import kitpath` 之后，各占一行，带 `# noqa: E402`。测试文件的导入组统一写在文件开头，任务里不再单独补 import。
- 移植模板内容时参照的来源文件都在 `$SRC` 下，设计文档附录 B 有清单。读它们只是为了照着写，一个字都不要改。

## Global Constraints

- 不改 IOTEG_HPM 任何已跟踪文件，不在它里面留下任何文件；**不要运行** `$SRC/tools/doc_symbol_checker.py`。（设计 C5）
- **模板里不得出现来源项目的具体值**（设计 1.4 的反目标）：产品名与芯片名、项目名、作者名、邮箱、公司名、内网地址、开发机上的用户名与脚本路径、RTOS 与工具链名。邮箱、作者、公司一律写成 `<邮箱>`、`<作者>`、`<公司名>` 这样的尖括号占位。`tests/test_templates.py::TestNoSourceValues` 会扫 `kit/` 与 `install.py`。
- `{{…}}` 占位符只允许三个：`{{项目名}}`、`{{文档根}}`、`{{DOCS_ROOT}}`。
- 受管块的标记、钩子识别标记、清单文件名、`SKELETON_FILES` 逐字不能改。
- **安装器不覆盖项目已有内容**（设计 G6）：骨架只补缺失；项目改过的约定区、`CLAUDE.md` 项目补充区、骨架文档、skill、外来钩子配置，升级后逐字节不变；卸载时文档与约定区正文一律保留。
- 安装器退出码：`0` 成功；`1` 完成了但有警告（保留了项目改过的文件，或钩子自检没跑通）；`2` 中止（预检失败、设置文件不是严格 JSON、清单损坏、目标目录不存在）。
- `.claude/settings.json` 的合并方式和钩子写法，实现任务 9 时调用 `update-config` 技能核对一遍。
- 中文、3.8 兼容、注释、提交方式的要求与计划 1 的 Global Constraints 相同。
- **用例基线**：计划 1+2 完成后基线为 215 个用例（1 个跳过）。本计划各任务 Expected 里的「现有全部用例」都相对这个基线；不要写绝对总数，执行时以 `python3 -m unittest discover -s tests` 的实际输出为准。

## 文件结构

| 文件 | 职责 |
| --- | --- |
| `kit/agents/core.md` | `AGENTS.md` 通用核心块的正文（九个章节，文档根用 `{{DOCS_ROOT}}`） |
| `kit/agents/conventions.md` | 项目约定块的底稿：七个小节，每节一个 `<!-- TODO(doc-init) -->待填写` |
| `kit/agents/CLAUDE.md.tmpl` | `CLAUDE.md` 新建时的项目补充区骨架 |
| `kit/agents/gitignore.txt` | `.gitignore` 受管块的内容（一行；安装器读取并渲染，不是死模板） |
| `kit/presets/c-cpp-embedded/` | `conventions.md`（四个小节的内容）、`check-rules.md`（C1~C6）、`claude-extra.md`（项目补充区的填写提示） |
| `kit/presets/windows-powershell/conventions.md` | 「平台执行规范」一节的内容 |
| `kit/docs/**` | 文档骨架模板树，文件清单 = `doc_common.SKELETON_FILES` |
| `install.py` | 安装 / 升级 / 卸载 / 自举 |
| `tests/test_templates.py` | 模板的结构检查、来源值扫描、渲染后的 lint |
| `tests/test_install.py` | 文本装配、设置合并、文件与清单、安装与卸载的场景（V6） |

## Review Focus

设计里隐含、各任务的测试原本不会直接覆盖、最容易伤到使用者的五种情况。每一项后面写明归哪个任务，测试已经加进那个任务。另有一条尚未实测的 Windows 行为，单列在最后。

1. 目标项目已有 `.claude/settings.json` 且里面带注释：安装器必须中止并保持文件原样，不能把注释弄丢，也不能写坏文件；中止的时候别的文件也一个都不写。（任务 9、任务 12）
2. 目标路径里有空格和中文：安装和钩子自检都要照常通过。（任务 10、任务 13）
3. 目标不是 git 仓库：项目名取目录名，`.gitignore` 照常追加受管块，退出码是 0。（任务 12、任务 13）
4. 钩子在本机跑不起来（例如机器上一个 Python 解释器都找不到，或者 `--python-cmd` 指定的解释器不存在）：安装器必须明确警告、说清原因并给出 `--python-cmd` 的改法，退出码是 1，不能静默成功。（任务 10、任务 13）
5. 已经装过、项目改过约定区或 skill 或骨架：升级和卸载都不动它们，并明确告诉用户保留了什么。（任务 13、任务 14）
6. **Windows 上的端到端安装没有实测**：尤其是没有 Git Bash 时钩子自检的行为。`TestFreshInstall` 与 `TestExistingContent` 整类在 Windows 上跳过，真机验证留待用户决定；单元级用例保持跨平台。（任务 12）

---

### Task 1: `AGENTS.md` 通用核心 `kit/agents/core.md`

**Files:**
- Create: `kit/agents/core.md`
- Test: `tests/test_templates.py`（新建）

**Interfaces:**
- Produces（任务 8 的安装器、任务 1 之后的全部模板测试都用）：
  - `kit/agents/core.md`：通用核心块**里的正文**，不含首尾标记（标记由安装器加）。文档根写成 `{{DOCS_ROOT}}`。九个二级章节，顺序固定：基本规则、文档体系、经验记忆、状态进度记录、草稿本、整理记忆、任务流程、工具、钩子。十条规则各是一个三级标题，统一写成 `### 规则 N：…`。
  - 测试辅助（定义在 `tests/test_templates.py` 里，后面几个任务都用）：常量 `KIT`、`AGENTS_DIR`、`CORE`、`CONVENTIONS`、`CLAUDE_TMPL`、`GITIGNORE`、`PRESETS`、`SKELETON`、`CONVENTION_SECTIONS`、`TODO`；函数 `read(path)`、`kit_files(*parts)`。

- [ ] **Step 1: 写失败测试**（新建 `tests/test_templates.py`：固定几行与「约定」里的导入之后，写下面的内容）

```python
KIT = kitpath.KIT_ROOT
AGENTS_DIR = os.path.join(KIT, "kit", "agents")
CORE = os.path.join(AGENTS_DIR, "core.md")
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
        for name in ("doc-init", "doc-sync", "doc-memory", "doc-organize", "doc-check", "doc-audit", "doc-task",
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
    # 本任务提交时 kit/ 里只有 core.md、install.py 尚不存在；
    # 因此现在只扫描 core.md，从任务 2 起扫描范围扩展到其它模板与安装器。
    def test_templates_and_installer(self):
        paths = kit_files("kit") + ["install.py"]
        for rel in paths:
            path = os.path.join(KIT, *rel.split("/"))
            if not os.path.exists(path):
                continue
            text = read(path)
            for needle in SOURCE_ONLY:
                self.assertNotIn(needle, text, "%s 里出现了来源项目的值：%s" % (rel, needle))
            self.assertIsNone(EMAIL_RE.search(text), "%s 里出现了邮箱地址" % rel)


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
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestCore` 的用例因为 `core.md` 不存在报错；`TestNoSourceValues` 通过（`kit/` 还是空的，没有可扫描的文件）；现有全部用例不受影响

- [ ] **Step 3: 写 `kit/agents/core.md`**

来源是 `$SRC/AGENTS.md`（只读），逐条对照设计 5.3 的表。要点：

- 第一行是那句中文要求：「！请优先使用中文进行思考和推理，并输出最终结果！」。
- **基本规则**：十条规则各一个三级标题。规则 1~5、7、10 的正文原文照搬；规则 6 去掉四个 Doxygen 模板，改成一句「注释模板见下方项目约定」；规则 8 把点名的搜索工具改成「当前环境可用的联网搜索工具与已加载的 skills」；规则 9 原文保留，补一句「能交给脚本的检查用脚本跑（见「工具」）」。
- **文档体系**：文档根在 `{{DOCS_ROOT}}`；各目录的职责一览（照设计 5.4 的骨架树，一目录一行）；唯一入口规则（新增 / 删除 / 重命名文档要同步 `{{DOCS_ROOT}}/index.md`）。
- **经验记忆、草稿本、整理记忆、任务流程**：原文保留，路径换成 `{{DOCS_ROOT}}/…`。经验记忆的修改纪律只在核心里写这一处。
- **状态进度记录**：「正在执行 / 计划执行每次重写」「临时任务不更新进度」「上下文不足时优先记录」原文保留；「已执行」的格式说明与示例换成设计 5.3 的统一写法（含 `> [代码]` / `> [文档]` / `> [验收]` 行，以及「编号 = 上一条 + 1，新的在最前」「单条 ≤60 行，细节下沉到检查文档 / 任务文档」）。核心文件里用占位写法 `- N（YYYY-MM-DD）**一句话标题**`，**不要照抄设计里的具体编号与日期（795 / 2026-11-27）**；设计 5.3 的示例只说明字段与小标签，不是要抄的字面量。
- **工具**：七个 skills 的一览与触发条件（照设计 5.5 的表）；`python3 tools/doc_kit/doc_lint.py` 与 `python3 tools/doc_kit/doc_symbols.py` 两条命令；代码格式化的通用句（改代码要按项目配置格式化；SDK 与第三方库有自带 `.clang-format` 才用）；文档搜索（`rg`）原文保留。
- **钩子**：装了哪五个（会话启动注入「正在执行」摘要、提交提示词时识别临时任务与「上下文不足」、文档写完即检、压缩前提醒、收尾时的进度守卫）；会看到什么提醒；三种关闭办法（环境变量 `DOC_KIT_HOOKS=off`、配置 `hooks.enabled=false`、在套件目录执行 `python3 install.py --hooks off --target <项目根>`）。
- git 提交规范只留「必须由用户允许才能提交、禁止自动提交、内容多时分批」，提交格式写「见项目约定」；版本更新只留「有应用代码修改才升、一次提交只升一次、升前向用户确认」，版本号与更新说明的位置写「见项目约定」。结语「时间充足，不要着急！」保留。
- 全文不超过 200 行。

- [ ] **Step 4: 跑测试，确认通过**（带上来源文件，让「保留原文」的核对也跑）

Run: `DOC_KIT_SOURCE_AGENTS=/home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM/AGENTS.md python3 -m unittest tests.test_templates -v`
Expected: PASS（10 个用例，没有跳过）

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 10 个——9 个通过、1 个跳过——全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add kit/agents/core.md tests/test_templates.py
git commit -m "feat(kit): AGENTS.md 通用核心模板与模板结构测试"
```

---

### Task 2: 约定区底稿、`CLAUDE.md` 模板、`.gitignore` 受管块内容

**Files:**
- Create: `kit/agents/conventions.md`、`kit/agents/CLAUDE.md.tmpl`、`kit/agents/gitignore.txt`
- Test: `tests/test_templates.py`（追加）

**Interfaces:**
- Produces：
  - `kit/agents/conventions.md`：项目约定块的底稿。七个二级小节，顺序固定，每节正文只有一行 `<!-- TODO(doc-init) -->待填写`（预设的内容由安装器按二级标题填进仍是 TODO 的小节，见任务 8 的 `merge_h2_sections`）。
  - `kit/agents/CLAUDE.md.tmpl`：`CLAUDE.md` 新建时、引用块之后的项目补充区骨架。标题里可以用 `{{项目名}}`；三个二级小节各一个 `TODO` 占位。不含引用块。
  - `kit/agents/gitignore.txt`：一行 `{{DOCS_ROOT}}/记忆/草稿本.md`。
  - 测试辅助：常量 `CONVENTIONS`、`CLAUDE_TMPL`、`GITIGNORE`、`CONVENTION_SECTIONS`；函数 `h2(text)`（返回文本里的二级标题列表）。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_templates.py` 末尾）

```python
CONVENTIONS = os.path.join(AGENTS_DIR, "conventions.md")
CLAUDE_TMPL = os.path.join(AGENTS_DIR, "CLAUDE.md.tmpl")
GITIGNORE = os.path.join(AGENTS_DIR, "gitignore.txt")
CONVENTION_SECTIONS = ["注释模板", "代码格式化", "构建与测试", "git 提交格式", "版本与更新说明",
                       "平台执行规范", "临时目录"]


def h2(text):
    """文本里的二级标题（按出现顺序）。"""
    return re.findall(r"^## (.+?)\s*$", text, flags=re.M)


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
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: ERROR。三个测试类因为文件不存在报错；现有全部用例不受影响

- [ ] **Step 3: 写三个文件**

- **`conventions.md`**：开头一段前言（一行加粗说明：以下七节是**项目约定**，由本项目填写和维护，doc-kit 升级与卸载都不动这里的内容），然后七个小节，每节一行 `TODO`。**小节里只放这一行 TODO，不要另加说明注释或空正文**——安装器靠「正文只有 TODO 占位行」判断这一节还没填、可以用预设替换；预设替换的规则见任务 8 的 `merge_h2_sections`。
- **`CLAUDE.md.tmpl`**：

  ```markdown
  # {{项目名}}

  本文件只放这个项目的补充内容。通用规则在 `AGENTS.md`，由文件顶部的 `@AGENTS.md` 引入，不要在这里重复。

  ## 构建与测试速查

  <!-- TODO(doc-init) -->待填写

  ## 架构速览

  <!-- TODO(doc-init) -->待填写

  ## 最容易违反的硬约束

  <!-- TODO(doc-init) -->待填写
  ```

- **`gitignore.txt`**：`{{DOCS_ROOT}}/记忆/草稿本.md`，一行，末尾带换行。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 5 个，全部通过；执行时以实际输出为准）

另外单独跑一次来源值扫描，确认它这次真的扫到了 `kit/` 里的全部模板（任务 1 时只有 core.md）：

Run: `python3 -m unittest tests.test_templates.TestNoSourceValues tests.test_templates.TestScanCoverage -v`
Expected: PASS（2 个用例都通过；`TestScanCoverage` 断言 `kit/` 下文件数大于 0）

- [ ] **Step 5: 提交**

```bash
git add kit/agents/ tests/test_templates.py
git commit -m "feat(kit): 约定区底稿、CLAUDE.md 模板与 .gitignore 受管块内容"
```

---

### Task 3: 两份预设（`c-cpp-embedded`、`windows-powershell`）

**Files:**
- Create: `kit/presets/c-cpp-embedded/conventions.md`、`kit/presets/c-cpp-embedded/check-rules.md`、`kit/presets/c-cpp-embedded/claude-extra.md`
- Create: `kit/presets/windows-powershell/conventions.md`
- Test: `tests/test_templates.py`（追加）

**Interfaces:**
- Produces：
  - 预设目录下的 `conventions.md`：只含约定区七个小节里的一部分，二级标题必须与底稿**逐字相同**（安装器按标题合并）。正文里不能再有 `TODO` 占位。
  - `c-cpp-embedded/check-rules.md`：六个三级标题 `### C1 整数溢出与符号转换` … `### C6 C/C++ 特有陷阱`，由安装器追加到新建的 `代码检查/index.md` 的规则清单末尾。
  - `c-cpp-embedded/claude-extra.md`：三个三级标题，对应 `CLAUDE.md` 项目补充区的三个小节；新建 `CLAUDE.md` 时接在骨架后面。
  - 测试辅助：常量 `PRESETS`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_templates.py` 末尾）

```python
PRESETS = os.path.join(KIT, "kit", "presets")


class TestPresets(unittest.TestCase):
    def test_conventions_fit_the_conventions_area(self):
        names = sorted(os.listdir(PRESETS))
        self.assertEqual(names, ["c-cpp-embedded", "windows-powershell"])
        for name in names:
            text = read(os.path.join(PRESETS, name, "conventions.md"))
            with self.subTest(name):
                self.assertTrue(h2(text))
                self.assertLessEqual(set(h2(text)), set(CONVENTION_SECTIONS))
                self.assertNotIn(TODO, text)

    def test_cpp_preset_uses_placeholders_for_people_and_company(self):
        text = read(os.path.join(PRESETS, "c-cpp-embedded", "conventions.md"))
        self.assertEqual(h2(text), ["注释模板", "代码格式化", "git 提交格式", "版本与更新说明"])
        for tag in ("@brief", "@param", "@return", "@file", "@par 修改日志"):
            self.assertIn(tag, text)
        for placeholder in ("<作者>", "<邮箱>", "<公司名>"):
            self.assertIn(placeholder, text)
        self.assertIn("clang-format", text)
        self.assertIn("[M:<模块/任务>]", text)

    def test_cpp_preset_check_rules(self):
        text = read(os.path.join(PRESETS, "c-cpp-embedded", "check-rules.md"))
        self.assertEqual(re.findall(r"^### (C\d) ", text, flags=re.M), ["C1", "C2", "C3", "C4", "C5", "C6"])
        bodies = re.split(r"^### C\d .+$", text, flags=re.M)[1:]
        self.assertEqual(len(bodies), 6)
        self.assertTrue(all(body.strip() for body in bodies))

    def test_powershell_preset(self):
        text = read(os.path.join(PRESETS, "windows-powershell", "conventions.md"))
        self.assertEqual(h2(text), ["平台执行规范"])
        for needle in ("-LiteralPath", "-Encoding utf8", "Invoke-Expression", "-WhatIf", "$LASTEXITCODE"):
            self.assertIn(needle, text)

    def test_cpp_preset_claude_extra(self):
        text = read(os.path.join(PRESETS, "c-cpp-embedded", "claude-extra.md"))
        self.assertEqual(re.findall(r"^### (.+?)\s*$", text, flags=re.M),
                         ["构建与测试速查", "架构速览", "最容易违反的硬约束"])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestPresets` 的用例因为目录不存在失败；现有全部用例不受影响

- [ ] **Step 3: 写四个文件**（来源都在 `$SRC/AGENTS.md` 与 `$SRC/docs/开发文档/代码检查/index.md`，只读）

- **`c-cpp-embedded/conventions.md`**，四个小节依次是：
  - `## 注释模板`：规则 6 里的四个 Doxygen 模板原文（函数、文件头、全局变量、类 / 结构体）。作者、邮箱、公司名换成 `<作者>`、`<邮箱>`、`<公司名>`；日期与版本号换成 `<创建日期>`、`<版本>`；示例里的文件名、变量名可以保留通用的。
  - `## 代码格式化`：原文里 `clang-format` 的那几句（依据项目目录的 `.clang-format`；SDK 与第三方库有自带的才用，没有就不格式化）。
  - `## git 提交格式`：原文的格式列表。
  - `## 版本与更新说明`：原文的版本规则，具体文件路径换成 `<版本号文件>`、`<更新说明文件>`。
- **`c-cpp-embedded/check-rules.md`**：设计 5.4 给了对应关系（来源的 1→C1，2→G3 + C2，3→C3，4→C4，5→G4，6→G1，7→G2，8→C5，9 + 11→C6，10→G5，12→G6，13→G7，14→G8）。只写 C1~C6 六类，每类保留来源里的检查要点，去掉项目特定的例子（芯片名、模块名），每个 3~8 行。标题逐字是：`### C1 整数溢出与符号转换`、`### C2 内存分配与释放`、`### C3 数组、字符串与缓冲区边界`、`### C4 指针有效性`、`### C5 严格别名、对齐与大小端`、`### C6 C/C++ 特有陷阱`。
- **`c-cpp-embedded/claude-extra.md`**：三个三级标题各写一段「这一节该写什么」的提示（C/C++ 嵌入式项目的构建与测试入口、平台与分层、硬约束的典型来源），不写任何具体项目的内容。
- **`windows-powershell/conventions.md`**：一个二级小节 `## 平台执行规范`，正文是来源里「windows & PowerShell 执行规范」整节原文（原来的子标题降成三级）。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 5 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add kit/presets/ tests/test_templates.py
git commit -m "feat(kit): C/C++ 嵌入式预设与 Windows PowerShell 预设"
```

---

### Task 4: 文档骨架（一）——入口、概要设计、记忆三件

**Files:**
- Create: `kit/docs/index.md`、`kit/docs/概要设计.md`、`kit/docs/记忆/经验记忆.md`、`kit/docs/记忆/进度记忆.md`、`kit/docs/记忆/草稿本.md`
- Test: `tests/test_templates.py`（追加）

**Interfaces:**
- Produces：
  - `kit/docs/**` 是文档骨架的复制源：相对 `kit/docs/` 的路径与 `doc_common.SKELETON_FILES` 逐项对应（任务 7 整体核对）。
  - 测试辅助：常量 `SKELETON`（= `kit/docs`）；字典 `SKELETON_H2`（骨架文档 → 它应有的二级标题前缀，按顺序；任务 5、6 往里 `update`）；函数 `skeleton(rel)`（骨架文档的绝对路径）。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_templates.py` 末尾）

```python
SKELETON = os.path.join(KIT, "kit", "docs")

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
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: ERROR。三个用例都因为 `kit/docs/` 下没有文件报错；现有全部用例不受影响

- [ ] **Step 3: 写五份骨架文档**

通用写法：第一行是 H1；给项目填的地方用 `<…>` 尖括号占位；每个小节下面用一两句括号说明「这里写什么」，项目填写时把说明换掉。参考来源（`$SRC/docs/开发文档/` 下，只读）只看结构，不搬内容，更不能出现来源项目的值。

| 文件 | 写什么 |
| --- | --- |
| `index.md` | `# {{项目名}} 开发文档`；一句话入口说明；一行 `` 文档根：`{{文档根}}` ``；加粗提醒**新增 / 删除 / 重命名文档后必须同步本索引**（每行只写一句话结论，不抄正文）；目录表两列「文档 / 说明」，一行一个相对链接加一句话说明，至少链接到测试里那十一份（含 `[资料](资料/)`）；「各模块详细设计」暂时没有真实链接，把行的写法放进围栏代码块：` \| [<模块名>](详细设计/<模块名>/README.md) \| 一句话结论 \| `；最后一段「怎么读」：新接手 → 概要设计 → 进度记忆「正在执行」→ 经验记忆「用户设定」。不超过 100 行，每行不超过 200 字符（I02） |
| `概要设计.md` | `# {{项目名}} 概要设计`；空一行后一行 `更新日期：` + 写模板当天的日期（复制进项目后要满足 D01：前 30 行内有日期）；五个小节各写「这里写什么」，项目内容用 `<模块名>`、`<外部系统名>` 这类占位 |
| `记忆/经验记忆.md` | `# 经验记忆`。「使用说明」：这是什么（长期经验库；一条 = 一个可复用结论 + 判据 / 反例 / 再评估条件）、推荐阅读顺序（先读用户设定 → 查路由表 → 只读命中的章节 → 先看加粗结论）、条目格式 `` - YYYY-MM-DD：**一句话结论**：背景/判据/反例/再评估条件。 ``；修改纪律**不在这里写**，只留一句「修改纪律见 `AGENTS.md` 的『经验记忆』一节」。「目录索引」：两行引用块说明星级，然后四条纯锚点链接，锚点逐字是 `#使用说明先读这里`、`#目录索引`、`#主题路由表按场景跳转`、`#用户设定优先级最高冲突时以此为准`（星级依次 ⭐、⭐⭐⭐、⭐⭐、⭐⭐⭐）。「主题路由表」：表头三格「你正在做 / 遇到」「先读」「再深入」，一行示例 ` \| 任何任务 \| 用户设定 \| 使用说明 \| `（M04 要求每行有一格能对上某个二级标题）。「用户设定」：一句「（暂无。用户给出的设定记在这里，优先级最高。）」加一行格式说明（每条写日期与用户原话）。四个必备章之后**不放**主题章节 |
| `记忆/进度记忆.md` | `# 进度记忆`；「正在执行」正文是 `（无）` 加一行引用块说明「写当前任务、已完成与未完成的步骤、关注文件；每次重写，旧状态及时清除」；「计划执行」正文 `（无）`；「已执行」正文留空，只放一行引用块「条目格式见 `AGENTS.md`『状态进度记录』」。**不要放示例条目**：示例的编号会被 M05、M06 当成真实条目 |
| `记忆/草稿本.md` | `# 草稿本`；用途说明（放临时信息、临时决策、用户临时输入；不入库；正式内容写进进度记忆与经验记忆之后及时清理）；三个小节各一行「写什么」。不用 `{{…}}` 占位 |

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 3 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add kit/docs/ tests/test_templates.py
git commit -m "feat(kit): 文档骨架（一）入口、概要设计、记忆三件"
```

---

### Task 5: 文档骨架（二）——详细设计两个、测试设计、规范两份

**Files:**
- Create: `kit/docs/详细设计/_模板_模块README.md`、`kit/docs/详细设计/测试设计/README.md`
- Create: `kit/docs/规范/文档审核.md`、`kit/docs/规范/代码规范.md`
- Create: `kit/docs/代码检查/src/_模板_代码检查.md`
- Test: `tests/test_templates.py`（追加）

**Interfaces:**
- Produces：
  - 两个 `_模板` 文件：复制成真实文档时用的空白模板。日期写成占位 `<YYYY-MM-DD>`，复制的人必须换成当天日期——忘了就会被 D01 报出来。
  - 不是模板、但落在 D01 范围里的三份（`测试设计/README.md`、`文档审核.md`、`代码规范.md`）：自带一行真实的 `更新日期：`，值 = 这份骨架最后修改的日期（以后改了骨架内容要同步改它）。
  - `SKELETON_H2` 多了五个文件。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_templates.py` 末尾）

```python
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
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: ERROR / FAIL。结构测试因为五个文件不存在报错，模板测试因为读不到文件报错；现有全部用例不受影响

- [ ] **Step 3: 写五份骨架文档**

写法同任务 4（H1 开头、`<…>` 占位、括号说明「这里写什么」）。骨架里的 `{{项目名}}`、`{{文档根}}` 安装时都会被替换，模板文件也不例外。

| 文件 | 写什么 |
| --- | --- |
| `详细设计/_模板_模块README.md` | `# <模块名> 模块详细设计`；空一行后 `更新日期：<YYYY-MM-DD>`；八个二级小节按 `SKELETON_H2`。「接口定义」说明每个函数按「签名 / 参数 / 返回 / 错误码」写，并给一个围栏代码块的样例；「流程」提示用 Mermaid 或编号步骤；「修改日志」一张三列表格（日期 / 版本 / 说明）。60 行以内 |
| `详细设计/测试设计/README.md` | `# {{项目名}} 测试设计`；`更新日期：` + 这份骨架最后修改的日期；五个小节。「分层与目录」用 `<…>` 占位列出单元 / 集成 / 上板几层与对应目录；「模块索引」一张表（模块 / 用例文档 / 状态），行的写法放围栏代码块；其余三节各两三句 |
| `规范/文档审核.md` | 从 `$SRC/docs/开发文档/规范/文档审核.md` 移植（只读），去掉项目专项。`# 文档审核规范`；`更新日期：` + 最后修改的日期；十三个二级小节按 `SKELETON_H2`。「审核流程」八步：范围确认 → 结构快检 → 一致性检查 → 质量检查 → 符号校验 → 风险检查 → 输出结论 → 回归复检；「符号校验」一步写明两条命令（相对项目根）：`python3 tools/doc_kit/doc_symbols.py` 与 `python3 tools/doc_kit/doc_lint.py`。问题分级 P0~P3、结论标准（通过 / 有条件通过 / 不通过）、报告模板沿用来源的结构 |
| `规范/代码规范.md` | `# {{项目名}} 代码规范`；`更新日期：` + 最后修改的日期；四个小节各写「写什么」，具体条目用 `<…>` 占位；「注释」一节写一句「注释模板见 `AGENTS.md` 的『项目约定』」 |
| `代码检查/src/_模板_代码检查.md` | `# <代码文件路径> 模块代码检查`；头部三行 `检查日期：<YYYY-MM-DD>`、`检查依据：`（`` `{{文档根}}/代码检查/index.md` ``、`` `{{文档根}}/规范/代码规范.md` ``）、`检查文件：<路径>`；十一个二级小节按 `SKELETON_H2`。「状态日志」一张表（日期 / 状态 / 说明）；「高」「中」「低」三节各放一个示例小节，标题逐字是 `### <前缀><序号> <标题>（<严重度>）【<状态>】`，下面用列表写「位置 / 现象 / 影响 / 建议 / 用户决策」；并用一句话说明编号 = 本文档前缀 + 序号、状态取值只有这几种：待决策 / 待用户复审 / 已修复（日期）/ 已处理 / 不修复（原因）。「决策项汇总」一张表，表头第一列是「问题编号」。80 行以内 |

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 2 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add kit/docs/ tests/test_templates.py
git commit -m "feat(kit): 文档骨架（二）详细设计、测试设计、规范、代码检查模板"
```

---

### Task 6: 文档骨架（三）——代码检查、任务列表、错误修正、测试记录、占位目录

**Files:**
- Create: `kit/docs/代码检查/index.md`、`kit/docs/任务列表/index.md`、`kit/docs/错误修正/index.md`
- Create: `kit/docs/测试记录/README.md`、`测试日志.md`、`用例执行记录.md`、`缺陷与异常.md`、`测试报告.md`
- Create: 六个 `.gitkeep`：`kit/docs/任务列表/tasks/`、`任务列表/res/`、`错误修正/list/`、`错误修正/res/`、`测试记录/证据/`、`资料/`
- Test: `tests/test_templates.py`（追加）

**Interfaces:**
- Produces：
  - `kit/docs/代码检查/index.md` 的规则清单末尾有一行标记 `<!-- doc-kit:preset-check-rules -->`：安装器**新建**这个文件时，在这一行的位置换成预设的检查规则（任务 11）；文件已存在就永远不再动它。
  - `SKELETON_H2` 多了四个文件；`kit/docs/` 下的文件清单凑齐 `doc_common.SKELETON_FILES`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_templates.py` 末尾）

```python
SKELETON_H2.update({
    "代码检查/index.md": ["纪律", "规则清单", "需要进行复检", "检查结果"],
    "任务列表/index.md": ["命名与证据目录", "任务文档模板", "任务导航"],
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
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: ERROR / FAIL。八个文件和六个占位都还不存在；现有全部用例不受影响

- [ ] **Step 3: 写八份骨架文档和六个空占位**

写法同任务 4。给不出真实链接的表格行一律放围栏代码块（围栏里的内容不算链接，L01 / I01 都不查）。

| 文件 | 写什么 |
| --- | --- |
| `代码检查/index.md` | `# 代码检查`；一段说明：每个源文件建一份 `代码检查/src/<镜像代码路径>.md`，从 `_模板_代码检查.md` 复制。`## 纪律`：三条（先别直接改代码，只记录问题；一个问题一个问题讨论；修改处补注释）。`## 规则清单`：八个三级标题，名称逐字是 `### G1 控制流完整性`、`### G2 错误处理与返回值检查`、`### G3 资源配对与释放（文件、套接字、锁、连接）`、`### G4 并发与共享状态`、`### G5 逻辑清晰度、性能与过度设计`、`### G6 入口参数检查`、`### G7 注释完整性与时效性`、`### G8 代码尽可能简洁`，各 2~4 行检查要点——取自 `$SRC/docs/开发文档/代码检查/index.md` 的对应条目（对应关系见任务 3），去掉芯片名、模块名这类项目例子；G8 下面保留来源里的细分小类（条件表达式、单行语句与花括号、空循环体等），用四级标题、各两三行。清单末尾单独一行 `<!-- doc-kit:preset-check-rules -->`。`## 需要进行复检`：写复检的触发条件。`## 检查结果`：五列表格（日期 / 模块 / 文档 / 回归测试 / 状态），行的写法放围栏代码块 |
| `任务列表/index.md` | `# 任务列表`；属性表（两行两列：当前版本 / 更新日期，值用 `<…>`）。`## 命名与证据目录`：任务文档 `任务列表/tasks/<序号>.<名称>任务.md`，证据目录 `任务列表/res/<序号>.<名称>/`。`## 任务文档模板`：一个围栏代码块，是完整的任务文档骨架，小节依次是任务描述、任务环境、执行方案、任务拆解、文件级落位建议、按文件级开发清单、开发顺序、完成定义（DoD）、测试方案、实现内容、修改文件清单、开发自测、**决策记录（用户确认）**、任务记录（照 `$SRC/docs/开发文档/任务列表/index.md` 的模板泛化）。`## 任务导航`：三个三级小节（按实施顺序 / 按模块 / 按阶段），各一张空表 |
| `错误修正/index.md` | `# 错误修正`；属性表。`## 命名与证据目录`：问题文档 `错误修正/list/<序号>.<名称>问题.md`；证据**复制副本**到 `错误修正/res/<序号>.<名称>/`，不写引用路径。`## 问题文档模板`：围栏代码块，小节依次是问题描述、关联文档、问题环境、参考方案、解决方案（实现内容 / 修改文件清单 / 测试验证方案 / 测试验证结果）。`## 问题记录表`：一张空表 |
| `测试记录/README.md` | `# 测试记录`。`## 记录文件表`：四行，分别链接到测试日志 / 用例执行记录 / 缺陷与异常 / 测试报告，各一句说明。`## 总体进展`、`## 环境信息`、`## 测试入口` 各一两句「写什么」 |
| `测试记录/测试日志.md`、`用例执行记录.md`、`缺陷与异常.md`、`测试报告.md` | 各一份：第一行 H1，一段「这份文件记什么、什么时候记」，再给一张空表或几个小节标题。结构参考 `$SRC/docs/测试记录/README.md`（只读）。不在 D01 范围内，不用放日期 |
| 六个 `.gitkeep` | 空文件（0 字节） |

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 3 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add kit/docs/ tests/test_templates.py
git commit -m "feat(kit): 文档骨架（三）代码检查、任务列表、错误修正、测试记录"
```

---

### Task 7: 骨架整体核对——文件清单、占位符、渲染后过一遍 lint（V8）

**Files:**
- Modify（只在核对不通过时）：`kit/docs/**`
- Test: `tests/test_templates.py`（追加）

**Interfaces:**
- Consumes：`doc_lint.lint_project`（计划 1 任务 3）、`kitpath.make_project`
- Produces：
  - 测试辅助：函数 `rendered(text)`（骨架文档安装后的样子：三个占位符分别换成「示例项目」和默认文档根）。
  - 从本任务起，`kit/` 是一份完整、自洽的模板源：安装器（任务 11）只管替换占位符，不需要再为 lint 做任何修补。

- [ ] **Step 1: 写核对测试**（追加到 `tests/test_templates.py` 末尾）

```python
def rendered(text):
    """骨架文档安装后的样子：安装器的 render_template 做的就是这三步替换。"""
    for key, value in (("{{项目名}}", "示例项目"), ("{{文档根}}", kitpath.DOCS), ("{{DOCS_ROOT}}", kitpath.DOCS)):
        text = text.replace(key, value)
    return text


class TestSkeletonRendered(unittest.TestCase):
    def test_file_list_matches_the_skeleton_constant(self):
        self.assertEqual(kit_files("kit", "docs"), sorted("kit/docs/" + p for p in doc_common.SKELETON_FILES))

    def test_only_the_three_placeholders_are_used(self):
        allowed = {"{{项目名}}", "{{文档根}}", "{{DOCS_ROOT}}"}
        for rel in kit_files("kit"):
            found = set(re.findall(r"\{\{[^{}]*\}\}", read(os.path.join(KIT, *rel.split("/")))))
            self.assertLessEqual(found, allowed, rel)

    def lint(self, files):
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
```

- [ ] **Step 2: 跑测试**

Run: `python3 -m unittest discover -s tests`
Expected: 前两条（文件清单、占位符）通过；后两条很可能**失败**——lint 报出骨架里的死链、对不上的锚点、缺日期、没被链接的文档等。把报出来的每一条都记下来

- [ ] **Step 3: 把骨架修到 lint 完全干净**

只改 `kit/docs/**` 里对应的文件。**不要**为了过测试去改 lint 规则、往 `config.json` 的 `exclude` / `rules` 里加例外，或者在测试里放宽断言。常见的几类：

- L01 / I01：某个文档没有被链接到。从 `index.md` 或它所在目录的入口文档加一行链接；给不出真实链接的示例行放进围栏代码块。
- L02：纯锚点链接的写法与标题对不上。用 `python3 -c 'import sys; sys.path.insert(0, "tools/doc_kit"); import doc_lint; print(doc_lint.slugify("标题"))'` 查出应有的锚点。
- D01：`概要设计.md`、`测试设计/README.md`、`文档审核.md`、`代码规范.md` 的前 30 行里要有 `更新日期：YYYY-MM-DD`；两份模板复制成真实文档后也要有。
- T01：还有没被替换的 `{{…}}`——说明用到了三个以外的占位符，改成 `<…>` 写法。
- I02：`index.md` 有超过 200 字符的行。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 4 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add kit/docs/ tests/test_templates.py
git commit -m "test(kit): 骨架整体核对——清单、占位符、渲染后 lint 干净（V8）"
```

---

### Task 8: `install.py`（一）——文件头与文本装配的纯函数

**Files:**
- Create: `install.py`（套件根）
- Create: `tests/test_install.py`
- Test: `tests/test_install.py`

**Interfaces:**
- Produces（后面五个任务都用；调用方拿到 `None` 就表示「不用写」）：

  ```text
  # install.py 顶部
  KIT_ROOT = os.path.dirname(os.path.abspath(__file__))     # 套件根 = install.py 所在目录
  #   把 <KIT_ROOT>/tools/doc_kit 加进 sys.path（已经在就不再加），再 import doc_common、doc_hooks

  # 受管块的标记（逐字，设计 5.2 / 5.9）
  CORE_BEGIN = "<!-- doc-kit:core begin -->"             CORE_END = "<!-- doc-kit:core end -->"
  CONV_BEGIN = "<!-- doc-kit:conventions begin -->"      CONV_END = "<!-- doc-kit:conventions end -->"
  CLAUDE_BEGIN = "<!-- doc-kit:claude begin -->"         CLAUDE_END = "<!-- doc-kit:claude end -->"
  GIT_BEGIN = "# >>> doc-kit begin >>>"                  GIT_END = "# <<< doc-kit end <<<"
  PRESET_RULES_MARKER = "<!-- doc-kit:preset-check-rules -->"
  CLAUDE_REF_BODY = "@AGENTS.md\n\n> 上面一行把 `AGENTS.md` 的规则引进本文件；这个块由 doc-kit 维护，安装后不再改动。下面是这个项目自己的补充内容。\n"
  SKILLS = ("doc-init", "doc-sync", "doc-memory", "doc-organize", "doc-check", "doc-audit", "doc-task")
  PRESETS = ("c-cpp-embedded", "windows-powershell")
  SETTINGS_FILES = {"project": ".claude/settings.json", "local": ".claude/settings.local.json"}
  MANIFEST = "tools/doc_kit/kit_manifest.json"

  def render_block(begin: str, end: str, body: str) -> str
  #     begin + "\n" + body.rstrip("\n") + "\n" + end + "\n"
  def split_block(text: str, begin: str, end: str) -> tuple
  #     (块前, 块内正文 | None, 块后)。正文不含 begin 后面紧跟的那个换行，块后不含 end 后面紧跟的那个换行（有就去掉）：
  #     "甲\n<b>\n块内\n<e>\n乙\n" 切出来是 ("甲\n", "块内\n", "乙\n")。没有 begin → (text, None, "")；
  #     有 begin 没有 end → 块内到文末，块后是空串
  def upsert_block(text: str, begin: str, end: str, body: str) -> str
  #     有块：整体替换，块前与块后逐字节不变；没有块：追加到末尾，与原内容之间空一行（原文只有空白就直接写块）
  #     原文里有 \r\n 时，新写进去的块也用 \r\n
  def remove_block(text: str, begin: str, end: str, keep_body: bool = False) -> str
  #     没有块 → 原样返回。删掉之后块前与块后之间最多留一个空行；前面没有内容 → 后面顶格；后面没有内容 → 以单个换行结尾
  #     keep_body=True：只摘掉首尾标记，正文留下；正文是空白时等同于整块删除
  def merge_h2_sections(base: str, *parts: str) -> str
  #     按二级标题合并预设内容，只填空缺、不覆盖已有正文：
  #     结果 = base 第一个二级标题之前的内容 + base 的各个二级小节（顺序与正文原样保留）。
  #     某个小节在 parts 里也有同名（标题逐字相同）的节时——
  #       base 正文 strip() 为空、或只由 `<!-- TODO(doc-init) -->待填写` 占位行组成（含首尾空白）
  #         → 用 parts 里的正文替换它（保留原小节末尾、最后一个非空行之后的空行，与下一节之间仍空一行）；
  #       否则（底稿或项目已经写了实际内容）→ 原样保留 base 正文，绝不追加 parts 内容。
  #     parts 里 base 没有的小节、parts 的前言都丢弃
  def render_template(text: str, project_name: str, docs_root: str) -> str
  #     {{项目名}} → project_name；{{文档根}} 与 {{DOCS_ROOT}} → docs_root
  def build_conventions(presets, kit_root: str = KIT_ROOT) -> str
  #     merge_h2_sections(kit/agents/conventions.md, 各预设的 conventions.md)
  def build_claude_skeleton(presets, kit_root: str = KIT_ROOT) -> str
  #     CLAUDE.md.tmpl + 各预设的 claude-extra.md（有才接，之间空一行）；返回的是没渲染的文本
  def update_agents_md(existing, core_body: str, conventions_body: str, is_upgrade: bool)
  #     不存在 → 核心块 + 空行 + 约定块。已有核心块 → 只替换核心块正文（设计 5.2：约定块归项目，升级时不动）。
  #     约定块只在「首次安装且还没有」时写入：没有约定块时，首次安装追加（空一行），升级 → 不补（项目删掉的块不补回）。
  #     都没有块：首次安装两个块一起追加到末尾（空一行）；升级 → None。结果与原文相同 → None
  def update_claude_md(existing, claude_body: str, skeleton_body, is_upgrade: bool)
  #     不存在 → 引用块 + 空行 + skeleton_body（升级时文件被项目删了也重建，与设计 5.2「文件不存在」一致）。
  #     有引用块 → 升级：完全不动（不读不写，skeleton_body 不用）→ None；首次安装：替换引用块正文（skeleton_body 不用）。
  #     原文里已有 @AGENTS.md → None。否则：首次安装把引用块插到顶部（空一行）；升级 → None。结果相同 → None
  def update_gitignore(existing, body: str, already_ignored: bool)
  #     body 是渲染后的受管块正文（来自 kit/agents/gitignore.txt；当前模板只有一行草稿本路径）。
  #     后续需要多行时再扩展 draft_already_ignored 的调用方式。
  #     先取出「缺失行」：body 的非空行里、原文还没有逐行出现过的那些（项目已有的忽略行不重复追加）。
  #     已有受管块 → 用缺失行（"\n" 连接）替换块正文；没有缺失行 → None。
  #     没有块且（already_ignored 或没有缺失行）→ None。否则追加受管块（空一行）；文件不存在 → 只有块
  def detect_project_name(target: str) -> str
  #     target 是一个 git 仓库的根目录（git rev-parse --show-toplevel 与它相同）时：取远端 origin 的地址的最后一段、去掉 .git；
  #     拿不到（不是仓库、不是仓库根、没有 origin、不是 git 地址）→ 目录名
  ```

- [ ] **Step 1: 写失败测试**（新建 `tests/test_install.py`：固定几行与「约定」里的导入之后，写下面的内容；此时 `import install` 失败）

```python
import test_templates as tpl  # noqa: E402

KIT = kitpath.KIT_ROOT
CORE_B, CORE_E = install.CORE_BEGIN, install.CORE_END


class TestConstants(unittest.TestCase):
    def test_markers_and_names_are_fixed(self):
        self.assertEqual([install.CORE_BEGIN, install.CORE_END, install.CONV_BEGIN, install.CONV_END,
                          install.CLAUDE_BEGIN, install.CLAUDE_END],
                         ["<!-- doc-kit:core begin -->", "<!-- doc-kit:core end -->",
                          "<!-- doc-kit:conventions begin -->", "<!-- doc-kit:conventions end -->",
                          "<!-- doc-kit:claude begin -->", "<!-- doc-kit:claude end -->"])
        self.assertEqual((install.GIT_BEGIN, install.GIT_END), ("# >>> doc-kit begin >>>", "# <<< doc-kit end <<<"))
        self.assertEqual(install.PRESET_RULES_MARKER, "<!-- doc-kit:preset-check-rules -->")
        self.assertEqual(install.SKILLS, ("doc-init", "doc-sync", "doc-memory", "doc-organize", "doc-check",
                                          "doc-audit", "doc-task"))
        self.assertEqual(install.PRESETS, ("c-cpp-embedded", "windows-powershell"))
        self.assertEqual(install.MANIFEST, "tools/doc_kit/kit_manifest.json")
        self.assertEqual(install.CLAUDE_REF_BODY,
                         "@AGENTS.md\n\n> 上面一行把 `AGENTS.md` 的规则引进本文件；这个块由 doc-kit 维护，"
                         "安装后不再改动。下面是这个项目自己的补充内容。\n")


class TestBlocks(unittest.TestCase):
    def test_render_block(self):
        self.assertEqual(install.render_block("<b>", "<e>", "正文\n\n"), "<b>\n正文\n<e>\n")

    def test_split_block(self):
        self.assertEqual(install.split_block("甲\n<b>\n块内\n<e>\n乙\n", "<b>", "<e>"), ("甲\n", "块内\n", "乙\n"))
        self.assertEqual(install.split_block("甲\n", "<b>", "<e>"), ("甲\n", None, ""))
        self.assertEqual(install.split_block("甲\n<b>\n块内\n", "<b>", "<e>"), ("甲\n", "块内\n", ""))

    def test_upsert_appends_with_one_blank_line(self):
        self.assertEqual(install.upsert_block("甲\n", "<b>", "<e>", "新"), "甲\n\n<b>\n新\n<e>\n")
        self.assertEqual(install.upsert_block("", "<b>", "<e>", "新"), "<b>\n新\n<e>\n")

    def test_upsert_replaces_and_keeps_the_rest_byte_for_byte(self):
        text = "甲\r\n<b>\r\n旧\r\n<e>\r\n乙\r\n"
        self.assertEqual(install.upsert_block(text, "<b>", "<e>", "新"), "甲\r\n<b>\r\n新\r\n<e>\r\n乙\r\n")
        self.assertEqual(install.upsert_block("甲\n<b>\n旧\n<e>\n\n乙\n", "<b>", "<e>", "新"), "甲\n<b>\n新\n<e>\n\n乙\n")

    def test_remove_block(self):
        remove = install.remove_block
        self.assertEqual(remove("甲\n\n<b>\n旧\n<e>\n\n乙\n", "<b>", "<e>"), "甲\n\n乙\n")
        self.assertEqual(remove("<b>\n旧\n<e>\n\n乙\n", "<b>", "<e>"), "乙\n")
        self.assertEqual(remove("甲\n\n<b>\n旧\n<e>\n", "<b>", "<e>"), "甲\n")
        self.assertEqual(remove("甲\n\n乙\n", "<b>", "<e>"), "甲\n\n乙\n")            # 没有块：原样

    def test_remove_block_keeping_the_body(self):
        remove = install.remove_block
        self.assertEqual(remove("甲\n\n<b>\n约定正文\n<e>\n\n乙\n", "<b>", "<e>", keep_body=True), "甲\n\n约定正文\n\n乙\n")
        self.assertEqual(remove("甲\n\n<b>\n\n<e>\n\n乙\n", "<b>", "<e>", keep_body=True), "甲\n\n乙\n")


class TestAgentsAndClaude(unittest.TestCase):
    CORE = "核心正文\n"
    CONV = "## 甲\n\n待填写\n"
    SKEL = "# 项目\n\n骨架\n"

    def test_new_agents_md(self):
        self.assertEqual(install.update_agents_md(None, self.CORE, self.CONV, False),
                         CORE_B + "\n" + self.CORE + CORE_E + "\n\n"
                         + install.CONV_BEGIN + "\n" + self.CONV + install.CONV_END + "\n")

    def test_existing_agents_md_gets_blocks_appended_once(self):
        out = install.update_agents_md("我的规则\n", self.CORE, self.CONV, False)
        self.assertTrue(out.startswith("我的规则\n\n" + CORE_B))
        self.assertTrue(out.endswith(install.CONV_END + "\n"))
        self.assertIsNone(install.update_agents_md("我的规则\n", self.CORE, self.CONV, True))     # 升级不补回

    def test_upgrade_replaces_core_but_never_the_conventions(self):
        old = install.update_agents_md(None, self.CORE, self.CONV, False)
        edited = install.upsert_block(old, install.CONV_BEGIN, install.CONV_END, "## 甲\n\n项目改过的约定\n")
        out = install.update_agents_md(edited, "新核心\n", self.CONV, True)
        self.assertEqual(install.split_block(out, CORE_B, CORE_E)[1], "新核心\n")
        self.assertEqual(install.split_block(out, install.CONV_BEGIN, install.CONV_END)[1], "## 甲\n\n项目改过的约定\n")
        self.assertIsNone(install.update_agents_md(out, "新核心\n", "随便\n", True))                # 没有变化

    def test_removed_block_is_not_added_back_on_upgrade(self):
        text = install.remove_block(install.update_agents_md(None, self.CORE, self.CONV, False), CORE_B, CORE_E)
        self.assertIsNone(install.update_agents_md(text, "新核心\n", self.CONV, True))     # 升级不补回被删的块

    def test_new_claude_md(self):
        out = install.update_claude_md(None, "引用正文", self.SKEL, False)
        self.assertEqual(out, install.CLAUDE_BEGIN + "\n引用正文\n" + install.CLAUDE_END + "\n\n" + self.SKEL)

    def test_claude_md_cases(self):
        new_ref = install.CLAUDE_BEGIN + "\n新\n" + install.CLAUDE_END
        old_ref = install.CLAUDE_BEGIN + "\n旧\n" + install.CLAUDE_END
        # 升级：引用块已存在就完全不动（不读不写），正文保持项目的样子
        self.assertIsNone(install.update_claude_md(old_ref + "\n\n正文\n", "新", None, True))
        # 首次安装：引用块已存在则写成这次的内容
        self.assertEqual(install.update_claude_md(old_ref + "\n\n正文\n", "新", "骨架\n", False),
                         new_ref + "\n\n正文\n")
        self.assertIsNone(install.update_claude_md("# 项目\n\n@AGENTS.md\n\n正文\n", "新", None, True))   # 已有引入
        self.assertIsNone(install.update_claude_md("# 项目\n\n正文\n", "新", None, True))               # 升级不补
        self.assertEqual(install.update_claude_md("# 项目\n\n正文\n", "新", None, False),             # 首次：插到顶部
                         new_ref + "\n\n# 项目\n\n正文\n")
        self.assertEqual(install.update_claude_md(None, "新", "骨架\n", True),                       # 升级时文件被删了：重建
                         new_ref + "\n\n骨架\n")


class TestGitignoreAndName(unittest.TestCase):
    def test_gitignore(self):
        draft = "docs/开发文档/记忆/草稿本.md"
        block = install.GIT_BEGIN + "\n" + draft + "\n" + install.GIT_END + "\n"
        self.assertEqual(install.update_gitignore(None, draft, False), block)
        self.assertEqual(install.update_gitignore("build/\n", draft, False), "build/\n\n" + block)
        self.assertIsNone(install.update_gitignore("build/\n", draft, True))        # 已被别的规则忽略：不加
        self.assertIsNone(install.update_gitignore(draft + "\n", draft, False))     # 原来的文件里已有这一行：不重复
        self.assertIsNone(install.update_gitignore(block, draft, False))            # 已经一样：不加
        moved = install.update_gitignore(block, "docs/记忆/草稿本.md", False)       # 换了文档根：改受管块
        self.assertEqual(moved, install.GIT_BEGIN + "\ndocs/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_project_name(self):
        root = kitpath.make_project(git=True)
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(install.detect_project_name(root), os.path.basename(root))       # 没有 origin → 目录名
        kitpath.git("remote", "add", "origin", "http://example.invalid/team/Widget.git", cwd=root)
        self.assertEqual(install.detect_project_name(root), "Widget")
        kitpath.git("remote", "set-url", "origin", "git@example.invalid:team/gadget.git", cwd=root)
        self.assertEqual(install.detect_project_name(root), "gadget")
        sub = os.path.join(root, "子项目")                                     # 仓库里的子目录：用目录名
        os.mkdir(sub)
        self.assertEqual(install.detect_project_name(sub), "子项目")


class TestCompose(unittest.TestCase):
    def section(self, text, title):
        return text.split("## " + title + "\n", 1)[1].split("\n## ", 1)[0]

    def test_merge_h2_sections(self):
        base = "# 底稿\n\n## 甲\n\n待填写\n\n## 乙\n\n底稿乙\n"
        part = "预设前言\n\n## 乙\n\n预设乙\n\n## 丙\n\n预设丙\n"
        # 甲：parts 里没有同名节，原样保留；乙：底稿已有实际正文，原样保留、不追加预设；丙：base 没有，丢弃
        self.assertEqual(install.merge_h2_sections(base, part),
                         "# 底稿\n\n## 甲\n\n待填写\n\n## 乙\n\n底稿乙\n")

    def test_merge_h2_sections_fills_only_todo_sections(self):
        base = "# 底稿\n\n## 甲\n\n<!-- TODO(doc-init) -->待填写\n\n## 乙\n\n<!-- TODO(doc-init) -->待填写\n"
        part = "## 甲\n\n预设甲\n\n## 乙\n\n预设乙\n"
        # 两节都还是 TODO 占位：被预设替换（不是把预设追加在 TODO 后面）
        self.assertEqual(install.merge_h2_sections(base, part),
                         "# 底稿\n\n## 甲\n\n预设甲\n\n## 乙\n\n预设乙\n")
        empty = "# 底稿\n\n## 甲\n\n   \n"
        self.assertEqual(install.merge_h2_sections(empty, part),
                         "# 底稿\n\n## 甲\n\n预设甲\n")                 # 正文只有空白也算未填

    def test_build_conventions(self):
        self.assertEqual(install.build_conventions(()), tpl.read(tpl.CONVENTIONS))
        both = install.build_conventions(install.PRESETS)
        self.assertEqual(tpl.h2(both), tpl.CONVENTION_SECTIONS)
        self.assertIn("@brief", self.section(both, "注释模板"))
        self.assertIn("-LiteralPath", self.section(both, "平台执行规范"))
        self.assertEqual(both.count(tpl.TODO), 2)                  # 没有预设的「构建与测试」「临时目录」仍是占位
        only_ps = install.build_conventions(("windows-powershell",))
        self.assertNotIn("@brief", self.section(only_ps, "注释模板"))
        self.assertIn("-LiteralPath", self.section(only_ps, "平台执行规范"))

    def test_build_claude_skeleton(self):
        tmpl = tpl.read(tpl.CLAUDE_TMPL)
        self.assertEqual(install.build_claude_skeleton(()), tmpl)
        self.assertEqual(install.build_claude_skeleton(("windows-powershell",)), tmpl)
        with_cpp = install.build_claude_skeleton(("c-cpp-embedded",))
        self.assertTrue(with_cpp.startswith(tmpl))
        self.assertIn("### 构建与测试速查", with_cpp)

    def test_render_template(self):
        self.assertEqual(install.render_template("{{项目名}} 在 {{文档根}}，规则写 {{DOCS_ROOT}}", "小工具", "docs"),
                         "小工具 在 docs，规则写 docs")

    def test_rendered_helper_matches_the_installer(self):
        # 目的：任务 7 的 rendered() 是安装器 render_template 的手写副本。这条断言把两份逻辑钉在一起，
        # 以后任何一边改了占位符规则，这里都会立刻失败，而不是等到安装场景测试才发现两边不一致。
        text = tpl.read(tpl.skeleton("index.md"))
        self.assertEqual(tpl.rendered(text), install.render_template(text, "示例项目", kitpath.DOCS))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: 导入失败，`ModuleNotFoundError: No module named 'install'`；现有全部用例不受影响

- [ ] **Step 3: 写 `install.py` 的文件头与文本装配函数**

- 文件头：`#!/usr/bin/env python3` + 中文模块 docstring（职责、用法、退出码 0 / 1 / 2，逐字按设计 5.9 的命令行与「安装器退出码」）；`from __future__ import annotations`；标准库导入；`KIT_ROOT` 与 `sys.path` 两行；`import doc_common` / `import doc_hooks`（各带 `# noqa: E402`）。
- 常量与函数签名照 Interfaces 块。下面只写签名定不下来的点：
  - `split_block` / `upsert_block` / `remove_block` 都认**第一次出现**的标记。
  - `upsert_block` 替换时结果 = `块前 + render_block(begin, end, body) + 块后`——`render_block` 末尾那个换行正好补回 end 后面被切掉的那个，所以块前、块后的内容一个字节都不变。
  - `remove_block` 的收口用一个内部函数 `_splice(before, middle, after)`：`middle` 是要留下的正文（空串表示不留）。规则是 `before.rstrip("\r\n")`、有内容就补 `"\n\n"`；接 `middle.rstrip("\r\n")`、有内容就补 `"\n\n"`；接 `after.lstrip("\r\n")`；结尾没有内容时以单个 `"\n"` 收尾，整体为空就返回空串。`keep_body=False` 时 `middle` 传空串。
  - `merge_h2_sections`：用 `re.finditer(r"(?m)^## (.+?)[ \t]*$", text)` 找到各个二级标题，把文本切成「前言 + 若干节」（每节 = 标题行 + 到下一个二级标题之前的正文）。base 的前言与每一节**原样保留**；某一节在 parts 里有同名（标题逐字相同）的节时，先看 base 这一节的正文：`strip()` 为空、或等于 `<!-- TODO(doc-init) -->待填写`（允许首尾空白）→ 替换：`标题行 + "\n\n" + parts 正文.strip("\n") + "\n"`，再把原正文最后一个非空行之后多出来的空行原样接回去（否则会和下一节粘在一起）；否则 base 正文一个字符都不动，**不要追加** parts 内容。parts 里 base 没有的节与 parts 的前言丢弃。没有 parts 时结果就是 base 本身。
  - `update_claude_md`：升级且引用块已存在时直接返回 `None`（连块正文都不读）；只有首次安装才替换块正文。`existing is None` 时两种模式都重建「引用块 + 空行 + skeleton_body」。
  - `update_gitignore`：`existing is None` 按空串处理。`body` 是渲染后的块正文（当前模板只有一行；多行模板留到以后扩展）。先算 `missing = [line for line in body.splitlines() if line.strip() and line not in existing.splitlines()]`；有受管块时用 `"\n".join(missing)` 替换块正文（missing 为空 → None）；没有块时，`already_ignored` 或 missing 为空 → None，否则追加受管块。
  - `render_template` 的行为必须与任务 7 测试里的 `rendered()` 完全一致；`TestCompose.test_rendered_helper_matches_the_installer` 用真实的 `kit/docs/index.md` 把两份实现钉在一起（目的写在测试注释里）。
  - `detect_project_name`：先 `git -C target rev-parse --show-toplevel`，退出码不是 0、或它（`os.path.realpath` 之后）不等于 target → 直接用目录名。是仓库根再看 `git -C target config --get remote.origin.url`；地址按 `/` 或 `:` 切开取最后一段，去掉结尾的 `/` 与 `.git`，空了也回落到目录名。两条命令都可能因为没有 git 而抛 `OSError`，一样回落。**「必须是仓库根」这一条不能省**：套件目录放在别的仓库里一个被忽略的目录下（现在就在 `tmp/` 里），不这样的话自举时会拿外层仓库的名字当项目名。
- 本任务不写命令行入口；`install.py` 现在只是一个可以被导入的模块。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 21 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add install.py tests/test_install.py
git commit -m "feat(install): 文件头与文本装配——受管块、约定区合并、模板渲染、项目名"
```

---

### Task 9: `install.py`（二）——设置文件的读取、钩子条目的合并、原子写与备份

**Files:**
- Modify: `install.py`
- Test: `tests/test_install.py`（追加）

**Interfaces:**
- Consumes：`doc_hooks.hook_settings(python_cmd=None)`、`doc_hooks.is_kit_handler(handler)`（计划 2 任务 7）
- Produces：

  ```text
  class InstallerError(Exception)
  #     预检没过，或者中途没法再继续：消息直接给用户看，命令行入口打印它并退出 2（入口在任务 11）
  class SettingsError(InstallerError)
  #     设置文件读不出来，或不是严格 JSON。安装器带着它中止（退出 2），文件一个字节都不动

  def read_settings(path: str) -> dict
  #     文件不存在 → {}。存在：按 UTF-8 读（容忍 BOM）后 json.loads；IO 错误、不是 JSON、顶层不是对象 → SettingsError，
  #     消息以「设置文件」开头、带路径与原因。**不做任何修复**：去注释、去尾逗号、补括号都不做
  def merge_hook_settings(settings: dict, kit_settings: dict) -> dict
  #     把本套件的钩子条目换成 kit_settings 里的，其余内容原样保留：
  #     ① settings["hooks"] 的每个事件里，先摘掉本套件的 handler——一个分组摘空了就整组删掉，和别的 handler 同组就只摘它；
  #     ② 再把 kit_settings["hooks"][事件] 的各个分组追加到该事件后面；
  #     ③ 摘完以后空了的事件键删掉，hooks 自己也空了就连 hooks 键一起删掉（装回装之前的样子）。
  #     settings["hooks"] 存在但不是对象 → SettingsError。不改入参
  def strip_hook_settings(settings: dict) -> dict
  #     只做 ①③
  def dump_settings(settings: dict) -> str
  #     json.dumps(ensure_ascii=False, indent=2) + "\n"
  def write_text_atomic(path: str, text: str) -> None
  #     UTF-8 写进同目录的临时文件再 os.replace 到 path（换行不转换）；父目录不存在就建；临时文件用完即删
  def backup_file(path: str) -> str | None
  #     文件不存在 → None；否则复制到系统临时目录下新建的 doc-kit-backup-*/ 里（文件名不变），返回备份路径
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_install.py` 末尾）

```python
def write(path, text):
    """写一个 UTF-8 文本文件（父目录不存在就建，换行原样写），返回路径。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return path


FOREIGN = {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "echo 外来的钩子"}]}


class SettingsCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.path = os.path.join(self.root, "设置 目录", "settings.json")     # 带空格和中文，父目录还不存在


class TestReadSettings(SettingsCase):
    def test_missing_file_is_empty(self):
        self.assertEqual(install.read_settings(self.path), {})

    def test_strict_json_with_bom(self):
        write(self.path, '﻿{"hooks": {}, "x": 1}\n')
        self.assertEqual(install.read_settings(self.path), {"hooks": {}, "x": 1})

    def test_comments_abort(self):
        write(self.path, '{\n  // 团队约定：不许自动提交\n  "hooks": {}\n}\n')
        with self.assertRaises(install.SettingsError) as caught:
            install.read_settings(self.path)
        self.assertIn(self.path, str(caught.exception))

    def test_not_strict_json_aborts(self):
        for text in ('["x"]\n', "{oops}\n", '{"a": 1,}\n', ""):
            write(self.path, text)
            with self.subTest(text), self.assertRaises(install.SettingsError):
                install.read_settings(self.path)


class TestMergeHookSettings(unittest.TestCase):
    def setUp(self):
        self.kit = doc_hooks.hook_settings()

    def test_empty_settings_get_exactly_the_kit_hooks(self):
        self.assertEqual(install.merge_hook_settings({}, self.kit), self.kit)
        self.assertEqual(install.merge_hook_settings({"hooks": {}}, self.kit), self.kit)

    def test_foreign_hooks_survive_untouched(self):
        mine = {"permissions": {"allow": ["Bash(ls)"]}, "hooks": {"PostToolUse": [FOREIGN], "Stop": [FOREIGN]}}
        out = install.merge_hook_settings(mine, self.kit)
        self.assertEqual(out["permissions"], mine["permissions"])
        self.assertEqual(out["hooks"]["PostToolUse"], [FOREIGN] + self.kit["hooks"]["PostToolUse"])   # 外来的在前
        self.assertEqual(out["hooks"]["Stop"], [FOREIGN] + self.kit["hooks"]["Stop"])

    def test_idempotent_and_switches_form(self):
        once = install.merge_hook_settings({}, self.kit)
        self.assertEqual(install.merge_hook_settings(once, self.kit), once)
        switched = install.merge_hook_settings(once, doc_hooks.hook_settings("py -3"))
        self.assertEqual(switched, doc_hooks.hook_settings("py -3"))         # 旧的 shell form 条目被换掉，不会跑两遍

    def test_kit_handler_inside_a_foreign_group_is_removed_selectively(self):
        foreign, mine = FOREIGN["hooks"][0], self.kit["hooks"]["Stop"][0]["hooks"][0]
        mixed = {"hooks": {"Stop": [{"matcher": "", "hooks": [foreign, mine]}]}}
        self.assertEqual(install.strip_hook_settings(mixed), {"hooks": {"Stop": [{"matcher": "", "hooks": [foreign]}]}})

    def test_strip_removes_kit_and_empty_events(self):
        once = install.merge_hook_settings({"hooks": {"Stop": [FOREIGN]}}, self.kit)
        self.assertEqual(install.strip_hook_settings(once), {"hooks": {"Stop": [FOREIGN]}})
        self.assertEqual(install.strip_hook_settings(install.merge_hook_settings({}, self.kit)), {})

    def test_inputs_are_not_mutated(self):
        mine = {"hooks": {"Stop": [FOREIGN]}}
        snapshot = json.loads(json.dumps(mine))
        kit_snapshot = json.loads(json.dumps(self.kit))
        install.merge_hook_settings(mine, self.kit)
        install.strip_hook_settings(mine)
        self.assertEqual((mine, self.kit), (snapshot, kit_snapshot))

    def test_hooks_key_that_is_not_an_object_aborts(self):
        for bad in ({"hooks": []}, {"hooks": "x"}):
            with self.subTest(bad), self.assertRaises(install.SettingsError):
                install.merge_hook_settings(bad, self.kit)


class TestWriteAndBackup(SettingsCase):
    def test_atomic_write(self):
        install.write_text_atomic(self.path, "甲\r\n乙\n")
        with open(self.path, "rb") as fh:
            self.assertEqual(fh.read(), "甲\r\n乙\n".encode("utf-8"))            # 换行不转换
        self.assertEqual(os.listdir(os.path.dirname(self.path)), ["settings.json"])   # 不留临时文件

    def test_backup(self):
        self.assertIsNone(install.backup_file(self.path))
        write(self.path, "原内容\n")
        backup = install.backup_file(self.path)
        self.assertNotEqual(backup, self.path)
        self.assertEqual(tpl.read(backup), "原内容\n")
        self.assertEqual(tpl.read(self.path), "原内容\n")                        # 原文件不动

    def test_dump_settings(self):
        self.assertEqual(install.dump_settings({"hooks": {"Stop": []}, "说明": "中文"}),
                         '{\n  "hooks": {\n    "Stop": []\n  },\n  "说明": "中文"\n}\n')
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。导入 `install` 成功了，但 `SettingsError` 不存在（模块级没有引用它，所以是各个用例报 `AttributeError`）；现有全部用例不受影响

- [ ] **Step 3: 先核对钩子写法，再实现**

1. 调用 `update-config` 技能，核对 `.claude/settings.json` 里钩子的写法——事件名、`matcher`、handler 的 `type` / `command` / `args` / `timeout`——与计划 2 的 `doc_hooks.hook_settings()` 生成的一致。**发现不一致就停下来报告**，不要自行改动任何一边。
2. 签名与语义照 Interfaces 块。两个签名定不下来的点：
   - 合并与摘除共用一个内部函数 `_without_kit_handlers(settings) -> dict`：深拷贝入参，逐个事件、逐个分组地过滤 `hooks` 列表，只删 `is_kit_handler` 为真的 handler。分组不是字典、事件不是列表这类畸形结构原样跳过（别替用户修文件）。
   - `backup_file` 用 `tempfile.mkdtemp(prefix="doc-kit-backup-")` 每次新建一个目录，`shutil.copy2` 进去。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 14 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add install.py tests/test_install.py
git commit -m "feat(install): 设置文件读取、钩子条目合并与摘除、原子写、备份"
```

---

### Task 10: `install.py`（三）——文件决策、清单、配置合并、钩子自检

**Files:**
- Modify: `install.py`
- Test: `tests/test_install.py`（追加）

**Interfaces:**
- Consumes：`doc_common.default_config()`、`deep_merge()`、`SKELETON_FILES`（计划 1）；`doc_hooks.shell_command()`、`hook_settings()`（计划 2）
- Produces：

  ```text
  def sha256_file(path: str) -> str                        # 文件内容的 SHA-256，十六进制小写
  def kit_version(kit_root: str = KIT_ROOT) -> str         # 读 VERSION 文件（去首尾空白）；没有 → "未知"
  def kit_owned_files(kit_root: str = KIT_ROOT) -> list
  #     套件拥有、要复制进项目的文件：tools/doc_kit/ 下的全部文件 + SKILLS 各自的 .claude/skills/<名>/SKILL.md。
  #     不含 kit_manifest.json、lint_baseline.json、__pycache__/ 目录和 *.pyc。相对套件根、用 / 分隔、已排序。
  #     也不含 kit/agents、kit/docs 这类骨架模板源：它们不直接复制进项目（骨架只补缺失、升级不覆盖、
  #     约定块与 CLAUDE.md 项目补充区归项目），登记哈希既没有用途，反而会让升级误报「项目改过」
  def missing_kit_files(kit_root: str = KIT_ROOT) -> list
  #     套件不完整时返回缺失的相对路径（已排序）。对照的是一张固定的必备清单，不是 kit_owned_files() 的结果
  #     （那个函数只列已经存在的文件，缺了的脚本靠它发现不了）：tools/doc_kit/ 下的 doc_common.py、doc_lint.py、
  #     doc_symbols.py、doc_hooks.py、config.json、doc_symbols.json；SKILLS 七个 SKILL.md；kit/agents 的四个文件
  #     （core.md、conventions.md、CLAUDE.md.tmpl、gitignore.txt——最后一个是安装器读取并渲染成 .gitignore
  #     受管块正文的模板，不是死文件）；kit/docs 下的 SKELETON_FILES。完整 → []
  def decide_file_action(target_path: str, recorded, new_hash: str, force: bool) -> str
  #     "copy" | "skip" | "keep"，按顺序判断：
  #     目标不存在 → copy；目标内容 == new_hash → skip；force → copy；recorded 是 None（清单没登记过）→ keep；
  #     目标内容 == recorded（上次装的，没改过）→ copy；否则（项目改过）→ keep
  def merged_config(existing, docs_root: str) -> dict
  #     existing 是 None → 用传入的 docs_root 构造默认配置：docs_root 与 guard.ignore 里代表文档根的那一项
  #     换成实际值（其余两项不动）。
  #     existing 是字典 → effective_docs_root = existing.get("docs_root", docs_root)；用 effective_docs_root
  #     构造「按文档根调整后的默认配置」，再以 existing 为覆盖做 doc_common.deep_merge：只补缺失的键，
  #     已有的值不动。existing 里有 docs_root 时以它为准（与最终写进 config.json 的值一致）
  def load_manifest(target: str)
  #     没有 → None；读不出、不是 JSON、不是对象、files 不是对象 → InstallerError（消息以「套件清单」开头）
  def draft_already_ignored(target: str, draft_rel: str) -> bool
  #     git -C target check-ignore -q -- <草稿本路径> 退出码 0 → True；其他退出码、不是仓库、没有 git → False
  def find_git_bash() -> str | None
  #     环境变量 CLAUDE_CODE_GIT_BASH_PATH 指向可执行文件 → 它；否则 PATH 里找得到 bash → 它的绝对路径；都没有 → None
  def run_hook_selftest(target: str, python_cmd=None, timeout: float = 15, env=None, shell=None) -> tuple
  #     (是否跑通, selftest 的首行或没跑通的原因)。按钩子将来真实的执行方式跑 selftest 子命令：
  #     - shell form（python_cmd 是 None）：[<shell 程序>, "-c", doc_hooks.shell_command("selftest")]。
  #       shell 参数给了就用它（空串 = 找不到 shell）；没给：Windows 上用 find_git_bash()，
  #       其他平台用 sh 的绝对路径——先 shutil.which("sh")，找不到再用 /bin/sh（安装器自己的 PATH 可能很短）
  #     - exec form：[解释器] + 参数——取自 doc_hooks.hook_settings(python_cmd) 的 Stop 事件，子命令换成 selftest，
  #       参数里的 ${CLAUDE_PROJECT_DIR} 换成 target
  #     子进程：cwd=target；环境 = (env 或 os.environ) 的副本再加 CLAUDE_PROJECT_DIR=target；标准输入关闭；超时 timeout 秒
  #     跑通 = 退出码 0 且标准输出首行以 "doc-kit selftest:" 开头。没跑通的原因要能直接读：
  #     标准输出是空的写「没有任何输出（钩子命令没走到脚本：解释器都跑不起来？）」；有输出就带首行与退出码；
  #     启动不了写「启动失败：<异常>」；超时写「超过 N 秒没有返回」；找不到 shell 时按平台写原因——
  #     Windows 写「没有找到 Git Bash…」，其他平台写「没有找到 sh…」
  ```

- 测试辅助（从本任务起，涉及套件文件的测试都在副本上跑）：`copy_kit()`、`_copy_ignore()`、`FAKE_SKILL`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_install.py` 末尾）

```python
def _copy_ignore(folder, names):
    """复制套件时跳过的东西：自举产物、测试、缓存，以及套件自己的 docs/。"""
    skip = {"__pycache__", "kit_manifest.json", "lint_baseline.json"}
    if os.path.samefile(folder, KIT):
        skip |= {"docs", "tests", ".git", "AGENTS.md", "CLAUDE.md"}
    return [name for name in names if name in skip]


FAKE_SKILL = "---\nname: doc-%s\ndescription: 假的 skill，只为了让安装器的完整性检查通过\n---\n\n# doc-%s\n\n占位。\n"


def copy_kit():
    """把套件复制到临时目录（去掉自举产物、测试和缓存），并补上七个占位的 skill。返回 (临时目录, 套件根)。

    涉及套件文件的测试都在副本上跑：安装器改不到真套件。
    """
    base = tempfile.mkdtemp(prefix="dockit-")
    kit = os.path.join(base, "kit")
    shutil.copytree(KIT, kit, ignore=_copy_ignore)
    for name in install.SKILLS:
        write(os.path.join(kit, ".claude", "skills", name, "SKILL.md"), FAKE_SKILL % (name[4:], name[4:]))
    return base, kit


class TestFileDecisions(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "f.txt")

    def test_sha256_file(self):
        write(self.path, "abc")
        self.assertEqual(install.sha256_file(self.path), hashlib.sha256(b"abc").hexdigest())

    def test_decide_file_action(self):
        digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
        decide = install.decide_file_action
        self.assertEqual(decide(self.path, None, digest("新"), False), "copy")        # 还没有这个文件
        write(self.path, "新")
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), False), "skip")     # 内容已经一样
        write(self.path, "旧")
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), False), "copy")     # 上次装的、没改过 → 覆盖
        write(self.path, "项目改过")
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), False), "keep")     # 项目改过 → 保留
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), True), "copy")      # --force
        self.assertEqual(decide(self.path, None, digest("新"), False), "keep")      # 清单里没登记过的文件


class TestKitFiles(unittest.TestCase):
    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)

    def test_owned_and_missing_files(self):
        owned = install.kit_owned_files(self.kit)
        self.assertEqual(owned, sorted(owned))
        for rel in ("tools/doc_kit/doc_common.py", "tools/doc_kit/doc_hooks.py", "tools/doc_kit/config.json",
                    "tools/doc_kit/doc_symbols.json", ".claude/skills/doc-init/SKILL.md",
                    ".claude/skills/doc-task/SKILL.md"):
            self.assertIn(rel, owned)
        self.assertFalse(any("manifest" in rel or "__pycache__" in rel or rel.endswith(".pyc") for rel in owned))
        self.assertFalse(any(rel.startswith("kit/") for rel in owned))
        self.assertEqual(install.missing_kit_files(self.kit), [])

    def test_missing_files_are_reported(self):
        os.remove(os.path.join(self.kit, "tools", "doc_kit", "doc_hooks.py"))
        os.remove(os.path.join(self.kit, "kit", "docs", "记忆", "草稿本.md"))
        self.assertEqual(install.missing_kit_files(self.kit),
                         ["kit/docs/记忆/草稿本.md", "tools/doc_kit/doc_hooks.py"])

    def test_version(self):
        self.assertEqual(install.kit_version(self.kit), tpl.read(os.path.join(KIT, "VERSION")).strip())
        self.assertEqual(install.kit_version(self.base), "未知")


class TestManifestAndConfig(unittest.TestCase):
    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.target = os.path.join(self.base, "proj")
        os.mkdir(self.target)
        self.path = os.path.join(self.target, *install.MANIFEST.split("/"))

    def test_load_manifest(self):
        self.assertIsNone(install.load_manifest(self.target))
        data = {"kit_version": "0.1.0", "docs_root": "docs", "presets": [], "hooks": {}, "files": {"a": "00"}}
        write(self.path, json.dumps(data))
        self.assertEqual(install.load_manifest(self.target), data)
        for text in ("{oops", "[]", '{"files": 3}'):
            write(self.path, text)
            with self.subTest(text), self.assertRaises(install.InstallerError) as caught:
                install.load_manifest(self.target)
            self.assertTrue(str(caught.exception).startswith("套件清单"), caught.exception)

    def test_merged_config_for_a_fresh_project(self):
        cfg = install.merged_config(None, "docs")
        self.assertEqual(cfg["docs_root"], "docs")
        self.assertEqual(cfg["guard"]["ignore"], ["docs/**", "tools/doc_kit/**", ".claude/**"])
        self.assertEqual(cfg["limits"], doc_common.default_config()["limits"])

    def test_merged_config_only_fills_missing_keys(self):
        existing = json.loads(json.dumps(doc_common.default_config()))
        existing["rules"] = {"S01": "warning"}
        existing["limits"]["index_line_chars"] = 120
        del existing["guard"]["temp_keywords"]
        cfg = install.merged_config(existing, "docs/开发文档")
        self.assertEqual((cfg["rules"], cfg["limits"]["index_line_chars"]), ({"S01": "warning"}, 120))
        self.assertEqual(cfg["guard"]["temp_keywords"], doc_common.default_config()["guard"]["temp_keywords"])

    def test_merged_config_follows_the_existing_docs_root(self):
        cfg = install.merged_config({"docs_root": "docs"}, "docs/开发文档")
        self.assertEqual((cfg["docs_root"], cfg["guard"]["ignore"][0]), ("docs", "docs/**"))


class TestDraftIgnored(unittest.TestCase):
    def test_draft_already_ignored(self):
        draft = "docs/开发文档/记忆/草稿本.md"
        root = kitpath.make_project(git=True)
        self.addCleanup(shutil.rmtree, root, True)
        self.assertFalse(install.draft_already_ignored(root, draft))
        with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("*.md\n")
        self.assertTrue(install.draft_already_ignored(root, draft))
        plain = kitpath.make_project()
        self.addCleanup(shutil.rmtree, plain, True)
        self.assertFalse(install.draft_already_ignored(plain, draft))            # 不是 git 仓库


class TestSelftest(unittest.TestCase):
    """安装器自检必须分得清「跑通」和「静默失效」——后者退出码也是 0。"""

    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.target = os.path.join(self.base, "项目 dir")                       # 路径带空格和中文
        os.mkdir(self.target)
        shutil.copytree(os.path.join(self.kit, "tools"), os.path.join(self.target, "tools"))   # 脚本放进「项目」
        self.script = os.path.join(self.target, "tools", "doc_kit", "doc_hooks.py")
        self.env = {"PATH": os.pathsep.join([os.path.dirname(sys.executable), os.environ.get("PATH", "")])}

    def test_shell_form_passes(self):
        ok, line = install.run_hook_selftest(self.target, env=self.env)
        self.assertTrue(ok, line)
        self.assertRegex(line, r"^doc-kit selftest: python=\d+\.\d+\.\d+ exe=.+ root=.+ hooks=(on|off)$")

    def test_silent_failure_is_detected(self):
        os.remove(self.script)
        ok, reason = install.run_hook_selftest(self.target, env=self.env)
        self.assertFalse(ok)
        self.assertIn("没有任何输出", reason)

    @unittest.skipIf(os.name == "nt", "用 PATH 模拟「一个解释器都没有」，只在 POSIX 上可靠")
    def test_no_interpreter_is_detected(self):
        empty = os.path.join(self.base, "空 目录")
        os.mkdir(empty)
        ok, reason = install.run_hook_selftest(self.target, env={"PATH": empty})
        self.assertFalse(ok)
        self.assertIn("没有任何输出", reason)

    def test_exec_form(self):
        ok, line = install.run_hook_selftest(self.target, sys.executable, env=self.env)
        self.assertTrue(ok, line)
        ok, reason = install.run_hook_selftest(self.target, os.path.join(self.base, "没有这个解释器"), env=self.env)
        self.assertFalse(ok)
        self.assertIn("启动失败", reason)

    def test_timeout_and_missing_shell(self):
        write(self.script, "import time\ntime.sleep(5)\n")
        ok, reason = install.run_hook_selftest(self.target, timeout=1, env=self.env)
        self.assertFalse(ok)
        self.assertIn("超过", reason)
        ok, reason = install.run_hook_selftest(self.target, shell="", env=self.env)
        self.assertFalse(ok)
        self.assertIn("Git Bash" if os.name == "nt" else "sh", reason)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。新用例因为函数不存在报 `AttributeError`；现有全部用例不受影响

- [ ] **Step 3: 实现**

- 签名与语义照 Interfaces 块。几个签名定不下来的点：
  - `kit_owned_files`：`os.walk` 时跳过 `__pycache__` 目录；skills 按 `SKILLS` 逐个拼路径，文件不存在就不列。
  - `decide_file_action`：目标存在时只算一次当前哈希。
  - `merged_config`：先确定 `effective_docs_root`——`existing` 是字典时取 `existing.get("docs_root", docs_root)`，否则直接用传入的 `docs_root`；然后 `cfg = doc_common.default_config()`，把 `cfg["docs_root"]` 设为 effective、`cfg["guard"]["ignore"]` 设成 `[effective + "/**"]` 加上默认列表里除 `<默认文档根>/**` 以外的项；`existing` 不是 `None` 再 `doc_common.deep_merge(cfg, existing)`。合并后还要把 `guard.ignore` 里等于「旧文档根/**」（旧根取 existing 的 docs_root 或默认文档根）的条目换成 `effective + "/**"`，其余条目保留——项目只改了 `docs_root` 时忽略列表要跟着走。**最终写进 config.json 的 `docs_root` 就是 `cfg["docs_root"]`**，任务 12 写清单时也用这个值。
  - `run_hook_selftest`：`subprocess.run(命令, input=b"", stdout=PIPE, stderr=PIPE, timeout=timeout, cwd=target, env=环境)`。超时以后只结束并等待直接启动的那个子进程，**不要再读管道**（脚本的孙子进程可能还握着管道）。标准输出按 UTF-8 解码、解不了的字节用替换符。
- `find_git_bash` 与「Windows 上没有 Git Bash」这条分支在本机只能靠 `shell=""` 那条用例模拟，真机验证留给用户（见设计第 9 节）。「找不到 shell」的原因文案按平台区分：`os.name == "nt"` 写 Git Bash 与 `CLAUDE_CODE_GIT_BASH_PATH` 的改法，其他平台写 `sh`。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 15 个，全部通过；在 Windows 上多跳过一个；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add install.py tests/test_install.py
git commit -m "feat(install): 文件决策、套件清单、配置合并、钩子自检"
```

---

### Task 11: `install.py`（四）——动作清单、文档根校验、选项合成、命令行解析

**Files:**
- Modify: `install.py`
- Test: `tests/test_install.py`（追加）

**Interfaces:**
- Produces（任务 12 的安装主流程建立在这些之上）：

  ```text
  class Plan
  #     一次安装（或卸载）的全部动作：先算出来，再统一执行——所以预检不过时一个文件都不会被写，
  #     --dry-run 只是算完不执行
  #     items：[(动作, 相对路径, 类别, 执行函数或 None)]；类别只有四种：add / replace / keep / skip
  #     add(action: str, rel: str, category: str, apply=None) -> None
  #     run(self) -> None                        # 按加入顺序调用执行函数
  #     count(self, category: str) -> int
  #     rels(self, category: str) -> list        # 某一类动作的相对路径，按加入顺序
  #     table(self) -> str                       # 每行「动作 + 空格 + 路径」；动作补空格到显示宽度 14 列（中日韩字符算 2 列）

  def validate_docs_root(docs_root: str) -> str
  #     反斜杠先换成 /，去掉结尾的一个 /；然后要求：不以 / 开头，按 / 拆开后的每一段都不是空串、不是 . 也不是 ..。
  #     合法 → 返回规范化后的写法；否则 InstallerError（消息以「文档根」开头）
  def resolve_options(args, manifest) -> dict
  #     {"docs_root", "presets", "hooks", "settings", "python_cmd"}。命令行给了的以命令行为准；
  #     没给的沿用清单里的；没有清单（首次安装）用默认值：docs/开发文档、两个预设、on、project、None（shell form）
  #     --preset：按逗号拆开、去首尾空白、丢掉空项；none → 空元组；presets 结果是元组。
  #     出现不认识的预设名 → InstallerError（消息里带那个名字）。--python-cmd auto → None；
  #     显式给出的 python_cmd 先 strip()，strip 后是空串 → InstallerError（消息「--python-cmd 不能为空」）。
  #     安装器在调用 doc_hooks.hook_settings 之前就完成这个校验，计划 2 的 ValueError 不会以 traceback 泄漏。
  #     升级时命令行给的 docs_root 与清单里的不一致 → InstallerError（消息以「文档根」开头）
  def check_python(version_info=sys.version_info) -> str | None
  #     低于 (3, 8) → 一句中文说明（里面有「3.8」）；否则 None
  def parse_args(argv=None) -> argparse.Namespace
  #     属性：target（默认 "."）、docs_root、preset、hooks（只能是 on / off）、settings（只能是 project / local）、
  #     python_cmd、force、dry_run。没给的选项都是 None。帮助文字用中文；取值不合法时 argparse 自己退出 2
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_install.py` 末尾；`import argparse` 已在本文件开头的导入组里，不要重复添加）

```python
class TestPlan(unittest.TestCase):
    def test_plan_records_then_runs_in_order(self):
        plan, calls = install.Plan(), []
        plan.add("新增", "a", "add", lambda: calls.append("a"))
        plan.add("保留", "b", "keep")
        plan.add("新增", "c", "add", lambda: calls.append("c"))
        self.assertEqual((plan.count("add"), plan.count("keep"), plan.count("skip")), (2, 1, 0))
        self.assertEqual(plan.rels("add"), ["a", "c"])
        plan.run()
        self.assertEqual(calls, ["a", "c"])
        lines, widths = plan.table().split("\n"), set()
        for line, rel in zip(lines, ["a", "b", "c"]):
            self.assertTrue(line.endswith(" " + rel))
            prefix = line[: line.index(" " + rel)]
            widths.add(len(prefix) + sum(1 for ch in prefix if ord(ch) > 0x2E7F))
        self.assertEqual((len(lines), len(widths)), (3, 1))         # 三行，路径对齐在同一列


class TestOptions(unittest.TestCase):
    def args(self, **kwargs):
        values = dict(docs_root=None, preset=None, hooks=None, settings=None, python_cmd=None)
        values.update(kwargs)
        return argparse.Namespace(**values)

    def test_first_install_defaults_and_cli_wins(self):
        self.assertEqual(install.resolve_options(self.args(), None),
                         {"docs_root": "docs/开发文档", "presets": install.PRESETS, "hooks": "on",
                          "settings": "project", "python_cmd": None})
        self.assertEqual(install.resolve_options(self.args(preset=" windows-powershell , c-cpp-embedded ", hooks="off",
                                                            settings="local", python_cmd="py -3", docs_root="文档"),
                                                 None),
                         {"docs_root": "文档", "presets": ("windows-powershell", "c-cpp-embedded"), "hooks": "off",
                          "settings": "local", "python_cmd": "py -3"})
        self.assertEqual(install.resolve_options(self.args(preset="none"), None)["presets"], ())

    def test_upgrade_reuses_the_manifest(self):
        manifest = {"docs_root": "docs", "presets": ["windows-powershell"],
                    "hooks": {"enabled": False, "settings": "local", "python_cmd": "py -3"}}
        self.assertEqual(install.resolve_options(self.args(), manifest),
                         {"docs_root": "docs", "presets": ("windows-powershell",), "hooks": "off",
                          "settings": "local", "python_cmd": "py -3"})
        opts = install.resolve_options(self.args(python_cmd="auto", hooks="on"), manifest)
        self.assertEqual((opts["hooks"], opts["python_cmd"]), ("on", None))

    def test_rejected_options(self):
        manifest = {"docs_root": "docs", "presets": [], "hooks": {}}
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(preset="foo"), None)                 # 不认识的预设
        self.assertIn("foo", str(caught.exception))
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(docs_root="docs2"), manifest)        # 升级不能换文档根
        self.assertTrue(str(caught.exception).startswith("文档根"))

    def test_python_cmd_is_stripped_and_empty_is_rejected(self):
        self.assertEqual(install.resolve_options(self.args(python_cmd=" py -3 "), None)["python_cmd"], "py -3")
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(python_cmd=""), None)               # 显式空串：不能静默变成 shell form
        self.assertIn("--python-cmd", str(caught.exception))
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(python_cmd="   "), None)            # 纯空白也一样
        self.assertIn("不能为空", str(caught.exception))

    def test_validate_docs_root(self):
        self.assertEqual(install.validate_docs_root("docs"), "docs")
        self.assertEqual(install.validate_docs_root("文档\\设计"), "文档/设计")
        self.assertEqual(install.validate_docs_root("docs/"), "docs")
        for bad in ("", "\\", "/abs/docs", "../docs", "docs/../x", "a//b", "./docs"):
            with self.subTest(bad), self.assertRaises(install.InstallerError) as caught:
                install.validate_docs_root(bad)
            self.assertTrue(str(caught.exception).startswith("文档根"))

    def test_python_version_gate(self):
        self.assertIsNone(install.check_python((3, 8, 0)))
        self.assertIn("3.8", install.check_python((3, 7, 9)))

    def test_parse_args(self):
        args = install.parse_args(["--target", "某 处", "--preset", "none", "--hooks", "off", "--settings", "local",
                                   "--python-cmd", "py -3", "--force", "--dry-run"])
        self.assertEqual((args.target, args.preset, args.hooks, args.settings, args.python_cmd),
                         ("某 处", "none", "off", "local", "py -3"))
        self.assertTrue(args.force and args.dry_run)
        defaults = install.parse_args([])
        self.assertEqual((defaults.target, defaults.docs_root, defaults.preset, defaults.hooks), (".", None, None, None))
        for bad in (["--hooks", "maybe"], ["--settings", "team"], ["--preset"]):
            with self.subTest(bad), self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(io.StringIO()):
                install.parse_args(bad)
            self.assertEqual(caught.exception.code, 2)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestPlan` 因为 `Plan` 不存在报错，其余因为函数不存在报 `AttributeError`；现有全部用例不受影响

- [ ] **Step 3: 实现**

- 签名照 Interfaces 块。`parse_args` 用 `argparse.ArgumentParser(prog="install.py", description="doc-kit 安装器：把文档驱动开发套件装进一个项目")`，每个选项的 `help` 一句中文（照设计 5.9 的说明）；`--hooks` 与 `--settings` 用 `choices`。
- `Plan.table()` 里算显示宽度用一个内部函数 `_display_width(text)`：码点大于 `U+2E7F` 的字符算 2 列，其余 1 列。
- `resolve_options` 里 docs_root 的合成顺序：命令行给了 → 用它（并与清单比对）；没给 → 清单里的 → 默认值。最后统一过一遍 `validate_docs_root`。
- `resolve_options` 里的 python_cmd：`args.python_cmd is None` → 沿用清单（清单也没有就是 `None`）；`args.python_cmd == "auto"` → `None`；其余先 `strip()`，空串 → `InstallerError("--python-cmd 不能为空")`，非空就用 strip 后的值。**不要在这里调用 `doc_hooks.hook_settings`**；安装器只是在构造钩子前用它，计划 2 对空串的 `ValueError` 不应有机会抛出。
- 本任务仍然不写命令行入口（`main` 与安装主流程一起在任务 12）。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 8 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add install.py tests/test_install.py
git commit -m "feat(install): 动作清单 Plan、文档根校验、选项合成、命令行解析"
```

---

### Task 12: `install.py`（五）——安装主流程与命令行入口

**Files:**
- Modify: `install.py`
- Test: `tests/test_install.py`（追加）

**Interfaces:**
- Consumes：任务 8~11 的全部函数；`doc_common.SKELETON_FILES`、`DEFAULT_DOCS_ROOT`。
- Produces：

  ```text
  def read_raw(path: str) -> str | None
  #     读项目里已有的文本文件：二进制读出后按 UTF-8 解码（BOM 与换行原样保留，不做任何归一化）；不存在 → None；
  #     不是 UTF-8 → InstallerError（消息里带路径）。写回一律用 write_text_atomic
  def run_install(args) -> int
  #     预检 → 把全部动作装进 Plan → --dry-run 只打印，否则执行、写清单、跑钩子自检 → 打印结果
  #     退出码：0；有「保留」的文件或钩子自检没跑通 → 1；预检不过抛 InstallerError
  def main(argv=None) -> int
  #     ① 标准输出与标准错误能 reconfigure 就设成 UTF-8（Windows 管道默认不是）；
  #     ② args = parse_args(argv)；③ check_python() 有说明 → 标准错误打印「错误：…」，返回 2；
  #     ④ 返回 run_install(args)。InstallerError（含 SettingsError）与 OSError → 标准错误打印「错误：<消息>」，返回 2；
  #     其他异常照常往外抛
  # 文件末尾：if __name__ == "__main__": sys.exit(main())
  ```

- 测试辅助：`tree(root)`、`run_install(kit, target, *args, env=None)`、`InstallCase`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_install.py` 末尾）

```python
def tree(root):
    """目录快照：{相对路径（/ 分隔）: 内容}，不含 .git。"""
    snapshot = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [name for name in dirs if name != ".git"]
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as fh:
                snapshot[os.path.relpath(path, root).replace(os.sep, "/")] = fh.read()
    return snapshot


def run_install(kit, target, *args, env=None):
    """用子进程跑 <kit>/install.py --target <target> *args，返回 (退出码, 标准输出, 标准错误)。

    工作目录故意设在套件目录：安装器不能依赖当前目录。子进程的环境里去掉宿主和调试用的变量。
    """
    cmd = [sys.executable, os.path.join(kit, "install.py"), "--target", target] + list(args)
    child = dict(os.environ if env is None else env)
    for name in ("DOC_KIT_HOOKS", "DOC_KIT_DEBUG", "DOC_KIT_STATE_DIR", "CLAUDE_PROJECT_DIR"):
        child.pop(name, None)
    child["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(cmd, cwd=kit, env=child, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")


class InstallCase(unittest.TestCase):
    """场景测试的公共部分：临时目录里一份套件副本 + 一个空的目标项目。"""

    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.target = os.path.join(self.base, "proj")
        os.mkdir(self.target)

    def install(self, *args, **kwargs):
        return run_install(self.kit, self.target, *args, **kwargs)

    def path(self, rel):
        return os.path.join(self.target, *rel.split("/"))

    def text(self, rel):
        """目标项目里某个文件的原文（不存在或读不出返回 None）。"""
        try:
            with open(self.path(rel), "rb") as fh:
                return fh.read().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            return None

    def body(self, rel, begin, end):
        """目标项目里某个受管块的正文；没有块返回 None。"""
        return install.split_block(self.text(rel) or "", begin, end)[1]

    def set_body(self, rel, begin, end, body):
        """替换目标项目里某个受管块的正文。"""
        install.write_text_atomic(self.path(rel), install.upsert_block(self.text(rel) or "", begin, end, body))

    def json(self, rel):
        return json.loads(self.text(rel))


class TestPreflight(InstallCase):
    def test_missing_target(self):
        code, _, err = run_install(self.kit, os.path.join(self.base, "没有这个目录"))
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("错误："), err)
        self.assertIn("目标目录", err)

    def test_foreign_files_abort_before_anything_is_written(self):
        write(self.path("tools/doc_kit/别人的文件.txt"), "x")
        code, _, err = self.install()
        self.assertEqual((code, tree(self.target)), (2, {"tools/doc_kit/别人的文件.txt": b"x"}))
        self.assertIn("不是本套件", err)

    def test_bad_options_abort(self):
        for args, needle in ((("--preset", "foo"), "foo"), (("--docs-root", "../x"), "文档根"),
                             (("--hooks", "maybe"), "--hooks")):
            with self.subTest(args):
                code, _, err = self.install(*args)
                self.assertEqual((code, tree(self.target)), (2, {}))
                self.assertIn(needle, err)

    def test_docs_root_cannot_change_on_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        before = tree(self.target)
        code, _, err = self.install("--docs-root", "docs")
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("文档根", err)

    def test_commented_settings_aborts_and_touches_nothing(self):
        settings = self.path(".claude/settings.json")
        write(settings, '{\n  // 团队约定：不许自动提交\n  "hooks": {}\n}\n')
        write(self.path("AGENTS.md"), "# 我的规则\n")
        before = tree(self.target)
        for args in ((), ("--dry-run",), ("--hooks", "off",)):
            with self.subTest(args):
                code, _, err = self.install(*args)
                self.assertEqual((code, tree(self.target)), (2, before))
                self.assertIn(settings, err)


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestFreshInstall(InstallCase):
    def test_fresh_install(self):
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        snapshot = tree(self.target)
        for rel in ("AGENTS.md", "CLAUDE.md", ".gitignore", ".claude/settings.json", "tools/doc_kit/kit_manifest.json",
                    "tools/doc_kit/doc_lint.py", "tools/doc_kit/config.json", "tools/doc_kit/doc_symbols.json"):
            self.assertIn(rel, snapshot)
        for rel in install.SKILLS:
            self.assertIn(".claude/skills/%s/SKILL.md" % rel, snapshot)
        for rel in doc_common.SKELETON_FILES:
            self.assertIn("docs/开发文档/" + rel, snapshot)
        self.assertEqual(self.json("tools/doc_kit/doc_symbols.json"), {"rules": []})
        self.assertIn("/doc-init", out)

    def test_manifest(self):
        self.assertEqual(self.install()[0], 0)
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        self.assertEqual(manifest["kit_version"], tpl.read(os.path.join(KIT, "VERSION")).strip())
        self.assertEqual((manifest["docs_root"], manifest["presets"]), ("docs/开发文档", list(install.PRESETS)))
        self.assertEqual(manifest["hooks"], {"enabled": True, "settings": "project", "python_cmd": None})
        self.assertEqual(manifest["docs_root"], self.json("tools/doc_kit/config.json")["docs_root"])  # 清单与实际配置一致
        self.assertEqual(sorted(manifest["files"]), install.kit_owned_files(self.kit))
        for rel, recorded in manifest["files"].items():
            self.assertEqual(recorded, install.sha256_file(self.path(rel)), rel)

    def test_existing_doc_symbols_gains_only_the_missing_rules_key(self):
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/doc_symbols.json"
        write(self.path(rel), json.dumps({"说明": "项目自己的规则表"}, ensure_ascii=False) + "\n")
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.json(rel), {"说明": "项目自己的规则表", "rules": []})   # 只补 rules，其他键不动
        before = self.text(rel)
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text(rel), before)                                    # 已有 rules：再升级也不改

    def test_gitignore_comes_from_the_kit_template(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/开发文档/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_existing_gitignore_line_is_not_duplicated(self):
        write(self.path(".gitignore"), "build/\n\ndocs/开发文档/记忆/草稿本.md\n")
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text(".gitignore"), "build/\n\ndocs/开发文档/记忆/草稿本.md\n")  # 已有同样一行：原样保留

    def test_agents_md_and_claude_md(self):
        self.assertEqual(self.install()[0], 0)
        core = self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END)
        self.assertNotIn("{{", self.text("AGENTS.md"))
        self.assertIn("docs/开发文档/index.md", core)
        self.assertEqual(tpl.h2(self.body("AGENTS.md", install.CONV_BEGIN, install.CONV_END)), tpl.CONVENTION_SECTIONS)
        self.assertIn("\n@AGENTS.md\n", self.text("CLAUDE.md"))
        self.assertNotIn("{{", self.text("CLAUDE.md"))
        self.assertRegex(self.text("CLAUDE.md"), r"(?m)^# proj$")              # 项目名 = 目录名

    def test_hooks_are_valid_json_and_shell(self):
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("doc-kit selftest:", out)                               # 自检那一行打印出来了
        if not shutil.which("sh"):
            self.skipTest("没有 POSIX shell")
        settings = self.json(".claude/settings.json")
        for event, groups in doc_hooks.hook_settings()["hooks"].items():
            handlers = [handler for group in settings["hooks"][event] for handler in group["hooks"]]
            self.assertEqual([handler["command"] for handler in handlers],
                             [group["hooks"][0]["command"] for group in groups])
            for command in [handler["command"] for handler in handlers]:
                proc = subprocess.run(["sh", "-n", "-c", command], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_lint_is_clean_on_the_installed_project(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(doc_lint.lint_project(self.target)["findings"], [])


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestExistingContent(InstallCase):
    FOREIGN_HOOK = {"hooks": [{"type": "command", "command": "echo bye"}]}
    EXISTING = {
        "AGENTS.md": "# 我的规则\n\n不许自动提交。\n",
        "CLAUDE.md": "# 项目说明\n\n@AGENTS.md\n\n这是项目自己的补充。\n",
        "docs/开发文档/index.md": "# 入口\n\n项目原有的入口。\n",
        "docs/开发文档/记忆/进度记忆.md": "# 进度\n\n## 正在执行\n\n（无）\n",
        ".gitignore": "build/\n",
        ".claude/settings.json": json.dumps({"hooks": {"Stop": [FOREIGN_HOOK]}}, ensure_ascii=False, indent=2) + "\n",
    }

    def test_existing_files_are_kept_byte_for_byte(self):
        for rel, text in self.EXISTING.items():
            write(self.path(rel), text)
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        for rel in ("CLAUDE.md", "docs/开发文档/index.md", "docs/开发文档/记忆/进度记忆.md"):
            self.assertEqual(self.text(rel), self.EXISTING[rel], rel)           # 已有的内容一个字节都不动
        agents = self.text("AGENTS.md")
        self.assertTrue(agents.startswith(self.EXISTING["AGENTS.md"] + "\n"))    # 两个块追加在末尾
        self.assertIsNotNone(self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END))
        self.assertTrue(self.text(".gitignore").startswith("build/\n\n" + install.GIT_BEGIN))
        self.assertTrue(os.path.exists(self.path("docs/开发文档/概要设计.md")))  # 缺的骨架照补
        self.assertEqual(self.json(".claude/settings.json")["hooks"]["Stop"][0], self.FOREIGN_HOOK)
        backup = re.search(r"已备份：(\S+)（原文件：\.claude/settings\.json）", out)
        self.assertIsNotNone(backup, out)                                     # 改写已有文件之前先备份、打印路径
        self.assertEqual(tpl.read(backup.group(1)), self.EXISTING[".claude/settings.json"])

    def test_claude_md_without_import_gets_the_block_on_top(self):
        write(self.path("CLAUDE.md"), "# 项目说明\n\n正文。\n")
        self.assertEqual(self.install()[0], 0)
        self.assertTrue(self.text("CLAUDE.md").startswith(install.CLAUDE_BEGIN))
        self.assertTrue(self.text("CLAUDE.md").endswith("\n\n# 项目说明\n\n正文。\n"))
        before = self.text("CLAUDE.md")
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text("CLAUDE.md"), before)


class TestIdempotent(InstallCase):
    def test_second_install_changes_nothing(self):
        self.assertEqual(self.install()[0], 0)
        before = tree(self.target)
        code, out, _ = self.install()
        self.assertEqual((code, tree(self.target)), (0, before))
        self.assertIn("新增 0 / 替换 0 / 保留（项目改过）0", out)

    def test_dry_run_prints_the_plan_and_writes_nothing(self):
        code, out, _ = self.install("--dry-run")
        self.assertEqual((code, tree(self.target)), (0, {}))
        for rel in ("tools/doc_kit/doc_lint.py", ".claude/skills/doc-init/SKILL.md", "AGENTS.md", "CLAUDE.md",
                    ".gitignore", ".claude/settings.json", "docs/开发文档/index.md", "tools/doc_kit/config.json"):
            self.assertIn(rel, out)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`run_install` / `read_raw` 不存在报 `AttributeError`（注意辅助函数 `run_install` 与被测函数同名：测试模块里的是上面这个包装，安装器里的是 `install.run_install`）；子进程场景因为 `install.py` 没有入口、什么都不做而失败；现有全部用例不受影响

- [ ] **Step 3: 实现 `read_raw`、`run_install`、`main`**

**预检**（按这个顺序；任何一步不过就抛 `InstallerError`，这时还没有写过任何文件）：

1. `check_python()` 有说明 → 抛。
2. `target = os.path.abspath(args.target)`，不是已存在的目录 → 「目标目录不存在：<路径>」。
3. `missing_kit_files()` 非空 → 「套件不完整，缺少：」+ 逐个列出。
4. `manifest = load_manifest(target)`；`is_upgrade = manifest is not None`。
5. 没有清单、目标**不是**套件目录本身（两边 `os.path.realpath` 比较）、而目标里已有 `tools/doc_kit/` 目录或任意 `.claude/skills/doc-*/` 目录 → 「目标里已经有 tools/doc_kit 或 doc-* skills，但不是本套件装的（没有清单）」。
6. `options = resolve_options(args, manifest)`；`option_docs_root = validate_docs_root(options["docs_root"])`。
7. 两个设置文件都 `read_settings`（存在才读）。带注释之类的文件在这里就让 `SettingsError` 往外抛。
8. 读目标里已有的 `tools/doc_kit/config.json`（存在才读）：用 `read_raw` + `json.loads`，读不出或不是对象 → `InstallerError`。按 `merged_config(现有配置, option_docs_root)` 算出 `effective_docs_root = 合并结果["docs_root"]`（existing config 有 `docs_root` 时它就是 effective）。命令行**显式**给了 `--docs-root` 且与 `effective_docs_root` 不一致 → `InstallerError`（消息以「文档根」开头），不静默覆盖漂移的配置。**本次安装的骨架写入（含模板渲染）、`.gitignore` 正文、config 合并与清单的 `docs_root` 全部用 effective 值**。

**把动作装进 `Plan`**（只读文件、在内存里算内容；执行函数里的「写」都推迟到 `plan.run()`）。动作名与类别：

| 对象 | 动作（类别） | 什么时候 | 清单 `files` 里记什么 |
| --- | --- | --- | --- |
| 套件文件（`kit_owned_files()`，不含下面两个 json） | 新增（add）/ 替换（replace）/ 跳过（skip）/ 保留（keep） | `decide_file_action` 的结果；copy 时目标原不存在算「新增」 | copy、skip 记套件当前内容的哈希；keep 记**上一份清单里的旧哈希**（原来没登记就不记）——这样下次升级仍然认得出「项目改过」 |
| 同上，但目标 == 套件目录 | 跳过（skip） | 永远（不重写自己） | 套件当前内容的哈希 |
| `tools/doc_kit/config.json` | 新增（add）/ 合并配置（replace）/ 跳过（skip） | 不存在；存在且合并后内容变了；合并后没变 | 新写入内容的哈希；跳过时沿用旧哈希（没有就记当前的） |
| `tools/doc_kit/doc_symbols.json` | 新增（add）/ 合并（replace）/ 跳过（skip） | 不存在才写 `{"rules": []}`；已存在时读入 JSON，缺 `rules` 键就补 `{"rules": []}` 并写回（其余键与内容不动），已有 `rules` 就跳过；不是对象 → `InstallerError` | 同 `config.json` |
| 骨架 `SKELETON_FILES` | 新增（add）/ 跳过（skip） | 目标里没有才写 | 不记（骨架归项目） |
| `AGENTS.md` | 新建（add）/ 替换受管块（replace）/ 追加受管块（add）/ 不变（skip） | `update_agents_md` 的四种结果 | 不记 |
| `CLAUDE.md` | 新建（add）/ 替换引用块（replace）/ 插入引用块（add）/ 不变（skip） | `update_claude_md` | 不记 |
| `.gitignore` | 新建（add）/ 替换受管块（replace）/ 追加受管块（add）/ 不变（skip） | `update_gitignore` | 不记 |
| 两个设置文件 | 合并钩子 / 移除钩子 / 不变（skip） | 见下「钩子」。合并、移除这两个动作：文件原已存在算替换（replace），本次才创建算新增（add） | 不记 |

几个要点：

- **目标 == 套件目录**：`config.json` 与 `doc_symbols.json` 也一律按「跳过」处理，同上一行——不重写自己。
- **执行函数**（复制、写文件）的统一规矩：目标文件已存在就先 `backup_file` 并打印一行 `已备份：<备份路径>（原文件：<相对路径>）`，再建父目录、写进去。
- **套件文件**：源 = `<套件根>/<rel>`，目标 = `<target>/<rel>`；`config.json`、`doc_symbols.json` 走下一行。`config.json` 的现有配置已在预检第 8 步读入并算出 `effective_docs_root`，这里直接用合并结果，不要再读一遍；`doc_symbols.json` 读入 JSON（不是对象 → `InstallerError`）；只补缺失的顶层 `rules` 键，补的值为 `[]`，其他键与已有内容一个字节不动。
- **骨架**：`.gitkeep` 写空文件；其余读 `kit/docs/<rel>`，`render_template(文本, project_name, effective_docs_root)`，目标路径也用 `effective_docs_root`。`代码检查/index.md` 另外把 `PRESET_RULES_MARKER` 那一行换成各预设 `check-rules.md` 的正文（存在才有，之间空一行）；一个都没有就把这一行删掉。
- **AGENTS.md**：核心块正文 = `render_template(kit/agents/core.md, project_name, effective_docs_root)`；约定块正文 = `render_template(build_conventions(presets), project_name, effective_docs_root)`（预设只替换仍是 TODO 的小节，其余保留占位）；都经过 `update_agents_md`。
- **CLAUDE.md**：`skeleton_body` 始终是 `render_template(build_claude_skeleton(presets), project_name, effective_docs_root)`；升级且文件已有引用块时安装器不看它（引用块完全不动），文件被项目删掉时才用它重建。
- **.gitignore**：读套件文件 `kit/agents/gitignore.txt`，`render_template(文本, project_name, effective_docs_root)` 得到受管块正文 `gitignore_body`（模板当前只有一行草稿本路径）；`already_ignored = draft_already_ignored(target, gitignore_body.strip())`；`update_gitignore(现有内容, gitignore_body, already_ignored)`。不要再用 `docs_root + "/记忆/草稿本.md"` 硬拼正文。
- **钩子**：`hooks` 是 `on` → `--settings` 指定的那个文件用 `merge_hook_settings(现有, doc_hooks.hook_settings(python_cmd))`，另一个文件用 `strip_hook_settings`；`off` → 两个文件都 `strip_hook_settings`。结果与现有不同才进计划（写 `dump_settings(结果)`）。`python_cmd` 已由 `resolve_options` 校验并 strip，不会把空串传进 `hook_settings`。

**执行与输出**：

- `args.dry_run`：打印「计划（没有写入任何文件）：」+ `plan.table()`，返回 0。
- 否则 `plan.run()`；写清单（内容与现有文件相同就不写）：

  ```json
  {"kit_version": "…", "docs_root": "…", "presets": ["…"], "hooks": {"enabled": true, "settings": "project", "python_cmd": null}, "files": {"相对路径": "sha256"}}
  ```

  `json.dumps(ensure_ascii=False, indent=2) + "\n"`，`write_text_atomic` 写。
  清单里的 `docs_root` 用预检第 8 步算出的 `effective_docs_root`。**骨架写入（含模板渲染）、`.gitignore` 正文、config 合并与清单的 `docs_root` 四处同源**：统一使用 `effective_docs_root`（existing config 有 `docs_root` 时它就是 effective；命令行显式给出且与它不一致时预检已报错，不会走到这里）。
  `files` 只登记 `kit_owned_files()` 的结果（`tools/doc_kit/` 下的脚本与 json、七个 skill）。`kit/agents`、`kit/docs` 这类骨架模板源不登记：它们安装时被渲染成项目文件，骨架升级只补缺失、约定块与 `CLAUDE.md` 项目补充区归项目，登记哈希既没有用途，反而会让「保留（项目改过）」的告警凭空出现。
- `hooks` 是 `on` → `run_hook_selftest(target, python_cmd)`，`shell` 不传（按本机真实情况）。跑通：把那一行原样打印到标准输出；没跑通：**标准错误**打印两行（标准输出只保留正常结果）——
  `警告：钩子在本机不会生效（<原因>）。` 与 `      可以固定解释器再装一次：python3 install.py --target <目标> --python-cmd "<建议>"`（建议：Windows 写 `py -3`，其他平台写 `sys.executable`）。
- 最后打印：

  ```text
  doc-kit <版本> 已安装到 <目标>
  新增 <a> / 替换 <b> / 保留（项目改过）<c> / 跳过 <d>
  <plan.table()>
  文档根：<effective_docs_root>；预设：<用「、」连接，没有预设写「无」>；钩子：<on 或 off>（<设置文件相对路径>，<shell form 或 python_cmd>）
  下一步：在目标项目里启动 claude，执行 /doc-init
  ```

  a、b、c、d 是 `plan.count()` 的四类计数。
- 返回 `1 if plan.count("keep") or not selftest_ok else 0`（钩子是 `off` 时 `selftest_ok` 记为真）。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 17 个，全部通过；Windows 上 `TestFreshInstall` 与 `TestExistingContent` 整类跳过；执行时以实际输出为准）

- [ ] **Step 5: 在真套件上只跑 `--dry-run`**（在套件根执行；这一步不写任何文件）

Run: `python3 install.py --target . --dry-run; echo "exit=$?"`
Expected: `exit=2`，标准错误是「错误：套件不完整，缺少：」加七个还不存在的 `.claude/skills/doc-*/SKILL.md`。这是对的——skills 在计划 4 里写，自举也在那之后（计划 4 最后一个任务）。现在**不要**为了让它通过去建占位的 skill

- [ ] **Step 6: 提交**

```bash
git add install.py tests/test_install.py
git commit -m "feat(install): 安装主流程、结果输出、钩子自检与命令行入口"
```

---

### Task 13: V6 验收（一）——选项沿用与「不覆盖」的场景

**Files:**
- Modify（只在有用例失败、确认是安装器缺陷时）：`install.py`
- Test: `tests/test_install.py`（追加）

**Interfaces:**
- Consumes：任务 12 的 `run_install`。本任务**不引入新函数**。

- [ ] **Step 1: 写场景测试**（追加到 `tests/test_install.py` 末尾；`import re` 已在本文件开头的导入组里，不要重复添加）

```python
class TestOptionsInPractice(InstallCase):
    def test_custom_docs_root(self):
        code, out, _ = self.install("--docs-root", "docs")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(self.path("docs/index.md")))
        self.assertFalse(os.path.exists(self.path("docs/开发文档")))
        cfg = self.json("tools/doc_kit/config.json")
        self.assertEqual((cfg["docs_root"], cfg["guard"]["ignore"]),
                         ("docs", ["docs/**", "tools/doc_kit/**", ".claude/**"]))
        self.assertIn("docs/index.md", self.text("AGENTS.md"))
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/记忆/草稿本.md\n" + install.GIT_END + "\n")
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["docs_root"], "docs")
        self.assertEqual(doc_lint.lint_project(self.target)["findings"], [])

    def test_existing_config_docs_root_is_used_everywhere(self):
        self.assertEqual(self.install()[0], 0)
        cfg = self.json("tools/doc_kit/config.json")
        cfg["docs_root"] = "docs"
        write(self.path("tools/doc_kit/config.json"), json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
        code, out, _ = self.install()                       # 升级不带 --docs-root：existing config 是 effective
        self.assertEqual(code, 0, out)
        self.assertEqual(self.json("tools/doc_kit/config.json")["docs_root"], "docs")
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["docs_root"], "docs")
        self.assertTrue(os.path.exists(self.path("docs/index.md")))            # 骨架写到 effective 根
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_cli_docs_root_conflicting_with_existing_config_aborts(self):
        self.assertEqual(self.install()[0], 0)
        cfg = self.json("tools/doc_kit/config.json")
        cfg["docs_root"] = "docs2"                          # 配置漂移：与清单记录的默认根不同
        write(self.path("tools/doc_kit/config.json"), json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
        before = tree(self.target)
        code, _, err = self.install("--docs-root", "docs/开发文档")   # CLI 与 effective 不一致
        self.assertEqual((code, tree(self.target)), (2, before))      # 不静默覆盖、零写入
        self.assertTrue(err.startswith("错误：文档根"), err)

    def test_project_name_from_git_remote(self):
        subprocess.run(["git", "init", "-q", self.target], check=True)
        kitpath.git("remote", "add", "origin", "http://example.invalid/team/Widget.git", cwd=self.target)
        self.assertEqual(self.install()[0], 0)
        self.assertTrue(self.text("docs/开发文档/index.md").startswith("# Widget"))
        self.assertRegex(self.text("CLAUDE.md"), r"(?m)^# Widget$")

    def test_preset_rules_only_merged_into_a_new_check_index(self):
        check = "docs/开发文档/代码检查/index.md"
        self.assertEqual(self.install()[0], 0)
        text = self.text(check)
        self.assertEqual(re.findall(r"^### ([GC]\d) ", text, flags=re.M),
                         ["G%d" % n for n in range(1, 9)] + ["C%d" % n for n in range(1, 7)])
        self.assertNotIn(install.PRESET_RULES_MARKER, text)
        rules = os.path.join(self.kit, "kit", "presets", "c-cpp-embedded", "check-rules.md")
        write(rules, tpl.read(rules) + "\n### C7 以后版本新增的规则\n\n说明。\n")
        self.assertEqual(self.install()[0], 0)
        self.assertNotIn("### C7", self.text(check))                 # 已存在的骨架文档一个字节都不动

    def test_preset_none(self):
        code, _, _ = self.install("--preset", "none")
        self.assertEqual(code, 0)
        check = self.text("docs/开发文档/代码检查/index.md")
        self.assertNotIn("### C1", check)
        self.assertNotIn(install.PRESET_RULES_MARKER, check)          # 没有预设规则：标记那一行删掉
        conventions = self.body("AGENTS.md", install.CONV_BEGIN, install.CONV_END)
        self.assertEqual(tpl.h2(conventions), tpl.CONVENTION_SECTIONS)
        self.assertEqual(conventions.count("<!-- TODO(doc-init) -->"), len(tpl.CONVENTION_SECTIONS))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["presets"], [])


class TestHookChoices(InstallCase):
    def test_hooks_off_and_remembered(self):
        code, _, _ = self.install("--hooks", "off")
        self.assertEqual((code, os.path.exists(self.path(".claude/settings.json"))), (0, False))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"],
                         {"enabled": False, "settings": "project", "python_cmd": None})
        self.assertEqual(self.install()[0], 0)                              # 升级不带参数：沿用 off
        self.assertFalse(os.path.exists(self.path(".claude/settings.json")))

    def test_hooks_off_removes_installed_hooks(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.install("--hooks", "off")[0], 0)
        self.assertNotIn("doc_kit/doc_hooks.py", self.text(".claude/settings.json"))

    def test_settings_local_moves_the_entries(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.install("--settings", "local")[0], 0)
        self.assertNotIn("doc_kit/doc_hooks.py", self.text(".claude/settings.json"))      # 不会两处都留着
        self.assertIn("doc_kit/doc_hooks.py", self.text(".claude/settings.local.json"))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["settings"], "local")

    def test_python_cmd_is_recorded_and_reused(self):
        self.assertIn(self.install("--python-cmd", "py -3")[0], (0, 1))   # 本机有没有 py 启动器，退出码不一样
        handler = self.json(".claude/settings.json")["hooks"]["Stop"][0]["hooks"][0]
        self.assertEqual((handler["command"], handler["args"][0]), ("py", "-3"))
        self.assertEqual(handler["args"][-2:], ["${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py", "stop"])
        self.assertIn(self.install()[0], (0, 1))                           # 升级不带参数：沿用 exec form
        self.assertEqual(self.json(".claude/settings.json")["hooks"]["Stop"][0]["hooks"][0]["command"], "py")
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["python_cmd"], "py -3")
        code, out, _ = self.install("--python-cmd", "auto")               # auto：回到跨平台的 shell form
        self.assertEqual((code, "doc-kit selftest:" in out), (0, True))
        self.assertNotIn("args", self.json(".claude/settings.json")["hooks"]["Stop"][0]["hooks"][0])
        self.assertIsNone(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["python_cmd"])

    def test_warning_when_the_hook_cannot_run(self):
        code, out, err = self.install("--python-cmd", "no-such-python-3")
        self.assertEqual(code, 1)
        self.assertNotIn("doc-kit selftest:", out)
        self.assertRegex(err, r"钩子在本机不会生效（启动失败")              # 警告只写标准错误
        self.assertIn("--python-cmd", err)                                 # 给出改法


class TestKeepWhatTheProjectChanged(InstallCase):
    def test_modified_skill_is_kept_reported_and_overwritten_only_with_force(self):
        self.assertEqual(self.install()[0], 0)
        rel = ".claude/skills/doc-sync/SKILL.md"
        write(self.path(rel), tpl.read(self.path(rel)) + "\n项目自己补充的说明。\n")
        source = os.path.join(self.kit, *rel.split("/"))
        write(source, tpl.read(source) + "\n新版本改了这里。\n")
        code, out, _ = self.install()
        self.assertEqual(code, 1)
        self.assertIn("项目自己补充的说明", self.text(rel))
        self.assertNotIn("新版本改了这里", self.text(rel))
        self.assertRegex(out, r"(?m)^\s*保留\s+" + re.escape(rel) + r"$")
        self.assertIn("新增 0 / 替换 0 / 保留（项目改过）1", out)
        self.assertEqual(self.install("--force")[0], 0)
        self.assertIn("新版本改了这里", self.text(rel))

    def test_modified_conventions_survive_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        self.set_body("AGENTS.md", install.CONV_BEGIN, install.CONV_END, "## 构建与测试\n\n本项目：make all\n")
        core = os.path.join(self.kit, "kit", "agents", "core.md")
        write(core, tpl.read(core) + "\n新版本加进来的一句话。\n")
        code, _, _ = self.install()
        self.assertEqual(code, 0)
        self.assertEqual(self.body("AGENTS.md", install.CONV_BEGIN, install.CONV_END), "## 构建与测试\n\n本项目：make all\n")
        self.assertIn("新版本加进来的一句话。", self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END))

    def test_reference_block_is_not_rewritten_on_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        body = "@AGENTS.md\n\n项目自己改过的引用块。\n"
        self.set_body("CLAUDE.md", install.CLAUDE_BEGIN, install.CLAUDE_END, body)
        before = self.text("CLAUDE.md")
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text("CLAUDE.md"), before)                    # 升级不读不写引用块（设计 5.2）
        self.assertEqual(self.body("CLAUDE.md", install.CLAUDE_BEGIN, install.CLAUDE_END), body)


class TestPathsAndEnvironment(InstallCase):
    def test_path_with_spaces_and_chinese(self):
        self.target = os.path.join(self.base, "项目 dir（测试）")
        os.mkdir(self.target)
        code, out, err = self.install()
        self.assertEqual(code, 0, out + err)
        self.assertIn("doc-kit selftest:", out)                            # 钩子自检在这样的路径下也跑得通
        self.assertIsNotNone(self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["docs_root"], "docs/开发文档")

    @unittest.skipIf(os.name == "nt", "用 PATH 模拟「一个解释器都没有」只在 POSIX 上可靠")
    def test_unusable_interpreters_produce_a_warning(self):
        empty = os.path.join(self.base, "空目录")
        os.mkdir(empty)
        code, out, err = self.install(env={"PATH": empty})
        self.assertEqual(code, 1)
        self.assertIn("钩子在本机不会生效", err)                            # 警告只写标准错误
        self.assertIn("没有任何输出", err)                                 # 原因要说清楚，不能只是一句「失败」
        self.assertIn("--python-cmd", err)
        self.assertNotIn("doc-kit selftest:", out)
```

- [ ] **Step 2: 跑测试**

Run: `python3 -m unittest discover -s tests`
Expected: 这些场景用例检查的是任务 12 的安装器在设计 5.9 与第 10 节里已经承诺的行为，理想情况下直接全过。失败的话先定性质：

- 是安装器的缺陷 → 修 `install.py`。**不要改测试去迁就实现**，也不要为了让某条通过去改套件模板。
- 是这份计划与设计不一致，或者两条要求互相矛盾 → 停下来向用户报告，等确认。

- [ ] **Step 3: 修到全过，然后反向验证两条「保留」**

临时把 `decide_file_action` 里「项目改过 → keep」改成一律 `copy`，确认 `test_modified_skill_is_kept_reported_and_overwritten_only_with_force` 转红；再临时让 `update_agents_md` 用传进来的约定块正文无条件覆盖现有的约定块（这正是它要防的缺陷），确认 `test_modified_conventions_survive_upgrade` 转红。两处都改回来，重跑确认全绿。

- [ ] **Step 4: 跑全部测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的场景用例，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add tests/test_install.py install.py
git commit -m "test(install): V6 场景——选项沿用、钩子三个选择、项目改过的文件不被覆盖"
```

---

### Task 14: `install.py`（六）——卸载

**Files:**
- Modify: `install.py`（`run_uninstall`、`parse_args` 加 `--uninstall`、`main` 分派）
- Test: `tests/test_install.py`（追加）

**Interfaces:**
- Consumes：`remove_block`（任务 8）、`strip_hook_settings` / `write_text_atomic` / `backup_file`（任务 9）、`sha256_file` / `load_manifest`（任务 10）。
- Produces：

  ```text
  def run_uninstall(args) -> int
  #     ① target = os.path.abspath(args.target)，不是已存在的目录 → InstallerError（消息里有「目标目录」）
  #     ② manifest = load_manifest(target)；没有清单 → InstallerError（消息里有「清单」）
  #     ③ 清单 files 里登记的文件按路径排序逐个处理：目标不存在 → 跳过；
  #        没给 --force 且目标内容的哈希 != 登记的哈希 → 保留（项目改过）；否则 → 删除。
  #        有保留的文件时清单也留着（这样才能加 --force 再卸一次），一个都没保留才删清单
  #     ④ AGENTS.md：remove_block(核心块)；remove_block(约定块, keep_body=True)。CLAUDE.md：remove_block(引用块)。
  #        .gitignore：受管块在草稿本文件（<清单里的 docs_root>/记忆/草稿本.md）还存在时保留，否则 remove_block。
  #        三个文件读用 read_raw、写用 write_text_atomic；内容变了且文件原已存在 → 先 backup_file 并打印「已备份」那一行；
  #        处理后只剩空白 → 删除文件；文件不存在 → 跳过
  #     ⑤ 两个设置文件都 strip_hook_settings，有变化才写（先备份）
  #     ⑥ 删掉 tools/doc_kit/__pycache__/；再从每个删掉的文件往上删掉被清空的目录，到目标目录为止（目标目录本身不删）
  #     ⑦ 打印「删除 N / 保留（项目改过）N / 跳过 N」；保留的文件每个一行（写法同安装时的动作表：「保留」+ 路径）；
  #        最后一句「已保留：文档骨架、AGENTS.md 的项目约定区正文、CLAUDE.md 的项目补充区、记忆文件」
  #     退出码：有保留的文件 → 1，否则 0
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_install.py` 末尾）

```python
class TestUninstall(InstallCase):
    def uninstall(self, *args):
        return run_install(self.kit, self.target, "--uninstall", *args)

    def customize(self):
        """装好之后让项目「用过」一遍：填了约定区、写了进度、加了外来钩子。"""
        self.set_body("AGENTS.md", install.CONV_BEGIN, install.CONV_END, "## 构建与测试\n\n本项目：make all\n")
        write(self.path("docs/开发文档/记忆/进度记忆.md"), "# 进度\n\n## 正在执行\n\n- 正在做卸载测试。\n")
        settings = self.json(".claude/settings.json")
        settings["hooks"]["Stop"].insert(0, {"hooks": [{"type": "command", "command": "echo bye"}]})
        write(self.path(".claude/settings.json"), install.dump_settings(settings))

    def test_uninstall_removes_the_kit_and_keeps_project_content(self):
        self.assertEqual(self.install()[0], 0)
        self.customize()
        os.remove(self.path("docs/开发文档/记忆/草稿本.md"))       # 草稿本删了：.gitignore 的受管块也该走
        code, out, _ = self.uninstall()
        self.assertEqual(code, 0, out)
        for rel in ("tools", ".claude/skills", ".gitignore"):
            self.assertFalse(os.path.exists(self.path(rel)), rel)      # 套件自己的东西清干净，空目录也清
        agents = self.text("AGENTS.md")
        self.assertNotIn("doc-kit:", agents)
        self.assertEqual(agents, "## 构建与测试\n\n本项目：make all\n")   # 约定区只摘标记
        claude = self.text("CLAUDE.md")
        self.assertNotIn("doc-kit:", claude)
        self.assertNotIn("@AGENTS.md", claude)                          # 引用块删掉
        self.assertRegex(claude, r"(?m)^# proj$")                       # 项目补充区的骨架留着
        self.assertEqual(self.json(".claude/settings.json")["hooks"]["Stop"],
                         [{"hooks": [{"type": "command", "command": "echo bye"}]}])   # 外来的钩子还在
        self.assertIn("正在做卸载测试", self.text("docs/开发文档/记忆/进度记忆.md"))
        self.assertTrue(os.path.exists(self.path("docs/开发文档/index.md")))

    def test_gitignore_block_stays_while_the_draft_exists(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.uninstall()[0], 0)
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/开发文档/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_modified_files_are_kept_until_force(self):
        self.assertEqual(self.install()[0], 0)
        kept = (".claude/skills/doc-sync/SKILL.md", "tools/doc_kit/doc_lint.py")
        for rel in kept:
            write(self.path(rel), tpl.read(self.path(rel)) + "\n# 项目改过\n")
        code, out, _ = self.uninstall()
        self.assertEqual(code, 1)
        for rel in kept:
            self.assertIn("# 项目改过", self.text(rel))
            self.assertRegex(out, r"(?m)^\s*保留\s+" + re.escape(rel) + r"$")
        self.assertTrue(os.path.exists(self.path("tools/doc_kit/kit_manifest.json")))   # 留着清单，才能加 --force 再卸一次
        self.assertEqual(self.uninstall("--force")[0], 0)
        self.assertEqual([rel for rel in kept if os.path.exists(self.path(rel))], [])
        self.assertFalse(os.path.exists(self.path("tools")))

    def test_without_manifest_aborts(self):
        code, _, err = self.uninstall()
        self.assertEqual((code, tree(self.target)), (2, {}))
        self.assertIn("清单", err)

    def test_untouched_conventions_stay_as_plain_text(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.uninstall()[0], 0)
        agents = self.text("AGENTS.md")
        self.assertEqual(tpl.h2(agents), tpl.CONVENTION_SECTIONS)            # 没填过的约定区也留着
        # 默认装两个预设：五个小节被预设填上，只剩「构建与测试」「临时目录」仍是 TODO
        self.assertEqual(agents.count("<!-- TODO(doc-init) -->"), 2)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`install.run_uninstall` 不存在报 `AttributeError`；现有全部用例不受影响

- [ ] **Step 3: 实现 `run_uninstall`，给 `parse_args` 加 `--uninstall`，`main` 按它分派**

- 步骤照 Interfaces 块。几个签名定不下来的点：
  - 「只剩空白」= `text.strip()` 为空串。
  - `.gitignore` 的处理顺序：先算 `remove_block` 之后的新内容，再决定——草稿本文件存在就什么都不做（受管块原样留着）；不存在才用新内容。
  - 往上清空目录：从被删文件的父目录开始，`os.path.isdir` 且 `os.listdir` 为空就 `os.rmdir`，再往上一级；碰到目标目录本身（`os.path.abspath` 相等）就停。
- 卸载**不动**的东西，代码里一行都不要有：`docs/` 下的任何文件、`AGENTS.md` 约定块的正文、`CLAUDE.md` 引用块以外的内容、`tools/doc_kit/lint_baseline.json`。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 5 个，全部通过；执行时以实际输出为准）

- [ ] **Step 5: 提交**

```bash
git add install.py tests/test_install.py
git commit -m "feat(install): 卸载——只删清单登记且未被项目修改的文件"
```

---

### Task 15: V6 验收（二）——目标就是套件目录，整份计划收尾

**Files:**
- Modify（只在有用例失败、确认是安装器缺陷时）：`install.py`
- Test: `tests/test_install.py`（追加）
- Modify: `docs/开发文档/记忆/进度记忆.md`（记一条）

**Interfaces:**
- Consumes：任务 12 的「目标 == 套件目录时跳过复制」分支。本任务不引入新函数。

- [ ] **Step 1: 写测试**（追加到 `tests/test_install.py` 末尾）

```python
class TestBootstrap(unittest.TestCase):
    def test_target_is_the_kit_itself(self):
        base, kit = copy_kit()
        self.addCleanup(shutil.rmtree, base, True)
        owned = install.kit_owned_files(kit)
        before = {rel: install.sha256_file(os.path.join(kit, *rel.split("/"))) for rel in owned}
        code, out, err = run_install(kit, kit)
        self.assertEqual(code, 0, out + err)
        for rel in ("AGENTS.md", "CLAUDE.md", ".gitignore", ".claude/settings.json", "tools/doc_kit/kit_manifest.json",
                    "docs/开发文档/index.md", "docs/开发文档/记忆/草稿本.md"):
            self.assertTrue(os.path.exists(os.path.join(kit, *rel.split("/"))), rel)
        after = {rel: install.sha256_file(os.path.join(kit, *rel.split("/"))) for rel in owned}
        self.assertEqual(after, before)                                   # 目标 == 源：自己的文件一个字节都不重写
        self.assertEqual(json.loads(tpl.read(os.path.join(kit, *install.MANIFEST.split("/"))))["files"], after)
        self.assertEqual(doc_lint.lint_project(kit)["findings"], [])      # 自举后的套件目录：lint 干净
        self.assertEqual(run_install(kit, kit, "--dry-run")[0], 0)        # 再装一次（升级）也走得通
```

- [ ] **Step 2: 跑全部测试**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（现有全部用例 + 本任务新增的 1 个，全部通过；执行时以实际输出为准）。`TestBootstrap` 失败的话按任务 13 Step 2 的办法定性质再处理

- [ ] **Step 3: 自检一遍设计 5.9 的安装步骤与卸载段**

对着设计 5.9 的九个安装步骤和卸载那一段逐条读，每条在本计划里找到对应的任务与用例。对不上的写进进度记忆那一项的「未做」，不要悄悄放过。

- [ ] **Step 4: 记进度**

在 `docs/开发文档/记忆/进度记忆.md` 的「已执行」顶部加一条（编号 = 现在最上面那条 + 1；小标签用「用户指令」「结论」「修改」「验证」「未做」「[验收]」；60 行以内）：写明计划 3 做出了什么（模板、预设、骨架、`install.py` 的六部分）、测试数（现有全部用例 + 本计划新增，全部通过；POSIX 上仅基线 1 个跳过，Windows 上另有整类跳过，见 Review Focus）、**还没有做的**是真正的自举（`python3 install.py --target .`）——它要等计划 4 把七个 skills 写完，在那份计划的最后一个任务里做。

- [ ] **Step 5: 提交**

```bash
git add tests/test_install.py install.py docs/开发文档/记忆/进度记忆.md
git commit -m "test(install): 目标即套件目录的场景（V6）；进度记忆"
```

---
