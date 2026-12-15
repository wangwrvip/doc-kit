# doc-kit 轻量化与任务档位实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按设计稿实现 A（常驻上下文瘦身）、B（流程合并与进度查询）、D（四档任务工作流 + 导航表档位列）与安装器交互菜单。

**Architecture:** 分 5 个可独立验收的任务：TASK-014 精简 AGENTS 核心与 skills；TASK-015 收尾流程合并与 `flow progress` 查询；TASK-016 导航表 `档位` 列、四档 `flow check`、旧表/归档兼容；TASK-017 安装器标准库单选项菜单；TASK-018 文档同步、全量验证与发布准备。所有行为变更先写失败测试再实现。

**Tech Stack:** Python 3.8+ 标准库、unittest、doc-kit 自检脚本。

**Spec:** `docs/superpowers/specs/2026-12-15-doc-kit-optimization-design.md`

## Global Constraints

- 只用 Python 标准库，兼容 Python 3.8+。
- 钩子保持 fail-open；`kit_owned_files()` 目标路径冻结；`.claude/skills` 与 `kit/skills/zh` 逐字节一致。
- 12 个 skill 名称不增删；`kit/docs` 骨架 27 项不增删。
- 不改项目级 `doc_mode`（已取消）；旧导航表缺 `档位` 列按 `full` 处理。
- 文档、代码注释同步；每步运行相关测试，最后全量测试与 `doc_lint` 0/0。
- 提交与升版本需用户确认，本计划不自动提交。

## Review Focus

- 旧 9 列任务表与旧 9 列归档分片：缺 `档位` 列时解析为 `full`，追加归档时迁移为 10 列且不丢旧行。
- `.doc-kit/flow.json` 无档位字段时不崩溃；导航行是档位唯一事实源，改档后 `flow check` 立即生效。
- hotfix 的 `文档` 列指向错误修正文档，缺失文件或缺少模板章节要报错。
- 安装器在非 TTY/`--yes` 不弹菜单且默认值不变；终端菜单 Ctrl-C/EOF 回落默认。
- 精简后的 core/skills 满足现有结构测试与中英文同步测试。

## Task 1（TASK-014）: 核心规则与 skills 精简

**Files:** `kit/agents/zh|en/core.md`, `AGENTS.md`, `kit/skills/zh|en/*`, `.claude/skills/*`, `tests/test_templates.py`, `tests/test_skills.py`

- [ ] 记录 core 与 12 个 skill 的行数/字节基线；确认 TestCore 与 TestSkillFiles 的必需句子/词。
- [ ] 重写 `kit/agents/zh|en/core.md`：保留 10 规则、9 章节、必需词与格式，压缩至约 150 行；同步 `AGENTS.md` 核心块。
- [ ] 压缩 12 个 skill 中英文正文（保留触发词、POINTS_BACK、BOUNDARIES、≤150 行）；同步 `.claude/skills` 中文副本。
- [ ] 核对 `TestCore`、`TestSkillFiles`、`TestEnglishSkills`、`TestCoreMatchesSource` 等通过。

## Task 2（TASK-015）: 流程合并与进度查询

**Files:** `tools/doc_kit/doc_flow.py`, `tools/doc_kit/messages.py`, `tests/test_flow.py`, `kit/skills/zh|en/doc-kit-sync/SKILL.md`, `.claude/skills/doc-kit-sync/SKILL.md`

- [ ] 写失败测试：`flow progress list`（主文件 + 归档，标题/编号/日期，默认 10 条，`--limit`）、`flow progress show <N>`（主文件/归档/找不到退出 2）。
- [ ] 实现两个只读子命令与中英文消息。
- [ ] 精简 `doc-kit-sync` skill：有 flow 状态走 `flow close`，去掉冗长同步表，保留守护词。

## Task 3（TASK-016）: 任务档位列与四档检查

**Files:** `tools/doc_kit/doc_common.py`, `tools/doc_kit/doc_flow.py`, `tools/doc_kit/messages.py`, `kit/docs/zh|en/任务列表|tasks/index.md`, `tests/test_common.py`, `tests/test_flow.py`, `tests/test_lint_en.py`

**接口：**
- `profile()["task_registry_headers"]["tier"]`：zh `档位` / en `Tier`；`profile()["bugfix_headings"]`。
- `discover_task` 返回 `task["tier"]`（缺失/空 = `full`；非法值存原始并标记无效，check 报 warning 并按 `full`）。
- `_task_table_lines` 10 列顺序：编号 标题 需求 设计 用例 审核 模块 状态 档位 文档；归档旧 9 列表自动补 `档位=full`。
- `check_project` 按档位过滤检查；新增 `task-tier` 警告（非法档位）、`hotfix-record` / `hotfix-headings`（错误修正文档与模板章节）、`test-record`（native 最小测试记录）、`tier-hint`（非 full 任务改动跨多模块或超过 `flow.escalate_files` 阈值）。
- `flow.escalate_files` 默认 6（config 校验正整数）。

- [ ] 写失败测试：档位解析（10 列/旧 9 列/空/非法）、归档 10 列与旧 9 列迁移、四档检查正反例、流程状态与导航行同步、升级提示。
- [ ] 实现表头、解析、归档、检查与消息；`doc-kit flow task show/list` 展示档位；`migrate-index` 输出 10 列 `full`。
- [ ] `doc-kit-task` 补建任务分析、推荐档位与用户选择菜单指引（Claude Code 用选择控件，不用文本输入）；`doc-kit-sync`/`resume` 读取档位；更新骨架说明。

## Task 4（TASK-017）: 安装器交互选择菜单

**Files:** `install.py`, `tools/doc_kit/messages.py`, `tests/test_install.py`

- [ ] 写失败测试：假键盘输入菜单上下选择/Enter/数字键、默认项高亮、非 TTY 回退默认、Ctrl-C/EOF 回退默认；语言/覆盖/superpowers/CodeGraph 四处调用。
- [ ] 用标准库实现终端单选菜单（POSIX termios、Windows msvcrt，回退默认），替换 `_ask_language` 与 `_ask` 文本输入；保留 `--yes`/非交互行为。

## Task 5（TASK-018）: 文档同步、验收与发布准备

- [ ] 更新使用速查、概要设计、doc_common/doc_flow/install/doc_lint 设计文档、CHANGELOG Unreleased、任务索引/进度记忆。
- [ ] 运行全量 unittest、`doc_lint` 0/0、`doc_symbols`、自举 dry-run、wheel 构建；记录结果并等待用户确认版本/提交。
