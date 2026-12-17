# doc-kit 使用速查

更新日期：2026-12-16
适用版本：doc-kit 1.5.0

一句话：**装进项目 → `/doc-kit-init` 一次 → 日常只记两个 skill：`doc-kit-task` 开工、
`doc-kit-sync` 收尾。**

> **1.1.2 与 1.1.1 相比，日常流程和文档结构不变**；使用上能感知的变化：
>
> - 重复 TASK 编号：`flow start` 告警，`flow check` 出现 `duplicate-task` warning，保留第一行。
> - `flow context` 支持 `--task N`，有 flow 状态时也能指定任务。
> - `flow` 段配置类型写错会直接报配置错误，不再静默降级。
> - 升级迁移按 Markdown 链接识别需求分析入口（支持锚点 / URL 编码），标题跟随根索引语言。
> - `doc_symbols` 拒绝项目外源文件；非 UTF-8 / GBK 源文件按「读不出」报错。

## 1. 安装与初始化

```sh
# 作为命令行工具
pipx install git+https://github.com/wangwrvip/doc-kit.git
cd <项目>
doc-kit init

# 或从源码目录
python3 /path/to/doc-kit/install.py --target <项目>
```

装完在项目里启动 `claude`，执行一次 `/doc-kit-init`。它会读仓库证据，问最多两轮、
每轮四个问题，然后填写：项目约定区、`CLAUDE.md` 补充区、符号规则表、存量基线。

常用选项：

| 选项 | 作用 |
| --- | --- |
| `--preset c-cpp-embedded` | 安装可选预设；默认不装 |
| `--hooks off` | 不装五个钩子 |
| `--settings local` | 钩子写入 `.claude/settings.local.json`，不入库 |
| `--dry-run` | 只打印计划，不写文件 |
| `--language en` | 安装英文资产，文档根默认 `docs/` |

## 2. 日常闭环

| 阶段 | 你说 | skill 自动做什么 | 你要做什么 |
| --- | --- | --- | --- |
| 开工 | 「把这个需求写成任务，现在开始做」 | 在 `任务列表/index.md` 登记 `TASK-xxx`；必要时建 `需求分析/REQ-xxx.md`；确认后运行 `flow start` | 确认需求边界与是否现在开工 |
| 开发 | —— | —— | 先改设计 / 文档，再改代码；写测试；可复用经验用 `doc-kit-memory` |
| 收尾 | 「同步进度」 | `flow check` → 按缺口补文档 → `flow close` 写带 TASK 编号的「已执行」条目 → `doc_lint` | 补结论与验证，确认设计与索引已同步 |

- 只说「先记个任务」不会 `flow start`；确认开工时再跑。
- 没有 flow 状态也能收尾：`doc-kit-sync` 直接重写「正在执行」并在「已执行」补条目。
- 任务收尾优先用 `flow close`：它先检查产物，通过后自动写入条目骨架。

## 3. 五类文档与追溯链

任务层只有两份东西：`任务列表/index.md` 的导航表与 `记忆/进度记忆.md` 的总账。
其余事实各自独立：

| 文档 | 位置 | 回答什么 |
| --- | --- | --- |
| 需求 | `需求分析/REQ-xxx.md` + `需求分析/index.md` 总表 | 为什么做、验收标准 |
| 任务 | 任务导航行 + 进度记忆总账 | 谁在做、进展到哪 |
| 设计 | `详细设计/<模块>/README.md` | 模块怎么实现 |
| 用例 | `详细设计/测试设计/用例/<模块>.md` | 怎么验证 |
| 测试结果 | `测试记录/` | 跑过什么、结果如何 |
| 代码审核 | `代码检查/` | 审查范围、问题与结论 |

追溯链：`REQ → TASK → 设计 / 用例 / 审核`。导航行的关联列写相对文档根的纯文本
路径；若用 Markdown 链接，按 `任务列表/` 目录解析，用 `../` 指回文档根。
旧格式的 `任务列表/tasks/*.md` 保留为历史，`flow` 找不到导航行时自动回落。

任务导航表带 `档位` 列（取值 `tweak` / `native` / `full` / `hotfix`，旧表缺列按 `full` 处理）：
建任务时 `doc-kit-task` 先分析需求与影响范围、推荐档位并说明理由，用户用选择菜单确认或改选。
`tweak` 写任务计划简短说明；`native` 需要 REQ、设计与代码审核（改测试时补最小执行记录）；
`full` 走完整追溯链；`hotfix` 写入错误修正文档与回归证据。执行中命中跨模块/新能力/
接口/架构变化等升级信号时暂停，让用户选择继续或升级 full。

任务索引与进度记忆按明确阈值自动归档（配置在 `tools/doc_kit/config.json` 的 `limits`）：

- 任务索引：已完成任务早于 90 天或主表超过 100 条时，把最旧已完成任务移到
  `任务列表/归档/<年份>.md`（`task_archive_days` / `task_archive_keep`）。
- 进度记忆：主文件保留最近 30 条，更早条目移到 `记忆/归档/进度记忆-<年份>.md`
  （`progress_archive_keep`）。
- 触发方式：`flow close` 收尾时自动归档；`doc_lint` 报 I03（归档阈值）时，AI 自行运行
  `doc-kit flow archive --apply`，不需要用户手敲归档命令。
- 归档后 `flow task show|list|search` 与 `flow` 跨主表、归档分片查询，模型不需要整篇读索引。
- 任务索引模板已改为单视图：查任务用 `doc-kit flow task show|list|search`，不要 grep 或
  整篇读 `任务列表/index.md`；`flow task show` 会输出 `位置：路径:行号` 与原始行，改行
  只按该行处理。旧索引仍有三视图时，升级提示或运行 `flow task compact [--apply]` 清理。

## 4. 常用命令

```sh
doc-kit flow start --task 3               # 开工，记录起点并切「正在执行」
doc-kit flow check                        # 检查产物
doc-kit flow check --strict --json        # 提醒升级为错误 / 机器输出
doc-kit flow close                        # 检查通过后写「已执行」骨架
doc-kit flow context src/auth/login.py [--task N]  # 改这个模块前该读哪些文档
doc-kit flow task next-id                 # 下一个 TASK 编号（大项目用）
doc-kit flow task show TASK-123           # 只读单条任务（含位置与原始行）
doc-kit flow task list --status 进行中    # 列出匹配任务
doc-kit flow task search 关键词           # 按标题 / 关联路径搜索
doc-kit flow task compact                 # 清理旧索引冗余视图计划（默认 dry-run）
doc-kit flow task compact --apply         # 执行清理：删除按实施顺序/按模块/按阶段视图
doc-kit flow task migrate-index           # 旧索引迁移计划（默认 dry-run）
doc-kit flow task migrate-index --apply   # 执行迁移；旧索引存为 `历史索引.md`
doc-kit flow progress list --limit 10     # 查看正在执行/计划与最近已执行标题
doc-kit flow progress show 61             # 查看某条进度条目全文
doc-kit flow archive                      # 查看待归档计划（默认 dry-run）
doc-kit flow archive --apply              # 按阈值归档任务索引与进度记忆（AI 自动执行）

python3 tools/doc_kit/doc_lint.py         # 文档结构检查，要求 0 error / 0 warning
python3 tools/doc_kit/doc_symbols.py      # 文档声明的符号核对
doc-kit status                            # 版本与安装状态
doc-kit doctor                            # 安装健康检查
```

从源码目录使用时，把 `doc-kit flow ...` 换成 `python3 install.py flow ...`。

`flow` 检查级别：

| 检查 | 默认级别 | 说明 |
| --- | --- | --- |
| 任务导航行、「正在执行」 | 强 | 始终检查 |
| 模块设计与修改日志 | 强 | 改动命中 `flow.modules` |
| 用例执行记录 | 强 | 本轮改过测试文件 |
| 需求 / 设计 / 用例 / 审核链接 | 提醒 | `flow.trace_level=error` 可升级 |
| 测试设计、测试日志、测试报告 | 提醒 | 对应产物存在时 |

## 5. 升级与迁移

重复执行安装命令即可：

```sh
doc-kit upgrade        # 或 python3 install.py --target <项目>
```

1.1.1 / 1.1.2 的升级行为：

- 只新增缺失骨架（需求分析、用例模板等），不改已有任务 / 设计正文。
- 根 `index.md` 缺少需求分析链接时，会在末尾幂等追加一段，避免 `doc_lint` 报 I01。
- 1.1.2 起，需求分析链接按 Markdown 链接解析（支持锚点 / URL 编码）；追加段标题跟随
  根索引语言（中文索引用 `## 需求分析`，英文索引用 `## Requirements`）。
- 升级发现旧任务索引模板或 `tasks/*.md` 时，安装器会提示迁移入口；运行
  `doc-kit flow task migrate-index` 查看计划，`--apply` 执行。旧索引保存为
  `历史索引.md`，旧任务文档保留在 `tasks/`。
- 旧 `tasks/*.md` 继续可读；`flow` 保留回落。
- 交互式安装（真实终端）的语言、覆盖、superpowers、CodeGraph 选择统一为终端单选菜单（↑/↓ + Enter，数字键快捷）；非交互走默认。
- 升级后跑一次 `doc-kit status` 与 `doc_lint` 确认。

## 6. 最小示例

```text
你：把「登录页加验证码」写成任务，现在开始做
Claude：doc-kit-task → 建 REQ-001 / 登记 TASK-003 → flow start
        → 「正在执行」出现 TASK-003 与需求 / 设计 / 用例 / 审核路径

（改设计、写代码、补测试）

你：同步进度
Claude：doc-kit-sync → flow check → 补缺口 → flow close
        → 「已执行」新增带 TASK-003 与关联路径的条目 → doc_lint
```

## 7. 常见问题

| 现象 | 处理 |
| --- | --- |
| `flow start` 找不到任务 | 先在 `任务列表/index.md` 导航表登记 `TASK-xxx`；或确认旧任务文档编号 |
| `flow check` 报 `trace-*` | 导航行的链接文件不存在；补文档或把空项写 `—` |
| `flow check` 报 `duplicate-task` | 导航表里有重复 TASK 编号；保留第一行并提示，删掉重复行 |
| `flow` 配置加载报错 | 检查 `flow.modules` / `flow.test_paths` 是否为列表、`flow.trace_level` 是否为 warning / error |
| `doc_symbols` 报源文件在项目根之外 | 规则里的 `file` 不能指向项目外；改回项目内路径 |
| `doc_lint` 报 I01 | 新文档没有从 `index.md`（或所在目录索引）链接到 |
| 钩子没反应 | 先跑 `doc-kit doctor`；临时关闭用 `DOC_KIT_HOOKS=off` |
| 不想自动提交 | 套件不会自动提交；提交必须由用户允许 |
| 想换文档根 | 用 `--migrate-docs-root`，不要直接改 `docs_root` |

## 8. 关闭钩子与自举

```sh
# 临时关闭
DOC_KIT_HOOKS=off

# 项目配置关闭
# tools/doc_kit/config.json: "hooks": {"enabled": false}

# 移除钩子条目
python3 install.py --target . --hooks off
```

套件仓库自身是自举项目：`python3 install.py --target .` 只登记哈希，不重写套件文件。
修改套件后跑全量测试 `python3 -m unittest discover -s tests` 与 `doc_lint`。
