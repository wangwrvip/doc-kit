# doc_lint 模块详细设计

更新日期：2026-12-15

## 模块概述

`tools/doc_kit/doc_lint.py` 是文档自检器：21 条规则覆盖骨架完整性、记忆格式、索引可达性、
相对链接、文档头元信息、模板占位符与检查文档编号。它提供全量检查与单文件检查两种模式，
支持配置级别、存量基线与命令行输出。规则是实现「约定不靠自觉」的主要落点。

## 职责与边界

负责：

- 定义规则注册表 `RULE_TABLE` / `RULES` 与每条规则的默认级别、作用域。
- 全量检查文档根下未排除的 `.md`，以及项目根 `AGENTS.md` / `CLAUDE.md` 的单文件检查。
- 处理配置级别覆盖、基线抑制、排序与统计，命令行退出码。

不负责：

- 不修复文档、不写业务文件；显式写入口只有 `--write-baseline` 与 `init-config`。
- 不实现配置读取与路径规则（来自 `doc_common`）。

## 接口定义

```text
dict lint_project(project_root, config=None, *, only=None, ignore_baseline=False)
  参数：project_root 项目根；config 完整配置（None 时 load_config）；only 规则号集合；
        ignore_baseline 是否忽略基线
  返回：{"errors": int, "warnings": int, "suppressed": int, "findings": list}
  错误码：配置或 only 出现未知规则号时抛 ConfigError

dict lint_files(project_root, files, config=None, *, only=None, ignore_baseline=False)
  参数：files 待检查路径（相对或绝对）
  返回：同 lint_project；只跑文件级规则，并加单文件模式的 I01 未链接提醒
  错误码：同 lint_project

list staged_docs(project_root, config=None)
  返回：git 已暂存的文档相对路径；不在 git 仓库时返回 None；git 故障抛 GitCommandError

None write_baseline(project_root, config=None)
  说明：把当前全部发现的键写入 tools/doc_kit/lint_baseline.json

None init_config(project_root, config_file=None)
  说明：把默认配置写到 tools/doc_kit/config.json；文件已存在时不覆盖

str format_text(result, quiet_warnings=False)
  返回：给终端看的多行报告文本

int main(argv=None)
  返回：0 无 error；1 有 error（或 --strict 且有 warning）；2 用法或配置错误
```

## 数据结构

- `Rule(id, name, default_level, scope, run)`：`scope` 为 `file`（逐文件）或 `project`（全量一次）。
- `Link(line, target, raw)`：行内链接的行号、清理后的目标、括号内原文。
- `Finding`：`{"rule", "level", "file", "line", "message"}`；`file` 是相对项目根的 POSIX 路径。
- `LintContext`：项目根、文档根、配置、`language`、`profile`、级别表、文本缓存、文档清单缓存。
- 中文常量（`MEMORY_DOC`、`D01_GLOBS` 等）保留为兼容别名；规则一律通过 `ctx.profile` 取值。

### 规则清单

| 规则 | 级别 | 范围 | 检查内容 |
| --- | --- | --- | --- |
| D01 | warning | file | 文档头 H1 与前 30 行内的 YYYY-MM-DD |
| S01 | error | project | 骨架 18 份 .md 是否齐全；入口与两份记忆缺失为 error |
| S02 | error | file | 经验记忆四个必备章 |
| S03 | error | file | 进度记忆三章及顺序 |
| I01 | error | project | 每份文档能否从 index.md 沿相对链接到达 |
| I02 | warning | project | index.md 行长与全文体量预算 |
| I03 | warning | project | 归档阈值提醒：任务索引 / 进度记忆达到归档阈值时提示运行 `flow archive --apply` |
| L01 | error | file | 相对链接目标存在 |
| L02 | error | file | 锚点能解析到目标标题 |
| M01 | error | file | 经验条目以日期开头 |
| M02 | warning | file | 经验条目含判据关键词 |
| M03 | error | file | 主题章节在目录索引里有锚点 |
| M04 | warning | file | 路由表每行能匹配现有二级章节 |
| M05 | error | file | 进度条目编号重复 / 变大 / 旧写法 |
| M06 | warning | project | 已执行条数上限 |
| M07 | warning | file | 单条进度体量上限 |
| M08 | warning | file | 经验记忆全文与单章体量上限 |
| M09 | error | project | 草稿本不得被 git 跟踪且应被忽略 |
| C01 | error | file | 检查文档问题编号唯一 |
| C02 | warning | file | 决策项引用的编号存在 |
| T01 | warning | file | 模板占位符残留 |

## 流程

```text
lint_project
  ├─ load_config（None 时）→ _validate_config
  ├─ LintContext（取 language / profile / docs_root）
  ├─ 先跑 project 规则，再对 ctx.md_files() 跑 file 规则
  ├─ _level_for：配置级别覆盖默认级别；off 的规则不跑
  └─ _finish：排序 → 基线抑制 → 统计 errors / warnings / suppressed
```

`lint_files` 先过滤：非 `.md`、不存在、文档根下但被排除、既不在文档根下也不是项目根
`AGENTS.md` / `CLAUDE.md` 的文件；随后只跑文件级规则，并补 I01 的单文件提醒。

## 依赖

- `doc_common`：配置、文档根、排除项、文档发现、语言剖面。
- Python 标准库：`argparse`、`json`、`os`、`re`、`subprocess`、`urllib.parse`。
- git（仅 M09、`--staged`、单文件 I01 可达性判定需要）；git 缺失时按「无法判断」跳过，不误报。

## 测试要点

- 每条规则至少一个正例与一个反例；`tests/test_lint.py` 按规则分组。
- 英文剖面：净夹具无告警；逐规则正控证明规则确实作用到英文文件。
- 旧冒号写法只在中文剖面标记；英文条目不得误报。
- 基线：`--write-baseline` 后二次运行全部被抑制；`--ignore-baseline` 照报。
- 命令行：`--only`、`--file`、`--staged`、`--strict`、`--quiet-warnings`、退出码。
- 只读性：运行后项目里不新增文件（`tests/test_common.py` 的用例）。
- I03：任务 90 天 / 100 条、进度 30 条阈值；中英文消息都包含 `flow archive --apply`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-03 | 0.1.0 | 初版：20 条规则、两种模式、基线、命令行 |
| 2026-12-10 | 0.4.0 | A1：规则与辅助函数改用语言剖面 |
| 2026-12-14 | 1.1.2 | git_output 加超时；I02 全文预算计入 TASK 行；公开 find_chapter |
| 2026-12-15 | 1.3.0 | 新增 I03 归档阈值提醒（延迟读取 doc_flow 的归档计划） |
