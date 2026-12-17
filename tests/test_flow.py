"""`doc-kit flow` 的行为测试：start / check / close 与产物映射。"""
import contextlib
import datetime
import io
import json
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import doc_common  # noqa: E402
import doc_flow  # noqa: E402
import doc_lint  # noqa: E402

TASK = """# 任务 1：示例

## 任务描述

示例。

## 任务环境

- 运行环境：Python

## 执行方案

略。

## 任务拆解

| 子任务 | 内容 |
| --- | --- |
| 1.1 | 略 |

## 完成定义（DoD）

- 通过。

## 测试方案

- `python3 -m unittest`
"""

PROGRESS = """# 进度记忆

## 正在执行

（无）

## 计划执行

（无）

## 已执行

"""

INDEX = """# 任务列表

## 任务导航

- [1.示例任务.md](tasks/1.示例任务.md)
"""


class FlowCase(unittest.TestCase):
    def make(self, config=None, files=None, language="zh"):
        default = {
            "记忆/进度记忆.md": PROGRESS,
            "任务列表/index.md": INDEX,
            "任务列表/tasks/1.示例任务.md": TASK,
        }
        default.update(files or {})
        cfg = {"language": language}
        cfg.update(config or {})
        self.root = kitpath.make_project(default, cfg, git=True)
        self.addCleanup(__import__("shutil").rmtree, self.root, True)
        kitpath.git("add", "-A", cwd=self.root)
        kitpath.git("commit", "-qm", "init", cwd=self.root)
        return self.root

    def run_flow(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = doc_flow.main(list(args) + ["--target", self.root])
        return code, out.getvalue(), err.getvalue()

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def read(self, *parts):
        with open(self.path(*parts), encoding="utf-8") as fh:
            return fh.read()

    def write(self, rel, text):
        path = self.path(*rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)


class TestStart(FlowCase):
    def test_start_writes_state_and_in_progress(self):
        self.make()
        code, out, err = self.run_flow("start", "--task", "1")
        self.assertEqual(code, 0, err)
        state = json.loads(self.read(".doc-kit/flow.json"))
        self.assertEqual((state["task"], state["task_doc"]),
                         (1, "任务列表/tasks/1.示例任务.md"))
        self.assertTrue(state["base_ref"])
        progress = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertIn("当前任务：任务 1", progress)
        self.assertIn("1.示例任务.md", progress)
        self.assertIn("已开始任务 1", out)
        self.assertNotIn("关联：", progress)      # legacy 任务不写关联行

    def test_start_rejects_unknown_task(self):
        self.make()
        code, _, err = self.run_flow("start", "--task", "9")
        self.assertEqual(code, 2)
        self.assertIn("找不到编号为 9", err)

    def test_english_paths(self):
        self.make(language="en", files={
            "memory/progress.md": "# Progress\n\n## In progress\n\n(none)\n\n## Planned\n\n(none)\n\n## Completed\n\n",
            "tasks/index.md": "# Tasks\n\n## Task navigation\n\n- [1.demo-task.md](list/1.demo-task.md)\n",
            "tasks/list/1.demo-task.md": (
                "# Task 1: demo\n\n## Description\n\nx\n\n## Environment\n\nx\n\n"
                "## Plan\n\nx\n\n## Breakdown\n\nx\n\n## Definition of done\n\nx\n"),
        })
        code, _, err = self.run_flow("start", "--task", "1")
        self.assertEqual(code, 0, err)
        progress = self.read("docs", "memory", "progress.md")
        self.assertIn("Current task: Task 1", progress)


class TestCheck(FlowCase):
    def test_passes_on_complete_task(self):
        self.make()
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertIn("检查通过", out)

    def test_missing_index_link_fails(self):
        self.make(files={"任务列表/index.md": "# 任务列表\n\n## 任务导航\n\n- 空\n"})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("task-index", out)

    def test_missing_required_heading_fails(self):
        self.make(files={"任务列表/tasks/1.示例任务.md": "# 任务 1：示例\n\n## 任务描述\n"})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("task-headings", out)

    def test_in_progress_cleared_fails(self):
        self.make()
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.write("docs/开发文档/记忆/进度记忆.md", PROGRESS)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("progress-in-progress", out)

    def test_module_design_and_change_log(self):
        self.make(config={"flow": {"modules": [
            {"name": "计算", "paths": ["src/calc/**"], "design": "详细设计/计算/README.md"}]}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.write("src/calc/add.py", "def add(a, b):\n    return a + b\n")
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("module-design:计算", out)

        today = time.strftime("%Y-%m-%d")
        self.write("docs/开发文档/详细设计/计算/README.md",
                   "# 计算 模块详细设计\n\n## 修改日志\n\n| 日期 | 版本 | 说明 |\n"
                   "| --- | --- | --- |\n| %s | 0.1 | 新增 |\n" % today)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertNotIn("module-design:计算", out)

    def test_case_log_required_after_test_change(self):
        self.make()
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.write("tests/test_add.py", "def test_add():\n    assert True\n")
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("case-log", out)

        today = time.strftime("%Y-%m-%d")
        self.write("docs/开发文档/测试记录/用例执行记录.md",
                   "# 用例执行记录\n\n| 用例编号 | 用例说明 | 执行日期 | 结论 | 备注 |\n"
                   "| --- | --- | --- | --- | --- |\n| TC-1 | 加法 | %s | 通过 | |\n" % today)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)

    def test_strict_turns_warnings_into_errors(self):
        self.make()
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, _, _ = self.run_flow("check", "--strict")
        self.assertEqual(code, 1)               # 没有模块映射 / 测试报告：提醒升级为错误

    def test_json_output(self):
        self.make()
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertTrue(any(item["id"] == "task-index" for item in data))


REGISTRY = """# 任务列表

## 任务导航

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 登录验证码 | [REQ-001](../需求分析/REQ-001-登录验证码.md) | [设计](../详细设计/auth/README.md) | — | — | auth | 进行中 | — |
"""

FENCED_INDEX = """# 任务列表

```markdown
| 编号 | 标题 |
| --- | --- |
| TASK-099 | 示例任务 |
```

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 真实任务 | — | — | — | — | m | 进行中 | — |
"""

DUPLICATE_REGISTRY = """# 任务列表

## 任务导航

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 第一个任务 | — | — | — | — | m | 进行中 | — |
| TASK-001 | 第二个任务 | — | — | — | — | m | 进行中 | — |
"""

HISTORY_INDEX = """# 任务列表

## 任务导航

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 当前任务 | — | — | — | — | m | 进行中 | — |

## 历史原文（旧格式，只读）

| 编号 | 标题 | 原文 |
| --- | --- | --- |
| TASK-001 | 旧任务 | tasks/1.旧任务.md |
"""

SIMPLE_INDEX = """# 任务列表

## 任务导航

| 编号 | 标题 |
| --- | --- |
| TASK-001 | 简单任务 |
"""

DUPLICATE_REGISTRY_EN = """# Tasks

## Task navigation

| ID | Title | Requirement | Design | Test case | Review | Module | Status | Document |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | first | — | — | — | — | m | in progress | — |
| TASK-002 | second | — | — | — | — | m | in progress | — |
| TASK-001 | first duplicate | — | — | — | — | m | in progress | — |
| TASK-002 | second duplicate | — | — | — | — | m | in progress | — |
"""

ARCHIVE_INDEX = """# 任务归档

更新日期：2026-12-14

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 归档任务 | — | — | — | — | m | 已完成 | — |
"""

OLD_INDEX = """# 任务列表

| 属性 | 值 |
| --- | --- |
| 当前版本 | 1.0.0 |
| 更新日期 | 2026-01-01 |

## 任务导航

### 按实施顺序

| 序号 | 任务 | 状态 | 文档 |
| --- | --- | --- | --- |
| 1 | 旧任务一 | 已完成 | [1.旧任务一.md](tasks/1.旧任务一.md) |
| 2 | 旧任务二 | 进行中 | [2.旧任务二.md](tasks/2.旧任务二.md) |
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
        self.assertEqual(task["name"], "登录验证码")
        self.assertEqual(task["duplicates"], [])


class TestTaskCommands(FlowCase):
    def test_next_id_across_shards(self):
        archive = ARCHIVE_INDEX.replace("TASK-001", "TASK-003").replace(
            "归档任务", "归档任务三")
        self.make(files={"任务列表/index.md": REGISTRY,
                         "任务列表/归档/2026.md": archive})
        code, out, _ = self.run_flow("task", "next-id")
        self.assertEqual((code, out.strip()), (0, "4"))

    def test_show_archive_task(self):
        self.make(files={"任务列表/index.md": "# 任务列表\n",
                         "任务列表/归档/2026.md": ARCHIVE_INDEX})
        code, out, _ = self.run_flow("task", "show", "TASK-001")
        self.assertEqual(code, 0, out)
        self.assertIn("归档任务", out)
        self.assertIn("位置：任务列表/归档/2026.md:7", out)
        self.assertIn("原行：| TASK-001 | 归档任务 |", out)

    def test_show_main_task_reports_location_and_raw_row(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        code, out, _ = self.run_flow("task", "show", "TASK-001")
        self.assertEqual(code, 0, out)
        self.assertIn("位置：任务列表/index.md:7", out)
        self.assertIn("原行：| TASK-001 | 登录验证码 |", out)

    def test_list_filters_status(self):
        archive = ARCHIVE_INDEX.replace("TASK-001", "TASK-003").replace(
            "归档任务", "归档任务三")
        self.make(files={"任务列表/index.md": REGISTRY,
                         "任务列表/归档/2026.md": archive})
        code, out, _ = self.run_flow("task", "list", "--status", "已完成")
        self.assertEqual(code, 0, out)
        self.assertIn("TASK-003", out)
        self.assertNotIn("TASK-001", out)

    def test_search_by_title(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        code, out, _ = self.run_flow("task", "search", "登录")
        self.assertEqual(code, 0, out)
        self.assertIn("TASK-001", out)

    def test_show_unknown_task_exits_2(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        code, _out, err = self.run_flow("task", "show", "TASK-099")
        self.assertEqual(code, 2)
        self.assertIn("TASK-099", err)

    def test_no_match_message(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        code, out, _ = self.run_flow("task", "list", "--status", "不存在")
        self.assertEqual(code, 0)
        self.assertIn("没有匹配", out)


LEGACY_VIEWS_INDEX = """# 任务列表

## 命名与证据目录

- 人工说明必须保留。

## 任务导航

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 档位 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 主任务 | — | — | — | — | m | 已完成 | full | — |

### 按实施顺序

| 编号 | 标题 | 状态 | 文档 |
| --- | --- | --- | --- |
| TASK-001 | 主任务 | 已完成 | — |
| TASK-099 | 已归档残留 | 已完成 | — |

### 按模块

| 模块 | 编号 | 标题 | 状态 |
| --- | --- | --- | --- |
| m | TASK-001 | 主任务 | 已完成 |

### 按阶段

| 阶段 | 编号 | 标题 | 状态 |
| --- | --- | --- | --- |
| 已归档 | TASK-099 | 已归档残留 | 已完成 |

## 人工备注

- 也必须保留。
"""

LEGACY_VIEWS_INDEX_EN = """# Tasks

## Task navigation

| ID | Title | Requirement | Design | Test case | Review | Module | Status | Tier | Document |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | main task | — | — | — | — | m | Completed | full | — |

### By implementation order

| ID | Title | Status | Document |
| --- | --- | --- | --- |
| TASK-001 | main task | Completed | — |

### By module

| Module | ID | Title | Status |
| --- | --- | --- | --- |
| m | TASK-001 | main task | Completed |

### By phase

| Phase | ID | Title | Status |
| --- | --- | --- | --- |
| done | TASK-001 | main task | Completed |
"""


class TestTaskCompact(FlowCase):
    def test_dry_run_does_not_write(self):
        self.make(files={"任务列表/index.md": LEGACY_VIEWS_INDEX})
        code, out, _ = self.run_flow("task", "compact")
        self.assertEqual(code, 0, out)
        self.assertIn("--apply", out)
        self.assertEqual(self.read("docs", "开发文档", "任务列表", "index.md"),
                         LEGACY_VIEWS_INDEX)

    def test_apply_removes_only_legacy_views_and_is_idempotent(self):
        self.make(files={"任务列表/index.md": LEGACY_VIEWS_INDEX})
        code, out, _ = self.run_flow("task", "compact", "--apply")
        self.assertEqual(code, 0, out)
        text = self.read("docs", "开发文档", "任务列表", "index.md")
        for needle in ("### 按实施顺序", "### 按模块", "### 按阶段",
                       "已归档残留", "TASK-099"):
            self.assertNotIn(needle, text)
        for needle in ("## 命名与证据目录", "人工说明必须保留",
                       "| TASK-001 | 主任务 |", "## 人工备注", "也必须保留"):
            self.assertIn(needle, text)
        code, out, _ = self.run_flow("task", "compact", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("无需清理", out)
        self.assertEqual(self.read("docs", "开发文档", "任务列表", "index.md"), text)

    def test_english_views_use_english_profile(self):
        self.make(language="en", files={"tasks/index.md": LEGACY_VIEWS_INDEX_EN})
        code, out, _ = self.run_flow("task", "compact", "--apply")
        self.assertEqual(code, 0, out)
        text = self.read("docs", "tasks", "index.md")
        for needle in ("### By implementation order", "### By module", "### By phase"):
            self.assertNotIn(needle, text)
        self.assertIn("| TASK-001 | main task |", text)
        self.assertIsNone(__import__("re").search(r"[一-鿿]", out))

    def test_archive_contains_no_legacy_views_is_noop(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        code, out, _ = self.run_flow("task", "compact", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("无需清理", out)
        self.assertEqual(self.read("docs", "开发文档", "任务列表", "index.md"), REGISTRY)


class TestTaskMigrate(FlowCase):
    def make_old(self):
        self.make(files={
            "任务列表/index.md": OLD_INDEX,
            "任务列表/tasks/1.旧任务一.md": "# 任务 1：旧任务一\n",
            "任务列表/tasks/2.旧任务二.md": "# 任务 2：旧任务二\n",
        })

    def test_dry_run_writes_nothing(self):
        self.make_old()
        code, out, _ = self.run_flow("task", "migrate-index")
        self.assertEqual(code, 0, out)
        self.assertIn("2", out)
        self.assertIn("按实施顺序", self.read("docs", "开发文档", "任务列表", "index.md"))
        self.assertFalse(os.path.exists(
            self.path("docs", "开发文档", "任务列表", "历史索引.md")))

    def test_apply_migrates_and_preserves_old_docs(self):
        self.make_old()
        code, out, _ = self.run_flow("task", "migrate-index", "--apply")
        self.assertEqual(code, 0, out)
        index = self.read("docs", "开发文档", "任务列表", "index.md")
        self.assertIn("| 编号 | 标题 | 需求 |", index)
        self.assertIn("TASK-001", index)
        self.assertIn("TASK-002", index)
        history = self.read("docs", "开发文档", "任务列表", "历史索引.md")
        self.assertIn("按实施顺序", history)
        self.assertEqual(self.read("docs", "开发文档", "任务列表", "tasks",
                                   "1.旧任务一.md"), "# 任务 1：旧任务一\n")
        # 第二次运行：已是新格式，不再改写
        code, out, _ = self.run_flow("task", "migrate-index", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("无需迁移", out)

    def test_apply_includes_legacy_docs_without_old_table(self):
        self.make(files={
            "任务列表/index.md": "# 任务列表\n",
            "任务列表/tasks/1.旧一任务.md": "# 任务 1：旧一\n",
            "任务列表/tasks/2.旧二任务.md": "# 任务 2：旧二\n",
        })
        code, out, _ = self.run_flow("task", "migrate-index", "--apply")
        self.assertEqual(code, 0, out)
        index = self.read("docs", "开发文档", "任务列表", "index.md")
        self.assertIn("TASK-001", index)
        self.assertIn("TASK-002", index)
        self.assertIn("tasks/1.旧一任务.md", index)

    def test_list_hints_legacy_docs(self):
        self.make(files={
            "任务列表/index.md": "# 任务列表\n",
            "任务列表/tasks/1.旧一任务.md": "# 任务 1：旧一\n",
        })
        code, out, err = self.run_flow("task", "list")
        self.assertEqual(code, 0, out)
        self.assertIn("没有匹配", out)
        self.assertIn("旧任务文档", err)

    def test_migrate_current_with_legacy_docs_hints_manual(self):
        """索引已是新格式、但还有未登记旧文档时，给出人工登记提示。"""
        self.make(files={
            "任务列表/index.md": REGISTRY,
            "任务列表/tasks/9.旧任务任务.md": "# 任务 9：旧任务\n",
        })
        code, out, _ = self.run_flow("task", "migrate-index")
        self.assertEqual(code, 0, out)
        self.assertIn("未登记", out)

TWO_TASKS = """# 任务列表

## 任务导航

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 登录验证码 | [REQ-001](../需求分析/REQ-001-登录验证码.md) | [设计](../详细设计/auth/README.md) | — | — | auth | 进行中 | — |
| TASK-002 | 权限校验 | — | — | — | — | auth | 进行中 | — |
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

    def test_skeleton_placeholder_is_not_a_task(self):
        index = doc_common.read_text(os.path.join(
            kitpath.KIT_ROOT, "kit", "docs", "zh", "任务列表", "index.md"))
        root = kitpath.make_project({"任务列表/index.md": index,
                                     "记忆/进度记忆.md": PROGRESS})
        self.addCleanup(__import__("shutil").rmtree, root, True)
        self.assertIsNone(doc_flow.discover_task(root, doc_common.load_config(root)))

    def test_fenced_table_is_ignored(self):
        root = kitpath.make_project({"任务列表/index.md": FENCED_INDEX,
                                     "记忆/进度记忆.md": PROGRESS})
        self.addCleanup(__import__("shutil").rmtree, root, True)
        task = doc_flow.discover_task(root, doc_common.load_config(root))
        self.assertEqual(task["number"], 1)

    def test_anchor_is_stripped_from_links(self):
        registry = REGISTRY.replace("[设计](../详细设计/auth/README.md)",
                                    "[设计](../详细设计/auth/README.md#接口)")
        self.make(files={"任务列表/index.md": registry})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual(task["links"]["design"], "详细设计/auth/README.md")

    def test_duplicate_task_number_keeps_first_and_warns(self):
        self.make(files={"任务列表/index.md": DUPLICATE_REGISTRY})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual(task["name"], "第一个任务")
        self.assertEqual(task["duplicates"], [1])
        code, _out, err = self.run_flow("start", "--task", "1")
        self.assertEqual(code, 0)
        self.assertIn("重复", err)

    def test_check_reports_duplicate_task(self):
        self.make(files={"任务列表/index.md": DUPLICATE_REGISTRY})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)          # 默认 warning，不影响退出码
        self.assertIn("duplicate-task", out)

    def test_duplicate_task_message_uses_language_separator(self):
        self.make(language="en", files={
            "tasks/index.md": DUPLICATE_REGISTRY_EN,
            "memory/progress.md": ("# Progress\n\n## In progress\n\n(none yet)\n\n"
                                   "## Planned\n\n(none yet)\n\n## Completed\n\n"),
        })
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertIn("1, 2", out)
        self.assertNotIn("1、2", out)

    def test_history_table_is_not_registry(self):
        """主表之外的「历史原文」表不能算重复编号。"""
        self.make(files={"任务列表/index.md": HISTORY_INDEX})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["kind"], task["name"]), ("registry", "当前任务"))
        self.assertEqual(task["duplicates"], [])

    def test_simple_table_without_link_columns_still_parses(self):
        """没有关联列的旧登记表仍按登记表处理。"""
        self.make(files={"任务列表/index.md": SIMPLE_INDEX})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["kind"], task["name"]), ("registry", "简单任务"))

    def test_close_writes_links_into_completed_entry(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.assertEqual(self.run_flow("close")[0], 0)
        text = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        completed = text.split("## 已执行", 1)[1]
        self.assertIn("TASK-001", completed)
        self.assertIn("需求分析/REQ-001-登录验证码.md", completed)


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

    def test_context_task_flag_overrides_state(self):
        self.make(files={"任务列表/index.md": TWO_TASKS},
                  config={"flow": {"modules": [
                      {"name": "auth", "paths": ["src/auth/**"],
                       "design": "详细设计/auth/README.md"}]}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, _ = self.run_flow("context", "src/auth/login.py", "--task", "2")
        self.assertEqual(code, 0, out)
        self.assertIn("TASK-002", out)
        self.assertNotIn("TASK-001", out)

    def test_context_unknown_task_exits_2(self):
        self.make(files={"任务列表/index.md": TWO_TASKS},
                  config={"flow": {"modules": [
                      {"name": "auth", "paths": ["src/auth/**"],
                       "design": "详细设计/auth/README.md"}]}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, _out, err = self.run_flow("context", "src/auth/login.py", "--task", "99")
        self.assertEqual(code, 2)
        self.assertIn("99", err)


class TestTaskNumber(unittest.TestCase):
    def test_accepts_task_and_digits_only(self):
        self.assertEqual(doc_flow._task_number("TASK-001"), 1)
        self.assertEqual(doc_flow._task_number("TASK-1"), 1)
        self.assertEqual(doc_flow._task_number("1"), 1)
        self.assertIsNone(doc_flow._task_number("REQ-001"))
        self.assertIsNone(doc_flow._task_number("任务 1"))


class TestClose(FlowCase):
    def test_close_writes_completed_entry(self):
        self.make()
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("close")
        self.assertEqual(code, 0, err)
        progress = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertIn("## 已执行", progress)
        self.assertIn("- 1（%s）" % time.strftime("%Y-%m-%d"), progress)
        self.assertFalse(os.path.exists(self.path(".doc-kit/flow.json")))

    def test_close_uses_next_progress_number(self):
        """条目编号是全局顺序，要接现有最大编号，不能直接用任务编号。"""
        progress = ("# 进度记忆\n\n## 正在执行\n\n（无）\n\n## 计划执行\n\n（无）\n\n"
                    "## 已执行\n\n- 5（2026-12-10）**旧条目**\n  **结论**：略。\n")
        self.make(files={"记忆/进度记忆.md": progress})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.assertEqual(self.run_flow("close")[0], 0)
        text = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertIn("- 6（%s）**任务 1：示例**" % time.strftime("%Y-%m-%d"), text)
        self.assertNotIn("- 1（%s）" % time.strftime("%Y-%m-%d"), text)

    def test_close_refuses_when_required_missing(self):
        self.make(files={"任务列表/index.md": "# 任务列表\n\n## 任务导航\n\n- 空\n"})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, _, _ = self.run_flow("close")
        self.assertEqual(code, 1)
        self.assertTrue(os.path.exists(self.path(".doc-kit/flow.json")))
        progress = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertNotIn("- 1（", progress)


def _date(days_ago):
    """相对当前日期往前 days_ago 天的 YYYY-MM-DD 字符串。"""
    return (datetime.date.today() - datetime.timedelta(days=days_ago)).isoformat()


def _progress(entries):
    """把若干条目块拼成一份三章齐全的进度记忆。"""
    return kitpath.progress_md("\n\n".join(entries) + "\n")


def _pentry(number, date, title, extra=""):
    """一条最简进度条目（标题 + 结论 + 可选附加行）。"""
    return "- %d（%s）**%s**\n  **结论**：略。\n%s" % (number, date, title, extra)


def _task_index(*rows):
    """生成一张九列任务导航表；rows 是 (编号, 标题, 状态, 文档) 元组。"""
    lines = ["# 任务列表", "", "## 任务导航", "",
             "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for number, title, status, doc in rows:
        lines.append("| TASK-%03d | %s | — | — | — | — | m | %s | %s |"
                     % (number, title, status, doc))
    return "\n".join(lines) + "\n"


class TestArchiveProgress(FlowCase):
    def test_dry_run_does_not_write(self):
        original = _progress([_pentry(3, "2026-12-03", "三"),
                              _pentry(2, "2026-12-02", "二"),
                              _pentry(1, "2026-12-01", "一")])
        self.make(files={"记忆/进度记忆.md": original},
                  config={"limits": {"progress_archive_keep": 2}})
        code, out, err = self.run_flow("archive")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.read("docs", "开发文档", "记忆", "进度记忆.md"), original)
        self.assertFalse(os.path.exists(self.path("docs", "开发文档", "记忆", "归档")))
        self.assertIn("待归档", out)

    def test_apply_moves_oldest_keeps_newest_and_links_archive(self):
        self.make(files={
            "index.md": "# 入口\n\n- [进度](记忆/进度记忆.md)\n",
            "记忆/进度记忆.md": _progress([_pentry(3, "2026-12-03", "三"),
                                          _pentry(2, "2026-12-02", "二"),
                                          _pentry(1, "2026-12-01", "一")]),
        }, config={"limits": {"progress_archive_keep": 2}})
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        main = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertEqual([n for n, _o, _s, _e in doc_lint.progress_entries(main)], [3, 2])
        self.assertIn("## 归档", main)
        self.assertIn("](归档/进度记忆-2026.md)", main)
        archive = self.read("docs", "开发文档", "记忆", "归档", "进度记忆-2026.md")
        self.assertEqual([n for n, _o, _s, _e in doc_lint.progress_entries(archive)], [1])
        self.assertIn("- 1（2026-12-01）", archive)
        # 归档文件必须通过主文件里的「归档」链接可达，文档自检不能新增错误。
        findings = doc_lint.lint_project(
            self.root, only={"I01", "L01", "L02", "S03", "M05"})["findings"]
        relevant = [f for f in findings
                    if f["rule"] in ("S03", "M05", "L01", "L02")
                    or "进度记忆" in f["file"] or "归档" in f["file"]]
        self.assertEqual(relevant, [])

    def test_second_archive_keeps_descending_order_in_year_shard(self):
        archive = ("# 进度记忆归档 2026\n\n## 已执行\n\n"
                   + _pentry(2, "2026-12-02", "二") + "\n\n"
                   + _pentry(1, "2026-12-01", "一") + "\n")
        self.make(files={
            "记忆/进度记忆.md": _progress([_pentry(5, "2026-12-05", "五"),
                                          _pentry(4, "2026-12-04", "四"),
                                          _pentry(3, "2026-12-03", "三")]),
            "记忆/归档/进度记忆-2026.md": archive,
        }, config={"limits": {"progress_archive_keep": 2}})
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        text = self.read("docs", "开发文档", "记忆", "归档", "进度记忆-2026.md")
        self.assertEqual([n for n, _o, _s, _e in doc_lint.progress_entries(text)], [3, 2, 1])

    def test_moved_entries_rebase_markdown_links(self):
        entry = _pentry(1, "2026-12-01", "一", "  **关联**：[设计](../详细设计/x.md)\n")
        self.make(files={
            "记忆/进度记忆.md": _progress([_pentry(2, "2026-12-02", "二"), entry]),
        }, config={"limits": {"progress_archive_keep": 1}})
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        archive = self.read("docs", "开发文档", "记忆", "归档", "进度记忆-2026.md")
        self.assertIn("[设计](../../详细设计/x.md)", archive)

    def test_next_progress_number_reads_archive_shards(self):
        archive = ("# 进度记忆归档 2026\n\n## 已执行\n\n"
                   + _pentry(7, "2026-12-01", "七") + "\n")
        self.make(files={
            "记忆/进度记忆.md": _progress([_pentry(2, "2026-12-02", "二")]),
            "记忆/归档/进度记忆-2026.md": archive,
        })
        config = doc_common.load_config(self.root)
        self.assertEqual(doc_flow.next_progress_number(self.root, config), 8)

    def test_flow_close_auto_archives_progress(self):
        self.make(files={"记忆/进度记忆.md": _progress([_pentry(1, "2026-12-01", "旧")])},
                  config={"limits": {"progress_archive_keep": 1}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("close")
        self.assertEqual(code, 0, err)
        main = self.read("docs", "开发文档", "记忆", "进度记忆.md")
        self.assertEqual([n for n, _o, _s, _e in doc_lint.progress_entries(main)], [2])
        archive = self.read("docs", "开发文档", "记忆", "归档", "进度记忆-2026.md")
        self.assertEqual([n for n, _o, _s, _e in doc_lint.progress_entries(archive)], [1])
        self.assertIn("已归档", out)


class TestArchiveTasks(FlowCase):
    def test_old_completed_task_moves_to_year_archive(self):
        old, recent = _date(120), _date(10)
        progress = _progress([
            _pentry(2, recent, "近期任务 TASK-002"),
            _pentry(1, old, "旧任务 TASK-001"),
        ])
        self.make(files={
            "任务列表/index.md": _task_index(
                (1, "旧任务", "已完成", "—"),
                (2, "近期任务", "已完成", "—"),
                (3, "进行中任务", "进行中", "—")),
            "记忆/进度记忆.md": progress,
        })
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        index = self.read("docs", "开发文档", "任务列表", "index.md")
        self.assertNotIn("| TASK-001 |", index)
        self.assertIn("| TASK-002 |", index)
        self.assertIn("| TASK-003 |", index)
        self.assertIn("## 归档", index)
        year = old[:4]
        self.assertIn("](归档/%s.md)" % year, index)
        archive = self.read("docs", "开发文档", "任务列表", "归档", "%s.md" % year)
        self.assertIn("| TASK-001 |", archive)
        # 归档后仍能按编号查到任务。
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["kind"], task["name"]), ("registry", "旧任务"))

    def test_keep_limit_moves_oldest_completed_rows_only(self):
        self.make(files={
            "任务列表/index.md": _task_index(
                (1, "一", "已完成", "—"),
                (2, "二", "已完成", "—"),
                (3, "三", "已完成", "—"),
                (4, "四", "进行中", "—")),
        }, config={"limits": {"task_archive_keep": 3}})
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        index = self.read("docs", "开发文档", "任务列表", "index.md")
        self.assertNotIn("| TASK-001 |", index)
        for number in (2, 3, 4):
            self.assertIn("| TASK-%03d |" % number, index)
        year = datetime.date.today().year
        archive = self.read("docs", "开发文档", "任务列表", "归档", "%s.md" % year)
        self.assertIn("| TASK-001 |", archive)
        self.assertNotIn("| TASK-004 |", archive)

    def test_task_archive_rebases_row_links(self):
        old = _date(120)
        row = ("| TASK-001 | 旧任务 | — | [设计](../详细设计/auth/README.md) | — | — | m | 已完成 | — |")
        index = ("# 任务列表\n\n## 任务导航\n\n"
                 "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |\n"
                 "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n" + row + "\n")
        self.make(files={
            "任务列表/index.md": index,
            "详细设计/auth/README.md": "# auth\n",
            "记忆/进度记忆.md": _progress([_pentry(1, old, "旧任务 TASK-001")]),
        })
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        archive = self.read("docs", "开发文档", "任务列表", "归档", "%s.md" % old[:4])
        self.assertIn("[设计](../../详细设计/auth/README.md)", archive)

    def test_task_ids_beyond_999_remain_supported(self):
        """编号超过 999 时自然变成 TASK-1000（四位），各命令仍能识别与归档。"""
        old = _date(120)
        self.make(files={
            "任务列表/index.md": _task_index((1000, "千号任务", "已完成", "—")),
            "记忆/进度记忆.md": _progress([_pentry(1, old, "千号任务 TASK-1000")]),
        })
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        archive = self.read("docs", "开发文档", "任务列表", "归档", "%s.md" % old[:4])
        self.assertIn("| TASK-1000 |", archive)
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1000)
        self.assertEqual((task["number"], task["name"]), (1000, "千号任务"))
        code, out, err = self.run_flow("task", "next-id")
        self.assertEqual((code, out.strip()), (0, "1001"))

    def test_dry_run_does_not_write_and_no_pending_is_silent(self):
        self.make(files={
            "任务列表/index.md": _task_index(
                (1, "一", "已完成", "—"), (2, "二", "进行中", "—")),
        }, config={"limits": {"task_archive_keep": 1}})
        original = self.read("docs", "开发文档", "任务列表", "index.md")
        code, out, err = self.run_flow("archive")
        self.assertEqual(code, 0, err)
        self.assertIn("待归档", out)
        self.assertEqual(self.read("docs", "开发文档", "任务列表", "index.md"), original)
        # 只保留进行中的任务：已完成任务均已归档，再跑一次应无事可做。
        self.assertEqual(self.run_flow("archive", "--apply")[0], 0)
        code, out, err = self.run_flow("archive")
        self.assertEqual(code, 0, err)
        self.assertIn("没有满足", out)


class TestProgressCommands(FlowCase):
    ARCHIVE = "# 进度记忆归档 2026\n\n## 已执行\n\n" + _pentry(2, "2026-12-02", "二") + "\n\n" + _pentry(1, "2026-12-01", "一") + "\n"

    def setup_project(self):
        progress = _progress([_pentry(4, "2026-12-04", "四"), _pentry(3, "2026-12-03", "三")])
        progress = progress.replace("## 正在执行\n\n（无）", "## 正在执行\n\n- 正在做示例任务") \
                           .replace("## 计划执行\n\n（无）", "## 计划执行\n\n- 下一步计划")
        self.make(files={"记忆/进度记忆.md": progress,
                         "记忆/归档/进度记忆-2026.md": self.ARCHIVE})

    def test_list_shows_sections_and_recent_headers(self):
        self.setup_project()
        code, out, err = self.run_flow("progress", "list", "--limit", "3")
        self.assertEqual(code, 0, err)
        self.assertIn("正在做示例任务", out)
        self.assertIn("下一步计划", out)
        self.assertIn("- 4（2026-12-04）**四**", out)
        self.assertIn("- 3（2026-12-03）**三**", out)
        self.assertIn("- 2（2026-12-02）**二**", out)
        self.assertNotIn("- 1（2026-12-01）**一**", out)

    def test_list_limit_and_default(self):
        self.setup_project()
        code, out, err = self.run_flow("progress", "list", "--limit", "1")
        self.assertEqual(code, 0, err)
        self.assertIn("**四**", out)
        self.assertNotIn("**三**", out)

    def test_show_main_and_archive_entries(self):
        self.setup_project()
        code, out, err = self.run_flow("progress", "show", "4")
        self.assertEqual(code, 0, err)
        self.assertIn("**四**", out)
        self.assertIn("**结论**：略。", out)
        code, out, err = self.run_flow("progress", "show", "1")
        self.assertEqual(code, 0, err)
        self.assertIn("**一**", out)

    def test_show_unknown_entry_exits_2(self):
        self.setup_project()
        code, out, err = self.run_flow("progress", "show", "99")
        self.assertEqual(code, 2)
        self.assertIn("99", err)


TIER_TABLE_HEAD = (
    "# 任务列表\n\n## 任务导航\n\n"
    "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 档位 | 文档 |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")


def tier_index(*rows):
    return TIER_TABLE_HEAD + "\n".join(rows) + "\n"


class TestTaskTiers(FlowCase):
    def test_old_table_without_tier_defaults_full(self):
        self.make(files={"任务列表/index.md": REGISTRY})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["tier"], task["tier_valid"]), ("full", True))

    def test_ten_column_table_parses_tier_and_shows_it(self):
        index = tier_index(
            "| TASK-001 | 原生任务 | — | — | — | — | m | 进行中 | native | — |")
        self.make(files={"任务列表/index.md": index})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual(task["tier"], "native")
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("task", "show", "TASK-001")
        self.assertEqual(code, 0, err)
        self.assertIn("档位", out)
        self.assertIn("native", out)
        code, out, err = self.run_flow("task", "list")
        self.assertEqual(code, 0, err)
        self.assertIn("[native]", out)

    def test_invalid_tier_warns_and_falls_back_to_full(self):
        index = tier_index(
            "| TASK-001 | 任务 | — | — | — | — | m | 进行中 | super | — |")
        self.make(files={"任务列表/index.md": index})
        task = doc_flow.discover_task(self.root, doc_common.load_config(self.root), 1)
        self.assertEqual((task["tier"], task["tier_valid"]), ("full", False))
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 0, err)          # 非法档位是 warning
        self.assertIn("task-tier", out)

    def test_tweak_requires_plan_and_skips_heavy_checks(self):
        index = tier_index(
            "| TASK-001 | 小改动 | — | — | — | — | m | 进行中 | tweak | [计划](plans/TASK-001.md) |")
        self.make(files={"任务列表/index.md": index})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 1, out)          # 计划缺失是 error
        self.assertIn("trace-plan", out)
        self.assertNotIn("trace-requirement", out)
        self.assertNotIn("test-report", out)
        self.write("docs/开发文档/任务列表/plans/TASK-001.md", "# 计划\n")
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 0, out)

    def test_native_requires_req_design_review(self):
        index = tier_index(
            "| TASK-001 | 常规功能 | — | — | — | — | m | 进行中 | native | — |")
        self.make(files={"任务列表/index.md": index})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 1, out)
        for ident in ("trace-requirement", "trace-design", "trace-review"):
            self.assertIn(ident, out)
        self.assertNotIn("trace-test_case", out)

    def test_native_minimal_test_record_after_test_change(self):
        today = _date(0)
        index = tier_index(
            "| TASK-001 | 常规功能 | [需求](../需求分析/REQ-001-x.md) | [设计](../详细设计/m/README.md) | — | [审核](../代码检查/src/m.md) | m | 进行中 | native | — |")
        self.make(files={"任务列表/index.md": index,
                         "需求分析/REQ-001-x.md": "# REQ-001\n",
                         "详细设计/m/README.md": "# m\n",
                         "代码检查/src/m.md": "# review\n"})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.write("tests/test_new_feature.py", "pass\n")
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("test-record", out)
        record = ("# 用例执行记录\n\n| 用例 | 说明 | 日期 | 结论 |\n"
                  "| --- | --- | --- | --- |\n"
                  "| TC-1 | 新功能 | %s | 通过 |\n" % today)
        self.write("docs/开发文档/测试记录/用例执行记录.md", record)
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 0, out)

    def test_hotfix_checks_bug_record_headings_and_index(self):
        record = ("# 问题 1：修复\n\n## 问题描述\n现象。\n\n## 解决方案\n\n"
                  "### 实现内容\n根因与修复。\n\n### 测试验证方案\n回归测试。\n\n"
                  "### 测试验证结果\n通过。\n")
        index = tier_index(
            "| TASK-001 | 修 bug | — | — | — | — | m | 进行中 | hotfix | [问题](../错误修正/list/1.修复问题.md) |")
        self.make(files={
            "任务列表/index.md": index,
            "错误修正/list/1.修复问题.md": record,
            "错误修正/index.md": "# 错误修正\n\n| 1.修复问题.md |\n",
        })
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.write("docs/开发文档/错误修正/list/1.修复问题.md",
                   record.replace("## 问题描述\n现象。\n\n", ""))
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 1, out)
        self.assertIn("hotfix-headings", out)

    def test_archive_migrates_old_nine_column_shard(self):
        archive = ("# 任务归档 2026\n\n## 任务导航\n\n"
                   "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 文档 |\n"
                   "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                   "| TASK-001 | 旧一 | — | — | — | — | m | 已完成 | — |\n")
        index = tier_index(
            "| TASK-002 | 二 | — | — | — | — | m | 已完成 | tweak | — |",
            "| TASK-003 | 三 | — | — | — | — | m | 已完成 | native | — |",
            "| TASK-004 | 四 | — | — | — | — | m | 已完成 | full | — |")
        self.make(files={"任务列表/index.md": index,
                         "任务列表/归档/2026.md": archive},
                  config={"limits": {"task_archive_keep": 2}})
        code, out, err = self.run_flow("archive", "--apply")
        self.assertEqual(code, 0, err)
        text = self.read("docs", "开发文档", "任务列表", "归档", "2026.md")
        self.assertIn("| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 档位 | 文档 |", text)
        cfg = doc_common.load_config(self.root)
        t1 = doc_flow.discover_task(self.root, cfg, 1)
        t2 = doc_flow.discover_task(self.root, cfg, 2)
        self.assertEqual((t1["tier"], t2["tier"]), ("full", "tweak"))

    def test_tier_hint_warns_when_change_is_large(self):
        index = tier_index(
            "| TASK-001 | 小改动 | — | — | — | — | m | 进行中 | tweak | [计划](plans/TASK-001.md) |")
        self.make(files={"任务列表/index.md": index,
                         "任务列表/plans/TASK-001.md": "# 计划\n"},
                  config={"flow": {"escalate_files": 1, "modules": []}})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        self.write("src/a.py", "x\n")
        self.write("src/b.py", "y\n")
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertIn("tier-hint", out)

    def test_nav_row_tier_change_takes_effect_immediately(self):
        index = tier_index(
            "| TASK-001 | 任务 | [需求](../需求分析/REQ-001-x.md) | [设计](../详细设计/m/README.md) | — | [审核](../代码检查/src/m.md) | m | 进行中 | full | — |")
        self.make(files={"任务列表/index.md": index,
                         "需求分析/REQ-001-x.md": "# REQ-001\n",
                         "详细设计/m/README.md": "# m\n",
                         "代码检查/src/m.md": "# review\n"})
        self.assertEqual(self.run_flow("start", "--task", "1")[0], 0)
        code, out, err = self.run_flow("check")
        self.assertIn("test-report", out)
        self.write("docs/开发文档/任务列表/index.md",
                   index.replace("| full |", "| native |"))
        code, out, err = self.run_flow("check")
        self.assertEqual(code, 0, out)
        self.assertNotIn("test-report", out)


class TestRepoMapping(unittest.TestCase):
    """守护本仓库自己的 `flow.modules`：映射必须覆盖运行时代码且设计文档齐全。"""

    MODULES = (
        "install.py",
        "tools/doc_kit/doc_common.py",
        "tools/doc_kit/doc_lint.py",
        "tools/doc_kit/doc_hooks.py",
        "tools/doc_kit/doc_flow.py",
        "tools/doc_kit/doc_symbols.py",
        "tools/doc_kit/messages.py",
    )

    def setUp(self):
        # tests/ 的上一级就是仓库根；测试里不依赖当前工作目录。
        self.root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.config = doc_common.load_config(self.root)
        self.modules = self.config["flow"]["modules"]
        self.droot = doc_common.docs_root(self.root, self.config)

    def test_every_runtime_module_is_mapped(self):
        mapped = [path for module in self.modules for path in module["paths"]]
        missing = [path for path in self.MODULES if path not in mapped]
        self.assertEqual(missing, [], "运行时代码未纳入 flow.modules")

    def test_mapped_design_documents_exist_with_change_log(self):
        for module in self.modules:
            design = module["design"]
            path = os.path.join(self.droot, *design.split("/"))
            self.assertTrue(os.path.isfile(path), design)
            text = doc_common.read_text(path) or ""
            self.assertIn("## 模块概述", text, design)
            self.assertIn("## 修改日志", text, design)


class TestDefaults(unittest.TestCase):
    def test_flow_defaults_are_disabled_and_empty(self):
        flow = doc_common.default_config()["flow"]
        self.assertEqual(flow["modules"], [])
        self.assertFalse(flow["require_report"])
        self.assertFalse(flow["strict"])
        self.assertIn("tests/**", flow["test_paths"])


if __name__ == "__main__":
    unittest.main()
