<!-- doc-kit:claude begin -->
@AGENTS.md

> 上面一行把 `AGENTS.md` 的规则引进本文件；这个块由 doc-kit 维护，安装后不再改动。下面是这个项目自己的补充内容。
<!-- doc-kit:claude end -->

# doc-kit-ref

本文件只放这个项目的补充内容。通用规则在 `AGENTS.md`，不要在这里重复。

## 构建与测试速查

- 环境前提：Python 3.8+，只依赖标准库；不需要安装任何第三方依赖。
- 全量测试：`python3 -m unittest discover -s tests`。
- 单个测试文件：`python3 -m unittest tests.test_lint -v`；单个用例在类名后再加方法名。
- 文档自检：`python3 tools/doc_kit/doc_lint.py`（0 error / 0 warning）。
- 符号核对：`python3 tools/doc_kit/doc_symbols.py`。
- 自举安装：`python3 install.py --target .`；打包：`pip wheel . -w /tmp/dockit-dist --no-deps`。
- 没有调试 / 发布两套构建；发布前跑全量测试、lint 与 wheel 验收。

## 架构速览

套件本体分四层，目录与职责一一对应：

- **安装层**：`install.py`。命令行入口（`doc-kit init/upgrade/uninstall` 与 `python3 install.py`）、
  文本装配纯函数、文件处置决策、清单与钩子配置合并、`run_install` 主流程。所有写文件都经
  `_safe_target_path` 与原子写。
- **共享库层**：`tools/doc_kit/doc_common.py`。配置读取与校验、文档根定位、路径归一化、排除项、
  容错读文本、文档发现、骨架清单，以及**语言剖面** `profile(language)`（路径、章节名、默认关键词）。
- **检查与钩子层**：`doc_lint.py`（20 条规则、全量 / 单文件、基线、命令行）、`doc_hooks.py`
  （五个 Claude Code 事件 + `selftest` / `skip-once` / `guard-on`，全部 fail-open）、
  `doc_symbols.py`（按外部规则表核对文档声明的符号）。
- **资产层**：`kit/agents/`（AGENTS 核心、约定底稿、CLAUDE 模板、gitignore 正文）、
  `kit/docs/`（24 份文档骨架）、`kit/presets/`（可选预设）、`kit/skills/`（七个 skill 正文）；
  `.claude/skills/` 是仓库自己的安装产物。

启动顺序：命令行 → `parse_args` → `run_install`（预检 → 规划动作表 → 执行 → 写清单）；
钩子 → 读事件 JSON → `resolve_project` 找项目根与配置 → 对应事件处理 → 输出并退出。

数据流：配置与语言剖面 → 规则 / 钩子 / 安装器共用；文档树 → `iter_md_files` → 规则产出发现 →
级别与基线 → 汇总。新增宿主或语言时，先扩剖面与消息目录，再改安装器的源码映射，不在规则里写分支。

## 最容易违反的硬约束

1. **只用 Python 标准库、兼容 3.8+**：引入第三方依赖会破坏「装进任意项目即可运行」的前提。
2. **钩子必须 fail-open**：读不到输入、内部异常、解释器探测失败都要静默退出 0；读标准输入最多等 2 秒，绝不能卡住会话。
3. **规则不得写死中文路径或章节名**：一律从 `LintContext.profile` 取值，否则英文项目会退回中文结构。
4. **安装器不得覆盖项目改过的文件**：受管块标记必须成对，目标文件内容与清单哈希不同就「保留并警告」，写文件必须原子化。
5. **`kit_owned_files()` 的目标路径是冻结契约**：资产换目录只能改源码映射 `kit_source_path()`，清单键与目标项目路径不能变。
6. **自举零重写**：`python3 install.py --target .` 只能登记哈希，不能重写套件自有文件；`.claude/skills` 与 `kit/skills/zh` 必须逐字节一致。
7. **修改后必须验证**：全量 `unittest` 通过、`doc_lint` 0/0；行为变化要有先失败后通过的用例。
