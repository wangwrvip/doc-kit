# doc_lint 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/doc_lint.py` |
| 关联设计 | `详细设计/doc_lint/README.md` |
| 更新日期 | 2026-12-15 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-lint-001 | — | 临时项目含多份文档 | 全量 `lint_project` | 文件级规则逐份运行，项目级规则只汇总一次 | `tests/test_lint.py::TestFramework.test_project_mode_runs_file_rules_on_every_doc` |
| TC-lint-002 | — | 指定单个文件 | `lint_files` 单文件模式 | 只跑该文件，跳过排除项 | `tests/test_lint.py::TestFramework.test_file_mode_runs_only_the_given_file` |
| TC-lint-003 | — | 规则级别为 off / only | 调用 `lint_project` | off 不产出；only 只跑指定规则 | `tests/test_lint.py::TestFramework.test_level_off_and_only` |
| TC-lint-004 | — | 存在基线文件 | 跑 lint | 基线抑制命中项；`ignore_baseline` 时重新显示 | `tests/test_lint.py::TestFramework.test_baseline_suppresses_and_ignore_shows` |
| TC-lint-005 | — | 存在 error / warning | 走命令行 | 退出码 0/1，`--json` 输出可解析 | `tests/test_lint.py::TestFramework.test_cli_exit_codes_and_json` |
| TC-lint-006 | — | 同上一组发现 | 走文本输出 | 每行带级别、路径与说明 | `tests/test_lint.py::TestFramework.test_cli_text_format` |
| TC-lint-007 | — | 文档不是合法 UTF-8 | 跑 lint | 产出 READ 伪规则 warning，不崩溃 | `tests/test_lint.py::TestFramework.test_undecodable_file_reports_read_warning` |
| TC-lint-008 | — | 骨架缺入口与两份记忆 | 只跑 S01 | 缺入口 / 记忆为 error，其余骨架为 warning | `tests/test_lint.py::TestS01.test_missing_required_is_error_and_the_rest_is_warning` |
| TC-lint-009 | — | 骨架齐全 | 只跑 S01 | 无发现 | `tests/test_lint.py::TestS01.test_complete_skeleton_is_clean` |
| TC-lint-010 | — | 缺两个模板 | 只跑 S01 | 模板缺失按 warning 报，含新增的需求卡与用例模板 | `tests/test_lint.py::TestS01.test_missing_templates_count_as_warning` |
| TC-lint-011 | — | 索引行超 200 字符 | 只跑 I02 | 普通行报 warning；`TASK-` 数据行豁免 | `tests/test_lint.py::TestI02.test_cases` |
| TC-lint-012 | — | 围栏代码块与行内代码 | 调用 `strip_code` | 代码内容被挖空，行号保持 | `tests/test_lint.py::TestHeadings.test_strip_code_keeps_line_numbers` |
| TC-lint-013 | — | 代码块中包含标题 | 调用 `headings` | 代码块内标题不计入 | `tests/test_lint.py::TestHeadings.test_headings_skip_code_blocks` |
| TC-lint-014 | — | 英文项目 | 跑英文规则表 | 规则表被全覆盖，英文骨架缺失按英文路径报 | `tests/test_lint_en.py::TestEnglishRules.test_rule_table_is_fully_covered` |
| TC-lint-015 | — | 英文骨架缺失 | 只跑 S01 | 入口与两份记忆 error，其余 warning；计数与英文骨架一致 | `tests/test_lint_en.py::TestEnglishRules.test_s01_missing_english_skeleton` |
| TC-lint-016 | — | 英文项目含已登记 issue ID | 跑 C01 / C02 | 重复 ID 与缺失引用按英文消息报 | `tests/test_lint_en.py::TestEnglishRules.test_c01_duplicate_english_issue_id` |
| TC-lint-017 | — | 二级标题下有正文与子标题 | 调用 `section_body` | 返回正确的正文行号范围 | `tests/test_lint.py::TestHeadings.test_section_body` |
| TC-lint-018 | — | 进度记忆超过保留条数 | 只跑 I03 | 在进度记忆上报 warning，消息含 `flow archive --apply` | `tests/test_lint.py::TestI03.test_progress_over_retention_warns_with_command_hint` |
| TC-lint-019 | — | 已完成任务早于 90 天或超过 100 条 | 只跑 I03 | 在任务索引上报 warning | `tests/test_lint.py::TestI03.test_task_older_than_days_warns` |
| TC-lint-020 | — | 英文项目超过归档阈值 | 只跑 I03 | 按英文消息报 warning，无中文残留 | `tests/test_lint_en.py::TestEnglishRules.test_i03_english_progress_and_task_archive_thresholds` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
