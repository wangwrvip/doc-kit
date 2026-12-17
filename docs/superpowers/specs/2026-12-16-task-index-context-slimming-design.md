# 任务索引上下文瘦身与查询硬化设计

更新日期：2026-12-16

状态：已确认（2026-12-16 用户确认，按 native 档位 TASK-020 实施）

关联需求：REQ-003（`docs/开发文档/需求分析/REQ-003-任务索引上下文瘦身与查询硬化.md`）

## 背景与问题

1.2.0 增加了 `flow task next-id/show/list/search` 与任务索引分片，但实际项目
（codeGraphRga，已装 doc-kit 1.4.1）读写 `任务列表/index.md` 时上下文仍很大。实测：

- 索引 245 行 / 18,102 字符 / 25,644 字节；52 个任务共出现 204 次，平均每任务
  3.92 次（50 个任务重复 4 次）。
- 文件含主表 + `按实施顺序` + `按模块` + `按阶段` 四个表格；`grep` 任意 `TASK-xxx`
  必命中 4 行，单行最长 171 字符。
- 上次优化的引导仍是软提示：skill 写「大项目用 `flow task show`」，实际项目
  `AGENTS.md` / `CLAUDE.md` 未提 `flow task`；模型仍回退到 `grep -n` + `sed`。
- 三种视图只供人看：`_registry_rows` 只消费主表；归档只搬走能匹配链接列的表，
  codeGraphRga 的 `按模块` / `按阶段` 已残留已归档的 TASK-002、TASK-003。
- `doc_lint` I02 未报警：字符数 18,102 低于 `index_file_chars=20000`，行宽检查又跳过
  `| TASK-` 数据行。

## 目标

1. 任务索引模板只保留一张主表，删除三张冗余视图（新装项目从源头变小）。
2. 给已有旧索引提供确定性清理命令 `flow task compact`，删除冗余视图、修掉残留。
3. 把 `flow task` 变成默认读写入口：引导写死，`show` 输出位置与原始行，避免为查/改
   行再 `grep`。
4. 清理 codeGraphRga 存量索引，验证体积与链接可达性。

## 非目标

- 不改任务文档、进度记忆的职责划分；不改归档阈值。
- 不引入 PreToolUse 等新钩子去拦截 grep/Read（违背钩子 fail-open 与轻量化；且无法
  区分人工合理搜索）。
- 不改 `_registry_rows` 兼容旧格式索引的解析能力；旧项目仍可解析，只是推荐 compact。
- 不升版本、不提交 git；发版按项目约定另行确认。

## 方案取舍

1. **只改模板与 skills（最小改动）**：新项目受益，旧项目靠手删；没有统一清理与升级
   提示，旧索引继续被 grep。不完整。
2. **选本方案：单视图模板 + `flow task compact` + `show` 带位置/原行 + 引导硬化**：
   新增一个只读/显式 `--apply` 清理命令，风险低、可 dry-run、可重复执行；同时把读写
   默认路径改成 `flow task`，新老项目都能受益。
3. **加钩子硬拦截对 index.md 的 grep/读**：约束最强，但钩子必须 fail-open、无法可靠
   区分人工搜索与模型误读，复杂且违背套件轻量化方向。不采用。

## 设计

### 1. 任务索引模板单视图化

- 修改 `kit/docs/zh/任务列表/index.md`、`kit/docs/en/tasks/index.md`：
  - 删除 `### 按实施顺序` / `### 按模块` / `### 按阶段`（英文对应三节）及
    「三种视图保持链接一致」；
  - 任务导航说明改为：新增任务在总表补一行；查任务用
    `doc-kit flow task show|list|search`，不要 grep 或整篇读本文件；
  - 其余说明、10 列表头、属性表不变。
- 模板只影响新装/自举生成的骨架；已有项目不被安装器覆盖（保持用户文件不覆盖原则）。

### 2. `flow task compact [--apply]`

- 新增子命令，默认 dry-run，`--apply` 才原子写回 `任务列表/index.md`。
- 识别并删除冗余视图小节：按语言剖面新增 `task_legacy_views`（中文：
  `按实施顺序` / `按模块` / `按阶段`；英文：`By implementation order` / `By module` /
  `By phase`），从匹配的三级标题起删到下一个同级或更高级标题前；其它章节（命名说明、
  主表、归档链接、人工备注）原样保留。
- 输出：dry-run 报告将删除的视图数、行数、前后字符/字节数；`--apply` 写回后报告实际
  结果；没有冗余视图时报「无需清理」，退出码 0；幂等。
- 既有归档分片不动；旧索引里视图残留的已归档行随视图删除消失。
- 安装器升级提示：`_legacy_task_artifacts` 增加检测「索引是新格式但仍含旧视图」，
  升级时提示运行 `doc-kit flow task compact`，不自动改写用户索引；旧模板检测与
  `migrate-index` 提示保持原样。
- 不改 `flow archive` 的解析逻辑与阈值；升级后建议先 compact 再继续日常归档。

### 3. `flow task show` 输出位置与原行

- 任务候选与 `_task_dict` 带上 `line`（1 起）与 `raw`（原始 Markdown 行）；主索引与
  归档分片均可得。`show` 输出增加：
  - `位置：<相对文档根的路径>:<行号>`
  - `原行：<原始 Markdown 行>`
- 目的：模型读单条任务时拿到唯一位置与可编辑原文，写回用 Edit 精确替换该行，不再
  `grep -n` 找行号、不再 `sed` 读大段。
- `list` / `search` / `next-id` 输出保持现有紧凑格式（`show` 才带位置/原行，避免列表
  变长）；跨归档查询能力不变。

### 4. 引导硬化（默认读写入口）

- `kit/agents/zh/core.md`、`kit/agents/en/core.md`：在文档体系/任务规则中写明
  「任务索引用 `doc-kit flow task show|list|search|next-id` 查询；不 grep、不整篇读
  `任务列表/index.md`；修改行按 `flow task show` 给出的位置与原行只读/只改该行」。
- skills 中英文同步改第一步/步骤：
  - `doc-kit-task`：不再「读任务导航表」，改为 `flow task next-id` + `show`（改已有
    任务时）；
  - `doc-kit-resume`：定位任务行改为 `flow task show TASK-xxx`；
  - `doc-kit-plan`：任务↔计划时用 `flow task show` 读/定位行；
  - `doc-kit-sync`：任务行同步用 `flow task show`；
  - 删除「大项目用」这类无判据条件；其他 skill/模板如有引用一并检查。
- 索引模板顶部说明同步（见 1），`.claude/skills/zh` 与 `kit/skills/zh` 保持逐字节
  一致；英文资产同步。
- 文档同步：`AGENTS.md`、`docs/开发文档/详细设计/doc_flow/README.md`、
  `docs/开发文档/详细设计/doc_common/README.md`（剖面键与修改日志）、
  `docs/开发文档/概要设计.md` 若涉及查询说明则更新、`docs/开发文档/详细设计/测试设计/用例/*`。

### 5. codeGraphRga 存量清理

- 实现与测试通过后，用 `flow task compact` 对
  `/home/wangwenrong/work/wangwrtest/codeGraphRga/docs/开发文档/任务列表/index.md`
  先 dry-run 再 `--apply`，预期从 245 行 / 25.6KB 降到约 70 行 / 10KB 以内，主表行
  与 `归档/2026.md` 链接保留。
- 清理后核对：`flow task show/list` 仍可查 50 条主表 + 归档 2 条；`doc_lint` I01 无
  新增不可达；不再 grep 或整篇读索引。
- codeGraphRga 的项目副本（`tools/doc_kit`、`.claude/skills`、`AGENTS.md`）升级到新
  版本属于发布后用升级流程的操作，不在本次直接改；索引清理可用新命令带 `--target`
  针对该目录执行。

## 影响文件（预估）

- 核心：`tools/doc_kit/doc_common.py`、`doc_flow.py`、`messages.py`、
  `lint_i18n_allowlist.json`、`install.py`。
- 资产：`kit/docs/{zh,en}/任务列表/index.md`（en: `tasks/index.md`）、
  `kit/agents/{zh,en}/core.md`、`kit/skills/{zh,en}/doc-kit-{task,resume,plan,sync}/SKILL.md`、
  `.claude/skills/zh/...`。
- 测试：`tests/test_flow.py`、`tests/test_common.py`、`tests/test_templates.py`、
  `tests/test_install.py`、`tests/test_i18n.py`/`test_lint_*`（按需）。
- 文档：`AGENTS.md`、`docs/开发文档/详细设计/doc_flow/README.md`、
  `docs/开发文档/详细设计/doc_common/README.md`、测试设计用例、`CHANGELOG.md`
  （Unreleased）与任务/需求/进度记录。

## 验证标准

- 新增失败先行的用例覆盖：
  - 中英文模板不含三视图；
  - `flow task show` 输出正确 `路径:行号` 与原始行（主表与归档）；
  - `compact` dry-run 不写、`--apply` 只删三视图且保留其余章节、幂等；
  - 升级提示检测旧视图。
- `python3 -m unittest discover -s tests` 全量通过；`python3 tools/doc_kit/doc_lint.py`
  0 error / 0 warning；`python3 tools/doc_kit/doc_symbols.py` 无规则项。
- codeGraphRga 清理 dry-run/apply 输出与清理后 `doc_lint` 检查记录在案。
