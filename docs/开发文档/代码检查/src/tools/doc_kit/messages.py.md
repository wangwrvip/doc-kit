# tools/doc_kit/messages.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`tools/doc_kit/messages.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与双语目录测试；记录 2 个低等问题；后续已修复（见文末） |
| 2026-12-16 | 已完成 | TASK-020 复核：新增 location/raw_row/compact 与安装器视图提示消息；无新增问题 |

## 检查范围

覆盖消息目录 `MESSAGES` 的键覆盖、`t()` 的渲染与语言回落、语言常量、中英文资产树
对齐、英文正文无 CJK、运行时字符串白名单。不覆盖各调用点是否传对参数（由各模块测试
与运行期兜底）。

## 检查方法

- 通读 `tools/doc_kit/messages.py`，对照 G1–G8 与项目 Python 约束。
- 运行 `python3 -m unittest tests.test_messages tests.test_i18n -v`（全部通过）。
- 运行 `python3 tools/doc_kit/doc_lint.py`（0 error / 0 warning）。
- 重点核对：每个键的 zh / en 是否非空、占位符是否与调用点一致、英文是否残留 CJK、
  白名单是否过期。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

（无）

## 低

### L1 重复键在字典字面量里静默丢失（低）【已修复】

- 位置：`tools/doc_kit/messages.py:22`，`MESSAGES = {`。
- 现象：Python 字典字面量遇到重复键时后者覆盖前者，不报错。`MESSAGES` 是上百行的大
  字面量，复制粘贴新增消息时可能重复一个键，测试遍历的是已经合并后的字典，发现不了。
- 影响：被覆盖的那条文案永远不会被使用；如果两条的占位符不同，调用点还可能渲染失败。
- 建议：增加一个 AST 检查，统计字典字面量里的键出现次数，重复即失败。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L2 `t()` 不校验占位符与调用参数是否匹配（低）【已修复】

- 位置：`tools/doc_kit/messages.py:991-1003`，`t()`。
- 现象：`template % kwargs if kwargs else template` 直接做 `%` 渲染。缺少模板所需键会抛
  `KeyError`；多余键会被 mapping 格式化忽略，不会报错；没有 kwargs 时模板原样返回，
  占位符不会被检查。钩子有 fail-open 兜底，但 CLI 调用点可能在缺键时崩溃。
- 影响：文案改动与调用点不同步时，问题在运行期才暴露（缺键 `KeyError`，或占位符原样输出）。
- 建议：增加一个测试或启动期校验，检查每个模板的占位符集合与调用点传参一致。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

（无。本轮只记录，未改代码；修复后需复跑 `tests/test_messages.py`、`tests/test_i18n.py`
与 `doc_lint`。）

## 已核实可接受（不列为问题）

- 每个键同时有 zh / en 非空值；英文值不含 CJK，由测试逐项检查。
- 未知语言回落到中文；未知键抛 `KeyError`，调用点按编程错误处理。
- 运行时 CJK 白名单逐值登记理由；代码里不再出现的条目会被测试要求删除。
- 中英文资产树按语言剖面一一对应；英文正文与运行时字符串的 CJK 由 AST / 文本扫描
  双重检查。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | AST 重复键守护；`TestMessages.test_no_duplicate_keys_in_messages_literal` |
| L2 | t() 格式化错误带 key；`TestMessages.test_format_error_names_the_key` |

## 复核记录（2026-12-16，TASK-020 / REQ-003）

- 范围：新增 `flow.task.location` / `flow.task.raw_row` / `flow.task.compact_*` 与
  `install.msg.legacy_task_views` 中英文模板。
- 核对：每个新键同时有 zh / en 非空值，英文无 CJK；占位符与调用点一致；中文运行时
  字符串仅出现在本模块与 allowlist。
- 回归：`python3 -m unittest tests.test_messages tests.test_i18n -v` 通过；全量
  721 通过 / 2 跳过。
- 结论：无新增高 / 中 / 低问题。
