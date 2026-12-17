# doc_flow 模块详细设计

更新日期：2026-12-16

## 模块概述

`tools/doc_kit/doc_flow.py` 实现 `doc-kit flow` 的轻量产物流程：任务开始时记录当前
任务并重写进度记忆的「正在执行」；收尾前按映射表做确定性检查；通过后写「已执行」
骨架并清除状态。它只判断「产物是否存在、是否在本轮更新」，不判断文档内容质量，
也不阻断任何写入。

## 职责与边界

负责：

- 任务发现：先读 `任务列表/index.md` 的导航表（`TASK-xxx` 行，带需求 / 设计 / 用例 /
  审核 / 计划链接）；没有命中时回落到旧任务目录的 `<N>.<名称>任务.md`。
- 状态文件：`.doc-kit/flow.json` 的原子读写；`start` 记录任务、起点日期与 `base_ref`。
- 改动路径收集：`git diff --name-only <base>` 加 `git status --porcelain -z -uall`；
  非 git 或没有 `base_ref` 时返回 `None`，相关检查降级为提醒。
- 检查项：登记表任务的「正在执行」指向与追溯链（`trace-requirement` / `trace-design` /
  `trace-test_case` / `trace-review` / `trace-plan`）；旧任务文档另查必需标题与索引登记；
  模块设计与修改日志、测试设计模块行、用例执行记录、测试日志、测试报告、未映射改动。
- `flow context <路径>`：按 `flow.modules` 匹配模块，输出任务与关联文档路径。
- 进度记忆写入：`start` 重写「正在执行」并带关联路径；`close` 以「现有最大条目编号 + 1」
  插入带 TASK 编号与关联路径的「已执行」骨架。
- `--json` 机器输出；`--strict` 把提醒升级为错误；`flow.trace_level` 单独控制追溯链级别。

不负责：

- 不实现文档结构规则（`doc_lint.py`）与符号核对（`doc_symbols.py`）。
- 不判断设计是否描述实现、测试是否充分（`doc-kit-audit`）。
- 不在钩子里阻断写入；Stop 钩子只调用 `check_project()` 读取缺口。

## 分片与查询

- `_task_shards()` 读取主索引 `任务列表/index.md` 与 `任务列表/归档/*.md`；归档目录不存在时只看主索引。
- 同一 TASK 编号以主索引为准；只有同一文件内重复才记录 `duplicates`。
- `flow task next-id`：跨主表、归档与旧任务目录取最大编号 + 1。
- `flow task show TASK-xxx`：只输出单条任务，并给出 `位置：<相对文档根的路径>:<行号>` 与
  `原行：<Markdown 原始行>`，避免模型整篇读索引、也不再 grep 找行号。
- `flow task list [--status S] [--module M] [--limit N]`：列出匹配任务。
- `flow task search <关键词>`：按标题与关联路径搜索。
- `flow task compact [--apply]`：清理任务索引中旧的冗余视图（标题取自剖面
  `task_legacy_views`，中英文各自识别）；默认 dry-run，只删视图小节，保留主表、其它
  章节与归档分片，幂等。
- `flow task migrate-index [--apply]`：把旧「按实施顺序」索引迁移成新 9 列导航表，
  旧索引保存为 `历史索引.md`；旧 `tasks/*.md` 一并登记并保留。默认 dry-run。
- 升级时安装器检测到旧索引模板或旧任务文档，会提示上述迁移命令；新格式索引仍含
  冗余视图时会提示 `flow task compact`；`flow task list` 在只有旧任务文档时也会在
  stderr 给出提示。
- 归档阈值（`limits`）：`task_archive_days=90` / `task_archive_keep=100` /
  `progress_archive_keep=30`。已完成任务的完成日期取进度记忆（主文件 + 分片）
  里引用该 TASK 编号的最近条目日期；取不到日期的任务只受数量阈值约束，按编号
  从旧到新移出。主进度记忆「已执行」超过 30 条时，较旧条目按条目日期移入
  `记忆/归档/进度记忆-<年份>.md`（条目为 `记忆/归档/` 分片，编号仍全局递增）。
- `flow progress list [--limit N]`：只读输出「正在执行」「计划执行」与最近 N 条「已执行」标题（默认 10 条，跨主文件与归档分片）；`flow progress show <编号>` 输出单条全文，找不到退出码 2。
- `flow archive [--apply]`（默认 dry-run）同时归档任务索引与进度记忆；归档时
  改写 Markdown 相对链接，并在主索引 / 进度记忆末尾维护 `## 归档` 链接，保证
  doc_lint I01 可达。`flow close` 写条目后自动执行归档；`doc_lint` I03 报阈值
  提醒后，AI 自行运行 `flow archive --apply`，不需要用户手敲归档命令。
- `next_progress_number` 扫描主进度记忆与 `记忆/归档/进度记忆-*.md` 取最大编号 + 1。

## 接口定义

```text
int main(argv=None)
  参数：argv 默认取 sys.argv[1:]
  返回：0 强项全过；1 有强项失败；2 配置 / 输入 / git 状态错误

dict | None discover_task(root, config, number=None)
  参数：项目根、完整配置、任务编号（None 取最大编号）
  返回：{"number", "name", "file", "rel", "path", "line", "raw", "kind", "links"}；
        line 为 1 起的物理行号，raw 为原始 Markdown 行；kind 为 "registry" 或
        "legacy"，links 含 requirement / design / test_case / review / plan
        五个路径（没有为空串）；找不到返回 None

list[str] legacy_task_views(text, prof)
  参数：任务索引文本与语言剖面
  返回：仍含的旧冗余视图三级标题列表（空列表表示没有）

int cmd_task(args)
  参数：args.task_command（next-id / show / list / search / migrate-index / compact）、
        args.apply、args.target
  返回：0 成功；2 配置错误或任务 / 索引缺失

str task_title(task, text)
  参数：旧任务字典与任务文档正文
  返回：H1 去掉「任务 N：」后的标题；取不到时回落到文件名里的名称。
        登记表任务直接使用导航行的标题，不调用本函数。

dict | None load_state(root) / None save_state(root, state) / None clear_state(root)
  参数：项目根；state 为完整状态字典
  返回：读不到或版本不符时 load_state 返回 None

list[str] | None changed_paths(root, base_ref)
  参数：项目根与起点提交（None 表示没有起点）
  返回：相对项目根的改动路径（已跟踪改动 + 未跟踪文件）；非 git 时为 None

list[dict] check_project(root, config, state, task, closing=False)
  参数：项目根、配置、状态、任务字典；closing 保留给收尾检查
  返回：[{id, level, status, path, hint}]，level 为 error / warning

None replace_progress_section(root, config, title, body)
  参数：项目根、配置、章节名、章节正文
  返回：无；找不到章节时返回 False，由调用方转成退出码 2

int next_progress_number(root, config) / bool insert_progress_entry(root, config, entry)
  参数：项目根、配置、已执行条目文本
  返回：下一个可用编号 / 是否写入成功

int cmd_context(args)
  参数：args.path（相对项目根或绝对路径）、args.json、args.target
  返回：0 表示输出成功（含无模块命中）；2 为配置错误

dict task_archive_plan(root, config, today=None) / dict progress_archive_plan(root, config, keep=None, today=None)
  说明：只读计算归档计划；返回含 moved / count / main_text 与路径、阈值字段

int archive_tasks(root, config, apply=False, today=None) / int archive_progress(root, config, apply=False, today=None)
  返回：移动的行数 / 条目数；apply=False 时只计算不写文件

int cmd_archive(args)
  参数：args.apply、args.target
  返回：0 成功（含无需归档）；2 配置错误

int cmd_progress(args)
  参数：args.progress_command（list/show）、args.limit、args.entry、args.target
  返回：0 成功；2 配置错误或找不到进度条目
```

## 数据结构

### 状态文件 `.doc-kit/flow.json`

| 字段 | 含义 |
| --- | --- |
| `version` | 状态格式版本，当前为 1 |
| `task` | 任务编号 |
| `task_doc` | 任务文档相对项目根的路径 |
| `name` | 文件名中的任务名 |
| `title` | 任务文档 H1 中的标题 |
| `started_at` / `start_date` | UTC 起点时间与本地日期；日期用于修改日志比较 |
| `base_ref` | `git rev-parse HEAD` 的结果；非 git 为 `null` |
| `language` | 开始任务时的语言 |

### 任务档位

- 导航表 `档位` 列（旧 9 列表缺列或空单元格按 `full`）决定 `flow check` 的检查范围：
  - `tweak`：任务 + 进度 + 计划文件（`文档` 列）+ 命中的模块设计/修改日志；跳过追溯链外的用例/审核与测试记录/报告检查。
  - `native`：任务 + 进度 + REQ / 设计 / 审核链接（缺失为 error）+ 模块设计/修改日志；改了测试时要求 `用例执行记录` 或 `测试日志` 有起点后的记录（`test-record` error）；跳过测试设计模块行与测试报告。
  - `full`：沿用全部现有检查。
  - `hotfix`：任务 + 进度 + `错误修正` 记录（`文档` 列指向，检查模板章节与 `错误修正/index.md` 登记）；跳过追溯链、模块设计/日志与测试记录/报告。
- 非 `full` 档位改动文件数超过 `flow.escalate_files`（默认 6）或命中多个模块时，`flow check` 报 `tier-hint` warning 提醒评估升级；非法档位报 `task-tier` warning 并按 `full` 处理。
- 档位以导航行是唯一事实源：`flow check` 每次从任务表重新读取档位，改行即可生效；`.doc-kit/flow.json` 不保存档位。

### 检查项 id

`task-document`（仅旧任务文档）、`task-headings`（仅旧任务文档）、`task-index`
（仅旧任务文档）、`progress-in-progress`、`trace-requirement`、`trace-design`、
`trace-test_case`、`trace-review`、`trace-plan`、`module-design:<name>`、
`module-log:<name>`、`test-design:<name>`、`case-log`、`test-log`、`test-report`、
`changes`、`modules`、`unmapped`、`task-tier`、`hotfix-record`、`hotfix-headings`、
`hotfix-index`、`test-record`、`tier-hint`。`task-*`、`progress-in-progress`、`module-*`、
`case-log` 在失败时是 error；`trace-*` 默认 warning（`flow.trace_level=error`
时升级），其余默认 warning。

## 流程

```text
flow start
  ├─ load_config → discover_task（先导航表，再回落旧任务文档）
  ├─ 登记表任务直接用导航行标题；旧任务文档读 H1
  ├─ git rev-parse HEAD 记 base_ref
  ├─ 原子写 .doc-kit/flow.json
  └─ 重写「正在执行」为任务行 + 关联路径 + 关注文件 + 待决策占位

flow check
  ├─ 读状态与任务；找不到任务时记 task-document 失败（仅旧任务文档）
  ├─ 登记表任务：查「正在执行」指向 + trace-* 链接存在性
  ├─ 旧任务文档：另查必需标题与索引登记
  ├─ changed_paths：去掉文档根、.doc-kit/ 与 guard.ignore
  ├─ 命中 flow.modules 的模块 → 设计文件存在 + 修改日志日期 ≥ 起点
  ├─ 改动测试文件 → 用例执行记录必须含起点之后的日期
  └─ 汇总输出；error 失败时退出 1

flow close
  ├─ 先跑 check；有 error 直接退出 1，不改文件
  └─ 通过后取最大条目编号 + 1 插入带 TASK 编号与关联路径的「已执行」骨架，
     删除状态文件

flow context <路径>
  ├─ 路径按 --target 项目根解析
  ├─ 按 flow.modules 匹配模块（fnmatch），用模块设计覆盖任务设计链接
  └─ 输出任务、模块与需求 / 设计 / 用例 / 审核 / 计划路径；--json 给脚本

flow archive [--apply]
  ├─ task_archive_plan：按 90 天 / 100 条挑已完成任务行，链接改写到 归档/<年份>.md
  ├─ progress_archive_plan：保留主文件最近 30 条，旧条目移到 记忆/归档/进度记忆-<年份>.md
  ├─ 默认只打印计划；--apply 写分片、更新主文件与 `## 归档` 链接
  └─ flow close 写「已执行」后自动以 apply 方式执行
```

## 依赖

- Python 标准库：`argparse`、`json`、`os`、`posixpath`、`re`、`sys`、`time`。
- 同目录：`doc_common`（配置、剖面、通配）、`doc_lint`（`git_output`、
  `strip_code`）、`messages`。
- 被 `install.py` 以延迟导入方式路由；被 `doc_hooks.py` 延迟导入以提供 Stop 缺口。
- 只读检查不写状态；写文件只有 `start` 的状态与进度、`close` 的进度条目。

## 测试要点

- `start`：登记表任务与旧任务文档回落、中文 / 英文路径、未知编号、`base_ref`、进度章节重写、关联路径写入。
- `check`：登记表跳过任务标题 / 索引、追溯链 warning 与 `trace_level=error`、模块设计 / 修改日志、用例记录、strict、JSON。
- `context`：按路径匹配模块、无模块提示、JSON 形状。
- `close`：强项失败不写条目；通过后编号接现有最大值；TASK 编号与关联路径写入条目；状态被清除。
- 默认配置：`flow.modules` 为空、`require_report` / `strict` 关闭、`trace_level=warning`。
- 归档：dry-run 不写文件；`--apply` 按 90 天 / 100 条归档任务（含四位以上 TASK 编号、
  链接改写、归档后可查）与进度记忆（主文件 30 条、跨年份分片、链接改写、编号续接）；
  `flow close` 自动归档；`flow archive` 与 `doc_lint` I03 联动。
- 用例：`tests/test_flow.py` 的 `TestArchiveProgress`、`TestArchiveTasks`。
- 仓库映射：每个 `flow.modules` 的设计文件存在且含「修改日志」。
- 用例：`tests/test_flow.py`、`tests/test_hooks.py` 的 `TestStopFlowGaps`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-11 | 1.0.0 | 初版：状态、start / check / close、产物映射检查 |
| 2026-12-11 | 1.0.1 | 收尾条目编号改为现有最大值 + 1 |
| 2026-12-11 | 1.1.0 | 本仓库启用模块映射；Stop 钩子接入只读缺口检查 |
| 2026-12-12 | 1.1.1 | 任务发现改读导航表；新增追溯链检查与 `flow context` |
| 2026-12-14 | 1.1.2 | 编号格式、重复编号告警、legacy 关联行、context --task |
| 2026-12-14 | 1.1.3 | 历史表不计入登记；编号分隔符按语言；context 未知任务报错 |
| 2026-12-14 | 1.2.0 | 任务索引分片、flow task 查询与 migrate-index |
| 2026-12-15 | 1.3.0 | 任务索引 / 进度记忆按阈值自动归档、flow archive、flow close 自动归档 |
| 2026-12-15 | 1.4.0 | flow progress list/show；任务档位列与四档检查（tweak/native/full/hotfix）；归档 10 列迁移 |
| 2026-12-16 | 1.5.0 | 任务索引模板单视图化；flow task compact 清理旧视图；show 输出位置与原行 |
