# doc-kit：可移植的「文档驱动开发」套件

[![test](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml/badge.svg)](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/wangwrvip/doc-kit)](https://github.com/wangwrvip/doc-kit/releases)
[![License-MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![python-3.8](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)

[English](README.en.md)

把一套规则、文档骨架、记忆、skills 与检查脚本装进任意项目，让 Claude Code 按「文档优先、
及时记录、脚本自检」的方式工作，并在不同项目间保持一致。

## 是什么

doc-kit 解决 AI 编码时的约定漂移与上下文断档：规则集中在 `AGENTS.md` 核心块，项目只填
自己的约定；事实按需求、设计、用例、测试记录、代码审核分开保存，任务层只做导航；检查
交给脚本，钩子只兜底最容易漏的几件事。

## 安装

前提：Python 3.8+，只依赖标准库。Linux 与 macOS 直接用系统 shell；Windows 需要 Git Bash。

```sh
pipx install git+https://github.com/wangwrvip/doc-kit.git
cd <项目>
doc-kit init            # 装到当前目录，等价于 --target .
# 也可直接运行源码：python3 install.py --target <项目>
```

装完启动 `claude`，第一次执行 `/doc-kit-init`：它按仓库证据用最多两轮问题确认平台、构建
与测试命令、设计文档现状与历史任务，填写项目约定区、`CLAUDE.md` 补充区、符号规则表与存量基线。

交互式安装用终端单选菜单选择语言、是否覆盖项目改过的文件、是否安装 superpowers / CodeGraph
（↑/↓ + Enter，数字键快捷）；非交互或 `--yes` 用默认值。

常用选项：`--target DIR`、`--docs-root PATH`、`--preset c-cpp-embedded,windows-powershell|none`、
`--hooks on|off`、`--settings project|local`（`--settings local` 写入不入库的设置）、
`--python-cmd CMD`（固定钩子解释器）、`--force`、`--dry-run`、`--uninstall`、`--yes`。
`doc-kit init` / `doc-kit upgrade` 都是装到当前目录；重复执行同一命令即为升级。

## 装了什么

```text
AGENTS.md / CLAUDE.md        通用核心块 + 项目约定区；CLAUDE.md 引用规则与项目补充
.claude/skills/doc-kit-*/    12 个 skill
.claude/settings.json        5 个钩子（可用 --hooks off 或 DOC_KIT_HOOKS=off 关闭）
tools/doc_kit/               doc_lint.py、doc_symbols.py、doc_flow.py、config.json、清单
docs/开发文档/               27 项文档骨架（只补缺失文件，不覆盖已有内容）
```

升级时按 `kit_manifest.json` 的 SHA-256 比对：项目改过的文件保留并警告，`--force` 才覆盖；
骨架只补缺失，规则只替换通用核心块。

12 个 skills：`doc-kit-init`（初始化约定）、`doc-kit-sync`（收尾同步）、`doc-kit-memory`
（记经验/用户设定）、`doc-kit-organize`（整理记忆）、`doc-kit-check`（代码检查）、
`doc-kit-audit`（文档审核）、`doc-kit-task`（建任务/错误修正，分析并推荐任务档位）、
`doc-kit-plan`（任务与计划双向链接）、`doc-kit-resume`（恢复会话）、`doc-kit-i18n`
（中英资产同步）、`doc-kit-triage`（分流 lint 发现）、`doc-kit-release`（发版）。

5 个钩子均 fail-open：SessionStart 注入「正在执行」摘要；UserPromptSubmit 识别临时任务与
「上下文不足」；PostToolUse 写完文档即跑单文件 lint；PreCompact 提醒写回进度；Stop 在改了
代码却未更新进度记忆时提醒一次，并做只读 `flow` 检查。

## 使用流程：从开工到收尾

装好并完成 `/doc-kit-init` 后，日常记住两个 skill：**开工 `doc-kit-task`、收尾 `doc-kit-sync`**。
`doc-kit flow start/check/close/context/progress` 由它们或按需调用：

```sh
doc-kit flow start --task N    # 记录起点并把「正在执行」切到任务 N
doc-kit flow check             # 按任务档位检查产物
doc-kit flow close             # 检查通过后写「已执行」骨架、自动归档并清状态
doc-kit flow context <路径>    # 改某模块前查该读的需求/设计/用例/审核
doc-kit flow progress list/show  # 只读查询进度记忆，不必整篇读文件
```

### 四档任务工作流

每个任务在任务导航表的 `档位` 列记录 `tweak` / `native` / `full` / `hotfix`（旧 9 列表缺
该列按 `full` 处理）。建任务时 `doc-kit-task` 先分析需求与代码影响范围，推荐档位并说明理由，
用户用选择菜单确认或改选。执行中命中升级信号（跨模块、新能力、接口/数据结构/架构变化，
或改动文件数超过 `flow.escalate_files`，默认 6）时暂停，让用户选择继续或升级 `full`。

| 档位 | 适用 | 必须产物 | 不要求 / 检查裁剪 |
| --- | --- | --- | --- |
| `tweak` | 简单任务：配置、文档、prompt、单点小改 | 任务导航行 + 进度记忆 + `任务列表/plans/TASK-xxx.md` 简短说明；涉及模块行为时更新既有设计修改日志 | 不需要 REQ / 新建设计 / 用例 / 审核 / 测试记录；只查任务、进度、计划与命中的模块修改日志 |
| `native` | 中等任务：常规功能、可控范围改动 | REQ 卡 + 详细设计（含修改日志）+ 代码审核 + 任务/进度；改测试时补一条最小测试执行记录 | 不需要用例文档、测试报告、独立计划；检查 REQ / 设计 / 审核链接与最小测试记录 |
| `full` | 复杂任务：跨模块、新能力、接口/数据结构/架构变化 | 需求、设计、测试设计用例、测试记录（日志/执行记录/报告）、代码审核、计划、任务/进度 | 无；保留完整追溯链与全部产物检查 |
| `hotfix` | 已有行为 bug 修复，不新增能力/接口/架构 | 任务导航行 + 进度记忆 + `错误修正/list/N.<名称>问题.md`（现象、根因、修复、回归证据）；先有失败复现/回归测试证据 | 不需要 REQ / 设计 / 用例 / 审核；只查任务、进度与错误修正文档 |

任务层只有两份东西：`任务列表/index.md` 的导航表与 `记忆/进度记忆.md` 的总账；需求、
设计、用例、测试记录、代码审核各自独立并按编号链接。最小闭环：

```text
你：把这个需求写成任务，现在开始做
Claude：doc-kit-task（分析并推荐档位 → 用户选择 → 登记）→ flow start
你：同步进度
Claude：doc-kit-sync → flow check → 补缺口 → flow close → doc_lint
```

收尾检查默认在档位范围内执行，`--strict` 把提醒升级为错误，`--json` 给脚本读；退出码
0 通过、1 强项失败、2 状态或配置错误。模块映射、`flow.test_paths`、`require_report`、
`flow.escalate_files` 等配置在 `tools/doc_kit/config.json`，详情见
`docs/开发文档/资料/doc-kit使用速查.md`。

## 怎么关

1. 临时关闭：设置环境变量 `DOC_KIT_HOOKS=off`。
2. 配置关闭：`tools/doc_kit/config.json` 的 `hooks.enabled` 设为 `false`。
3. 删除钩子条目：`python3 install.py --target . --hooks off`（以后重装可恢复）。

不建议用 Claude Code 的 `disableAllHooks`（会连同其他钩子一起关闭）。

## 升级与卸载

- 升级：重复执行 `doc-kit upgrade`（或 `python3 install.py --target <项目>`）；安装器只替换
  未改过的套件文件，保留项目改过的文件并警告，文档骨架只补缺失文件。
- 卸载：`python3 install.py --target . --uninstall`。删掉本套件安装且未改过的文件与钩子条目；
  项目约定区、补充区、文档正文与记忆全部保留。
- 文件冲突与清单哈希不一致时默认保留；确认覆盖再加 `--force`。

## 已知限制与未验证

- **Windows 和 macOS 的真机行为没有实测**，只由 CI 覆盖（Windows 部分用例因管理员权限、
  符号链接、`umask` / 可执行位与 POSIX shell 等要求跳过）；本地开发机是 Linux。Windows
  钩子依赖 Git Bash，或显式用 `--python-cmd` 改走 exec form。
- 钩子依据本机 Claude Code **2.1.332** 的实现与文档；版本变化后行为可能变化，但钩子全部
  fail-open，失败只会不生效。
- 端到端 `claude -p` 验证没有做；skills 由结构测试与场景测试台覆盖。
- 套件只对 Claude Code 保证可用；`AGENTS.md` 可被其他工具读取，但 skills 与钩子未适配。
