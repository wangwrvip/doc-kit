# doc_flow 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/doc_flow.py` |
| 关联设计 | `详细设计/doc_flow/README.md` |
| 更新日期 | 2026-12-14 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-flow-001 | — | 任务目录有旧任务文档 | `flow start --task 1` | 写 `.doc-kit/flow.json`，重写「正在执行」 | `tests/test_flow.py::TestStart.test_start_writes_state_and_in_progress` |
| TC-flow-002 | — | 编号不存在 | `flow start --task 9` | 退出码 2，提示找不到任务 | `tests/test_flow.py::TestStart.test_start_rejects_unknown_task` |
| TC-flow-003 | — | 英文项目 | `flow start --task 1` | 使用英文路径与「In progress」 | `tests/test_flow.py::TestStart.test_english_paths` |
| TC-flow-004 | — | 完整旧任务 | `flow check` | 全部通过，退出码 0 | `tests/test_flow.py::TestCheck.test_passes_on_complete_task` |
| TC-flow-005 | — | 索引缺少任务链接 | `flow check` | `task-index` 失败，退出码 1 | `tests/test_flow.py::TestCheck.test_missing_index_link_fails` |
| TC-flow-006 | — | 任务文档缺必需标题 | `flow check` | `task-headings` 失败 | `tests/test_flow.py::TestCheck.test_missing_required_heading_fails` |
| TC-flow-007 | — | 「正在执行」被清空 | `flow check` | `progress-in-progress` 失败 | `tests/test_flow.py::TestCheck.test_in_progress_cleared_fails` |
| TC-flow-008 | — | 改动命中模块映射 | `flow check` | 模块设计与修改日志检查生效 | `tests/test_flow.py::TestCheck.test_module_design_and_change_log` |
| TC-flow-009 | — | 本轮改过测试文件 | `flow check` | 用例执行记录必须含起点后日期 | `tests/test_flow.py::TestCheck.test_case_log_required_after_test_change` |
| TC-flow-010 | — | 存在 warning | `flow check --strict` | warning 升级为 error，退出码 1 | `tests/test_flow.py::TestCheck.test_strict_turns_warnings_into_errors` |
| TC-flow-011 | — | 任意状态 | `flow check --json` | 输出 findings 数组，id 可读 | `tests/test_flow.py::TestCheck.test_json_output` |
| TC-flow-012 | — | 任务导航表有 TASK 行 | `discover_task` | 返回 kind=registry 与 links | `tests/test_flow.py::TestRegistryTask.test_discover_registry_task` |
| TC-flow-013 | — | 登记表任务 | `flow start` | 「正在执行」写入关联路径 | `tests/test_flow.py::TestRegistryTask.test_start_writes_links_into_in_progress` |
| TC-flow-014 | — | 导航表没有任务行 | `discover_task` | 回落到旧任务文档，kind=legacy | `tests/test_flow.py::TestRegistryTask.test_start_falls_back_to_legacy_task_document` |
| TC-flow-015 | — | 新装骨架的占位行 | `discover_task` | 占位行不被当成真实任务 | `tests/test_flow.py::TestRegistryTask.test_skeleton_placeholder_is_not_a_task` |
| TC-flow-016 | — | 导航表代码块里有示例表 | `discover_task` | 只解析真实表，忽略围栏代码块 | `tests/test_flow.py::TestRegistryTask.test_fenced_table_is_ignored` |
| TC-flow-017 | — | 链接带 `#锚点` | `discover_task` | links 去掉锚点后保存 | `tests/test_flow.py::TestRegistryTask.test_anchor_is_stripped_from_links` |
| TC-flow-018 | — | 登记表任务收尾 | `flow close` | 「已执行」条目带 TASK 编号与关联路径 | `tests/test_flow.py::TestRegistryTask.test_close_writes_links_into_completed_entry` |
| TC-flow-019 | — | 需求链接文件缺失 | `flow check` | 默认 `trace-requirement` 为 warning，退出码 0 | `tests/test_flow.py::TestTraceCheck.test_missing_requirement_is_warning_by_default` |
| TC-flow-020 | — | `flow.trace_level=error` | `flow check` | 同项升级为 error，退出码 1 | `tests/test_flow.py::TestTraceCheck.test_missing_requirement_is_error_when_configured` |
| TC-flow-021 | — | 关联文件都存在 | `flow check` | 不产出 trace-* 失败 | `tests/test_flow.py::TestTraceCheck.test_existing_requirement_passes` |
| TC-flow-022 | — | 关联列为 `—` | `flow check` | 不做存在性检查 | `tests/test_flow.py::TestTraceCheck.test_dash_cells_are_not_checked` |
| TC-flow-023 | — | 改动路径命中模块 | `flow context <path>` | 输出任务、模块与关联文档 | `tests/test_flow.py::TestContext.test_context_prints_links_for_changed_module` |
| TC-flow-024 | — | 路径不匹配任何模块 | `flow context <path>` | 提示未匹配，退出码 0 | `tests/test_flow.py::TestContext.test_context_without_module_match_warns` |
| TC-flow-025 | — | 匹配模块 | `flow context --json` | 输出 path / module / task / links | `tests/test_flow.py::TestContext.test_context_json` |
| TC-flow-026 | — | 关闭时有强项失败 | `flow close` | 退出码 1，不写条目、不清状态 | `tests/test_flow.py::TestClose.test_close_refuses_when_required_missing` |
| TC-flow-027 | — | 已执行有旧条目 | `flow close` | 条目编号接最大值 + 1 | `tests/test_flow.py::TestClose.test_close_uses_next_progress_number` |
| TC-flow-028 | — | 主索引为空、归档有 TASK-001 | `discover_task` | 从归档找到任务 | `tests/test_flow.py::TestShardedRegistry.test_discovers_task_in_archive` |
| TC-flow-029 | — | 主索引与归档同号 | `discover_task` | 主索引优先，duplicates 为空 | `tests/test_flow.py::TestShardedRegistry.test_main_index_wins_over_archive_copy` |
| TC-flow-030 | — | 主表 TASK-001、归档 TASK-003 | `flow task next-id` | 输出 4 | `tests/test_flow.py::TestTaskCommands.test_next_id_across_shards` |
| TC-flow-031 | — | 归档有 TASK-001 | `flow task show TASK-001` | 输出归档任务 | `tests/test_flow.py::TestTaskCommands.test_show_archive_task` |
| TC-flow-032 | — | 主表进行中、归档已完成 | `flow task list --status 已完成` | 只列归档任务 | `tests/test_flow.py::TestTaskCommands.test_list_filters_status` |
| TC-flow-033 | — | 主表含登录任务 | `flow task search 登录` | 输出 TASK-001 | `tests/test_flow.py::TestTaskCommands.test_search_by_title` |
| TC-flow-034 | — | 编号不存在 | `flow task show TASK-099` | 退出码 2 | `tests/test_flow.py::TestTaskCommands.test_show_unknown_task_exits_2` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
