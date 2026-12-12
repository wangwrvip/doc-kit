# doc-kit：可移植的「文档驱动开发」套件

[![test](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml/badge.svg)](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/wangwrvip/doc-kit)](https://github.com/wangwrvip/doc-kit/releases)
[![License-MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![python-3.8](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)

[English](README.en.md)

一套可以整体搬走的规则、文档骨架、记忆与检查闭环。把它装进任意项目，用 Claude Code 编码时的工作方式就与来源项目一致：文档优先、及时记忆、自检由脚本承担、检查闭环落到固定的文件。

## 是什么

它解决的是「AI 编码时约定漂移」的问题：每个项目各写一份规则、文档结构与检查流程，质量靠个人自觉，换会话或上下文压缩之后任务就接不上。套件把长期磨出来的做法固定成七个组成部分，规则只写一处，能交给脚本的检查一律写成脚本，钩子只兜底最容易漏的几件事。

七个组成部分：

1. `AGENTS.md` / `CLAUDE.md` 模板——通用核心（套件维护）+ 项目约定区（项目所有）；
2. 文档骨架——`index.md` 唯一入口、概要/详细设计、三层记忆、代码检查、任务列表、错误修正、规范、测试设计/记录；
3. 12 个 skills（`doc-kit-init / doc-kit-sync / doc-kit-memory / doc-kit-organize / doc-kit-check / doc-kit-audit / doc-kit-task / doc-kit-plan / doc-kit-resume / doc-kit-i18n / doc-kit-triage / doc-kit-release`）——把流程固化；
4. `doc_lint.py`——20 条文档规则的自检（仅标准库）；
5. `doc_symbols.py`——文档里声明的符号在代码里是否存在（规则表外置 JSON）；
6. `doc_hooks.py` + 5 个 Claude Code 钩子——上下文注入、写完即检、进度守卫；
7. `install.py`——安装 / 升级 / 卸载，不覆盖项目已有内容。

## 安装

前提：Python 3.8+（只依赖标准库）。Windows 上需要 Git Bash（钩子命令默认交给 shell 解析）；Linux 与 macOS 直接用系统 shell。

**方式一：装成命令行工具（推荐）**

```sh
pipx install git+https://github.com/wangwrvip/doc-kit.git
# 或：python3 -m pip install git+https://github.com/wangwrvip/doc-kit.git
# 已下载源码目录时：pipx install /path/to/doc-kit  （构建 wheel 需要 setuptools>=61）

cd <项目>
doc-kit init
```

`doc-kit init` 与 `doc-kit upgrade` 都是「装到当前目录」（等价于 `--target .`）；`doc-kit uninstall` 卸载。装完在项目里启动 `claude`，第一次执行 `/doc-kit-init`：它先按仓库证据判断平台（Linux/bash 还是 Windows/PowerShell）、构建与测试命令、设计文档现状与是否已有历史工作记录，再分两轮、每轮最多 4 个问题请你确认，最后填约定区、`CLAUDE.md` 项目补充区与符号规则表；概要设计/详细设计为空时会问是否生成（生成前先走 brainstorming），发现既有 spec/计划/任务记录时会问是否导入任务列表。

可选插件：安装收尾会检测 superpowers（`brainstorming` 等工作方式来自它）。已装则报出版本；没装会给出安装命令——在 Claude Code 里执行 `/plugin install superpowers@claude-plugins-official`（命令行等价 `claude plugin install superpowers@claude-plugins-official`）。装好后重启 `claude` 生效；`/doc-kit-init` 也会先问你要不要现在安装、或改用普通提问。`openspec` 不是本套件的依赖，不主动安装。

交互式安装（在真实终端里运行 `doc-kit init` 时）：

1. 显示「正在设置 doc-kit：<路径>」。
2. 若检测到被项目改过的套件文件，列出清单并问「全部覆盖？」——回答 `y` 覆盖，回车默认保留（保留时命令以退出码 1 结束）。
3. 已装 superpowers 只报版本；未装问「现在安装吗？」（默认是），同意就调用 `claude plugin install` 安装。
4. CodeGraph 未装时问「现在安装吗？」（默认否），同意就 `npm install -g @colbymchenry/codegraph`。
5. 最后打印安装动作表与「下一步 `/doc-kit-init`」。

管道、CI 等非交互环境不会提问，只打印提示；`--yes` 可显式走非交互默认值。

升级工具本身：`pipx reinstall doc-kit`（或 `pip install -U git+…`）；升级项目里的套件文件：在项目目录再跑一次 `doc-kit upgrade`。

**方式二：直接用源码目录，不装**

```sh
python3 /path/to/doc-kit/install.py --target <项目>
# 在项目目录里执行时 --target 可省略
```

这条路径与方式一共用同一份源码，适合先试用或改套件本身。

命令行选项：

| 选项 | 说明 |
| --- | --- |
| `--target DIR` | 目标项目根目录，默认当前目录 |
| `--docs-root PATH` | 文档根的相对路径，默认 `docs/开发文档` |
| `--preset 名称[,名称]` | 预设；**默认一个都不装**，`c-cpp-embedded` / `windows-powershell` 可用，`none` 表示不装 |
| `--hooks on\|off` | 是否安装 5 个钩子，默认 `on`；`--hooks off` 会删掉已装的条目 |
| `--settings project\|local` | 钩子写进可提交的 `.claude/settings.json`（默认）或不入库的 `.claude/settings.local.json`（`--settings local`，每人本机装一次） |
| `--python-cmd CMD` | 固定钩子解释器（如 `py -3`），走 exec form；`auto` 表示回到跨平台壳形式 |
| `--force` | 覆盖项目改过的套件文件；卸载时也删掉这些文件 |
| `--dry-run` | 只打印计划表，不写任何文件 |
| `--uninstall` | 卸载套件：删掉本套件安装的文件，保留项目内容 |
| `--yes` | 跳过交互问答，按默认值安装：有冲突默认保留，缺失的 superpowers 直接安装，CodeGraph 只提示 |

重复执行同一条命令就是升级，没有单独的 `--upgrade`。上次给的 `--hooks`、`--settings`、`--python-cmd` 会记进清单，以后不写就沿用。

## 装了什么

安装后，目标项目里新增（且仅新增）这些内容：

```text
<项目>/
├── AGENTS.md                    新建；或已有文件末尾追加两个受管块
├── CLAUDE.md                    新建；或已有文件顶部插入 @AGENTS.md 受管块
├── .gitignore                   追加受管块：忽略草稿本
├── .claude/
│   ├── settings.json            合并 5 个钩子条目；已有内容与其他钩子保留
│   └── skills/doc-kit-*/        12 个 skill
├── tools/doc_kit/               脚本 + config.json + doc_symbols.json + kit_manifest.json
└── docs/开发文档/               只补缺失的骨架文件
```

- `AGENTS.md` 由通用核心块与项目约定块组成：核心归套件、升级时整体替换，约定区归项目、升级时不动。
- `CLAUDE.md` 用 `@AGENTS.md` 引用规则，只放项目补充内容（构建与测试速查、架构速览、最容易违反的硬约束）。
- 文档骨架包括：`index.md`、`概要设计.md`、`记忆/经验记忆.md`、`记忆/进度记忆.md`、`记忆/草稿本.md`、详细设计模板与测试设计、代码检查模板与索引、任务列表与错误修正、规范（文档审核、代码规范）、测试记录、`资料/`。已有文件一个字节都不动，只补缺失的。
- `tools/doc_kit/kit_manifest.json` 记录套件版本、钩子的三个选择与每个套件文件的 SHA-256，升级和卸载靠它判断哪些文件被项目改过。

12 个 skills 各管一件事：

| skill | 什么时候用 | 产出 |
| --- | --- | --- |
| `doc-kit-init` | 刚开始装完套件、第一次使用 | 项目约定区、补充区、符号规则表、存量基线 |
| `doc-kit-sync` | 一轮工作收尾、完成一个阶段、被进度守卫提醒 | 重写的「正在执行」+「已执行」新增一条 + 应同步的设计/索引文档 |
| `doc-kit-memory` | 「记一下这条经验」「这是用户设定」「以后都……」 | 经验记忆里一条合并或新增的条目 |
| `doc-kit-organize` | 「整理记忆」「整理一下记忆」 | 经验记忆与进度记忆的整理稿（经用户核对后写回） |
| `doc-kit-check` | 「检查一下某某代码」「按规则检查」「复检」 | 代码检查文档 + 用户确认后的修复 + 基线写回 |
| `doc-kit-audit` | 「审核一下文档」「设计文档和代码对不对得上」 | 文档审核报告 |
| `doc-kit-task` | 「建个任务文档」「把这个问题记一下」 | 任务文档或错误修正记录 + 索引登记 + 证据副本 + 开工时切「正在执行」 |
| `doc-kit-plan` | 「写实施计划」「把任务拆成计划」「导入计划」 | 任务 ↔ 实施计划的双向链接与索引登记 |
| `doc-kit-resume` | 「恢复工作」「接着上次」「上次做到哪」 | 恢复摘要（当前任务、进度、冲突、建议下一步） |
| `doc-kit-i18n` | 「改一下英文资产」「同步英文」「双语同步」 | 中英资产对齐报告 + 补齐的英文资产或消息键 |
| `doc-kit-triage` | 「分流 lint 发现」「哪些要修」「处理基线」 | 分流表（修 / 接受 / 基线）+ 基线更新与复查 |
| `doc-kit-release` | 「发版」「发布新版本」「升版本号」「写更新说明」「打 tag」 | 版本号与 CHANGELOG 条目 + 发布门禁结果 + 用户确认后的 tag / Release |

5 个钩子各做一件事：

| 事件 | 作用 |
| --- | --- |
| SessionStart | 会话启动、恢复或压缩后，注入进度记忆「正在执行」的摘要 |
| UserPromptSubmit | 登记本轮起点；识别「临时任务」与「上下文不足」关键词并提醒 |
| PostToolUse | 写完文档立刻跑 lint；新建文档没有被任何索引链接时提醒登记 |
| PreCompact | 压缩前给出摘要指令，要求保留任务、记忆路径、未完成步骤与待决策项 |
| Stop | 进度守卫：本轮改了代码却没有更新进度记忆时拦截一次，提醒走 `/doc-kit-sync`；有 flow 状态时顺带列出产物缺口 |

所有钩子一律 fail-open：脚本内部出错就放行，绝不因为套件故障挡住工作。

## 使用流程：从开工到收尾

装好并完成 `/doc-kit-init` 后，正常需求只需记住两个 skill：**开工 `doc-kit-task`，
收尾 `doc-kit-sync`**。`doc-kit flow start/check/close` 由这两个 skill 调用。

| 阶段 | 你说什么 | skill | 自动发生的事 | 你要做的 |
| --- | --- | --- | --- | --- |
| 开工 | 「把这个需求写成任务，现在开始做」 | `doc-kit-task` | 在任务导航表登记 TASK 行；必要时建需求卡；确认开工后运行 `flow start` | 确认需求边界与是否现在开工 |
| 开发 | —— | —— | —— | 先改设计/文档，再改代码；写测试；有经验时用 `doc-kit-memory` |
| 收尾 | 「同步进度」 | `doc-kit-sync` | `flow check` → 按缺口补文档 → `flow close` 写带 TASK 编号的条目 → `doc_lint` | 补结论与验证，确认设计与索引已同步 |

任务层只有两份东西：`任务列表/index.md` 的导航表与 `记忆/进度记忆.md` 的总账。
需求、设计、用例、测试记录、代码审核各自独立，靠编号与链接追溯：

| 文档 | 位置 | 回答什么问题 |
| --- | --- | --- |
| 需求 | `需求分析/REQ-xxx.md` | 为什么做、验收标准是什么 |
| 任务 | 任务导航表 + 进度记忆 | 谁在做、进展到哪 |
| 设计 | `详细设计/<模块>/README.md` | 模块怎么实现 |
| 用例 | `详细设计/测试设计/用例/<模块>.md` | 怎么验证 |
| 测试结果 / 审核 | `测试记录/`、`代码检查/` | 跑过什么、审查结论 |

最小闭环：

```text
你：把这个需求写成任务，现在开始做
Claude：doc-kit-task → 导航表登记 + 必要时建 REQ → flow start

（开发、写测试、补文档）

你：同步进度
Claude：doc-kit-sync → flow check → 补缺口 → flow close → doc_lint
```

- 只说「先记个任务」、没说现在开工：只登记，不执行 `flow start`。
- 没有 flow 状态也能收尾：直接重写「正在执行」并在「已执行」补条目。
- 手工命令：`doc-kit flow start --task N`；源码目录用
  `python3 install.py flow start --task N`。改某模块前可跑
  `doc-kit flow context <路径>` 查该读的文档。

收尾检查项：

| 检查 | 失败级别 | 触发条件 |
| --- | --- | --- |
| 任务导航行、「正在执行」 | 强 | 始终 |
| 模块详细设计与修改日志 | 强 | 改动命中 `flow.modules` |
| 用例执行记录 | 强 | 本轮改过测试文件 |
| 需求 / 设计 / 用例 / 审核链接 | 提醒（`trace_level`） | 导航行填了链接但文件不存在 |
| 测试设计模块行、测试日志、测试报告 | 提醒 | 对应产物存在时 |

`--strict` 把提醒升级为错误，`--json` 给脚本读；退出码 0 通过、1 强项失败、2 状态或
配置错误。映射配置与细节见下方「流程检查」。

按需 skill：`doc-kit-memory`（经验）、`doc-kit-check`（代码检查）、`doc-kit-audit`
（文档审核）、`doc-kit-plan`（实施计划）、`doc-kit-resume`（恢复）、`doc-kit-triage`
（分流 lint）、`doc-kit-i18n`（中英同步）、`doc-kit-organize`（整理记忆）、
`doc-kit-release`（发版）。会话中断后先 `/doc-kit-resume`；发版在收尾之后走
`/doc-kit-release`。

## 怎么关

三种办法任选：

1. 临时关闭：设置环境变量 `DOC_KIT_HOOKS=off`，本机所有钩子直接放行。
2. 配置关闭：把 `tools/doc_kit/config.json` 里的 `hooks.enabled` 设为 `false`。
3. 删掉条目：在目标项目根执行 `python3 install.py --target . --hooks off`，从设置文件里移除本套件的 5 个钩子条目（以后再执行安装命令可以装回来）。

不建议用 Claude Code 的 `disableAllHooks`：会连别的钩子一起关。

## 升级与卸载

升级就是重复执行安装命令。安装器按 `kit_manifest.json` 里的哈希逐个比对：

- 目标文件与登记的哈希一致 → 覆盖为套件新版本；
- 不一致（项目改过）→ **保留并警告**，除非加 `--force` 才覆盖；
- `config.json`、`doc_symbols.json` 只在第一次安装时写入，之后只在缺少新增默认键时合并；
- 文档骨架只补缺失文件，`AGENTS.md` 只替换通用核心块，约定区正文、`CLAUDE.md` 补充区都不动；
- 0.4.x 的旧 skill 目录（`.claude/skills/doc-*`）在升级时自动清理：未改过的删除，项目改过的保留并提示手动处理，避免加载新旧两套流程。

卸载执行 `python3 install.py --target . --uninstall`：

- 删掉清单登记且未被项目修改的套件文件（项目改过的保留并提示，`--force` 才删）；
- `AGENTS.md` 删除通用核心块，`CLAUDE.md` 删除引用块；
- 项目约定块只摘掉首尾标记、正文保留——那是访谈之后填进去的内容，摘掉标记它就是普通正文；
- `.gitignore` 受管块在草稿本文件还存在时保留（防止草稿本被误提交），否则删除；
- 从 `.claude/settings.json` 与 `.claude/settings.local.json` 删除本套件的钩子条目；
- 文档骨架、约定区正文、`CLAUDE.md` 项目补充区、进度记忆与经验记忆**一律保留**。

## 流程检查（可选）

任务开始与收尾时可以用 `doc-kit flow` 把「产物该不该补」交给脚本判断。它只查存在性、
结构、编号、日期与路径映射，不判断内容质量；钩子仍然 fail-open，不阻断写入。

```sh
doc-kit flow start --task 4   # 记录任务起点，把「正在执行」切到任务 4
doc-kit flow check            # 检查任务文档、索引、模块修改日志、测试记录等
doc-kit flow close            # 检查通过后写「已执行」骨架并清除状态
```

模块映射写在 `tools/doc_kit/config.json` 的 `flow.modules`：
`{"name": "计算", "paths": ["src/calc/**"], "design": "详细设计/计算/README.md"}`。
`flow.test_paths` 决定「改过测试文件」的口径；`require_report` 把测试报告从提醒升级为
错误；`strict` 把所有提醒升级为错误。没有模块映射、不是 git 仓库或缺配置时降级为提醒。

## 已知限制与未验证

- **Windows 的允许 skip**。CI 在 `windows-latest` 上跑全量；以下用例带原因跳过，而不是修绿：需要管理员权限创建符号链接的用例、依赖 `umask` / 可执行位的用例、依赖 POSIX shell 的钩子用例、未安装 Git Bash 时的 shell form 行为。其余平台差异必须修绿。
- **Windows 和 macOS 的真机行为没有实测**，只由 CI 覆盖。macOS 在 `macos-15-intel`（Intel，Python 3.8）与 `macos-latest`（Python 3.12）上跑全量；本地开发机仍是 Linux。Windows 上钩子的行为按已知设计处理（Git Bash、`py` 启动器、系统自带的占位程序）。没装 Git Bash 时 shell form 的命令交给 PowerShell，跑不起来（失败是非阻断的），可用 `--python-cmd` 改走 exec form。
- 钩子的设计依据是本机 Claude Code **2.1.332** 的实现与官方文档（页面最后修改 2026-11-25）。版本变化后语义可能要跟着改；好在全部 fail-open，坏了也只是不生效。
- 端到端的 `claude -p` 验证（设计里的 V10）**没有做**。钩子由 `tests/test_hooks.py` 等单元测试覆盖；skills 另有场景测试台 `tests/skill_scenarios.py`。
- 套件只对 Claude Code 保证可用。`AGENTS.md` 本身是通用文件，别的工具能读规则，但 skills 与钩子没有做适配。
- 中英双语资产（`kit/**/zh` 与 `kit/**/en`）；只依赖 Python 标准库，兼容 3.8+。

## 开发这套件

- 跑全部测试：`python3 -m unittest discover -s tests`（全部用例：当前 591 个，2 个跳过）。单个文件：`python3 -m unittest tests.test_docs -v`。
- 场景测试台：`python3 tests/skill_scenarios.py prepare <场景>` 造一个装好套件的种子项目，打印临时目录与一份 `prompt.md`；把 `prompt.md` 的全文交给一个子代理去干活；再用 `python3 tests/skill_scenarios.py check <场景> <临时目录> <汇报文件>` 按客观判据核对结果。场景包括 `doc-kit-sync`、`doc-kit-sync-temp`、`doc-kit-memory`、`doc-kit-organize`、`doc-kit-check`、`doc-kit-audit`、`doc-kit-task`、`doc-kit-task-problem`、`doc-kit-init`、`doc-kit-init-filled`。
- 自举：套件目录自己就是第一个被安装的项目。在套件根执行 `python3 install.py --target .`，安装器识别出「目标 == 源」后跳过复制，只写自举产物；套件在自己的开发中就用这套流程，同时也验证安装器。
