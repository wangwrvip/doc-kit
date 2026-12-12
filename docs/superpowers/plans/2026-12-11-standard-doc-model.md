# 标准开发文档模型实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 doc-kit 的文档骨架从「任务 md 为中心」改成「需求 / 设计 / 用例 / 测试结果 / 审核各自独立，进度记忆做任务总账」，并让 `flow` 能检查追溯链、按路径给出该读的文档。

**Architecture:** 先扩语言剖面与文档骨架（纯新增资产），再把 `doc-kit flow` 的任务发现改读 `任务列表/index.md` 的导航表（旧 `tasks/*.md` 保留为回落），然后加追溯链检查与 `flow context`，最后接 SessionStart 注入并同步 skills、项目文档与版本。所有规则、路径、章节名从 `doc_common.profile()` 取。

**Tech Stack:** Python 3.8+、标准库、Markdown 文档骨架、`unittest`。

**Spec:** `docs/superpowers/specs/2026-12-11-standard-doc-model-design.md`

## Global Constraints

- 只用 Python 标准库，兼容 3.8+；不引入第三方依赖。
- 路径、章节名、表格列名一律从语言剖面取；规则与检查里不写死中文路径。
- 钩子保持 fail-open：读不到输入、内部异常、解释器探测失败都静默退出 0。
- `kit_owned_files()` 的目标路径是冻结契约；新增资产只加源码映射，不改已有目标路径。
- 自举零重写：`python3 install.py --target .` 只补缺失文件、登记哈希，不重写套件自有文件；`.claude/skills` 与 `kit/skills/zh` 必须逐字节一致。
- 每个任务结束跑：`python3 -m unittest tests.test_standard_doc_model -v`（相关任务）与 `python3 tools/doc_kit/doc_lint.py`（0 error / 0 warning）。
- 收尾跑全量：`python3 -m unittest discover -s tests`。
- 本项目的提交必须由用户允许；计划中的 commit 步骤执行前先征得同意，未同意就保留工作区改动。
- 版本号唯一来源是 `VERSION`；升版本前必须征得用户同意，一次提交只升一次。

## 决策定稿（来自用户确认）

1. `任务列表/index.md` 保留为**纯导航视图**，任务事实以 `记忆/进度记忆.md` 总账为准。
2. 新需求必须有 `REQ-xxx`；纯重构 / 杂务允许在需求列写 `—`，不强制建 REQ。
3. 测试用例**按模块一份**，文件放 `详细设计/测试设计/用例/<模块>.md`，用「关联需求」列关联 REQ。
4. 追溯链检查**先全部作为 warning**；`flow.trace_level=error` 或 `flow check --strict` 时升级为 error。

## Review Focus

- **升级不覆盖项目内容**：在已有项目上跑安装器，只新增缺失骨架，不改已有任务 / 设计正文。归属 Task 9 的 `test_bootstrap` / `test_install` 回归。
- **登记表缺失或格式坏**：`flow` 必须回落到旧 `tasks/*.md`，不能崩溃或把「没有登记」误报成任务不存在。归属 Task 4 的回退用例。
- **非 git / 无 flow 状态**：依赖改动的检查降级为提醒，退出码不受影响。归属 Task 5 的 warning 用例。
- **链接单元格为空 / `—` / 外链**：不能被当成「文件缺失」。归属 Task 5 的 no-link 用例。
- **SessionStart 注入上限**：加入经验指针后，「正在执行」正文仍不超过 20 行 / 每行 200 字符 / 总计 1200 字符。归属 Task 7 的 cap 用例。

---

### Task 1: 需求分析骨架与语言剖面

**Files:**
- Modify: `tools/doc_kit/doc_common.py:86-231`（`SKELETON_FILES`、`_ZH_PROFILE`、`_EN_PROFILE`）
- Create: `kit/docs/zh/需求分析/index.md`
- Create: `kit/docs/zh/需求分析/_模板_需求卡.md`
- Create: `kit/docs/en/requirements/index.md`
- Create: `kit/docs/en/requirements/_template_requirement.md`
- Modify: `kit/docs/zh/index.md`、`kit/docs/en/index.md`
- Test: `tests/test_standard_doc_model.py`（新建）

**Interfaces:**
- Produces: `doc_common.profile(lang)` 新增键：
  - `requirement_dir`：中文 `"需求分析"`，英文 `"requirements"`
  - `requirement_index`：`"<requirement_dir>/index.md"`
  - `requirement_prefix`：`"REQ-"`
  - `test_case_dir`：中文 `"详细设计/测试设计/用例"`，英文 `"detailed-design/test-design/cases"`
- Produces: `skeleton_files` 新增中文 `需求分析/index.md`、`需求分析/_模板_需求卡.md`；英文 `requirements/index.md`、`requirements/_template_requirement.md`。

- [ ] **Step 1: 写失败测试**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_standard_doc_model -v`
Expected: FAIL（`KeyError: 'requirement_dir'` 或文件不存在）。

- [ ] **Step 3: 扩剖面与骨架**

在 `_ZH_PROFILE` 的 `task_index` 附近加入上面 `Interfaces` 的四个键；英文剖面加对应值。`SKELETON_FILES` 在 `概要设计.md` 之后插入两个中文路径；英文 `skeleton_files` 在 `overview-design.md` 之后插入两个英文路径。不要加 `.gitkeep`（`tests/test_templates.py` 钉住中文恰好 6 个）。

新建 `需求分析/index.md`：标题、属性表、`## 命名规则`（REQ 编号全局递增）、`## 需求总表`（列：编号 / 标题 / 状态 / 模块 / 验收标准 / 文档）、`## 变更记录`。新建 `_模板_需求卡.md`：背景 / 目标 / 范围 / 验收标准 / 变更记录五章。英文同名结构。中文根索引加一行：

```markdown
| [需求分析](需求分析/index.md) | 需求编号、验收标准与变更记录。 |
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_standard_doc_model -v && python3 -m unittest tests.test_templates tests.test_i18n -v`
Expected: PASS；骨架文件清单与目录树一致。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py`
Expected: 0 error / 0 warning（新骨架模板被排除项跳过；`需求分析/index.md` 可从根索引到达）。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_common.py kit/docs/zh kit/docs/en tests/test_standard_doc_model.py
git commit -m "feat(docs): 新增需求分析骨架与语言剖面"
```

---

### Task 2: 测试用例骨架

**Files:**
- Modify: `tools/doc_kit/doc_common.py`（`SKELETON_FILES`、两个剖面）
- Create: `kit/docs/zh/详细设计/测试设计/用例/_模板_模块用例.md`
- Create: `kit/docs/en/detailed-design/test-design/cases/_template_module-cases.md`
- Modify: `kit/docs/zh/详细设计/测试设计/README.md`
- Modify: `kit/docs/en/detailed-design/test-design/README.md`
- Test: `tests/test_standard_doc_model.py`

**Interfaces:**
- Consumes: Task 1 的 `test_case_dir`。
- Produces: 用例模板表格列（中文）：`编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化`；英文：`ID | Requirement | Preconditions | Steps | Expected | Automation`。

- [ ] **Step 1: 写失败测试**

```python
class TestCaseSkeleton(unittest.TestCase):
    def test_case_template_columns(self):
        text = read(skeleton("详细设计/测试设计/用例/_模板_模块用例.md"))
        for column in ("编号", "关联需求", "前置条件", "步骤", "预期", "自动化"):
            self.assertIn(column, text)

    def test_test_design_mentions_case_directory(self):
        text = read(skeleton("详细设计/测试设计/README.md"))
        self.assertIn("用例/", text)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_standard_doc_model.TestCaseSkeleton -v`
Expected: FAIL（文件或章节不存在）。

- [ ] **Step 3: 新增用例模板与索引说明**

在 `SKELETON_FILES` 的 `详细设计/测试设计/README.md` 之后插入 `详细设计/测试设计/用例/_模板_模块用例.md`；英文剖面加 `detailed-design/test-design/cases/_template_module-cases.md`。模板正文写：标题、`## 用例清单`（上述列）、`## 维护规则`（每个模块一份，TC 编号在本文件内递增，关联需求写 `REQ-xxx` 或 `—`）。测试设计 README 的「模块索引」章节补一句：用例文档路径形如 `用例/<模块>.md`。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_standard_doc_model -v && python3 -m unittest tests.test_templates tests.test_i18n -v`
Expected: PASS。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py`
Expected: 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_common.py kit/docs/zh kit/docs/en
git commit -m "feat(docs): 新增按模块组织的测试用例骨架"
```

---

### Task 3: 任务导航视图与进度记忆总账

**Files:**
- Modify: `kit/docs/zh/任务列表/index.md`
- Modify: `kit/docs/en/tasks/index.md`
- Modify: `kit/docs/zh/记忆/进度记忆.md`
- Modify: `kit/docs/en/memory/progress.md`
- Test: `tests/test_standard_doc_model.py`

**Interfaces:**
- Produces: 任务导航表的固定表头（中文）：`| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |`；英文：`| ID | Title | Requirement | Design | Test case | Review | Module | Status | Document |`。
- Produces: `任务列表/index.md` 不再包含 `## 任务文档模板`；任务事实指向 `记忆/进度记忆.md`。

- [ ] **Step 1: 写失败测试**

```python
class TestTaskLedgerSkeleton(unittest.TestCase):
    REGISTRY = "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |"

    def test_task_index_is_registry(self):
        text = read(skeleton("任务列表/index.md"))
        self.assertIn(self.REGISTRY, text)
        self.assertNotIn("## 任务文档模板", text)
        self.assertIn("进度记忆", text)

    def test_progress_memory_describes_ledger(self):
        text = read(skeleton("记忆/进度记忆.md"))
        self.assertIn("任务总账", text)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_standard_doc_model.TestTaskLedgerSkeleton -v`
Expected: FAIL。

- [ ] **Step 3: 重写两份任务索引与进度记忆说明**

中文 `任务列表/index.md` 保留标题与属性表；`## 命名与证据目录` 改成：任务在总账登记，导航表只放编号与链接，证据仍放 `res/`；新增 `## 任务导航`，先给一张总表（上述表头），再保留 `### 按实施顺序` / `### 按模块` / `### 按阶段` 三个视图；删除整段 `## 任务文档模板`。英文同步。

`记忆/进度记忆.md` 的 `## 正在执行` 下补一句：`> 本文件是任务总账；「正在执行」只放当前任务的编号、名称、关联文档路径与关注文件，「已执行」每条带 TASK 编号与链接。` 英文同步。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_standard_doc_model -v && python3 -m unittest tests.test_templates -v`
Expected: PASS（渲染后的骨架 lint 干净）。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py`
Expected: 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add kit/docs/zh kit/docs/en
git commit -m "feat(docs): 任务列表改为导航视图，进度记忆作为任务总账"
```

---

### Task 4: flow 从登记表发现任务并写入关联路径

**Files:**
- Modify: `tools/doc_kit/doc_flow.py:116-160`（`discover_task`）、`:290-295`（`_mentions_task`）、`:443-493`（`_in_progress_body` / `cmd_start`）、`:552-589`（`cmd_close`）
- Modify: `tools/doc_kit/messages.py`（flow 段）
- Test: `tests/test_flow.py`

**Interfaces:**
- Consumes: Task 3 的导航表头。
- Produces: `discover_task(root, config, number=None) -> dict | None`，返回键保持 `number / name / file / rel / path`，新增：
  - `kind`: `"registry"` 或 `"legacy"`
  - `links`: `{"requirement": str, "design": str, "test_case": str, "review": str, "plan": str}`；没有的键为空串。
- Produces: `_cell_target(cell: str, base_rel: str) -> str`：把 Markdown 链接或反引号路径归一成相对文档根的路径；空、`—`、`无`、`TBD` 返回 `""`。
- Produces: `_mentions_task(text, task)` 同时识别 `任务 N`、`Task N`、`TASK-00N`。
- Produces: 新消息键 `flow.progress.line_registry`、`flow.progress.links`、`flow.progress.link_item`、`flow.progress.no_links`。

- [ ] **Step 1: 写失败测试**

在 `tests/test_flow.py` 增加：

```python
REGISTRY = """# 任务列表

## 任务导航

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 登录验证码 | [REQ-001](../需求分析/REQ-001-登录验证码.md) | [设计](../详细设计/auth/README.md) | — | — | auth | 进行中 | — |
"""


class TestRegistryTask(FlowCase):
    def test_discover_registry_task(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["kind"], task["name"]), ("registry", "登录验证码"))
        self.assertEqual(task["links"]["requirement"], "需求分析/REQ-001-登录验证码.md")
        self.assertEqual(task["links"]["design"], "详细设计/auth/README.md")
        self.assertEqual(task["links"]["test_case"], "")

    def test_start_writes_links_into_in_progress(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        progress = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertIn("TASK-001", progress)
        self.assertIn("需求分析/REQ-001-登录验证码.md", progress)

    def test_start_falls_back_to_legacy_task_document(self):
        self.make(files={"任务列表/index.md": "# 任务列表\n"})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual(task["kind"], "legacy")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_flow.TestRegistryTask -v`
Expected: FAIL（`KeyError: 'kind'` 或找不到任务）。

- [ ] **Step 3: 实现登记表解析与回落**

`discover_task` 先读 `prof["task_index"]`：扫描 Markdown 表格，找表头含「编号」与「标题」的表；按表头名取单元格；编号接受 `TASK-001` / `TASK-1` / `1`。命中后构造 `kind="registry"` 的 dict，`rel` 用 `prof["task_index"]`，`links` 用 `_cell_target` 解析（相对 `任务列表/` 的 `../` 先归一）。找不到再走现有 `tasks/*.md` 逻辑，返回 `kind="legacy"`、`links={}`。

`cmd_start` 在 `kind=="registry"` 时标题直接用 `task["name"]`，不调用 `task_title`。`_in_progress_body` 增加一行关联路径（有链接才写，没有写 `flow.progress.no_links`）。`cmd_close` 的「已执行」骨架同样追加一行关联路径。路径用 `%(kind)s %(path)s` 的形式，消息键中英齐全。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_flow -v`
Expected: PASS（含原有 start/check/close 用例）。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py && python3 -m unittest tests.test_messages -v`
Expected: 0/0；消息键中英齐全。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_flow.py tools/doc_kit/messages.py tests/test_flow.py
git commit -m "feat(flow): 从任务导航表发现任务并写入关联路径"
```

---

### Task 5: flow 追溯链检查（先提醒）

**Files:**
- Modify: `tools/doc_kit/doc_flow.py:302-436`（`check_project`）
- Modify: `tools/doc_kit/doc_common.py:73-78`（`DEFAULT_CONFIG["flow"]` 加 `trace_level`）
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_flow.py`

**Interfaces:**
- Consumes: Task 4 的 `task["kind"]` 与 `task["links"]`。
- Produces: 新检查项 id：`trace-requirement`、`trace-design`、`trace-test_case`、`trace-review`、`trace-plan`。
- Produces: 配置 `flow.trace_level`，取值 `"warning"`（默认）或 `"error"`；`--strict` 仍把全部 warning 升级为 error。

- [ ] **Step 1: 写失败测试**

```python
class TestTraceCheck(FlowCase):
    def test_missing_requirement_is_warning_by_default(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertIn("trace-requirement", out)

    def test_missing_requirement_is_error_when_configured(self):
        self.make(files={"任务列表/index.md": REGISTRY},
                  config={"flow": {"trace_level": "error"}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("trace-requirement", out)

    def test_existing_requirement_passes(self):
        self.make(files={"任务列表/index.md": REGISTRY,
                         "需求分析/REQ-001-登录验证码.md": "# REQ-001\n"})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertNotIn("trace-requirement", out)

    def test_dash_cells_are_not_checked(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertNotIn("trace-test_case", out)
        self.assertNotIn("trace-review", out)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_flow.TestTraceCheck -v`
Expected: FAIL（没有 `trace-*` 输出）。

- [ ] **Step 3: 实现追溯检查**

`DEFAULT_CONFIG["flow"]["trace_level"] = "warning"`；`check_project` 在任务检查之后加：若 `task["kind"] == "registry"`，遍历 `links`，非空路径拼到文档根上，`os.path.isfile` 不存在则 `_finding`。级别取 `"error" if flow.get("trace_level") == "error" else "warning"`。registry 任务跳过 `task-headings` 与 `task-index` 两项（旧任务文档才查）。补消息键 `flow.hint.trace_*`。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_flow -v`
Expected: PASS。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py && python3 -m unittest tests.test_messages -v`
Expected: 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_flow.py tools/doc_kit/doc_common.py tools/doc_kit/messages.py tests/test_flow.py
git commit -m "feat(flow): 增加需求/设计/用例/审核追溯链检查"
```

---

### Task 6: 新增 `flow context <路径>`

**Files:**
- Modify: `tools/doc_kit/doc_flow.py:592-622`（`build_parser` / `main` 增加 `context`）、新增 `cmd_context`
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_flow.py`

**Interfaces:**
- Produces: `python3 tools/doc_kit/doc_flow.py context <路径> [--json] [--target DIR]`。
- Produces: JSON 形状 `{"path": str, "module": str, "task": {"number": int, "title": str} | None, "links": dict}`。
- Produces: 消息键 `flow.msg.context`、`flow.msg.context_module`、`flow.msg.context_link`、`flow.msg.context_no_task`、`flow.msg.context_no_module`。

- [ ] **Step 1: 写失败测试**

```python
class TestContext(FlowCase):
    def test_context_prints_links_for_changed_module(self):
        self.make(files={"任务列表/index.md": REGISTRY},
                  config={"flow": {"modules": [
                      {"name": "auth", "paths": ["src/auth/**"],
                       "design": "详细设计/auth/README.md"}]}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("context", "src/auth/login.py")
        self.assertEqual(code, 0, out)
        self.assertIn("TASK-001", out)
        self.assertIn("需求分析/REQ-001-登录验证码.md", out)
        self.assertIn("详细设计/auth/README.md", out)

    def test_context_without_module_match_warns(self):
        self.make()
        code, out, _ = self.run_flow("context", "src/other/x.py")
        self.assertEqual(code, 0)
        self.assertIn("未匹配", out)

    def test_context_json(self):
        self.make(files={"任务列表/index.md": REGISTRY},
                  config={"flow": {"modules": [
                      {"name": "auth", "paths": ["src/auth/**"],
                       "design": "详细设计/auth/README.md"}]}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("context", "src/auth/login.py", "--json")
        data = json.loads(out)
        self.assertEqual(data["module"], "auth")
        self.assertEqual(data["task"]["number"], 1)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_flow.TestContext -v`
Expected: FAIL（argparse 不认识 `context`）。

- [ ] **Step 3: 实现 `context` 子命令**

路径先转成相对项目根的 POSIX 路径；按 `flow.modules[].paths` 做 `fnmatch_path`，取第一个命中的模块。任务与链接复用 `_state_for_check` 与 `discover_task`。输出固定顺序：任务、模块、需求、设计、用例、审核、计划；没有的项跳过。没有当前任务时打印 `context_no_task` 但仍输出模块设计。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_flow -v`
Expected: PASS。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py && python3 -m unittest tests.test_messages -v`
Expected: 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_flow.py tools/doc_kit/messages.py tests/test_flow.py
git commit -m "feat(flow): 新增 flow context 查询模块关联文档"
```

---

### Task 7: SessionStart 注入经验指针

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py:1048-1100`（`_session_start`）
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_hooks.py`

**Interfaces:**
- Consumes: 语言剖面 `routing_title`、`memory_experience`。
- Produces: `_experience_pointer(project_root: str, config: dict, active_text: str) -> str | None`：读经验记忆「主题路由表」，第一列任一关键词出现在 `active_text` 时，返回一行指针（先读 / 再深入 / 文件路径）；无命中返回 `None`。
- Produces: 消息键 `hooks.session_start.experience`。

- [ ] **Step 1: 写失败测试**

在 `tests/test_hooks.py` 增加：

```python
class TestSessionStartExperience(unittest.TestCase):
    def test_routing_row_matching_active_text_is_injected(self):
        root = kitpath.make_project({
            "记忆/经验记忆.md": (
                "# 经验记忆\n\n## 主题路由表（按场景跳转）\n\n"
                "| 你正在做 / 遇到 | 先读 | 再深入 |\n| --- | --- | --- |\n"
                "| 登录鉴权 | 认证经验 | 权限模型 |\n"),
            "记忆/进度记忆.md": (
                "# 进度记忆\n\n## 正在执行\n\n- TASK-001 登录验证码\n"),
        })
        self.addCleanup(shutil.rmtree, root, True)
        config = doc_common.load_config(root)
        code, out, err = doc_hooks._session_start(root, config)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("认证经验", out)
        self.assertIn("权限模型", out)

    def test_experience_line_stays_within_body_cap(self):
        root = kitpath.make_project({
            "记忆/经验记忆.md": (
                "# 经验记忆\n\n## 主题路由表（按场景跳转）\n\n"
                "| 你正在做 / 遇到 | 先读 | 再深入 |\n| --- | --- | --- |\n"
                "| 登录 | %s | %s |\n" % ("长" * 300, "长" * 300)),
            "记忆/进度记忆.md": "# 进度记忆\n\n## 正在执行\n\n- 登录\n",
        })
        self.addCleanup(shutil.rmtree, root, True)
        out = doc_hooks._session_start(root, doc_common.load_config(root))[1]
        body = "\n".join(out.splitlines()[2:])
        self.assertLessEqual(len(body), 1200)
```

（`kitpath`、`shutil`、`doc_common`、`doc_hooks` 已在 `tests/test_hooks.py` 顶部导入；若没有则补。）

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_hooks.TestSessionStartExperience -v`
Expected: FAIL（输出不含「认证经验」）。

- [ ] **Step 3: 实现经验指针**

用 `doc_lint.section_body(text, prof["routing_title"])` 取路由表；逐行按 `|` 拆单元格，跳过表头与分隔行；第一列按 `、` / `,` 拆关键词，任一关键词是 `active_text` 的子串即命中；收集第二、三列，去重后拼一行。`_session_start` 在指针行之后、正文之前插入该行；正文选择循环的初始 `total` 设为该行长度（含换行），保证总正文仍 ≤ 1200 字符。无命中时不插入，保持现有精确输出测试不变。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_hooks -v`
Expected: PASS（含原有 `test_empty_section_injects_the_path_only` 与 cap 用例）。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py && python3 -m unittest tests.test_messages -v`
Expected: 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_hooks.py tools/doc_kit/messages.py tests/test_hooks.py
git commit -m "feat(hooks): 会话启动注入与任务匹配的经验指针"
```

---

### Task 8: 更新 task / sync / resume / plan 四个 skill

**Files:**
- Modify: `kit/skills/zh/doc-kit-task/SKILL.md`、`kit/skills/zh/doc-kit-sync/SKILL.md`、`kit/skills/zh/doc-kit-resume/SKILL.md`、`kit/skills/zh/doc-kit-plan/SKILL.md`
- Modify: `kit/skills/en/` 对应四份
- Modify: `.claude/skills/` 对应四份（与 `kit/skills/zh` 逐字节一致）
- Modify: `tests/skill_scenarios.py:863-886`（`_check_doc_task`）
- Modify: `tests/test_scenarios.py:112-116`（`golden_task`）
- Test: `tests/test_skills.py`、`tests/test_scenarios.py`

**Interfaces:**
- Consumes: Task 3 的导航表头；Task 4 的 `TASK-xxx` 编号与 `flow start`。
- Produces: `doc-kit-task` 的行为：新任务先在 `任务列表/index.md` 登记一行；纯重构/杂务的需求列写 `—`；复杂任务可选建 `任务列表/plans/TASK-xxx.md`，默认不建；开工用 `doc-kit flow start --task <N>`。
- Produces: `doc-kit-sync` 的「已执行」条目带 `**关联**：需求 …；设计 …；用例 …；审核 …`。
- Produces: `doc-kit-resume` 先读总账「正在执行」与登记表，再读关联文档。
- Produces: `doc-kit-plan` 的计划文档登记到导航表的「文档」列。

- [ ] **Step 1: 写失败测试**

在 `tests/test_standard_doc_model.py` 增加：

```python
class TestTaskSkill(unittest.TestCase):
    def test_task_skill_uses_registry_and_ledger(self):
        path = os.path.join(KIT, "kit", "skills", "zh", "doc-kit-task", "SKILL.md")
        text = read(path)
        self.assertIn("任务导航", text)
        self.assertIn("进度记忆", text)
        self.assertNotIn("建 `任务列表/tasks/", text)

    def test_installed_task_skill_matches_source(self):
        src = os.path.join(KIT, "kit", "skills", "zh", "doc-kit-task", "SKILL.md")
        dst = os.path.join(KIT, ".claude", "skills", "doc-kit-task", "SKILL.md")
        self.assertEqual(read(src), read(dst))
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_standard_doc_model.TestTaskSkill -v`
Expected: FAIL。

- [ ] **Step 3: 改四个 skill 与场景判据**

`doc-kit-task` 保留错误修正记录流程（仍用「现有最大序号」「复制」），把任务文档流程改成：读导航表 → 登记一行 → 可选计划文档 → `flow start`；保留「是否现在开工」这句话，避免 `tests/test_skills.py` 的边界断言失效。`doc-kit-sync` / `doc-kit-resume` / `doc-kit-plan` 按 `Interfaces` 改。英文同步。把四份中文逐个复制到 `.claude/skills/<名>/SKILL.md`。

`tests/skill_scenarios.py` 的 `_check_doc_task` 改为：`src/calc.c` 不变；`任务列表/index.md` 出现 `TASK-004` 登记行；进度记忆「正在执行」出现 `TASK-004`；`任务列表/tasks/` 不新增文件。`tests/test_scenarios.py` 的 `golden_task` 改为登记 `TASK-004` 并写「正在执行」指针；`bad_task` 保持不登记。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_skills tests.test_scenarios tests.test_standard_doc_model -v`
Expected: PASS。

- [ ] **Step 5: 文档自检**

Run: `python3 tools/doc_kit/doc_lint.py`
Expected: 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add kit/skills .claude/skills tests/skill_scenarios.py tests/test_scenarios.py tests/test_standard_doc_model.py
git commit -m "feat(skills): 任务层改为登记表与进度记忆总账"
```

---

### Task 9: 项目文档、迁移说明与版本

**Files:**
- Modify: `docs/开发文档/index.md`、`docs/开发文档/任务列表/index.md`、`docs/开发文档/记忆/进度记忆.md`
- Modify: `README.md`、`README.en.md`、`AGENTS.md`
- Modify: `docs/开发文档/概要设计.md`、`docs/开发文档/详细设计/*/README.md`（涉及模块）
- Modify: `CHANGELOG.md`、`VERSION`（升版本需用户同意）
- Test: `tests/test_bootstrap.py`、`tests/test_install.py`、`tests/test_docs.py`、`tests/test_ci.py`

**Interfaces:**
- Consumes: Task 1–8 的全部产物。
- Produces: 本仓库自举后的文档树：`需求分析/` 可从根索引到达；任务索引是导航视图；`flow.trace_level` 写入 `tools/doc_kit/config.json`。

- [ ] **Step 1: 写失败测试（文档约束）**

在 `tests/test_docs.py` 增加：

```python
class TestStandardDocModel(unittest.TestCase):
    def test_root_index_links_requirement_analysis(self):
        root = doc_common.docs_root(kitpath.KIT_ROOT, doc_common.load_config(kitpath.KIT_ROOT))
        text = doc_common.read_text(os.path.join(root, "index.md"))
        self.assertIn("需求分析/index.md", text)

    def test_repo_task_index_is_navigation(self):
        root = doc_common.docs_root(kitpath.KIT_ROOT, doc_common.load_config(kitpath.KIT_ROOT))
        text = doc_common.read_text(os.path.join(root, "任务列表", "index.md"))
        self.assertNotIn("## 任务文档模板", text)
        self.assertIn("| 编号 | 标题 | 需求 |", text)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_docs.TestStandardDocModel -v`
Expected: FAIL。

- [ ] **Step 3: 自举与迁移**

Run: `python3 install.py --target .`
Expected: 只新增 `需求分析/index.md`、`需求分析/_模板_需求卡.md`、`详细设计/测试设计/用例/_模板_模块用例.md`，已有文件不被改写；`doc-kit status` 无「被改」项。

手工把本仓库 `docs/开发文档/任务列表/index.md` 换成导航视图（保留历史任务链接为「历史」一节），在根索引补需求分析链接；把 `docs/开发文档/记忆/进度记忆.md` 的「正在执行」说明补成总账口径。README 中英补「五类文档 + 追溯链」小节；AGENTS「文档体系」加 `需求分析/` 与用例目录；概要设计与受影响模块 README 的「修改日志」补当天条目；`tools/doc_kit/config.json` 的 `flow` 加 `"trace_level": "warning"`。

- [ ] **Step 4: 运行全量验证**

Run: `python3 -m unittest discover -s tests && python3 tools/doc_kit/doc_lint.py && python3 tools/doc_kit/doc_symbols.py`
Expected: 全量通过；`doc_lint` 0 error / 0 warning；`doc_symbols.py` 无 FAIL。

- [ ] **Step 5: 版本与更新说明（需用户同意）**

征得用户同意后，改 `VERSION` 最后一位，在 `CHANGELOG.md` 写 Unreleased/新版本条目：新增需求分析、用例骨架；任务层改为导航表 + 进度记忆总账；`flow` 增追溯链检查与 `flow context`；SessionStart 注入经验指针；升级只新增文件、旧任务 md 保留为历史。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档 README.md README.en.md AGENTS.md CHANGELOG.md VERSION tools/doc_kit/config.json
git commit -m "docs: 完成标准开发文档模型迁移说明"
```

---

## Self-Review

**Spec coverage:**
- 需求分析独立文档 → Task 1。
- 用例独立文档 → Task 2。
- 任务层收敛为导航 + 总账 → Task 3、Task 4。
- 追溯链 `REQ → TASK → 设计 / TC / 审核` → Task 5。
- 编码前上下文 `flow context` → Task 6。
- SessionStart 经验注入 → Task 7。
- skills 与场景 → Task 8。
- 迁移、文档、版本 → Task 9。
- 「先提醒后强项」→ Task 5 的 `trace_level` 默认 warning、可配 error。
- 「纯重构/杂务可无 REQ」→ Task 5 只检查已填链接，空/`—` 不报。
- 「按模块一份用例」→ Task 2 的文件路径与 Task 3 的导航列。

**Type consistency:** `discover_task` 的 `kind` / `links` 在 Task 4 定义，Task 5、6 复用；`trace_level` 在 Task 5 定义并在 Task 9 写入配置；`TASK-%03d` 的编号格式在 Task 4 与 Task 8 一致。

**Proportion:** 计划只写接口、测试断言与关键值，不转写实现函数体。
