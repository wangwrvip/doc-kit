# tools/doc_kit/doc_hooks.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`tools/doc_kit/doc_hooks.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与钩子行为测试；记录 3 个低等问题；后续已修复（见文末） |

## 检查范围

覆盖五个事件（SessionStart、UserPromptSubmit、PostToolUse、PreCompact、Stop）、
`selftest` / `skip-once` / `guard-on` 子命令、stdin 读取上限、项目根解析、轮次状态、
fail-open 路径、session-start 注入与经验指针。不覆盖 `doc_flow` 的缺口计算细节与
`install.py` 的钩子命令生成。

## 检查方法

- 通读 `tools/doc_kit/doc_hooks.py`，对照 G1–G8 与项目 Python 约束。
- 运行 `python3 -m unittest tests.test_hooks -v`（全部通过）。
- 运行 `python3 tools/doc_kit/doc_hooks.py selftest`（本机输出一行运行条件）。
- 重点核对：所有入口是否 fail-open、stdin 最多等 2 秒、状态目录是否可逃逸、
  session-start 的 20 行 / 200 字符 / 1200 字符上限、经验指针是否计入上限、Stop 是否
  只拦一次。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

（无）

## 低

### L1 session-start 的任务指针只认 `tasks/*.md`（低）【已修复】

- 位置：`tools/doc_kit/doc_hooks.py:1034`，`_task_doc_from_text()`。
- 现象：正则只匹配包含 `tasks/` 且以 `.md` 结尾的路径。新模型的任务在
  `任务列表/index.md` 的导航行里，没有任务文档时指针行会显示「见进度记忆」。
- 影响：登记表任务的会话启动指针不够具体；用户可以接受，但与新模型不完全一致。
- 建议：额外识别「正在执行」里的 `TASK-xxx`，把指针指向任务导航表或计划。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L2 经验指针依赖 `doc_lint._find_chapter` 私有函数（低）【已修复】

- 位置：`tools/doc_kit/doc_hooks.py:1094`。
- 现象：钩子直接调用 `doc_lint` 的下划线私有函数做章节前缀查找，跨模块耦合到 lint
  的内部实现。
- 影响：`doc_lint._find_chapter` 改名或改签名时，钩子会在运行期出错；目前由钩子的
  顶层异常捕获兜底为放行。
- 建议：把前缀章节查找提升为 `doc_lint` 的公开函数，或在 `doc_hooks` 里实现一个
  小helper。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L3 经验匹配的双字 / 词重叠会产生误命中（低）【已修复】

- 位置：`tools/doc_kit/doc_hooks.py:1049`，`_matches_trigger()`。
- 现象：中文按相邻两字切片、英文按长度 ≥3 的词匹配，能覆盖「登录鉴权」对「登录验证码」
  这类部分重合，但也可能因常见词（如「设计」）命中不相关的路由行。
- 影响：会话启动多注入一条经验指针；只是提示，不参与门禁。
- 建议：保留双字匹配，但排除停用词（如「设计」「任务」「文档」）或要求至少两个
  片段同时命中。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

（无。本轮只记录，未改代码；修复后需复跑 `tests/test_hooks.py` 与 `doc_lint`。）

## 已核实可接受（不列为问题）

- 所有事件入口都在顶层 `except Exception` 之内；读不到输入、配置损坏、解释器探测
  失败都静默退出 0。
- `_read_stdin_payload` 最多等 2 秒；不是文本流或不允许重配时保持原样。
- session-start 的经验指针计入 20 行与 1200 字符预算；无命中时不插入，旧输出不变。
- Stop 守卫只拦一次；有 flow 状态时只把缺口并入提示，不新增阻断类型。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | 指针识别 TASK 编号；`TestSessionStart.test_pointer_carries_registry_task_id` |
| L2 | 公开 doc_lint.find_chapter；`TestFindChapterPublic.test_find_chapter_is_public` |
| L3 | 停用词过滤；`TestSessionStartExperience.test_generic_trigger_is_ignored` |

## 追加问题（2026-12-14 复核）

### M2 session-start 任务指针扫描整份进度记忆（中）【已修复】

- 位置：`tools/doc_kit/doc_hooks.py:1181-1194`，`_session_start()`。
- 现象：任务指针收到整份进度记忆，而不是「正在执行」正文；「正在执行」为空时仍会从
  「已执行」抓到旧 `TASK-xxx` / `tasks/*.md`。
- 影响：恢复工作时指向错误的旧任务。
- 用户决策：已修复。先计算「正在执行」正文再取指针；回归用例
  `TestSessionStart.test_pointer_ignores_task_ids_in_completed_section`。

## 复核 nit（2026-12-14）

### N1 `_TASK_ID_RE` 的 `\b` 不认 CJK 边界（低）【已修复】

- 位置：`tools/doc_kit/doc_hooks.py:1033`，`_TASK_ID_RE`。
- 现象：CJK 也是 `\w`，`TASK-001登录验证码` 这种没有 ASCII 边界的写法匹配不到，指针会
  回落成「见进度记忆」。
- 用户决策：已修复。改用前后 lookaround
  `(?<![A-Za-z0-9])TASK-\d{3,}(?![A-Za-z0-9])`；回归用例
  `TestSessionStart.test_pointer_recognizes_task_id_without_ascii_boundary`。

