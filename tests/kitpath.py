"""测试公共设施：把套件目录加进 import 路径，并提供搭建临时项目的工具。

每个测试文件开头这样引入，两种运行方式都能用（在套件根执行
`python3 -m unittest discover -s tests` 或 `python3 -m unittest tests.test_lint`）：

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import kitpath
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 套件根
for _p in (os.path.join(KIT_ROOT, "tools", "doc_kit"), KIT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import doc_common  # noqa: E402

DOCS = "docs/开发文档"  # 默认文档根（相对项目根）


def make_project(files=None, config=None, git=False):
    """搭一个临时项目并返回项目根；调用方负责 self.addCleanup(shutil.rmtree, root, True)。

    files：{相对文档根的路径: 文件内容}，None 表示不建文档
    config：写进 tools/doc_kit/config.json 的字典；None 表示不写（脚本用默认值）
    git：True 时先 git init

    文档根与语言以 config 为准：config["docs_root"] 缺省为中文文档根，config 里的
    language 决定骨架清单（中文 24 条中文路径 / 英文 24 条英文路径）。骨架里的
    空目录（`SKELETON_FILES` 中以 `.gitkeep` 占位的六处）也要建出来：安装器会写
    这些占位文件，装好的项目里它们真实存在；只写 `.md` 的话，指向空目录的骨架
    文档（如 `index.md` 的「资料/」）会被 L01 误判为死链。
    """
    has_config = config is not None   # 传了 {} 也要写 config.json：钩子靠它定位项目根
    config = config or {}
    # 非法语言留给 load_config 报 ConfigError；建骨架时先按默认语言处理，
    # 免得夹具在待测函数之前就先炸掉。
    language = config.get("language")
    if language not in doc_common.LANGUAGES:
        language = doc_common.DEFAULT_LANGUAGE
    # 没传 docs_root 时按语言剖面回落：英文是 docs，中文是 docs/开发文档。
    # 先解析 language 再定文档根，否则英文骨架会被建到中文文档根下。
    docs_root = config.get("docs_root") or doc_common.profile(language)["docs_root"]
    root = tempfile.mkdtemp(prefix="dockit-")
    if git:
        subprocess.run(["git", "init", "-q", root], check=True)
    for rel, text in (files or {}).items():
        path = doc_path(root, rel, docs_root)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    for rel in doc_common.skeleton_files(language):
        if rel.endswith(".gitkeep"):
            os.makedirs(os.path.dirname(doc_path(root, rel, docs_root)), exist_ok=True)
    if has_config:
        write_config(root, config)
    return root


def write_config(root, config):
    """把配置字典写成项目的 tools/doc_kit/config.json，返回路径。"""
    os.makedirs(os.path.join(root, "tools", "doc_kit"), exist_ok=True)
    path = os.path.join(root, "tools", "doc_kit", "config.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False, indent=2)
    return path


def doc_path(root, rel, docs_root=DOCS):
    """项目里某个文档的绝对路径（rel 相对文档根，用 / 分隔）。

    docs_root 是该项目的文档根（相对项目根，用 / 分隔）；默认中文文档根，
    英文项目传配置里的 `"docs"`。老调用方只给两个参数时行为不变。
    """
    return os.path.join(root, *(docs_root or DOCS).split("/"), *rel.split("/"))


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
    """在 cwd 下跑一条 git 命令（带临时用户名和邮箱），返回 (退出码, 标准输出)。

    另加 `-c commit.gpgsign=false`、`-c core.hooksPath=`：开发者全局或仓库本地的
    签名 / 钩子配置不能漏进测试，导致提交失败或改动被钩子拦截。
    """
    proc = subprocess.run(
        ["git", "-C", cwd, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", *args],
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


FAKE_SKILL = "---\nname: doc-%s\ndescription: 假的 skill，只为了让安装器的完整性检查通过\n---\n\n# doc-%s\n\n占位。\n"


def _kit_copy_ignore(folder, names):
    """复制套件时跳过的东西：自举产物、测试、缓存，以及套件自己的 docs/。

    参数：folder —— 当前正在复制的目录
    参数：names  —— 该目录下的条目名列表（shutil.copytree 的 ignore 回调约定）
    返回：list[str]，需要跳过的条目名
    """
    skip = {"__pycache__", "kit_manifest.json", "lint_baseline.json"}
    # 只在套件根跳过自举产物与测试；子目录里的同名文件照常复制。
    if os.path.samefile(folder, KIT_ROOT):
        skip |= {"docs", "tests", ".git", "AGENTS.md", "CLAUDE.md", ".superpowers"}
    return [name for name in names if name in skip]


def copy_kit(fake_skills=True, base=None):
    """把套件复制到临时目录（去掉自举产物、测试和缓存），返回 (临时目录, 套件根)。

    涉及套件文件的测试都在副本上跑：安装器改不到真套件。

    参数：fake_skills —— True 时十二个 skill 一律换成占位文件（安装器的场景测试
                       不关心 skill 的内容）；False 时保留真 skill，只给还不存在
                       的放一个占位文件
    参数：base        —— 临时目录；给了就把套件复制到 <base>/kit，没给就自己 mkdtemp
    返回：tuple，(临时目录, 套件根)
    """
    base = base or tempfile.mkdtemp(prefix="dockit-")
    kit = os.path.join(base, "kit")
    shutil.copytree(KIT_ROOT, kit, ignore=_kit_copy_ignore)
    for name in ("doc-kit-init", "doc-kit-sync", "doc-kit-memory", "doc-kit-organize", "doc-kit-check",
                 "doc-kit-audit", "doc-kit-task", "doc-kit-plan", "doc-kit-resume",
                 "doc-kit-i18n", "doc-kit-triage", "doc-kit-release"):
        # 目标副本与套件源各写一份：安装器从 kit/skills/zh 取源、复制到
        # .claude/skills。两份内容必须一致，否则「目标 == 源」的自举用例
        # 会拿假 skill 的哈希去比真 skill。
        for rel in ((".claude", "skills", name, "SKILL.md"),
                    ("kit", "skills", "zh", name, "SKILL.md")):
            path = os.path.join(kit, *rel)
            if fake_skills or not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(FAKE_SKILL % (name[4:], name[4:]))
    return base, kit
