# 任务列表

| 属性 | 值 |
| --- | --- |
| 当前版本 | 1.5.0 |
| 更新日期 | 2026-12-16 |

## 命名与证据目录

- 任务编号全局递增，至少三位补零，例如 `TASK-009`（超过 999 自然四位，如 `TASK-1000`）。
- `记忆/进度记忆.md` 是任务总账；本文件只做导航，登记编号、标题、需求 / 设计 / 用例 / 审核与状态，不复制任务内容。
- 任务证据放在 `docs/开发文档/任务列表/res/TASK-<三位序号>/`。
- 复杂任务可选建计划 `plans/TASK-<三位序号>.md`，只放计划与决策，默认不建。
- 已完成任务早于 90 天或主表超过 100 条时，把最旧已完成任务移到 `归档/<年份>.md`
  （`limits.task_archive_days` / `task_archive_keep`）；`flow close` 与
  `doc-kit flow archive --apply` 自动归档（AI 见 lint I03 后自行执行，无需用户输入命令）；
  `doc-kit flow task show|list|search` 跨主表与归档查询。
- 旧格式任务文档保留在 `tasks/`，只作为历史，不再新增。

## 任务导航

新增任务时在总表补一行；关联列写相对文档根的路径，没有的写 `—`。

| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 档位 | 文档 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | 文档检查脚本（计划 1） | — | 详细设计/doc_lint/README.md | 详细设计/测试设计/用例/doc_lint.md | 代码检查/src/tools/doc_kit/doc_lint.py.md | doc_lint、doc_symbols | 已完成 | full | [计划](../../superpowers/plans/2026-11-30-doc-kit-1-lint-symbols.md) |
| TASK-002 | 钩子与进度守卫（计划 2） | — | 详细设计/doc_hooks/README.md | 详细设计/测试设计/用例/doc_hooks.md | 代码检查/src/tools/doc_kit/doc_hooks.py.md | doc_hooks | 已完成 | full | [计划](../../superpowers/plans/2026-11-30-doc-kit-2-hooks.md) |
| TASK-003 | 安装器、模板与预设（计划 3） | — | 详细设计/install/README.md | 详细设计/测试设计/用例/install.md | 代码检查/src/install.py.md | install、kit | 已完成 | full | [计划](../../superpowers/plans/2026-11-30-doc-kit-3-install-templates.md) |
| TASK-004 | 七个 skills 与自举（计划 4） | — | — | — | — | skills、自举 | 已完成 | full | [计划](../../superpowers/plans/2026-11-30-doc-kit-4-skills-bootstrap.md) |
| TASK-005 | 平台化增强 0.2.0~0.4.0 | — | 详细设计/install/README.md | 详细设计/测试设计/用例/install.md | 代码检查/src/install.py.md | install、打包 | 已完成 | full | [原文](tasks/5.平台化增强0.2.0-0.4.0任务.md) |
| TASK-006 | doc-kit v1.0 通用化发布 | — | 详细设计/doc_common/README.md | 详细设计/测试设计/用例/doc_common.md | 代码检查/src/tools/doc_kit/doc_common.py.md | doc_common、doc_lint、doc_hooks、install | 已完成 | full | [设计](../../superpowers/specs/2026-12-10-doc-kit-general-release-design.md) |
| TASK-007 | 产物流程检查（doc-kit flow） | — | 详细设计/doc_flow/README.md | 详细设计/测试设计/用例/doc_flow.md | 代码检查/src/tools/doc_kit/doc_flow.py.md | doc_flow | 已完成 | full | [计划](../../superpowers/plans/2026-12-11-doc-kit-flow-check.md) |
| TASK-008 | 模块映射与 1.1.0 发布 | — | 详细设计/doc_common/README.md | 详细设计/测试设计/用例/doc_common.md | 代码检查/src/tools/doc_kit/doc_common.py.md | config、详细设计 | 已完成 | full | [原文](tasks/8.模块映射与1.1.0发布任务.md) |
| TASK-009 | 标准开发文档模型 | 需求分析/REQ-001-标准开发文档模型.md | 详细设计/doc_flow/README.md | 详细设计/测试设计/用例/doc_flow.md | 代码检查/src/tools/doc_kit/doc_flow.py.md | tools/doc_kit | 已完成 | full | [计划](../../superpowers/plans/2026-12-11-standard-doc-model.md) |
| TASK-010 | 补齐模块用例与代码审核记录 | — | 详细设计/测试设计/README.md | 详细设计/测试设计/README.md | 代码检查/index.md | doc_common、doc_lint、doc_flow、doc_hooks、doc_symbols、messages、install | 已完成 | full | [计划](plans/TASK-010.md) |
| TASK-011 | 补全文档结构缺口与风险 | — | 详细设计/测试设计/README.md | — | 代码检查/index.md | 文档、需求、用例、审核 | 已完成 | full | — |
| TASK-012 | 大规模任务索引分片与查询 | — | 详细设计/doc_flow/README.md | 详细设计/测试设计/用例/doc_flow.md | 代码检查/index.md | doc_flow、doc_common、doc-kit-task、doc-kit-resume | 已完成 | full | [计划](plans/TASK-012.md) |
| TASK-013 | 任务索引与进度记忆自动归档 | — | 详细设计/doc_flow/README.md | 详细设计/测试设计/用例/doc_flow.md | 代码检查/index.md | doc_common、doc_flow、doc_lint、skills | 已完成 | full | — |
| TASK-014 | 轻量化：核心规则与 skills 精简 | [REQ-002](../需求分析/REQ-002-轻量化与任务档位优化.md) | [设计稿](../../superpowers/specs/2026-12-15-doc-kit-optimization-design.md) | [测试设计](../详细设计/测试设计/README.md) | [审核索引](../代码检查/index.md) | AGENTS、kit、skills | 已完成 | full | [计划](plans/TASK-014.md) |
| TASK-015 | 轻量化：流程合并与进度查询 | [REQ-002](../需求分析/REQ-002-轻量化与任务档位优化.md) | [doc_flow](../详细设计/doc_flow/README.md) | [doc_flow](../详细设计/测试设计/用例/doc_flow.md) | [审核索引](../代码检查/index.md) | doc_flow、skills | 已完成 | full | [计划](plans/TASK-014.md) |
| TASK-016 | 轻量化：任务档位列与四档检查 | [REQ-002](../需求分析/REQ-002-轻量化与任务档位优化.md) | [doc_common](../详细设计/doc_common/README.md)、[doc_flow](../详细设计/doc_flow/README.md) | [doc_common](../详细设计/测试设计/用例/doc_common.md)、[doc_flow](../详细设计/测试设计/用例/doc_flow.md) | [审核索引](../代码检查/index.md) | doc_common、doc_flow、doc_lint | 已完成 | full | [计划](plans/TASK-014.md) |
| TASK-017 | 轻量化：安装器交互选择菜单 | [REQ-002](../需求分析/REQ-002-轻量化与任务档位优化.md) | [install](../详细设计/install/README.md) | [install](../详细设计/测试设计/用例/install.md) | [审核索引](../代码检查/index.md) | install、messages | 已完成 | full | [计划](plans/TASK-014.md) |
| TASK-018 | 轻量化：文档同步与发布准备 | [REQ-002](../需求分析/REQ-002-轻量化与任务档位优化.md) | [设计稿](../../superpowers/specs/2026-12-15-doc-kit-optimization-design.md) | — | — | 文档、发布 | 已完成 | full | [计划](plans/TASK-014.md) |
| TASK-019 | 精简 README 并补四档任务工作流 | — | — | — | — | README | 已完成 | tweak | [计划](plans/TASK-019.md) |
| TASK-020 | 任务索引上下文瘦身与查询硬化 | [REQ-003](../需求分析/REQ-003-任务索引上下文瘦身与查询硬化.md) | [doc_flow](../详细设计/doc_flow/README.md)、[doc_common](../详细设计/doc_common/README.md)、[install](../详细设计/install/README.md) | — | [审核索引](../代码检查/index.md) | doc_flow、doc_common、install、kit、skills | 已完成 | native | [设计稿](../../superpowers/specs/2026-12-16-task-index-context-slimming-design.md) |

> TASK-001~009 为历史任务，均为内部开发；需求列除 TASK-009 外统一写 `—`。历史任务的
> 用例 / 审核列指向该任务主要模块的文档，多模块任务以主模块为准；TASK-004 是 skills
> 任务，没有模块设计，相关列保持 `—`。
> TASK-005 / TASK-008 没有独立计划，文档列指向旧任务原文。
> TASK-009 的需求卡是 1.1.1 标准文档模型的 REQ-001；TASK-010 补齐了 7 个模块的用例与
> 审核记录；TASK-011 负责补全剩余结构缺口；TASK-013 负责任务索引与进度记忆的自动归档；
TASK-014~018 是 2026-12-15 轻量化与任务档位优化的拆分任务，共同计划见 `plans/TASK-014.md`。

## 历史原文（旧格式，只读）

旧格式任务文档保留在 `tasks/`，只用于追溯，不再按此格式新增。保留期暂定到下个大版本，
届时再评估归档或删除；期间只读，不补写新内容。

| 编号 | 标题 | 原文 |
| --- | --- | --- |
| TASK-001 | 文档检查脚本（计划 1） | [1.计划1文档检查脚本任务.md](tasks/1.计划1文档检查脚本任务.md) |
| TASK-002 | 钩子与进度守卫（计划 2） | [2.计划2钩子任务.md](tasks/2.计划2钩子任务.md) |
| TASK-003 | 安装器、模板与预设（计划 3） | [3.计划3安装模板任务.md](tasks/3.计划3安装模板任务.md) |
| TASK-004 | 七个 skills 与自举（计划 4） | [4.计划4skills与自举任务.md](tasks/4.计划4skills与自举任务.md) |
| TASK-005 | 平台化增强 0.2.0~0.4.0 | [5.平台化增强0.2.0-0.4.0任务.md](tasks/5.平台化增强0.2.0-0.4.0任务.md) |
| TASK-006 | doc-kit v1.0 通用化发布 | [6.doc-kit-v1.0通用化发布任务.md](tasks/6.doc-kit-v1.0通用化发布任务.md) |
| TASK-007 | 产物流程检查（doc-kit flow） | [7.文档产物流程检查任务.md](tasks/7.文档产物流程检查任务.md) |
| TASK-008 | 模块映射与 1.1.0 发布 | [8.模块映射与1.1.0发布任务.md](tasks/8.模块映射与1.1.0发布任务.md) |

## 历史任务导入记录

任务 1~5 于 2026-12-10 从 git 历史与 `docs/superpowers/` 的既有计划补齐，原始证据复制在
各自 `res/` 目录：

| 任务 | 来源 | 证据副本 |
| --- | --- | --- |
| 1 文档检查脚本 | `docs/superpowers/plans/2026-11-30-doc-kit-1-lint-symbols.md`、git `12edc51..33d1cb1` | `res/1.计划1文档检查脚本/` |
| 2 钩子 | `docs/superpowers/plans/2026-11-30-doc-kit-2-hooks.md`、git `33d1cb1..d817783` | `res/2.计划2钩子/` |
| 3 安装器与模板 | `docs/superpowers/plans/2026-11-30-doc-kit-3-install-templates.md` | `res/3.计划3安装模板/` |
| 4 skills 与自举 | `docs/superpowers/plans/2026-11-30-doc-kit-4-skills-bootstrap.md`、`verification-plan4.md` | `res/4.计划4skills与自举/` |
| 5 平台化增强 | git `2e06b12..d9d21b3` | `res/5.平台化增强0.2.0-0.4.0/` |
| 6 v1.0 A1 | `docs/superpowers/plans/2026-12-10-doc-kit-a1-language-infra.md`、设计与 git `2e0e48e..f4e62ed` | `res/6.doc-kit-v1.0-A1语言基建/` |
