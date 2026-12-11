# doc-kit B+（flow check）实施计划

> **执行方式**：Native。设计见 `docs/superpowers/specs/2026-12-11-doc-kit-flow-check-design.md`
> （六个待确认问题已按建议确认）。

**目标**：新增 `doc-kit flow start|check|close`，在任务开始与收尾时自动维护进度记忆，
并按映射表检查测试设计、测试记录、模块详细设计等产物；只做确定性检查，不阻断写入。

**约束**：纯标准库、Python 3.8+、中英双语、钩子仍 fail-open；新配置项默认开启为空映射，
老项目升级后不产生新错误。

## Task 1：配置与语言剖面

- `doc_common.DEFAULT_CONFIG` 增加 `flow`：`modules=[]`、`test_paths`（tests/** 等）、
  `require_report=false`、`strict=false`。
- 中英剖面增加 flow 用的路径与标题：`task_index`、`task_dir`、`task_suffix`、
  `task_headings`、`module_change_log_title`、`test_design`、`test_design_module_title`、
  `test_case_log`、`test_log`、`test_report`、`test_report_section`。
- 测试：两边键集合一致、默认值正确。

## Task 2：状态与 `flow start`

- 新模块 `tools/doc_kit/doc_flow.py`：`main(argv)`、`load_state/save_state`（原子写）、
  `discover_task`（按编号或最大编号找任务文档）、`write_in_progress`。
- `flow start [--task N]` 记录 `.doc-kit/flow.json`（任务、标题、路径、起始日期、`base_ref`），
  重写进度记忆「正在执行」。
- 测试：新建任务 → 状态文件与「正在执行」正确；指定不存在的编号退出 2。

## Task 3：检查项

- `flow check [--task N] [--json]`：按映射表实现强/提醒两级检查（任务文档与标题、索引登记、
  「正在执行」、模块设计存在与修改日志、测试设计模块行、用例执行记录、测试日志、测试报告、
  「已执行」）。
- 改动路径来自 `git diff --name-only <base_ref>` + 未跟踪文件；非 git 时依赖改动的检查降级。
- 退出码 0/1/2；`--strict` 把提醒升级为错误。
- 测试：每类强项各一个失败用例，提醒项不改变退出码。

## Task 4：CLI 与 `flow close`

- `install.main` 识别 `flow` 子命令并转给 `doc_flow.main`；`doc-kit flow ...` 等价。
- `flow close`：先跑检查，强项通过后写「已执行」骨架（编号/日期/任务名/验证占位），删除状态。
- 测试：强项失败不写；通过后条目在顶部、编号正确。

## Task 5：消息与 skill 文案

- `messages.py` 增加 flow 的中英文案。
- `doc-kit-task` 与 `doc-kit-sync` 文案改为调用 `doc-kit flow start` / `close`，不再要求手工
  重写「正在执行」。
- 测试：消息键齐全；skill 指回包含 flow 命令。

## Task 6：文档与验收

- README 中英、概要设计、CHANGELOG Unreleased、任务 6 或新任务记录。
- 全量测试、`doc_lint` 0/0、自举零重写。

## 验收

- `doc-kit flow start` 后进度记忆立即有当前任务；`flow close` 在产物缺失时列出缺口并退出 1。
- 老项目升级不因缺少 `flow` 配置或模块映射而报错。
