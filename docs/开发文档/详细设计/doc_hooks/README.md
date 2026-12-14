# doc_hooks 模块详细设计

更新日期：2026-12-11

## 模块概述

`tools/doc_kit/doc_hooks.py` 把 Claude Code 的钩子事件变成五个自动动作：会话启动注入
「正在执行」摘要、提示词提交识别临时任务与上下文不足、文件写完立刻做单文档检查、
压缩前提醒写回进度、收尾守卫检查代码改动是否同步进度记忆。存在 `.doc-kit/flow.json`
时，收尾守卫还会只读运行一次 `doc_flow.check_project()`，把任务产物缺口写进拦截原因或
收尾提示。它同时提供安装器生成 settings.json 片段的函数，以及 `selftest` /
`skip-once` / `guard-on` 三个人工子命令。

## 职责与边界

负责：

- 事件协议：读 stdin JSON、找项目根、读配置、确认钩子启用。
- 五个事件的输出与退出码；三个维护子命令。
- 轮次状态（改动的文件快照、临时任务标记、拦截次数）的读写与清理。
- 生成跨平台钩子命令与 settings 片段；识别本套件的钩子条目。
- 收尾时读取 flow 状态，汇总强项缺口；不写 flow 状态、不改变拦截次数。

不负责：

- 不实现文档规则（复用 `doc_lint.lint_files`）。
- 不修改项目业务文件；只写自己的状态目录。
- 任何异常都不阻塞会话：fail-open，退出 0。

## 接口定义

```text
tuple handle(name: str, payload: dict)
  参数：name 事件名或子命令；payload 事件 JSON
  返回：(退出码, stdout, stderr)；未知事件按用法错误处理

dict hook_settings(python_cmd: str = None)
  返回：安装器合并进 .claude/settings.json 的钩子片段（五个事件）

str shell_command(subcommand: str)
  返回：跨平台单行 shell 命令；解释器按 python3 → python → py -3 实测探测

str find_project_root(start: str, env: dict = None)
  返回：项目根绝对路径；找不到时 None

tuple resolve_project(start: str, environ: dict = None)
  返回：(项目根, 完整配置)；找不到根、配置损坏或钩子关闭时 None

str progress_path(project_root, config)
str memory_path(project_root, config)
str draft_path(project_root, config)
  返回：三个记忆文件按配置语言的绝对路径（中文 记忆/*.md，英文 memory/*.md）

dict load_state(session_id: str) / None save_state(state: dict)
  说明：读写 <状态目录>/<清洗后的会话号>.json；损坏状态按无状态处理

bool hooks_enabled(config, environ=None)
  说明：环境变量 DOC_KIT_HOOKS=off 或 config.hooks.enabled=false 时关闭

list[dict] _flow_gaps(project_root, config)
  参数：项目根与完整配置
  返回：flow 强项缺口（id / level / status / path / hint）；无状态、非 git、
        任务缺失或任何异常时返回空列表（fail-open）
```

## 数据结构

### 事件与输出

| 事件 | 触发时机 | 输出 |
| --- | --- | --- |
| `session-start` | 启动 / 恢复 / 压缩后 | 首行提示 + 指针 + 经验指针 + 进度记忆「正在执行」摘要（正文含经验指针最多 20 行、每行 200 字符、总 1200 字符） |
| `prompt-submit` | 用户提交提示词 | 记录轮次起点与 git 快照；命中临时关键词注入「不更新进度」；命中上下文关键词提醒写回 |
| `post-tool` | Edit/Write 之后 | 单文档 lint；有 error 时写 stderr 并退出 2，否则放行 |
| `pre-compact` | 压缩前 | 配置的压缩提醒 + 三个记忆文件相对路径 |
| `stop` | 一轮结束 | 代码改动未同步进度时输出 `{"decision":"block","reason":...}`；第二次放行并给 systemMessage；存在 flow 状态时把强项缺口并入 reason / systemMessage，不新增拦截 |

### 轮次状态

`version`、`session_id`、`project_root`、`turn_start`、`snapshot`（轮次开始时的 git 路径状态）、
`blocks`、`temp_mode`、`temp_released_at`。状态目录默认在系统临时目录下的 doc-kit 子目录，
可用 `DOC_KIT_STATE_DIR` 覆盖；旧状态按空闲时间清理。

## 流程

```text
main(argv)
  ├─ 子命令 selftest / skip-once / guard-on → 直接执行
  └─ 事件子命令 → _read_stdin_payload（守护线程，最多 2 秒）
       └─ handle(name, payload)
            ├─ post-tool：按被改文件定位项目根，lint_files，只看 error
            ├─ stop：prompt-submit 记录的轮次 → changed_set（git 快照 + 当前状态）
            │         → 进度文件 mtime >= turn_start 则放行，否则 block
            │         → 有 .doc-kit/flow.json 时追加 flow 强项缺口（只读）
            └─ 其余：resolve_project → 事件处理 → 输出
```

任何一步失败（找不到项目、配置损坏、内部异常、解释器不可用）都静默退出 0；`DOC_KIT_DEBUG=1`
时把内部异常写到 stderr，便于排查但不改变放行。

## 依赖

- `doc_common`：配置、文档根、路径、语言剖面。
- `doc_lint`：单文件检查。
- git：轮次快照与改动集；git 不可用时守卫按「无法判断」放行。
- Claude Code 的钩子协议与 shell 环境；Windows 需要 Git Bash，缺失时安装器给提示。

## 测试要点

- 五种 fail-open：空 stdin、非 JSON、数组、损坏 JSON、内部异常。
- 会话启动：中文 / 英文进度文件、章节为空、文件缺失、行数与长度上限。
- 进度守卫：改代码未更新 / 更新后放行 / 新增与删除文件 / 重命名 / 新目录 / 超过 10 个文件折叠 / 临时任务 / scope。
- post-tool：AGENTS.md、文档根外文件、排除项、基线、Windows 风格路径。
- 状态与子命令：skip-once、guard-on、selftest、旧状态清理。
- flow 缺口：拦截原因包含缺口、已同步进度时走 systemMessage、无状态时返回空且不报错。
- 设置片段：shell / exec form、自定义解释器、幂等合并。
- 用例：`tests/test_hooks.py`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-03 | 0.1.0 | 初版：五个事件、三个人工子命令、fail-open |
| 2026-12-09 | 0.2.1 | stdin 读取加 2 秒上限，避免钩子超时 |
| 2026-12-10 | 0.4.0 | A1：记忆路径与进度章节改用语言剖面 |
| 2026-12-11 | 1.0.0 | 进度守卫使用 flow 的改动口径 |
| 2026-12-11 | 1.1.0 | Stop 钩子只读运行 flow 检查，缺口写入拦截原因 / systemMessage |
| 2026-12-12 | 1.1.1 | SessionStart 注入与任务匹配的经验指针（确定性双字 / 词重叠） |
| 2026-12-14 | 1.1.2 | TASK 指针、经验匹配停用词、公开 find_chapter |
| 2026-12-14 | 1.1.3 | 指针只看「正在执行」；TASK 正则识别 CJK 边界 |
