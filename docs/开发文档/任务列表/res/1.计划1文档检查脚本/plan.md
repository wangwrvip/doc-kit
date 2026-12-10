# doc-kit 实施计划 1：检查脚本（doc_lint.py / doc_symbols.py）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 做出套件的两支检查脚本——20 条规则的文档自检 `doc_lint.py` 与符号存在性检查 `doc_symbols.py`——只依赖标准库，并能对 IOTEG_HPM 只读运行。

**Architecture:** 三个脚本共用一个小模块 `doc_common.py`（默认配置、容错读文本、文档根定位、排除项匹配）。`doc_lint.py` 是「规则注册表 + 两种运行模式」：每条规则是一个函数，产出若干 `(行号, 说明, 默认级别)`；全量模式 `lint_project` 跑全部规则，单文件模式 `lint_files` 只跑与单个文件有关的规则。`doc_symbols.py` 按外置 JSON 规则表逐条检查。两支脚本都只读，写文件的入口只有显式的 `--write-baseline`、`init-config`、`--json-out`。

**Tech Stack:** Python 3.8+ 标准库；测试用 `unittest`。

**Spec:** `docs/superpowers/specs/2026-11-28-doc-kit-design.md`（在套件根下）。本计划对应它的 5.6、5.7、5.10，以及第 7 节的 V1、V2、V3、V7、V9。

## 约定

- **套件根**（下文记作 `$KIT`）= `IOTEG_HPM/tmp/doc-kit-ref/`。相对路径都相对它；命令都在它下面执行。
- 跑全部测试：`python3 -m unittest discover -s tests`；跑一个类：`python3 -m unittest tests.test_lint.TestL01`。
- 每个测试文件开头固定写下面几行，保证两种运行方式都能导入（下文各任务给出的测试代码都接在它后面）：

  ```python
  import os
  import sys

  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
  import kitpath  # noqa: E402
  ```

## Global Constraints

- Python 只用标准库，兼容 3.8+；测试用 `unittest`。（设计 C4）
- 全部中文：脚本输出、注释、文档都是中文。（设计 C3）
- 任何运行方式都不写文件，唯一的例外是显式的 `--write-baseline`、`init-config`、`doc_symbols.py --json-out`。
- 不改 IOTEG_HPM 任何已跟踪文件；产物只放 `$KIT`。读 IOTEG_HPM 的文件一律只读；**不要运行** `IOTEG_HPM/tools/doc_symbol_checker.py`（它会覆写已跟踪的 `符号检查报告.json`），也**不要对 IOTEG_HPM 用 `--write-baseline`**。（设计 C5）
- 退出码：两支脚本都是 `0` 没有 error（符号检查是全部 PASS / SKIP）、`1` 有 error（符号检查是有 FAIL，或规则文件本身有问题）、`2` 用法或配置错误。
- 注释（IOTEG `AGENTS.md` 规则 6 的 Python 写法）：模块顶部写中文模块 docstring（职责、用法、退出码）；每个函数与类写中文 docstring，列清参数与返回值；模块级常量与关键正则旁注明用途。
- 3.8 兼容靠两件事保证：类型标注写在 `from __future__ import annotations` 之后；`tests/test_common.py::TestCompat` 用 `ast.parse(..., feature_version=(3, 8))` 检查全部 `.py`。不用 3.9+ 才有的东西：`str.removeprefix` / `removesuffix`、`dict | dict`、`functools.cache`、`math.lcm`。`TestCompat` 查得出的是语法；上面这些运行时才暴露的 API 靠评审把关。
- 性能指标：对 IOTEG_HPM 全量检查 5 秒内（未排除的 .md 共 77 份、最大 678 KB）；单文件 1 秒内。文件内容按路径缓存。
- 提交：只发生在套件目录自己的 git 仓库里（执行前确认 `$KIT` 已单独 `git init`）。**绝不向外层 IOTEG_HPM 仓库提交或暂存任何东西。**如果 `$KIT` 没有建仓，把每个任务的「提交」步骤换成「在 `docs/开发文档/记忆/进度记忆.md` 的「已执行」顶部记一条」，评审时用改动前后的文件副本代替 diff。
- 设计 5.1 的文件清单之外，本计划多了一个内部模块 `tools/doc_kit/doc_common.py`（三个脚本与后面的钩子、安装器共用：读配置、找文档根、容错读文本、排除项匹配）。它属于设计第 8 节「实现者可以自己定的」里的脚本内部结构，会被安装器随 `tools/doc_kit/` 一起复制。

## 文件结构

| 文件 | 职责 |
| --- | --- |
| `tools/doc_kit/doc_common.py` | 共用的小工具：默认配置、读配置、文档根、路径归一化、排除项匹配、容错读文本、骨架文件清单 |
| `tools/doc_kit/doc_lint.py` | 20 条规则 + 规则注册表 + 全量 / 单文件两种模式 + 基线 + 命令行 |
| `tools/doc_kit/doc_symbols.py` | 规则表校验 + 11 种类型的符号检查 + 报告 + 命令行 |
| `tools/doc_kit/config.json` | 套件自举用的默认配置（任务 11 的 `init-config` 生成） |
| `tools/doc_kit/doc_symbols.json` | 空规则表：`{"rules": []}` |
| `tests/kitpath.py` | 测试公共设施：导入路径、临时项目、经验记忆与进度记忆的生成函数 |
| `tests/test_common.py` | `doc_common` 的测试 + 全部 `.py` 的 3.8 语法检查 |
| `tests/test_lint.py` | lint 框架与 20 条规则的测试（一个规则一个测试类） |
| `tests/test_symbols.py` | 符号检查的测试 |
| `VERSION`、`.gitignore` | 套件版本 `0.1.0`；忽略 `__pycache__/` |
| `docs/开发文档/记忆/进度记忆.md`、`记忆/经验记忆.md` | 套件自己的记忆文件。先按最终格式手写；自举时安装器「只补缺失」，不会再动它们 |

## Review Focus

设计里隐含、各任务的测试原本不会直接覆盖、最容易伤到使用者的五种情况。每一项后面写明归哪个任务，测试已经加进那个任务。

1. 目标里带空格或百分号编码的链接（`[a](<b c.md>)`、`[a](b%20c.md)`）：应当判定文件存在，不报 L01。（任务 5）
2. 给 `--file` 的路径是 Windows 写法（`docs\开发文档\index.md`）：应当归一化后正常检查，而不是「文件不存在」。（任务 11）
3. 配置坏了（不是 JSON、规则号不认识、级别取值非法）：应当退出 2 并指明原因，不能崩溃，也不能悄悄按默认值跑。（任务 3）
4. 基线文件坏了：应当当作没有基线继续跑完，在 stderr 提示一句，退出码只由本次发现决定。（任务 3）
5. 符号名里有正则元字符（`operator==`、`A+B`）：应当按字面匹配，不抛异常。（任务 12）

---

### Task 1: 测试基础设施与套件自己的记忆文件

**Files:**
- Create: `tests/kitpath.py`
- Create: `tests/test_common.py`
- Create: `VERSION`、`.gitignore`
- Create: `docs/开发文档/记忆/进度记忆.md`、`docs/开发文档/记忆/经验记忆.md`

**Interfaces:**
- Produces（后面所有测试都用）：
  - 常量 `kitpath.KIT_ROOT`（套件根）、`kitpath.DOCS`（= `"docs/开发文档"`）
  - `kitpath.make_project(files=None, config=None, git=False) -> str`：搭临时项目并返回项目根；`files` 是 `{相对文档根的路径: 内容}`，`config` 写成 `tools/doc_kit/config.json`
  - `kitpath.write_config(root, config) -> str`、`kitpath.doc_path(root, rel) -> str`
  - `kitpath.hits(result) -> list`：lint 结果压成 `[(规则号, 行号), …]`
  - `kitpath.line_of(text, needle, nth=1) -> int`：`needle` 所在行号（1 起）
  - `kitpath.git(*args, cwd=...) -> (退出码, 标准输出)`：带临时用户名和邮箱的 `git -C cwd`
  - `kitpath.memory_md(*topics, route=kitpath.DEFAULT_ROUTE) -> str`：四个必备章齐全的经验记忆，`topics` 是若干 `(章节标题, 章节正文)`
  - `kitpath.progress_md(done="") -> str`：三个章节顺序正确的进度记忆；`kitpath.entry(n, date="2026-11-27") -> str`：一条统一格式的进度条目（3 行）

- [ ] **Step 1: 写失败测试**（新建 `tests/test_common.py`）

```python
import json
import os
import shutil
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402


class TestKitpath(unittest.TestCase):
    def test_make_project_writes_docs_and_config(self):
        root = kitpath.make_project({"index.md": "# 入口\n", "记忆/进度记忆.md": "x\n"},
                                    {"limits": {"index_line_chars": 50}})
        self.addCleanup(shutil.rmtree, root, True)
        with open(kitpath.doc_path(root, "记忆/进度记忆.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "x\n")
        with open(os.path.join(root, "tools", "doc_kit", "config.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["limits"]["index_line_chars"], 50)
        self.assertFalse(os.path.exists(os.path.join(root, ".git")))

    def test_memory_md_has_four_required_chapters(self):
        text = kitpath.memory_md(("开发经验", "- 2026-11-27：**c**：判据 x\n"))
        for title in ("## 使用说明", "## 目录索引", "## 主题路由表", "## 用户设定", "## 开发经验"):
            self.assertIn(title, text)
        self.assertEqual(kitpath.line_of(text, "判据 x"), kitpath.line_of(text, "## 开发经验") + 2)

    def test_progress_md_and_entry(self):
        text = kitpath.progress_md(kitpath.entry(795) + kitpath.entry(794))
        self.assertLess(text.index("## 正在执行"), text.index("## 计划执行"))
        self.assertLess(text.index("## 计划执行"), text.index("## 已执行"))
        self.assertEqual(kitpath.line_of(text, "- 794（"), kitpath.line_of(text, "- 795（") + 3)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: 导入失败，`ModuleNotFoundError: No module named 'kitpath'`

- [ ] **Step 3: 写 `tests/kitpath.py`**（测试公共设施，全文照抄）

```python
"""测试公共设施：把套件目录加进 import 路径，并提供搭建临时项目的工具。

每个测试文件开头这样引入，两种运行方式都能用（在套件根执行
`python3 -m unittest discover -s tests` 或 `python3 -m unittest tests.test_lint`）：

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import kitpath
"""
import json
import os
import subprocess
import sys
import tempfile

KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 套件根
for _p in (os.path.join(KIT_ROOT, "tools", "doc_kit"), KIT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

DOCS = "docs/开发文档"  # 默认文档根（相对项目根）


def make_project(files=None, config=None, git=False):
    """搭一个临时项目并返回项目根；调用方负责 self.addCleanup(shutil.rmtree, root, True)。

    files：{相对文档根的路径: 文件内容}，None 表示不建文档
    config：写进 tools/doc_kit/config.json 的字典；None 表示不写（脚本用默认值）
    git：True 时先 git init
    """
    root = tempfile.mkdtemp(prefix="dockit-")
    if git:
        subprocess.run(["git", "init", "-q", root], check=True)
    for rel, text in (files or {}).items():
        path = doc_path(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    if config is not None:
        write_config(root, config)
    return root


def write_config(root, config):
    """把配置字典写成项目的 tools/doc_kit/config.json，返回路径。"""
    os.makedirs(os.path.join(root, "tools", "doc_kit"), exist_ok=True)
    path = os.path.join(root, "tools", "doc_kit", "config.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False, indent=2)
    return path


def doc_path(root, rel):
    """项目里某个文档的绝对路径（rel 相对文档根，用 / 分隔）。"""
    return os.path.join(root, DOCS, *rel.split("/"))


def hits(result):
    """把 lint 结果压成 [(规则号, 行号), …]，便于断言。"""
    return [(f["rule"], f["line"]) for f in result["findings"]]


def line_of(text, needle, nth=1):
    """needle 所在的行号（1 起；nth 表示第几次出现）。"""
    seen = 0
    for no, line in enumerate(text.split("\n"), 1):
        if needle in line:
            seen += 1
            if seen == nth:
                return no
    raise AssertionError("找不到：%r" % needle)


def git(*args, cwd):
    """在 cwd 下跑一条 git 命令（带临时用户名和邮箱），返回 (退出码, 标准输出)。"""
    proc = subprocess.run(
        ["git", "-C", cwd, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    return proc.returncode, proc.stdout


MEMORY_HEAD = """# 经验记忆

## 使用说明（先读这里）

（略）

## 目录索引

- [使用说明](#使用说明先读这里)
- [目录索引](#目录索引)
- [主题路由表](#主题路由表按场景跳转)
- [用户设定](#用户设定优先级最高冲突时以此为准)

## 主题路由表（按场景跳转）

%ROUTE%

## 用户设定（优先级最高，冲突时以此为准）

"""
DEFAULT_ROUTE = """| 你正在做 / 遇到 | 先读 | 再深入 |
| --- | --- | --- |
| 任何任务 | 用户设定 | （无） |"""


def memory_md(*topics, route=DEFAULT_ROUTE):
    """一份四个必备章齐全的经验记忆；topics 是若干 (章节标题, 章节正文)。"""
    parts = [MEMORY_HEAD.replace("%ROUTE%", route)]
    for title, body in topics:
        parts += ["## " + title, "", body, ""]
    return "\n".join(parts)


def progress_md(done=""):
    """一份三个章节顺序正确的进度记忆；done 是「已执行」的正文。"""
    return "# 进度记忆\n\n## 正在执行\n\n（无）\n\n## 计划执行\n\n（无）\n\n## 已执行\n\n" + done


def entry(n, date="2026-11-27"):
    """一条统一格式的进度条目（3 行，末尾不带空行）。"""
    return "- %d（%s）**标题%d**\n  **结论**：略。\n  > [验收] 略\n" % (n, date, n)
```

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（3 个用例）

- [ ] **Step 5: 建 `VERSION`、`.gitignore` 与套件自己的两个记忆文件**

`VERSION` 的内容是 `0.1.0`。`.gitignore` 的内容是 `__pycache__/` 和 `*.pyc` 两行。

`docs/开发文档/记忆/经验记忆.md`（四个必备章加一个空的主题章；正文措辞可以润色，结构不能变）：

```markdown
# 经验记忆

## 使用说明（先读这里）

这是套件自己的经验记忆，也是格式的范例。读法与修改纪律以套件根 `AGENTS.md` 的通用核心为准；在它生成之前，以设计文档 5.3 的对照表为准。

## 目录索引

- ⭐ [使用说明（先读这里）](#使用说明先读这里) — 读法与修改纪律在哪里
- ⭐ [开发经验](#开发经验) — 套件开发中踩过的坑

## 主题路由表（按场景跳转）

| 你正在做 / 遇到 | 先读 | 再深入 |
| --- | --- | --- |
| 接手套件开发 | 使用说明 | 开发经验 |

## 用户设定（优先级最高，冲突时以此为准）

（暂无）

## 开发经验

（暂无；条目格式：`- YYYY-MM-DD：**一句话结论**：背景；判据 / 反例 / 再评估条件`）
```

`docs/开发文档/记忆/进度记忆.md`（编号从 1 开始，新的在最前）：

```markdown
# 进度记忆

## 正在执行

- 计划 1（检查脚本）任务 2：`tools/doc_kit/doc_common.py`

## 计划执行

- 计划 1（检查脚本）任务 3~14
- 计划 2（钩子）、计划 3（模板与安装器）、计划 4（skills 与自举）

## 已执行

- 1（2026-11-30）**搭建测试基础设施，建立套件自己的记忆文件**
  **用户指令**：批准设计文档第 2 版，开始写并执行实施计划。
  **新增**：`tests/kitpath.py`、`tests/test_common.py`、`VERSION`、`.gitignore`，以及本文件与经验记忆。
  **结论**：测试公共设施可用；两个记忆文件按最终格式建立。
  > [验收] `python3 -m unittest discover -s tests`：3 通过，0 失败
```

- [ ] **Step 6: 提交**

```bash
git add tests/ VERSION .gitignore docs/开发文档/记忆/
git commit -m "chore: 测试基础设施与套件自己的记忆文件"
```

---

### Task 2: `doc_common.py`（配置、路径、排除项、容错读文本）

**Files:**
- Create: `tools/doc_kit/doc_common.py`
- Test: `tests/test_common.py`（追加）

**Interfaces:**
- Produces（后面每个任务都用）：

  ```text
  KIT_NAME = "doc-kit"
  DEFAULT_DOCS_ROOT = "docs/开发文档"
  TOOL_DIR = "tools/doc_kit"
  CONFIG_FILE = "tools/doc_kit/config.json"           # 相对项目根
  BASELINE_FILE = "tools/doc_kit/lint_baseline.json"  # 相对项目根
  BUILTIN_EXCLUDES = ("**/res/**", "**/证据/**", "资料/**", "**/草稿本.md")  # 相对文档根
  TEMPLATE_PREFIX = "_模板"
  SKELETON_FILES: tuple                             # 文档根相对、用 / 分隔；取值见 Step 3

  class ConfigError(Exception): ...
  def default_config() -> dict                        # 每次返回深拷贝
  def deep_merge(base: dict, override: dict) -> dict   # 字典递归合并；列表与标量整体替换；不改入参
  def load_config(project_root: str, config_file: str = None) -> dict   # 抛 ConfigError
  def docs_root(project_root: str, config: dict) -> str                # 绝对路径
  def to_posix(path: str) -> str
  def rel_posix(path: str, base: str) -> str | None   # 归一化后不在 base 下返回 None
  def is_template(path: str) -> bool                  # 文件名以 TEMPLATE_PREFIX 开头
  def is_excluded(rel_to_docs: str, config: dict) -> bool    # 模板 + 内置排除项 + config["exclude"]
  def fnmatch_path(path: str, pattern: str) -> bool
  def read_text(path: str) -> str | None              # 去 BOM、CRLF→LF；解码失败返回 None
  def iter_md_files(droot: str, config: dict) -> list  # 未排除的 .md，绝对路径，已排序
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_common.py` 末尾；在 `import kitpath` 那行下面补 `import tempfile`、`import doc_common  # noqa: E402`）

```python
class TestFnmatchPath(unittest.TestCase):
    CASES = [
        ("资料/a.md", "资料/**", True),
        ("资料/x/b.md", "资料/**", True),
        ("资源/a.md", "资料/**", False),
        ("任务列表/res/1.a任务/x.md", "**/res/**", True),
        ("任务列表/res/", "**/res/**", True),
        ("x/res.md", "**/res/**", False),
        ("测试记录/证据/a.png", "**/证据/**", True),
        ("记忆/草稿本.md", "**/草稿本.md", True),
        ("记忆/经验记忆.md", "记忆/**", True),
        ("tools/doc_kit/doc_lint.py", "tools/doc_kit/**", True),
        ("a/b/c.md", "a/**/*.md", True),
        ("a/c.md", "a/**/*.md", True),
        ("旧文档/b.md", "旧文档/**", True),
    ]

    def test_cases(self):
        for path, pattern, want in self.CASES:
            with self.subTest("%s ~ %s" % (path, pattern)):
                self.assertEqual(doc_common.fnmatch_path(path, pattern), want)


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_defaults_when_file_missing(self):
        cfg = doc_common.load_config(self.root)
        self.assertEqual(cfg["docs_root"], "docs/开发文档")
        self.assertEqual(cfg["limits"]["index_line_chars"], 200)
        self.assertEqual(cfg["limits"]["memory_chapter_lines"], 400)
        self.assertEqual(cfg["guard"]["temp_idle_seconds"], 900)
        self.assertEqual(cfg["guard"]["context_keywords"],
                         ["上下文不足", "上下文不够", "上下文快满", "上下文要溢出"])
        self.assertEqual(cfg["hooks"], {"enabled": True})
        self.assertIn("压缩摘要", cfg["pre_compact_text"])

    def test_override_merges_without_mutating_defaults(self):
        before = json.dumps(doc_common.default_config(), sort_keys=True, ensure_ascii=False)
        kitpath.write_config(self.root, {"limits": {"index_line_chars": 50}, "exclude": ["旧文档/**"]})
        cfg = doc_common.load_config(self.root)
        self.assertEqual((cfg["limits"]["index_line_chars"], cfg["limits"]["index_file_chars"]), (50, 20000))
        self.assertEqual(cfg["exclude"], ["旧文档/**"])
        self.assertEqual(json.dumps(doc_common.default_config(), sort_keys=True, ensure_ascii=False), before)

    def test_invalid_json_raises_config_error(self):
        path = kitpath.write_config(self.root, {})
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{oops")
        with self.assertRaises(doc_common.ConfigError):
            doc_common.load_config(self.root)

    def test_bad_rule_level_raises_config_error(self):
        kitpath.write_config(self.root, {"rules": {"S01": "maybe"}})
        with self.assertRaises(doc_common.ConfigError):
            doc_common.load_config(self.root)

    def test_explicit_config_file(self):
        path = os.path.join(self.root, "c.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('{"docs_root": "docs"}')
        self.assertEqual(doc_common.load_config(self.root, path)["docs_root"], "docs")
        with self.assertRaises(doc_common.ConfigError):          # 显式给出的文件不存在：不能悄悄回落到默认值
            doc_common.load_config(self.root, os.path.join(self.root, "不存在.json"))


class TestPaths(unittest.TestCase):
    def setUp(self):
        self.root = kitpath.make_project(
            {"index.md": "# 入口\n", "资料/x.md": "", "详细设计/_模板_模块README.md": "", "旧文档/a.md": ""},
            {"exclude": ["旧文档/**"]})

    def tearDown(self):
        shutil.rmtree(self.root, True)

    def test_to_posix_and_rel_posix(self):
        self.assertEqual(doc_common.to_posix("docs\\开发文档\\index.md"), "docs/开发文档/index.md")
        self.assertEqual(doc_common.rel_posix("/a/b/c.md", "/a"), "b/c.md")
        self.assertIsNone(doc_common.rel_posix("/a/b/../x/c.md", "/a/b"))

    def test_docs_root_is_absolute(self):
        self.assertEqual(doc_common.docs_root(self.root, {"docs_root": "docs/开发文档"}),
                         os.path.join(self.root, "docs", "开发文档"))

    def test_is_excluded(self):
        cfg = doc_common.load_config(self.root)
        cases = [("详细设计/_模板_模块README.md", True), ("记忆/草稿本.md", True), ("资料/lvgl/a.md", True),
                 ("任务列表/res/1.x任务/a.md", True), ("测试记录/证据/a.png", True), ("旧文档/a.md", True),
                 ("index.md", False), ("记忆/经验记忆.md", False), ("任务列表/tasks/1.x任务.md", False)]
        for rel, want in cases:
            with self.subTest(rel):
                self.assertEqual(doc_common.is_excluded(rel, cfg), want)

    def test_read_text_tolerates_bom_crlf_and_reports_bad_bytes(self):
        good = os.path.join(self.root, "a.md")
        with open(good, "wb") as fh:
            fh.write(b"\xef\xbb\xbf# \xe6\xa0\x87\xe9\xa2\x98\r\nx\r\n")
        self.assertEqual(doc_common.read_text(good), "# 标题\nx\n")
        bad = os.path.join(self.root, "b.md")
        with open(bad, "wb") as fh:
            fh.write(b"\xff\xfe\x00")
        self.assertIsNone(doc_common.read_text(bad))

    def test_iter_md_files_skips_excluded_and_sorts(self):
        cfg = doc_common.load_config(self.root)
        got = doc_common.iter_md_files(doc_common.docs_root(self.root, cfg), cfg)
        self.assertEqual([os.path.relpath(p, self.root).replace(os.sep, "/") for p in got],
                         ["docs/开发文档/index.md"])


class TestSkeletonFiles(unittest.TestCase):
    def test_unique_posix_and_complete(self):
        files = doc_common.SKELETON_FILES
        self.assertEqual(len(set(files)), len(files))
        self.assertFalse(any("\\" in p for p in files))
        for must in ("index.md", "记忆/经验记忆.md", "记忆/进度记忆.md", "记忆/草稿本.md",
                     "详细设计/_模板_模块README.md", "代码检查/src/_模板_代码检查.md", "资料/.gitkeep"):
            self.assertIn(must, files)


class TestCompat(unittest.TestCase):
    def test_all_python_files_parse_as_py38(self):
        import ast
        paths = [os.path.join(kitpath.KIT_ROOT, "install.py")]  # install.py 要到计划 3 才出现
        for folder in ("tools/doc_kit", "tests"):
            base = os.path.join(kitpath.KIT_ROOT, *folder.split("/"))
            paths += [os.path.join(base, n) for n in sorted(os.listdir(base))]
        paths = [p for p in paths if p.endswith(".py") and os.path.isfile(p)]
        self.assertGreater(len(paths), 0)
        for path in paths:
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            with self.subTest(os.path.relpath(path, kitpath.KIT_ROOT)):
                ast.parse(src, filename=path, feature_version=(3, 8))
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: 导入失败，`ModuleNotFoundError: No module named 'doc_common'`

- [ ] **Step 3: 写 `tools/doc_kit/doc_common.py`**

模块顶部 `from __future__ import annotations`。常量、函数签名照上面的 Interfaces 块。下面只写签名定不下来的东西。

`DEFAULT_CONFIG`（设计 5.10 的默认值，逐字照抄）：

```python
DEFAULT_CONFIG = {
    "version": 1,
    "docs_root": "docs/开发文档",
    "rules": {},
    "limits": {
        "index_line_chars": 200,
        "index_file_chars": 20000,
        "progress_entries": 100,
        "progress_entry_lines": 60,
        "memory_total_lines": 2000,
        "memory_chapter_lines": 400,
    },
    "memory_keywords": ["判据", "反例", "再评估", "触发条件", "适用条件", "前提", "否则", "依据"],
    "exclude": [],
    "guard": {
        "scope": "code",
        "ignore": ["docs/开发文档/**", "tools/doc_kit/**", ".claude/**"],
        "max_blocks": 1,
        "temp_keywords": ["临时任务", "不记进度"],
        "temp_idle_seconds": 900,
        "context_keywords": ["上下文不足", "上下文不够", "上下文快满", "上下文要溢出"],
    },
    "hooks": {"enabled": True},
    "pre_compact_text": (
        "[doc-kit] 写压缩摘要时逐项保留：当前任务的编号与名称；三个记忆文件的路径（见下一行）；"
        "已完成与未完成的步骤；待用户决策的问题（保留用户原话）；已跑过的验证命令与结果；"
        "用户在本会话里给出的设定与纠正。压缩后恢复工作时先读进度记忆的「正在执行」。"),
}
```

`SKELETON_FILES`（设计 5.4 的骨架树，含占位的 `.gitkeep`）：

```python
SKELETON_FILES = (
    "index.md",
    "概要设计.md",
    "记忆/经验记忆.md",
    "记忆/进度记忆.md",
    "记忆/草稿本.md",
    "详细设计/_模板_模块README.md",
    "详细设计/测试设计/README.md",
    "代码检查/index.md",
    "代码检查/src/_模板_代码检查.md",
    "任务列表/index.md",
    "任务列表/tasks/.gitkeep",
    "任务列表/res/.gitkeep",
    "错误修正/index.md",
    "错误修正/list/.gitkeep",
    "错误修正/res/.gitkeep",
    "规范/文档审核.md",
    "规范/代码规范.md",
    "测试记录/README.md",
    "测试记录/测试日志.md",
    "测试记录/用例执行记录.md",
    "测试记录/缺陷与异常.md",
    "测试记录/测试报告.md",
    "测试记录/证据/.gitkeep",
    "资料/.gitkeep",
)
```

几个签名定不下来的点：

- `fnmatch_path` 把模式翻译成正则后用 `fullmatch`：`**/` → `(?:.*/)?`；其余位置的 `**` → `.*`；`*` → `[^/]*`；`?` → `[^/]`；别的字符 `re.escape`。
- `load_config`：没有给 `config_file` 时读默认路径，默认路径上没有文件 → 返回默认值；显式给了 `config_file` 而那个文件不存在 → `ConfigError`（路径打错不能悄悄按默认值跑）；文件存在但读不出、不是 JSON、不是对象 → `ConfigError`，消息以「配置文件」开头并带路径与原因；`rules` 不是字典，或它的值不在 `error` / `warning` / `off` 里 → `ConfigError`（规则号是否认识由 `doc_lint` 判断）。读取时容忍 BOM。
- `read_text`：先去掉 UTF-8 BOM，按 UTF-8 严格解码，失败返回 `None`；成功后把 `\r\n` 和单独的 `\r` 都换成 `\n`。
- `iter_md_files`：`os.walk` 文档根，跳过被排除的文件与不是 `.md` 的文件；被整体排除的目录（例如 `资料/` 下有 1.5 万个文件）可以直接剪枝，不再往下走。
- `rel_posix`：两个路径先 `os.path.normpath(os.path.abspath(...))`，用 `os.path.commonpath` 判断是否在 `base` 下。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 3 个 + 新 13 个，共 16 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_common.py tests/test_common.py
git commit -m "feat(common): 配置、路径、排除项与容错读文本的共用模块"
```

---

### Task 3: `doc_lint.py` 框架（规则注册表、两种模式、级别、基线、命令行）

**Files:**
- Create: `tools/doc_kit/doc_lint.py`
- Test: `tests/test_lint.py`（新建）

**Interfaces:**
- Consumes：`doc_common.load_config / ConfigError / docs_root / is_excluded / rel_posix / iter_md_files / read_text / BASELINE_FILE`
- Produces（任务 4~11、计划 2 的钩子、计划 3 的测试都用）：

  ```text
  Rule = collections.namedtuple("Rule", "id name default_level scope run")
  #   scope == "file"：run(ctx, path) -> Iterable[(line: int | None, message: str, default_level: str)]
  #     全量模式对每个未排除的 .md 跑一次；单文件模式对给定文件跑一次（不适用就返回空）
  #   scope == "project"：run(ctx) -> Iterable[(path, line, message, default_level)]，只在全量模式跑；
  #     path 是这条发现所属文件的绝对路径（报「文件缺失」时是它本该在的路径），一条发现只说一个文件
  RULES: dict                 # 规则号 -> Rule，由 RULE_TABLE（按编号排列的元组）生成；本任务之后 RULE_TABLE 还是空的
  READ_RULE_ID = "READ"       # 伪规则：文件无法解码。恒为 warning，不能配置，不能关闭

  class LintContext:          # 属性：project_root、docs_root（都是绝对路径）、config、levels
      def text(self, path) -> str | None      # 带缓存；解码失败时登记一条 READ 发现并返回 None
      def rel(self, path) -> str              # 相对 project_root 的 POSIX 路径
      def rel_docs(self, path) -> str | None  # 相对 docs_root 的 POSIX 路径；不在文档根下返回 None
      def md_files(self) -> list              # 文档根下未排除的 .md：绝对路径、已排序、带缓存

  Finding = dict              # {"rule": str, "level": str, "file": str, "line": int | None, "message": str}

  def lint_project(project_root, config=None, *, only=None, ignore_baseline=False) -> dict
  def lint_files(project_root, files, config=None, *, only=None, ignore_baseline=False) -> dict
  #   都返回 {"errors": int, "warnings": int, "suppressed": int, "findings": [Finding, …]}
  #   findings 按 (file, line or 0, rule) 排序：没有行号的发现（line 是 None）排在同一文件的最前面；
  #   file 是相对 project_root 的 POSIX 路径
  #   config 给 None 时用 load_config(project_root)；only 是规则号的集合
  def finding_key(finding) -> str      # "规则号|文件|消息"，基线键，不含行号
  def write_baseline(project_root, config=None) -> str   # 写 tools/doc_kit/lint_baseline.json，返回路径
  def format_text(result, quiet_warnings=False) -> str
  def main(argv=None) -> int
  ```

- [ ] **Step 1: 写失败测试**（新建 `tests/test_lint.py`）

文件开头的固定几行之后，再导入这些：

```python
import contextlib
import io
import json
import shutil
import unittest

import doc_common  # noqa: E402
import doc_lint  # noqa: E402


class RuleCase:
    """按「名字 / 文档树 / 期望命中」逐条验证一个规则的混入类，本身不是测试用例。

    用法：class TestXxx(RuleCase, unittest.TestCase)。CASES 每项是 (名字, 文档树, 期望命中)
    或 (名字, 文档树, 期望命中, 配置字典)；期望命中是 (规则号, 行号)。
    """

    RULE = ""        # 子类填规则号
    LEVEL = "error"  # 子类填默认级别；None 表示规则本身分多种级别，另写测试断言
    CASES = []       # 子类覆盖

    def test_cases(self):
        for case in self.CASES:
            name, files, want = case[:3]
            config = case[3] if len(case) > 3 else None
            with self.subTest(name):
                root = kitpath.make_project(files, config)
                self.addCleanup(shutil.rmtree, root, True)
                res = doc_lint.lint_project(root, only={self.RULE})
                self.assertEqual(kitpath.hits(res), want)
                if self.LEVEL:
                    self.assertTrue({f["level"] for f in res["findings"]} <= {self.LEVEL}, res["findings"])


def run_cli(args):
    """跑命令行入口，返回 (退出码, 标准输出, 标准错误)。"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = doc_lint.main(args)
    return code, out.getvalue(), err.getvalue()


class TestFramework(unittest.TestCase):
    # 本类的调用一律带 only={"X99"}：后面任务加进来的规则（S01、S03 等）会对这里的简易夹具报问题，
    # 那与本类要验证的框架行为无关；「全部规则一起跑」由后面各个规则自己的测试类去验。
    def setUp(self):
        self.root = kitpath.make_project(
            {"index.md": "# 入口\nTODO-TEST 甲\n", "记忆/进度记忆.md": "TODO-TEST 乙\nTODO-TEST 丙\n",
             "资料/x.md": "TODO-TEST 丁\n"},
            {"rules": {"X99": "warning"}})

        def dummy(ctx, path=None):
            text = ctx.text(path)
            if text is None:
                return
            for no, line in enumerate(text.split("\n"), 1):
                if "TODO-TEST" in line:
                    yield (no, "发现 TODO-TEST", "error")

        self.saved = doc_lint.RULES.get("X99")
        doc_lint.RULES["X99"] = doc_lint.Rule("X99", "测试用规则", "error", "file", dummy)

    def tearDown(self):
        if self.saved is None:
            del doc_lint.RULES["X99"]
        else:
            doc_lint.RULES["X99"] = self.saved
        shutil.rmtree(self.root, True)

    def doc(self, rel):
        return kitpath.doc_path(self.root, rel)

    def test_project_mode_runs_file_rules_on_every_doc(self):
        res = doc_lint.lint_project(self.root, only={"X99"})
        self.assertEqual(kitpath.hits(res), [("X99", 2), ("X99", 1), ("X99", 2)])
        self.assertEqual((res["errors"], res["warnings"], res["suppressed"]), (0, 3, 0))
        self.assertEqual(res["findings"][0], {"rule": "X99", "level": "warning",
                                              "file": "docs/开发文档/index.md", "line": 2,
                                              "message": "发现 TODO-TEST"})

    def test_project_rule_and_findings_without_line(self):
        def whole(ctx, path=None):                 # project 规则：每份文档报一条，用四元组带自己的路径
            for p in ctx.md_files():
                yield (p, None, "整份文档的发现", "warning")
        doc_lint.RULES["X98"] = doc_lint.Rule("X98", "测试用整文件规则", "warning", "project", whole)
        self.addCleanup(doc_lint.RULES.pop, "X98", None)
        res = doc_lint.lint_project(self.root, only={"X98", "X99"})
        self.assertEqual(res["findings"][0]["file"], "docs/开发文档/index.md")
        self.assertEqual(kitpath.hits(res),                      # 没有行号的发现排在本文件最前面
                         [("X98", None), ("X99", 2), ("X98", None), ("X99", 1), ("X99", 2)])

    def test_file_mode_runs_only_the_given_file(self):
        res = doc_lint.lint_files(self.root, [self.doc("index.md")], only={"X99"})
        self.assertEqual(kitpath.hits(res), [("X99", 2)])

    def test_file_mode_skips_excluded_files(self):
        res = doc_lint.lint_files(self.root, [self.doc("资料/x.md"), self.doc("详细设计/_模板_模块README.md")],
                                  only={"X99"})
        self.assertEqual(res["findings"], [])

    def test_level_off_and_only(self):
        self.assertEqual(len(doc_lint.lint_project(self.root, only={"X99"})["findings"]), 3)
        with self.assertRaises(doc_common.ConfigError):
            doc_lint.lint_project(self.root, only={"NOPE"})
        kitpath.write_config(self.root, {"rules": {"X99": "off"}})
        self.assertEqual(doc_lint.lint_project(self.root, only={"X99"})["findings"], [])

    def test_baseline_suppresses_and_ignore_shows(self):
        self.assertEqual(len(doc_lint.lint_project(self.root, only={"X99"})["findings"]), 3)
        path = doc_lint.write_baseline(self.root)
        self.assertEqual(os.path.basename(path), "lint_baseline.json")
        res = doc_lint.lint_project(self.root, only={"X99"})
        self.assertEqual((res["findings"], res["suppressed"]), ([], 3))
        self.assertEqual(len(doc_lint.lint_project(self.root, only={"X99"}, ignore_baseline=True)["findings"]), 3)

    def test_baseline_ignores_line_numbers(self):
        doc_lint.write_baseline(self.root)
        with open(self.doc("index.md"), "w", encoding="utf-8") as fh:
            fh.write("\n# 入口\nTODO-TEST 甲\n")
        moved = doc_lint.lint_project(self.root, only={"X99"}, ignore_baseline=True)["findings"]
        self.assertEqual(moved[0]["line"], 3)
        self.assertEqual(doc_lint.lint_project(self.root, only={"X99"})["findings"], [])

    def test_corrupt_baseline_is_ignored_with_notice(self):
        with open(os.path.join(self.root, "tools", "doc_kit", "lint_baseline.json"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        code, out, err = run_cli(["--root", self.root, "--only", "X99"])
        self.assertEqual((code, "TODO-TEST" in out, "基线" in err), (0, True, True))

    def test_cli_exit_codes_and_json(self):
        self.assertEqual(run_cli(["--root", self.root, "--only", "X99"])[0], 0)             # X99 配成了 warning
        code, out, _ = run_cli(["--root", self.root, "--only", "X99", "--json"])
        data = json.loads(out)
        self.assertEqual((code, sorted(data)), (0, ["errors", "findings", "suppressed", "warnings"]))
        self.assertEqual(sorted(data["findings"][0]), ["file", "level", "line", "message", "rule"])
        self.assertEqual(run_cli(["--root", self.root, "--only", "X99", "--strict"])[0], 1)
        self.assertEqual(run_cli(["--root", self.root, "--only", "NOPE"])[0], 2)
        path = kitpath.write_config(self.root, {})
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{oops")
        code, _, err = run_cli(["--root", self.root])
        self.assertEqual((code, "配置" in err), (2, True))
        kitpath.write_config(self.root, {"rules": {"X99": "maybe"}})
        self.assertEqual(run_cli(["--root", self.root])[0], 2)
        kitpath.write_config(self.root, {"rules": {"NOPE": "error"}})
        code, _, err = run_cli(["--root", self.root])
        self.assertEqual((code, "NOPE" in err), (2, True))

    def test_cli_text_format(self):
        kitpath.write_config(self.root, {})                     # 不配置：取规则自己的默认级别 error
        code, out, _ = run_cli(["--root", self.root, "--only", "X99"])
        self.assertEqual(code, 1)
        self.assertIn("docs/开发文档/index.md:2: [X99 error] 发现 TODO-TEST", out)
        self.assertIn("汇总", out)
        kitpath.write_config(self.root, {"rules": {"X99": "warning"}})
        code, out, _ = run_cli(["--root", self.root, "--only", "X99", "--quiet-warnings"])
        self.assertEqual(code, 0)
        self.assertNotIn("index.md:2", out)                     # warning 行不列出
        self.assertIn("3 warning", out)                         # 汇总里仍然计数

    def test_undecodable_file_reports_read_warning(self):
        with open(self.doc("坏文件.md"), "wb") as fh:
            fh.write(b"\xff\xfe\x00")
        res = doc_lint.lint_project(self.root, only={"X99"})      # READ 伪规则不受 only 影响，照常登记
        self.assertIn(("READ", None), kitpath.hits(res))
        self.assertEqual(res["errors"], 0)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: 导入失败，`ModuleNotFoundError: No module named 'doc_lint'`

- [ ] **Step 3: 写 `tools/doc_kit/doc_lint.py` 的框架部分**

模块顶部 `from __future__ import annotations`。`RULE_TABLE` 先留空元组，`RULES = {r.id: r for r in RULE_TABLE}`。命令行这一版只实现 `--root`（不给时用当前目录）、`--config`、`--json`、`--only`、`--strict`、`--quiet-warnings`、`--ignore-baseline`、`--write-baseline`（`--file`、`--staged`、`init-config` 在任务 11 加）。签名定不下来的点：

- **级别的决定**：`ctx.levels` 里配了 `off` → 这条规则不跑；配了 `error` / `warning` → 这条规则的所有发现都用配置的级别；没配 → 用发现自带的默认级别。`READ` 恒为 `warning`。
- **配置校验**：`config["rules"]` 里出现 `RULES` 没有的规则号，或 `only` 里有不认识的规则号 → 抛 `doc_common.ConfigError`，消息里带那个规则号。级别取值的校验在 `doc_common.load_config` 里已经做了。
- **`lint_project`**：先跑 `scope == "project"` 的规则（只传 `ctx`），再对 `ctx.md_files()` 里的每个文件跑 `scope == "file"` 的规则。
- **`lint_files`**：对每个给定路径先把 `\` 换成 `/` 并转成绝对路径；不是 `.md`、或不存在、或在文档根下但被排除、或既不在文档根下也不是项目根的 `AGENTS.md` / `CLAUDE.md` → 跳过；其余的跑全部 `scope == "file"` 的规则（规则自己判断适不适用）。
- **基线**：文件是 `<项目根>/tools/doc_kit/lint_baseline.json`，内容 `{"version": 1, "keys": [发现键, …]}`（已排序）。默认把键在基线里的发现计入 `suppressed` 而不放进 `findings`；`--ignore-baseline` 时全部照报。基线文件读不出来或不是 JSON → 当作没有基线，往 stderr 写一句含「基线」的提示。`write_baseline` 把当前全部发现（无视已有基线）的键写进去，这是全脚本唯一的写文件入口（任务 11 的 `init-config` 除外）。
- **文本输出**（`format_text`）：每条发现一行，`文件:行: [规则号 级别] 说明`；没有行号的写成 `文件: [规则号 级别] 说明`；最后一行 `汇总：N error，M warning，K 条被基线抑制`。`quiet_warnings=True` 时不列 warning 的行，汇总照常。
- **`main`**：退出码 = 有 error → 1；没有 error 但 `--strict` 且有 warning → 1；否则 0。`ConfigError` 与 argparse 的用法错误都把原因写到 stderr 并**返回** 2（不抛 `SystemExit`）。`--only` 是逗号分隔的规则号。`--write-baseline`：把基线写好后，只把基线文件的路径打印到 stdout，不打印报告，退出 0（这一步的目的是写基线，不是报告问题）。`--config` 显式给的文件不存在时，`load_config` 抛的 `ConfigError` 同样走「返回 2」。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 16 个 + 新 11 个，共 27 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 规则注册表、全量与单文件两种模式、级别、基线与命令行"
```

---

### Task 4: 骨架规则 S01~S03

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`（`RULE_TABLE` 加三条；加两个标题解析的辅助函数）
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Consumes：Task 3 的 `Rule`、`LintContext`、`RuleCase`
- Produces：
  - 规则函数的命名约定（后面每个任务都照此）：函数名 `_<规则号小写>`，签名 `(ctx, path=None)`；按编号顺序登记进 `RULE_TABLE`。
  - `Rule("S01", "骨架完整性", "error", "project", _s01)`、`Rule("S02", "经验记忆必备四章", "error", "file", _s02)`、`Rule("S03", "进度记忆三章与顺序", "error", "file", _s03)`
  - `doc_lint.strip_code(text) -> str`：把围栏代码块（连围栏行）与行内代码的内容换成等长的空格，换行保留，所以行号和列号都不变
  - `doc_lint.headings(text) -> list`：代码块之外的标题，`[(级别, 标题文字, 行号), …]`；标题文字去掉首尾空白和行尾的 `#`
  - `doc_lint.section_body(text, title, level=2) -> tuple | None`：某个标题的正文范围 `(首行, 末行)`（1 起、都含，不含标题行；正文为空时末行 = 首行 − 1）；找不到标题返回 `None`

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
ALL_MD = {p: "# x\n" for p in doc_common.SKELETON_FILES if p.endswith(".md")}   # 18 份骨架文档


class TestS01(unittest.TestCase):
    def project(self, files, config=None):
        root = kitpath.make_project(files, config)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_missing_required_is_error_and_the_rest_is_warning(self):
        res = doc_lint.lint_project(self.project({"index.md": "# 入口\n"}), only={"S01"})
        got = {(f["level"], f["file"]) for f in res["findings"]}
        self.assertEqual({f for lv, f in got if lv == "error"},
                         {"docs/开发文档/记忆/经验记忆.md", "docs/开发文档/记忆/进度记忆.md"})
        self.assertIn(("warning", "docs/开发文档/概要设计.md"), got)
        self.assertIn(("warning", "docs/开发文档/记忆/草稿本.md"), got)
        self.assertEqual(len(res["findings"]), len(ALL_MD) - 1)
        self.assertTrue(all("重跑安装器" in f["message"] for f in res["findings"]))

    def test_complete_skeleton_is_clean(self):
        self.assertEqual(doc_lint.lint_project(self.project(ALL_MD), only={"S01"})["findings"], [])

    def test_missing_templates_count_as_warning(self):
        files = {p: t for p, t in ALL_MD.items() if "_模板" not in p}
        res = doc_lint.lint_project(self.project(files), only={"S01"})
        self.assertEqual([f["file"] for f in res["findings"]],
                         ["docs/开发文档/代码检查/src/_模板_代码检查.md", "docs/开发文档/详细设计/_模板_模块README.md"])
        self.assertEqual({f["level"] for f in res["findings"]}, {"warning"})

    def test_level_can_be_downgraded(self):
        res = doc_lint.lint_project(self.project({"index.md": "# 入口\n"}, {"rules": {"S01": "warning"}}),
                                    only={"S01"})
        self.assertEqual((res["errors"], res["warnings"]), (0, len(ALL_MD) - 1))


class TestS02(RuleCase, unittest.TestCase):
    RULE = "S02"
    CASES = [
        ("四章齐全", {"记忆/经验记忆.md": kitpath.memory_md()}, []),
        ("标题只写前缀也算", {"记忆/经验记忆.md": kitpath.memory_md().replace(
            "## 使用说明（先读这里）", "## 使用说明")}, []),
        ("缺用户设定", {"记忆/经验记忆.md": kitpath.memory_md().replace(
            "## 用户设定（优先级最高，冲突时以此为准）", "## 其它")}, [("S02", None)]),
        ("写成三级标题不算", {"记忆/经验记忆.md": kitpath.memory_md().replace("## 目录索引", "### 目录索引")},
         [("S02", None)]),
    ]

    def test_message_names_the_chapter(self):
        text = kitpath.memory_md().replace("## 目录索引", "### 目录索引")
        root = kitpath.make_project({"记忆/经验记忆.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        res = doc_lint.lint_project(root, only={"S02"})
        self.assertEqual([f["level"] for f in res["findings"]], ["error"])
        self.assertIn("目录索引", res["findings"][0]["message"])


class TestS03(RuleCase, unittest.TestCase):
    RULE = "S03"
    CASES = [
        ("三章齐全顺序正确", {"记忆/进度记忆.md": kitpath.progress_md()}, []),
        ("缺计划执行", {"记忆/进度记忆.md": "# 进度记忆\n\n## 正在执行\n\n## 已执行\n\n"}, [("S03", None)]),
        ("顺序颠倒", {"记忆/进度记忆.md": "# 进度记忆\n\n## 计划执行\n\n## 正在执行\n\n## 已执行\n\n"},
         [("S03", None)]),
    ]


class TestHeadings(unittest.TestCase):
    def test_strip_code_keeps_line_numbers(self):
        text = "正文 `代码` 正文\n```\n代码块\n```\n尾巴 {{x}}\n"
        self.assertEqual(doc_lint.strip_code(text), "正文      正文\n   \n   \n   \n尾巴 {{x}}\n")

    def test_headings_skip_code_blocks(self):
        text = "# 一\n\n## 二 甲\n\n```\n## 代码里的标题\n```\n\n### 三 ##\n"
        self.assertEqual(doc_lint.headings(text), [(1, "一", 1), (2, "二 甲", 3), (3, "三", 9)])

    def test_section_body(self):
        text = "## 甲\n\n正文一\n正文二\n\n## 乙\n\n### 子\n内容\n"
        self.assertEqual(doc_lint.section_body(text, "甲"), (2, 5))
        self.assertEqual(doc_lint.section_body(text, "乙"), (7, 9))       # 三级标题「子」算在「乙」的正文里
        self.assertEqual(doc_lint.section_body(text, "子", level=3), (9, 9))
        self.assertEqual(doc_lint.section_body("## 空\n## 下一个\n", "空"), (2, 1))   # 正文为空
        self.assertEqual(doc_lint.section_body(text, "不存在"), None)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestS01`、`TestS02`、`TestS03` 因为「规则号不认识：S01」报错，`TestHeadings` 因为没有 `headings` 属性报错；原有 27 个用例不受影响

- [ ] **Step 3: 实现三条规则与两个辅助函数**

- **S01**（全量模式）：`doc_common.SKELETON_FILES` 共 24 项，其中 18 项是 `.md`。S01 只检查这 18 项，按固定路径看文件在不在，不看排除项（设计 5.6 里唯一的例外）。缺 `index.md`、`记忆/经验记忆.md`、`记忆/进度记忆.md` → error；缺其余骨架文档（含两个 `_模板` 文件和草稿本）→ warning。每个缺失文件一条发现，用四元组 `(它本该在的绝对路径, None, 说明, 级别)`（见任务 3 的 `Rule` 注释），说明里带「重跑安装器」。
- **S02**（单文件规则，只对 `记忆/经验记忆.md` 生效）：取二级标题，「使用说明」「目录索引」「主题路由表」「用户设定」四个前缀各找一次；某个前缀没有任何二级标题以它开头 → 一条 error，说明里写出缺的是哪一章。文件不存在或读不出来 → 不报（缺文件归 S01 管）。
- **S03**（单文件规则，只对 `记忆/进度记忆.md` 生效）：三个二级标题「正在执行」「计划执行」「已执行」必须按这个顺序出现。缺一章 → 一条 error；都齐全但顺序不对 → 一条 error。
- **`strip_code`**：先处理围栏代码块（行首连续三个及以上的反引号或 `~` 开始，到同样字符的围栏行为止，连围栏行一起挖掉），再处理剩下的反引号行内代码。结果与原文等长、换行位置相同。后面的规则凡是要「跳过代码」都用它，不要再各写一套。
- **`headings`**：对 `strip_code` 的结果逐行扫描，标题行是 `^(#{1,6})\s+(.*?)\s*#*\s*$`。
- **`section_body`**：正文从标题行的下一行开始，到下一个**同级或更高级**标题的上一行为止。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 27 个 + 新 10 个，共 37 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 骨架完整性、经验记忆必备四章、进度记忆三章与顺序（S01~S03）"
```

---

### Task 5: 链接规则 L01、L02（含 V3 的真实锚点回归）

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Consumes：Task 4 的 `strip_code`、`headings`
- Produces（任务 6 的 I01 也要用）：

  ```text
  Link = collections.namedtuple("Link", "line target")   # target 是括号里的原文（去掉 < > 与可选的 "标题"）
  def iter_links(text) -> list                 # 跳过围栏代码块与行内代码
  def split_target(target) -> tuple            # (路径部分, 锚点)，都去掉首尾空白；没有 # 时锚点是空串
  def is_external(target) -> bool              # http:// https:// mailto: 开头，或没有路径部分（纯锚点）
  def resolve_target(src_path, path_part) -> str | None
  #   URL 解码后，相对源文件所在目录的绝对路径；路径部分以 / 开头时返回 None（不检查）
  def slugify(title) -> str
  def heading_slugs(text) -> dict              # slug -> 行号；重复标题依次加 -1、-2
  Rule("L01", "相对链接目标存在", "error", "file", _l01)
  Rule("L02", "锚点可解析", "error", "file", _l02)
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
class TestIterLinks(unittest.TestCase):
    def test_skips_code_and_keeps_raw_targets(self):
        text = "\n".join([
            "[a](b.md)",
            "`[b](c.md)`",
            "```md",
            "[c](d.md)",
            "```",
            '[d](<e f.md#x> "标题")',
            "![图](g.png)",
            "[e](h%20i.md)",
        ])
        self.assertEqual([(lk.line, lk.target) for lk in doc_lint.iter_links(text)],
                         [(1, "b.md"), (6, "e f.md#x"), (7, "g.png"), (8, "h%20i.md")])


class TestSlugify(unittest.TestCase):
    def test_cases(self):
        cases = [("用户设定（优先级最高，冲突时以此为准）", "用户设定优先级最高冲突时以此为准"),
                 ("JS/脚本接口", "js脚本接口"),
                 ("主题路由表（按场景跳转）", "主题路由表按场景跳转"),
                 ("ISR/中断", "isr中断"),
                 ("带 `代码` 的标题", "带-代码-的标题")]
        for title, want in cases:
            with self.subTest(title):
                self.assertEqual(doc_lint.slugify(title), want)


class TestL01(RuleCase, unittest.TestCase):
    RULE = "L01"
    CASES = [
        ("目标存在", {"index.md": "[a](b.md)\n", "b.md": "# b\n"}, []),
        ("目标缺失", {"index.md": "[a](b.md)\n"}, [("L01", 1)]),
        ("目录目标存在", {"index.md": "[a](dir/)\n", "dir/x.txt": "x\n"}, []),
        ("外部链接、邮件、纯锚点不查", {"index.md": "[a](https://x/y)\n[b](mailto:a@b.c)\n[c](#锚)\n"}, []),
        ("带锚点仍然查文件", {"index.md": "[a](b.md#锚)\n"}, [("L01", 1)]),
        ("百分号编码与尖括号目标", {"index.md": "[a](b%20c.md)\n[d](<e f.md>)\n", "b c.md": "", "e f.md": ""}, []),
        ("以斜杠开头的目标不查", {"index.md": "[a](/x.md)\n"}, []),
        ("排除目录里的目标缺失照报", {"index.md": "[a](资料/x.md)\n"}, [("L01", 1)]),
        ("子目录文档的相对路径", {"详细设计/a/README.md": "[x](../../b.md)\n", "b.md": ""}, []),
        ("代码块里的链接不查", {"index.md": "```\n[a](b.md)\n```\n"}, []),
        ("行内代码里的链接不查", {"index.md": "`[a](b.md)`\n"}, []),
    ]


class TestL02(RuleCase, unittest.TestCase):
    RULE = "L02"
    CASES = [
        ("中文标点被去掉",
         {"index.md": "[x](#用户设定优先级最高冲突时以此为准)\n## 用户设定（优先级最高，冲突时以此为准）\n"}, []),
        ("锚点对不上", {"index.md": "[x](#不存在)\n## 标题\n"}, [("L02", 1)]),
        ("跨文件锚点", {"index.md": "[x](b.md#小节)\n", "b.md": "### 小节\n"}, []),
        ("跨文件锚点缺失", {"index.md": "[x](b.md#小节)\n", "b.md": "### 别的\n"}, [("L02", 1)]),
        ("重复标题依次编号", {"index.md": "[x](#重复-1)\n[y](#重复-2)\n## 重复\n## 重复\n"}, [("L02", 2)]),
        ("英文转小写、斜杠被去掉", {"index.md": "[x](#js脚本接口)\n### JS/脚本接口\n"}, []),
        ("目标文件不存在时只报 L01", {"index.md": "[x](b.md#锚)\n"}, []),
        ("目标是排除项时不核对锚点", {"index.md": "[x](资料/a.md#任意)\n", "资料/a.md": "# a\n"}, []),
        ("空锚点不查", {"index.md": "[x](b.md#)\n", "b.md": "# b\n"}, []),
    ]


class TestRealAnchors(unittest.TestCase):
    """V3：IOTEG_HPM 经验记忆.md 里真实存在的标题与锚点。标题行和链接行照抄自源文件。"""

    HEADINGS = ("## 主题路由表（按场景跳转）\n"
                "## 用户设定（优先级最高，冲突时以此为准）\n"
                "### JS/脚本接口\n"
                "### ISR/中断\n")
    LINKS = ("1. 任何任务开始：先读 [用户设定](#用户设定优先级最高冲突时以此为准)（硬约束，冲突时以此为准）\n"
             "2. 按任务场景查 [主题路由表](#主题路由表按场景跳转)，只读命中的二级章节\n"
             "  - ⭐⭐ [JS/脚本接口](#js脚本接口) — 调试会话、断点\n"
             "  - ⭐ [ISR/中断](#isr中断) — 32 位原子\n")

    def test_ioteg_anchors_resolve(self):
        root = kitpath.make_project({"记忆/经验记忆.md": self.LINKS + self.HEADINGS})
        self.addCleanup(shutil.rmtree, root, True)
        res = doc_lint.lint_project(root, only={"L01", "L02"})
        self.assertEqual([f for f in res["findings"] if f["rule"] == "L02"], [])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestIterLinks`、`TestSlugify` 因为没有对应函数报错；`TestL01`、`TestL02` 因为「规则号不认识」报错；原有 37 个用例不受影响

- [ ] **Step 3: 实现链接解析与两条规则**

- **`iter_links`**：对 `strip_code` 的结果匹配 `[文字](目标)`（图片 `![alt](目标)` 也算链接）。括号里的目标可以是 `<…>` 形式（允许空格），后面可以跟一个 `"标题"`，这两样都不进 `target`。匹配的正则你自己定，以测试为准。
- **`slugify`**（设计 5.6 的 GitHub 规则）：转小写；去掉字母、数字、`_`、空格、`-` 以外的字符；每个空白字符换成 `-`。
- **`heading_slugs`**：用 `headings()` 取代码块之外的标题；同一个 slug 第二次出现加 `-1`，第三次加 `-2`。
- **L01**（对每个文档）：逐个链接——外部链接、纯锚点、以 `/` 开头的目标跳过；其余的 `resolve_target` 之后 `os.path.exists`，不存在就在链接所在行报 error，说明里带路径部分。目标落在排除项里照常检查（只看路径，不读内容）。
- **L02**（对每个文档）：只看锚点非空的链接。有路径部分时：目标不存在就跳过（L01 已经报了）；目标是被排除的文件或不是 `.md` 就跳过（不读它的内容）；否则用目标文件的 `heading_slugs` 核对。没有路径部分（纯锚点）时用当前文件的 `heading_slugs`。锚点先 URL 解码，再和 slug 比较；对不上就在链接所在行报 error，说明里带锚点。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 37 个 + 新 5 个，共 42 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 相对链接目标存在、锚点可解析（L01、L02），含真实锚点回归"
```

---

### Task 6: 索引规则 I01、I02

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`（`lint_files` 里加 I01 特例）
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Consumes：Task 5 的 `iter_links / is_external / resolve_target`
- Produces：

  ```text
  def linked_files(ctx) -> set          # 从文档根 index.md 出发，沿相对链接可达的文件（绝对路径）
  def is_linked_by_any(ctx, path) -> bool   # 有没有别的未排除 .md 链接到 path（不算它自己链接自己）
  Rule("I01", "索引可达性", "error", "project", _i01)
  Rule("I02", "索引体量预算", "warning", "project", _i02)
  #   project 规则：全量模式遍历未排除的文档，只查文件名是 index.md 的；规格 5.6 规定单文件模式不跑
  ```

  `lint_files` 从本任务起多一个特例（设计 5.6「单文件模式」）：给定的文件在文档根下、是 `.md`、不是文档根自己的 `index.md`、且 `is_linked_by_any` 为假 → 加一条 I01 发现（没有行号）。这条特例也算 I01 的一次发现：`only` 给了且不含 I01、或 `levels["I01"]` 是 `off` 时不加；级别按 I01 的配置定。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
class TestI01(unittest.TestCase):
    FILES = {"index.md": "[a](a.md)\n", "a.md": "[b](b.md)\n", "b.md": "# b\n", "c.md": "# c\n"}

    def project(self, files=None, config=None):
        root = kitpath.make_project(files or self.FILES, config)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_unreachable_doc_is_reported(self):
        res = doc_lint.lint_project(self.project(), only={"I01"})
        self.assertEqual([(f["rule"], f["file"]) for f in res["findings"]], [("I01", "docs/开发文档/c.md")])
        self.assertEqual(res["findings"][0]["level"], "error")

    def test_missing_index_reports_nothing(self):
        files = {"a.md": "# a\n"}
        self.assertEqual(doc_lint.lint_project(self.project(files), only={"I01"})["findings"], [])

    def test_excluded_docs_are_not_checked(self):
        files = {"index.md": "# x\n", "详细设计/_模板_模块README.md": "# t\n", "资料/x.md": "",
                 "任务列表/res/1.a任务/x.md": "", "记忆/草稿本.md": ""}
        self.assertEqual(doc_lint.lint_project(self.project(files), only={"I01"})["findings"], [])

    def test_config_exclude(self):
        root = self.project({"index.md": "# x\n", "旧文档/a.md": ""}, {"exclude": ["旧文档/**"]})
        self.assertEqual(doc_lint.lint_project(root, only={"I01"})["findings"], [])

    def test_file_mode_reports_an_unlinked_file(self):
        root = self.project()
        self.assertEqual(kitpath.hits(doc_lint.lint_files(root, [kitpath.doc_path(root, "c.md")])), [("I01", None)])
        self.assertEqual(doc_lint.lint_files(root, [kitpath.doc_path(root, "index.md")])["findings"], [])
        self.assertEqual(doc_lint.lint_files(root, [kitpath.doc_path(root, "b.md")])["findings"], [])


class TestI02(RuleCase, unittest.TestCase):
    RULE, LEVEL = "I02", "warning"
    LONG = "x" * 201 + "\n"
    CASES = [
        ("单行超长按文件汇总一条", {"index.md": LONG * 3}, [("I02", None)]),
        ("不超长不报", {"index.md": "x" * 200 + "\n"}, []),
        ("只查 index.md", {"index.md": "# x\n", "记忆/进度记忆.md": LONG}, []),
        ("子目录的 index.md 也查", {"index.md": "# x\n", "代码检查/index.md": LONG}, [("I02", None)]),
        ("全文超预算另报一条", {"index.md": ("x" * 100 + "\n") * 250}, [("I02", None)]),
        ("上限可配", {"index.md": "x" * 11 + "\n"}, [("I02", None)], {"limits": {"index_line_chars": 10}}),
    ]
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestI01`、`TestI02` 因为「规则号不认识」报错；原有 42 个用例不受影响

- [ ] **Step 3: 实现两条规则与单文件特例**

- **`linked_files`**：从 `<文档根>/index.md` 出发做广度优先搜索。只走进未被排除的 `.md` 文件（不读被排除文件的内容）；`resolve_target` 得到的路径用 `os.path.normpath` 归一化之后比较。
- **I01**（全量模式）：`index.md` 不存在就什么都不报（缺文件归 S01 管）；否则 `ctx.md_files()` 里每个不在 `linked_files` 里的文件报一条 error（四元组，带该文件的绝对路径），说明「没有从 index.md 链接到本文档」。
- **单文件特例**：改 `lint_files`，按 Interfaces 里写的条件加 I01 发现。`is_linked_by_any` 遍历 `ctx.md_files()` 里除它以外的文档，看有没有链接解析到这个文件。
- **I02**（project 规则）：遍历 `ctx.md_files()`，文件名是 `index.md` 的才查，每条发现用四元组带该文件的绝对路径。超过 `limits.index_line_chars`（默认 200）字符的行 → 整个文件汇总成一条 warning（说明里写有几行、最长多少字符）；全文超过 `limits.index_file_chars`（默认 20000）字符 → 另报一条。字符数按 `len()` 计，不含换行。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 42 个 + 新 6 个，共 48 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 索引可达性、索引体量预算（I01、I02）与单文件模式的未链接提醒"
```

---

### Task 7: 文档头与占位符规则 D01、T01

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Produces：

  ```text
  D01_GLOBS = ("概要设计.md", "详细设计/**", "规范/*.md", "代码检查/src/**", "任务列表/tasks/**", "错误修正/list/**")
  #   相对文档根；用 doc_common.fnmatch_path 匹配
  def match_any(rel: str, globs) -> bool
  Rule("D01", "文档头元信息", "warning", "file", _d01)
  Rule("T01", "模板占位符残留", "warning", "file", _t01)
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
OK_DOC = "# 标题\n\n更新日期：2026-11-30\n"


class TestD01(RuleCase, unittest.TestCase):
    RULE, LEVEL = "D01", "warning"
    CASES = [
        ("首行 H1 且 30 行内有日期", {"详细设计/a/README.md": OK_DOC}, []),
        ("没有日期", {"详细设计/a/README.md": "# 标题\n\n正文\n"}, [("D01", 1)]),
        ("日期在第 31 行不算", {"详细设计/a/README.md": "# 标题\n" + "\n" * 29 + "2026-11-30\n"}, [("D01", 1)]),
        ("首行不是 H1", {"详细设计/a/README.md": "## 标题\n2026-11-30\n"}, [("D01", 1)]),
        ("允许前面有空行", {"详细设计/a/README.md": "\n\n# 标题\n2026-11-30\n"}, []),
        ("概要设计与规范要查", {"概要设计.md": OK_DOC, "规范/a.md": OK_DOC, "规范/代码规范.md": "正文\n"},
         [("D01", 1), ("D01", 1)]),                                      # 既没有 H1 也没有日期：报两条
        ("任务文档与问题文档要查", {"任务列表/tasks/1.x任务.md": OK_DOC, "错误修正/list/1.x问题.md": "正文\n"},
         [("D01", 1), ("D01", 1)]),
        ("检查文档要查", {"代码检查/src/x.md": "正文\n"}, [("D01", 1), ("D01", 1)]),
        ("不在范围内的文件不查",
         {"index.md": "正文\n", "记忆/经验记忆.md": "正文\n", "测试记录/README.md": "正文\n",
          "代码检查/index.md": "正文\n", "任务列表/index.md": "正文\n", "错误修正/index.md": "正文\n"}, []),
        ("模板不查", {"详细设计/_模板_模块README.md": "正文\n"}, []),
    ]


class TestT01(RuleCase, unittest.TestCase):
    RULE, LEVEL = "T01", "warning"
    CASES = [
        ("正文残留占位符", {"index.md": "项目 {{项目名}} 的文档\n"}, [("T01", 1)]),
        ("同一行两处报两条", {"index.md": "{{项目名}} {{文档根}}\n"}, [("T01", 1), ("T01", 1)]),
        ("代码块里不报", {"index.md": "```\n{{项目名}}\n```\n"}, []),
        ("行内代码里不报", {"index.md": "`{{项目名}}`\n"}, []),
        ("模板文件不报", {"详细设计/_模板_模块README.md": "{{项目名}}\n"}, []),
    ]

    def test_project_root_rule_files_are_checked(self):
        root = kitpath.make_project({"index.md": "# 入口\n"})
        self.addCleanup(shutil.rmtree, root, True)
        path = os.path.join(root, "AGENTS.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# 规则\n\n文档在 {{DOCS_ROOT}} 下\n")
        self.assertEqual(kitpath.hits(doc_lint.lint_files(root, [path])), [("T01", 3)])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestD01`、`TestT01` 因为「规则号不认识」报错；原有 48 个用例不受影响

- [ ] **Step 3: 实现两条规则**

- **D01**：`ctx.rel_docs(path)` 命中 `D01_GLOBS` 才生效。第一个非空行必须以 `# ` 开头，否则在首行报 warning；前 30 行里必须能匹配 `\d{4}-\d{2}-\d{2}`，否则在首行报 warning。两个问题各报各的。
- **T01**：对 `strip_code` 的结果匹配 `\{\{[^{}]*\}\}`，每处一条 warning，报在所在行，说明里带那段占位符。对每个被检查的文档都生效（单文件模式下项目根的 `AGENTS.md` / `CLAUDE.md` 也算，所以 `{{DOCS_ROOT}}` 没被替换时会被发现）。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 48 个 + 新 3 个，共 51 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 文档头元信息、模板占位符残留（D01、T01）"
```

---

### Task 8: 经验记忆规则 M01~M04

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Consumes：Task 4 的 `headings`、`section_body`；Task 5 的 `slugify`、`iter_links`
- Produces（任务 9 的进度条目解析沿用同样的「条目范围」思路）：

  ```text
  MEMORY_DOC = "记忆/经验记忆.md"
  PROGRESS_DOC = "记忆/进度记忆.md"
  REQUIRED_MEMORY_CHAPTERS = ("使用说明", "目录索引", "主题路由表", "用户设定")   # 按二级标题前缀识别
  ENTRY_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2})：")     # 经验条目的行首
  def memory_chapters(text) -> list    # 主题章节（四个必备章之外）：[(标题, 标题行号), …]
  def memory_entries(text) -> list     # 主题章节里的条目：[(章节标题, 首行行号, 末行行号), …]
  Rule("M01", "经验条目格式", "error", "file", _m01)
  Rule("M02", "经验条目带判据", "warning", "file", _m02)
  Rule("M03", "章节 ↔ 目录索引同步", "error", "file", _m03)
  Rule("M04", "路由表可解析", "warning", "file", _m04)
  ```

  四条规则都只对 `记忆/经验记忆.md` 生效。条目的范围：从以 `ENTRY_RE` 开头的行起，到下一个条目或下一个二级及更高级标题的上一行为止。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
ENTRY = "- 2026-11-27：**结论**：背景；判据：x\n"


def memory_with_index(index_line):
    """在目录索引末尾（「用户设定」那一行之后）插入一行。"""
    text = kitpath.memory_md(("开发经验", ENTRY))
    anchor = "- [用户设定](#用户设定优先级最高冲突时以此为准)\n"
    return text.replace(anchor, anchor + index_line)


def route_md(extra_row):
    """带路由表的经验记忆；extra_row 是追加在路由表末尾的一行。"""
    return kitpath.memory_md(("开发经验", ENTRY), route=kitpath.DEFAULT_ROUTE + "\n" + extra_row)


class TestM01(RuleCase, unittest.TestCase):
    RULE = "M01"
    BAD = "- 没有日期的条目\n"
    CASES = [
        ("带日期的条目", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", ENTRY))}, []),
        ("缺日期", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", BAD))},
         [("M01", kitpath.line_of(kitpath.memory_md(("开发经验", BAD)), "没有日期"))]),
        ("缩进续行不算条目", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", ENTRY + "  - 续行\n"))}, []),
        ("必备章里的列表不管",
         {"记忆/经验记忆.md": kitpath.memory_md().replace(
             "## 用户设定（优先级最高，冲突时以此为准）\n",
             "## 用户设定（优先级最高，冲突时以此为准）\n- 用户设定条目\n")}, []),
    ]


class TestM02(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M02", "warning"
    NO_CRITERION = "- 2026-11-27：**结论**：只有结论的条目\n"      # 八个默认关键词一个都不出现
    CASES = [
        ("没有判据", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", NO_CRITERION))},
         [("M02", kitpath.line_of(kitpath.memory_md(("开发经验", NO_CRITERION)), "**结论**"))]),
        ("判据在续行里", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", NO_CRITERION + "  - 触发条件：y\n"))}, []),
        ("判据关键词可配", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", "- 2026-11-27：**c**：何时\n"))},
         [], {"memory_keywords": ["何时"]}),
    ]


class TestM03(RuleCase, unittest.TestCase):
    RULE = "M03"
    CHAPTER_LINE = kitpath.line_of(memory_with_index(""), "## 开发经验")
    CASES = [
        ("目录索引里有链接", {"记忆/经验记忆.md": memory_with_index("- [开发经验](#开发经验)\n")}, []),
        ("目录索引里没有", {"记忆/经验记忆.md": memory_with_index("")}, [("M03", CHAPTER_LINE)]),
        ("链接的锚点对不上", {"记忆/经验记忆.md": memory_with_index("- [开发经验](#开发)\n")}, [("M03", CHAPTER_LINE)]),
    ]


class TestM04(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M04", "warning"
    BAD_ROW = "| 不存在的场景 | 无关内容 | 别的 |\n"
    CASES = [
        ("每行都有能对上的单元格", {"记忆/经验记忆.md": route_md("| 改 lint 规则 | 使用说明 | 开发经验 |\n")}, []),
        ("有一行对不上", {"记忆/经验记忆.md": route_md(BAD_ROW)},
         [("M04", kitpath.line_of(route_md(BAD_ROW), "不存在的场景"))]),
        ("单元格里的章节名用顿号分隔也算", {"记忆/经验记忆.md": route_md("| x | 使用说明、开发经验 | y |\n")}, []),
    ]
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestM01`~`TestM04` 因为「规则号不认识」报错；原有 51 个用例不受影响

- [ ] **Step 3: 实现四条规则**

- **M01**：每个主题章节里顶格的 `- ` 行必须匹配 `ENTRY_RE`，不匹配就在那一行报 error。
- **M02**：每个条目的范围里（含缩进续行）没有任何一个 `config["memory_keywords"]` 里的词，就在条目首行报 warning。
- **M03**：每个主题章节，在「目录索引」一章的正文里（章节同样按二级标题前缀找）必须有一个纯锚点链接 `#<slugify(章节标题)>`；没有就在章节标题行报 error，说明里带章节名。
- **M04**：在「主题路由表」一章的正文里（章节按二级标题**前缀**识别，实际标题是「主题路由表（按场景跳转）」：先用 `headings()` 找到那个标题的完整文字，再用 `section_body` 取正文范围），逐行看以 `|` 开头的行，跳过表头（第一行）和分隔行（单元格都是 `-` 组成）。把每行拆成单元格（去掉首尾空白），每个单元格再按 `、` `，` `,` 拆成若干项。这一行只要有**某一项**是某个二级标题的前缀（相等也算）就算通过；一项都对不上就在这一行报 warning。
- **顺手归一**（改完重跑全部用例）：任务 4 的 S02 / S03 里写死的 `记忆/经验记忆.md`、`记忆/进度记忆.md` 和四个章节前缀，改成用本任务的 `MEMORY_DOC`、`PROGRESS_DOC`、`REQUIRED_MEMORY_CHAPTERS`——同一份取值只留一处。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 51 个 + 新 4 个，共 55 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 经验条目格式、带判据、章节与目录索引同步、路由表可解析（M01~M04）"
```

---

### Task 9: 进度记忆与体量规则 M05~M08

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Consumes：Task 8 的 `PROGRESS_DOC`、`MEMORY_DOC`；Task 4 的 `section_body`、`headings`
- Produces：

  ```text
  PROGRESS_ENTRY_RES = (re.compile(r"^-\s*(\d+)（(\d{4}-\d{2}-\d{2})）"),   # 统一写法
                        re.compile(r"^-\s*(\d+)\((\d{4}-\d{2}-\d{2})\)"),   # 半角括号也算统一写法
                        re.compile(r"^-\s*(\d+)：(\d{4}-\d{2}-\d{2})"))     # 旧写法（只给 warning）
  def progress_entries(text) -> list   # 「已执行」里的条目：[(编号, 是否旧写法, 首行行号, 末行行号), …]
  Rule("M05", "进度条目与编号", "error", "file", _m05)    # 编号重复 error；编号变大、旧写法 warning
  Rule("M06", "已执行条数", "warning", "project", _m06)   # 规格 5.6：单文件模式不跑
  Rule("M07", "单条进度体量", "warning", "file", _m07)
  Rule("M08", "经验记忆体量", "warning", "file", _m08)
  ```

  M05、M07 是单文件规则，只对 `记忆/进度记忆.md` 的「已执行」一章生效；M06 是 project 规则（规格 5.6 规定单文件模式不跑），全量模式下对 `记忆/进度记忆.md` 查一次，发现用四元组带它的绝对路径；M08 只对 `记忆/经验记忆.md` 生效。条目的范围：从匹配 `PROGRESS_ENTRY_RES` 的行起，到下一个条目或下一个二级及更高级标题的上一行为止。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
def done(*entries):
    """以给定条目为「已执行」正文的文档树。"""
    return {"记忆/进度记忆.md": kitpath.progress_md("".join(entries))}


def long_entry(lines):
    """一条 lines 行的进度条目（1 行标题 + lines − 1 行续行）。"""
    return "- 795（2026-11-27）**标题**\n" + "  续行\n" * (lines - 1)


ENTRY_LINE = kitpath.line_of(kitpath.progress_md(kitpath.entry(1)), "- 1（")   # 第一条的行号


class TestM05(unittest.TestCase):
    def findings(self, text):
        root = kitpath.make_project({"记忆/进度记忆.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root, only={"M05"})["findings"]

    def test_descending_numbers_are_clean(self):
        self.assertEqual(self.findings(kitpath.progress_md(kitpath.entry(795) + kitpath.entry(794))), [])

    def test_half_width_parentheses_count_as_new_format(self):
        self.assertEqual(self.findings(kitpath.progress_md("- 5 (2026-11-27)**标题**\n")), [])

    def test_duplicate_number_is_error(self):
        text = kitpath.progress_md(kitpath.entry(5) + kitpath.entry(5))
        found = self.findings(text)
        self.assertEqual(kitpath.hits(found), [("M05", kitpath.line_of(text, "- 5（", nth=2))])
        self.assertEqual(found[0]["level"], "error")

    def test_ascending_number_is_warning(self):
        text = kitpath.progress_md(kitpath.entry(1) + kitpath.entry(2))
        found = self.findings(text)
        self.assertEqual(kitpath.hits(found), [("M05", kitpath.line_of(text, "- 2（"))])
        self.assertEqual(found[0]["level"], "warning")

    def test_old_format_is_warning(self):
        text = kitpath.progress_md("-   168：2026-09-29 application.cpp 修复\n")
        found = self.findings(text)
        self.assertEqual(kitpath.hits(found), [("M05", kitpath.line_of(text, "-   168："))])
        self.assertEqual(found[0]["level"], "warning")


class TestM06(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M06", "warning"
    CASES = [
        ("正好 100 条", done(*[kitpath.entry(n) for n in range(100, 0, -1)]), []),
        ("101 条", done(*[kitpath.entry(n) for n in range(101, 0, -1)]), [("M06", None)]),
        ("上限可配", done(kitpath.entry(3), kitpath.entry(2), kitpath.entry(1)), [("M06", None)],
         {"limits": {"progress_entries": 2}}),
    ]


class TestM07(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M07", "warning"
    CASES = [
        ("60 行不报", done(long_entry(60)), []),
        ("61 行", done(long_entry(61)), [("M07", ENTRY_LINE)]),
    ]


SIX_CHAPTERS = [("章%d" % i, "x\n" * 380 + ENTRY) for i in range(6)]
LONG_CHAPTER = "x\n" * 401


class TestM08(RuleCase, unittest.TestCase):
    RULE, LEVEL = "M08", "warning"
    CASES = [
        ("体量正常", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", ENTRY))}, []),
        ("单章超过 400 行", {"记忆/经验记忆.md": kitpath.memory_md(("长章", LONG_CHAPTER))},
         [("M08", kitpath.line_of(kitpath.memory_md(("长章", LONG_CHAPTER)), "## 长章"))]),
        ("全文超过 2000 行", {"记忆/经验记忆.md": kitpath.memory_md(*SIX_CHAPTERS)}, [("M08", None)]),
        ("上限可配", {"记忆/经验记忆.md": kitpath.memory_md(("开发经验", "x\n" * 30))},
         [("M08", kitpath.line_of(kitpath.memory_md(("开发经验", "")), "## 开发经验"))],
         {"limits": {"memory_chapter_lines": 20}}),
    ]
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestM05`~`TestM08` 因为「规则号不认识」报错；原有 55 个用例不受影响

- [ ] **Step 3: 实现四条规则**

- **M05**：按 `progress_entries` 的顺序过一遍。编号与前面出现过的重复 → 在这一条的首行报 error；编号比上一条大 → 在这一条的首行报 warning；旧写法 → 在首行报 warning。
- **M06**（project 规则）：`ctx.md_files()` 里有 `记忆/进度记忆.md` 时，条目数超过 `limits.progress_entries`（默认 100）→ 一条 warning，没有行号（四元组）。
- **M07**：行号按 `text.splitlines()` 的结果计（文件末尾因换行产生的空串不算一行）。某一条的行数（末行 − 首行 + 1）超过 `limits.progress_entry_lines`（默认 60）→ 在首行报 warning，说明里写「细节下沉到检查文档 / 任务文档」。
- **M08**：全文行数超过 `limits.memory_total_lines`（默认 2000）→ 一条 warning，没有行号；某个二级章节的正文行数超过 `limits.memory_chapter_lines`（默认 400）→ 在该章节标题行报 warning。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 55 个 + 新 8 个，共 63 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 进度条目与编号、条数、单条体量、经验记忆体量（M05~M08）"
```

---

### Task 10: 草稿本规则 M09 与检查文档规则 C01、C02

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Produces：

  ```text
  def git_output(project_root, *args) -> tuple    # (退出码, 标准输出文本)；命令统一是 git -C <项目根> --no-optional-locks …
  Rule("M09", "草稿本不入库", "error", "project", _m09)   # 被 git 跟踪 error；存在但没被忽略 warning
  CHECK_DOC_GLOB = "代码检查/src/**"
  CHECK_ID_RE = re.compile(r"^[A-Z]\d+$")                   # 问题编号：一个大写字母加数字，如 N13、A7；STM32、GPIO2 这类不算
  def check_issue_ids(text) -> list    # 检查文档里的问题编号：[(编号, 行号), …]，来自三级标题「### <编号> …」
  Rule("C01", "检查文档编号唯一", "error", "file", _c01)
  Rule("C02", "决策项引用有效", "warning", "file", _c02)
  ```

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
class TestM09(unittest.TestCase):
    def project(self, git=False):
        root = kitpath.make_project({"记忆/草稿本.md": "临时\n"}, git=git)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_not_a_git_repo_is_skipped(self):
        self.assertEqual(doc_lint.lint_project(self.project(), only={"M09"})["findings"], [])

    def test_tracked_draft_is_error(self):
        root = self.project(git=True)
        kitpath.git("add", "-A", cwd=root)
        kitpath.git("commit", "-qm", "init", cwd=root)
        found = doc_lint.lint_project(root, only={"M09"})["findings"]
        self.assertEqual(kitpath.hits(found), [("M09", None)])
        self.assertEqual(found[0]["level"], "error")

    def test_untracked_and_not_ignored_is_warning(self):
        found = doc_lint.lint_project(self.project(git=True), only={"M09"})["findings"]
        self.assertEqual([(f["rule"], f["level"]) for f in found], [("M09", "warning")])

    def test_ignored_draft_is_clean(self):
        root = self.project(git=True)
        with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("docs/开发文档/记忆/草稿本.md\n")
        self.assertEqual(doc_lint.lint_project(root, only={"M09"})["findings"], [])


CHECK_DOC = """# application.cpp 代码检查

## 决策项汇总

| 问题编号 | 问题 | 用户决定 |
| --- | --- | --- |
| N1 | 是否修 | 待定 |
| STM32 | 中断里的行为另议 |  |
- N9：是否处理未用参数

### N1 缺少判空（中）【待决策】

### N2 未用参数（低）【已修复（2026-11-30）】
"""


class TestC01(unittest.TestCase):
    def findings(self, text):
        root = kitpath.make_project({"代码检查/src/x.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root, only={"C01"})["findings"]

    def test_duplicate_number_is_error(self):
        text = CHECK_DOC + "\n### N1 重复编号（低）【待决策】\n"
        found = self.findings(text)
        self.assertEqual(kitpath.hits(found), [("C01", kitpath.line_of(text, "重复编号"))])
        self.assertEqual(found[0]["level"], "error")

    def test_distinct_numbers_are_clean(self):
        self.assertEqual(self.findings(CHECK_DOC), [])


class TestC02(unittest.TestCase):
    def findings(self, text):
        root = kitpath.make_project({"代码检查/src/x.md": text})
        self.addCleanup(shutil.rmtree, root, True)
        return doc_lint.lint_project(root, only={"C02"})["findings"]

    def test_reference_to_missing_number_is_warning(self):
        text = CHECK_DOC.replace("| STM32 | 中断里的行为另议 |  |", "| N3 | 另一件事 | 待定 |")
        found = self.findings(text)
        self.assertEqual(kitpath.hits(found),
                         [("C02", kitpath.line_of(text, "| N3 |")), ("C02", kitpath.line_of(text, "- N9："))])
        self.assertEqual({f["level"] for f in found}, {"warning"})

    def test_existing_number_and_plain_words_are_clean(self):
        text = CHECK_DOC.replace("- N9：是否处理未用参数", "- N2：是否处理未用参数")
        self.assertEqual(self.findings(text), [])

    def test_mentions_outside_leading_positions_are_ignored(self):
        text = CHECK_DOC.replace("### N1 缺少判空（中）【待决策】",
                                 "### N1 缺少判空（中）【待决策】\n\n关联 N9 与 STM32。")
        self.assertEqual(kitpath.hits(self.findings(text)), [("C02", kitpath.line_of(text, "- N9："))])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestM09`、`TestC01`、`TestC02` 因为「规则号不认识」报错；原有 63 个用例不受影响

- [ ] **Step 3: 实现三条规则**

- **M09**（全量模式）：对象是 `<文档根>/记忆/草稿本.md`。项目不在 git 仓库里（`git rev-parse --is-inside-work-tree` 失败）、或这个文件不存在 → 不报。`git ls-files --error-unmatch <文件>` 成功（被跟踪）→ error；否则 `git check-ignore -q <文件>` 失败（没被忽略）→ warning。
- **C01**：对 `ctx.rel_docs(path)` 命中 `CHECK_DOC_GLOB` 的文档，`check_issue_ids` 取三级标题里 `### ` 后面的第一个词；只有它匹配 `CHECK_ID_RE` 才算编号。同一个编号第二次及以后出现 → 在那一行报 error。
- **C02**：在标题以「决策项汇总」开头的二级章节正文里，只看两种位置——表格行（以 `|` 开头，跳过表头与分隔行）的**第一列**（整个单元格，去掉首尾空白）、`- ` 列表项的**第一个词**（按空白与 `：` `:` 切开）。这两处出现、且 `CHECK_ID_RE` 完全匹配的编号，如果不在本文档的 `check_issue_ids` 里 → 在那一行报 warning。别的位置出现的词（比如正文里提到 `STM32`）不看。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 63 个 + 新 9 个，共 72 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(lint): 草稿本不入库、检查文档编号唯一、决策项引用有效（M09、C01、C02）"
```

---

### Task 11: 命令行其余选项、性能与配置初始化

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Create: `tools/doc_kit/config.json`、`tools/doc_kit/doc_symbols.json`
- Test: `tests/test_lint.py`（追加）

**Interfaces:**
- Produces：
  - 命令行新增 `--file PATH …`（可给多个）、`--staged`、子命令 `init-config [--root DIR] [--config FILE]`。完整用法即设计 5.6 的两行。
  - `def staged_docs(project_root) -> list | None`：已暂存文档的绝对路径；项目不在 git 仓库里返回 `None`。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_lint.py` 末尾）

```python
class TestCli(unittest.TestCase):
    def setUp(self):
        self.root = kitpath.make_project({"index.md": "[a](b.md)\n[c](缺失.md)\n", "b.md": "# b\n"}, git=True)

    def tearDown(self):
        shutil.rmtree(self.root, True)

    def test_file_option_checks_only_given_files(self):
        code, out, _ = run_cli(["--root", self.root, "--file", kitpath.doc_path(self.root, "b.md")])
        self.assertEqual((code, "L01" in out), (0, False))
        code, out, _ = run_cli(["--root", self.root, "--file", kitpath.doc_path(self.root, "index.md")])
        self.assertEqual((code, out.count("[L01 error]")), (1, 1))

    def test_staged_option_checks_only_staged_docs(self):
        kitpath.git("add", "docs/开发文档/b.md", cwd=self.root)
        code, out, _ = run_cli(["--root", self.root, "--staged"])
        self.assertEqual((code, "L01" in out), (0, False))
        kitpath.git("add", "docs/开发文档/index.md", cwd=self.root)
        code, out, _ = run_cli(["--root", self.root, "--staged"])
        self.assertEqual((code, "L01" in out), (1, True))

    def test_staged_outside_git_is_usage_error(self):
        root = kitpath.make_project({"index.md": "# x\n"})
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(run_cli(["--root", root, "--staged"])[0], 2)

    def test_init_config_writes_defaults_once(self):
        root = kitpath.make_project({"index.md": "# x\n"})
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(run_cli(["init-config", "--root", root])[0], 0)
        path = os.path.join(root, "tools", "doc_kit", "config.json")
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["limits"]["index_line_chars"], 200)
        self.assertEqual(run_cli(["init-config", "--root", root])[0], 2)        # 已存在：不覆盖

    def test_windows_style_path_is_normalized(self):
        backslashed = kitpath.doc_path(self.root, "index.md").replace(os.sep, "\\")
        self.assertEqual(kitpath.hits(doc_lint.lint_files(self.root, [backslashed])), [("L01", 2)])

    def test_non_md_file_is_skipped(self):
        res = doc_lint.lint_files(self.root, [os.path.join(self.root, ".git", "config")])
        self.assertEqual(res["findings"], [])

    def test_kit_config_matches_defaults(self):
        self.assertEqual(doc_common.load_config(kitpath.KIT_ROOT), doc_common.default_config())


class TestPerformance(unittest.TestCase):
    ROOT = os.environ.get("DOC_KIT_PERF_ROOT")     # 指向 IOTEG_HPM 根目录时才跑，见 Step 5

    def test_full_run_under_5s_and_single_file_under_1s(self):
        if not self.ROOT:
            self.skipTest("没有设置 DOC_KIT_PERF_ROOT")
        import time
        start = time.time()
        res = doc_lint.lint_project(self.ROOT)
        elapsed = time.time() - start
        self.assertGreater(len(res["findings"]), 0)
        self.assertLess(elapsed, 5.0)
        target = os.path.join(self.ROOT, "docs", "开发文档", "记忆", "进度记忆.md")
        start = time.time()
        doc_lint.lint_files(self.ROOT, [target])
        self.assertLess(time.time() - start, 1.0)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL。`test_file_option_checks_only_given_files`、`test_staged_option_checks_only_staged_docs`、`test_init_config_writes_defaults_once` 失败（功能还没有）；原有 72 个用例不受影响

- [ ] **Step 3: 实现**

- **`--file`**：给几个路径就按单文件模式检查这几个（内部调 `lint_files`）。`--file` 与 `--staged` 同时给 → 用法错误（返回 2）。
- **`--staged`**：`git -C <项目根> --no-optional-locks diff --cached --name-only -z` 取路径，换成绝对路径后只留文档根下的 `.md`，按单文件模式检查。项目不在 git 仓库里 → stderr 写「当前项目不在 git 仓库里，不能用 --staged」，返回 2。
- **`init-config`**：把 `doc_common.default_config()` 写到 `<项目根>/tools/doc_kit/config.json`（或 `--config` 指定的路径），父目录不存在就建。文件已存在 → stderr 说明、返回 2、**不覆盖**。这是除 `--write-baseline` 之外第二个显式的写文件入口。
- **套件自己的配置**（在 `$KIT` 下执行，生成的两个文件要提交）：

  ```bash
  python3 tools/doc_kit/doc_lint.py init-config --root .
  printf '{\n  "rules": []\n}\n' > tools/doc_kit/doc_symbols.json
  python3 tools/doc_kit/doc_lint.py --root . ; echo "exit=$?"
  ```

  最后一条是对套件自己的文档跑一遍 lint。此时文档根下只有两个记忆文件，预期有 error（S01 报骨架文件缺失，这些要到计划 3 才有），退出码是 1——这一条只是确认脚本能跑，不要求通过。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 72 个 + 新 7 个通过、新 1 个跳过，共 80 个用例；跳过的是 `TestPerformance`）

- [ ] **Step 5: 带上真实数据跑性能测试**

Run: `DOC_KIT_PERF_ROOT=/home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM python3 -m unittest tests.test_lint.TestPerformance -v`
Expected: PASS（不是 skip）。全量 5 秒内，单文件 1 秒内。这一步只读，不会在 IOTEG_HPM 里产生任何文件

- [ ] **Step 6: 提交**

```bash
git add tools/doc_kit/doc_lint.py tools/doc_kit/config.json tools/doc_kit/doc_symbols.json tests/test_lint.py
git commit -m "feat(lint): --file、--staged、init-config；套件自己的默认配置与空规则表"
```

---

### Task 12: `doc_symbols.py` 的基础类型

**Files:**
- Create: `tools/doc_kit/doc_symbols.py`
- Test: `tests/test_symbols.py`（新建）

**Interfaces:**
- Consumes：`doc_common.load_config / docs_root`（取文档根，用来解析规则里的 `doc`）；`doc_common.read_text`
- Produces（任务 13 继续往里加类型）：

  ```text
  class RuleError(Exception): ...        # 规则文件本身有问题
  Result = dict   # {"doc", "name", "type", "file", "status", "location", "message"}
  #   status ∈ "PASS" / "FAIL" / "SKIP"
  #   location：PASS 时是 "文件:行号"（file 类型是文件路径本身）；FAIL 与 SKIP 时是空串
  #   message：中文说明；源文件不存在时含「文件已移动？」
  def load_rules(path: str) -> list      # 规则表里的 rules 数组；校验，问题抛 RuleError
  def read_source(project_root, rel) -> str | None     # 源文件内容；按 UTF-8 → GBK → Latin-1 依次尝试
  def check(project_root, rules, cache=None) -> list   # [Result, …]，顺序与规则表一致；rules 是 load_rules 的输出（规则组的列表）；cache 是 {文件路径: 内容}
  def format_report(results, quiet=False) -> str
  def main(argv=None) -> int             # --root DIR --rules FILE --json-out FILE --quiet
  ```

  命令行退出码：全部 PASS / SKIP → 0；有 FAIL，或规则文件有问题（`RuleError`，原因写到 stderr）→ 1；用法错误 → 2。规则表为空 → 打印一句「规则表为空，没有要检查的符号」并返回 0。**只有给了 `--json-out` 才写文件**，内容是 `{"summary": {"total", "passed", "failed", "skipped"}, "results": [Result, …]}`。

- [ ] **Step 1: 写失败测试**（新建 `tests/test_symbols.py`）

文件开头的固定几行之后：

```python
import json
import shutil
import tempfile
import unittest

import doc_symbols  # noqa: E402

HEADER = """typedef struct {
    int id;
    char name[16];
    void (*cb)(int);
} Dev_t;

struct Cfg { int len; };

class Outer {
public:
    class Inner {};
    int value;
};

extern int app_platform;
int counter = 0;

#  define MAX_DEV 8
#  define MAX_DEV_X 9
enum State { S0 };

void dev_init(void);
int  add (int a, int b);

#define APP_VERSION "1.0"
"""


def project(rules):
    """搭一个含 a.h（内容是 HEADER）与规则表的临时项目，返回项目根。"""
    root = tempfile.mkdtemp(prefix="dockit-")
    with open(os.path.join(root, "a.h"), "w", encoding="utf-8") as fh:
        fh.write(HEADER)
    with open(os.path.join(root, "doc_symbols.json"), "w", encoding="utf-8") as fh:
        json.dump({"rules": [{"doc": "详细设计/a/README.md", "symbols": rules}]}, fh, ensure_ascii=False)
    return root


def sym(name, type_, file="a.h", **extra):
    """一条符号规则。"""
    return dict({"name": name, "type": type_, "file": file}, **extra)


def check(rules):
    """对临时项目跑一次检查，返回 [(符号, 状态, 位置), …]。"""
    root = project(rules)
    try:
        return [(r["name"], r["status"], r["location"])
                for r in doc_symbols.check(root, [{"doc": "详细设计/a/README.md", "symbols": rules}])]
    finally:
        shutil.rmtree(root, True)


class TestSimpleTypes(unittest.TestCase):
    def test_cases(self):
        cases = [
            (sym("a.h", "file"), ("a.h", "PASS", "a.h")),
            (sym("Dev_t", "struct"), ("Dev_t", "PASS", "a.h:5")),
            (sym("Cfg", "struct"), ("Cfg", "PASS", "a.h:7")),
            (sym("Outer", "class"), ("Outer", "PASS", "a.h:9")),
            (sym("Outer::Inner", "class"), ("Outer::Inner", "PASS", "a.h:11")),
            (sym("Outer::Missing", "class"), ("Outer::Missing", "FAIL", "")),
            (sym("MAX_DEV", "macro"), ("MAX_DEV", "PASS", "a.h:18")),
            (sym("MAX_DEV_X", "macro"), ("MAX_DEV_X", "PASS", "a.h:19")),
            (sym("MAX", "macro"), ("MAX", "FAIL", "")),           # MAX_DEV 里的 MAX 不算
            (sym("State", "enum"), ("State", "PASS", "a.h:20")),
            (sym("S0", "enum"), ("S0", "FAIL", "")),
            (sym("dev_init", "function"), ("dev_init", "PASS", "a.h:22")),
            (sym("add", "function"), ("add", "PASS", "a.h:23")),
            (sym("APP_VERSION", "regex", pattern=r'"\d+\.\d+"'), ("APP_VERSION", "PASS", "a.h:25")),
            (sym("APP_VERSION", "regex", pattern="zzz"), ("APP_VERSION", "FAIL", "")),
            (sym("示例", "example"), ("示例", "SKIP", "")),
        ]
        for rule, want in cases:
            with self.subTest("%s / %s" % (rule["type"], rule["name"])):
                self.assertEqual(check([rule]), [want])

    def test_regex_metacharacters_are_matched_literally(self):
        root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, root, True)
        with open(os.path.join(root, "a.cpp"), "w", encoding="utf-8") as fh:
            fh.write("bool operator==(const T& o) const;\nstruct A+B { } a_b;\n")
        rules = [sym("operator==", "function", file="a.cpp"), sym("A+B", "struct", file="a.cpp")]
        self.assertEqual([(r["name"], r["status"])
                          for r in doc_symbols.check(root, [{"doc": "d.md", "symbols": rules}])],
                         [("operator==", "PASS"), ("A+B", "PASS")])
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: `tests/test_symbols.py` 导入失败，`ModuleNotFoundError: No module named 'doc_symbols'`；原有 80 个用例不受影响

- [ ] **Step 3: 写 `tools/doc_kit/doc_symbols.py`**

匹配逻辑照搬 `IOTEG_HPM/tools/doc_symbol_checker.py` 的 `check_class_exists`、`check_struct_exists`、`check_function_exists`（**只读那个文件，不要运行它**），差别有三点：名字拼进正则之前先 `re.escape`；源文件按 `read_source` 的编码顺序读；`Outer::Inner` 通过时报内层类所在的行号。其余按设计 5.7 的表：

| 类型 | 判定「存在」的条件 |
| --- | --- |
| `file` | `file` 指向的路径存在 |
| `class` | `\bclass\s+Name\b`；`Outer::Inner` 要求两个都出现 |
| `struct` | `}\s*Name\s*;`（typedef 形式）或 `\bstruct\s+Name\s*\{` |
| `function` | `\bName\s*\(` |
| `macro` | `#\s*define\s+Name\b` |
| `enum` | `\benum\s+Name\b` |
| `regex` | 用规则里的 `pattern` 搜索 |
| `example` | 不检查，计 SKIP |

这一版 `load_rules` 先只做最基本的结构校验（顶层是对象、`rules` 是列表、每组有 `doc` 与 `symbols`），完整的校验在任务 13 补。报告格式（`format_report`）：按 `doc` 分组；每条结果一行 `[PASS] [class     ] APP_Collect` 这种形状，下一行以 `->` 开头写位置或原因；最后一行 `汇总：N PASS / M FAIL / K SKIP`。`quiet=True` 时只有最后的汇总行。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 80 个 + 新 2 个，共 82 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_symbols.py tests/test_symbols.py
git commit -m "feat(symbols): 符号存在性检查的基础类型、报告与命令行"
```

---

### Task 13: `doc_symbols.py` 的字段类类型、规则校验与健壮性

**Files:**
- Modify: `tools/doc_kit/doc_symbols.py`
- Test: `tests/test_symbols.py`（追加）

**Interfaces:**
- Consumes：Task 12 的 `sym`、`check`、`HEADER`（测试辅助）、`RuleError`、`Result`、`main`
- Produces：
  - `load_rules` 的完整校验。出错时抛 `RuleError`，消息格式固定，N 都从 1 数：规则组有问题是「规则表第 N 组：<问题>」，符号有问题是「规则表第 N 个符号（<name>）：<问题>」（N 是把所有组的符号按顺序摊开后的序号）。问题包括：缺 `doc`、缺 `name` / `type` / `file`、类型不认识、`regex` 缺 `pattern`、`field` / `field_func` 的 `name` 里没有 `.`、文件读不出来或不是 JSON、顶层结构不对。
  - `main`：`--rules` 不给时用 `<项目根>/tools/doc_kit/doc_symbols.json`；这个默认文件不存在 → 打印「没有规则表」并返回 0；显式给的 `--rules` 文件不存在 → 返回 1。

- [ ] **Step 1: 写失败测试**（追加到 `tests/test_symbols.py` 末尾；文件顶部的导入里补上 `import contextlib`、`import io`）

```python
class TestFieldLikeTypes(unittest.TestCase):
    def test_cases(self):
        cases = [
            (sym("Dev_t.id", "field"), ("Dev_t.id", "PASS", "a.h:2")),
            (sym("Dev_t.name", "field"), ("Dev_t.name", "PASS", "a.h:3")),
            (sym("Dev_t.cb", "field"), ("Dev_t.cb", "FAIL", "")),          # 函数指针字段不算普通字段
            (sym("Dev_t.cb", "field_func"), ("Dev_t.cb", "PASS", "a.h:4")),
            (sym("Dev_t.id", "field_func"), ("Dev_t.id", "FAIL", "")),
            (sym("Cfg.len", "field"), ("Cfg.len", "PASS", "a.h:7")),
            (sym("Outer.value", "field"), ("Outer.value", "PASS", "a.h:12")),
            (sym("Dev_t.len", "field"), ("Dev_t.len", "FAIL", "")),        # len 在 Cfg 里，不在 Dev_t 里
            (sym("app_platform", "variable"), ("app_platform", "PASS", "a.h:15")),
            (sym("counter", "variable"), ("counter", "PASS", "a.h:16")),
            (sym("missing_var", "variable"), ("missing_var", "FAIL", "")),
        ]
        for rule, want in cases:
            with self.subTest("%s / %s" % (rule["type"], rule["name"])):
                self.assertEqual(check([rule]), [want])


class TestErrorsAndRobustness(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.rules_path = os.path.join(self.root, "doc_symbols.json")

    def write_rules(self, data):
        with open(self.rules_path, "w", encoding="utf-8") as fh:
            if isinstance(data, str):
                fh.write(data)
            else:
                json.dump(data, fh, ensure_ascii=False)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = doc_symbols.main(["--root", self.root, *args])
        return code, out.getvalue(), err.getvalue()

    def test_rule_errors_name_the_index(self):
        def group(symbols):
            return {"rules": [{"doc": "d.md", "symbols": symbols}]}

        cases = [
            (group([sym("x", "file"), sym("y", "wat")]), "第 2 个符号"),      # 类型不认识
            (group([sym("Dev", "field")]), "第 1 个符号"),                    # 字段名里没有 .
            (group([sym("x", "regex")]), "第 1 个符号"),                      # regex 缺 pattern
            (group([{"name": "x", "type": "file"}]), "第 1 个符号"),          # 缺 file
            ({"rules": [{"symbols": [sym("x", "file")]}]}, "第 1 组"),         # 缺 doc
            ("{oops", "doc_symbols.json"),                                    # 不是 JSON
        ]
        for data, needle in cases:
            with self.subTest(needle):
                self.write_rules(data)
                with self.assertRaises(doc_symbols.RuleError) as cm:
                    doc_symbols.load_rules(self.rules_path)
                self.assertIn(needle, str(cm.exception))
                code, _, err = self.run_cli("--rules", self.rules_path)
                self.assertEqual((code, needle in err), (1, True))

    def test_missing_source_file_fails_all_its_symbols(self):
        rules = [sym("x", "class", file="moved.h"), sym("e", "example", file="moved.h")]
        found = doc_symbols.check(self.root, [{"doc": "d.md", "symbols": rules}])
        self.assertEqual([(r["name"], r["status"]) for r in found], [("x", "FAIL"), ("e", "SKIP")])
        self.assertIn("文件已移动", found[0]["message"])

    def test_gbk_source_is_readable(self):
        with open(os.path.join(self.root, "a.c"), "w", encoding="gbk") as fh:
            fh.write("int 温度 = 0;\n")
        found = doc_symbols.check(self.root, [{"doc": "d.md", "symbols": [sym("温度", "variable", file="a.c")]}])
        self.assertEqual([(r["name"], r["status"]) for r in found], [("温度", "PASS")])

    def test_cli_exit_codes_and_json_out(self):
        self.assertEqual(self.run_cli()[0], 0)                               # 默认规则表不存在：按空表处理
        self.write_rules({"rules": []})
        code, out, _ = self.run_cli("--rules", self.rules_path)
        self.assertEqual((code, "规则表为空" in out), (0, True))
        with open(os.path.join(self.root, "a.h"), "w", encoding="utf-8") as fh:
            fh.write(HEADER)
        self.write_rules({"rules": [{"doc": "d.md", "symbols": [sym("Dev_t", "struct"), sym("e", "example")]}]})
        out_path = os.path.join(self.root, "报告.json")
        code, out, _ = self.run_cli("--rules", self.rules_path, "--json-out", out_path, "--quiet")
        self.assertEqual((code, "汇总：1 PASS / 0 FAIL / 1 SKIP" in out), (0, True))
        self.assertEqual(len(out.strip().splitlines()), 1)                   # --quiet：只有汇总行
        with open(out_path, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual((sorted(data), data["summary"]),
                         (["results", "summary"], {"total": 2, "passed": 1, "failed": 0, "skipped": 1}))
        self.write_rules({"rules": [{"doc": "d.md", "symbols": [sym("Missing", "class")]}]})
        self.assertEqual(self.run_cli("--rules", self.rules_path)[0], 1)

    def test_cli_writes_nothing_without_json_out(self):
        self.write_rules({"rules": [{"doc": "d.md", "symbols": [sym("Missing", "class")]}]})
        before = sorted(os.listdir(self.root))
        self.run_cli("--rules", self.rules_path)
        self.assertEqual(sorted(os.listdir(self.root)), before)
```

- [ ] **Step 2: 跑测试，确认失败**

Run: `python3 -m unittest discover -s tests`
Expected: FAIL / ERROR。`TestFieldLikeTypes` 的子用例与 `TestErrorsAndRobustness` 的各用例失败（字段类类型还没实现、校验还是半截）；原有 82 个用例不受影响

- [ ] **Step 3: 实现剩余的类型与完整校验**

- **`field`、`field_func`、`variable`**：照搬原脚本的 `check_field_exists`、`check_variable_exists`（只读参考，不要运行原脚本）。原脚本 `check_field_exists(…, is_func_ptr)` 的两个分支就是这两种类型：向上找结构体时从字段所在行开始（含这一行），向下确认时也从字段所在行开始。按设计 5.7 的表：

  | 类型 | 判定「存在」的条件 |
  | --- | --- |
  | `field` | `Struct.field`：逐行只找普通字段形 `\bname\s*[;\[]`（函数指针形不算普通字段）；从字段所在行向上 ≤150 行确认所属的 `typedef struct` / `class Name` / `struct Name {`；typedef 形式再从字段所在行**向下** ≤200 行确认 `}\s*Struct\s*;`（在字段上方就闭合的不算，所以别的结构体里的同名字段不会误判） |
  | `field_func` | 同 `field`，但逐行只找函数指针形 `\(\s*\*\s*name\s*\)` |
  | `variable` | `\bextern\s+…Name\b` 或 `\bName\s*[;=]` |

- **源文件不存在**：这个文件下的全部符号 FAIL，说明里含「文件已移动？」；`example` 类型仍然是 SKIP。
- **内容缓存**：同一个源文件只读一次（`cache` 参数就是为此准备的）。
- **`load_rules` 的完整校验**：按 Interfaces 里的消息格式。

- [ ] **Step 4: 跑测试，确认通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（原 82 个 + 新 6 个，共 88 个用例）

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_symbols.py tests/test_symbols.py
git commit -m "feat(symbols): 字段、函数指针字段、变量；规则表完整校验；源文件缺失与编码回退"
```

---

### Task 14: 对 IOTEG_HPM 只读验证（V7）与反向验证（V9）

**Files:**
- Modify: `docs/开发文档/记忆/进度记忆.md`（记一条）

这一步只读 IOTEG_HPM，不改它的任何文件，也不在它里面留下任何文件。下文 `$SRC` 是它的根目录。

- [ ] **Step 1: 全部测试通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（127 个用例，1 个跳过——`TestPerformance`，不带环境变量时跳过）

- [ ] **Step 2: 性能测试带上真实数据**

Run: `DOC_KIT_PERF_ROOT=/home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM python3 -m unittest tests.test_lint.TestPerformance -v`
Expected: PASS（不是 skip）

- [ ] **Step 3: V7——对 IOTEG_HPM 只读运行**

```bash
SRC=/home/wangwenrong/work/wangwrtest/IOTEG/IOTEG_HPM
git -C "$SRC" --no-optional-locks status --porcelain > /tmp/dockit-status-before.txt
( time python3 tools/doc_kit/doc_lint.py --root "$SRC" --ignore-baseline > /tmp/dockit-lint.txt ) 2> /tmp/dockit-time.txt
echo "exit=$?"
git -C "$SRC" --no-optional-locks status --porcelain > /tmp/dockit-status-after.txt
diff /tmp/dockit-status-before.txt /tmp/dockit-status-after.txt && echo "status 一致"
tail -1 /tmp/dockit-lint.txt
grep -m1 'index.md: .*I02' /tmp/dockit-lint.txt
grep -m1 'M08' /tmp/dockit-lint.txt
grep -m1 'M05 warning' /tmp/dockit-lint.txt
grep -c '资料/lvgl' /tmp/dockit-lint.txt
cat /tmp/dockit-time.txt
ls "$SRC/tools/doc_kit" 2>&1
```

Expected:
- `exit=1`（有 error）；`real` 不到 5 秒，正常应当在 1 秒上下。
- `status 一致`：运行前后 `git status --porcelain` 的输出完全相同。
- 输出里有 `docs/开发文档/index.md` 的 I02、`记忆/经验记忆.md` 的 M08、旧格式条目的 `M05 warning`。
- `grep -c '资料/lvgl'` 输出 0：被排除的 1.5 万个文件一个都没进报告。
- 最后一条是 `No such file or directory`：IOTEG_HPM 里没有落下 `tools/doc_kit/`。

把实际的耗时、汇总行、各类发现的数量记进草稿，Step 7 写进进度记忆。再按规则号把 error 分一下类，逐类看几条，确认都是文档里真实存在的存量问题而不是误报；发现误报就回到对应规则补一个「不该报」的用例并修掉，然后重跑本步。

- [ ] **Step 4: 在临时副本上验证基线**（不要对 IOTEG_HPM 本身做）

```bash
T=$(mktemp -d) && mkdir -p "$T/tools/doc_kit" && cp -r "$SRC/docs" "$T/docs" \
  && python3 tools/doc_kit/doc_lint.py --root "$T" --write-baseline | tail -1 \
  && python3 tools/doc_kit/doc_lint.py --root "$T" | tail -1 \
  && rm -rf "$T"
```

Expected: 第一条打出基线文件的路径；第二条的汇总是 `0 error`，发现全部被基线抑制。副本里含 1.5 万个 vendored 文件，拷贝要十几秒

- [ ] **Step 5: V9——反向验证**（三条规则各做一次，每次做完改回来并重跑）

1. 让 L01 永远通过（在 `_l01` 的第一行直接 `return`）→ `python3 -m unittest tests.test_lint.TestL01` 转红（「目标缺失」「带锚点仍然查文件」「排除目录里的目标缺失照报」三个子用例失败）。
2. 让 M05 不再报重复编号 → `python3 -m unittest tests.test_lint.TestM05` 转红（`test_duplicate_number_is_error` 失败）。
3. 让 `fnmatch_path` 对 `资料/**` 恒返回 `False` → `python3 -m unittest tests.test_common` 转红（`TestFnmatchPath`、`TestPaths` 失败）。

- [ ] **Step 6: 跑全部测试，确认恢复通过**

Run: `python3 -m unittest discover -s tests`
Expected: PASS（127 个用例，1 个跳过）

- [ ] **Step 7: 记进度并提交**

在 `docs/开发文档/记忆/进度记忆.md` 的「已执行」顶部记一条「计划 1 完成」，写上 V7 的实测耗时与发现数量、V9 做了哪三条；把「正在执行」改成「计划 2（钩子）任务 1」。

```bash
git add -A
git commit -m "chore: 计划 1 完成，记录只读验证与反向验证的结果"
```
