# install 模块详细设计

更新日期：2026-12-16

## 模块概述

`install.py` 是套件的安装 / 升级 / 卸载入口，也是 `doc-kit` 命令行的实现。它把
`kit/` 资产渲染后装进目标项目：复制套件脚本与 skills、补文档骨架、装配 AGENTS / CLAUDE
受管块与 `.gitignore`、合并钩子设置、生成安装清单。核心原则是「项目内容优先」：
只动受管块与清单登记过的套件文件，项目改过的一律保留并警告。`doc-kit` 命令还负责
`status` / `doctor` 只读诊断，以及把 `flow` 子命令转交给 `doc_flow.py`；升级时自动
清理未被项目改过的旧 `doc-*` skill 文件。

## 职责与边界

负责：

- 命令行解析与选项合并（文档根、预设、钩子开关、设置文件、解释器、`--dry-run`、`--force`）。
- 预检：Python 版本、目标目录、套件完整性、外来安装痕迹、设置文件可读。
- 规划动作表并执行：新增 / 替换 / 跳过 / 保留 / 合并配置 / 合并钩子。
- 清单与哈希、原子写、备份、符号链接逃逸防护。
- 子命令路由：`init` / `upgrade` / `uninstall`、只读 `status` / `doctor`，以及
  `flow`（延迟导入 `doc_flow`，参数原样转交）。
- 升级清理：清单里登记过的旧 `doc-*` skill 文件，内容未改则删除，改过则保留并警告。
- 卸载：只删清单登记且未被项目改过的套件文件，保留文档与项目正文。

不负责：

- 不生成业务文档内容；骨架只补缺失。
- 不实现文档规则或钩子事件逻辑（复用 `doc_common` / `doc_hooks`）。
- 不在项目里自动提交 git。

## 接口定义

```text
int main(argv=None)
  返回：0 成功；1 有「保留（项目改过）」或钩子自检失败；2 用法 / 配置 / 预检错误
  说明：argv[0] == "flow" 时把 argv[1:] 交给 doc_flow.main()，退出码沿用

int run_status(argv) / int run_doctor(argv)
  参数：只读子命令参数（--target / --json 等，按实现）
  返回：0 正常；1 有警告；2 用法或读取错误
  说明：不修改任何文件

int run_install(args)
  参数：parse_args 返回的命名空间（target、docs_root、preset、hooks、settings、
        python_cmd、dry_run、force、yes）
  返回：0 / 1；InstallerError 由 main 打印并转 2

int run_uninstall(args)
  返回：0 / 1 / 2，语义同 run_install

list kit_owned_files(kit_root=KIT_ROOT, language="zh")
  返回：要复制进项目的目标相对路径（tools/doc_kit/** 与 .claude/skills/*/SKILL.md），已排序

list missing_kit_files(kit_root=KIT_ROOT, language="zh")
  返回：按语言检查真实源文件后缺失的路径；套件完整时为 []

str kit_source_path(rel, language="zh")
  返回：目标项目相对路径映射回套件源（skills / agents / docs / presets / tools）

str decide_file_action(target_path, recorded, new_hash, force)
  返回："copy" / "skip" / "keep"

str validate_docs_root(docs_root)
  返回：规范化后的文档根（去掉反斜杠与结尾斜杠）
  错误码：绝对路径、空段、`..` 逃逸时抛 InstallerError

dict merged_config(existing, docs_root)
  返回：默认配置 + 项目现有配置合并后的结果

dict hook_settings(python_cmd=None)（来自 doc_hooks）
  返回：安装进 settings 的五个钩子片段
```

## 数据结构

- `Plan`：按顺序收集动作 `(标签, 相对路径, 类别, 可调用动作)`，`--dry-run` 只打印不执行。
- 清单 `tools/doc_kit/kit_manifest.json`：`kit_version`、`docs_root`、`language`（A2 起）、
  `presets`、`hooks`（enabled / settings / python_cmd）、`files`（相对路径 → 内容哈希）。
- `MergeH2Sections`：预设片段按同名 H2 合并，只替换仍为 TODO 或空的章节。
- 受管块标记：`<!-- doc-kit:core|conventions|claude begin/end -->`、`# >>> doc-kit begin >>>`。

## 流程

```text
run_install
  ├─ 预检：check_python / 目标存在 / missing_kit_files / 外来安装痕迹
  ├─ 读清单与配置 → resolve_options → validate_docs_root → merged_config
  ├─ 规划：
  │   ├─ kit_owned_files：逐文件 decide_file_action（copy / skip / keep）
  │   ├─ config.json：新增 / 合并配置
  │   ├─ doc_symbols.json：只补缺失的 rules 键
  │   ├─ 骨架：只补缺失；按语言取模板渲染
  │   ├─ AGENTS.md：升级替换核心块、约定块归项目
  │   ├─ CLAUDE.md：升级不动引用块；文件被删才重建
  │   ├─ .gitignore：追加受管块，已忽略的行不重复
  │   └─ settings：选中文件合并钩子，另一个摘掉本套件钩子
  ├─ 旧 skill 清理：清单登记、内容未改的 doc-* 文件直接删除
  ├─ --dry-run 只打印动作表
  ├─ 执行动作（原子写、必要时备份）
  └─ 写清单（最后一步）
```

升级语义：语言切换只替换套件受管内容；项目已填写文档不动。预设移除（A4）只删仍是
预设原文的章节，项目改过的保留并提示用 `doc-kit-init` 收敛。1.1.1 起，升级若发现
根索引缺少需求分析链接，会在末尾追加一段（只增不改、幂等），保证新骨架可达。升级
检测任务索引仍含旧冗余视图时，只提示运行 `doc-kit flow task compact` 查看清理计划，
不自动改写用户索引。

## 依赖

- `doc_common`：骨架清单、默认配置、语言剖面、配置校验。
- `doc_hooks`：钩子设置片段、selftest、处理器识别。
- Python 标准库：`argparse`、`hashlib`、`json`、`os`、`re`、`shutil`、`stat`、`subprocess`、`tempfile`。
- git（项目名识别与部分升级判断）；不是硬依赖。

## 交互选择菜单

交互式安装（真实终端且非 `--yes`）的所有选择统一用标准库终端单选菜单：`↑/↓` 移动、
`Enter` 确认、数字键直接选择；非 TTY/CI/`--yes` 不弹菜单并走默认值。用于资产语言、
覆盖已改文件、是否安装 superpowers、是否安装 CodeGraph；不再用 `input()` 文本输入。

## 测试要点

- 空项目、幂等升级、项目内容逐字节保留、约定区升级保持、改过的 skill 保留并警告。
- 外来钩子合并后仍在；卸载保留文档 / 约定区正文 / 外来钩子。
- `--docs-root`、`--preset none`、`--hooks`、`--settings local`、`--python-cmd`、`--dry-run`、`--force`。
- 清单损坏、配置损坏、受管块残缺、符号链接逃逸、目标 == 套件源的自举零重写。
- A1：`kit_owned_files()` 目标路径冻结、`kit_source_path()` 覆盖四类资产、`.claude/skills` 与 `kit/skills/zh` 一致。
- 用例：`tests/test_install.py`、`tests/test_scenarios.py`、`tests/test_bootstrap.py`、`tests/test_cli.py`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-03 | 0.1.0 | 初版：安装 / 升级 / 卸载、受管块、清单、钩子设置 |
| 2026-12-09 | 0.2.0 | 打包为 pip 包，新增 `doc-kit init/upgrade/uninstall` |
| 2026-12-09 | 0.2.2~0.2.3 | 按仓库证据访谈；superpowers 引导 |
| 2026-12-09 | 0.3.0 | 交互式安装：冲突询问、可选依赖引导 |
| 2026-12-15 | 1.4.0 | 交互选择统一为终端单选菜单（语言 / 覆盖 / superpowers / CodeGraph） |
| 2026-12-15 | 1.4.1 | 升级旧任务提示改为只统计未登记旧任务文档，已登记的历史原文不再误报 |
| 2026-12-16 | 1.5.0 | 升级检测新格式索引仍含冗余视图时提示 flow task compact |
| 2026-12-09 | 0.4.0 | 首次安装默认不装预设 |
| 2026-12-10 | 0.4.0 | A1：资产按语言分目录、`kit_source_path()` 源码映射（进行中） |
| 2026-12-10 | 0.5.0 | 技能改名为 `doc-kit-*`；新增 `status` / `doctor` 只读诊断 |
| 2026-12-10 | 1.0.0 | v1.0 通用化发布：预设、英文资产、打包与升级路径收口 |
| 2026-12-10 | 1.0.1 | 升级自动清理未改过的旧 `doc-*` skill 文件 |
| 2026-12-11 | 1.1.0 | 新增 `flow` 子命令路由（延迟导入 `doc_flow`） |
| 2026-12-12 | 1.1.1 | 骨架新增需求分析与模块用例模板，随语言剖面安装 |
| 2026-12-14 | 1.1.2 | 迁移按链接解析并按根索引语言选择标题 |
| 2026-12-14 | 1.1.3 | 迁移标题优先配置语言 |
| 2026-12-14 | 1.2.0 | 升级时检测旧任务生成物并提示迁移 |
