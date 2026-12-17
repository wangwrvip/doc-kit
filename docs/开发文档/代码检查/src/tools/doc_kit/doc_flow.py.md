# tools/doc_kit/doc_flow.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`tools/doc_kit/doc_flow.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与 flow 行为测试；记录 1 个中等问题、3 个低等问题 |
| 2026-12-14 | 已修复 M1 | 重复 TASK 编号保留第一行并告警；新增 `duplicate-task` 检查与回归用例 |
| 2026-12-16 | 已完成 | TASK-020 复核：show 位置/原行与 compact 清理旧视图；无新增问题 |

## 检查范围

覆盖任务发现（登记表 / 旧任务文档回落）、状态文件读写、`start` / `check` / `close` /
`context` 四个子命令、改动路径收集、追溯链检查、进度记忆章节重写与「已执行」条目写入。
不覆盖 `doc_common` 的配置读取与 Stop 钩子的调用方式。

## 检查方法

- 通读 `tools/doc_kit/doc_flow.py`，对照 G1–G8 与项目 Python 约束。
- 运行 `python3 -m unittest tests.test_flow -v`（全部通过）。
- 运行 `python3 tools/doc_kit/doc_lint.py`（0 error / 0 warning）。
- 重点核对：登记表解析（表头、代码块、锚点、重复编号）、路径归一化与 `../` 语义、
  状态文件原子写、`trace_level` 级别、`context` 的项目根解析、非 git 降级。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

### M1 重复 TASK 编号静默「后者覆盖前者」（中）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:224`，`_task_from_registry()`。
- 现象：`candidates[task_number] = values` 遇到同一编号的第二个表行会直接覆盖，不报错、
  不提示。复制粘贴导航行时很容易产生重复编号。
- 影响：`flow start/check/close` 可能选中错误的列（标题、链接、状态），而用户看不到任何
  警告。
- 建议：发现重复编号时保留第一行并输出 warning；或在 `flow check` 增加
  `duplicate-task` 提醒。
- 用户决策：已修复。`_task_from_registry` 保留第一行并返回 `duplicates`；`flow start`
  向 stderr 告警，`flow check` 增加 `duplicate-task` warning。回归用例
  `tests/test_flow.py::TestRegistryTask.test_duplicate_task_number_keeps_first_and_warns`
  与 `test_check_reports_duplicate_task`。

## 低

### L1 `_task_number()` 会把 `REQ-001` 解析成任务 1（低）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:169-172`，`_task_number()`。
- 现象：正则允许任意末尾数字，`REQ-001` 也能解析出 1。正常导航行不会这么写，但编号列
  一旦填错，可能悄悄匹配到别的任务。
- 影响：配置错误被吞掉，而不是提示「编号格式不对」。
- 建议：只接受 `TASK-<数字>` 或纯数字，其他形式返回 `None`。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L2 旧任务也会写「关联：（登记表未填）」（低）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:602-616`，`_in_progress_body()`。
- 现象：legacy 任务没有登记表，也没有 links，仍会生成一行
  `- 关联：（登记表未填）`。
- 影响：「正在执行」多一行无意义提示，容易被误读为登记表缺失。
- 建议：legacy 任务不写关联行；只有登记表任务在 links 为空时写 `no_links`。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L3 `flow context --task` 在有状态时被忽略（低）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:688`（`_state_for_check`）与 `:773`（`cmd_context`）。
- 现象：存在 `.doc-kit/flow.json` 时，`_state_for_check` 直接使用状态里的任务，
  `args.task` 不生效。`check` 也是同样行为，但 `context` 新暴露了 `--task` 参数。
- 影响：用户以为可以用 `--task` 指定任务，实际不会生效。
- 建议：`context` 在状态存在且显式给出 `--task` 时优先使用参数，或在参数说明里写明
  「仅无状态时生效」。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

- M1：`python3 -m unittest tests.test_flow.TestRegistryTask.test_duplicate_task_number_keeps_first_and_warns tests.test_flow.TestRegistryTask.test_check_reports_duplicate_task -v` 先失败后通过；复跑 `tests.test_flow` 全绿。

## 已核实可接受（不列为问题）

- `discover_task` 先查登记表、再回落旧任务文档：兼容存量项目，测试覆盖占位行、代码块
  与锚点。
- `flow context` 的相对路径按 `--target` 项目根解析：不依赖当前工作目录，行为稳定。
- 状态文件用 `write_text_atomic` 原子写；非 git 或缺 `base_ref` 时改动相关检查降级为
  warning，符合设计。
- `trace_level` 默认 warning，`--strict` 统一升级；空单元格与 `—` 不参与追溯检查。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | _task_number 只接受 TASK-/纯数字；`TestTaskNumber.test_accepts_task_and_digits_only` |
| L2 | legacy 任务不写关联行；`TestStart.test_start_writes_state_and_in_progress` |
| L3 | context --task 优先于状态；`TestContext.test_context_task_flag_overrides_state` |

## 追加问题（2026-12-14 复核）

### M2 主表之外的「历史原文」表被当成登记表（中）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:140-176`，`_registry_rows()`。
- 现象：只要求「编号 + 标题」就把历史表也解析；本仓库得到 `duplicates=[1..8]`，
  `flow check --strict` / `flow close` 会失败。
- 影响：任何主表 + 历史表 / 多视图的项目都会误报重复编号。
- 用户决策：已修复。存在带关联列（需求 / 设计 / 用例 / 审核 / 计划）的表时只解析这些
  表；没有关联列的旧登记表仍按原样解析。回归用例
  `TestRegistryTask.test_history_table_is_not_registry` 与
  `test_simple_table_without_link_columns_still_parses`。

## 复核 nit（2026-12-14）

### N1 重复编号消息硬编码中文分隔符（低）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:512`、`:669`，重复编号的告警 / 检查提示。
- 现象：用 `、` 拼接编号，英文项目会输出 `1、2`；其他 flow 输出都按语言取分隔符。
- 用户决策：已修复。新增 `flow.msg.number_sep`（zh `、` / en `, `）；回归用例
  `TestRegistryTask.test_duplicate_task_message_uses_language_separator`。

### N2 `context --task` 找不到任务时静默沿用状态（低）【已修复】

- 位置：`tools/doc_kit/doc_flow.py:831`，`cmd_context()`。
- 现象：`--task 99` 找不到任务时保留状态里的旧任务并输出它的链接，退出码仍为 0；
  `start` / `check` 对未知编号都是退出码 2。
- 用户决策：已修复。显式给出 `--task` 且找不到时打印 `flow.err.no_task` 并返回 2；
  回归用例 `TestContext.test_context_unknown_task_exits_2`。

## 复核记录（2026-12-16，TASK-020 / REQ-003）

- 范围：`_registry_candidates` / `_task_dict` 带 1 起行号与原始行；新增
  `_legacy_view_spans` / `legacy_task_views` / `_strip_legacy_views` /
  `_compact_task_index`；`cmd_task` 增加 `show` 的位置/原行与 `compact` 子命令。
- 核对：主表与归档分片位置正确；compact 只认剖面 `task_legacy_views` 的三级标题、
  围栏代码块内不误匹配、只删视图小节、接缝空行收敛、原子写且幂等；英文输出无 CJK。
- 回归：`python3 -m unittest tests.test_flow -v` 通过；全量 721 通过 / 2 跳过；
  `python3 tools/doc_kit/doc_lint.py` 0 error / 0 warning。
- 结论：无新增高 / 中 / 低问题。

