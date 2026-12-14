# TASK-012 大规模任务索引分片与查询 实施计划

> 更新日期：2026-12-14
> 任务：[TASK-012](../index.md)
> 设计：[doc_flow](../../详细设计/doc_flow/README.md)
>
> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to
> implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 让任务索引在几百到几千个任务时仍然可用：`任务列表/index.md` 只保留活跃任务，已完成任务分片到 `任务列表/归档/*.md`；`flow` 能跨分片发现任务，并提供只读查询命令，模型不再整篇读索引。

**Architecture:** 纯 Markdown 分片，不引入第二套 JSON 事实源。主索引 + `归档/*.md` 使用同一张 9 列表格；`flow` 逐片解析，主索引优先，同一文件内重复编号才告警。新增 `flow task next-id/show/list/search` 查询命令，skill 用查询代替整篇读取。

**Spec:** 本文档；行为以 `详细设计/doc_flow/README.md` 与 `AGENTS.md` 的项目约定为准。

## Global Constraints

- Python 3.8+、标准库；不改 `doc_lint` 的规则语义。
- 路径与表头从语言剖面取；中文 `任务列表/归档`，英文 `tasks/archive`。
- 兼容现有单索引项目：没有归档目录时行为不变。
- 主索引与归档里同一 TASK 编号以主索引为准；同一文件内重复编号才记录 `duplicates`。
- 查询命令只读，不修改任何文件。
- 提交需用户允许；本次先实现，是否升版本/发版由用户决定。

## Review Focus

- 主索引与归档同时存在同一 TASK 时，不能误报重复。
- 归档目录不存在、为空、文件损坏时，不能影响主索引。
- `flow task show/list/search` 输出要稳定、可脚本解析，且不把全部任务塞进 stdout。
- 旧项目升级后没有归档目录，行为必须与 1.1.3 完全一致。

---

### Task 1: 语言剖面与分片发现

**Files:**
- Modify: `tools/doc_kit/doc_common.py`（两个剖面新增 `task_archive_dir`）
- Modify: `tools/doc_kit/doc_flow.py`（`_task_from_registry` 扫描主索引 + 归档）
- Test: `tests/test_flow.py`

**Interfaces:**
- Produces: `prof["task_archive_dir"]`：中文 `任务列表/归档`，英文 `tasks/archive`。
- Produces: `_task_shards(root, config)` 返回 `[(rel, path), ...]`：主索引在前，归档 `*.md` 按文件名排序在后。
- Produces: `discover_task` 跨分片找任务；主索引优先。

- [ ] **Step 1: 写失败测试**

```python
ARCHIVE_INDEX = """# 任务归档

更新日期：2026-12-14

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 归档任务 | — | — | — | — | m | 已完成 | — |
"""

class TestShardedRegistry(FlowCase):
    def test_discovers_task_in_archive(self):
        self.make(files={"任务列表/index.md": "# 任务列表\n",
                         "任务列表/归档/2026.md": ARCHIVE_INDEX})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["kind"], task["name"]), ("registry", "归档任务"))

    def test_main_index_wins_over_archive_copy(self):
        self.make(files={"任务列表/index.md": REGISTRY,
                         "任务列表/归档/2026.md": ARCHIVE_INDEX})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual(task["name"], "登录验证码")     # 主索引优先
        self.assertEqual(task["duplicates"], [])
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_flow.TestShardedRegistry -v`
Expected: FAIL（找不到归档任务）。

- [ ] **Step 3: 实现分片发现**

在 `_ZH_PROFILE` / `_EN_PROFILE` 增加 `task_archive_dir`。新增 `_task_shards()`：
主索引 + `归档/*.md`（`os.listdir` 失败时只返回主索引）。`_task_from_registry` 逐片解析；
主索引里已出现的编号，归档副本直接跳过；同一文件内重复才加入 `duplicates`。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_flow -v`
Expected: PASS。

- [ ] **Step 5: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_common.py tools/doc_kit/doc_flow.py tests/test_flow.py
git commit -m "feat(flow): 任务索引支持归档分片"
```

---

### Task 2: `flow task` 查询命令

**Files:**
- Modify: `tools/doc_kit/doc_flow.py`（`cmd_task`、`build_parser`、`main`）
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_flow.py`

**Interfaces:**
- Produces: `flow task next-id`：输出下一个 TASK 编号（纯数字）。
- Produces: `flow task show TASK-001`：输出该行的编号、标题、需求、设计、用例、审核、模块、状态、文档。
- Produces: `flow task list [--status S] [--module M] [--limit N]`：输出匹配的编号与标题。
- Produces: `flow task search <关键词>`：标题 / 关联路径包含关键词的编号与标题。

- [ ] **Step 1: 写失败测试**

```python
class TestTaskCommands(FlowCase):
    def test_next_id(self):
        self.make(files={"任务列表/index.md": REGISTRY,
                         "任务列表/归档/2026.md": ARCHIVE_INDEX})
        code, out, _ = self.run_flow("task", "next-id")
        self.assertEqual((code, out.strip()), (0, "2"))

    def test_show_archive_task(self):
        self.make(files={"任务列表/index.md": "# 任务列表\n",
                         "任务列表/归档/2026.md": ARCHIVE_INDEX})
        code, out, _ = self.run_flow("task", "show", "TASK-001")
        self.assertEqual(code, 0)
        self.assertIn("归档任务", out)

    def test_search(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        code, out, _ = self.run_flow("task", "search", "登录")
        self.assertEqual(code, 0)
        self.assertIn("TASK-001", out)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python3 -m unittest tests.test_flow.TestTaskCommands -v`
Expected: FAIL（argparse 不认识 `task`）。

- [ ] **Step 3: 实现 `task` 子命令**

`cmd_task` 复用 `_task_shards` 与 `_task_from_registry` 的解析逻辑；`show` 找不到时
退出码 2。输出格式固定、每行一条，便于 `rg` / 脚本消费。消息键中英齐全。

- [ ] **Step 4: 运行测试确认通过**

Run: `python3 -m unittest tests.test_flow -v`
Expected: PASS。

- [ ] **Step 5: 提交（需用户同意）**

```bash
git add tools/doc_kit/doc_flow.py tools/doc_kit/messages.py tests/test_flow.py
git commit -m "feat(flow): 新增 task 查询子命令"
```

---

### Task 3: skill 与文档

**Files:**
- Modify: `kit/skills/zh/doc-kit-task/SKILL.md`、`doc-kit-resume/SKILL.md` 与英文对应
- Modify: `.claude/skills/` 对应副本（逐字节一致）
- Modify: `kit/docs/zh/任务列表/index.md`、英文 `tasks/index.md`（归档说明）
- Modify: `docs/开发文档/任务列表/index.md`（归档说明）
- Modify: `docs/开发文档/详细设计/doc_flow/README.md`、`资料/doc-kit使用速查.md`

- [ ] **Step 1: 更新 skill**

`doc-kit-task` 用 `flow task next-id` 取编号；`doc-kit-resume` 用 `flow task show TASK-xxx`
取单条，不再整篇读索引。保留现有触发词与边界句式。

- [ ] **Step 2: 更新骨架与文档**

任务索引说明补：主表只放活跃 / 最近任务；已完成任务移到 `归档/<年份>.md`；查询用
`flow task show/list/search`。doc_flow 设计补分片与查询命令；速查补一条。

- [ ] **Step 3: 运行验证**

Run: `python3 -m unittest tests.test_skills tests.test_scenarios -v`
Run: `python3 tools/doc_kit/doc_lint.py`
Expected: PASS；0/0。

- [ ] **Step 4: 提交（需用户同意）**

```bash
git add kit/skills .claude/skills kit/docs docs/开发文档
git commit -m "docs: 任务索引分片与查询说明"
```

---

### Task 4: 收尾与回归

- [ ] **Step 1: 全量验证**

Run: `python3 -m unittest discover -s tests`
Run: `python3 tools/doc_kit/doc_lint.py && python3 tools/doc_kit/doc_symbols.py`
Expected: 全绿；0/0；无 FAIL。

- [ ] **Step 2: 更新进度记忆与任务状态**

TASK-012 标为「已完成」；进度记忆写一条，附验证结果。

- [ ] **Step 3: 提交（需用户同意）**

```bash
git add docs/开发文档
git commit -m "docs: 完成 TASK-012 大规模任务索引分片"
```

---

## Self-Review

**Coverage:** 分片发现（Task 1）、查询命令（Task 2）、skill 与文档（Task 3）、收尾（Task 4）。
**Type consistency:** `task_archive_dir` 在剖面中定义一次；`discover_task` 返回形状不变，
新增 `duplicates` 跨分片语义。
**Proportion:** 计划只写接口、测试断言与关键行为，不预写实现函数体。
