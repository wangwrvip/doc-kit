# TASK-010 模块用例与代码审核记录 实施计划

> 更新日期：2026-12-14
> 任务：[TASK-010](../index.md)
> 设计：[测试设计](../../详细设计/测试设计/README.md)
>
> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 7 个运行模块各补一份可追溯的测试用例文档与一份代码审核记录，让任务导航表的「用例 / 审核」列有真实文档可指，且文档中的自动化引用能被脚本核对。

**Architecture:** 先写一个守护测试，固定 7 个模块的文档路径、必需章节与自动化引用格式；然后逐个模块读源码与测试，先让该模块的守护用例失败，再补用例文档与审核记录并更新两个索引；最后统一收尾并跑全量门禁。本任务只写文档与守护测试，不改业务代码；审核发现的问题只记录，修复另开任务。

**Tech Stack:** Python 3.8+、标准库、`unittest`、Markdown。

**Spec:** `docs/开发文档/任务列表/index.md`（TASK-010 行）与 `docs/开发文档/详细设计/测试设计/README.md`（分层、模块索引与通过准则）。

## Global Constraints

- 只新增或修改文档与 `tests/test_traceability_docs.py`；不改 `tools/doc_kit/`、`install.py` 的行为。
- 用例文档的「自动化」列只写真实存在的测试：`tests/<file>.py[::<Class>[.<method>]]`；未自动化的写「手工」或「待补」，不得虚构通过结果。
- 审核记录只记录实际做过的检查与真实发现；不把模板示例当结论，不编造行号与问题。
- 审核发现的问题只记录，不在本任务修复；需要修复时先让用户确认，另开任务。
- 用例 / 审核文档按模板填写，不复制旧任务 doc 的正文；旧任务 doc 只作为历史链接。
- 路径、章节名从项目文档取；Python 侧不新增写死的中文路径。
- 每个任务结束跑对应守护用例、该模块测试与 `python3 tools/doc_kit/doc_lint.py`。
- 收尾跑 `python3 -m unittest discover -s tests`，必须全绿；`doc_lint` 0 error / 0 warning。
- 提交必须由用户允许；计划中的 commit 步骤执行前先征得同意。

## Review Focus

- **自动化引用失真**：用例文档写了 `tests/...::method`，但文件或方法不存在。守护测试逐条解析，归属 Task 1 的 `test_case_doc_*`。
- **审核记录空壳**：只复制模板、没有状态日志/检查方法/结论。守护测试检查章节与日期，归属 Task 1 的 `test_review_doc_*`。
- **索引漂移**：用例文档或审核记录存在，但测试设计模块索引 / 代码检查结果表没有登记。守护测试检查两个索引，归属 Task 9 的 `test_indexes`。
- **模板占位残留**：文档里仍留 `<模块名>`、`<YYYY-MM-DD>` 等占位。守护测试检查关键占位，归属 Task 1。
- **审查范围错位**：把 C/C++ 的 C1–C6 规则套到 Python；审核记录应使用 G1–G8 与项目 Python 约束。归属各模块任务的审核重点。

---

### Task 1: 追溯文档守护测试

**Files:**
- Create: `tests/test_traceability_docs.py`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Produces: `MODULES = {模块名: {"code": 代码路径, "tests": [测试文件], "abbr": TC 前缀}}`，覆盖
  `doc_common`、`doc_lint`、`doc_flow`、`doc_hooks`、`doc_symbols`、`messages`、`install`。
- Produces: 用例路径 `详细设计/测试设计/用例/<模块>.md`；审核路径
  `代码检查/src/<代码路径>.md`（`install` 为 `代码检查/src/install.py.md`）。
- Produces: 每个模块一个 `test_case_doc_<模块>` 与一个 `test_review_doc_<模块>`，以及
  `test_indexes`、`test_no_template_placeholders`。

- [ ] **Step 1: 写守护测试**

```python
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

MODULES = {
    "doc_common": {"code": "tools/doc_kit/doc_common.py", "tests": ["tests/test_common.py"], "abbr": "common"},
    "doc_lint": {"code": "tools/doc_kit/doc_lint.py", "tests": ["tests/test_lint.py", "tests/test_lint_en.py"], "abbr": "lint"},
    "doc_flow": {"code": "tools/doc_kit/doc_flow.py", "tests": ["tests/test_flow.py"], "abbr": "flow"},
    "doc_hooks": {"code": "tools/doc_kit/doc_hooks.py", "tests": ["tests/test_hooks.py"], "abbr": "hooks"},
    "doc_symbols": {"code": "tools/doc_kit/doc_symbols.py", "tests": ["tests/test_symbols.py"], "abbr": "symbols"},
    "messages": {"code": "tools/doc_kit/messages.py", "tests": ["tests/test_messages.py", "tests/test_i18n.py"], "abbr": "msg"},
    "install": {"code": "install.py", "tests": ["tests/test_install.py", "tests/test_bootstrap.py"], "abbr": "install"},
}

CASE_HEADER = "| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |"
REVIEW_SECTIONS = ("## 检查范围", "## 检查方法", "## 当前结论",
                   "## 修复轮复检", "## 已核实可接受")
TEST_REF = re.compile(r"`?(tests/[A-Za-z0-9_./-]+\.py)(?:::([A-Za-z0-9_]+)(?:\.([A-Za-z0-9_]+))?)?`?")


def read(rel):
    with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as fh:
        return fh.read()


class TestTraceabilityDocs(unittest.TestCase):
    def case_rel(self, module):
        return "docs/开发文档/详细设计/测试设计/用例/%s.md" % module

    def review_rel(self, module):
        return "docs/开发文档/代码检查/src/%s.md" % MODULES[module]["code"]

    def test_case_doc_%s(self):
        raise NotImplementedError

    def test_review_doc_%s(self):
        raise NotImplementedError

    def test_indexes(self):
        design = read("docs/开发文档/详细设计/测试设计/README.md")
        check = read("docs/开发文档/代码检查/index.md")
        nav = read("docs/开发文档/任务列表/index.md")
        for module in MODULES:
            self.assertIn("用例/%s.md" % module, design, module)
            self.assertIn("src/%s.md" % MODULES[module]["code"], check, module)
        self.assertIn("plans/TASK-010.md", nav)

    def test_no_template_placeholders(self):
        for module in MODULES:
            for rel in (self.case_rel(module), self.review_rel(module)):
                text = read(rel)
                for token in ("<模块名>", "<YYYY-MM-DD>", "<前缀>", "<序号>"):
                    self.assertNotIn(token, text, rel)
```

把 `test_case_doc_%s` / `test_review_doc_%s` 展开成 7 个具体方法：

```python
    def test_case_doc_doc_common(self):
        text = read(self.case_rel("doc_common"))
        self.assertIn(CASE_HEADER, text)
        rows = [line for line in text.splitlines()
                if line.startswith("| TC-common-")]
        self.assertGreaterEqual(len(rows), 8, "doc_common 用例不足 8 条")
        for row in rows:
            self.check_automation(row)

    def check_automation(self, row):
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
```

`test_review_doc_*` 逐模块实现为：

```python
    def test_review_doc_doc_common(self):
        text = read(self.review_rel("doc_common"))
        for section in REVIEW_SECTIONS:
            self.assertIn(section, text)
        self.assertRegex(text, r"\|\s*2026-\d{2}-\d{2}\s*\|")
        self.assertIn("检查方法", text)
```

其余 6 个模块的 `test_case_doc_*` / `test_review_doc_*` 按同样形状复制，只替换模块名与
TC 前缀。

- [ ] **Step 2: 运行守护测试确认失败**

Run: `python3 -m unittest tests.test_traceability_docs -v`
Expected: FAIL（`FileNotFoundError` 或 `NotImplementedError`）。

- [ ] **Step 3: 提交（需用户同意）**

```bash
git add tests/test_traceability_docs.py
git commit -m "test: 增加 TASK-010 追溯文档守护"
```

---

### Task 2: doc_common

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/doc_common.md`
- Create: `docs/开发文档/代码检查/src/tools/doc_kit/doc_common.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`（`doc_common` 行的用例文档列）
- Modify: `docs/开发文档/代码检查/index.md`（结果表新增一行）
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的 `MODULES`、`CASE_HEADER`、`REVIEW_SECTIONS`。
- Produces: TC 前缀 `TC-common-`；审核文档标题 `tools/doc_kit/doc_common.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_common tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_common -v`
Expected: FAIL（文件不存在）。

- [ ] **Step 2: 写用例文档**

从 `详细设计/测试设计/用例/_模板_模块用例.md` 复制骨架，写 10~15 条 TC：
配置默认值与合并、类型校验、路径归一化与 `rel_posix`、排除项与模板前缀、`read_text` 的
BOM/CRLF/坏字节、`iter_md_files` 排序与剪枝、骨架清单唯一性、语言剖面冻结、Python 3.8
解析。每条「自动化」指向 `tests/test_common.py` 里的真实类/方法；没有自动化的行为写
「待补」。

- [ ] **Step 3: 写代码审核记录**

从 `代码检查/src/_模板_代码检查.md` 复制骨架，按 `代码检查/index.md` 的 G1–G8 与项目
Python 约束审查：配置校验是否覆盖所有非法类型、路径是否可能写穿、`read_text` 是否吞错、
剖面键是否中英对称、是否有写死中文路径。记录真实发现与文件:行号；不修复。

- [ ] **Step 4: 更新两个索引**

测试设计模块索引的 `doc_common` 行改为 `[用例/doc_common.md](用例/doc_common.md)`；
代码检查结果表新增一行，文档列指向 `src/tools/doc_kit/doc_common.py.md`。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_common tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_common tests.test_common -v`
Expected: PASS。
Run: `python3 tools/doc_kit/doc_lint.py`
Expected: 0 error / 0 warning。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/doc_common.md docs/开发文档/代码检查/src/tools/doc_kit/doc_common.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 doc_common 用例与代码审核记录"
```

---

### Task 3: doc_lint

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/doc_lint.md`
- Create: `docs/开发文档/代码检查/src/tools/doc_kit/doc_lint.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`
- Modify: `docs/开发文档/代码检查/index.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的守护测试。
- Produces: TC 前缀 `TC-lint-`；审核文档标题 `tools/doc_kit/doc_lint.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_lint tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_lint -v`
Expected: FAIL。

- [ ] **Step 2: 写用例文档**

覆盖 20 条规则的框架行为、S01–S03、I01/I02、L01/L02、M01–M09、C01/C02、T01、代码块与
行内代码剥离、基线抑制、`--staged`、退出码与 JSON。自动化引用 `tests/test_lint.py` 与
`tests/test_lint_en.py` 的真实用例；英文规则作为独立 TC 组。

- [ ] **Step 3: 写代码审核记录**

审查规则函数的确定性、正则边界、代码块剥离是否保持行号、索引可达性、I02 行宽（含
`TASK-` 数据行豁免）、基线读写、CLI 错误处理。记录真实发现；不修复。

- [ ] **Step 4: 更新两个索引**

模块索引 `doc_lint` 行与代码检查结果表各补一行。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_lint tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_lint tests.test_lint tests.test_lint_en -v`
Expected: PASS；`doc_lint` 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/doc_lint.md docs/开发文档/代码检查/src/tools/doc_kit/doc_lint.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 doc_lint 用例与代码审核记录"
```

---

### Task 4: doc_flow

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/doc_flow.md`
- Create: `docs/开发文档/代码检查/src/tools/doc_kit/doc_flow.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`
- Modify: `docs/开发文档/代码检查/index.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的守护测试。
- Produces: TC 前缀 `TC-flow-`；审核文档标题 `tools/doc_kit/doc_flow.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_flow tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_flow -v`
Expected: FAIL。

- [ ] **Step 2: 写用例文档**

覆盖 `start`（登记表 / 旧文档回落 / 英文路径 / 未知编号 / 关联路径写入）、`check`
（必需标题、索引、模块日志、用例记录、strict、JSON）、`close`（编号接续、关联路径、
失败不写）、`context`（模块匹配、无匹配、JSON）、追溯链 warning/error、占位行、围栏代码
块、锚点、非 git 降级。自动化引用 `tests/test_flow.py`。

- [ ] **Step 3: 写代码审核记录**

审查登记表解析（表头、代码块、锚点、重复编号）、路径归一化与 `../` 语义、状态文件原子
写、`trace_level` 级别、`context` 的项目根解析、非 git 降级。记录真实发现；不修复。

- [ ] **Step 4: 更新两个索引**

模块索引 `doc_flow` 行与代码检查结果表各补一行。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_flow tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_flow tests.test_flow -v`
Expected: PASS；`doc_lint` 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/doc_flow.md docs/开发文档/代码检查/src/tools/doc_kit/doc_flow.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 doc_flow 用例与代码审核记录"
```

---

### Task 5: doc_hooks

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/doc_hooks.md`
- Create: `docs/开发文档/代码检查/src/tools/doc_kit/doc_hooks.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`
- Modify: `docs/开发文档/代码检查/index.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的守护测试。
- Produces: TC 前缀 `TC-hooks-`；审核文档标题 `tools/doc_kit/doc_hooks.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_hooks tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_hooks -v`
Expected: FAIL。

- [ ] **Step 2: 写用例文档**

覆盖 fail-open（坏 stdin、内部异常、坏配置）、项目根解析、轮次状态、selftest、session-start
注入与 20 行 / 1200 字符上限、经验指针、pre-compact、Stop 守卫、临时任务、钩子关闭。
自动化引用 `tests/test_hooks.py`。

- [ ] **Step 3: 写代码审核记录**

审查所有入口的 fail-open、stdin 读取上限、路径逃逸、状态文件清理、session-start 截断、
Stop 守卫只拦一次、经验匹配的确定性。记录真实发现；不修复。

- [ ] **Step 4: 更新两个索引**

模块索引 `doc_hooks` 行与代码检查结果表各补一行。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_hooks tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_hooks tests.test_hooks -v`
Expected: PASS；`doc_lint` 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/doc_hooks.md docs/开发文档/代码检查/src/tools/doc_kit/doc_hooks.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 doc_hooks 用例与代码审核记录"
```

---

### Task 6: doc_symbols

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/doc_symbols.md`
- Create: `docs/开发文档/代码检查/src/tools/doc_kit/doc_symbols.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`
- Modify: `docs/开发文档/代码检查/index.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的守护测试。
- Produces: TC 前缀 `TC-symbols-`；审核文档标题 `tools/doc_kit/doc_symbols.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_symbols tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_symbols -v`
Expected: FAIL。

- [ ] **Step 2: 写用例文档**

覆盖规则表校验、简单类型 / 字段类型、正则元字符、变量边界、源文件缺失、GBK 源、空字段、
CLI 退出码与 JSON、消息中英。自动化引用 `tests/test_symbols.py`。

- [ ] **Step 3: 写代码审核记录**

审查规则表错误处理、源码解码、正则边界、失败消息的可定位性、CLI 与库职责分离。记录
真实发现；不修复。

- [ ] **Step 4: 更新两个索引**

模块索引 `doc_symbols` 行与代码检查结果表各补一行。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_doc_symbols tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_doc_symbols tests.test_symbols -v`
Expected: PASS；`doc_lint` 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/doc_symbols.md docs/开发文档/代码检查/src/tools/doc_kit/doc_symbols.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 doc_symbols 用例与代码审核记录"
```

---

### Task 7: messages

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/messages.md`
- Create: `docs/开发文档/代码检查/src/tools/doc_kit/messages.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`
- Modify: `docs/开发文档/代码检查/index.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的守护测试。
- Produces: TC 前缀 `TC-msg-`；审核文档标题 `tools/doc_kit/messages.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_messages tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_messages -v`
Expected: FAIL。

- [ ] **Step 2: 写用例文档**

覆盖每个键中英齐全、占位符渲染、未知语言回落、未知键抛错、语言常量一致、英文无 CJK、
资产树对齐、运行时 CJK 白名单。自动化引用 `tests/test_messages.py` 与 `tests/test_i18n.py`。

- [ ] **Step 3: 写代码审核记录**

审查消息目录的键覆盖、格式化失败风险、英文文案是否含 CJK、占位符与调用点是否匹配。
记录真实发现；不修复。

- [ ] **Step 4: 更新两个索引**

模块索引 `messages` 行与代码检查结果表各补一行。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_messages tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_messages tests.test_messages tests.test_i18n -v`
Expected: PASS；`doc_lint` 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/messages.md docs/开发文档/代码检查/src/tools/doc_kit/messages.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 messages 用例与代码审核记录"
```

---

### Task 8: install

**Files:**
- Create: `docs/开发文档/详细设计/测试设计/用例/install.md`
- Create: `docs/开发文档/代码检查/src/install.py.md`
- Modify: `docs/开发文档/详细设计/测试设计/README.md`
- Modify: `docs/开发文档/代码检查/index.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 1 的守护测试。
- Produces: TC 前缀 `TC-install-`；审核文档标题 `install.py 模块代码检查`。

- [ ] **Step 1: 运行该模块守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_install tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_install -v`
Expected: FAIL。

- [ ] **Step 2: 写用例文档**

覆盖受管块、AGENTS/CLAUDE 升级、gitignore、预设合并、模板渲染、settings 解析与钩子合并、
安全目标路径、清单与升级、卸载、自举、1.1.0→1.1.1 根索引补链。自动化引用
`tests/test_install.py` 与 `tests/test_bootstrap.py`。

- [ ] **Step 3: 写代码审核记录**

审查 `_safe_target_path`、原子写、受管块成对性、项目内容保留、清单哈希、钩子命令探测、
升级迁移的幂等与只增不改。记录真实发现；不修复。

- [ ] **Step 4: 更新两个索引**

模块索引 `install` 行与代码检查结果表各补一行。

- [ ] **Step 5: 运行验证**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_case_doc_install tests.test_traceability_docs.TestTraceabilityDocs.test_review_doc_install tests.test_install tests.test_bootstrap -v`
Expected: PASS；`doc_lint` 0/0。

- [ ] **Step 6: 提交（需用户同意）**

```bash
git add docs/开发文档/详细设计/测试设计/用例/install.md docs/开发文档/代码检查/src/install.py.md docs/开发文档/详细设计/测试设计/README.md docs/开发文档/代码检查/index.md
git commit -m "docs: 补 install 用例与代码审核记录"
```

---

### Task 9: 索引、状态与收尾

**Files:**
- Modify: `docs/开发文档/任务列表/index.md`（TASK-010 的「文档」列）
- Modify: `docs/开发文档/详细设计/测试设计/README.md`（模块索引状态）
- Modify: `docs/开发文档/代码检查/index.md`（结果表收口）
- Modify: `docs/开发文档/记忆/进度记忆.md`
- Test: `tests/test_traceability_docs.py`

**Interfaces:**
- Consumes: Task 2–8 的全部文档与索引行。
- Produces: TASK-010 导航行指向本计划；测试设计模块索引全部指向 `用例/<module>.md`；代码检查结果表 7 行齐全。

- [ ] **Step 1: 运行索引守护用例确认失败**

Run: `python3 -m unittest tests.test_traceability_docs.TestTraceabilityDocs.test_indexes -v`
Expected: FAIL（TASK-010 的文档列仍为 `—`，或索引未收口）。

- [ ] **Step 2: 更新 TASK-010 导航行**

把「文档」列改为 `[计划](plans/TASK-010.md)`；状态保持 `进行中`。同步 `记忆/进度记忆.md`
的「正在执行」为 TASK-010 指针（关联字段写本计划与测试设计）。

- [ ] **Step 3: 收口两个索引**

测试设计模块索引的 7 行「用例文档」列全部改为对应 `用例/<module>.md`；代码检查结果表
7 行齐全，状态写「已完成」或「有条件通过」并附一句话结论。

- [ ] **Step 4: 全量验证**

Run: `python3 -m unittest discover -s tests`
Expected: 全绿（允许平台条件跳过）。
Run: `python3 -m unittest tests.test_traceability_docs -v`
Expected: PASS。
Run: `python3 tools/doc_kit/doc_lint.py && python3 tools/doc_kit/doc_symbols.py`
Expected: 0 error / 0 warning；符号无 FAIL。

- [ ] **Step 5: 更新进度记忆并提交（需用户同意）**

在「已执行」顶部写一条 TASK-010 记录：7 个模块、14 份文档、审核发现数量与门禁结果；
把「正在执行」清为「（无）」。

```bash
git add docs/开发文档 tests/test_traceability_docs.py
git commit -m "docs: 完成 TASK-010 模块用例与代码审核记录"
```

---

## Self-Review

**Coverage:** 7 个模块各有一份用例文档与一份审核记录，由 Task 2–8 覆盖；守护测试由 Task 1
建立；索引与任务行由 Task 9 收口。

**Type consistency:** 模块名、代码路径、TC 前缀在 Task 1 的 `MODULES` 中一次定义，后续任务
引用同一份映射；审核路径统一为 `代码检查/src/<代码路径>.md`。

**Proportion:** 计划只写文件路径、章节、测试映射与验证命令，不预写用例正文或审核结论。
