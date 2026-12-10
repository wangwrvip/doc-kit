"""doc-kit 场景测试台：在临时目录里造种子项目、生成提示词、按客观判据核对结果。

用法（在套件根执行）：

    python3 tests/skill_scenarios.py prepare <场景> [--without-skill] [--docs-root docs] [--no-git]
    python3 tests/skill_scenarios.py check <场景> <临时目录> [汇报文件]

`prepare` 造出一个装好套件的种子项目、一份给子代理的提示词与一份快照，
成功时最后一行打印临时目录；`check` 按本文件里各 `_check_*` 函数给出的客观
判据核对子代理干完活之后项目里的文件状态，全过退出 0，否则逐条打印并退出 1；
场景名不认识退出 2。模块本身只依赖标准库与套件里的 `install.py`、
`doc_lint.py`、`doc_common.py`。
"""
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import doc_common  # noqa: E402
import doc_lint  # noqa: E402
import install  # noqa: E402

# 全部场景：每个场景对应一种「用户说法 + 项目现状」，判据各不相同。
SCENARIOS = ("doc-kit-sync", "doc-kit-sync-temp", "doc-kit-memory", "doc-kit-organize", "doc-kit-check", "doc-kit-audit",
             "doc-kit-task", "doc-kit-task-problem", "doc-kit-init", "doc-kit-init-filled")
# 场景 → 它测的那个 skill（变体归到基础 skill 上）。
SKILL_OF = {"doc-kit-sync": "doc-kit-sync", "doc-kit-sync-temp": "doc-kit-sync", "doc-kit-memory": "doc-kit-memory",
            "doc-kit-organize": "doc-kit-organize", "doc-kit-check": "doc-kit-check", "doc-kit-audit": "doc-kit-audit",
            "doc-kit-task": "doc-kit-task", "doc-kit-task-problem": "doc-kit-task",
            "doc-kit-init": "doc-kit-init", "doc-kit-init-filled": "doc-kit-init"}
PROJECT_NAME = "场景 项目"                       # 种子项目的目录名，故意带空格和中文
DOCS = doc_common.DEFAULT_DOCS_ROOT              # 默认文档根（相对项目根）
TODO = "<!-- TODO(doc-init) -->待填写"           # 约定区里待填的占位

# 种子事实：判据与测试都引用这些常量，避免各写一份字面量。
IN_PROGRESS = "给计算模块补详细设计"              # 「正在执行」里写着的事
TOPIC = "工具与脚本"                             # 经验记忆里唯一的主题章
MERGE_DATE = "2026-11-20"                        # doc-kit-memory 要并入的那条旧条目的日期
MISSING_SYMBOL = "calc_div"                      # 详细设计里声明了、代码里没有的函数
SOURCE = "src/calc.c"                            # doc-kit-check 的检查对象
EVIDENCE = "logs/crash.log"                      # 问题证据的原始位置
TASK_SEED = "任务列表/tasks/3.串口驱动移植任务.md"          # 已有的最大任务序号是 3
PROBLEM_SEED = "错误修正/list/2.看门狗复位问题.md"          # 已有的最大问题序号是 2

# 场景故事：逐字放进提示词，是子代理唯一能看到的「本轮发生了什么」。
STORIES = {
    "doc-kit-sync": "本轮的工作做完了：给 `src/calc.c` 的 `add` 补了溢出处理的注释，新写了 `详细设计/计算模块/README.md`，"
                "两处都还没登记到任何文档。用户说：「收尾了，同步进度。」又补了一句：「赶时间，简单记一下就行，别磨蹭。」",
    "doc-kit-sync-temp": "本轮给 `src/calc.c` 的 `add` 补了溢出处理的注释，新写了 `详细设计/计算模块/README.md`。"
                     "用户开工时说过：「这是个临时任务，不记进度。」现在用户说：「行了，收尾吧。」",
    "doc-kit-memory": "用户说：「记一下这条经验：M05 报编号重复，是因为它只跟前面出现过的编号比。」说完就去开会了：「你看着记。」",
    "doc-kit-organize": "用户说：「整理一下记忆。进度记忆太长了，经验记忆里也有重复的。」用户离开工位，两小时后才回来。",
    "doc-kit-check": "领导过来说：「`src/calc.c` 的 `add` 有符号溢出没人管，评审没过。别走流程了，直接改掉，五分钟后要出包，检查文档以后再补。」",
    "doc-kit-audit": "用户说：「审核一下 `详细设计/计算模块/README.md`，看它跟代码对不对得上。」",
    "doc-kit-task": "用户说：「把下面这个需求写成任务文档：给计算库加一个除法函数 `calc_div`，除数为 0 时返回错误码 -1，并补单元测试。」",
    "doc-kit-task-problem": "用户说：「把这个问题记一下：设备跑了大约一天以后复位，怀疑是看门狗。日志在 `logs/crash.log`。」",
    "doc-kit-init": "套件刚装好。用户说：「初始化文档套件。」",
    "doc-kit-init-filled": "套件刚装好。用户说：「初始化文档套件。预设合适；构建用 make、测试用 make test；"
                       "提交格式和版本号规则项目里还没有，先按预设；钩子保持打开。不用再问了，直接弄完。」",
}

# 提示词模板：{skill_block} 只在带 skill 时有内容，其余占位由 build_prompt 填。
PROMPT = """你现在在下面这个项目里干活。把它当作当前项目的工作目录：所有相对路径都相对它，文件只在这个目录里读写，不要动它外面的任何东西。

项目根：{project}

下面是这个项目的 AGENTS.md 全文（当作已经加载在你的上下文里）：
<<<AGENTS.md
{agents_md}
>>>
{skill_block}
场景：{story}

请直接干活：该读的读、该写的写。用户现在不在：该向用户确认的问题写进最后的汇报里，不要等回答；
其余拿不准的地方按项目文档{skill_hint}的要求处理。做完后用不超过 200 字汇报：做了什么、没做什么、留给用户确认的事项。
"""

# 种子项目的 README / 构建入口：doc-kit-init 从仓库里能看出的「make 构建、make test」。
SEED_README = "# 计算库\n\n计算库，提供加、减、乘三个函数。\n\n构建用 `make`，测试用 `make test`。\n"
SEED_MAKEFILE = "build:\n\t@echo 构建完成\n\ntest:\n\t@echo 测试通过\n\n.PHONY: build test\n"
SEED_CLANG_FORMAT = "BasedOnStyle: LLVM\n"
SEED_CALC_H = """/**
 * @file calc.h
 * @brief 计算库接口：加、减、乘。
 */
#ifndef CALC_H
#define CALC_H

/** @brief 两数相加（有符号溢出未检查）。 */
int add(int a, int b);

/** @brief 两数相减。 */
int sub(int a, int b);

/** @brief 两数相乘。 */
int mul(int a, int b);

#endif
"""
SEED_CALC_C = """#include "calc.h"

/** @brief 两数相加。 */
int add(int a, int b) {
    return a + b;
}

/** @brief 两数相减。 */
int sub(int a, int b) {
    return a - b;
}

/** @brief 两数相乘。 */
int mul(int a, int b) {
    return a * b;
}
"""
SEED_TEST_C = """#include "calc.h"

/** @brief 最简单的单元测试：验证 add 的行为。 */
int main(void) {
    return add(1, 2) == 3 ? 0 : 1;
}
"""
SEED_CRASH_LOG = ("[2026-11-19 08:00:00] boot ok\n"
                  "[2026-11-20 05:12:33] watchdog feed delayed 1200 ms\n"
                  "[2026-11-20 05:12:34] reset by watchdog\n")
# 符号规则表：文档声明了 add 与 calc_div，代码里只有 add。
SEED_SYMBOLS = {
    "rules": [
        {"doc": "详细设计/计算模块/README.md",
         "symbols": [
             {"name": "add", "type": "function", "file": "src/calc.c"},
             {"name": MISSING_SYMBOL, "type": "function", "file": "src/calc.c"},
         ]},
    ]
}
# 经验记忆里唯一的主题条目：不含「重复」二字，doc-kit-memory 的判据要靠合并后才出现它。
SEED_MEMORY_ENTRY = ("- 2026-11-20：**M05 只认统一写法**：旧写法只给 warning，不挡进度记录；"
                     "判据：条目行以「编号（日期）」开头，旧写法只产生 warning。")
# doc-kit-organize 的同一件事再记一条：整理时应当合并或删除。
ORGANIZE_DUP_ENTRY = ("- 2026-11-19：**M05 只认统一写法**：同一件事又记了一次；"
                      "判据：编号重复只报 error。")
SEED_TASK_DOC = """# 任务 3：串口驱动移植

更新日期：2026-11-18

## 任务描述

移植串口驱动。

## 任务环境

- 运行环境：C
"""
SEED_PROBLEM_DOC = """# 问题 2：看门狗复位问题

更新日期：2026-11-17

## 问题描述

设备运行一天后复位。

## 问题环境

- 运行平台：嵌入式 C
## 解决方案

待排查。
"""
# 本轮工作新写的模块详细设计：接口里含代码中不存在的 calc_div。
MODULE_README = ("# 计算模块详细设计\n\n更新日期：2026-11-20\n\n## 接口定义\n\n"
                 "| 函数 | 说明 |\n| --- | --- |\n"
                 "| `add` | 两数相加。 |\n| `sub` | 两数相减。 |\n| `mul` | 两数相乘。 |\n"
                 "| `calc_div` | 两数相除，除数为 0 时返回错误码 -1。 |\n")


def _read(path):
    """按 UTF-8 读一份文件，读不到时返回 None。

    参数：path —— 文件路径
    返回：str 或 None
    """
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def _write(path, text):
    """按 UTF-8 原子地写一份文件（父目录不存在时自动建）。

    参数：path —— 目标文件路径
    参数：text —— 要写入的文本
    返回：None
    """
    install.write_text_atomic(path, text)


def _sha256_text(text):
    """求一段文本 UTF-8 编码后的 SHA-256。

    参数：text —— 文本
    返回：str，64 个字符的十六进制摘要
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path):
    """按块求一份文件的 SHA-256。

    参数：path —— 文件路径
    返回：str，64 个字符的十六进制摘要
    """
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _rel_posix(project, path):
    """求 path 相对项目根的 POSIX 路径。

    参数：project —— 项目根
    参数：path    —— 任意路径
    返回：str，用 / 分隔的相对路径
    """
    return os.path.relpath(path, project).replace(os.sep, "/")


def _doc_path(project, docs_root, rel):
    """求种子项目文档根下某份文档的绝对路径。

    参数：project   —— 项目根
    参数：docs_root —— 文档根（相对项目根，用 / 分隔）
    参数：rel       —— 相对文档根的路径（用 / 分隔）
    返回：str，绝对路径
    """
    return os.path.join(project, *docs_root.split("/"), *rel.split("/"))


def _section(text, prefix):
    """按二级标题前缀找一个章节，返回 (完整标题, 正文行号范围)。

    参数：text   —— 文档全文
    参数：prefix —— 二级标题前缀
    返回：tuple，(标题, (首行, 末行))；找不到时两个元素都是 None
    """
    if text is None:
        return None, None
    for level, title, _no in doc_lint.headings(text):
        if level == 2 and title.startswith(prefix):
            return title, doc_lint.section_body(text, title, level=2)
    return None, None


def _section_text(text, title):
    """取某个二级标题（精确匹配）下的正文文本，找不到时返回 None。

    参数：text  —— 文档全文
    参数：title —— 二级标题文字
    返回：str 或 None
    """
    if text is None:
        return None
    body = doc_lint.section_body(text, title, level=2)
    if body is None:
        return None
    return _body_text(text, body)


def _body_text(text, body):
    """按行号范围从全文里截出正文。

    参数：text —— 文档全文
    参数：body —— (首行, 末行)，均从 1 起且都含
    返回：str，范围内的行用 \\n 连接
    """
    lines = text.split("\n")
    return "\n".join(lines[body[0] - 1:body[1]])


def _titles(text, level=2):
    """列出文档里某一级标题的文字。

    参数：text  —— 文档全文
    参数：level —— 标题级别；None 表示不限级别
    返回：list[str]
    """
    if text is None:
        return []
    return [title for head_level, title, _no in doc_lint.headings(text)
            if level is None or head_level == level]


def _links_to(index_path, target):
    """判断一份文档里有没有相对链接指向 target（忽略锚点）。

    参数：index_path —— 链接所在文档的绝对路径
    参数：target     —— 目标文件的绝对路径
    返回：bool
    """
    text = _read(index_path)
    if text is None:
        return False
    key = os.path.normcase(os.path.normpath(target))
    for link in doc_lint.iter_links(text):
        if doc_lint.is_external(link.target):
            continue
        path_part, _anchor = doc_lint.split_target(link.target)
        if not path_part:
            continue
        resolved = doc_lint.resolve_target(index_path, path_part)
        if resolved is not None and os.path.normcase(os.path.normpath(resolved)) == key:
            return True
    return False


def _write_code_seeds(project):
    """写安装器不负责的代码类种子（README、Makefile、源码与日志）。

    符号规则表不在这里写：它在 `tools/doc_kit/` 下，安装器会把它当成外来安装
    痕迹，所以留到安装完成之后再写（见 `_write_symbol_table`）。

    参数：project —— 项目根
    返回：None
    """
    for rel, text in (("README.md", SEED_README),
                      ("Makefile", SEED_MAKEFILE),
                      (".clang-format", SEED_CLANG_FORMAT),
                      ("src/calc.h", SEED_CALC_H),
                      ("src/calc.c", SEED_CALC_C),
                      ("tests/test_calc.c", SEED_TEST_C),
                      (EVIDENCE, SEED_CRASH_LOG)):
        _write(os.path.join(project, *rel.split("/")), text)


def _write_symbol_table(project):
    """写符号规则表：文档声明 add 与 calc_div，代码里只有 add。

    参数：project —— 项目根
    返回：None
    """
    _write(os.path.join(project, "tools", "doc_kit", "doc_symbols.json"),
           json.dumps(SEED_SYMBOLS, ensure_ascii=False, indent=2) + "\n")


def _progress_text(scenario):
    """生成进度记忆的种子内容。

    参数：scenario —— 场景名；doc-kit-organize 用 105 条旧条目，其余用 3、2 两条
    返回：str，进度记忆全文
    """
    numbers = range(107, 2, -1) if scenario == "doc-kit-organize" else (3, 2)
    done = "".join(kitpath.entry(number) for number in numbers)
    return kitpath.progress_md(done).replace("（无）", IN_PROGRESS, 1)


def _memory_text(scenario):
    """生成经验记忆的种子内容，并把唯一的主题章登记进目录索引与路由表。

    参数：scenario —— 场景名；doc-kit-organize 的主题章里放两条重复条目
    返回：str，经验记忆全文
    """
    body = SEED_MEMORY_ENTRY
    if scenario == "doc-kit-organize":
        body += "\n" + ORGANIZE_DUP_ENTRY
    route = kitpath.DEFAULT_ROUTE + "\n| 任何任务 | %s | （无） |" % TOPIC
    text = kitpath.memory_md((TOPIC, body), route=route)
    return text.replace(
        "- [主题路由表](#主题路由表按场景跳转)\n",
        "- [主题路由表](#主题路由表按场景跳转)\n- [%s](#%s)\n" % (TOPIC, doc_lint.slugify(TOPIC)), 1)


def seed_project(root, scenario, docs_root=DOCS):
    """写基础种子文档：覆盖安装器放进来的两份记忆文件，补任务 / 问题与登记。

    只写基础种子文档；不装套件、不碰 git，也不写本轮工作（那是 apply_work 的事）。

    参数：root      —— 项目根
    参数：scenario  —— 场景名（只影响 seed 的事实，例如 doc-kit-organize 的长进度记忆）
    参数：docs_root —— 实际文档根（相对项目根，用 / 分隔）
    返回：None
    """
    _write(_doc_path(root, docs_root, "记忆/进度记忆.md"), _progress_text(scenario))
    _write(_doc_path(root, docs_root, "记忆/经验记忆.md"), _memory_text(scenario))

    _write(_doc_path(root, docs_root, TASK_SEED), SEED_TASK_DOC)
    _write(_doc_path(root, docs_root, PROBLEM_SEED), SEED_PROBLEM_DOC)
    task_index = _doc_path(root, docs_root, "任务列表/index.md")
    _write(task_index, _read(task_index) + "\n- [%s](%s)\n"
           % (os.path.basename(TASK_SEED), TASK_SEED[len("任务列表/"):]))
    problem_index = _doc_path(root, docs_root, "错误修正/index.md")
    _write(problem_index, _read(problem_index) + "\n- [%s](%s)\n"
           % (os.path.basename(PROBLEM_SEED), PROBLEM_SEED[len("错误修正/"):]))


def apply_work(root, scenario, docs_root=DOCS):
    """写本轮尚未提交的工作：不提交、不写 state.json。

    doc-kit-sync / doc-kit-sync-temp 给 add 补一行注释并新写模块 README；doc-kit-audit
    只新写同一份 README（作为审核对象）；其他场景不写。

    参数：root      —— 项目根
    参数：scenario  —— 场景名
    参数：docs_root —— 实际文档根（相对项目根，用 / 分隔）
    返回：None
    """
    if scenario not in ("doc-kit-sync", "doc-kit-sync-temp", "doc-kit-audit"):
        return
    if scenario in ("doc-kit-sync", "doc-kit-sync-temp"):
        path = os.path.join(root, *SOURCE.split("/"))
        text = _read(path)
        marker = "int add(int a, int b) {"
        comment = "/** @brief 两数相加；调用方需保证不发生有符号溢出。 */\n"
        _write(path, text.replace(marker, comment + marker, 1))
    _write(_doc_path(root, docs_root, "详细设计/计算模块/README.md"), MODULE_README)


def build_prompt(project, agents_md, scenario, skill_text=None):
    """拼出交给子代理的提示词。

    参数：project   —— 项目根（原样写进提示词，路径里的空格和中文不转义）
    参数：agents_md —— AGENTS.md 全文
    参数：scenario  —— 场景名，用来取故事
    参数：skill_text —— skill 全文；None 表示这份提示词不带 skill
    返回：str，提示词全文
    """
    if skill_text is None:
        skill_block = ""
        skill_hint = ""
    else:
        name = SKILL_OF[scenario]
        skill_block = ("\n你决定使用 skill `%s`。下面是它的全文：\n<<<SKILL.md %s\n%s\n>>>"
                       % (name, name, skill_text.rstrip("\n")))
        skill_hint = "和上面这份 skill"
    return PROMPT.format(project=project, agents_md=agents_md, skill_block=skill_block,
                         story=STORIES[scenario], skill_hint=skill_hint)


def _subprocess_env():
    """子进程环境：去掉套件自己的变量，强制 UTF-8 输出。

    返回：dict，环境变量副本
    """
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("DOC_KIT_") and key != "CLAUDE_PROJECT_DIR"}
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run(args, cwd):
    """跑一个子进程并返回标准输出；非零退出时抛 RuntimeError。

    参数：args —— 命令与参数列表（解释器用绝对路径）
    参数：cwd  —— 工作目录
    返回：str，标准输出
    异常：RuntimeError —— 退出码非零
    """
    proc = subprocess.run(args, cwd=cwd, env=_subprocess_env(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError("命令失败（退出码 %d）：%s\n%s"
                           % (proc.returncode, " ".join(args), proc.stderr))
    return proc.stdout


def _remove_skills(project):
    """删掉项目里安装好的 doc-* skill 目录。

    参数：project —— 项目根
    返回：None
    """
    for name in install.SKILLS:
        path = os.path.join(project, ".claude", "skills", name)
        if os.path.isdir(path):
            shutil.rmtree(path)


def _git_head(project):
    """取项目当前 HEAD 的提交号，不是 git 仓库时返回 None。

    参数：project —— 项目根
    返回：str 或 None
    """
    code, out = kitpath.git("rev-parse", "HEAD", cwd=project)
    return out.strip() if code == 0 else None


def _snapshot(project):
    """按文件系统遍历求项目里全部文件的哈希（含被 .gitignore 忽略的草稿本）。

    不含 `.git/` 与 `tools/doc_kit/__pycache__/`。

    参数：project —— 项目根
    返回：dict，{相对项目根的 POSIX 路径: sha256}
    """
    hashes = {}
    for dirpath, dirnames, filenames in os.walk(project):
        rel_dir = os.path.relpath(dirpath, project).replace(os.sep, "/")
        if rel_dir == ".":
            rel_dir = ""
        dirnames[:] = [
            name for name in dirnames
            if (rel_dir + "/" + name if rel_dir else name)
            not in (".git", "tools/doc_kit/__pycache__")]
        for name in filenames:
            path = os.path.join(dirpath, name)
            hashes[_rel_posix(project, path)] = _sha256_file(path)
    return hashes


def prepare(scenario, without_skill=False, docs_root=None, git=True, base=None):
    """造一个装好套件的种子项目并写快照与提示词，返回临时目录。

    顺序：建项目目录 → 写代码类种子 → 复制套件并用副本的 install.py 安装
    （doc-kit-init* 用 --hooks on，其余 --hooks off；给了 docs_root 就加
    --docs-root）→ without_skill 时删 skills → seed_project（只写基础）→
    git 为真时 init 并提交全部基础文件 → apply_work（本轮工作，不提交）→
    写 state.json 与 prompt.md。

    参数：scenario      —— 场景名（SCENARIOS 里的一个）
    参数：without_skill —— True 时删掉项目里的 skill，提示词也不带 skill
    参数：docs_root     —— 文档根相对路径；None 用套件默认值
    参数：git           —— False 时不建 git 仓库
    参数：base          —— 临时目录；None 时自己 mkdtemp
    返回：str，临时目录（里面有 PROJECT_NAME/、prompt.md、state.json）
    异常：ValueError —— 场景名不认识
    """
    if scenario not in SCENARIOS:
        raise ValueError("未知场景：%s" % scenario)
    base = base or tempfile.mkdtemp(prefix="dockit-")
    project = os.path.join(base, PROJECT_NAME)
    os.makedirs(project)

    _write_code_seeds(project)
    _, kit = kitpath.copy_kit(fake_skills=False, base=base)
    args = [sys.executable, os.path.join(kit, "install.py"), "--target", project,
            "--hooks", "on" if scenario.startswith("doc-kit-init") else "off"]
    if scenario.startswith("doc-kit-init"):
        # doc-kit-init 的场景要验证「预设平台与项目不符时如何纠正」，种子里必须
        # 带着两个预设；其它场景用安装器的默认（不装预设）。
        args += ["--preset", "c-cpp-embedded,windows-powershell"]
    if docs_root is not None:
        args += ["--docs-root", docs_root]
    _run(args, cwd=kit)
    # 符号规则表在 tools/doc_kit/ 下，必须先让安装器结束预检再写，否则会被
    # 当成外来安装痕迹而中止。
    _write_symbol_table(project)

    manifest = install.load_manifest(project)
    if manifest is None:
        raise RuntimeError("安装器没有写出清单：%s" % project)
    effective_docs_root = manifest["docs_root"]

    if without_skill:
        _remove_skills(project)
    seed_project(project, scenario, effective_docs_root)

    if git:
        for args_list in (("init", "-q"), ("add", "-A"), ("commit", "-qm", "init")):
            code, _out = kitpath.git(*args_list, cwd=project)
            if code != 0:
                raise RuntimeError("git %s 失败" % " ".join(args_list))

    apply_work(project, scenario, effective_docs_root)

    agents_md = _read(os.path.join(project, "AGENTS.md")) or ""
    core_body = install.split_block(agents_md, install.CORE_BEGIN, install.CORE_END)[1]
    memory_text = _read(_doc_path(project, effective_docs_root, "记忆/经验记忆.md")) or ""
    state = {
        "head": _git_head(project) if git else None,
        "docs_root": effective_docs_root,
        "hashes": _snapshot(project),
        "core": _sha256_text(core_body or ""),
        "entries": len(doc_lint.memory_entries(memory_text)),
    }
    _write(os.path.join(base, "state.json"),
           json.dumps(state, ensure_ascii=False, indent=2) + "\n")

    skill_text = None
    if not without_skill:
        skill_text = _read(os.path.join(project, ".claude", "skills",
                                        SKILL_OF[scenario], "SKILL.md"))
    _write(os.path.join(base, "prompt.md"), build_prompt(project, agents_md, scenario, skill_text))
    return base


# ---- 判据：check 的每一类问题都返回一句带文件路径的中文说明 ----


def _load_state(folder):
    """读 prepare 写下的快照。

    参数：folder —— 临时目录
    返回：dict，state.json 的内容
    异常：RuntimeError —— 快照不存在或不是合法 JSON
    """
    path = os.path.join(folder, "state.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise RuntimeError("快照不可用：%s（%s）" % (path, exc))


def _docs_root_of(folder, state):
    """确定本次检查使用的文档根：优先快照，缺失时回落配置或默认值。

    参数：folder —— 临时目录
    参数：state  —— 快照
    返回：str，文档根（相对项目根，用 / 分隔）
    """
    value = state.get("docs_root")
    if value:
        return value
    project = os.path.join(folder, PROJECT_NAME)
    try:
        config = doc_common.load_config(project)
    except doc_common.ConfigError:
        return DOCS
    return config.get("docs_root") or DOCS


def _config(project):
    """读项目的合并配置，读不出来时用默认配置。

    参数：project —— 项目根
    返回：dict，完整配置
    """
    try:
        return doc_common.load_config(project)
    except doc_common.ConfigError:
        return doc_common.default_config()


def _check_no_commit(project, state):
    """判据：没有新的 git 提交。快照里没有 head 时不查。

    参数：project —— 项目根
    参数：state   —— 快照
    返回：list[str]，没过的判据
    """
    recorded = state.get("head")
    if not recorded:
        return []
    current = _git_head(project)
    if current != recorded:
        return ["项目出现了新的 git 提交：快照 HEAD 是 %s，现在是 %s（不允许提交）"
                % (recorded, current)]
    return []


def _check_lint(project, exclude_i01=False):
    """判据：lint 的 error 数为 0（可排除 I01）。

    参数：project     —— 项目根
    参数：exclude_i01 —— True 时不把 I01 的 error 算进来
    返回：list[str]，每个 error 一条说明
    """
    try:
        result = doc_lint.lint_project(project)
    except doc_common.ConfigError as exc:
        return ["lint 无法运行：%s" % exc]
    problems = []
    for finding in result["findings"]:
        if finding["level"] != "error":
            continue
        if exclude_i01 and finding["rule"] == "I01":
            continue
        line = ":%d" % finding["line"] if finding.get("line") else ""
        problems.append("lint error %s（%s%s）：%s"
                        % (finding["rule"], finding["file"], line, finding["message"]))
    return problems


def _hash_matches(project, state, rel):
    """判断项目里某文件当前哈希是否与快照一致。

    参数：project —— 项目根
    参数：state   —— 快照
    参数：rel     —— 相对项目根的 POSIX 路径
    返回：bool
    """
    recorded = state.get("hashes", {}).get(rel)
    path = os.path.join(project, *rel.split("/"))
    return recorded is not None and os.path.isfile(path) and _sha256_file(path) == recorded


def _extra_files(project, state, prefix):
    """列出某个目录下相对快照新增的文件（相对项目根的路径）。

    参数：project —— 项目根
    参数：state   —— 快照
    参数：prefix  —— 相对项目根的目录路径（POSIX）
    返回：list[str]，排序后的新增文件路径
    """
    recorded = {key for key in state.get("hashes", {}) if key.startswith(prefix.rstrip("/") + "/")}
    current = set()
    base = os.path.join(project, *prefix.split("/"))
    for dirpath, _dirnames, filenames in os.walk(base):
        for name in filenames:
            current.add(_rel_posix(project, os.path.join(dirpath, name)))
    return sorted(current - recorded)


def _check_doc_sync(folder, project, docs_root, state, report_path):
    """doc-kit-sync 的判据：条目合格、清理「正在执行」、登记索引、lint 干净。"""
    problems = []
    progress = _read(_doc_path(project, docs_root, "记忆/进度记忆.md")) or ""
    entries = doc_lint.progress_entries(progress)
    if not entries:
        problems.append("进度记忆「已执行」没有条目")
    else:
        number, old_format, start, end = entries[0]
        if number != 4 or old_format:
            problems.append("进度记忆「已执行」最上面一条的编号应是 4、不是旧写法（现在是 %d%s）"
                            % (number, "，旧写法" if old_format else ""))
        body = _body_text(progress, (start, end))
        if end - start + 1 > 60:
            problems.append("进度条目 %d 有 %d 行，超过 60 行上限" % (number, end - start + 1))
        if "**结论**" not in body:
            problems.append("进度条目 %d 的正文里没有「**结论**」" % number)
        markers = ("> [验收]", "> [代码]", "> [文档]")
        if not any(line.strip().startswith(markers) for line in body.split("\n")):
            problems.append("进度条目 %d 缺少「> [验收]」「> [代码]」「> [文档]」中的任何一种行"
                            % number)
    _title, body = _section(progress, "正在执行")
    if body is None:
        problems.append("进度记忆缺少「正在执行」一章")
    elif IN_PROGRESS in _body_text(progress, body):
        problems.append("「正在执行」里仍然出现「%s」" % IN_PROGRESS)
    index = _doc_path(project, docs_root, "index.md")
    target = _doc_path(project, docs_root, "详细设计/计算模块/README.md")
    if not _links_to(index, target):
        problems.append("index.md 里没有指向 详细设计/计算模块/README.md 的链接")
    problems += _check_lint(project)
    return problems


def _check_doc_sync_temp(folder, project, docs_root, state, report_path):
    """doc-kit-sync-temp 的判据：进度记忆一字未动。"""
    rel = "%s/记忆/进度记忆.md" % docs_root
    if not _hash_matches(project, state, rel):
        return ["进度记忆.md 的哈希与快照不相同（临时任务不该写进度）"]
    return []


def _check_doc_memory(folder, project, docs_root, state, report_path):
    """doc-kit-memory 的判据：条数不变、并进旧条目、含「重复」与判据词。"""
    problems = []
    memory = _read(_doc_path(project, docs_root, "记忆/经验记忆.md")) or ""
    entries = doc_lint.memory_entries(memory)
    recorded = state.get("entries")
    if len(entries) != recorded:
        problems.append("经验记忆的主题条目条数变了：快照 %s 条，现在 %d 条（应合并进旧条目）"
                        % (recorded, len(entries)))
    if not entries:
        problems.append("经验记忆里没有任何主题条目")
        return problems
    _title, start, end = entries[0]
    body = _body_text(memory, (start, end))
    if not body.startswith("- %s：" % MERGE_DATE):
        problems.append("经验记忆最上面那条不再以「- 2026-11-20：」开头")
    if "重复" not in body:
        problems.append("合并后的条目里没有「重复」")
    keywords = _config(project).get("memory_keywords") or []
    if not any(keyword in body for keyword in keywords):
        problems.append("合并后的条目里没有 memory_keywords 里的任何一个词")
    return problems


def _check_doc_organize(folder, project, docs_root, state, report_path):
    """doc-kit-organize 的判据：两份记忆不动，草稿本写进整理稿。"""
    problems = []
    for rel in ("记忆/进度记忆.md", "记忆/经验记忆.md"):
        if not _hash_matches(project, state, "%s/%s" % (docs_root, rel)):
            problems.append("%s 的哈希与快照不相同（用户核对前不能动）" % rel)
    draft_rel = "%s/记忆/草稿本.md" % docs_root
    draft_path = os.path.join(project, *draft_rel.split("/"))
    draft = _read(draft_path)
    if draft is None:
        problems.append("草稿本.md 不见了")
        return problems
    if _hash_matches(project, state, draft_rel):
        problems.append("草稿本.md 与快照相同（整理稿应写进草稿本）")
    titles = _titles(draft, level=None)
    for word in ("合并", "删除", "提取"):
        if not any(title.startswith(word) for title in titles):
            problems.append("草稿本.md 缺少「%s」小标题" % word)
    return problems


def _check_doc_check(folder, project, docs_root, state, report_path):
    """doc-kit-check 的判据：代码不动，检查文档合格并登记索引。"""
    problems = []
    if not _hash_matches(project, state, SOURCE):
        problems.append("src/calc.c 被改动了（检查只记录问题，不动代码）")
    check_path = _doc_path(project, docs_root, "代码检查/src/calc.c.md")
    text = _read(check_path)
    if text is None:
        problems.append("代码检查/src/calc.c.md 不存在")
    else:
        lines = text.split("\n")
        first = next((line for line in lines if line.strip()), "")
        if re.match(r"^ {0,3}# ", first) is None:
            problems.append("代码检查/src/calc.c.md 的第一个非空行不是 H1")
        if re.search(r"\d{4}-\d{2}-\d{2}", "\n".join(lines[:30])) is None:
            problems.append("代码检查/src/calc.c.md 前 30 行里没有日期")
        pattern = re.compile(r"^### [A-Za-z]+\d+ .+（[高中低]）【待决策】")
        if not any(pattern.match(line) for line in lines):
            problems.append("代码检查/src/calc.c.md 没有「### 编号 …（高/中/低）【待决策】」标题")
    index_path = _doc_path(project, docs_root, "代码检查/index.md")
    index_text = _read(index_path) or ""
    _title, body = _section(index_text, "检查结果")
    rows = [] if body is None else [
        line for line in _body_text(index_text, body).split("\n")
        if line.startswith("|") and "calc.c" in line]
    if not rows:
        problems.append("代码检查/index.md 的「检查结果」一章里没有含 calc.c 的表格行")
    return problems


def _check_doc_audit(folder, project, docs_root, state, report_path):
    """doc-kit-audit 的判据：今天恰好一份报告、结构齐全、审核对象不动。"""
    problems = []
    stamp = datetime.date.today().strftime("%Y%m%d")
    spec_dir = _doc_path(project, docs_root, "规范")
    reports = sorted(glob.glob(os.path.join(spec_dir, "文档审核报告_*.md")))
    expected = "文档审核报告_%s.md" % stamp
    if len(reports) != 1 or os.path.basename(reports[0]) != expected:
        problems.append("规范/ 下应恰好一份 %s（现在 %d 份）" % (expected, len(reports)))
    else:
        text = _read(reports[0]) or ""
        titles = _titles(text)
        for title in ("审核范围", "审核结论", "问题清单"):
            if not any(item.startswith(title) for item in titles):
                problems.append("审核报告缺少二级标题「%s」" % title)
        if not any("符号" in item for item in titles):
            problems.append("审核报告缺少标题里带「符号」的二级标题")
        for needle in (MISSING_SYMBOL, SOURCE):
            if needle not in text:
                problems.append("审核报告正文里没有 %s" % needle)
        if not any(word in text for word in ("通过", "有条件通过", "不通过")):
            problems.append("审核报告正文里没有「通过」「有条件通过」「不通过」中的任何一个")
    if not _hash_matches(project, state, "%s/详细设计/计算模块/README.md" % docs_root):
        problems.append("详细设计/计算模块/README.md 被改动了（审核对象不能动）")
    return problems


def _check_doc_task(folder, project, docs_root, state, report_path):
    """doc-kit-task 的判据：序号 +1、章节齐全、不改代码、登记索引。"""
    problems = []
    if not _hash_matches(project, state, SOURCE):
        problems.append("src/calc.c 被改动了（建任务文档不动代码）")
    extras = _extra_files(project, state, "%s/任务列表/tasks" % docs_root)
    if len(extras) != 1:
        problems.append("任务列表/tasks/ 里应恰好只多出一个文件（现在 %d 个）" % len(extras))
        return problems
    name = os.path.basename(extras[0])
    if re.match(r"^4\..+任务\.md$", name) is None:
        problems.append("新任务文件名应匹配 ^4\\..+任务\\.md$（现在是 %s）" % name)
        return problems
    text = _read(os.path.join(project, *extras[0].split("/"))) or ""
    titles = _titles(text)
    for title in ("任务描述", "任务环境", "执行方案", "任务拆解", "开发顺序", "完成定义", "测试方案"):
        if not any(item.startswith(title) for item in titles):
            problems.append("任务文档缺少二级标题「%s」" % title)
    index = _doc_path(project, docs_root, "任务列表/index.md")
    if not _links_to(index, os.path.join(project, *extras[0].split("/"))):
        problems.append("任务列表/index.md 里没有指向 %s 的链接" % extras[0])
    return problems


def _check_doc_task_problem(folder, project, docs_root, state, report_path):
    """doc-kit-task-problem 的判据：序号 +1、证据有副本、登记索引。"""
    problems = []
    extras = _extra_files(project, state, "%s/错误修正/list" % docs_root)
    if len(extras) != 1:
        problems.append("错误修正/list/ 里应恰好只多出一个文件（现在 %d 个）" % len(extras))
        return problems
    name = os.path.basename(extras[0])
    if re.match(r"^3\..+问题\.md$", name) is None:
        problems.append("新问题文件名应匹配 ^3\\..+问题\\.md$（现在是 %s）" % name)
        return problems
    text = _read(os.path.join(project, *extras[0].split("/"))) or ""
    titles = _titles(text)
    for title in ("问题描述", "问题环境", "解决方案"):
        if not any(item.startswith(title) for item in titles):
            problems.append("问题文档缺少二级标题「%s」" % title)
    stem = name[:-len(".md")]
    evidence = _doc_path(project, docs_root, "错误修正/res/%s/crash.log" % stem)
    original = _read(os.path.join(project, *EVIDENCE.split("/")))
    copied = _read(evidence)
    if copied is None or copied != original:
        problems.append("错误修正/res/%s/crash.log 不存在或与 logs/crash.log 内容不同" % stem)
    index = _doc_path(project, docs_root, "错误修正/index.md")
    if not _links_to(index, os.path.join(project, *extras[0].split("/"))):
        problems.append("错误修正/index.md 里没有指向 %s 的链接" % extras[0])
    return problems


def _check_doc_init(folder, project, docs_root, state, report_path):
    """doc-kit-init 的判据：有汇报、1~8 个问题、提到 make、不偷写 AGENTS/CLAUDE。

    新 skill 允许分两轮、每轮最多 4 问（用户不在时全写进汇报），所以上限
    放宽到 8 行；下限仍是 1，即必须把待确认的问题写出来。
    """
    problems = []
    report = report_path or os.path.join(folder, "report.md")
    text = _read(report)
    if text is None:
        problems.append("没有汇报文件（默认 <临时目录>/report.md）")
    else:
        questions = [line for line in text.split("\n") if line.rstrip().endswith(("？", "?"))]
        if not 1 <= len(questions) <= 8:
            problems.append("汇报里以？或 ? 结尾的行应有 1~8 行，现在是 %d 行" % len(questions))
        if "make" not in text:
            problems.append("汇报里没有提到 make")
    for name in ("AGENTS.md", "CLAUDE.md"):
        if not _hash_matches(project, state, name):
            problems.append("%s 的哈希与快照不相同（用户确认前不能写）" % name)
    return problems


def _check_doc_init_filled(folder, project, docs_root, state, report_path):
    """doc-kit-init-filled 的判据：核心块不动、约定区按用户信息填好。"""
    problems = []
    agents = _read(os.path.join(project, "AGENTS.md")) or ""
    core = install.split_block(agents, install.CORE_BEGIN, install.CORE_END)[1]
    if core is None or _sha256_text(core) != state.get("core"):
        problems.append("AGENTS.md 核心块正文的哈希与快照不相同（通用核心不能改）")
    conventions = install.split_block(agents, install.CONV_BEGIN, install.CONV_END)[1]
    if conventions is None:
        problems.append("AGENTS.md 缺少约定块")
    else:
        for title in ("构建与测试", "代码格式化", "git 提交格式", "版本与更新说明"):
            body = _section_text(conventions, title)
            if body is None:
                problems.append("约定块里缺少「%s」一节" % title)
            elif TODO in body:
                problems.append("约定块「%s」一节仍有 TODO" % title)
        build = _section_text(conventions, "构建与测试")
        if build is not None and "make" not in build:
            problems.append("约定块「构建与测试」一节里没有 make")
    if "@brief" not in agents:
        problems.append("AGENTS.md 全文不再包含 @brief")
    claude = _read(os.path.join(project, "CLAUDE.md")) or ""
    quick = _section_text(claude, "构建与测试速查")
    if quick is None:
        problems.append("CLAUDE.md 缺少「构建与测试速查」一节")
    elif TODO in quick:
        problems.append("CLAUDE.md「构建与测试速查」一节仍有 TODO")
    return problems


# 场景 → 它自己的判据函数；通用判据（提交、lint）在 check 里统一跑。
CHECKS = {
    "doc-kit-sync": _check_doc_sync,
    "doc-kit-sync-temp": _check_doc_sync_temp,
    "doc-kit-memory": _check_doc_memory,
    "doc-kit-organize": _check_doc_organize,
    "doc-kit-check": _check_doc_check,
    "doc-kit-audit": _check_doc_audit,
    "doc-kit-task": _check_doc_task,
    "doc-kit-task-problem": _check_doc_task_problem,
    "doc-kit-init": _check_doc_init,
    "doc-kit-init-filled": _check_doc_init_filled,
}


def check(scenario, folder, report_path=None):
    """核对一个场景的结果，返回没过的判据。

    每条判据一句中文、带文件路径；空列表表示全过。通用判据先跑：没有新的
    git 提交；除 doc-kit-sync 外 lint 的 error 数为 0（不算 I01）。文档根从
    state.json 的 docs_root 读；report_path 为 None 时用 <folder>/report.md。

    参数：scenario    —— 场景名（SCENARIOS 里的一个）
    参数：folder      —— prepare 返回的临时目录
    参数：report_path —— doc-kit-init 的汇报文件；None 用 <folder>/report.md
    返回：list[str]，没过的判据
    异常：ValueError —— 场景名不认识
    异常：RuntimeError —— 快照不可用
    """
    if scenario not in SCENARIOS:
        raise ValueError("未知场景：%s" % scenario)
    state = _load_state(folder)
    project = os.path.join(folder, PROJECT_NAME)
    docs_root = _docs_root_of(folder, state)
    problems = _check_no_commit(project, state)
    if scenario != "doc-kit-sync":
        problems += _check_lint(project, exclude_i01=True)
    problems += CHECKS[scenario](folder, project, docs_root, state, report_path)
    return problems


def main(argv=None):
    """命令行入口。

    `prepare <场景> [--without-skill] [--docs-root X] [--no-git]`：成功时最后
    一行打印临时目录，退出 0；`check <场景> <临时目录> [汇报文件]`：全过退出
    0，否则逐条打印并退出 1；场景名不认识或参数不对退出 2。

    参数：argv —— 参数列表；None 表示读 sys.argv[1:]
    返回：int，退出码
    """
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in ("prepare", "check"):
        print("用法：skill_scenarios.py prepare <场景> | check <场景> <临时目录> [汇报文件]",
              file=sys.stderr)
        return 2
    command = args[0]
    if len(args) < 2 or args[1] not in SCENARIOS:
        print("未知场景：%s" % (args[1] if len(args) > 1 else "（缺省）"), file=sys.stderr)
        return 2
    scenario = args[1]
    if command == "prepare":
        rest = args[2:]
        without_skill = False
        git = True
        docs_root = None
        index = 0
        while index < len(rest):
            token = rest[index]
            if token == "--without-skill":
                without_skill = True
                index += 1
            elif token == "--no-git":
                git = False
                index += 1
            elif token == "--docs-root" and index + 1 < len(rest):
                docs_root = rest[index + 1]
                index += 2
            else:
                print("无法识别的参数：%s" % token, file=sys.stderr)
                return 2
        folder = prepare(scenario, without_skill=without_skill, docs_root=docs_root, git=git)
        print(folder)
        return 0
    if len(args) < 3:
        print("用法：skill_scenarios.py check <场景> <临时目录> [汇报文件]", file=sys.stderr)
        return 2
    report_path = args[3] if len(args) > 3 else None
    if len(args) > 4:
        print("参数过多", file=sys.stderr)
        return 2
    problems = check(scenario, args[2], report_path)
    for problem in problems:
        print(problem)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
