# doc_common 测试用例

| 属性 | 值 |
| --- | --- |
| 模块 | `tools/doc_kit/doc_common.py` |
| 关联设计 | `详细设计/doc_common/README.md` |
| 更新日期 | 2026-12-14 |

## 用例清单

| 编号 | 关联需求 | 前置条件 | 步骤 | 预期 | 自动化 |
| --- | --- | --- | --- | --- | --- |
| TC-common-001 | — | 临时项目没有 config.json | 调用 `load_config()` | 返回默认配置，语言为 zh，`flow.modules` 为空 | `tests/test_common.py::TestConfig.test_defaults_when_file_missing` |
| TC-common-002 | — | 默认配置已知 | 用覆盖值调用 `deep_merge` / `load_config` | 覆盖值生效，`DEFAULT_CONFIG` 不被修改 | `tests/test_common.py::TestConfig.test_override_merges_without_mutating_defaults` |
| TC-common-003 | — | config.json 不是合法 JSON | 调用 `load_config()` | 抛 `ConfigError`，消息带路径 | `tests/test_common.py::TestConfig.test_invalid_json_raises_config_error` |
| TC-common-004 | — | rules 里有非法级别 | 调用 `load_config()` | 抛 `ConfigError` | `tests/test_common.py::TestConfig.test_bad_rule_level_raises_config_error` |
| TC-common-005 | — | limits 不是对象 | 调用 `load_config()` | 抛 `ConfigError` | `tests/test_common.py::TestConfig.test_non_object_limits_raises_config_error` |
| TC-common-006 | — | 已知 limit 不是正整数 | 调用 `load_config()` | 抛 `ConfigError`（测试覆盖字符串值） | `tests/test_common.py::TestConfig.test_non_integer_limit_raises_config_error` |
| TC-common-007 | — | docs_root / exclude / memory_keywords 类型错误 | 调用 `load_config()` | 抛 `ConfigError` | `tests/test_common.py::TestConfig.test_wrongly_typed_config_values_raise_config_error` |
| TC-common-008 | — | 显式给出配置文件路径 | 调用 `load_config(project, path)` | 读该文件（测试覆盖绝对路径） | `tests/test_common.py::TestConfig.test_explicit_config_file` |
| TC-common-009 | — | 任意路径 | 调用 `to_posix` 与 `rel_posix` | 反斜杠归一；不在基准下的路径返回 None | `tests/test_common.py::TestPaths.test_to_posix_and_rel_posix` |
| TC-common-010 | — | 任意项目根 | 调用 `docs_root` | 返回绝对路径；相对 docs_root 按项目根解释 | `tests/test_common.py::TestPaths.test_docs_root_is_absolute` |
| TC-common-011 | — | 含模板、资料、草稿本的路径 | 调用 `is_excluded` | 模板前缀与内置排除项命中；普通文档不命中 | `tests/test_common.py::TestPaths.test_is_excluded` |
| TC-common-012 | — | 文件含 BOM / CRLF / 非法 UTF-8 | 调用 `read_text` | BOM 去掉、换行归一；坏字节返回 None | `tests/test_common.py::TestPaths.test_read_text_tolerates_bom_crlf_and_reports_bad_bytes` |
| TC-common-013 | — | 文档树含被排除目录 | 调用 `iter_md_files` | 排除项跳过、整体排除的目录剪枝、结果排序 | `tests/test_common.py::TestPaths.test_iter_md_files_skips_excluded_and_sorts` |
| TC-common-014 | — | 中文与英文骨架清单 | 调用 `skeleton_files` | 路径唯一、用 `/`、含全部骨架 | `tests/test_common.py::TestSkeletonFiles.test_unique_posix_and_complete` |
| TC-common-015 | — | 语言剖面 | 调用 `profile("zh")` / `profile("en")` | 键集合一致，未知语言抛 `ValueError` | `tests/test_common.py::TestLanguageProfile.test_profiles_have_same_keys_and_reject_unknown_language` |
| TC-common-016 | — | 仓库全部 Python 文件 | 用 3.8 语法解析 | 全部可解析 | `tests/test_common.py::TestCompat.test_all_python_files_parse_as_py38` |
| TC-common-017 | — | flow.escalate_files 非法值 / 剖面新键 | 调用 `load_config` 与 `profile` | 非正整数报配置错误；含 tier 与 bugfix 键 | `tests/test_common.py::TestConfig.test_bad_flow_types_raise_config_error` |

## 维护规则

- 每个模块一份，TC 编号在本文件内递增；跨模块用例放主模块并注明。
- 关联需求写 `REQ-xxx`；纯重构 / 杂务写 `—`。
- 「自动化」写具体测试文件与用例名，便于在用例执行记录里回填结果。
