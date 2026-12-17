# doc_flow 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/doc_flow.py` |
| 关联设计 | `详细设计/doc_flow/README.md` |
| 更新日期 | 2026-12-16 |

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
| TC-flow-035 | — | 进度记忆 3 条、保留 2 条 | `flow archive --apply` | 主文件留最新 2 条，旧条目进 `记忆/归档/进度记忆-2026.md` 且链接可达 | `tests/test_flow.py::TestArchiveProgress.test_apply_moves_oldest_keeps_newest_and_links_archive` |
| TC-flow-036 | — | 同年归档已有条目 | 再次 `flow archive --apply` | 新归档条目插到分片顶部，编号保持倒序 | `tests/test_flow.py::TestArchiveProgress.test_second_archive_keeps_descending_order_in_year_shard` |
| TC-flow-037 | — | 旧条目含相对链接 | 归档旧条目 | Markdown 链接从 `../` 改写为 `../../` | `tests/test_flow.py::TestArchiveProgress.test_moved_entries_rebase_markdown_links` |
| TC-flow-038 | — | 归档分片有更大编号 | `next_progress_number` | 返回跨分片最大编号 + 1 | `tests/test_flow.py::TestArchiveProgress.test_next_progress_number_reads_archive_shards` |
| TC-flow-039 | — | 主文件仅留 1 条、收尾追加新条目 | `flow close` | 自动归档旧条目并提示已归档 | `tests/test_flow.py::TestArchiveProgress.test_flow_close_auto_archives_progress` |
| TC-flow-040 | — | 已完成任务早于 90 天、另有近期与进行中任务 | `flow archive --apply` | 旧任务移入年份分片，主表保留近期与进行中，归档后仍可查 | `tests/test_flow.py::TestArchiveTasks.test_old_completed_task_moves_to_year_archive` |
| TC-flow-041 | — | 主表 4 条、保留 3 条 | `flow archive --apply` | 只移最旧已完成任务，进行中不归档 | `tests/test_flow.py::TestArchiveTasks.test_keep_limit_moves_oldest_completed_rows_only` |
| TC-flow-042 | — | 任务行含相对链接 | 归档任务行 | 行内链接改写为相对归档目录的路径 | `tests/test_flow.py::TestArchiveTasks.test_task_archive_rebases_row_links` |
| TC-flow-043 | — | 任务编号 TASK-1000 | `flow archive --apply`、`discover_task`、`flow task next-id` | 四位编号可识别、可归档，next-id 输出 1001 | `tests/test_flow.py::TestArchiveTasks.test_task_ids_beyond_999_remain_supported` |
| TC-flow-044 | — | 默认 dry-run / 无待归档项 | `flow archive` | dry-run 不改文件；无待归档项时输出提示 | `tests/test_flow.py::TestArchiveTasks.test_dry_run_does_not_write_and_no_pending_is_silent` |
| TC-flow-045 | — | 主文件 + 归档分片 | `flow progress list --limit 3` | 输出正在执行/计划与最近 3 条标题 | `tests/test_flow.py::TestProgressCommands.test_list_shows_sections_and_recent_headers` |
| TC-flow-046 | — | 主文件/归档各有条目 | `flow progress show 1` / 4 | 输出对应条目全文；不存在退出码 2 | `tests/test_flow.py::TestProgressCommands.test_show_main_and_archive_entries` |
| TC-flow-047 | — | 旧 9 列表 / 10 列表 | `discover_task` | 旧表默认 full；10 列解析档位并在 show/list 展示 | `tests/test_flow.py::TestTaskTiers.test_ten_column_table_parses_tier_and_shows_it` |
| TC-flow-048 | — | 非法档位值 | `flow check` | `task-tier` warning 并按 full 处理 | `tests/test_flow.py::TestTaskTiers.test_invalid_tier_warns_and_falls_back_to_full` |
| TC-flow-049 | — | tweak / native / hotfix 任务 | `flow check` | 按档位检查计划、REQ/设计/审核、错误修正文档并跳过无关项 | `tests/test_flow.py::TestTaskTiers.test_tweak_requires_plan_and_skips_heavy_checks` |
| TC-flow-050 | — | 归档分片为旧 9 列表 | `flow archive --apply` | 分片迁移成 10 列并保留旧行 full 与新行档位 | `tests/test_flow.py::TestTaskTiers.test_archive_migrates_old_nine_column_shard` |
| TC-flow-051 | — | 非 full 档位改动超过阈值 | `flow check` | 报 `tier-hint` warning；导航行改档立即生效 | `tests/test_flow.py::TestTaskTiers.test_tier_hint_warns_when_change_is_large` |
| TC-flow-052 | REQ-003 | 主表 TASK-001 在第 7 行 | `flow task show TASK-001` | 输出 `位置：任务列表/index.md:7` 与原行 | `tests/test_flow.py::TestTaskCommands.test_show_main_task_reports_location_and_raw_row` |
| TC-flow-053 | REQ-003 | 归档有 TASK-001 在第 7 行 | `flow task show TASK-001` | 输出 `位置：任务列表/归档/2026.md:7` 与原行 | `tests/test_flow.py::TestTaskCommands.test_show_archive_task` |
| TC-flow-054 | REQ-003 | 索引含三张冗余视图 | `flow task compact` | dry-run 不改文件，提示 `--apply` | `tests/test_flow.py::TestTaskCompact.test_dry_run_does_not_write` |
| TC-flow-055 | REQ-003 | 索引含三视图、主表与人工备注 | `flow task compact --apply` 连跑两次 | 只删三视图与残留行，保留主表/其它章节；第二次无需清理 | `tests/test_flow.py::TestTaskCompact.test_apply_removes_only_legacy_views_and_is_idempotent` |
| TC-flow-056 | REQ-003 | 英文项目含三张英文视图 | `flow task compact --apply` | 按英文剖面清理，输出无中文 | `tests/test_flow.py::TestTaskCompact.test_english_views_use_english_profile` |
| TC-flow-057 | REQ-003 | 索引只有主表 | `flow task compact --apply` | 输出无需清理、文件不变 | `tests/test_flow.py::TestTaskCompact.test_archive_contains_no_legacy_views_is_noop` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
