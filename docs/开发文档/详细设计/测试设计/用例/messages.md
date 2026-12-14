# messages 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/messages.py` |
| 关联设计 | `详细设计/messages/README.md` |
| 更新日期 | 2026-12-14 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-msg-001 | — | 消息目录含全部键 | 遍历 `MESSAGES` | 每个键都有非空 zh / en | `tests/test_messages.py::TestMessages.test_every_key_has_both_languages` |
| TC-msg-002 | — | 模板含 `%(name)s` | 调用 `t()` | 命名占位符被正确渲染 | `tests/test_messages.py::TestMessages.test_t_formats_named_placeholders` |
| TC-msg-003 | — | 未知语言 | 调用 `t()` | 回落到中文 | `tests/test_messages.py::TestMessages.test_unknown_language_falls_back_to_zh` |
| TC-msg-004 | — | 未知键 | 调用 `t()` | 抛 `KeyError` | `tests/test_messages.py::TestMessages.test_unknown_key_raises` |
| TC-msg-005 | — | 语言常量 | 对比 `doc_common.LANGUAGES` | 两边一致 | `tests/test_messages.py::TestMessages.test_language_constants_match_doc_common` |
| TC-msg-006 | — | 中英 agents 目录 | 对比文件树 | 文件名集合一致 | `tests/test_i18n.py::TestAssetTrees.test_agent_trees_match` |
| TC-msg-007 | — | 中英骨架目录 | 对比文件树 | 与语言剖面一致 | `tests/test_i18n.py::TestAssetTrees.test_skeleton_trees_match_by_profile` |
| TC-msg-008 | — | 中英 skills 目录 | 对比文件树 | 文件名集合一致 | `tests/test_i18n.py::TestAssetTrees.test_skill_trees_match` |
| TC-msg-009 | — | 英文资产 | 扫描正文 | 不含 CJK | `tests/test_i18n.py::TestNoChineseInEnglish.test_english_assets_are_clean` |
| TC-msg-010 | — | 运行时字符串 | 用 AST 扫描 | 除白名单外不含 CJK | `tests/test_i18n.py::TestNoChineseInEnglish.test_source_runtime_strings_are_clean` |
| TC-msg-011 | — | 白名单条目 | 扫描代码 | 每条都命中真实字符串且有理由 | `tests/test_i18n.py::TestNoChineseInEnglish.test_allowlist_entries_are_used_and_have_reasons` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
