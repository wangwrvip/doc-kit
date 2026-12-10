# doc-kit 实施计划 2：钩子（doc_hooks.py）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 做出钩子脚本 `doc_hooks.py`（8 个子命令）和写进 Claude Code 配置的钩子片段生成器；任何情况下都不挡住工作（fail-open）。

**Architecture:** `doc_hooks.py` 是一个入口脚本：读标准输入里的 JSON，按第一个参数分发到 `handle()`，把结果写到标准输出 / 标准错误并返回退出码；最外层的 `main()` 兜住一切异常并返回 0。项目根从起点逐级向上找 `tools/doc_kit/config.json`。轮次状态记在系统临时目录的 JSON 里。「写完即检」直接调用计划 1 的 `doc_lint.lint_files`。钩子配置（事件、matcher、超时、命令模板）由 `hook_settings()` 生成，计划 3 的安装器只负责把它合并进设置文件。

**Tech Stack:** Python 3.8+ 标准库（`json`、`subprocess`、`tempfile`、`re`）；测试用 `unittest` 与 `unittest.mock`。

**Spec:** `docs/superpowers/specs/2026-11-28-doc-kit-design.md`（在套件根下）。本计划对应它的 5.8、5.9 第 7 步里调用 `selftest` 的方式、5.10，以及第 7 节的 V4、V5、V12。

## 约定

与计划 1 相同，再补三条：

- 测试文件 `tests/test_hooks.py` 的开头同样是固定几行加 `import kitpath`，然后是：

  ```python
  import contextlib
  import io
  import json
  import shutil
  import subprocess
  import sys
  import tempfile
  import time
  import unittest
  import unittest.mock

  import doc_common  # noqa: E402
  import doc_hooks  # noqa: E402
  import doc_lint  # noqa: E402
  ```

- 下文的事件输入（Claude Code 传给钩子的 JSON）用一个辅助函数生成：`payload_for(root, **extra)`，默认是 `{"cwd": <项目根>, "session_id": "s1"}`。
- 测试里的时间靠替换 `doc_hooks._now()` 拨动；状态目录靠环境变量 `DOC_KIT_STATE_DIR` 指到临时目录。

## Global Constraints

- **fail-open**（设计 C8）：读不到标准输入、不是 JSON、内部任何异常 → 退出 0 且不输出。`DOC_KIT_DEBUG=1` 时把 traceback 写到 stderr。唯一会返回非 0 的情况是 `post-tool` 发现文档 error（返回 2，stderr 回给 Claude）和人工把子命令打错（返回 2）。
- **只写状态文件**：`<系统临时目录>/doc-kit/<session_id>.json`（测试用 `DOC_KIT_STATE_DIR` 重定向）。不写项目里的任何文件。
- git 命令一律写成 `git -C <项目根> --no-optional-locks …`，不依赖当前目录，也不抢索引锁。
- 标准输入输出显式 UTF-8（Windows 管道默认是本地代码页）。
- Windows 路径里的反斜杠在比较之前一律换成 `/`。
- **不能假定 `cwd` 就是项目根**：Claude 执行过 `cd` 之后它就不是了。项目根 = 离起点最近的、含 `tools/doc_kit/config.json` 的目录。
- 注释、3.8 兼容、中文输出、提交方式的要求与计划 1 的 Global Constraints 相同。
- 不做端到端的 `claude -p` 验证（设计的 V10 默认不做，要做需要用户同意）。
- 钩子命令模板是设计 5.8 定稿的那一条，逐字不能改（任务 7 的测试把它钉死）。

## 文件结构

| 文件 | 职责 |
| --- | --- |
| `tools/doc_kit/doc_hooks.py` | 8 个子命令、项目根解析、轮次状态、变更集计算、钩子配置生成 |
| `tests/test_hooks.py` | 契约测试（V4）、守卫场景（V5）、钩子命令模板在真实 shell 里的行为（V12） |

## Review Focus

设计里隐含、各任务的测试原本不会直接覆盖、最容易伤到使用者的五种情况。每一项后面写明归哪个任务，测试已经加进那个任务。

1. `session_id` 缺失，或者带路径分隔符（`../x`）：不能把状态文件写到状态目录外面去，也不能崩。（任务 1）
2. `cwd` 指向的目录已经不存在（Claude 进去之后被删了）：仍然要能靠 `CLAUDE_PROJECT_DIR` 找到项目根。（任务 1）
3. 配置文件损坏（不是 JSON）：钩子必须放行，不能返回 2，也不能崩。（任务 1）
4. 状态文件损坏：当作没有开放的轮次，放行。（任务 1）
5. `git status` 里出现重命名（一条记录带两个路径）：变更集计算不能崩，并且按新路径列出。（任务 5）

---

### Task 1: `doc_hooks.py` 骨架——fail-open、项目根、状态文件、selftest

**Files:**
- Create: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（新建）

**Interfaces:**
- Consumes：计划 1 的 `doc_common.load_config / ConfigError / default_config / rel_posix / fnmatch_path`（`doc_lint.section_body` 从任务 2 起用，`doc_lint.lint_files` 从任务 4 起用）
- Produces：

  ```text
  SUBCOMMANDS = ("session-start", "prompt-submit", "post-tool", "pre-compact", "stop",
                 "selftest", "skip-once", "guard-on")
  DISABLE_ENV = "DOC_KIT_HOOKS"          # 值为 off 时整套钩子关闭
  DEBUG_ENV = "DOC_KIT_DEBUG"
  STATE_DIR_ENV = "DOC_KIT_STATE_DIR"
  STATE_VERSION = 1
  STATE_MAX_AGE = 86400                  # 秒：超过它的状态文件在每次运行时顺手删除
  MTIME_GRACE = 1.0                      # 秒：修改时间比轮次起点晚这么久，才算本轮改的

  def normalize_path(path: str) -> str            # 反斜杠换成斜杠
  def find_project_root(start: str, env: dict = None) -> str | None
  #   1) 从 start 逐级向上找含 tools/doc_kit/config.json 的目录
  #   2) env（默认 os.environ）里 CLAUDE_PROJECT_DIR 指向的目录（它自己得含配置文件）
  #   3) 本脚本所在目录的上两级（套件自己的根）——每次调用时按当时的 __file__ 算，不要缓存成模块常量
  #   （测试会替换 doc_hooks.__file__ 来模拟「哪里都没装」）
  #   三步都没有 → None
  def hooks_enabled(config: dict, environ: dict = None) -> bool
  def state_dir(environ: dict = None) -> str
  def state_path(session_id: str) -> str | None   # session_id 里的非法字符换成 _；空的 session_id 返回 None
  def load_state(session_id: str) -> dict | None  # 读不了或不是 JSON → None
  def save_state(state: dict) -> None             # state["session_id"] 为空时不写；状态目录不存在就先建出来
  def close_turn(session_id: str) -> None         # 删除状态文件
  def cleanup_old_states(now: float) -> int       # 删除 24 小时前的状态文件，返回删了几个
  def _now() -> float                             # 当前时间（epoch 秒）；测试替换它来拨时钟
  def _cwd() -> str                               # 当前目录；取不到返回空串
  def handle(name: str, payload: dict) -> tuple   # (退出码, 标准输出, 标准错误)：所有子命令的统一入口
  def main(argv=None) -> int
  ```

  状态文件的内容（`version` 就是 `STATE_VERSION`）：

  ```json
  {"version": 1, "session_id": "…", "project_root": "<绝对路径>", "turn_start": 1764480000.0,
   "snapshot": ["<绝对路径>", "…"], "blocks": 0, "temp_mode": false, "temp_released_at": null}
  ```

  `snapshot` 是轮次开始时 `git status --porcelain -z` 里的路径集合（绝对路径、用 `/` 分隔），不是 git 仓库时为 `null`。
  git 会把整个未跟踪目录折叠成一条以 `/` 结尾的记录（`?? docs/`）；这类目录项丢弃，只留文件路径。

  本任务里 `handle()` 只实现 `selftest`，其余子命令先一律返回 `(0, "", "")`，任务 2~6 逐个填上。`main()` 的行为现在就要完整：

  - 第一个参数不在 `SUBCOMMANDS` 里 → stderr 写一行用法，返回 2。
  - `selftest`、`skip-once`、`guard-on` 不读标准输入；其余子命令读标准输入——流上有 `buffer` 属性就读 bytes 再按 UTF-8 解码，没有（测试里的 `StringIO`）就直接读文本。读到空的、解码失败的、不是 JSON 的、不是对象的 → 返回 0。
  - 调 `handle()`；**任何异常** → 返回 0，`DOC_KIT_DEBUG=1` 时把 traceback 写到 stderr。
  - 输出同理：流上有 `buffer` 属性就写 UTF-8 编码后的 bytes，没有就直接写文本。

- [ ] **Step 1: 写失败测试**（新建 `tests/test_hooks.py`：先写「约定」里的导入，再写下面的内容）

```python
PROGRESS = ("# 进度记忆\n\n## 正在执行\n\n- 当前任务：示例任务（任务 3）\n- 关注文件：a.cpp\n\n"
            "## 计划执行\n\n（无）\n\n## 已执行\n\n")
HEADER = "[doc-kit] 恢复工作时先读进度记忆的「正在执行」：docs/开发文档/记忆/进度记忆.md"


def norm(path):
    """比较路径之前先归一化。"""
    return os.path.normcase(os.path.normpath(path))


def payload_for(root, **extra):
    """一个典型的事件输入：cwd 在项目根，会话号 s1。"""
    data = {"cwd": root, "session_id": "s1"}
    data.update(extra)
    return data


def state(sid, **fields):
    """一份完整的轮次状态。"""
    data = {"version": 1, "session_id": sid, "project_root": "/p", "turn_start": 1.0, "snapshot": [],
            "blocks": 0, "temp_mode": False, "temp_released_at": None}
    data.update(fields)
    return data


class HookCase(unittest.TestCase):
    """钩子测试的公共准备：状态目录指到临时目录，环境变量清到已知状态。"""

    def setUp(self):
        self.state_dir = tempfile.mkdtemp(prefix="dockit-state-")
        self.addCleanup(shutil.rmtree, self.state_dir, True)
        patcher = unittest.mock.patch.dict(os.environ, {"DOC_KIT_STATE_DIR": self.state_dir,
                                                        "CLAUDE_PROJECT_DIR": ""})
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("DOC_KIT_HOOKS", None)
        os.environ.pop("DOC_KIT_DEBUG", None)

    def not_installed(self):
        """返回一个上下文：把脚本位置指到空处。

        测试里脚本在套件目录下，项目根解析的第 3 步（脚本所在目录的上两级）会落到套件根。
        这个上下文配合「cwd 与环境变量都不指向任何项目」，用来模拟哪里都没装。
        """
        return unittest.mock.patch.object(
            doc_hooks, "__file__", os.path.join(self.state_dir, "nowhere", "tools", "doc_kit", "doc_hooks.py"))

    def project(self, files=None, config=None, git=False):
        """搭一个装了套件的临时项目（有 config.json，默认还有一份进度记忆），返回项目根。"""
        root = kitpath.make_project(files if files is not None else {"记忆/进度记忆.md": PROGRESS},
                                    {} if config is None else config, git=git)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def run_main(self, args, stdin=""):
        """跑命令行入口，返回 (退出码, 标准输出, 标准错误)。"""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                unittest.mock.patch.object(sys, "stdin", io.StringIO(stdin)):
            code = doc_hooks.main(args)
        return code, out.getvalue(), err.getvalue()

    def at(self, now, name, payload):
        """把时钟拨到 now，跑一次子命令。"""
        with unittest.mock.patch.object(doc_hooks, "_now", return_value=now):
            return doc_hooks.handle(name, payload)


class TestFailOpen(HookCase):
    """V4：钩子契约——读不到输入、输入不是 JSON、内部异常，一律放行。"""

    def test_bad_stdin_releases(self):
        for name in ("session-start", "prompt-submit", "post-tool", "pre-compact", "stop"):
            for stdin in ("", "不是 JSON", "[1, 2]", '{"x":'):
                with self.subTest(name=name, stdin=stdin):
                    self.assertEqual(self.run_main([name], stdin), (0, "", ""))

    def test_internal_exception_releases(self):
        boom = unittest.mock.patch.object(doc_hooks, "handle", side_effect=RuntimeError("boom"))
        with boom:
            self.assertEqual(self.run_main(["stop"], "{}"), (0, "", ""))
        with boom, unittest.mock.patch.dict(os.environ, {"DOC_KIT_DEBUG": "1"}):
            code, out, err = self.run_main(["stop"], "{}")
            self.assertEqual((code, "RuntimeError" in err), (0, True))

    def test_unknown_subcommand_is_usage_error(self):
        self.assertEqual(self.run_main(["nope"], "{}")[0], 2)

    def test_broken_config_releases(self):
        root = self.project()
        with open(os.path.join(root, "tools", "doc_kit", "config.json"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        payloads = [("session-start", payload_for(root)),
                    ("prompt-submit", payload_for(root, prompt="x")),
                    ("post-tool", payload_for(root, tool_input={"file_path": root + "/x.md"})),
                    ("pre-compact", payload_for(root)),
                    ("stop", payload_for(root))]
        for name, payload in payloads:
            with self.subTest(name):
                self.assertEqual(self.run_main([name], json.dumps(payload)), (0, "", ""))


class TestProjectRoot(HookCase):
    def setUp(self):
        super().setUp()
        self.base = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = os.path.join(self.base, "proj")
        kitpath.write_config(self.root, {})
        self.env = {"CLAUDE_PROJECT_DIR": self.root}
        # 除了专门测第 3 步回落的那个用例，都把脚本位置指到空处
        self.real_file = doc_hooks.__file__
        doc_hooks.__file__ = os.path.join(self.base, "nowhere", "tools", "doc_kit", "doc_hooks.py")
        self.addCleanup(setattr, doc_hooks, "__file__", self.real_file)

    def test_walks_up_from_the_start(self):
        deep = os.path.join(self.root, "platform", "gcc")
        os.makedirs(deep)
        self.assertEqual(norm(doc_hooks.find_project_root(deep, self.env)), norm(self.root))

    def test_falls_back_to_claude_project_dir(self):
        other = os.path.join(self.base, "elsewhere")
        os.makedirs(other)
        self.assertEqual(norm(doc_hooks.find_project_root(other, self.env)), norm(self.root))

    def test_missing_start_still_falls_back(self):
        gone = os.path.join(self.root, "deleted", "dir")
        self.assertEqual(norm(doc_hooks.find_project_root(gone, self.env)), norm(self.root))

    def test_none_when_nowhere_installed(self):
        other = os.path.join(self.base, "elsewhere")
        os.makedirs(other)
        self.assertIsNone(doc_hooks.find_project_root(other, {"CLAUDE_PROJECT_DIR": other}))

    def test_falls_back_to_the_script_location(self):
        # 套件自己就是第一个被安装的项目：脚本所在目录的上两级是套件根，那里有 config.json
        doc_hooks.__file__ = self.real_file
        self.assertEqual(norm(doc_hooks.find_project_root(self.base, {})), norm(kitpath.KIT_ROOT))

    def test_windows_style_start(self):
        deep = os.path.join(self.root, "platform").replace(os.sep, "\\")
        self.assertEqual(norm(doc_hooks.find_project_root(deep, self.env)), norm(self.root))


class TestState(HookCase):
    def test_save_load_close(self):
        doc_hooks.save_state(state("s1", project_root="/x"))
        self.assertEqual(doc_hooks.load_state("s1")["project_root"], "/x")
        doc_hooks.close_turn("s1")
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_session_id_cannot_escape_the_state_dir(self):
        for bad in ("../../evil", "a/b", "..\\..\\x", "中文 会话"):
            with self.subTest(bad=bad):
                path = doc_hooks.state_path(bad)
                self.assertEqual(norm(os.path.dirname(path)), norm(self.state_dir))
                self.assertNotIn(os.sep, os.path.basename(path))
                doc_hooks.save_state(state(bad))
        self.assertEqual(len(os.listdir(self.state_dir)), 4)

    def test_missing_session_id_means_no_state(self):
        self.assertIsNone(doc_hooks.state_path(""))
        self.assertIsNone(doc_hooks.load_state(""))
        doc_hooks.save_state(state(""))
        self.assertEqual(os.listdir(self.state_dir), [])

    def test_corrupt_state_file_means_no_turn(self):
        with open(doc_hooks.state_path("s1"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_cleanup_removes_only_old_states(self):
        doc_hooks.save_state(state("old"))
        doc_hooks.save_state(state("new"))
        stale = time.time() - 2 * 86400
        os.utime(doc_hooks.state_path("old"), (stale, stale))
        self.assertEqual(doc_hooks.cleanup_old_states(now=time.time()), 1)
        self.assertIsNone(doc_hooks.load_state("old"))
        self.assertIsNotNone(doc_hooks.load_state("new"))

    def test_every_run_cleans_up(self):
        doc_hooks.save_state(state("old"))
        stale = time.time() - 2 * 86400
        os.utime(doc_hooks.state_path("old"), (stale, stale))
        doc_hooks.handle("selftest", {})
        self.assertIsNone(doc_hooks.load_state("old"))


class TestSelftest(HookCase):
    def selftest(self, root, extra_env=None):
        environ = {"CLAUDE_PROJECT_DIR": root} if root else {}
        environ.update(extra_env or {})
        with unittest.mock.patch.dict(os.environ, environ), \
                unittest.mock.patch.object(doc_hooks, "_cwd", return_value=root or self.state_dir):
            return doc_hooks.handle("selftest", {})

    def test_first_line_format(self):
        root = self.project()
        code, out, err = self.selftest(root)
        self.assertEqual((code, err), (0, ""))
        first = out.splitlines()[0]
        self.assertRegex(first, r"^doc-kit selftest: python=\d+\.\d+\.\d+ exe=.+ root=.+ hooks=(on|off)$")
        self.assertTrue(first.endswith("root=%s hooks=on" % doc_hooks.find_project_root(root)))

    def test_reports_off_when_disabled(self):
        root = self.project()
        code, out, _ = self.selftest(root, {"DOC_KIT_HOOKS": "off"})
        self.assertEqual((code, out.splitlines()[0].endswith("hooks=off")), (0, True))

    def test_always_exits_zero(self):
        boom = unittest.mock.patch.object(doc_hooks, "load_config", side_effect=RuntimeError("boom"))
        with boom:
            self.assertEqual(self.run_main(["selftest"]), (0, "", ""))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: `tests/test_hooks.py` 导入失败，`ModuleNotFoundError: No module named 'doc_hooks'`；原有 127 个用例不受影响

- [ ] **Step 3: 写 `tools/doc_kit/doc_hooks.py` 的骨架**

- 模块顶部 `from __future__ import annotations`。先设「运行时不写字节码」：
  ```python
  import sys
  if __name__ == "__main__":
      sys.dont_write_bytecode = True
  ```
  然后是**显式导入**：`from doc_common import ConfigError, default_config, fnmatch_path, load_config, rel_posix`，再 `import doc_lint`（同目录）。显式导入让测试能 `patch.object(doc_hooks, "load_config", …)`；被当作脚本运行时 Python 自动把脚本所在目录放进搜索路径，不需要额外处理。
- `handle()` 一进来先 `cleanup_old_states(_now())`，再按子命令分发。
- **`selftest`**：项目根按 `find_project_root(_cwd(), os.environ)` 解析，找不到就用默认配置。输出只有一行：`doc-kit selftest: python=<版本> exe=<sys.executable> root=<项目根或 none> hooks=<on 或 off>`。自己恒为 `(0, 那一行, "")`。
- **`hooks_enabled`**：环境变量 `DOC_KIT_HOOKS` 的值是 `off`，或配置里 `hooks.enabled` 是假 → `False`。
- **状态文件名**：`re.sub(r"[^A-Za-z0-9_-]", "_", session_id)[:100] + ".json"`。
- **`git_output`**：不要自己再写一份，直接用计划 1 的 `doc_lint.git_output(项目根, *args)`——它返回三元组 `(退出码, 标准输出, 标准错误)`，git 不可用时退出码是 127。本文件里凡是调它的地方按三元组解包。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 127 个 + 新 19 个，共 146 个用例，1 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): 入口骨架——fail-open、项目根解析、轮次状态文件、selftest"
```

---

### Task 2: session-start（上下文注入）与 pre-compact（压缩前指令）

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（追加）

**Interfaces:**
- Consumes：`doc_lint.section_body(text, "正在执行")`、`doc_common.docs_root`
- Produces（任务 3~6 也用）：

  ```text
  def resolve_project(start: str, environ: dict = None) -> tuple | None
  #     (项目根, 配置)；找不到项目根，或钩子已关闭 → None。五个事件子命令都从它开始
  def progress_path(project_root, config) -> str     # <文档根>/记忆/进度记忆.md 的绝对路径
  def memory_path(project_root, config) -> str       # <文档根>/记忆/经验记忆.md
  def draft_path(project_root, config) -> str        # <文档根>/记忆/草稿本.md
  def relative(project_root, path) -> str            # 相对项目根、用 / 分隔的路径；注入的文字里用它
  ```

  两个子命令的输出（末尾都带一个换行）：
  - **session-start**：第一行 `[doc-kit] 恢复工作时先读进度记忆的「正在执行」：<进度记忆的相对路径>`；其后是进度记忆「正在执行」正文的行（开头的空行跳过）。正文最多取 20 行，每行截到 200 字符，累计长度（含行间换行）不超过 1,200 字符。进度记忆不存在、或「正在执行」里一个非空行都没有 → 只有第一行。
  - **pre-compact**：第一行是配置里的 `pre_compact_text`；第二行 `记忆文件：<草稿本>、<进度记忆>、<经验记忆>`（都是相对路径）。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_hooks.py` 末尾）

```python
class TestSessionStart(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project()
        self.progress = kitpath.doc_path(self.root, "记忆/进度记忆.md")

    def write_progress(self, text):
        with open(self.progress, "w", encoding="utf-8") as fh:
            fh.write(text)

    def start(self):
        return doc_hooks.handle("session-start", payload_for(self.root))

    def test_injects_the_active_section(self):
        code, out, err = self.start()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[0], HEADER)
        self.assertIn("- 当前任务：示例任务（任务 3）", out)

    def test_at_most_twenty_lines(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n" + "".join("- 第 %d 行\n" % i for i in range(40)))
        lines = self.start()[1].splitlines()
        self.assertEqual((len(lines), lines[-1]), (21, "- 第 19 行"))        # 首行 + 最多 20 行正文

    def test_long_lines_are_truncated_and_total_is_capped(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n"
                            + "".join("- 第 %d 行 %s\n" % (i, "长" * 300) for i in range(40)))
        out = self.start()[1]
        lines = out.splitlines()
        self.assertEqual(lines[1], ("- 第 0 行 " + "长" * 300)[:200])
        self.assertTrue(all(len(line) <= 200 for line in lines[1:]))
        self.assertLessEqual(len("\n".join(lines[1:])), 1200)                # 含行间换行
        self.assertLessEqual(len(out), 1500)

    def test_empty_section_injects_the_path_only(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n## 计划执行\n\n（无）\n\n## 已执行\n\n")
        self.assertEqual(self.start(), (0, HEADER + "\n", ""))

    def test_missing_progress_injects_the_path_only(self):
        os.remove(self.progress)
        self.assertEqual(self.start(), (0, HEADER + "\n", ""))

    def test_not_installed_releases(self):
        with self.not_installed():
            self.assertEqual(doc_hooks.handle("session-start", payload_for(self.state_dir)), (0, "", ""))

    def test_disabled_releases(self):
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.start(), (0, "", ""))


class TestPreCompact(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project()

    def test_outputs_the_configured_text_and_memory_paths(self):
        code, out, err = doc_hooks.handle("pre-compact", payload_for(self.root))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), [
            doc_common.default_config()["pre_compact_text"],
            "记忆文件：docs/开发文档/记忆/草稿本.md、docs/开发文档/记忆/进度记忆.md、docs/开发文档/记忆/经验记忆.md",
        ])

    def test_text_is_configurable(self):
        kitpath.write_config(self.root, {"pre_compact_text": "自定义的压缩前文字"})
        out = doc_hooks.handle("pre-compact", payload_for(self.root))[1]
        self.assertEqual(out.splitlines()[0], "自定义的压缩前文字")

    def test_not_installed_or_disabled_releases(self):
        with self.not_installed():
            self.assertEqual(doc_hooks.handle("pre-compact", payload_for(self.state_dir)), (0, "", ""))
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(doc_hooks.handle("pre-compact", payload_for(self.root)), (0, "", ""))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL。`TestSessionStart` 的前五个用例与 `TestPreCompact` 的前两个失败（子命令还只会放行）；原有 146 个用例不受影响

- [ ] **Step 3: 实现两个子命令与公共的 `resolve_project`**

- 五个事件子命令都先 `resolve_project(起点)`；得到 `None` 就返回 `(0, "", "")`。session-start 与 pre-compact 的起点是输入里的 `cwd`。
- **session-start**：用 `doc_lint.section_body` 取「正在执行」的正文行，按 Interfaces 里的规则截取。
- **pre-compact**：两行文字，没有别的逻辑。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 146 个 + 新 10 个，共 156 个用例，1 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): session-start 注入「正在执行」摘要，pre-compact 输出压缩前指令"
```

---

### Task 3: prompt-submit（轮次登记、关键词提醒、临时模式）

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（追加）

**Interfaces:**
- Consumes：Task 2 的 `resolve_project`、`relative`、`progress_path`；Task 1 的状态读写与 `_now`
- Produces（任务 5 的 stop 用）：

  ```text
  def new_state(now: float, project_root: str) -> dict
  #     一份新的轮次状态：version、session_id 为空串（由调用方填本次的会话号再保存）、turn_start = now、
  #     snapshot = git_snapshot(项目根)、blocks = 0、
  #     temp_mode = False、temp_released_at = None
  def git_snapshot(project_root: str) -> list | None
  #     git status --porcelain -z 里的路径（绝对路径、已排序）；不是 git 仓库返回 None
  def parse_porcelain_z(text: str) -> list
  #     把 git status --porcelain -z 的输出解析成路径列表（相对仓库根）。重命名 / 复制的记录带两个路径，
  #     只留新路径；以 `/` 结尾的目录项（git 折叠的未跟踪目录）丢弃
  ```

  **prompt-submit 的逻辑**（`guard` 是配置里的 `guard` 一节）：

  1. 起点 = 输入里的 `cwd`；`resolve_project` 得到 `None` → 放行。
  2. `hit_temp` = 提示词里有 `guard.temp_keywords` 里的词；`hit_ctx` = 有 `guard.context_keywords` 里的词。
  3. 读当前会话的状态（没有 `session_id` 就当没有）。`temp_continuing` = 状态存在、处于临时模式、上次放行时间存在，且距现在不到 `guard.temp_idle_seconds` 秒。
  4. 状态存在、处于临时模式、但这一轮既没命中临时关键词也不在延续期内 → 旧状态作废（临时模式结束）。
  5. 没有状态 → `new_state(now, 项目根)` 开一个新轮次。
  6. `hit_temp` 或 `temp_continuing` → 把状态标成临时模式。
  7. 有 `session_id` 才保存状态；没有就什么都不记。
  8. 输出（两行都可能出现，临时在前）：`hit_temp` → `[doc-kit] 本轮按临时任务处理：不更新进度记忆`；`hit_ctx` → `[doc-kit] 用户提到上下文不足：先停下其他操作，把当前进度完整写入 <进度记忆相对路径> 的「正在执行」（当前任务、已完成与未完成步骤、待用户决策项、关注文件），写完再结束本轮`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_hooks.py` 末尾）

```python
class TestPromptSubmit(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project()

    def submit(self, prompt, now=None, sid="s1"):
        payload = payload_for(self.root, prompt=prompt, session_id=sid)
        return self.at(now, "prompt-submit", payload) if now is not None else doc_hooks.handle("prompt-submit", payload)

    def release_temp(self, at):
        """模拟临时模式下 Stop 放行时记下的时间（Stop 本身在任务 5 实现）。"""
        st = doc_hooks.load_state("s1")
        st["temp_released_at"] = at
        doc_hooks.save_state(st)

    def test_temp_keyword_sets_temp_mode_and_reminds(self):
        code, out, err = self.submit("临时任务：帮我看看这个报错")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 本轮按临时任务处理：不更新进度记忆")
        self.assertTrue(doc_hooks.load_state("s1")["temp_mode"])

    def test_context_keyword_reminds_with_the_progress_path(self):
        code, out, err = self.submit("上下文不足了，先记一下")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 用户提到上下文不足：先停下其他操作，把当前进度完整写入 "
                              "docs/开发文档/记忆/进度记忆.md 的「正在执行」（当前任务、已完成与未完成步骤、"
                              "待用户决策项、关注文件），写完再结束本轮")
        self.assertFalse(doc_hooks.load_state("s1")["temp_mode"])

    def test_first_prompt_opens_a_turn(self):
        self.assertEqual(self.submit("做一件事", now=1000.0), (0, "", ""))
        st = doc_hooks.load_state("s1")
        self.assertEqual((st["turn_start"], st["blocks"], st["temp_mode"]), (1000.0, 0, False))
        self.assertEqual(norm(st["project_root"]), norm(self.root))

    def test_an_open_turn_is_not_reset(self):
        self.submit("做一件事", now=1000.0)
        self.assertEqual(self.submit("继续", now=2000.0), (0, "", ""))
        self.assertEqual(doc_hooks.load_state("s1")["turn_start"], 1000.0)

    def test_temp_mode_continues_within_the_idle_window(self):
        self.submit("临时任务：改一下", now=1000.0)
        self.release_temp(1010.0)
        self.assertEqual(self.submit("追问一句", now=1810.0), (0, "", ""))     # 距上次放行 800 秒
        st = doc_hooks.load_state("s1")
        self.assertEqual((st["temp_mode"], st["turn_start"]), (True, 1000.0))

    def test_temp_mode_ends_after_the_idle_window(self):
        self.submit("临时任务：改一下", now=1000.0)
        self.release_temp(1010.0)
        self.assertEqual(self.submit("新任务", now=1911.0), (0, "", ""))       # 距上次放行 901 秒
        st = doc_hooks.load_state("s1")
        self.assertEqual((st["temp_mode"], st["turn_start"]), (False, 1911.0))

    def test_without_session_id_only_reminders(self):
        code, out, err = doc_hooks.handle("prompt-submit", {"cwd": self.root, "prompt": "临时任务"})
        self.assertEqual((code, out, err), (0, "[doc-kit] 本轮按临时任务处理：不更新进度记忆", ""))
        self.assertEqual(os.listdir(self.state_dir), [])

    def test_snapshot_records_paths_dirty_at_turn_start(self):
        root = self.project(git=True)
        dirty = os.path.join(root, "app.cpp")
        with open(dirty, "w", encoding="utf-8") as fh:
            fh.write("int a;\n")
        self.at(1000.0, "prompt-submit", payload_for(root, prompt="做一件事"))
        self.assertEqual([norm(p) for p in doc_hooks.load_state("s1")["snapshot"]], [norm(dirty)])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL。`TestPromptSubmit` 的 8 个用例全部失败（子命令还只会放行）；原有 156 个用例不受影响

- [ ] **Step 3: 实现 prompt-submit**

按 Interfaces 里的八步写。`git_snapshot` 用 `doc_lint.git_output(项目根, "status", "--porcelain", "-z")` 取三元组的前两项：退出码非 0 → `None`；否则用 `git rev-parse --show-toplevel` 取仓库根，把 `parse_porcelain_z` 的结果拼成绝对路径。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 156 个 + 新 8 个，共 164 个用例，1 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): prompt-submit——轮次登记、关键词提醒、临时模式"
```

---

### Task 4: post-tool（写完即检）

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（追加）

**Interfaces:**
- Consumes：`doc_lint.lint_files`、`doc_common.docs_root`；Task 2 的 `resolve_project`、`relative`
- Produces：

  ```text
  def format_finding(finding: dict) -> str    # "文件:行 [规则号] 说明"；没有行号时是 "文件 [规则号] 说明"
  ```

  **post-tool 的逻辑**（输入：`tool_input.file_path`、`tool_response.type`、`cwd`、`session_id`）：

  1. 没有 `file_path` → 放行。把反斜杠换成 `/`；相对路径按输入里的 `cwd` 补全。
  2. 起点是被改文件**所在目录**（以文件为准，不看 `cwd`）。`resolve_project` 得到 `None` 时，再看当前会话状态里的 `project_root`；还没有 → 放行。从状态里拿到的根**要先重新读它的配置并用 `hooks_enabled` 判一次**——钩子被关掉时不能靠这条回落继续工作。
  3. 不是 `.md`、或既不在文档根下也不是项目根的 `AGENTS.md` / `CLAUDE.md` → 放行。
  4. `doc_lint.lint_files(项目根, [文件], 配置)`，取级别是 `error` 的发现（warning 不报；存量基线由 lint 自己尊重）。
  5. `unlinked` = 文件在文档根下、不是文档根自己的 `index.md`、且发现里有一条 I01 的 `file` 等于这个文件的相对路径。
  6. 写 stderr：每条错误发现一行 `format_finding`。`unlinked` 的那条 I01 不按这个格式写——`tool_response.type` 是 `"create"` 时写成 `新文档还没登记到索引，请在 index.md（或所在目录的索引）加链接后继续`，其他情况照 `format_finding` 写。有内容 → `(2, "", "[doc-kit] 文档自检发现问题，修掉后继续：\n" + 各行)`；没有 → `(0, "", "")`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_hooks.py` 末尾）

```python
FILES = {
    "index.md": "# 入口\n[a](b.md)\n[d](详细设计/a/README.md)\n",
    "b.md": "# b\n[坏](缺失.md)\n",
    "c.md": "# c\n",
    "详细设计/a/README.md": "# a 模块\n\n（还没写日期）\n",
    "记忆/经验记忆.md": kitpath.memory_md(),
    "记忆/进度记忆.md": PROGRESS,
}


class TestPostTool(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project(dict(FILES))

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def call(self, rel, response_type="update", path=None, cwd=None):
        payload = {"cwd": cwd or self.root, "session_id": "s1",
                   "tool_input": {"file_path": path or kitpath.doc_path(self.root, rel)},
                   "tool_response": {"type": response_type}}
        return doc_hooks.handle("post-tool", payload)

    def test_clean_edit_releases(self):
        self.assertEqual(self.call("index.md"), (0, "", ""))

    def test_lint_error_is_reported_with_exit_2(self):
        code, out, err = self.call("b.md")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("L01", err)
        self.assertIn("缺失.md", err)

    def test_warning_only_releases(self):
        self.assertEqual(self.call("详细设计/a/README.md"), (0, "", ""))     # 没有 D01 要的日期，只是 warning

    def test_new_unlinked_doc_is_flagged(self):
        code, out, err = self.call("c.md", response_type="create")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("新文档还没登记到索引", err)
        self.assertNotIn("[I01]", err)

    def test_editing_an_unlinked_doc_is_flagged(self):
        code, out, err = self.call("c.md", response_type="update")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("I01", err)

    def test_docs_root_index_is_exempt(self):
        self.assertEqual(self.call("index.md", response_type="create"), (0, "", ""))

    def test_non_doc_files_release(self):
        for path, text in ((os.path.join(self.root, "app.cpp"), "int main(){}\n"),
                           (os.path.join(self.root, "README.md"), "# 说明\n")):
            self.write(path, text)
            self.assertEqual(self.call(None, path=path), (0, "", ""))

    def test_agents_md_is_checked(self):
        # 规格 5.8：有 error 才拦、warning 不报（T01 是 warning，所以用 L01 的坏链接来验证「AGENTS.md 确实被检查」）
        agents = os.path.join(self.root, "AGENTS.md")
        self.write(agents, "# 规则\n\n[坏](缺失.md)\n")
        code, out, err = self.call(None, path=agents)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("L01", err)

    def test_excluded_docs_release(self):
        self.write(kitpath.doc_path(self.root, "资料/x.md"), "[坏](缺失.md)\n")
        self.assertEqual(self.call("资料/x.md"), (0, "", ""))

    def test_windows_style_path(self):
        code, out, err = self.call("b.md", path=kitpath.doc_path(self.root, "b.md").replace(os.sep, "\\"))
        self.assertEqual(code, 2)

    def test_respects_the_baseline(self):
        doc_lint.write_baseline(self.root)
        self.assertEqual(self.call("b.md"), (0, "", ""))

    def test_root_comes_from_the_file_not_from_cwd(self):
        code, out, err = self.call("b.md", cwd=self.state_dir)              # cwd 与项目无关
        self.assertEqual((code, "缺失.md" in err), (2, True))

    def test_disabled_releases(self):
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.call("b.md"), (0, "", ""))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL。`test_lint_error_is_reported_with_exit_2`、两个 `…_is_flagged`、`test_agents_md_is_checked`、`test_windows_style_path`、`test_root_comes_from_the_file_not_from_cwd` 失败（子命令还只会放行）；其余用例本来就期望放行，会通过；原有 164 个用例不受影响

- [ ] **Step 3: 实现 post-tool**

按 Interfaces 里的六步写。`lint_files` 返回的发现里 `file` 是相对项目根的路径，直接用 `format_finding` 写。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 164 个 + 新 13 个，共 177 个用例，1 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): post-tool——文档写完即检与新文档未登记提醒"
```

---

### Task 5: stop（进度守卫）

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（追加）

**Interfaces:**
- Consumes：Task 3 的 `parse_porcelain_z`、`git_snapshot`；Task 1 的 `git_output`、状态读写、`MTIME_GRACE`；`doc_common.fnmatch_path`、`rel_posix`
- Produces：

  ```text
  def changed_set(project_root, state, config) -> list
  #     本轮改动里需要同步进度的文件：绝对路径，按相对路径排序；不是 git 仓库 → []
  ```

  **stop 的逻辑**（输入：`session_id`）：

  1. 没有开放的轮次 → 放行。
  2. 轮次状态里的 `project_root` 读不出配置，或钩子已关闭 → 放行并关闭轮次。
  3. `guard.scope` 是 `off` → 放行并关闭轮次。
  4. 处于临时模式 → 记下 `temp_released_at = now` 并保存，放行（**不关闭**轮次，临时模式靠它延续）。
  5. `changed_set` 为空 → 放行并关闭轮次。
  6. 进度记忆存在，且修改时间**不早于** `turn_start`（`>=`；粗粒度文件系统上同一秒内写入会相等）→ 放行并关闭轮次。
  7. 本轮已经拦截过 `guard.max_blocks` 次 → 关闭轮次，输出 `{"systemMessage": "本轮有 N 个文件的改动没有同步到进度记忆"}`（N 是变更集大小），放行。
  8. 否则拦截：`blocks` 加一并保存；输出 `{"decision": "block", "reason": <下面这段>}`；退出码是 0。

  `reason` 的文字（`N` 是变更集大小）：

  ```text
  [doc-kit] 本轮改了 N 个文件，还没有同步到进度记忆：
    <相对路径>（最多列 10 个）
    …（等 N 个）（超过 10 个时才有这一行）
  收尾前把本轮进展写入进度记忆：重写「正在执行」，在「已执行」顶部新增一条（可用 /doc-sync）。
  用户已说明这是临时任务 → 执行 `<sys.executable> <本脚本的绝对路径> skip-once` 后即可结束。
  ```

  **`changed_set` 的算法**：
  1. `git status --porcelain -z` 退出码非 0 → `[]`。用 `git rev-parse --show-toplevel` 取仓库根，把 `parse_porcelain_z` 的结果拼成绝对路径。
  2. 候选 = 不在轮次开始的快照里，**或**文件存在且修改时间晚于 `turn_start + MTIME_GRACE`。
  3. 去掉命中 `guard.ignore` 的路径（模式相对项目根）。`guard.scope` 是 `all` 时，忽略列表里等于 `<docs_root>/**` 的那一项不生效（文档改动也要同步进度）。
  4. 去掉已被 git 忽略的路径（`git status --porcelain` 默认不列被忽略的未跟踪文件；被跟踪但匹配忽略规则的，用一次 `git check-ignore -z --stdin` 筛掉）。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_hooks.py` 末尾）

```python
class TestStopGuard(HookCase):
    """V5：进度守卫的场景。用的是真实时钟，`_now` 拨到对应的时刻。"""

    def setUp(self):
        super().setUp()
        self.root = self.project({"index.md": "# 入口\n"}, git=True)
        self.progress = kitpath.doc_path(self.root, "记忆/进度记忆.md")
        self.code = os.path.join(self.root, "app.cpp")
        self.write(self.code, "int main(){}\n")
        self.commit_all()

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def commit_all(self):
        kitpath.git("add", "-A", cwd=self.root)
        kitpath.git("commit", "-qm", "init", cwd=self.root)

    def open_turn(self, prompt="改点代码", sid="s1"):
        """模拟一次用户提示词；返回当时的时间，后面的步骤以它为基准。"""
        now = time.time()
        self.at(now, "prompt-submit", payload_for(self.root, prompt=prompt, session_id=sid))
        return now

    def stop(self, sid="s1", now=None):
        return self.at(now or time.time(), "stop", {"session_id": sid})

    def test_no_open_turn_releases(self):
        self.assertEqual(self.stop(sid="nobody"), (0, "", ""))

    def test_code_change_without_progress_is_blocked_once(self):
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        code, out, err = self.stop(now=t0 + 5)
        self.assertEqual((code, err), (0, ""))
        data = json.loads(out)
        self.assertEqual(sorted(data), ["decision", "reason"])
        self.assertEqual(data["decision"], "block")
        for needle in ("app.cpp", "「正在执行」", "「已执行」", "/doc-sync", "skip-once"):
            self.assertIn(needle, data["reason"])
        code, out, err = self.stop(now=t0 + 6)                              # 第二次：放行，给用户一条提示
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), {"systemMessage": "本轮有 1 个文件的改动没有同步到进度记忆"})
        self.assertIsNone(doc_hooks.load_state("s1"))                        # 轮次关闭

    def test_progress_update_releases_and_closes_the_turn(self):
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        self.write(self.progress, PROGRESS + "- 1（2026-11-30）**改了 app.cpp**\n  **结论**：略。\n")
        self.assertEqual(self.stop(now=t0 + 11), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_docs_only_change_releases(self):
        t0 = self.open_turn()
        self.write(kitpath.doc_path(self.root, "index.md"), "# 入口\n改了\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_scope_all_counts_docs_too(self):
        kitpath.write_config(self.root, {"guard": {"scope": "all"}})
        t0 = self.open_turn()
        self.write(kitpath.doc_path(self.root, "index.md"), "# 入口\n改了\n")
        self.assertEqual(json.loads(self.stop(now=t0 + 5)[1])["decision"], "block")

    def test_scope_off_releases(self):
        kitpath.write_config(self.root, {"guard": {"scope": "off"}})
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_guard_ignore_patterns(self):
        kitpath.write_config(self.root, {"guard": {"ignore": ["docs/开发文档/**", "tools/doc_kit/**",
                                                              ".claude/**", "generated/**"]}})
        t0 = self.open_turn()
        self.write(os.path.join(self.root, "generated", "x.cpp"), "int x;\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))

    def test_new_file_and_deleted_file_count_as_changes(self):
        t0 = self.open_turn()
        self.write(os.path.join(self.root, "new.cpp"), "int n;\n")
        os.remove(self.code)
        reason = json.loads(self.stop(now=t0 + 5)[1])["reason"]
        self.assertIn("new.cpp", reason)
        self.assertIn("app.cpp", reason)

    def test_rename_entry_does_not_crash(self):
        t0 = self.open_turn()
        kitpath.git("mv", "app.cpp", "renamed.cpp", cwd=self.root)
        code, out, err = self.stop(now=t0 + 5)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("renamed.cpp", json.loads(out)["reason"])

    def test_more_than_ten_files_are_folded(self):
        t0 = self.open_turn()
        for i in range(12):
            self.write(os.path.join(self.root, "f%02d.cpp" % i), "int f;\n")
        reason = json.loads(self.stop(now=t0 + 5)[1])["reason"]
        self.assertIn("f09.cpp", reason)
        self.assertNotIn("f10.cpp", reason)
        self.assertIn("等 12 个", reason)

    def test_files_dirty_before_the_turn_do_not_count(self):
        self.write(os.path.join(self.root, "old.cpp"), "int o;\n")            # 轮次开始前就是脏的
        t0 = self.open_turn()
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))

    def test_non_git_project_releases(self):
        root = self.project()                                                # 没有 git
        self.at(time.time(), "prompt-submit", payload_for(root, prompt="做一件事"))
        with open(os.path.join(root, "app.cpp"), "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        self.assertEqual(self.stop(), (0, "", ""))

    def test_temp_turn_is_released_and_kept_open(self):
        t0 = self.open_turn(prompt="临时任务：改点代码")
        self.write(self.code, "int main(){ return 1; }\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        state = doc_hooks.load_state("s1")
        self.assertEqual((state["temp_mode"], state["temp_released_at"]), (True, t0 + 5))

    def test_disabled_releases(self):
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。需要拦截的几个用例失败，`test_rename_entry_does_not_crash`、`test_more_than_ten_files_are_folded`、`test_temp_turn_is_released_and_kept_open`、`test_disabled_releases` 报错（状态没被正确处理）；只期望放行且不检查状态的用例会通过；原有 177 个用例不受影响

- [ ] **Step 3: 实现 stop 与 `changed_set`**

按 Interfaces 里的八步和算法写。输出 JSON 时 `ensure_ascii=False`。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 177 个 + 新 14 个，共 191 个用例，1 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): stop——进度守卫（变更集、每轮最多拦一次、临时模式放行）"
```

---

### Task 6: skip-once 与 guard-on

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（追加）

**Interfaces:**
- Produces：两个子命令都不读标准输入，作用于状态目录里**全部**状态文件（同一项目同时开多个会话时不区分）。
  - `skip-once`：每个状态文件标成临时模式（`temp_mode = True`、`temp_released_at = None`），输出 `[doc-kit] 已对 N 个开放轮次跳过进度守卫`。
  - `guard-on`：每个状态文件取消临时模式（`temp_mode = False`），输出 `[doc-kit] 已对 N 个开放轮次恢复进度守卫`。
  - 一个状态文件都没有：输出 `[doc-kit] 当前没有开放的轮次`。
  - 退出码都是 0。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_hooks.py` 末尾）

```python
class TestSkipAndGuardOn(HookCase):
    def test_skip_once_releases_a_blocked_turn(self):
        root = self.project(git=True)
        now = time.time()
        self.at(now, "prompt-submit", payload_for(root, prompt="改点代码"))
        with open(os.path.join(root, "app.cpp"), "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        blocked = self.at(now + 1, "stop", payload_for(root))
        self.assertEqual(json.loads(blocked[1])["decision"], "block")
        self.assertEqual(doc_hooks.handle("skip-once", {}), (0, "[doc-kit] 已对 1 个开放轮次跳过进度守卫", ""))
        self.assertEqual(self.at(now + 2, "stop", payload_for(root)), (0, "", ""))
        self.assertTrue(doc_hooks.load_state("s1")["temp_mode"])

    def test_guard_on_ends_temp_mode(self):
        root = self.project()
        self.at(time.time(), "prompt-submit", payload_for(root, prompt="临时任务：随便看看"))
        self.assertEqual(doc_hooks.handle("guard-on", {}), (0, "[doc-kit] 已对 1 个开放轮次恢复进度守卫", ""))
        self.assertFalse(doc_hooks.load_state("s1")["temp_mode"])

    def test_acts_on_every_open_turn(self):
        root = self.project()
        for sid in ("s1", "s2"):
            self.at(time.time(), "prompt-submit", payload_for(root, prompt="做一件事", session_id=sid))
        code, out, err = doc_hooks.handle("skip-once", {})
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 已对 2 个开放轮次跳过进度守卫")
        self.assertTrue(all(doc_hooks.load_state(sid)["temp_mode"] for sid in ("s1", "s2")))

    def test_without_open_turns_says_so(self):
        self.assertEqual(doc_hooks.handle("skip-once", {}), (0, "[doc-kit] 当前没有开放的轮次", ""))
        self.assertEqual(doc_hooks.handle("guard-on", {}), (0, "[doc-kit] 当前没有开放的轮次", ""))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL。四个用例都失败（两个子命令还只会静默放行）；原有 191 个用例不受影响

- [ ] **Step 3: 实现两个子命令**

按 Interfaces 写。遍历状态目录里以 `.json` 结尾的文件；某个文件读不出来就跳过它，不计数。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 191 个 + 新 4 个，共 195 个用例，1 个跳过）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): skip-once 与 guard-on"
```

---

### Task 7: 钩子配置生成（命令模板、exec form）与 V12

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`（追加）

**Interfaces:**
- Produces（计划 3 的安装器用）：

  ```text
  HOOK_EVENTS = (
      # (事件名, matcher 或 None, 子命令, 超时秒)
      ("SessionStart", "startup|resume|clear|compact|fork", "session-start", 10),
      ("UserPromptSubmit", None, "prompt-submit", 10),
      ("PostToolUse", "Edit|Write", "post-tool", 20),
      ("PreCompact", None, "pre-compact", 10),
      ("Stop", None, "stop", 15),
  )
  KIT_HOOK_MARKER = "doc_kit/doc_hooks.py"      # 识别「本套件的钩子条目」的标记
  SCRIPT_PATH_IN_TARGET = "tools/doc_kit/doc_hooks.py"

  def shell_command(subcommand: str) -> str
  #     把 HOOK_COMMAND_TEMPLATE 里的 <子命令> 换成 subcommand
  def split_python_cmd(cmd: str) -> list
  #     按空白拆开，双引号里的空白不算，拆完去掉双引号；`os.path.isabs` 为假、且字符串里含 `/` 或当前平台的路径分隔符（`os.sep`）时转成绝对路径，其余（光名字、别的平台的盘符路径）原样保留
  def hook_settings(python_cmd: Optional[str] = None) -> dict
  #     python_cmd 为 None → shell form：handler 是 {"type": "command", "timeout": 超时, "command": shell_command(子命令)}
  #     python_cmd 为空串或纯空白 → 抛 ValueError（不生成 "command": "" 的坏配置）
  #     否则 exec form：第一段是 command，其余各段排在 [脚本路径, 子命令] 前面作为 args
  #     返回值就是设计 5.8 里那个片段的形状：
  #     {"hooks": {事件名: [{"matcher": …（没有 matcher 的事件不带这个键）, "hooks": [handler]}]}}
  def is_kit_handler(handler: dict) -> bool
  #     handler 的 command 或 args 里含 KIT_HOOK_MARKER → True
  ```

  `HOOK_COMMAND_TEMPLATE` 是设计 5.8 定稿的那条命令（单行），测试里有它的全文。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_hooks.py` 末尾）

```python
EXPECTED_TEMPLATE = (
    'P="${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py"; [ -f "$P" ] || exit 0; '
    "V='import sys; sys.exit(sys.version_info[0] != 3)'; "
    'if python3 -c "$V" </dev/null >/dev/null 2>&1; then exec python3 "$P" <子命令>; '
    'elif python -c "$V" </dev/null >/dev/null 2>&1; then exec python "$P" <子命令>; '
    'elif py -3 -c "$V" </dev/null >/dev/null 2>&1; then exec py -3 "$P" <子命令>; fi; exit 0'
)


class TestHookSettings(unittest.TestCase):
    def test_template_matches_the_spec(self):
        self.assertEqual(doc_hooks.HOOK_COMMAND_TEMPLATE, EXPECTED_TEMPLATE)
        self.assertEqual(doc_hooks.shell_command("stop"), EXPECTED_TEMPLATE.replace("<子命令>", "stop"))
        self.assertNotIn("\n", doc_hooks.shell_command("stop"))

    def test_shell_form_settings(self):
        settings = doc_hooks.hook_settings()
        self.assertEqual(list(settings["hooks"]),
                         ["SessionStart", "UserPromptSubmit", "PostToolUse", "PreCompact", "Stop"])
        self.assertEqual(settings["hooks"]["SessionStart"][0]["matcher"], "startup|resume|clear|compact|fork")
        self.assertEqual(settings["hooks"]["PostToolUse"][0]["matcher"], "Edit|Write")
        self.assertNotIn("matcher", settings["hooks"]["Stop"][0])
        expected = {"SessionStart": ("session-start", 10), "UserPromptSubmit": ("prompt-submit", 10),
                    "PostToolUse": ("post-tool", 20), "PreCompact": ("pre-compact", 10), "Stop": ("stop", 15)}
        for event, (sub, timeout) in expected.items():
            with self.subTest(event):
                self.assertEqual(settings["hooks"][event][0]["hooks"],
                                 [{"type": "command", "timeout": timeout,
                                   "command": doc_hooks.shell_command(sub)}])
        self.assertEqual(json.loads(json.dumps(settings, ensure_ascii=False)), settings)

    def test_exec_form_settings(self):
        settings = doc_hooks.hook_settings("py -3")
        self.assertEqual(settings["hooks"]["Stop"][0]["hooks"],
                         [{"type": "command", "timeout": 15, "command": "py",
                           "args": ["-3", "${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py", "stop"]}])
        settings = doc_hooks.hook_settings("/venv/bin/python")
        self.assertEqual(settings["hooks"]["Stop"][0]["hooks"][0]["args"],
                         ["${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py", "stop"])

    def test_split_python_cmd(self):
        cases = [("py -3", ["py", "-3"]),
                 ("/venv/bin/python", ["/venv/bin/python"]),
                 ('"C:\\Program Files\\Python\\python.exe" -u', ["C:\\Program Files\\Python\\python.exe", "-u"])]
        for cmd, want in cases:
            with self.subTest(cmd):
                self.assertEqual(doc_hooks.split_python_cmd(cmd), want)
        # 相对路径的解释器两种分隔符都要转绝对路径（Windows 上常见正斜杠写法）。
        for relative in ("venv/bin/python", "venv" + os.sep + "python"):
            self.assertTrue(os.path.isabs(doc_hooks.split_python_cmd(relative)[0]))

    def test_empty_python_cmd_is_rejected(self):
        for empty in ("", "   "):
            with self.assertRaises(ValueError):
                doc_hooks.hook_settings(empty)

    def test_is_kit_handler(self):
        shell = doc_hooks.hook_settings()["hooks"]["Stop"][0]["hooks"][0]
        exec_form = doc_hooks.hook_settings("py -3")["hooks"]["Stop"][0]["hooks"][0]
        self.assertTrue(doc_hooks.is_kit_handler(shell))
        self.assertTrue(doc_hooks.is_kit_handler(exec_form))
        self.assertTrue(doc_hooks.is_kit_handler({"type": "command", "command": "python3",
                                                  "args": ["/opt/doc_kit/doc_hooks.py", "stop"]}))
        self.assertFalse(doc_hooks.is_kit_handler({"type": "command", "command": "python3 /x/other.py"}))
        self.assertFalse(doc_hooks.is_kit_handler({"type": "prompt", "prompt": "doc_kit/doc_hooks.py"}))


class TestHookCommand(unittest.TestCase):
    """V12：钩子命令模板在真实 shell 里的行为。假的解释器放在 PATH 最前面，模拟各种机器。"""

    STUB = ("#!/bin/sh\n"
            "echo 'Python was not found; run without arguments to install from the Microsoft Store' >&2\n"
            "exit 9009\n")

    def setUp(self):
        # 用绝对路径保存 shell：run_case 会把子进程的 PATH 收窄成假解释器目录，
        # subprocess 按这个 PATH 查找可执行文件，裸名字会找不到 sh/bash/dash。
        self.shells = [[shutil.which(candidate[0])] + candidate[1:]
                       for candidate in (["sh"], ["bash", "--posix"], ["dash"])
                       if shutil.which(candidate[0])]
        if not self.shells:
            self.skipTest("没有 POSIX shell")
        self.base = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.base, True)
        self.project = os.path.join(self.base, "项目 dir")             # 路径里故意带空格和中文
        self.script = os.path.join(self.project, "tools", "doc_kit", "doc_hooks.py")
        self.write(self.script, "import json, os, sys\n"
                                "print(json.dumps({'argv': sys.argv[1:], 'stdin': sys.stdin.read(),"
                                " 'via': os.environ.get('FAKE_NAME', 'python3')}))\n"
                                "sys.exit(int(sys.argv[2]) if len(sys.argv) > 2 else 0)\n")

    def write(self, path, text, executable=False):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        if executable:
            os.chmod(path, 0o755)

    def fake_bin(self, *names):
        """建一个目录并按名字放假的解释器，返回这个目录。

        stub3 / stubpy：跑不起来的占位程序（分别叫 python3 / python）
        python3 / python / py：转调真实解释器，py 会先吞掉 -3
        """
        real = sys.executable
        bin_dir = os.path.join(self.base, "bin%d" % len(os.listdir(self.base)))
        body = {"python3": "#!/bin/sh\nFAKE_NAME=python3 exec '%s' \"$@\"\n" % real,
                "python": "#!/bin/sh\nFAKE_NAME=python exec '%s' \"$@\"\n" % real,
                "py": "#!/bin/sh\nshift\nFAKE_NAME=py exec '%s' \"$@\"\n" % real,
                "stub3": self.STUB, "stubpy": self.STUB}
        file_names = {"stub3": "python3", "stubpy": "python"}
        for name in names:
            self.write(os.path.join(bin_dir, file_names.get(name, name)), body[name], executable=True)
        return bin_dir

    def run_case(self, shell, path, sub="post-tool", stdin='{"x": 1}', env_var=True):
        env = {"PATH": path, "HOME": self.base, "LANG": "C.UTF-8"}
        if env_var:
            env["CLAUDE_PROJECT_DIR"] = self.project
        proc = subprocess.run([*shell, "-c", doc_hooks.shell_command(sub)], input=stdin.encode("utf-8"),
                              capture_output=True, env=env)
        return (proc.returncode, proc.stdout.decode("utf-8", "replace").strip(),
                proc.stderr.decode("utf-8", "replace").strip())

    def check(self, fn):
        for shell in self.shells:
            with self.subTest(shell=" ".join(shell)):
                fn(shell)

    def test_normal_machine_uses_python3(self):
        def fn(shell):
            code, out, err = self.run_case(shell, os.path.dirname(sys.executable))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out), {"argv": ["post-tool"], "stdin": '{"x": 1}', "via": "python3"})
        self.check(fn)

    def test_store_stub_is_skipped_in_favour_of_real_python(self):
        def fn(shell):
            path = self.fake_bin("stub3", "python") + os.pathsep + os.path.dirname(sys.executable)
            code, out, err = self.run_case(shell, path)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out)["via"], "python")
        self.check(fn)

    def test_only_py_launcher(self):
        def fn(shell):
            code, out, err = self.run_case(shell, self.fake_bin("py"))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out)["argv"], ["post-tool"])
        self.check(fn)

    def test_no_usable_interpreter_releases_silently(self):
        def fn(shell):
            self.assertEqual(self.run_case(shell, self.fake_bin("stub3", "stubpy")), (0, "", ""))
            self.assertEqual(self.run_case(shell, self.fake_bin()), (0, "", ""))
        self.check(fn)

    def test_missing_script_or_env_releases_silently(self):
        def fn(shell):
            normal = os.path.dirname(sys.executable)
            self.assertEqual(self.run_case(shell, normal, env_var=False), (0, "", ""))
            # check() 对每个 shell 各跑一遍 fn，脚本只删得掉一次；已删过就跳过。
            if os.path.exists(self.script):
                os.remove(self.script)
            self.assertEqual(self.run_case(shell, normal), (0, "", ""))
        self.check(fn)

    def test_exit_code_and_stdin_pass_through(self):
        def fn(shell):
            normal = os.path.dirname(sys.executable)
            self.assertEqual(self.run_case(shell, normal, sub="post-tool 2", stdin="中文")[0], 2)
            code, out, err = self.run_case(shell, normal, stdin="")
            self.assertEqual((code, json.loads(out)["stdin"]), (0, ""))
        self.check(fn)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: ERROR。`TestHookSettings`、`TestHookCommand` 因为没有 `HOOK_COMMAND_TEMPLATE`、`hook_settings` 等属性报错；原有 195 个用例不受影响

- [ ] **Step 3: 实现配置生成**

- `HOOK_COMMAND_TEMPLATE` 就是测试里 `EXPECTED_TEMPLATE` 的内容，`<子命令>` 是唯一的占位。
- `hook_settings` 的 shell form 把同一个模板替换出五份命令，不手抄。exec form 里脚本路径写的是 `${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py`（Claude Code 在 exec form 里逐参数替换它）。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原有与本任务新增的用例全部通过，1 个跳过）。`TestHookCommand` 每次子进程 0.1 秒上下，整类几秒内跑完

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_hooks.py tests/test_hooks.py
git commit -m "feat(hooks): 钩子配置生成——跨平台 shell form 命令模板与 exec form"
```

---

### Task 8: 用真实命令走一遍，记进度

**Files:**
- Modify: `docs/开发文档/记忆/进度记忆.md`（记一条）

- [ ] **Step 1: 全部测试通过**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
Expected: PASS（全部用例通过，1 个跳过；不写 `__pycache__`）

- [ ] **Step 2: 把脚本拷进一个临时项目，用安装器将来会写进配置的那条命令原样跑 `selftest`**（在套件根执行）

```bash
T=$(mktemp -d) && mkdir -p "$T/tools/doc_kit" \
  && cp tools/doc_kit/doc_common.py tools/doc_kit/doc_lint.py tools/doc_kit/doc_hooks.py "$T/tools/doc_kit/" \
  && printf '{\n  "version": 1\n}\n' > "$T/tools/doc_kit/config.json" \
  && CMD=$(python3 -c 'import sys; sys.path.insert(0, "tools/doc_kit"); import doc_hooks; print(doc_hooks.shell_command("selftest"))') \
  && ( cd "$T" && CLAUDE_PROJECT_DIR="$T" sh -c "$CMD" ) ; echo "exit=$?" \
  ; rm -f "$T/tools/doc_kit/doc_hooks.py" \
  && ( cd "$T" && CLAUDE_PROJECT_DIR="$T" sh -c "$CMD" ) ; echo "exit=$?" ; rm -rf "$T"
```

Expected: 第一次输出一行 `doc-kit selftest: python=… exe=… root=<临时项目根> hooks=on`，`exit=0`。删掉脚本之后的第二次没有任何输出，`exit=0`（脚本不在就静默放行）。

- [ ] **Step 3: 记进度并提交**

在 `docs/开发文档/记忆/进度记忆.md` 的「已执行」顶部记一条「计划 2 完成」，把「正在执行」改成「计划 3（模板与安装器）任务 1」。如果本计划执行中有值得长期记住的结论（比如 Windows 占位程序的处理），按统一格式记一条到经验记忆的「开发经验」章。

```bash
git add -A
git commit -m "chore: 计划 2 完成"
```
