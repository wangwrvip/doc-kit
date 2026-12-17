# tools/doc_kit/doc_common.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`tools/doc_kit/doc_common.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与模块测试；记录 1 个中等问题、1 个低等问题 |
| 2026-12-14 | 已修复 M1 | `profile()` 的嵌套表头改为只读映射；新增回归用例 |
| 2026-12-16 | 已完成 | TASK-020 复核：剖面新增 `task_legacy_views`（中英文对称）；无新增问题 |

## 检查范围

覆盖配置读取与校验（`load_config` / `deep_merge`）、语言剖面与骨架清单、路径归一化
（`to_posix` / `rel_posix` / `docs_root`）、排除项匹配（`is_excluded` / `_glob_regex` /
`fnmatch_path`）、容错读文本（`read_text`）与文档发现（`iter_md_files`）。
不覆盖：`install.py` 对配置的二次合并、`doc_lint` / `doc_flow` 的调用方行为。

## 检查方法

- 通读 `tools/doc_kit/doc_common.py` 全文，对照 G1–G8 与项目 Python 约束（3.8+、只用
  标准库、剖面驱动、路径不写死中文）。
- 运行模块测试：`python3 -m unittest tests.test_common -v`（全部通过）。
- 运行文档自检：`python3 tools/doc_kit/doc_lint.py`（0 error / 0 warning）。
- 重点核对：配置非法类型的覆盖、路径是否可能写出项目、`read_text` 的错误处理、中英
  剖面键是否对称、运行时字符串是否残留写死中文。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

### M1 `profile()` 浅拷贝暴露嵌套表头字典（中）【已修复】

- 位置：`tools/doc_kit/doc_common.py:286`，`profile()`；嵌套值在 `:164` 与 `:247`。
- 现象：`return dict(_PROFILES[language])` 只复制顶层。`task_registry_headers` 是嵌套
  `dict`，调用方原地修改会污染模块级剖面；`empty_link_cells` 是元组，不受影响。
- 影响：同进程内后续 `profile()` 调用会读到被改过的表头映射，`doc_flow` 的登记表解析
  可能随之漂移。当前调用方都只读，属于潜在问题。
- 建议：返回深拷贝；或把 `task_registry_headers` 改成不可变结构（如
  `types.MappingProxyType` 或元组对），让浅拷贝重新安全。
- 用户决策：已修复。`task_registry_headers` 改用 `types.MappingProxyType`，浅拷贝
  后嵌套映射仍只读；回归用例
  `tests/test_common.py::TestLanguageProfile.test_profile_nested_mapping_is_read_only`。

## 低

### L1 `load_config()` 不校验 `flow` 段类型（低）【已修复】

- 位置：`tools/doc_kit/doc_common.py:393-496`，`load_config()`。
- 现象：已校验 `rules` / `limits` / `guard` / `docs_root` / `exclude` /
  `memory_keywords`，但没有校验 `flow.modules` / `flow.test_paths` /
  `flow.trace_level`。`doc_flow` 用 `isinstance` 做了防御，但 `test_paths` 若是字符串会
  被逐字符迭代，`trace_level` 的非法值会静默回落为 warning。
- 影响：配置写错时不报错，检查行为可能悄悄偏离预期。
- 建议：在 `load_config()` 增加 `flow` 段的类型校验，至少保证 `modules` / `test_paths`
  是列表、`trace_level` 只能是 `warning` / `error`。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

- M1：`python3 -m unittest tests.test_common.TestLanguageProfile.test_profile_nested_mapping_is_read_only -v` 先失败后通过；复跑 `tests.test_common` 全绿。

## 已核实可接受（不列为问题）

- `read_text` 读不出或解码失败返回 `None`：调用方按「无法检查」降级，符合容错设计。
- `docs_root` 对绝对路径原样使用：`load_config` 已校验 `docs_root` 为非空字符串；
  跨盘符由调用方与 `rel_posix` 处理。
- `_glob_regex` 的 `lru_cache` 无上限：模式来自配置文件，数量有限；命令行进程生命周期
  短，不构成内存风险。
- 骨架清单用元组保存：调用方无法原地修改，符合「剖面值不可变」的既有约定。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | load_config() 增加 flow 段类型校验；`TestConfig.test_bad_flow_types_raise_config_error` |

## 复核 nit（2026-12-14）

### N1 flow.modules[].paths 未校验（低）【已修复】

- 位置：`tools/doc_kit/doc_common.py:484-495`，`load_config()`。
- 现象：模块项不是对象、`paths` 写成字符串或含非字符串时不会被拦下；字符串会被逐字符
  迭代，非字符串会让 `fnmatch_path` 抛 TypeError。
- 用户决策：已修复。校验每项是对象、`paths` 是字符串列表；回归用例
  `TestConfig.test_bad_flow_types_raise_config_error`。

## 复核记录（2026-12-16，TASK-020 / REQ-003）

- 范围：中文 / 英文剖面新增 `task_legacy_views`（三级标题元组），供 `flow task compact`
  与安装器升级提示识别旧视图；仅旧任务索引标题，无新增路径或正则。
- 核对：中英文键集合一致、元组不可变；中文剖面字符串已登记 i18n 白名单；英文剖面无 CJK。
- 回归：`python3 -m unittest tests.test_common -v` 通过；全量 721 通过 / 2 跳过。
- 结论：无新增高 / 中 / 低问题。

