# install 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `install.py` |
| 关联设计 | `详细设计/install/README.md` |
| 更新日期 | 2026-12-16 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-install-001 | — | 文本含受管块标记 | 调用 `render_block` | 块首尾成对 | `tests/test_install.py::TestBlocks.test_render_block` |
| TC-install-002 | — | 已有块前后有项目内容 | 调用 `upsert_block` | 只替换块，块外逐字节保留 | `tests/test_install.py::TestBlocks.test_upsert_replaces_and_keeps_the_rest_byte_for_byte` |
| TC-install-003 | — | 已有受管块 | 调用 `remove_block` | 块被删除 | `tests/test_install.py::TestBlocks.test_remove_block` |
| TC-install-004 | — | 首次安装 | 调用 `update_agents_md` | 新建 AGENTS.md，核心块 + 约定块 | `tests/test_install.py::TestAgentsAndClaude.test_new_agents_md` |
| TC-install-005 | — | 已有 AGENTS.md 且升级 | 调用 `update_agents_md` | 核心块替换，约定块逐字保留 | `tests/test_install.py::TestAgentsAndClaude.test_upgrade_replaces_core_but_never_the_conventions` |
| TC-install-006 | — | 项目删掉了核心块 | 升级 | 不把删掉的块加回来 | `tests/test_install.py::TestAgentsAndClaude.test_removed_block_is_not_added_back_on_upgrade` |
| TC-install-007 | — | 首次安装 / 已有 CLAUDE.md | 调用 `update_claude_md` | 首次插入引用块；升级不动已有引用 | `tests/test_install.py::TestAgentsAndClaude.test_new_claude_md` |
| TC-install-008 | — | 目标项目 | 安装 | `.gitignore` 追加草稿本忽略块 | `tests/test_install.py::TestGitignoreAndName.test_gitignore` |
| TC-install-009 | — | 预设片段与项目正文 | 调用 `merge_h2_sections` | 只填 TODO 章节，项目正文保留 | `tests/test_install.py::TestCompose.test_merge_h2_sections_fills_only_todo_sections` |
| TC-install-010 | — | 模板含占位符 | 调用 `render_template` | 项目名与文档根被替换 | `tests/test_install.py::TestCompose.test_render_template` |
| TC-install-011 | — | settings 文件不存在 | 调用 `read_settings` | 返回空对象 | `tests/test_install.py::TestReadSettings.test_missing_file_is_empty` |
| TC-install-012 | — | settings 含注释 | 调用 `read_settings` | 按坏文件中止，不猜测 | `tests/test_install.py::TestReadSettings.test_comments_abort` |
| TC-install-013 | — | 空 settings | 合并钩子 | 只写入套件的五个钩子 | `tests/test_install.py::TestMergeHookSettings.test_empty_settings_get_exactly_the_kit_hooks` |
| TC-install-014 | — | 已有第三方钩子 | 合并钩子 | 第三方条目逐字保留 | `tests/test_install.py::TestMergeHookSettings.test_foreign_hooks_survive_untouched` |
| TC-install-015 | — | 重复安装 | 合并钩子 | 幂等；`--hooks off` 能移除 | `tests/test_install.py::TestMergeHookSettings.test_idempotent_and_switches_form` |
| TC-install-016 | — | 1.1.0 项目根索引缺需求分析链接 | 升级到 1.1.1 | 幂等追加需求分析链接，已有内容保留 | `tests/test_install.py::TestUpgradeAddsRequirementIndexLink.test_upgrade_appends_requirement_link_once` |
| TC-install-017 | — | 套件仓库自身 | 自举安装 | 只登记哈希，不重写套件文件 | `tests/test_bootstrap.py::TestBootstrappedKit.test_the_kit_is_its_own_first_project` |
| TC-install-018 | — | 自举后再次安装 | 升级 | 不产生改动，lint 干净 | `tests/test_bootstrap.py::TestBootstrappedKit.test_reinstall_would_change_nothing_and_lint_is_clean` |
| TC-install-019 | — | 文本含受管块 | 调用 `split_block` | 返回块内容，块外正文不变 | `tests/test_install.py::TestBlocks.test_split_block` |
| TC-install-020 | — | 已有受管块 | 调用 `remove_block(keep_body=True)` | 块标记删除，正文保留 | `tests/test_install.py::TestBlocks.test_remove_block_keeping_the_body` |
| TC-install-021 | — | 交互选择菜单 | 调用 `_select_menu` | 上下键/Enter/数字键/取消/非交互默认均正确 | `tests/test_cli.py::TestInteractiveHelpers.test_select_menu_navigation_enter_and_digits` |
| TC-install-022 | — | 是否问题菜单 | 调用 `_ask` | 使用菜单选项与默认下标 | `tests/test_cli.py::TestInteractiveHelpers.test_ask_y_uses_menu_and_default` |
| TC-install-023 | REQ-003 | 新格式索引仍含三张冗余视图 | 升级安装 | 输出提示 `flow task compact`，不提示 `migrate-index` | `tests/test_install.py::TestUpgradeAddsRequirementIndexLink.test_redundant_views_trigger_compact_hint` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
