# doc-kit 通用化设计：路线 A + 全量中英双语（v1.0）

> 状态：待用户批准。批准后据此写实施计划。
> 前置：已完成的 doc-kit 0.4.0（四份计划、433 用例、pip 包、交互式 init）。

## 1. 意图

把 doc-kit 从「作者自己顺手的一套工具」变成**可以对外推广的通用工具**：陌生人第一次接触时，能装上、能验证它在自己平台上确实工作、出问题能自查，并且中英文用户都能完整使用。

用户已定的三个决定：

1. 优化路线选 **A——先做「可信赖」**（CI、真机验证、诊断、发布、许可），不先扩宿主。
2. 许可用 **MIT**。
3. 语言做 **全量双语**：不止入口层，AGENTS 核心、约定模板、文档骨架、CLI 提示、skills 正文都要有英文版本。

## 2. 目标 / 非目标

**目标**

- GitHub Actions 在 Linux、Windows、macOS 上跑完整测试；打 tag 自动出 wheel 与 Release。
- `doc-kit doctor` / `doc-kit status` 两条自查命令。
- 升级与清理语义补齐：套件删掉的文件、卸下预设后的正文。
- 完整的中英双语资产与消息，安装时用 `--language` 选择。
- MIT 许可、CHANGELOG、CONTRIBUTING、双语 README 与徽章。

**非目标（本轮不做）**

- 适配 Codex / OpenCode 等非 Claude Code 宿主。
- PyPI 正式发布（先 GitHub Release；是否上 PyPI 留待发布后决定）。
- 自动翻译项目**已填写**的文档内容（只提供双语骨架与模板）。
- 把阅读来源改成英文（代码注释与设计文档仍用中文）。

## 3. 约束

- 只依赖 Python 标准库；兼容 3.8+。
- 套件自身仍是第一个使用项目（自举），测试必须在任何平台通过。
- 不破坏已有中文项目：无 `language` 记录时按中文处理。
- 文档骨架的双语结构必须能被同一套 lint 规则识别，不能为英文另写一套规则。

## 4. 语言架构

### 4.1 选择与记录

- 安装器新增 `--language zh|en`，默认 `zh`；写进 `kit_manifest.json` 的 `language` 与 `tools/doc_kit/config.json` 的 `language`。
- 交互式 init 在终端里问一次（默认中文），与平台/预设问题同轮。
- 升级时命令行给的 `--language` 与清单不一致 → 只替换套件受管文件，**已填写的项目文档一个字节不动**；随后 lint 按新语言剖面运行，结构对不上时给警告与迁移提示（不自动改项目内容）。行为与 `--docs-root` 不一致时报错不同：语言允许变更，因为它只影响套件资产。

### 4.2 资产布局

```text
kit/
├── agents/
│   ├── zh/{core.md, conventions.md, CLAUDE.md.tmpl, gitignore.txt}
│   └── en/{同上}
├── docs/
│   ├── zh/<24 份骨架与 .gitkeep>
│   └── en/<对应 24 份骨架>
├── skills/
│   ├── zh/<7 个 skill>/SKILL.md
│   └── en/<7 个 skill>/SKILL.md
└── presets/<预设名>/
    ├── zh/{conventions.md, check-rules.md, claude-extra.md}
    └── en/{同上}
```

安装器按 `language` 取对应子树；`kit_owned_files()` 与清单只暴露**目标项目里的路径**（`.claude/skills/<名>/SKILL.md` 等），不因语言产生两套清单键。

### 4.3 消息与提示

- 新增 `tools/doc_kit/messages.py`：`MESSAGES = {消息键: {"zh": ..., "en": ...}}`，取词函数 `t(key, language, **kwargs)`。
- 覆盖：安装器全部输出与错误、lint 20 条规则的说明与建议、符号检查结果、钩子注入文本与守卫提醒、doctor/status 输出。
- 语言来源：安装器取 `--language`/清单；运行期脚本取 `config.json` 的 `language`；读取失败时回落 `zh`。

### 4.4 lint 的语言剖面

- 语言剖面集中在 `doc_common.profile(language)`（`doc_lint`/`doc_hooks`/安装器共用一份，避免三处各存一套），把**结构相关的常量**收进剖面：章节标题（如「正在执行」「已执行」「经验记忆」「进度记忆」）、日期格式、进度条目正则、索引标题、模板前缀等。
- 规则函数只读剖面，不直接写死中文标题；现行 20 条规则的用例逐条保留，另加英文剖面下的同构用例。
- 英文骨架的章节名在本设计附录冻结（见附录 A），避免实现时随手起名导致规则漂移。

### 4.5 skills

- 7 个 skill 各两份完整正文（`kit/skills/zh|en/`），frontmatter 的 `name` 相同，`description` 用各自语言并保留该语言的触发说法；英文描述以 "Use when ..." 开头，满足英文环境的发现习惯。
- 每份正文 ≤150 行；结构测试对两种语言分别跑一遍（触发词、指回、边界、精简、无来源项目值）。
- 安装器只复制所选语言的 7 份到目标项目。

### 4.6 路径与配置的剖面（用户已定：英文安装用全英文路径）

语言剖面不只是标题，还包括**目标项目里的相对路径**与**行为默认值**：

- 中文（现状不变）：文档根 `docs/开发文档`；记忆放在 `记忆/`；模板前缀 `_模板`。
- 英文：文档根默认 **`docs`**；目录与文件全用英文（映射见附录 B）；模板前缀 `_template`。
- `doc_common.SKELETON_FILES`、`BUILTIN_EXCLUDES`、`TEMPLATE_PREFIX`，`doc_lint` 的 `MEMORY_DOC` / `PROGRESS_DOC` / `DRAFT_DOC` / `D01_GLOBS` / `CHECK_DOC_GLOB`，以及 `doc_hooks` 的三个记忆路径，全部从剖面取，不再硬编码中文。
- 配置默认值同样分语言：`memory_keywords`（英文版用 criteria / counterexample / re-evaluate 等）、`guard.temp_keywords`、`guard.context_keywords`、`pre_compact_text`。英文项目使用英文关键词，否则 M02 会误报、钩子提醒永远不触发。
- 升级切换语言时，**只重写套件受管内容**（核心块、模板、骨架缺失文件）；项目已填写的文档与约定正文不动。约定区里「逐字节仍等于旧语言预设原文」的章节，按第 7.2 节同样的原文比对规则替换为新语言预设；否则保留并警告。中英混排是允许的过渡状态，由 `doc-kit-init` 收敛。

## 5. CI 与发布

### 5.1 测试矩阵

`.github/workflows/test.yml`：

- 平台与 Python：`ubuntu-latest`（3.8、3.12）、`windows-latest`（3.8、3.12）、`macos-15-intel`（3.8，Intel）与 `macos-latest`（3.12）。3.8 在 arm64 的 macOS 上不可用，故用 Intel 标签覆盖旧版本。GitHub 已退役 `macos-13`，现行 Intel 标签是 `macos-15-intel` / `macos-26-intel`，继续用旧标签会一直排队等不到 runner。
- 步骤：安装依赖（无第三方）→ `python -m unittest discover -s tests` → 套件自身 `python tools/doc_kit/doc_lint.py`；
- **Windows 验收线（用户已定：允许有理由的 skip）**：CI 必须绿；以下用例保留带原因的 skip，并在 README「已知限制」列明——管理员权限的符号链接、`umask`/可执行位、依赖 POSIX shell 的钩子用例、Git Bash 未安装的行为。其余平台差异导致的失败必须修到绿。

### 5.2 发布

`.github/workflows/release.yml`：推送 `v*` tag 时构建 sdist + wheel，创建 GitHub Release 并附产物；版本号必须等于 `VERSION`，不一致则失败。

### 5.3 徽章与入口

README（中英两份）顶部：测试矩阵徽章、最新 Release、许可徽章、Python 版本。

## 6. 诊断命令

### 6.1 `doc-kit doctor`

入口与参照物（本轮定）：`doc-kit doctor [--target DIR]` 由命令行工具提供，`python3 install.py doctor` 等价；`--target` 缺省为当前目录。

- 有套件源（pip 包内或源码目录）时，检查「套件源完整」有价值，但**套件源检查只关心安装器自己要用的资产**（按语言取的那棵子树 + 工具脚本），不要求 `kit/agents`、`kit/docs` 这类模板源出现在目标项目里。
- 目标项目没有套件源是正常的：doctor 对项目的检查只看**已安装文件**与清单（哈希、config、钩子、骨架缺失）。
- `status` 的「待升级」不是「比最新源」——CLI 不带最新源；它只报告「项目里被改过的套件文件」（与 installer 的保留判定同口径），以及清单版本与 CLI 版本是否一致。想看真正的新版差异，用 `doc-kit upgrade --dry-run`。

只读检查，逐项给「正常 / 警告 / 错误」与修复建议：

1. Python 版本 ≥3.8；2. 套件源完整（仅当有源时；按语言子树）；3. 清单可读、哈希格式合法；4. `config.json` 合法且与清单一致（docs_root、language）；5. 钩子条目在 settings 中存在且命令可执行（复用 selftest）；6. 文档骨架缺失文件；7. 清单版本、CLI 版本与源版本是否一致。

退出码：0 全正常；1 有警告；2 有错误。

### 6.2 `doc-kit status`

只读摘要：套件版本、文档根、语言、钩子开关与设置文件、最近一次安装时间（清单记录）、遗留文件（清单有但源里没有）、待升级文件数（哈希不同）。

## 7. 升级与清理语义

1. **遗留文件**：清单登记过、套件源里已不存在的文件，默认保留并在结尾列出；`--prune` 时只删除**内容仍等于清单哈希**（未被项目改过）的文件，改过的保留并警告。
2. **卸下预设**：`--preset` 不再包含某个旧预设时，只删除 AGENTS 约定区里**仍然是预设原文**的章节（按预设源文本整段比对）；项目改过的章节保留并警告，提示用 `doc-kit-init` 处理。
3. 上述动作都进 `--dry-run` 的动作表，新增动作名「清理」「移除」。

## 8. 许可与社区文件

- `LICENSE`：MIT 全文，版权行 `Copyright (c) 2026 doc-kit contributors`。
- `setup.py` 的 `license="MIT"`、`classifiers` 补 OS/语言/Python 版本；`pyproject` 若启用 `[project]` 元数据则同步。
- `CHANGELOG.md`：Keep a Changelog 格式，从 0.1.0 起补记关键版本。
- `CONTRIBUTING.md`：如何跑测试、如何跑场景验证台、提交格式、中英双语的维护规则（同一改动必须同时更新两种语言资产）。
- 双语 README：`README.md`（中文）与 `README.en.md`（英文），互相链接；现有中文内容为主干，英文版等义翻译。

## 9. 测试策略

- 现有 433 用例全部保留并通过；中文行为不变。
- 新增：
  - 语言选择与记录（默认 zh、`--language en`、升级变更语言只动套件文件）；
  - 英文资产完整性（24 骨架、7 skills、AGENTS/CLAUDE 模板、预设各语言齐全）；
  - 英文 lint 剖面：每类规则至少一条英文用例；
  - 消息目录：每个消息键两种语言都存在、无空串；
  - **源码级双语扫描（用户已定）**：用 `ast` 解析 `install.py` 与 `tools/doc_kit/*.py`，除注释与 docstring 外，所有字符串常量不得含 CJK 字符；`messages.py` 为唯一豁免点（它同时持有两种语言）。用例外加 allowlist 文件列出确有必要的例外（如中文路径常量只在 zh 剖面里出现），allowlist 里每一条要有理由；
  - doctor/status 的每条检查与退出码；
  - 清理语义：遗留文件保留/剪除、预设正文移除/保留改过的；
  - CI 配置本身用 `yamllint` 不可用（无第三方），改为 Python 加载 YAML？不引入依赖 → 只做文本断言（矩阵包含三平台、命令正确）。
- Windows 覆盖以 CI 为准；本地 Linux 仍可跑全部（带 skip 的部分在 Windows CI 解除）。

## 10. 附录 A：英文骨架的固定章节名（逐字使用）

| 文件（英文路径） | 必须出现的标题 |
| --- | --- |
| `index.md` | `# Documentation`；`## Contents` |
| `overview-design.md` | `# Overview Design` |
| `memory/experience.md` | `# Experience`；`## How to use`；`## Contents`；`## Topic routing`；`## User settings`；`## Development experience` |
| `memory/progress.md` | `# Progress`；`## In progress`；`## Planned`；`## Completed` |
| `memory/scratchpad.md` | `# Scratchpad` |
| `detailed-design/_template_module-README.md` | `# <Module> Design`；`## Overview`；`## Interfaces`；`## Data flow`；`## Change log` |
| `detailed-design/test-design/README.md` | `# Test Design` |
| `code-review/index.md` | `# Code Review`；`## Rules`；`## Results`；`## Decisions` |
| `code-review/src/_template_code-review.md` | `# Code Review: <Module>`；`## Current conclusion`；`## Findings`；`## Decision log`；`## Regression baseline` |
| `tasks/index.md` | `# Tasks`；`## Naming and evidence`；`## Task navigation` |
| `tasks/list/.gitkeep` / `tasks/res/.gitkeep` | （空文件） |
| `bug-fixes/index.md` | `# Bug Fixes`；`## Records` |
| `bug-fixes/list/.gitkeep` / `bug-fixes/res/.gitkeep` | （空文件） |
| `standards/doc-review.md` | `# Documentation Review`；`## Steps`；`## Report template` |
| `standards/coding-standards.md` | `# Coding Standards` |
| `test-records/README.md` | `# Test Records`；`## Files`；`## Overall progress`；`## Environment`；`## Test entry` |
| `test-records/test-log.md` | `# Test Log`；列：`Date` / `Scope` / `Action` / `Observation` / `Notes` |
| `test-records/case-execution.md` | `# Case Execution` |
| `test-records/defects.md` | `# Defects` |
| `test-records/report.md` | `# Test Report` |
| `test-records/evidence/.gitkeep` | （空文件） |
| `references/.gitkeep` | （空文件） |

模板前缀：英文 `_template`；内置排除项：`**/res/**`、`**/evidence/**`、`references/**`、`**/scratchpad.md`。

## 11. 附录 B：中英文路径映射（24 个骨架）

| 中文（现状） | 英文（新） |
| --- | --- |
| `index.md` | `index.md` |
| `概要设计.md` | `overview-design.md` |
| `记忆/经验记忆.md` | `memory/experience.md` |
| `记忆/进度记忆.md` | `memory/progress.md` |
| `记忆/草稿本.md` | `memory/scratchpad.md` |
| `详细设计/_模板_模块README.md` | `detailed-design/_template_module-README.md` |
| `详细设计/测试设计/README.md` | `detailed-design/test-design/README.md` |
| `代码检查/index.md` | `code-review/index.md` |
| `代码检查/src/_模板_代码检查.md` | `code-review/src/_template_code-review.md` |
| `任务列表/index.md` | `tasks/index.md` |
| `任务列表/tasks/.gitkeep` | `tasks/list/.gitkeep` |
| `任务列表/res/.gitkeep` | `tasks/res/.gitkeep` |
| `错误修正/index.md` | `bug-fixes/index.md` |
| `错误修正/list/.gitkeep` | `bug-fixes/list/.gitkeep` |
| `错误修正/res/.gitkeep` | `bug-fixes/res/.gitkeep` |
| `规范/文档审核.md` | `standards/doc-review.md` |
| `规范/代码规范.md` | `standards/coding-standards.md` |
| `测试记录/README.md` | `test-records/README.md` |
| `测试记录/测试日志.md` | `test-records/test-log.md` |
| `测试记录/用例执行记录.md` | `test-records/case-execution.md` |
| `测试记录/缺陷与异常.md` | `test-records/defects.md` |
| `测试记录/测试报告.md` | `test-records/report.md` |
| `测试记录/证据/.gitkeep` | `test-records/evidence/.gitkeep` |
| `资料/.gitkeep` | `references/.gitkeep` |

文档根：中文默认 `docs/开发文档`；英文默认 `docs`。

## 12. 风险与取舍

- **双语维护成本**：每条规则、每份骨架都要两份；CI 必须校验两种资产的键集合一致，否则迟早漂移（设计 9 的资产完整性用例兜底）。
- **英文 lint 剖面**：容易把中文标题硬编码在规则里；实现时先做剖面重构，再写英文用例，避免英文规则靠特例打补丁。
- **Windows 真机行为**：CI 能覆盖大部分；Git Bash 缺失、`py` 启动器、路径大小写等仍需一次人工验证（发布前由维护者跑一遍并写进 CHANGELOG）。
- **语言切换的混合结构**：允许切换会带来中英混排的文档树；本轮只警告不迁移，避免自动改用户内容。
- **范围**：本轮工作量约为已完成的四份计划之和；按第 12 节拆阶段，每阶段可独立验收。

## 13. 分阶段（用于写计划）

1. **A1 语言基建（仅内部，不改 CLI）**：语言剖面（路径、标题、配置默认值）、资产目录迁移（现有中文内容平移到 `*/zh/`）、`doc_common/doc_lint/doc_hooks` 改为剖面驱动、`kit_source_path()` 源码映射、测试夹具适配。**不加 `--language`，不发布英文资产**，中文行为与 433 用例保持绿。
2. **A2 英文资产与开关**：`--language`、清单/config 记录、消息目录 `messages.py`、AGENTS/CLAUDE 模板、24 份骨架、7 个 skills、预设的英文版；双语资产完整性用例、英文 lint 用例、源码级双语扫描。**补充**（2026-12-10）：`doc-kit-i18n` skill（中英资产同步与完整性检查）；session-start 在进度摘要后加一行「用户设定 + 当前任务」指针。
3. **A3 CI 与发布**：测试矩阵、release 工作流、徽章；Windows 用例解除 skip 并修绿。**补充**：serial 场景冒烟层（构建 skill 夹具 + lint，不依赖真实 Claude 会话）。
4. **A4 诊断与清理**：doctor、status、`--prune`、预设正文移除；对应用例。**补充**：`doc-kit-triage` skill（lint 发现分流 / 基线）；`--dry-run --json` 动作表；docs_root 迁移的显式开关与干跑；预设移除时列出仍是预设原文的章节并提示 `doc-kit-init`。
5. **A5 许可与社区**：MIT LICENSE、CHANGELOG、CONTRIBUTING、双语 README、发布前人工 Windows 验证记录。**补充**：`doc-release` skill（版本号、CHANGELOG、tag 与发布清单）。
6. **A6 流程与体验增强**：`doc-kit-resume` skill（恢复时汇总进度、用户设定、当前任务与计划）；`doc-kit-plan` skill（任务 → 实施计划，或从既有 spec/plan 导入任务并建立关联），把 superpowers 的计划与 doc-kit 任务列表连起来。

每阶段结束跑全量测试与套件自身 lint；阶段之间可以独立发布预览版（0.5/0.6/0.7/0.8/0.9/1.0）。

## 14. 补充范围与取舍（2026-12-10 用户确认）

在 A1 完成后，用户要求把「流程优化」一并纳入 v1.0。补充项按上面的阶段分布，原则如下：

- **新增 skill 只固化流程，不复制规则清单**：与现有 7 个 skill 同一形态（触发 / 流程 / 产出 / 边界 / 常见错误 / 不做的事），规则仍以项目文档为唯一来源。
- **`doc-kit-i18n` 只做结构与完整性同步**，不机器翻译项目已填写内容；翻译仍由维护者或模型起草后人工确认。
- **session-start 只加指针，不注入全文**：避免每次会话注入过长；具体内容由 `doc-kit-resume` 或人工按指针读取。
- **`doc-release` 涉及版本号、tag、push 时逐项征求用户确认**，不自动发布。
- **`doc-kit-plan` / `doc-kit-import` 不替代 `superpowers:brainstorming` 与 `writing-plans`**：需要澄清时先走 brainstorming，写计划时调用 writing-plans；本 skill 负责与 doc-kit 任务列表的登记与关联。
- **安装器新增开关默认关闭**：`--dry-run --json` 只在显式给 `--json` 时输出；docs_root 迁移必须显式 `--migrate-docs-root`，并支持 dry-run。
- **A6 可以独立于发布节奏推进**：它不改变套件装到项目里的资产结构，只增加流程 skill 与钩子指针。

