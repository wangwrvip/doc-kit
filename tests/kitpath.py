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
