# doc_hooks 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/doc_hooks.py` |
| 关联设计 | `详细设计/doc_hooks/README.md` |
| 更新日期 | 2026-12-14 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-hooks-001 | — | stdin 不是合法 JSON | 运行钩子 | 静默退出 0，不阻塞 | `tests/test_hooks.py::TestFailOpen.test_bad_stdin_releases` |
| TC-hooks-002 | — | 处理函数内部抛异常 | 运行钩子 | 捕获后静默退出 0 | `tests/test_hooks.py::TestFailOpen.test_internal_exception_releases` |
| TC-hooks-003 | — | 未知子命令 | 运行钩子 | 按用法错误处理 | `tests/test_hooks.py::TestFailOpen.test_unknown_subcommand_is_usage_error` |
| TC-hooks-004 | — | config.json 损坏 | 运行钩子 | 回落默认配置并放行 | `tests/test_hooks.py::TestFailOpen.test_broken_config_releases` |
| TC-hooks-005 | — | 从子目录启动 | 解析项目根 | 向上找到装好的项目根 | `tests/test_hooks.py::TestProjectRoot.test_walks_up_from_the_start` |
| TC-hooks-006 | — | 有 CLAUDE_PROJECT_DIR | 解析项目根 | 回落到环境变量 | `tests/test_hooks.py::TestProjectRoot.test_falls_back_to_claude_project_dir` |
| TC-hooks-007 | — | 任何位置都没装 | 解析项目根 | 返回 None | `tests/test_hooks.py::TestProjectRoot.test_none_when_nowhere_installed` |
| TC-hooks-008 | — | 有轮次状态 | 保存 / 读取 / 清理 | 状态往返一致，清理删除状态 | `tests/test_hooks.py::TestState.test_save_load_close` |
| TC-hooks-009 | — | session_id 含路径穿越 | 保存状态 | 不能逃出状态目录 | `tests/test_hooks.py::TestState.test_session_id_cannot_escape_the_state_dir` |
| TC-hooks-010 | — | 多个旧状态 | 运行清理 | 只删过期状态 | `tests/test_hooks.py::TestState.test_cleanup_removes_only_old_states` |
| TC-hooks-011 | — | 已安装项目 | `selftest` | 首行格式固定，含解释器与项目根 | `tests/test_hooks.py::TestSelftest.test_first_line_format` |
| TC-hooks-012 | — | 进度记忆有「正在执行」 | 运行 session-start | 注入首行提示、指针与正文 | `tests/test_hooks.py::TestSessionStart.test_injects_the_active_section` |
| TC-hooks-013 | — | 正文 40 行 | 运行 session-start | 最多注入 20 行正文 | `tests/test_hooks.py::TestSessionStart.test_at_most_twenty_lines` |
| TC-hooks-014 | — | 单行超长 | 运行 session-start | 单行截到 200 字符，总正文 ≤1200 字符 | `tests/test_hooks.py::TestSessionStart.test_long_lines_are_truncated_and_total_is_capped` |
| TC-hooks-015 | — | 进度记忆缺失 | 运行 session-start | 只输出首行提示 | `tests/test_hooks.py::TestSessionStart.test_missing_progress_injects_the_path_only` |
| TC-hooks-016 | — | 经验记忆路由表命中任务 | 运行 session-start | 注入先读 / 再深入经验指针 | `tests/test_hooks.py::TestSessionStartExperience.test_routing_row_matching_active_text_is_injected` |
| TC-hooks-017 | — | 经验指针 + 30 行正文 | 运行 session-start | 经验行占用一行，正文总计 ≤20 行 | `tests/test_hooks.py::TestSessionStartExperience.test_experience_pointer_counts_toward_twenty_lines` |
| TC-hooks-018 | — | 本轮改了代码但没同步进度 | 运行 stop | 第一次 block，第二次放行并给 systemMessage | `tests/test_hooks.py::TestStopGuard.test_progress_update_releases_and_closes_the_turn` |
| TC-hooks-019 | — | 已有 flow 状态且有缺口 | 运行 stop | 缺口并入拦截原因，不新增阻断 | `tests/test_hooks.py::TestStopFlowGaps.test_gaps_are_part_of_the_block_reason` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
