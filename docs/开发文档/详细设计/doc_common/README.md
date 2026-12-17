# doc_common 模块详细设计

更新日期：2026-12-16

## 模块概述

`tools/doc_kit/doc_common.py` 是套件检查脚本、钩子与安装器共用的库：配置读取与校验、
文档根定位、路径归一化、排除项匹配、容错读文本、文档发现、骨架清单，以及语言剖面。
`doc_lint.py`、`doc_symbols.py`、`doc_hooks.py`、`install.py` 都从这里取这些能力，
避免各自维护一套路径与语言常量。

## 职责与边界

负责：

- 读取并校验 `tools/doc_kit/config.json`，与按语言选择的默认配置合并。
- 提供 `profile(language)`：文档根、骨架清单、排除项、模板前缀、记忆路径、规则 glob、
  章节名、条目正则与默认关键词，以及 `doc-kit flow` 用的任务 / 测试产物路径与标题。
- 提供文档根的绝对路径、路径归一化、通配匹配与「未排除的 .md 清单」。
- 提供 `flow` 的默认配置（模块映射、测试路径、严格开关），供 `doc_flow` 与安装器读取。

不负责：

- 不解析命令行、不写文件、不设置退出码（由调用脚本负责）。
- 不实现具体检查规则（`doc_lint.py`）或钩子事件（`doc_hooks.py`）。

## 接口定义

```text
dict profile(language: str = "zh")
  参数：language 取 LANGUAGES（"zh" / "en"）之一
  返回：该语言的完整剖面字典（浅拷贝，键集合跨语言相同）
  错误码：language 非法时抛 ValueError

str language_of(config: dict)
  参数：配置字典，可为 None
  返回：config["language"]；缺失或非法时回落到 "zh"
  错误码：无

dict default_config(language: str = "zh")
  参数：语言代码
  返回：该语言的默认配置深拷贝（docs_root、memory_keywords、guard 关键词、
        pre_compact_text、guard.ignore 均按剖面生成）
  错误码：语言非法时抛 ValueError

dict load_config(project_root: str, config_file: str = None)
  参数：project_root 项目根；config_file 显式配置路径（相对项目根或绝对），None 用默认
  返回：默认配置与项目配置深合并后的完整字典
  错误码：显式文件不存在、不是普通文件、读不出、非 UTF-8、非 JSON、结构或级别非法、
          language 不在 LANGUAGES 时抛 ConfigError

str docs_root(project_root: str, config: dict)
  参数：项目根与配置
  返回：文档根的绝对路径；配置缺 docs_root 时按语言剖面回落

str read_text(path: str)
  参数：文件路径
  返回：去 BOM、CRLF→LF 的文本；读不出或非 UTF-8 时返回 None

list iter_md_files(droot: str, config: dict)
  参数：文档根绝对路径与配置
  返回：未被排除的 .md 绝对路径，已排序；整体被排除的目录直接剪枝

bool is_excluded(rel_to_docs: str, config: dict)
  参数：相对文档根的路径与配置
  返回：命中模板前缀、内置排除项或配置 exclude 时为 True

bool fnmatch_path(path: str, pattern: str)
  参数：相对路径与通配模式（`**/` 零或多级、`**` 任意字符、`*` 不跨 /）
  返回：整条路径匹配时为 True
```

## 数据结构

### 语言剖面（`profile()` 的键）

| 键 | 含义 | 中文取值 | 英文取值 |
| --- | --- | --- | --- |
| `docs_root` | 文档根 | `docs/开发文档` | `docs` |
| `skeleton_files` | 27 项骨架 | 中文路径 | 设计附录 B 的英文路径 |
| `builtin_excludes` | 内置排除项 | `**/res/**`、`**/证据/**`、`资料/**`、`**/草稿本.md` | `**/res/**`、`**/evidence/**`、`references/**`、`**/scratchpad.md` |
| `template_prefix` | 模板前缀 | `_模板` | `_template` |
| `memory_experience` / `memory_progress` / `memory_scratch` | 三个记忆文件（相对文档根） | `记忆/*.md` | `memory/*.md` |
| `d01_globs` / `check_doc_glob` | 规则范围 | 中文目录 | 英文目录 |
| `experience_chapters` / `progress_chapters` | 记忆章节名 | 四章 / 三章 | 英文四章 / 三章 |
| `memory_entry_re` / `progress_entry_res` | 条目正则 | 全角冒号 / 三种写法 | ASCII 冒号 / 一种写法 |
| `task_dir` / `task_index` / `task_suffix` / `task_headings` | 旧任务文档位置、索引、后缀与必需标题 | `任务列表/tasks`、`任务列表/index.md`、`任务.md`、六个标题 | `tasks/list`、`tasks/index.md`、`-task.md`、五个标题 |
| `requirement_dir` / `requirement_index` / `requirement_prefix` / `test_case_dir` | 需求分析目录、需求索引、编号前缀、按模块的用例目录 | `需求分析`、`需求分析/index.md`、`REQ-`、`详细设计/测试设计/用例` | `requirements`、`requirements/index.md`、`REQ-`、`detailed-design/test-design/cases` |
| `task_registry_headers` / `empty_link_cells` | 任务导航表头与「没有关联」的写法 | 编号 / 标题 / 需求 / 设计 / 用例 / 审核 / 模块 / 状态 / 档位 / 文档；含 `无` | ID / Title / Requirement / Design / Test case / Review / Module / Status / Tier / Document；none / n/a / tbd |
| `task_legacy_views` | 旧任务索引冗余视图的三级标题（`flow task compact` 清理识别） | 按实施顺序 / 按模块 / 按阶段 | By implementation order / By module / By phase |
| `task_completed_status` | 任务「已完成」状态前缀（归档只挑已完成） | `已完成` | `Completed` |
| `bugfix_index` / `bugfix_headings` | 错误修正索引与 hotfix 必查章节 | `错误修正/index.md`、问题描述 / 解决方案 / 实现内容 / 测试验证方案 / 测试验证结果 | `bug-fixes/index.md`、Description / Fix / Implementation / Verification |
| `progress_archive_dir` / `progress_archive_prefix` | 进度记忆归档目录与文件名前缀（`进度记忆-<年份>.md` / `progress-<year>.md`） | `记忆/归档` / `进度记忆-` | `memory/archive` / `progress-` |
| `module_change_log_title` | 模块设计里的修改日志标题 | `修改日志` | `Change log` |
| `test_design` / `test_design_module_title` | 测试设计与模块索引标题 | `详细设计/测试设计/README.md`、`模块索引` | `detailed-design/test-design/README.md`、`Module index` |
| `test_case_log` / `test_log` / `test_report` / `test_report_section` | 测试记录三份文件与报告章节 | `测试记录/*.md`、`阶段报告` | `test-records/*.md`、`Phase reports` |
| `memory_keywords` 等 | 默认关键词与压缩提醒 | 中文 | 英文 |

### 配置（`load_config()` 的返回值）

`version`、`language`、`docs_root`、`rules`、`limits`、`memory_keywords`、`exclude`、
`guard`（scope / ignore / max_blocks / temp_keywords / temp_idle_seconds / context_keywords）、
`hooks`（enabled）、`flow`（modules / test_paths / require_report / strict / trace_level / escalate_files）、
`pre_compact_text`。`rules` 的级别只能是 `error` / `warning` / `off`；
`limits` 的已知键必须是正整数；归档阈值默认 `task_archive_days=90`、
`task_archive_keep=100`、`progress_archive_keep=30`；`flow.escalate_files` 默认 6。`flow.modules` 的每项是
`{"name", "paths", "design"}`，默认空列表。

## 流程

```text
load_config(project_root)
  ├─ 读 tools/doc_kit/config.json（缺省文件 → default_config()）
  ├─ 校验类型：docs_root / exclude / memory_keywords / guard / rules / limits / language
  └─ 以 default_config(language_of(data)) 为底稿深合并项目配置
```

`iter_md_files()` 遍历文档根：先按 `_prunes_subtree` 剪掉整体被排除的目录，再对每个
`.md` 调 `is_excluded`；模板前缀与排除项都按 `language_of(config)` 的剖面取。

## 依赖

- Python 标准库：`copy`、`json`、`os`、`re`、`functools`。
- 被 `doc_lint`、`doc_symbols`、`doc_hooks`、`install` 导入；本模块不反向依赖它们。
- 配置读不出时抛 `ConfigError`，由调用方转成退出码 2；不静默吞掉。

## 测试要点

- 中文剖面逐项等于迁移前常量；英文剖面按设计附录冻结；两种剖面键集合相同。
- 非法语言：配置里显式写 `fr` 必须抛 `ConfigError`，不能静默回落。
- 英文配置以英文默认值为底稿（关键词、路径、压缩提醒）。
- 排除项、模板前缀、文档根随配置语言切换；中文项目行为不变。
- `read_text` 的 BOM、CRLF、坏字节；`fnmatch_path` 的 `**/`、`*`、`?` 边界。
- 用例：`tests/test_common.py`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-03 | 0.1.0 | 初版：配置、路径、排除项、文档发现、骨架清单 |
| 2026-12-10 | 0.4.0 | A1：语言剖面、按语言默认配置与排除项 |
| 2026-12-11 | 1.0.0 | 新增 `flow` 默认配置与任务 / 测试产物剖面键 |
| 2026-12-11 | 1.1.0 | 本仓库配置 `flow.modules` 映射；`guard.ignore` 不再排除套件代码 |
| 2026-12-12 | 1.1.1 | 新增需求 / 用例剖面键、任务导航表头、空单元格写法与追溯链默认级别 |
| 2026-12-14 | 1.1.2 | flow 段配置类型校验；profile 嵌套表头改为只读映射 |
| 2026-12-14 | 1.1.3 | flow.modules[].paths 类型校验 |
| 2026-12-14 | 1.2.0 | 新增 task_archive_dir / task_history_index 剖面键 |
| 2026-12-15 | 1.3.0 | 新增 progress_archive_dir / progress_archive_prefix / task_completed_status 剖面键与归档阈值默认值 |
| 2026-12-15 | 1.4.0 | 导航表头增加 tier（档位/Tier）；新增 bugfix_index / bugfix_headings 与 flow.escalate_files 默认值 |
| 2026-12-16 | 1.5.0 | 新增 task_legacy_views 剖面键（旧任务索引冗余视图标题） |
