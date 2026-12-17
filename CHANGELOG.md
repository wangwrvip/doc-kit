# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)；版本号遵循语义化版本，
唯一来源是仓库根的 `VERSION`。更早的历史见 git 提交记录。

## [Unreleased]

## [1.5.0] - 2026-12-17

### Added

- 新增 `doc-kit flow task compact [--apply]`：清理旧任务索引的「按实施顺序 / 按模块 /
  按阶段」冗余视图（标题取自语言剖面 `task_legacy_views`，支持中英文），默认 dry-run；
  安装器升级检测到新格式索引仍含旧视图时提示运行该命令。
- `doc-kit flow task show` 输出 `位置：<相对文档根路径>:<行号>` 与 `原行：<Markdown 原始行>`，
  便于直接定位与精确改行。

### Changed

- 任务索引中英文模板改为只保留主表，说明改为用 `flow task show|list|search` 查询，
  不再要求维护三张视图。
- `AGENTS.md` 核心与 task / resume / plan / sync skills 明确以 `flow task` 为默认读写
  入口，不 grep、不整篇读 `任务列表/index.md`；改行按 `show` 给出的位置与原行只改该行。

## [1.4.1] - 2026-12-15

### Fixed

- 升级提示不再把已按新索引登记的旧任务原文（`tasks/*任务.md`）误报为待迁移；
  仅在索引仍是旧模板或存在未登记的旧任务文档时提示 `flow task migrate-index`。

## [1.4.0] - 2026-12-15

### Added

- 任务导航表新增 `档位` 列（`tweak` / `native` / `full` / `hotfix`，旧表缺列/空值按 `full`）；
  `flow check` 按档位裁剪检查（tweak 计划、native REQ/设计/审核+最小测试记录、hotfix
  错误修正文档、full 全量），并提供 `tier-hint` 升级提醒；归档分片 10 列迁移。
- 新增 `doc-kit flow progress list/show` 只读查询进度记忆（主文件 + 归档分片）。
- 安装器交互选择（语言、覆盖、superpowers、CodeGraph）统一为终端单选菜单（标准库
  termios/msvcrt，↑/↓ + Enter，数字键快捷，非交互回退默认）。

### Changed

- 压缩 `AGENTS` 核心（200→109 行）与 12 个 skill 正文（中英同步），保留触发词与流程边界；
  `doc-kit-task` 增加建任务复杂度分析与档位选择说明，`doc-kit-sync` 精简并以 `flow close` 为主路径。

## [1.3.0] - 2026-12-15

### Added

- 任务索引与进度记忆自动归档：阈值 `limits.task_archive_days=90`、
  `task_archive_keep=100`、`progress_archive_keep=30`；新增 `doc-kit flow archive [--apply]`
  （默认 dry-run）；`flow close` 收尾时自动归档。
- 进度记忆分片 `记忆/归档/进度记忆-<年份>.md`，主文件保留最近 30 条；
  `next_progress_number` 跨分片取最大编号。
- `doc_lint` 新增 I03 归档阈值提醒，消息提示运行 `doc-kit flow archive --apply`；
  骨架、AGENTS 核心、skills 与速查写明阈值与「AI 检测到后自行触发归档」。

### Changed

- 任务索引与进度记忆归档时改写相对 Markdown 链接，并在主文件维护 `## 归档` 链接
  保证可达；任务编号说明改为至少三位补零，超过 999 自然四位（如 `TASK-1000`）。

## [1.2.0] - 2026-12-14

### Added

- 任务索引支持分片：主索引 `任务列表/index.md` + `任务列表/归档/*.md`；`flow` 跨分片
  发现任务，主索引优先。
- 新增 `flow task next-id / show / list / search` 只读查询，模型不必整篇读索引。
- 新增 `flow task migrate-index`：把旧「按实施顺序」索引一次性迁移成新 9 列导航表，
  旧索引保存为 `历史索引.md`；旧 `tasks/*.md` 保留并补登记。
- 升级安装器检测旧任务索引 / 旧任务文档并提示迁移入口；`flow task list/search`
  对未登记旧文档给出提示。

### Changed

- `doc-kit-task` / `doc-kit-resume` 改用 `flow task` 查询，不再整篇读索引。
- 任务索引骨架、`doc_flow` 设计与使用速查补充归档、分片与迁移说明。

## [1.1.3] - 2026-12-14

### Fixed

- session-start 指针只看「正在执行」，不再从「已执行」抓旧 TASK 编号 / 任务路径。
- 任务登记表只解析带关联列的主表，「历史原文」等表不再触发重复编号告警。
- 重复编号告警 / 提示按语言取编号分隔符；英文项目不再出现 `1、2`。
- `flow.modules[].paths` 增加类型校验：模块项必须是对象、paths 必须是字符串列表。
- `flow context --task N` 找不到任务时返回退出码 2，不再静默沿用状态里的旧任务。
- `doc_symbols --json-out` 改用 `tempfile.mkstemp` 唯一临时文件，避免并发覆盖。
- `_TASK_ID_RE` 改用 lookaround，识别 `TASK-001登录验证码` 这类 CJK 边界。
- `doc_symbols` 注释与设计文档去掉 Latin-1 描述；升级迁移标题优先按配置语言选择。

## [1.1.2] - 2026-12-14

### Fixed

- `profile()` 的嵌套表头映射改为只读 `MappingProxyType`，浅拷贝不能再污染全局剖面。
- `flow` 发现重复 TASK 编号时保留第一行并告警，`flow check` 增加 `duplicate-task` warning。
- `load_config()` 校验 `flow` 段类型；`test_paths` 写成字符串等错误不再静默降级。
- `doc_lint` 的 `git_output` 增加 10 秒超时；I02 全文预算重新计入 `TASK-` 数据行。
- `flow` 的编号只接受 `TASK-` / 纯数字；legacy 任务不再写「关联」行；`context --task` 优先于状态。
- session-start 指针识别 `TASK-xxx`；经验匹配增加停用词过滤；`doc_lint.find_chapter` 改为公开函数。
- `doc_symbols` 拒绝项目根之外的源文件、JSON 输出改为原子写、去掉 Latin-1 兜底。
- `messages` 增加重复键 AST 守护；`t()` 格式化错误带消息键。
- `install` 的升级迁移改为按链接解析，并按根索引实际语言追加标题。

### Added

- 新增 7 个运行模块的用例文档、7 份代码审核记录与 `tests/test_traceability_docs.py` 守护测试。
- 回填 REQ-001 需求卡，打通 `REQ → TASK` 追溯链；用例执行记录补 7 个模块用例组。

### Changed

- 任务导航表为历史任务补齐用例 / 审核链接；`代码检查/index.md` 增加 18 条发现的修复汇总与
  Python / C++ 规则适用范围。

## [1.1.1] - 2026-12-12

### Added

- 新增需求分析骨架：`需求分析/index.md`（需求总表）与需求卡模板；新需求必须有
  `REQ-xxx`，纯重构 / 杂务可标注 `—`。
- 新增按模块组织的测试用例骨架：`详细设计/测试设计/用例/<模块>.md`，用例带
  「关联需求」列。
- `doc-kit flow` 支持从 `任务列表/index.md` 导航表发现任务（`TASK-xxx`），并检查
  需求 / 设计 / 用例 / 审核 / 计划链接；默认提醒，`flow.trace_level=error` 可升级。
- 新增 `doc-kit flow context <路径>`：按代码路径输出该读的任务与关联文档。
- SessionStart 按经验记忆的主题路由表注入相关经验指针（确定性匹配，受 1200 字符上限）。

### Changed

- 任务层收敛为「任务导航表 + 进度记忆总账」，不再新增「一任务一份大文档」；旧任务
  文档保留为历史，`flow` 找不到导航行时自动回落。
- `doc-kit-task` / `doc-kit-sync` / `doc-kit-resume` / `doc-kit-plan` 与场景判据同步
  新模型；「已执行」条目带 TASK 编号与需求 / 设计 / 用例 / 审核链接。
- README、AGENTS 文档体系、概要设计与模块设计补充五类文档与追溯链说明。

### Migration

- 升级只新增骨架文件，不覆盖已有任务 / 设计正文；旧 `tasks/*.md` 继续可读。
- 升级会在根 `index.md` 末尾补一个「需求分析」链接（只在缺链接时追加，幂等），
  保证新增的需求索引可达、`doc_lint` 不报 I01。

## [1.1.0] - 2026-12-11

### Added

- Stop 钩子在当前任务由 `doc-kit flow` 管理时顺带运行只读产物检查，把缺口写进拦截
  原因或收尾提示；仍 fail-open，不新增阻断。
- `doc-kit flow start|check|close`：任务开始时记录起点并自动切换进度记忆的「正在执行」；
  收尾时按映射表检查任务文档、索引、模块修改日志、测试设计、测试记录与测试报告，
  通过后写入「已执行」骨架。只做确定性检查，不阻断写入。
- `config.flow`：模块映射（`modules`）、测试路径（`test_paths`）、`require_report`
  与 `strict`；默认不映射任何模块，老项目升级后不会多出错误。

### Changed

- `doc-kit-task` 的「开工交接」改为调用 `doc-kit flow start`；`doc-kit-sync` 增加
  `doc-kit flow check` / `close` 的衔接：收尾优先用 flow close 检查并写「已执行」骨架。
- 本仓库启用 `flow.modules`：`install.py` 与 `tools/doc_kit/*.py` 逐个映射到模块
  详细设计；补齐 `doc_flow`、`doc_symbols`、`messages` 三份设计文档，并加用例守护映射。

## [1.0.1] - 2026-12-10

### Fixed

- 升级时自动清理旧版 `doc-*` skill 目录（未改过的删除，项目改过的保留并提示手动
  处理），避免 Claude 同时加载新旧两套流程。此前普通升级只把它们列为遗留文件，
  必须手工加 `--prune` 才删。

## [1.0.0] - 2026-12-10

v1.0 正式版：包含 A1~A6。相对 0.5.0 新增 A6 的两个流程 skill 并清理测试日志噪音；
对外行为与 0.5.0 一致（skill 改名已在 0.5.0 发布）。

### Added

- `doc-kit-resume`：恢复会话时按「进度记忆 → 用户设定 → 任务文档 → 计划」汇总，
  核对三处记录是否一致；只读，不替用户决定冲突或下一步。
- `doc-kit-plan`：任务与实施计划的双向链接与索引登记；需求澄清与写计划仍分别交给
  `superpowers:brainstorming` 与 `superpowers:writing-plans`。

### Fixed

- 语言安装用例不再在 CI 日志里输出「没有找到 claude 命令，无法自动安装」；命令缺失的
  行为改由专门用例钉住。
- 打包元数据用例读 `VERSION` / `setup.py` 后未关闭文件产生的 `ResourceWarning`。

### Changed

- README 中英同步更新测试数量、平台矩阵与 skill 列表。

## [0.5.0] - 2026-12-10

v1.0 的预览版，包含 A1~A5：双语资产、诊断与清理、CI 与发布工作流、许可与社区文件。

### Added

- 中英双语资产：`kit/**/zh` 与 `kit/**/en` 一一对应，安装器 `--language zh|en` 选择；
  中文项目的路径与章节名保持不变。
- `doc_lint.py` 的消息目录 `tools/doc_kit/messages.py`，lint、钩子、安装器与符号核对
  的所有面向用户文案都从这里取，中英各一份。
- `doc-kit status` 与 `doc-kit doctor`：只读诊断（版本、文档根、语言、钩子、遗留文件、
  哈希与 config 一致性、钩子自检、骨架缺失），退出码 0 正常 / 1 警告 / 2 错误。
- 升级清理：`--prune` 删除未改过的遗留文件，被项目改过的保留并警告；从预设列表移除时
  删除仍是原文的约定章节；`--dry-run --json` 输出动作表；`--migrate-docs-root` 显式迁移
  文档根。
- 新增 skills：`doc-kit-i18n`（双语资产同步）、`doc-kit-triage`（lint 发现分流与基线）、
  `doc-kit-release`（版本、CHANGELOG、tag 与发布清单）。
- GitHub Actions 测试矩阵：ubuntu / windows / macos 各两份 Python（3.8、3.12）；
  `v*` tag 触发的 release 工作流先校验 `VERSION`，再构建 sdist + wheel 并创建 Release。
- 仓库社区文件：`LICENSE`（MIT）、`CONTRIBUTING.md`、`README.en.md`；README 增加
  测试、Release、License 与 Python 版本徽章。
- 进度守卫的 session-start 指针：恢复会话时提示「用户设定」与当前任务的位置。

### Changed

- **破坏性变更**：skill 目录与命令由 `doc-*` 改名为 `doc-kit-*`（例如 `/doc-sync` →
  `/doc-kit-sync`），避免与「修改文档」的动词混淆。已装项目升级后旧目录会作为遗留文件
  列出，用 `--prune` 删除；约定区里的 `<!-- TODO(doc-init) -->` 占位保持不变，升级仍能
  认出「待填写」。
- 安装器不再默认装预设，由 `doc-kit-init` 按仓库证据选择。
- 钩子与 CLI 的输出统一 UTF-8，Windows 代码页不再导致打印中文崩溃；路径判定统一使用
  真实路径，macOS `/private/var` 与 Windows 短长路径不再误判。

### Fixed

- Windows 上 Python 3.8 子进程缺 `SYSTEMROOT` 时静默退出，安装器自检误判为「解释器
  跑不起来」。
- 进度记忆与轮次起点落在同一文件时间戳刻度时，进度守卫把它误判成本轮已同步。
- 清单登记过、磁盘上已不存在的遗留文件不再被反复写回清单。

## [0.4.1] - 2026-12-10

### Fixed

- 测试基础设施收口：`tests/` 的辅助模块、场景测试台与 CI 文本断言补齐。

### Changed

- 版本号升到 0.4.1，为 v1.0 的 CI 与发布工作流做准备。

## [0.4.0] - 2026-12-09

### Changed

- 安装器默认不再装预设（`c-cpp-embedded` / `windows-powershell` 需显式 `--preset`），
  改由 `doc-kit-init` 按仓库证据询问。

### Added

- `doc-kit-init` 首轮访谈会说明项目实际的平台，并替换与项目不符的预设章节。

## [0.3.0] - 2026-12-09

### Added

- 交互式安装：检测到被项目改过的套件文件时询问是否覆盖；检测 superpowers 与 CodeGraph
  并询问是否安装。

## [0.2.0] - 2026-12-08

### Added

- 打包为 pip 包，提供 `doc-kit init` / `doc-kit upgrade` / `doc-kit uninstall` 命令。
- `doc-kit-init` 改为按仓库证据访谈（平台、构建与测试、设计文档现状、历史任务），
  平台规范不再默认 Windows/PowerShell。

### Fixed

- 钩子读取事件 JSON 最多等 2 秒，避免 `UserPromptSubmit` 超时挡住会话。
