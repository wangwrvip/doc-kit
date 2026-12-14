# doc_symbols 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/doc_symbols.py` |
| 关联设计 | `详细设计/doc_symbols/README.md` |
| 更新日期 | 2026-12-14 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-symbols-001 | — | 规则表含简单类型 | 运行 `check` | 存在的符号 pass，缺失的 fail | `tests/test_symbols.py::TestSimpleTypes.test_cases` |
| TC-symbols-002 | — | 符号名含正则元字符 | 运行 `check` | 按字面匹配，不被当作正则 | `tests/test_symbols.py::TestSimpleTypes.test_regex_metacharacters_are_matched_literally` |
| TC-symbols-003 | — | 符号缺失 | 运行 `check` | 失败消息包含源文件路径 | `tests/test_symbols.py::TestFailureMessages.test_not_found_message_includes_source_file` |
| TC-symbols-004 | — | 规则含字段 / 字段函数 | 运行 `check` | 向上找到所属结构体 / typedef | `tests/test_symbols.py::TestFieldLikeTypes.test_cases` |
| TC-symbols-005 | — | 变量名是另一符号的前缀 | 运行 `check` | 要求词边界，不误命中 | `tests/test_symbols.py::TestVariableBoundary.test_extern_name_requires_word_boundary` |
| TC-symbols-006 | — | 规则表结构非法 | 加载规则 | 抛规则错误，消息指出下标与字段 | `tests/test_symbols.py::TestErrorsAndRobustness.test_rule_errors_name_the_index` |
| TC-symbols-007 | — | 规则指向的源文件不存在 | 运行 `check` | 已知缺失符号 FAIL；未知类型 SKIP | `tests/test_symbols.py::TestErrorsAndRobustness.test_missing_source_file_fails_all_its_symbols` |
| TC-symbols-008 | — | 字段名部分为空 | 运行 `check` | 不匹配任何行，给出失败 | `tests/test_symbols.py::TestErrorsAndRobustness.test_empty_field_part_does_not_match_any_line` |
| TC-symbols-009 | — | 源文件是 GBK | 运行 `check` | 能解码并匹配符号 | `tests/test_symbols.py::TestErrorsAndRobustness.test_gbk_source_is_readable` |
| TC-symbols-010 | — | 有 pass / fail / skip | 走命令行 | 退出码 1，`--json-out` 输出 summary 与 results | `tests/test_symbols.py::TestErrorsAndRobustness.test_cli_exit_codes_and_json_out` |
| TC-symbols-011 | — | 未给 `--json-out` | 走命令行 | 不写任何文件 | `tests/test_symbols.py::TestErrorsAndRobustness.test_cli_writes_nothing_without_json_out` |
| TC-symbols-012 | — | 规则错误与结果消息 | 切英文 | 消息有英文版本且不含 CJK | `tests/test_symbols.py::TestMessages.test_rule_and_result_messages_have_english` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
