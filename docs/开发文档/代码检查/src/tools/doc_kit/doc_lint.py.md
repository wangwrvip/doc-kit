# tools/doc_kit/doc_lint.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`tools/doc_kit/doc_lint.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与中英文规则测试；记录 2 个低等问题；后续已修复（见文末） |

## 检查范围

覆盖规则框架与 20 条规则（S01–S03、I01/I02、L01/L02、M01–M09、C01/C02、T01）、代码块
与行内代码剥离、标题与链接解析、基线读写、`--staged` 与命令行退出码。不覆盖
`doc_common` 的配置读取与 `install.py` 的调用方式。

## 检查方法

- 通读 `tools/doc_kit/doc_lint.py`，对照 G1–G8 与项目 Python 约束。
- 运行 `python3 -m unittest tests.test_lint tests.test_lint_en -v`（全部通过）。
- 运行 `python3 tools/doc_kit/doc_lint.py`（0 error / 0 warning）。
- 重点核对：规则函数的确定性、正则边界、`strip_code` 是否保持行号、I01 的可达性
  计算、I02 的行宽与全文预算、L01 的锚点与 URL 解码、基线读写与 CLI 错误处理。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

（无）

## 低

### L1 `git_output` 没有超时（低）【已修复】

- 位置：`tools/doc_kit/doc_lint.py:1080-1084`，`git_output()`。
- 现象：`subprocess.run` 未设置 `timeout`。git 在索引锁、网络文件系统或凭证提示下可能
  长时间不返回；PostToolUse 钩子外层有超时，但命令行 `doc_lint.py` 会一直等待。
- 影响：极端情况下 CLI 挂起；钩子侧由外层超时兜底，影响有限。
- 建议：给 `subprocess.run` 加一个可配置超时（如 10 秒），超时按「命令失败」处理并让
  调用方降级。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L2 I02 的全文预算漏掉 `TASK-` 数据行（低）【已修复】

- 位置：`tools/doc_kit/doc_lint.py:1372-1375`，`_i02()`。
- 现象：行宽检查会跳过 `| TASK-` 数据行，但 `total = sum(lengths)` 用的是过滤后的
  列表，全文 20000 字符预算也不再把 TASK 行计入。大量长 TASK 行可以绕过全文预算。
- 影响：任务导航表可能无限增长而不触发 I02；行宽本身已被有意豁免，全文预算应保留。
- 建议：行宽用过滤后的列表，全文预算用全部行长度（未过滤）。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

（无。本轮只记录，未改代码；修复后需复跑 `tests/test_lint.py`、`tests/test_lint_en.py`
与 `doc_lint`。）

## 已核实可接受（不列为问题）

- 规则函数只读文件与配置、不写文件；写操作集中在基线命令与 CLI，职责清晰。
- `strip_code` 用等长空格替换，保持行号与列号不变；测试已覆盖围栏、行内代码与未闭合
  围栏。
- `linked_files` 对文档根外、非 `.md`、排除项目标一律丢弃；I01 不会因外部链接误报。
- L01 先做 URL 解码与锚点切分，再判断存在性；含空格但未加尖括号的目标单独提示。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | git_output 增加 10 秒超时；`TestGitTimeout.test_git_timeout_returns_failure_code` |
| L2 | I02 全文预算改用全部行；`TestI02` 的 TASK 行预算用例 |
