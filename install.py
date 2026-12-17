#!/usr/bin/env python3
"""doc-kit 安装器：把规则、文档骨架与检查脚本装进一个项目。

职责：安装、升级、卸载 doc-kit，并保证永远不覆盖项目已有的内容——
文档骨架只补缺失的文件；`AGENTS.md` / `CLAUDE.md` / `.gitignore` 只动
受管块；项目改过的文件保留并给出警告。

用法：

    python3 install.py [--target DIR] [--docs-root 相对路径] [--preset c-cpp-embedded,windows-powershell|none]
                        [--hooks on|off] [--settings project|local] [--python-cmd CMD] [--force] [--dry-run] [--uninstall]

退出码：0 成功；1 完成了但有警告（保留了项目改过的文件，或钩子自检没跑通）；
2 中止（预检失败、设置文件不是严格 JSON、清单损坏或不存在、目标目录不存在）。

本模块既提供命令行入口（main），也提供可复用的库函数：文本装配函数只接收
字符串、返回字符串或 None（None 表示「不用写」），不读写项目文件；设置文件
的读取、合并、原子写与备份只操作调用方显式给出的路径。
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import ntpath
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

KIT_ROOT = os.path.dirname(os.path.abspath(__file__))  # 套件根 = install.py 所在目录
_TOOLS_DIR = os.path.join(KIT_ROOT, "tools", "doc_kit")  # 套件脚本目录，供导入共用模块
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)
import doc_common  # noqa: E402  （安装器从这里取骨架清单与默认配置）
import doc_hooks  # noqa: E402  （安装器用它的钩子配置生成 settings.json 片段）
import doc_lint  # noqa: E402  （迁移时按链接解析根索引）
import messages  # noqa: E402  （安装器的输出与错误按语言取词）

# 受管块的标记（逐字，设计 5.2 / 5.9）。安装器只认这套标记，项目正文一律不动。
CORE_BEGIN = "<!-- doc-kit:core begin -->"  # AGENTS.md 通用核心块的起始标记
CORE_END = "<!-- doc-kit:core end -->"  # AGENTS.md 通用核心块的结束标记
CONV_BEGIN = "<!-- doc-kit:conventions begin -->"  # AGENTS.md 项目约定块的起始标记
CONV_END = "<!-- doc-kit:conventions end -->"  # AGENTS.md 项目约定块的结束标记
CLAUDE_BEGIN = "<!-- doc-kit:claude begin -->"  # CLAUDE.md 引用块的起始标记
CLAUDE_END = "<!-- doc-kit:claude end -->"  # CLAUDE.md 引用块的结束标记
GIT_BEGIN = "# >>> doc-kit begin >>>"  # .gitignore 受管块的起始标记
GIT_END = "# <<< doc-kit end <<<"  # .gitignore 受管块的结束标记

# 预设检查规则追加到代码检查文档时的定位标记（设计 5.5）。
PRESET_RULES_MARKER = "<!-- doc-kit:preset-check-rules -->"

# CLAUDE.md 引用块的正文：引入 AGENTS.md，并声明这一块由 doc-kit 维护。
CLAUDE_REF_BODY = (
    "@AGENTS.md\n\n"
    "> 上面一行把 `AGENTS.md` 的规则引进本文件；这个块由 doc-kit 维护，安装后不再改动。"
    "下面是这个项目自己的补充内容。\n"
)

# 套件提供的 12 个 skills（目录名，按依赖顺序排列）。
SKILLS = ("doc-kit-init", "doc-kit-sync", "doc-kit-memory", "doc-kit-organize",
          "doc-kit-check", "doc-kit-audit", "doc-kit-task", "doc-kit-plan",
          "doc-kit-resume", "doc-kit-i18n", "doc-kit-triage", "doc-kit-release")

# 内置预设名（kit/presets/ 下的目录名），顺序即组合时的拼接顺序。
PRESETS = ("c-cpp-embedded", "windows-powershell")

# 钩子配置可以写入的两个设置文件（相对项目根）。
SETTINGS_FILES = {"project": ".claude/settings.json", "local": ".claude/settings.local.json"}

# 安装清单在目标项目里的位置（相对项目根）。
MANIFEST = "tools/doc_kit/kit_manifest.json"

# 套件必备的脚本文件（放在 tools/doc_kit/ 下）：安装器靠这张固定清单发现
# 「套件不完整」，而不是靠 kit_owned_files()——后者只列已经存在的文件，
# 缺掉的脚本用它根本发现不了。
_REQUIRED_TOOL_FILES = ("doc_common.py", "doc_lint.py", "doc_symbols.py", "doc_hooks.py",
                        "config.json", "doc_symbols.json")

# 套件必备的骨架模板源（放在 `kit/agents/<语言>/` 下）：core.md / conventions.md /
# CLAUDE.md.tmpl 是渲染用的底稿；gitignore.txt 会被安装器渲染成 .gitignore
# 受管块的正文，同样是活文件，不是死文件。
_REQUIRED_AGENT_FILES = ("core.md", "conventions.md", "CLAUDE.md.tmpl", "gitignore.txt")

# tools/doc_kit/ 下不归安装器复制、也不登记哈希的文件：清单是安装产物，
# 基线与具体项目相关，都不该从套件原样搬到项目里；双语扫描的 allowlist
# 只服务于套件自己的测试，装进目标项目没有用途。
_UNOWNED_TOOL_FILES = ("kit_manifest.json", "lint_baseline.json",
                       "lint_i18n_allowlist.json")

# selftest 子命令标准输出的固定前缀：安装器用它判断钩子脚本真的跑起来了。
_SELFTEST_PREFIX = "doc-kit selftest:"

# exec form 钩子参数里代表项目根的变量（doc_hooks.hook_settings 的写法）。
_PROJECT_DIR_VAR = "${CLAUDE_PROJECT_DIR}"

# 约定底稿里「还没填写」的占位行；merge_h2_sections 只认这一种占位。
# 标记里的 `doc-init` 是 0.4.x 就写进老项目文档的哨兵，skill 后来改名为
# `doc-kit-init` 时故意不动它：升级要能认出老项目里的「待填写」，不能因为
# 改名把用户已装的约定区当成已填写内容。
_TODO = "<!-- TODO(doc-init) -->待填写"

# 二级标题的正则：行首 `## `、标题文字、可选的尾随空格；re.M 让 ^ 与 $ 按行工作。
_H2_RE = re.compile(r"(?m)^## (.+?)[ \t]*$")


def render_block(begin: str, end: str, body: str) -> str:
    """把块正文包进首尾标记，返回可以直接写进文件的文本。

    参数：begin —— 起始标记
    参数：end   —— 结束标记
    参数：body  —— 块正文；末尾的换行会被去掉，再由本函数统一补一个
    返回：str，形如 `begin + "\\n" + 正文 + "\\n" + end + "\\n"`
    """
    return begin + "\n" + body.rstrip("\n") + "\n" + end + "\n"


def split_block(text: str, begin: str, end: str) -> tuple:
    """把文本切成「块前、块内正文、块后」三段，只认第一次出现的标记。

    块内正文不含 begin 后面紧跟的那个换行；块后不含 end 后面紧跟的那个
    换行（有就一起去掉）。没有 begin 时正文为 None；有 begin 没有 end 时
    正文一直延伸到文末，块后是空串。

    参数：text  —— 要切的文本
    参数：begin —— 起始标记
    参数：end   —— 结束标记
    返回：tuple(before, body, after)；body 为 str 表示有块，为 None 表示没有块
    """
    start = text.find(begin)
    if start < 0:
        return text, None, ""
    before = text[:start]
    rest = text[start + len(begin):]
    # begin 与块内正文之间的那个换行属于标记行，块内正文从它的下一行开始
    if rest.startswith("\r\n"):
        rest = rest[2:]
    elif rest.startswith("\n"):
        rest = rest[1:]
    stop = rest.find(end)
    if stop < 0:
        return before, rest, ""
    body = rest[:stop]
    after = rest[stop + len(end):]
    if after.startswith("\r\n"):
        after = after[2:]
    elif after.startswith("\n"):
        after = after[1:]
    return before, body, after


def upsert_block(text: str, begin: str, end: str, body: str) -> str:
    """有块就整体替换，没有块就追加到末尾。

    替换时块前与块后逐字节不变；追加时与原内容之间空一行（原文只有空白
    就直接写块）。原文里有 `\\r\\n` 时，新写进去的块也用 `\\r\\n`。

    参数：text  —— 原文本
    参数：begin —— 起始标记
    参数：end   —— 结束标记
    参数：body  —— 新的块正文
    返回：str，替换或追加后的完整文本
    """
    rendered = render_block(begin, end, body)
    if "\r\n" in text:
        rendered = _to_crlf(rendered)
    before, current, after = split_block(text, begin, end)
    if current is not None:
        # render_block 末尾的换行正好补回 split_block 从 end 后面切掉的那个
        return before + rendered + after
    if not text.strip():
        return rendered
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.rstrip("\r\n") + newline + newline + rendered


def remove_block(text: str, begin: str, end: str, keep_body: bool = False) -> str:
    """删掉受管块；没有块时原样返回。

    删掉之后块前与块后之间最多留一个空行；前面没有内容时后面顶格；后面
    没有内容时以单个换行结尾。`keep_body=True` 只摘掉首尾标记、正文留下；
    正文是空白时等同于整块删除。

    参数：text      —— 原文本
    参数：begin     —— 起始标记
    参数：end       —— 结束标记
    参数：keep_body —— 是否保留块内正文
    返回：str，删除后的完整文本
    """
    before, body, after = split_block(text, begin, end)
    if body is None:
        return text
    middle = body if (keep_body and body.strip()) else ""
    return _splice(before, middle, after)


def merge_h2_sections(base: str, *parts: str, todo: str = None) -> str:
    """按二级标题合并预设内容，只填空缺、不覆盖已有正文。

    结果由 base 的前言与 base 的各个二级小节组成，顺序与正文原样保留。
    某个小节在 parts 里也有同名（标题逐字相同）的节、且 base 这一节的
    正文为空或只由 TODO 占位行组成时，用 parts 的正文替换它；否则 base
    正文一个字符都不动，绝不追加 parts 内容。parts 里 base 没有的小节与
    parts 的前言都丢弃。没有 parts 时结果就是 base 本身。

    参数：base  —— 底稿（通常是 kit/agents/conventions.md）
    参数：parts —— 若干预设片段；同名小节以先出现的为准
    参数：todo  —— 该语言的「待填写」占位行；None 时用中文底稿的占位
    返回：str，合并结果
    """
    if not parts:
        return base
    # 先收集 parts 里每个标题的正文；同名标题以最先出现的为准
    replacements = {}
    for part in parts:
        _preamble, sections = _h2_sections(part)
        for title, _title_line, body, _raw in sections:
            replacements.setdefault(title, body)
    preamble, sections = _h2_sections(base)
    pieces = [preamble]
    for title, title_line, body, raw in sections:
        if title in replacements and _is_unfilled(body, todo):
            pieces.append(_replace_body(title_line, body, replacements[title]))
        else:
            pieces.append(raw)
    return "".join(pieces)


def render_template(text: str, project_name: str, docs_root: str) -> str:
    """把模板里的三个占位符替换成实际值。

    中文模板用 `{{项目名}}` / `{{文档根}}`，英文模板用等价的
    `{{PROJECT_NAME}}` / `{{DOCS_ROOT}}`；两套占位符都替换，模板不必因为
    安装器而保留另一种语言的写法。

    参数：text         —— 模板文本
    参数：project_name —— 替换 `{{项目名}}` 与 `{{PROJECT_NAME}}`
    参数：docs_root    —— 替换 `{{文档根}}` 与 `{{DOCS_ROOT}}`
    返回：str，渲染后的文本
    """
    return (text.replace("{{项目名}}", project_name)
                .replace("{{PROJECT_NAME}}", project_name)
                .replace("{{文档根}}", docs_root)
                .replace("{{DOCS_ROOT}}", docs_root))


def claude_ref_body(kit_root: str = KIT_ROOT,
                    language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """读取该语言的 CLAUDE.md 引用块正文。

    正文放在 `kit/agents/<语言>/claude-ref.md`：中文块与 `CLAUDE_REF_BODY`
    常量逐字一致，英文块是它的等义翻译。读不到时回落到中文常量，保证安装
    不会因为缺一个模板而中止。

    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 语言代码
    返回：str，引用块正文（未渲染）
    """
    rel = kit_source_path("kit/agents/claude-ref.md", language)
    path = os.path.join(kit_root, *rel.split("/"))
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeError):
        return CLAUDE_REF_BODY


def build_conventions(presets, kit_root: str = KIT_ROOT,
                      language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """用约定底稿与各预设的约定片段生成项目约定正文（未渲染）。

    底稿与片段都按语言从套件源取：中文在 `kit/agents/zh/` 与
    `kit/presets/<名>/zh/`，英文在对应的 `en/` 子树。

    参数：presets  —— 预设名序列，按顺序合并
    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 语言代码，默认中文
    返回：str，合并后的约定正文
    """
    base_rel = kit_source_path("kit/agents/conventions.md", language)
    base = _read_text(os.path.join(kit_root, *base_rel.split("/")))
    fragments = []
    for name in presets:
        rel = kit_source_path("kit/presets/%s/conventions.md" % name, language)
        fragments.append(_read_text(os.path.join(kit_root, *rel.split("/"))))
    return merge_h2_sections(base, *fragments,
                             todo=messages.t("install.todo", language))


def build_claude_skeleton(presets, kit_root: str = KIT_ROOT,
                          language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """生成 CLAUDE.md 项目补充区的骨架（未渲染）。

    底稿是 `kit/agents/<语言>/CLAUDE.md.tmpl`；预设目录里有 `claude-extra.md`
    的，依次接在后面，之间空一行。没有附加内容时原样返回底稿。

    参数：presets  —— 预设名序列
    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 语言代码，默认中文
    返回：str，未渲染的补充区文本
    """
    tmpl_rel = kit_source_path("kit/agents/CLAUDE.md.tmpl", language)
    text = _read_text(os.path.join(kit_root, *tmpl_rel.split("/")))
    extras = []
    for name in presets:
        rel = kit_source_path("kit/presets/%s/claude-extra.md" % name, language)
        path = os.path.join(kit_root, *rel.split("/"))
        if os.path.isfile(path):
            extras.append(_read_text(path))
    if not extras:
        return text
    pieces = [text.rstrip("\n")] + [extra.strip("\n") for extra in extras]
    return "\n\n".join(pieces) + "\n"


def _ensure_complete_block(text, begin: str, end: str,
                           language: str = doc_common.DEFAULT_LANGUAGE) -> None:
    """检查受管块标记是否成对；首个 begin 后无 end、或块内又出现 begin 时抛错。

    `split_block` 对残缺标记的处理是「正文一直延伸到文末」，那会把项目的
    正文当成受管内容替换或删除。这里先定位**第一个** begin，只在它之后查找
    end：end 在 begin 之前（例如文件顶部有一个多余的结束标记）或根本不存在
    都算残缺；重复出现 begin 时同样只认第一个 begin 之后的 end。

    定位出「第一个 begin → 其后的 end」这段区间后，区间内若还出现 begin
    （`BEGIN+BEGIN+正文+END`、`BEGIN+正文+BEGIN+END`，或在真块前再插一个
    begin 夹住项目正文）也按标记残缺处理——否则替换或删除会吞掉这段项目
    正文。所有要改受管块的入口在 `split_block` 之前先调用本函数，失败关闭，
    让用户手工修复或删掉整块。

    参数：text  —— 要检查的文本；None（文件不存在）时直接返回
    参数：begin —— 起始标记
    参数：end   —— 结束标记
    返回：None
    异常：InstallerError —— 首个 begin 之后没有 end，或两者之间又出现 begin
    """
    if text is None:
        return
    start = text.find(begin)
    if start < 0:
        return
    body_start = start + len(begin)
    end_index = text.find(end, body_start)
    if end_index < 0 or begin in text[body_start:end_index]:
        raise InstallerError(messages.t("install.err.block_markers", language,
                                        path=begin))


def update_agents_md(existing, core_body: str, conventions_body: str, is_upgrade: bool,
                    language: str = doc_common.DEFAULT_LANGUAGE):
    """计算 AGENTS.md 的新内容；没有要写的变化时返回 None。

    文件不存在 → 核心块 + 空行 + 约定块。已有核心块 → 只替换核心块正文
    （约定块归项目，升级时不动）。约定块只在「首次安装且还没有」时写入；
    升级时不补回项目删掉的块。两个块都没有时：首次安装一起追加到末尾
    （空一行），升级返回 None。

    参数：existing         —— 现有文本；文件不存在传 None
    参数：core_body        —— 通用核心块的正文
    参数：conventions_body —— 项目约定块的正文
    参数：is_upgrade       —— True 表示重复安装（升级），False 表示首次安装
    返回：str（新的完整文本）或 None（不用写）
    异常：InstallerError —— 现有文本里的受管块标记不完整（有 begin 没有 end）
    """
    _ensure_complete_block(existing, CORE_BEGIN, CORE_END)
    _ensure_complete_block(existing, CONV_BEGIN, CONV_END)
    core_block = render_block(CORE_BEGIN, CORE_END, core_body)
    conventions_block = render_block(CONV_BEGIN, CONV_END, conventions_body)
    if existing is None:
        return core_block + "\n" + conventions_block
    _before, core, _after = split_block(existing, CORE_BEGIN, CORE_END)
    _cbefore, conventions, _cafter = split_block(existing, CONV_BEGIN, CONV_END)
    if core is None:
        if is_upgrade:
            return None
        updated = upsert_block(existing, CORE_BEGIN, CORE_END, core_body)
        if conventions is None:
            updated = upsert_block(updated, CONV_BEGIN, CONV_END, conventions_body)
        return updated
    updated = upsert_block(existing, CORE_BEGIN, CORE_END, core_body)
    if conventions is None and not is_upgrade:
        updated = upsert_block(updated, CONV_BEGIN, CONV_END, conventions_body)
    return None if updated == existing else updated


def update_claude_md(existing, claude_body: str, skeleton_body, is_upgrade: bool,
                    language: str = doc_common.DEFAULT_LANGUAGE):
    """计算 CLAUDE.md 的新内容；没有要写的变化时返回 None。

    文件不存在 → 引用块 + 空行 + skeleton_body（升级时文件被项目删了也重建）。
    有引用块 → 升级时完全不动（不读不写），首次安装只替换引用块正文。
    原文里已有 `@AGENTS.md` → None。否则首次安装把引用块插到顶部（空一行），
    升级 → None。结果与原文相同 → None。

    参数：existing      —— 现有文本；文件不存在传 None
    参数：claude_body   —— 引用块正文
    参数：skeleton_body —— 首次安装时接在引用块后面的项目补充区（未渲染）
    参数：is_upgrade    —— True 表示升级，False 表示首次安装
    返回：str（新的完整文本）或 None（不用写）
    异常：InstallerError —— 现有文本里的引用块标记不完整（有 begin 没有 end）
    """
    _ensure_complete_block(existing, CLAUDE_BEGIN, CLAUDE_END)
    ref_block = render_block(CLAUDE_BEGIN, CLAUDE_END, claude_body)
    if existing is None:
        return ref_block + "\n" + skeleton_body
    _before, ref, _after = split_block(existing, CLAUDE_BEGIN, CLAUDE_END)
    if ref is not None:
        if is_upgrade:
            return None
        updated = upsert_block(existing, CLAUDE_BEGIN, CLAUDE_END, claude_body)
        return None if updated == existing else updated
    if "@AGENTS.md" in existing:
        return None
    if is_upgrade:
        return None
    updated = ref_block + "\n" + existing
    return None if updated == existing else updated


def update_gitignore(existing, body: str, already_ignored: bool,
                     language: str = doc_common.DEFAULT_LANGUAGE):
    """计算 .gitignore 的新内容；没有要写的变化时返回 None。

    body 是渲染后的受管块正文。先取出「缺失行」：body 的非空行里、原文
    还没有逐行出现过的那些（项目已有的忽略行不重复追加）。已有受管块 →
    用缺失行替换块正文；没有缺失行 → None。没有块且（already_ignored
    或没有缺失行）→ None；否则追加受管块（空一行）。文件不存在 → 只有块。

    参数：existing        —— 现有文本；文件不存在传 None
    参数：body            —— 渲染后的受管块正文
    参数：already_ignored —— 该文件是否已被别的规则忽略
    返回：str（新的完整文本）或 None（不用写）
    异常：InstallerError —— 现有文本里的受管块标记不完整（有 begin 没有 end）
    """
    _ensure_complete_block(existing, GIT_BEGIN, GIT_END)
    if existing is None:
        existing = ""
    existing_lines = existing.splitlines()
    missing = [line for line in body.splitlines() if line.strip() and line not in existing_lines]
    _before, block, _after = split_block(existing, GIT_BEGIN, GIT_END)
    if block is not None:
        if not missing:
            return None
        updated = upsert_block(existing, GIT_BEGIN, GIT_END, "\n".join(missing))
        return None if updated == existing else updated
    if already_ignored or not missing:
        return None
    updated = upsert_block(existing, GIT_BEGIN, GIT_END, "\n".join(missing))
    return None if updated == existing else updated


def detect_project_name(target: str) -> str:
    """识别项目名：git 仓库根取远端 origin 地址的最后一段，否则用目录名。

    只有 target 本身是仓库根（`git rev-parse --show-toplevel` 与它相同）
    才看远端地址；不是仓库、不是仓库根、没有 origin、不是 git 地址，或
    两条 git 命令无法执行（例如没装 git），一律回落到目录名。

    参数：target —— 目标目录
    返回：str，项目名
    """
    directory_name = os.path.basename(os.path.normpath(os.path.abspath(target)))
    toplevel = _git_stdout(target, "rev-parse", "--show-toplevel")
    if not toplevel:
        return directory_name
    if os.path.realpath(toplevel) != os.path.realpath(os.path.abspath(target)):
        return directory_name
    url = _git_stdout(target, "config", "--get", "remote.origin.url")
    if not url:
        return directory_name
    name = re.split(r"[/:]", url.rstrip("/"))[-1]
    if name.endswith(".git"):
        name = name[:-4]
    return name or directory_name


def sha256_file(path: str, language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """计算文件内容的 SHA-256，返回十六进制小写摘要。

    按块读取（64 KiB），大文件也不会一次性读进内存。文件不存在、是目录、
    没有权限等读不出的情况抛 `InstallerError`，让命令行入口按退出码 2
    处理，而不是把裸 `OSError` 抛给用户。

    参数：path     —— 文件路径
    参数：language —— 错误消息的语言
    返回：str，64 个字符的十六进制摘要
    异常：InstallerError —— 文件读不出
    """
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
    except OSError as exc:
        raise InstallerError(messages.t("install.err.read_file", language,
                                        path=path, error=exc)) from exc
    return digest.hexdigest()


# 可选配合使用的 Claude Code 插件（本套件不依赖它，只做引导）。
SUPERPOWERS_PLUGIN = "superpowers@claude-plugins-official"


def superpowers_status(home: str = None) -> tuple:
    """查本机 Claude Code 是否装了 superpowers 插件。

    读 `~/.claude/plugins/installed_plugins.json`（Claude Code 的插件清单）。
    文件不存在、不是 JSON 或结构不认识时一律当作「没装」，不抛异常——安装
    器不能因为一个可选插件的信息读不到而失败。

    参数：home —— 用于测试替换的家目录；None 表示当前用户
    返回：二元组 `(是否安装, 版本号或 None)`
    """
    base = home or os.path.expanduser("~")
    path = os.path.join(base, ".claude", "plugins", "installed_plugins.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return (False, None)
    plugins = data.get("plugins") if isinstance(data, dict) else None
    entries = plugins.get(SUPERPOWERS_PLUGIN) if isinstance(plugins, dict) else None
    if not isinstance(entries, list) or not entries:
        return (False, None)
    version = None
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("version"), str):
            version = entry["version"]
            break
    return (True, version)


def superpowers_hint(home: str = None) -> str:
    """给安装收尾用的一句可选插件引导（已装报版本，没装给安装方法）。

    参数：home —— 用于测试替换的家目录；None 表示当前用户
    返回：str，一行中文提示
    """
    language = doc_common.DEFAULT_LANGUAGE
    installed, version = superpowers_status(home)
    if installed:
        return messages.t("install.deps.superpowers_installed", language,
                          version=version or "")
    return messages.t("install.deps.superpowers_missing", language,
                      plugin=SUPERPOWERS_PLUGIN)


# 可选配合使用的代码语义索引工具（Comet 也会引导安装；本套件不依赖它）。
CODEGRAPH_PACKAGE = "@colbymchenry/codegraph"


def codegraph_status() -> bool:
    """本机是否装了 CodeGraph 命令行（`codegraph` 在 PATH 上）。

    返回：bool，找得到可执行文件时为 True
    """
    return shutil.which("codegraph") is not None


def codegraph_hint() -> str:
    """未装 CodeGraph 时给的一行安装与初始化方法。

    返回：str，中文提示
    """
    return messages.t("install.deps.codegraph_missing", doc_common.DEFAULT_LANGUAGE,
                      package=CODEGRAPH_PACKAGE)


def _interactive() -> bool:
    """当前是否适合做交互问答：标准输入输出都是真实终端。

    返回：bool，可交互时为 True
    """
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (OSError, ValueError):
        return False


def _terminal_keys():
    """返回 (按键迭代器, 关闭回调)；终端不支持原始输入时返回 None。

    迭代器产出 "up" / "down" / "enter" / "cancel" / "digit:<n>"；
    POSIX 用 termios 临时切换 raw 模式，Windows 用 msvcrt.getwch。
    """
    if not _interactive():
        return None
    if os.name == "nt":
        try:
            import msvcrt
        except ImportError:
            return None

        def gen_windows():
            while True:
                char = msvcrt.getwch()
                if char in ("\r", "\n"):
                    yield "enter"
                    return
                if char == "\x03":
                    yield "cancel"
                    return
                if char in ("\x00", "\xe0"):
                    code = msvcrt.getwch()
                    if code == "H":
                        yield "up"
                    elif code == "P":
                        yield "down"
                elif char.isdigit():
                    yield "digit:" + char
        return gen_windows(), (lambda: None)
    try:
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
    except (ImportError, OSError, ValueError, AttributeError):
        return None
    try:
        tty.setraw(fd)
    except Exception:
        return None

    def gen_posix():
        while True:
            char = os.read(fd, 1).decode("utf-8", "ignore")
            if not char:
                yield "cancel"
                return
            if char in ("\r", "\n"):
                yield "enter"
                return
            if char == "\x03":
                yield "cancel"
                return
            if char == "\x1b":
                seq = os.read(fd, 2).decode("utf-8", "ignore")
                if seq == "[A":
                    yield "up"
                elif seq == "[B":
                    yield "down"
            elif char.isdigit():
                yield "digit:" + char

    def close():
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        except (OSError, termios.error):
            pass
    return gen_posix(), close


def _select_menu(title: str, options: list, default: int = 0,
                 keys=None, interactive: bool = True, out=None):
    """终端单选项菜单：↑/↓ 移动、Enter 确认、数字键直接选。

    参数：title       —— 标题文本（含操作提示）
    参数：options     —— [(value, label), ...]
    参数：default     —— 默认高亮下标
    参数：keys        —— 测试用按键序列；None 时从真实终端读取
    参数：interactive —— False 时直接返回默认值，不打印
    参数：out         —— 输出流，默认 sys.stdout
    返回：选中项的 value；Ctrl-C / EOF / 无法读取按键时返回默认值
    """
    out = out if out is not None else sys.stdout
    if not options:
        raise ValueError("options must not be empty")
    default_index = default if 0 <= default < len(options) else 0
    if not interactive:
        return options[default_index][0]
    closer = lambda: None
    if keys is None:
        source = _terminal_keys()
        if source is None:
            return options[default_index][0]
        key_iter, closer = source
    else:
        key_iter = iter(keys)
    selected = default_index
    line_count = len(options) + 1

    def draw(first):
        if not first:
            out.write("\x1b[%dA" % line_count)
        out.write("\x1b[J" + title + "\n")
        for index, (_value, label) in enumerate(options):
            prefix = "❯ " if index == selected else "  "
            out.write(prefix + label + "\n")
        out.flush()

    draw(True)
    try:
        for key in key_iter:
            if key == "enter":
                return options[selected][0]
            if key == "cancel":
                return options[default_index][0]
            if key == "up":
                selected = (selected - 1) % len(options)
            elif key == "down":
                selected = (selected + 1) % len(options)
            elif isinstance(key, str) and key.startswith("digit:"):
                try:
                    index = int(key.split(":", 1)[1]) - 1
                except ValueError:
                    continue
                if 0 <= index < len(options):
                    return options[index][0]
            draw(False)
    finally:
        closer()
    return options[default_index][0]


def _ask(question: str, default: bool, language: str = None) -> bool:
    """问一个是非问题：用菜单选择「是 / 否」，默认项高亮；取消时取默认值。

    参数：question —— 问题文本（菜单标题）
    参数：default  —— 默认选中的答案
    参数：language —— 菜单文案语言；None 用默认语言
    返回：bool，用户的选择
    """
    language = language or doc_common.DEFAULT_LANGUAGE
    options = [("yes", messages.t("install.menu.yes", language)),
               ("no", messages.t("install.menu.no", language))]
    selected = _select_menu(question, options, 0 if default else 1)
    return selected == "yes"


def _run_installer_command(argv: list, label: str, timeout: int = 300) -> bool:
    """执行一条外部安装命令并把输出回显；失败只打印原因、返回 False。

    参数：argv    —— 完整命令（第一项是可执行文件名，会自动在 PATH 里找）
    参数：label   —— 正在安装什么（用于提示）
    参数：timeout —— 最长等待秒数
    返回：bool，退出码为 0 时为 True
    """
    executable = shutil.which(argv[0])
    if not executable:
        print(messages.t("install.deps.command_missing", doc_common.DEFAULT_LANGUAGE,
                         command=argv[0]), file=sys.stderr)
        return False
    print(messages.t("install.deps.installing", doc_common.DEFAULT_LANGUAGE, label=label))
    try:
        proc = subprocess.run([executable] + argv[1:],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        print(messages.t("install.deps.install_failed", doc_common.DEFAULT_LANGUAGE,
                         error=exc), file=sys.stderr)
        return False
    output = (proc.stdout or b"").decode("utf-8", "replace").strip()
    if proc.returncode != 0:
        print(messages.t("install.deps.install_failed_code", doc_common.DEFAULT_LANGUAGE,
                         code=proc.returncode, output=output), file=sys.stderr)
        return False
    print(output or messages.t("install.deps.installed", doc_common.DEFAULT_LANGUAGE,
                               label=label))
    return True


def _offer_optional_deps(interactive: bool, assume_yes: bool,
                         language: str = None) -> None:
    """安装收尾的可选依赖引导：superpowers 与 CodeGraph。

    `assume_yes`（`--yes`）只自动安装 superpowers——它是 brainstorming 等
    工作方式的前提；CodeGraph 属可选工具，`--yes` 时也只打印安装方法。
    交互终端里逐个询问；非交互环境只打印提示，不阻塞自动化。

    参数：interactive —— 是否处于可交互终端
    参数：assume_yes  —— 是否由 `--yes` 跳过询问
    """
    language = language or doc_common.DEFAULT_LANGUAGE
    installed, _ = superpowers_status()
    if installed:
        print(superpowers_hint())
    elif assume_yes or (interactive and _ask(
            messages.t("install.deps.superpowers_prompt", language), True, language)):
        if install_superpowers():
            print(messages.t("install.deps.restart", doc_common.DEFAULT_LANGUAGE))
        else:
            print(superpowers_hint())
    else:
        print(superpowers_hint())

    if codegraph_status():
        print(messages.t("install.deps.codegraph_installed", doc_common.DEFAULT_LANGUAGE))
    elif interactive and not assume_yes and _ask(
            messages.t("install.deps.codegraph_prompt", language), False, language):
        npm = shutil.which("npm")
        if npm and _run_installer_command(
                [npm, "install", "-g", CODEGRAPH_PACKAGE], "CodeGraph CLI"):
            print(messages.t("install.deps.codegraph_ready", doc_common.DEFAULT_LANGUAGE))
        else:
            print(codegraph_hint())
    else:
        print(codegraph_hint())


def install_superpowers() -> bool:
    """用 Claude Code 的插件命令安装 superpowers。

    返回：bool，安装命令成功退出时为 True
    """
    return _run_installer_command(
        ["claude", "plugin", "install", SUPERPOWERS_PLUGIN], "superpowers", 180)


def _target_language(target: str) -> str:
    """读目标项目配置里的语言；读不到或配置损坏时按中文处理。

    安装 / 卸载的草稿本路径、残留预览等都需要语言。配置坏了不能因此中止
    这些只读判断：`load_config` 的 ConfigError 在这里吞掉，由真正的安装
    预检去报错。

    参数：target —— 目标项目根
    返回：str，语言代码（zh / en）
    """
    try:
        return doc_common.language_of(doc_common.load_config(target))
    except doc_common.ConfigError:
        return doc_common.DEFAULT_LANGUAGE


def _keeps_preview(target: str, language: str = None) -> list:
    """按当前清单预览哪些套件文件会被「保留（项目改过）」。

    只读，不写任何文件；清单损坏时返回空表，让随后的安装流程自己报错。
    源文件按语言映射取，目标路径仍是清单键。`language` 为 None 时从目标
    项目配置读取，读不到按中文。

    参数：target   —— 目标项目根
    参数：language —— 语言代码；None 表示读配置
    返回：list，相对路径（用 / 分隔）
    """
    if language is None:
        language = _target_language(target)
    try:
        manifest = load_manifest(target)
    except InstallerError:
        return []
    if not isinstance(manifest, dict):
        return []
    recorded = manifest.get("files")
    if not isinstance(recorded, dict):
        recorded = {}
    keeps = []
    for rel in kit_owned_files(language=language):
        source_rel = kit_source_path(rel, language)
        source = os.path.join(KIT_ROOT, *source_rel.split("/"))
        if not os.path.isfile(source):
            continue
        destination = os.path.join(target, *rel.split("/"))
        if decide_file_action(destination, recorded.get(rel),
                              sha256_file(source), False) == "keep":
            keeps.append(rel)
    return keeps


def kit_version(kit_root: str = KIT_ROOT,
                language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """读取套件根下 `VERSION` 文件的内容（去掉首尾空白）。

    文件不存在、读不出或不是 UTF-8 时返回「未知」，由安装器照常继续；
    版本号只用于展示，不能因为缺个文件就中止安装。

    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 「未知」的取词语言
    返回：str，版本号文本；读不到时为「未知」
    """
    path = os.path.join(kit_root, "VERSION")
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read().strip()
    except (OSError, UnicodeError):
        return messages.t("install.version.unknown", language)


def kit_source_path(rel: str, language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """把目标项目里的相对路径映射回套件源文件（按语言子树）。

    资产按语言分目录后，目标路径（清单键）保持不变，源路径多一层语言：

    - `.claude/skills/<名>/SKILL.md` → `kit/skills/<lang>/<名>/SKILL.md`
    - `kit/agents/<文件>`            → `kit/agents/<lang>/<文件>`
    - `kit/docs/<相对路径>`          → `kit/docs/<lang>/<相对路径>`
    - `kit/presets/<名>/<文件>`      → `kit/presets/<名>/<lang>/<文件>`
    - 其余（如 `tools/doc_kit/**`）原样返回。

    参数：rel      —— 目标项目里的相对路径（用 / 分隔）
    参数：language —— 语言代码，默认中文
    返回：str，套件源相对路径
    """
    if rel.startswith(".claude/skills/"):
        parts = rel.split("/")
        # 只认 .claude/skills/<名>/SKILL.md 这一种固定形状；其他路径原样返回。
        if len(parts) == 4 and parts[3] == "SKILL.md":
            return "kit/skills/%s/%s/SKILL.md" % (language, parts[2])
        return rel
    for prefix, template in (("kit/agents/", "kit/agents/%s/"),
                             ("kit/docs/", "kit/docs/%s/")):
        if rel.startswith(prefix):
            return (template % language) + rel[len(prefix):]
    if rel.startswith("kit/presets/"):
        rest = rel[len("kit/presets/"):]
        name, sep, tail = rest.partition("/")
        if sep and tail:
            return "kit/presets/%s/%s/%s" % (name, language, tail)
    return rel


def kit_owned_files(kit_root: str = KIT_ROOT,
                    language: str = doc_common.DEFAULT_LANGUAGE) -> list:
    """列出套件拥有、要复制进项目的文件（相对套件根、用 / 分隔、已排序）。

    范围是 `tools/doc_kit/` 下的全部文件，加上 `SKILLS` 各自的
    `.claude/skills/<名>/SKILL.md`。skills 的源文件在 `kit/skills/<语言>/`
    下，用 `kit_source_path()` 映射；目标项目里的路径不因语言变化。
    跳过 `__pycache__` 目录、`*.pyc`、清单 `kit_manifest.json` 与基线
    `lint_baseline.json`——前两类是缓存，后两个是安装产物或与项目相关，
    都不该从套件原样复制。

    不包含 `kit/agents`、`kit/docs` 这类骨架模板源：它们不直接复制进项目
    （骨架只补缺失、升级不覆盖，约定块与 CLAUDE.md 项目补充区归项目），
    登记哈希既没有用途，反而会让升级误报「项目改过」。

    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 语言代码，默认中文（决定 skills 的源子树）
    返回：list[str]，套件拥有的目标相对路径（已排序）
    """
    tools_dir = os.path.join(kit_root, "tools", "doc_kit")
    owned = []
    for folder, dirs, names in os.walk(tools_dir):
        dirs[:] = [name for name in dirs if name != "__pycache__"]
        for name in names:
            if name.endswith(".pyc") or name in _UNOWNED_TOOL_FILES:
                continue
            path = os.path.join(folder, name)
            owned.append(os.path.relpath(path, kit_root).replace(os.sep, "/"))
    for name in SKILLS:
        target_rel = ".claude/skills/%s/SKILL.md" % name
        source_rel = kit_source_path(target_rel, language)
        if os.path.isfile(os.path.join(kit_root, *source_rel.split("/"))):
            owned.append(target_rel)
    return sorted(owned)


def missing_kit_files(kit_root: str = KIT_ROOT,
                      language: str = doc_common.DEFAULT_LANGUAGE) -> list:
    """对照固定必备清单，列出套件里缺失的文件（相对套件根、已排序）。

    必须对照一张写死的清单，不能拿 `kit_owned_files()` 的结果去比：那个
    函数只列已经存在的文件，缺掉的脚本靠它发现不了。必备项是
    `tools/doc_kit/` 下的六个脚本与配置、`SKILLS` 七个 SKILL.md、
    `kit/agents` 的四个模板源、`kit/docs` 下该语言骨架清单列出的全部骨架
    文件，以及 `kit/presets/` 下的预设片段（每个预设的 `conventions.md`
    必备，`claude-extra.md` / `check-rules.md` 存在即必备）。
    套件完整时返回空列表；返回值是**真实源路径**（已按语言映射）。

    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 语言代码，默认中文
    返回：list[str]，缺失源文件的相对路径（已排序）；完整时为 []
    """
    required = ["tools/doc_kit/" + name for name in _REQUIRED_TOOL_FILES]
    required += [".claude/skills/%s/SKILL.md" % name for name in SKILLS]
    required += ["kit/agents/" + name for name in _REQUIRED_AGENT_FILES]
    required += ["kit/docs/" + rel for rel in doc_common.skeleton_files(language)]
    # 预设片段：conventions.md 是每个预设必备；claude-extra.md 与 check-rules.md
    # 是可选片段，套件里存在就必须完整（少一个会让构建结果悄悄变样）。
    for name in PRESETS:
        required.append("kit/presets/%s/conventions.md" % name)
        for optional in ("claude-extra.md", "check-rules.md"):
            target_rel = "kit/presets/%s/%s" % (name, optional)
            source_rel = kit_source_path(target_rel, language)
            if os.path.isfile(os.path.join(kit_root, *source_rel.split("/"))):
                required.append(target_rel)
    missing = []
    for rel in required:
        source_rel = kit_source_path(rel, language)
        if not os.path.isfile(os.path.join(kit_root, *source_rel.split("/"))):
            missing.append(source_rel)
    return sorted(missing)


def decide_file_action(target_path: str, recorded, new_hash: str, force: bool) -> str:
    """决定套件文件在目标项目里的处置方式：覆盖（copy）、跳过（skip）或保留（keep）。

    判断顺序（第一个成立的结果就是答案）：
    1. 目标不存在 → copy；
    2. 目标内容已等于套件里的新内容 → skip；
    3. `force` 为真 → copy（--force 覆盖项目改过的文件）；
    4. `recorded` 是 None（清单没登记过）→ keep，不碰来路不明的文件；
    5. 目标内容等于清单登记的哈希（上次装的、没改过）→ copy，随之升级；
    6. 否则（项目改过）→ keep，保留项目的修改并给出警告。

    目标存在时只计算一次当前内容的哈希。

    参数：target_path —— 目标文件路径
    参数：recorded    —— 清单里登记的哈希；None 表示没登记过
    参数：new_hash    —— 套件里新文件的哈希
    参数：force       —— 是否允许覆盖项目改过的文件
    返回：str，"copy" / "skip" / "keep" 之一
    """
    if not os.path.exists(target_path):
        return "copy"
    current = sha256_file(target_path)
    if current == new_hash:
        return "skip"
    if force:
        return "copy"
    if recorded is None:
        return "keep"
    if current == recorded:
        return "copy"
    return "keep"


class InstallerError(Exception):
    """安装器无法继续时抛出的错误；消息可以直接展示给用户。

    命令行入口捕获它并打印消息、以退出码 2 结束。
    预检没过，或者中途没法再继续时使用。
    """


class SettingsError(InstallerError):
    """设置文件读不出来、不是严格 JSON，或结构无法合并时抛出的错误。

    安装器带着它中止（退出码 2），设置文件一个字节都不动。它继承
    `InstallerError`，命令行入口可以用同一个 `except` 统一处理。
    """


class Plan:
    """一次安装或卸载的全部动作：先记录下来，最后统一执行。

    安装器先把要做的每件事都算清楚（复制、替换、保留、跳过），放进这个
    对象；预检不过时一个执行函数都不会被调用，所以项目文件一个都不会被
    写。`--dry-run` 也只是算完、打印表格，不调用 `run()`。

    属性：items —— [(动作说明, 相对路径, 类别, 执行函数或 None)]，按加入顺序
    """

    def __init__(self):
        """创建一个空的动作清单。"""
        self.items = []  # 按加入顺序保存的动作元组

    def add(self, action: str, rel: str, category: str, apply=None) -> None:
        """记录一个动作。

        参数：action   —— 动作说明，写进计划表的第一列（如「新增」「保留」）
        参数：rel      —— 相对项目根的路径，写进计划表的第二列
        参数：category —— 动作类别，只有 add / replace / keep / skip 四种
        参数：apply    —— 真正执行这个动作的函数；None 表示只记录不执行
        返回：None
        """
        self.items.append((action, rel, category, apply))

    def run(self) -> None:
        """按加入顺序调用所有非 None 的执行函数。

        返回：None
        """
        for _action, _rel, _category, apply in self.items:
            if apply is not None:
                apply()

    def count(self, category: str) -> int:
        """统计某一类动作的条数。

        参数：category —— 动作类别（add / replace / keep / skip）
        返回：int，该类别在清单里的条数
        """
        return sum(1 for _action, _rel, item_category, _apply in self.items
                   if item_category == category)

    def rels(self, category: str) -> list:
        """列出某一类动作的相对路径，保持加入顺序。

        参数：category —— 动作类别（add / replace / keep / skip）
        返回：list，该类别动作的相对路径
        """
        return [rel for _action, rel, item_category, _apply in self.items
                if item_category == category]

    def table(self) -> str:
        """把动作清单渲染成计划表：每行「动作 + 空格 + 路径」。

        动作按显示宽度补空格到 14 列，路径因此对齐在同一列。显示宽度用
        `_display_width` 计算：码点大于 U+2E7F 的字符（中日韩文字等）算
        2 列，其余算 1 列。

        返回：str，多行文本（行之间用 \\n 分隔），没有动作时是空串
        """
        lines = []
        for action, rel, _category, _apply in self.items:
            lines.append(_action_line(action, rel))
        return "\n".join(lines)


def _action_line(action: str, rel: str) -> str:
    """把「动作 + 路径」排成一行，动作按显示宽度补到 14 列。

    安装与卸载共用同一种排版，让两张表里的路径对齐在同一列。

    参数：action —— 动作说明（如「新增」「保留」「删除」）
    参数：rel    —— 相对项目根的路径
    返回：str，单行文本；动作超过 14 列时不再补空格
    """
    padding = " " * max(0, 14 - _display_width(action))  # 补到 14 列；超长动作不再补
    return action + padding + " " + rel


def _display_width(text: str) -> int:
    """按终端显示宽度数一个字符串占几列。

    码点大于 U+2E7F 的字符（中日韩文字、全角符号等）按 2 列计，其余按
    1 列计。这是计划表对齐用的近似规则，不追求完整的 East Asian Width。

    参数：text —— 要度量的字符串
    返回：int，显示宽度
    """
    return sum(2 if ord(ch) > 0x2E7F else 1 for ch in text)


def validate_docs_root(docs_root: str, language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """校验并规范化文档根的相对路径写法。

    先把反斜杠换成 `/`，再去掉结尾的一个 `/`；然后要求结果非空、不带
    Windows 盘符（`C:` 之类，归一化后仍能被 `ntpath.join` 当成绝对路径）、
    不以 `/` 开头，且按 `/` 拆开后每一段都不是空串、不是 `.`、也不是 `..`。
    合法的写法原样返回（只做了上面两种替换），否则抛 `InstallerError`，
    消息以「文档根」开头。

    参数：docs_root —— 用户给出的文档根（相对项目根）
    返回：str，规范化后的相对路径（如 `文档/设计`）
    异常：InstallerError —— 路径为空、带盘符、是绝对路径或含 `.` / `..` / 空段
    """
    normalized = docs_root.replace("\\", "/")  # Windows 风格分隔符统一成 /
    if normalized.endswith("/"):
        normalized = normalized[:-1]  # 只去掉结尾的一个 /
    parts = normalized.split("/")
    if (not normalized or ntpath.splitdrive(normalized)[0]
            or normalized.startswith("/")
            or any(part in ("", ".", "..") for part in parts)):
        raise InstallerError(messages.t("install.err.docs_root_invalid", language,
                                       value=docs_root))
    return normalized


def resolve_options(args, manifest) -> dict:
    """合成这次安装真正生效的选项。

    优先级：命令行给了的以命令行为准；没给的沿用清单里上次记录的选择；
    首次安装（没有清单）用默认值——文档根 `docs/开发文档`、不装预设、
    钩子开、写 `project` 设置文件、壳形式（python_cmd 为 None）。

    `--preset` 按逗号拆开、去掉首尾空白、丢掉空项；单独一个 `none`
    表示不装预设（空元组）。不认识的预设名抛 `InstallerError`。
    `--python-cmd auto` 表示回到壳形式（None）；显式给出的命令先 strip，
    空串抛 `InstallerError`（不能让 `doc_hooks.hook_settings` 抛 ValueError
    时把 traceback 泄漏出去）。升级时命令行给的文档根与清单里的不一致，
    也抛 `InstallerError`（消息以「文档根」开头）。清单里的 `hooks` 三个
    字段同样逐项校验：`enabled` 必须是布尔值，`settings` 必须是 project /
    local，`python_cmd` 必须是字符串或 None、去空白后不能为空；非法值抛
    以「套件清单」开头的 `InstallerError`。

    参数：args     —— `parse_args` 返回的命名空间（选项没给时是 None）
    参数：manifest —— 目标项目现有的套件清单；None 表示首次安装
    返回：dict，键为 language / docs_root / presets / hooks / settings / python_cmd
    异常：InstallerError —— 预设名未知、文档根不合法或升级时换了文档根、
                           显式给出的 python_cmd 是空串、清单字段类型不对
    """
    if manifest is None:
        manifest = {}
    # 消息语言：清单/命令行里已有合法语言时先用它，后面 resolve 出最终值再统一。
    recorded_language = manifest.get("language")
    cli_language = getattr(args, "language", None)
    msg_lang = (recorded_language if recorded_language in doc_common.LANGUAGES
                else cli_language if cli_language in doc_common.LANGUAGES
                else doc_common.DEFAULT_LANGUAGE)
    if not isinstance(manifest, dict):
        raise InstallerError(messages.t("install.err.manifest_not_object", msg_lang))
    recorded_hooks = manifest.get("hooks")  # 清单里的钩子三个选择；缺省当空对象
    if recorded_hooks is None:
        recorded_hooks = {}
    elif not isinstance(recorded_hooks, dict):
        raise InstallerError(messages.t("install.err.manifest_hooks_type", msg_lang))
    # 清单是用户可能手改过的文件：三个字段逐项校验，不能等取值时抛 KeyError
    # 或把类型不对的值写进设置文件。
    if "enabled" in recorded_hooks and not isinstance(recorded_hooks["enabled"], bool):
        raise InstallerError(messages.t("install.err.manifest_hooks_enabled_type",
                                        msg_lang, value=recorded_hooks["enabled"]))
    if "settings" in recorded_hooks:
        # 先判类型再查集合：[] / {} 是合法的 JSON，但不能当字典的键。
        settings_value = recorded_hooks["settings"]
        if not isinstance(settings_value, str) or settings_value not in SETTINGS_FILES:
            raise InstallerError(messages.t("install.err.manifest_hooks_settings_type",
                                            msg_lang, value=settings_value))
    recorded_python_cmd = recorded_hooks.get("python_cmd")
    if recorded_python_cmd is not None:
        if not isinstance(recorded_python_cmd, str):
            raise InstallerError(messages.t("install.err.manifest_hooks_python_cmd_type",
                                            msg_lang, value=recorded_python_cmd))
        recorded_python_cmd = recorded_python_cmd.strip()
        if not recorded_python_cmd:
            raise InstallerError(messages.t(
                "install.err.manifest_hooks_python_cmd_empty", msg_lang))
    recorded_docs = manifest.get("docs_root")  # 清单里的文档根；None 表示首次安装
    if recorded_docs is not None and not isinstance(recorded_docs, str):
        raise InstallerError(messages.t("install.err.manifest_docs_root_type", msg_lang))

    # 语言：命令行 > 清单 > 默认（中文）。非法值一律中止，不能把未知语言
    # 写进清单或配置——后面的资产映射与骨架清单都会因此错位。
    if cli_language is not None:
        if cli_language not in doc_common.LANGUAGES:
            raise InstallerError(messages.t(
                "install.err.unknown_language", msg_lang, value=cli_language,
                names=messages.t("install.list_separator", msg_lang).join(
                    doc_common.LANGUAGES)))
        language = cli_language
    elif recorded_language is None:
        language = doc_common.DEFAULT_LANGUAGE
    elif recorded_language in doc_common.LANGUAGES:
        language = recorded_language
    else:
        raise InstallerError(messages.t("install.err.manifest_language",
                                        doc_common.DEFAULT_LANGUAGE, value=recorded_language))
    lang = language  # 本函数内的简写：错误消息都按最终语言取词

    # 文档根：命令行优先；升级时不允许换成别的文档根。
    cli_docs = getattr(args, "docs_root", None)
    if cli_docs is not None:
        docs_root = validate_docs_root(cli_docs, language)
        if (recorded_docs is not None
                and validate_docs_root(recorded_docs, language) != docs_root
                and not getattr(args, "migrate_docs_root", False)):
            raise InstallerError(messages.t("install.err.docs_root_recorded_mismatch", lang,
                                            docs_root=docs_root, recorded=recorded_docs))
    elif recorded_docs is not None:
        docs_root = validate_docs_root(recorded_docs, language)
    else:
        # 首次安装：文档根跟随语言默认值（中文 docs/开发文档，英文 docs）。
        docs_root = validate_docs_root(doc_common.profile(language)["docs_root"])

    # 预设：命令行优先；`none` 表示一个都不装。
    if getattr(args, "preset", None) is not None:
        names = [name.strip() for name in args.preset.split(",") if name.strip()]
        if names == ["none"]:
            presets = ()
        else:
            for name in names:
                if name not in PRESETS:
                    raise InstallerError(messages.t(
                        "install.err.unknown_preset", lang, name=name,
                        names=messages.t("install.list_separator", lang).join(PRESETS)))
            presets = tuple(names)
    elif "presets" in manifest:
        recorded_presets = manifest["presets"]
        if not isinstance(recorded_presets, (list, tuple)):
            raise InstallerError(messages.t("install.err.manifest_presets_type", lang))
        for name in recorded_presets:
            if not isinstance(name, str) or name not in PRESETS:
                raise InstallerError(messages.t(
                    "install.err.bad_preset", lang, value=repr(name),
                    names=messages.t("install.list_separator", lang).join(PRESETS)))
        presets = tuple(recorded_presets)
    else:
        # 首次安装默认不装预设：预设里的 C/C++ 注释模板、Windows/PowerShell
        # 平台规范只适合对应类型的项目，盲装会给所有新项目带上错误内容。
        # 由 doc-kit-init 按仓库证据询问后再决定，或命令行显式 --preset。
        presets = ()

    # 钩子开关：清单里用布尔值记录，命令行用 on / off。
    if getattr(args, "hooks", None) is not None:
        hooks = args.hooks
    else:
        hooks = "on" if recorded_hooks.get("enabled", True) else "off"

    # 设置文件：命令行优先，其次清单，最后默认 project。
    settings = (getattr(args, "settings", None) or recorded_hooks.get("settings")
                or "project")

    # 解释器：None 沿用清单；auto（允许首尾空白）回到壳形式；其余去掉首尾空白后使用。
    cli_python_cmd = getattr(args, "python_cmd", None)
    if cli_python_cmd is None:
        python_cmd = recorded_python_cmd  # 已校验并去掉首尾空白；None 表示壳形式
    else:
        python_cmd = cli_python_cmd.strip()
        if python_cmd == "auto":
            python_cmd = None
        elif not python_cmd:
            raise InstallerError(messages.t("install.err.python_cmd_empty", lang))
    return {"language": language, "docs_root": docs_root, "presets": presets,
            "hooks": hooks, "settings": settings, "python_cmd": python_cmd}


def check_python(version_info=sys.version_info,
                 language: str = doc_common.DEFAULT_LANGUAGE) -> str | None:
    """检查 Python 版本是否达到安装器要求（3.8）。

    参数：version_info —— 版本号序列（默认 `sys.version_info`，测试可传元组）
    参数：language     —— 说明文字的语言
    返回：str，低于 3.8 时是一句可以直接展示给用户的说明；版本足够时是 None
    """
    major, minor = version_info[0], version_info[1]
    if (major, minor) < (3, 8):
        return messages.t("install.python.too_old", language, major=major, minor=minor)
    return None


def _normalize_argv(argv: list) -> list:
    """把 pip 入口的子命令写法归一成安装器自己的选项写法。

    `doc-kit init` 与 `doc-kit upgrade` 都等价于「在目标项目里原地安装 /
    升级」，也就是不带任何子命令时 `--target .` 的默认行为，因此直接把
    子命令词丢掉；`doc-kit uninstall` 换成 `--uninstall` 开关。其它词
    （包括 `--help`、未知子命令）原样保留，交给 argparse 判定。

    参数：argv —— 命令行参数列表（已去掉程序名）
    返回：list，可交给 `parse_args` 的参数列表
    """
    if not argv:
        return []
    first = argv[0]
    if first in ("init", "upgrade"):
        return list(argv[1:])
    if first == "uninstall":
        return ["--uninstall"] + list(argv[1:])
    return list(argv)


def parse_args(argv=None) -> argparse.Namespace:
    """解析安装器的命令行参数。

    选项没给时，除 `--target` 默认 `.` 外一律是 None，由
    `resolve_options` 再结合清单决定最终取值。`--hooks` 与 `--settings`
    用 `choices` 限制取值，不合法时 argparse 自己打印用法并以退出码 2
    结束。`--uninstall` 是布尔开关：给了就走卸载流程。

    参数：argv —— 参数列表；None 表示读 `sys.argv[1:]`
    返回：argparse.Namespace，带 target / docs_root / preset / hooks /
          settings / python_cmd / force / dry_run / uninstall 属性
    """
    language = doc_common.DEFAULT_LANGUAGE
    parser = argparse.ArgumentParser(
        prog="doc-kit",
        description=messages.t("install.cli.description", language))
    parser.add_argument("--target", default=".",
                        help=messages.t("install.cli.target_help", language))
    parser.add_argument("--language", choices=doc_common.LANGUAGES,
                        help=messages.t("install.cli.language_help", language))
    parser.add_argument("--docs-root",
                        help=messages.t("install.cli.docs_root_help", language))
    parser.add_argument("--preset",
                        help=messages.t("install.cli.preset_help", language))
    parser.add_argument("--hooks", choices=("on", "off"),
                        help=messages.t("install.cli.hooks_help", language))
    parser.add_argument("--settings", choices=("project", "local"),
                        help=messages.t("install.cli.settings_help", language))
    parser.add_argument("--python-cmd",
                        help=messages.t("install.cli.python_cmd_help", language))
    parser.add_argument("--force", action="store_true",
                        help=messages.t("install.cli.force_help", language))
    parser.add_argument("--dry-run", action="store_true",
                        help=messages.t("install.cli.dry_run_help", language))
    parser.add_argument("--json", action="store_true",
                        help=messages.t("install.cli.json_help", language))
    parser.add_argument("--prune", action="store_true",
                        help=messages.t("install.cli.prune_help", language))
    parser.add_argument("--migrate-docs-root", action="store_true",
                        help=messages.t("install.cli.migrate_help", language))
    parser.add_argument("--uninstall", action="store_true",
                        help=messages.t("install.cli.uninstall_help", language))
    parser.add_argument("--yes", action="store_true",
                        help=messages.t("install.cli.yes_help", language))
    return parser.parse_args(argv)


def merged_config(existing, docs_root: str, language: str = None) -> dict:
    """把项目现有配置合并到「按文档根调整后的默认配置」上，返回完整配置。

    先确定实际文档根：`existing` 是字典且带 `docs_root` 时以它为准（与最终
    写进 config.json 的值一致），否则用传入的 `docs_root`。再取一份默认配置，
    把 `docs_root` 与 `guard.ignore` 里代表文档根的那一项换成实际值（其余
    两项不动）。`existing` 不是 None 时用 `doc_common.deep_merge` 以它为覆盖
    合并：只补缺失的键，已有的值不动。合并之后再修正一次 `guard.ignore`：
    项目只改了 `docs_root`、忽略列表还留着旧文档根的 `旧根/**` 时，把它替换
    成 `实际文档根/**`，其余条目（包括项目自己加的）原样保留。

    参数：existing  —— 项目现有的配置字典；None 表示新项目
    参数：docs_root —— 没有现成配置时使用的文档根
    参数：language  —— 本次安装的目标语言；配置里的 language 最终固定为它
    返回：dict，可直接写入 config.json 的完整配置
    """
    # 默认值必须按目标语言取：英文项目若拿中文默认值，M02 会全量误报、
    # 钩子关键词永不触发。升级时如果语言变了，existing 里那些仍是旧语言
    # 默认值的键要换成新语言的默认值；项目自己改过的键保持不动。
    # 没显式给语言时沿用现有配置（直接调用本函数、不带安装选项的场景）；
    # 显式给出（安装器 --language）时以它为准。
    old_language = doc_common.language_of(existing if isinstance(existing, dict) else {})
    language = language or old_language
    default_docs_root = doc_common.profile(language)["docs_root"]
    if isinstance(existing, dict):
        effective_docs_root = existing.get("docs_root", docs_root)
        old_docs_root = existing.get("docs_root")  # 现有配置记录的文档根，用来找漂移的忽略项
        if not isinstance(old_docs_root, str) or not old_docs_root:
            old_docs_root = default_docs_root
    else:
        effective_docs_root = docs_root
        old_docs_root = default_docs_root
    cfg = doc_common.default_config(language)
    cfg["docs_root"] = effective_docs_root
    default_pattern = default_docs_root + "/**"
    cfg["guard"]["ignore"] = ([effective_docs_root + "/**"]
                              + [pattern for pattern in cfg["guard"]["ignore"]
                                 if pattern != default_pattern])
    if existing is not None:
        if old_language != language:
            existing = _refresh_language_defaults(existing, old_language, language)
        cfg = doc_common.deep_merge(cfg, existing)
    cfg["language"] = language   # 语言是本次安装的选择，不能被旧配置覆盖
    _follow_effective_docs_root_in_ignore(cfg, effective_docs_root, old_docs_root, language)
    return cfg


def _refresh_language_defaults(existing: dict, old_language: str,
                               new_language: str) -> dict:
    """把配置里仍等于旧语言默认值的键换成新语言的默认值。

    升级并切换语言时，existing 里的关键词、章节名等多半就是上次安装写下的
    旧语言默认值；直接 deep_merge 会让英文项目继续用中文关键词，M02 与钩子
    关键词都会失效。这里只替换「值恰好等于旧默认值」的键，项目自己改过的
    值原样保留；docs_root 与 guard.ignore 由调用方单独处理，不在这里动。

    参数：existing     —— 项目现有配置（不会被修改，返回浅拷贝树）
    参数：old_language —— existing 对应的语言
    参数：new_language —— 目标语言
    返回：dict，替换过语言默认值的配置
    """
    old = doc_common.default_config(old_language)
    new = doc_common.default_config(new_language)

    def walk(old_node, new_node, value, path=()):
        if isinstance(value, dict) and isinstance(old_node, dict) and isinstance(new_node, dict):
            result = {}
            for key, item in value.items():
                # docs_root 由调用方保证不随语言改变；guard.ignore 里含文档根
                # 与项目自定义模式，也不能按语言默认值刷新。其余键（包括
                # guard.temp_keywords / context_keywords）按默认值三路合并。
                if ((not path and key == "docs_root")
                        or (path == ("guard",) and key == "ignore")
                        or key not in old_node or key not in new_node):
                    result[key] = item
                else:
                    result[key] = walk(old_node[key], new_node[key], item,
                                       path + (key,))
            return result
        # 列表/标量：只有与旧默认值完全一致才替换，项目改过就保留。
        if value == old_node:
            return copy.deepcopy(new_node)
        return value

    return walk(old, new, existing)


def _follow_effective_docs_root_in_ignore(cfg: dict, effective_docs_root: str,
                                          old_docs_root: str,
                                          language: str = doc_common.DEFAULT_LANGUAGE) -> None:
    """把 `guard.ignore` 里指向旧文档根的 `旧根/**` 改成实际文档根，其余条目保留。

    `docs_root` 与忽略列表可能来自两次不同的修改：项目把 `docs_root` 改了，
    列表里还留着安装时写下的旧模式。这里只替换与 `old_docs_root + "/**"`
    或该语言默认文档根 `/**` 完全相同的条目；替换后去重（保留首次出现的
    位置），项目自己加的其它忽略模式一个都不动。`guard` / `ignore` 结构
    不符合预期时原样跳过。

    参数：cfg                 —— 合并后的配置（原地修改 guard.ignore）
    参数：effective_docs_root —— 本次实际使用的文档根
    参数：old_docs_root       —— 现有配置记录的文档根（用来识别旧模式）
    参数：language            —— 语言代码，决定「默认文档根」是哪一条
    返回：None
    """
    guard = cfg.get("guard")
    if not isinstance(guard, dict):
        return
    ignore = guard.get("ignore")
    if not isinstance(ignore, list):
        return
    stale = {old_docs_root + "/**",
             doc_common.profile(language)["docs_root"] + "/**"}
    new_pattern = effective_docs_root + "/**"
    updated = []
    for pattern in ignore:
        if pattern in stale:
            pattern = new_pattern
        if pattern not in updated:  # 替换后可能与已有条目重复：保留第一次出现
            updated.append(pattern)
    guard["ignore"] = updated


_HEX64_RE = re.compile(r"[0-9a-fA-F]{64}")  # 清单里文件哈希的合法形状（SHA-256 十六进制）


def _normalize_manifest_files(files: dict) -> dict:
    """校验清单 `files` 的值：只认 64 位十六进制哈希，其余视为「未登记」（None）。

    清单是项目里可能被手改过的文件。值不是合法哈希（比如类型不对、长度
    不对、不是十六进制）时不能拿来跟当前内容比较——那只会让「项目改过」
    的判断失真。合法的哈希统一转成小写（sha256_file 的输出格式），非法值
    变成 None，下游按「清单没登记过」处理（升级时保留、不覆盖）。

    参数：files —— 清单里的 `files` 字典（键是相对路径，值应为哈希）
    返回：dict，新的字典，值均为小写 64 位十六进制字符串或 None
    """
    normalized = {}
    for rel, value in files.items():
        if isinstance(value, str) and _HEX64_RE.fullmatch(value):
            normalized[rel] = value.lower()
        else:
            normalized[rel] = None
    return normalized


def load_manifest(target: str, language: str = doc_common.DEFAULT_LANGUAGE):
    """读取目标项目里的套件清单（`tools/doc_kit/kit_manifest.json`）。

    文件不存在 → None（首次安装）。文件存在时按 UTF-8 读（`utf-8-sig`
    会自动吞掉开头的 BOM，与 `read_settings` 一致）、用 `json.loads`
    解析；读不出、不是 JSON、顶层不是对象、`files` 不是对象都抛
    `InstallerError`（消息以「套件清单」开头），由安装器中止——清单坏了
    就分不清哪些文件是套件装的，继续安装会覆盖项目内容。`files` 的值还要
    逐个校验：不是 64 位十六进制哈希的视为未登记（None），合法哈希转小写，
    见 `_normalize_manifest_files`。

    参数：target   —— 目标项目根
    参数：language —— 错误消息的语言
    返回：dict（清单对象，files 已规范化）或 None（还没有清单）
    异常：InstallerError —— 清单读不出或结构不对
    """
    path = os.path.join(target, *MANIFEST.split("/"))
    try:
        with open(path, encoding="utf-8-sig") as handle:
            text = handle.read()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError) as exc:
        raise InstallerError(messages.t("install.err.manifest_read_failed", language,
                                        path=path, error=exc)) from exc
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise InstallerError(messages.t("install.err.manifest_bad_json", language,
                                        path=path, error=exc)) from exc
    if not isinstance(data, dict):
        raise InstallerError(messages.t("install.err.manifest_not_object_at", language,
                                        path=path, type=type(data).__name__))
    if not isinstance(data.get("files"), dict):
        raise InstallerError(messages.t("install.err.manifest_files_type", language, path=path))
    data["files"] = _normalize_manifest_files(data["files"])
    return data


def draft_already_ignored(target: str, draft_rel: str) -> bool:
    """判断草稿本是否已经被目标项目的 git 忽略规则覆盖。

    用 `git -C target check-ignore -q -- <草稿本路径>` 查询：退出码 0 表示
    命中了某条忽略规则。其他退出码（1 表示没命中，128 表示不是仓库）、
    目标不是 git 仓库、系统没有 git（OSError）一律返回 False，由调用方按
    「还没有被忽略」处理，不抛异常。

    参数：target    —— 目标项目根
    参数：draft_rel —— 草稿本相对项目根的路径（用 / 分隔）
    返回：bool，已被 git 忽略时为 True
    """
    try:
        proc = subprocess.run(["git", "-C", target, "check-ignore", "-q", "--", draft_rel],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return proc.returncode == 0


def find_git_bash() -> str | None:
    """找出 Windows 上可用的 Git Bash。

    先看环境变量 `CLAUDE_CODE_GIT_BASH_PATH`：它指向一个存在的文件时直接
    用它；POSIX 上还要求文件带可执行位（`os.access(..., os.X_OK)`），
    Windows 上只看文件是否存在（可执行位在那里没有意义）。不满足时在
    PATH 里找 `bash`（`shutil.which` 会给出绝对路径）。两者都没有时返回
    None。

    返回：str | None，bash 的路径；找不到时为 None
    """
    configured = os.environ.get("CLAUDE_CODE_GIT_BASH_PATH")
    if configured and os.path.isfile(configured):
        if os.name == "nt" or os.access(configured, os.X_OK):
            return configured
    return shutil.which("bash")


def _default_shell():
    """求本机 shell form 钩子要用的 shell 程序。

    Windows 上用 `find_git_bash()`；其他平台用 sh 的绝对路径——先
    `shutil.which("sh")`，找不到再用 `/bin/sh`（安装器自己的 PATH 可能很短，
    不能只靠它）。找不到时返回 None 或空串。

    返回：str | None，shell 程序路径
    """
    if os.name == "nt":
        return find_git_bash()
    return shutil.which("sh") or "/bin/sh"


def _missing_shell_reason(language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """构造「找不到 shell」时的失败原因，按平台给出对应的修复建议。

    返回：str，可直接展示给用户的说明
    """
    if os.name == "nt":
        return messages.t("install.shell.no_git_bash", language)
    return messages.t("install.shell.no_sh", language)


def run_hook_selftest(target: str, python_cmd=None, timeout: float = 15, env=None, shell=None,
                      language: str = doc_common.DEFAULT_LANGUAGE) -> tuple:
    """按钩子将来真实的执行方式跑一次 `selftest` 子命令，返回是否跑通。

    两种执行方式：
    - shell form（`python_cmd` 为 None）：`[<shell 程序>, "-c",
      doc_hooks.shell_command("selftest")]`。`shell` 参数给了就用它（空串 =
      找不到 shell）；没给时 Windows 用 `find_git_bash()`，其他平台用
      `_default_shell()`。
    - exec form（`python_cmd` 给出）：从 `doc_hooks.hook_settings(python_cmd)`
      的 Stop 事件取解释器与参数，子命令换成 `selftest`，参数里的
      `${CLAUDE_PROJECT_DIR}` 换成 target。

    子进程以 target 为工作目录，环境是 `env`（默认 `os.environ`）的副本再加
    `CLAUDE_PROJECT_DIR=target`，标准输入关闭，超时 `timeout` 秒。跑通的条件
    是退出码 0 且标准输出首行以 `doc-kit selftest:` 开头——光看退出码分不清
    「跑通了」和「解释器都没找到、静默放行」。

    参数：target     —— 目标项目根
    参数：python_cmd —— 解释器命令；None 表示用 shell form
    参数：timeout    —— 超时秒数
    参数：env        —— 子进程环境；None 时用 `os.environ`
    参数：shell      —— shell form 用的 shell 程序；None 表示按平台自动找
    返回：tuple(bool, str)，(是否跑通, 跑通时的首行或没跑通的原因)
    """
    environ = dict(os.environ if env is None else env)
    environ["CLAUDE_PROJECT_DIR"] = target
    if python_cmd is None:
        if shell is None:
            shell = _default_shell()
        if not shell:
            return (False, _missing_shell_reason())
        command = [shell, "-c", doc_hooks.shell_command("selftest")]
    else:
        handler = doc_hooks.hook_settings(python_cmd)["hooks"]["Stop"][0]["hooks"][0]
        args = [arg.replace(_PROJECT_DIR_VAR, target) for arg in handler["args"]]
        args[-1] = "selftest"
        command = [handler["command"]] + args
    try:
        proc = subprocess.run(command, input=b"", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=timeout,
                              cwd=target, env=environ)
    except subprocess.TimeoutExpired:
        # 超时后只结束并等待直接启动的子进程，不再读管道：脚本的孙子进程
        # 可能还握着管道，再读会一直阻塞。
        return (False, messages.t("install.selftest.timeout", language, seconds=timeout))
    except OSError as exc:
        return (False, messages.t("install.selftest.start_failed", language, error=exc))
    output = proc.stdout.decode("utf-8", errors="replace")
    first = output.splitlines()[0] if output.splitlines() else ""
    if proc.returncode == 0 and first.startswith(_SELFTEST_PREFIX):
        return (True, first)
    if not output.strip():
        return (False, messages.t("install.selftest.no_output", language))
    return (False, messages.t("install.selftest.exit_code", language,
                              code=proc.returncode, output=first))


def read_settings(path: str, language: str = doc_common.DEFAULT_LANGUAGE) -> dict:
    """读取 Claude Code 的设置文件，返回解析后的顶层对象。

    文件不存在 → 空字典。文件存在时按 UTF-8 读（`utf-8-sig` 会自动吞掉
    开头的 BOM）再 `json.loads`。**不做任何修复**：注释、尾逗号、缺失的
    括号都会让解析失败。IO 错误、不是严格 JSON、顶层不是对象都抛
    `SettingsError`，消息以「设置文件」开头，带路径与原因。

    路径是目录、FIFO 等非普通文件（或 `stat` 因权限失败）同样抛
    `SettingsError`，不会把它们当成「不存在」而静默返回空字典，也不会
    去打开 FIFO 造成阻塞。

    参数：path     —— 设置文件路径
    参数：language —— 错误消息的语言
    返回：dict，解析出的顶层对象
    异常：SettingsError —— 文件读不出来、不是普通文件、不是严格 JSON，
                           或顶层不是对象
    """
    try:
        status = os.stat(path)
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise SettingsError(messages.t("install.err.settings_read_failed", language,
                                       path=path, error=exc)) from exc
    if not stat.S_ISREG(status.st_mode):
        raise SettingsError(messages.t("install.err.settings_not_file", language, path=path))
    try:
        with open(path, encoding="utf-8-sig") as handle:
            text = handle.read()
    except (OSError, UnicodeError) as exc:
        raise SettingsError(messages.t("install.err.settings_read_failed", language,
                                       path=path, error=exc)) from exc
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise SettingsError(messages.t("install.err.settings_bad_json", language,
                                       path=path, error=exc)) from exc
    if not isinstance(data, dict):
        raise SettingsError(messages.t("install.err.settings_not_object", language,
                                       path=path, type=type(data).__name__))
    return data


def merge_hook_settings(settings: dict, kit_settings: dict,
                        language: str = doc_common.DEFAULT_LANGUAGE) -> dict:
    """把本套件的钩子条目换成 kit_settings 里的，其余内容原样保留。

    先摘掉 settings 里本套件的全部处理器（见 `_without_kit_handlers`）：
    一个分组摘空了就删掉整组，和别的处理器同组时只摘本套件的那几条，
    摘完以后空了的事件键与空的 hooks 键都删掉；再把 kit_settings 里
    各事件的分组追加到对应事件末尾。不修改入参，所有改动都在深拷贝上做。
    事件值不是列表的畸形结构原样保留，该事件的 kit 条目不会追加——不替
    用户改写他没有按格式写的内容。

    参数：settings     —— 现有设置（通常来自 `read_settings`）
    参数：kit_settings —— `doc_hooks.hook_settings()` 生成的片段
    参数：language     —— 错误消息的语言
    返回：dict，合并后的新设置
    异常：SettingsError —— settings 的 hooks 存在但不是 JSON 对象
    """
    merged = _without_kit_handlers(settings, language)
    kit_hooks = kit_settings.get("hooks") or {}
    hooks = merged.get("hooks")
    if hooks is None:
        hooks = {}
        merged["hooks"] = hooks
    for event, groups in kit_hooks.items():
        current = hooks.get(event)
        if current is None:
            hooks[event] = copy.deepcopy(groups)
        elif isinstance(current, list):
            # 深拷贝追加，保证合并结果与 kit_settings 不共享可变对象
            current.extend(copy.deepcopy(groups))
        # 事件值不是列表的畸形结构原样保留，不替用户改写
    return merged


def strip_hook_settings(settings: dict,
                        language: str = doc_common.DEFAULT_LANGUAGE) -> dict:
    """只摘掉本套件的钩子条目，不追加任何内容。

    合并（`merge_hook_settings`）与卸载共用同一套摘除规则：摘掉本套件的
    处理器，一个分组摘空了就删掉整组，事件与 hooks 摘空后连键一起删掉。
    不修改入参。

    参数：settings —— 现有设置
    返回：dict，摘除后的新设置；没有本套件条目时内容与入参相同
    异常：SettingsError —— settings 的 hooks 存在但不是 JSON 对象
    """
    return _without_kit_handlers(settings, language)


def dump_settings(settings: dict) -> str:
    """把设置对象序列化成写给文件的文本。

    使用 `json.dumps(ensure_ascii=False, indent=2)` 输出两空格缩进、中文
    不转义的 JSON，末尾补一个换行（编辑器与 diff 都更友好）。

    参数：settings —— 要写出的设置对象
    返回：str，可直接交给 `write_text_atomic` 的文本
    """
    return json.dumps(settings, ensure_ascii=False, indent=2) + "\n"


def _replace_file_bytes(path: str, data: bytes) -> None:
    """把一段字节原子地写进路径：同目录临时文件 → 设置权限 → `os.replace`。

    临时文件与目标在同一个目录，保证替换不跨文件系统；`os.replace` 替换的
    是路径本身，不会顺着叶子符号链接写穿。目标已存在且是普通文件时保留原
    权限位；新建文件、或叶子是符号链接（链接会被替换掉）时用
    `0o666 & ~umask`（与普通 `open(..., "w")` 创建的文件一致，而不是
    `mkstemp` 的 0o600）。写入或替换失败时删掉临时文件再抛出，目标保持原样。

    参数：path —— 目标文件路径
    参数：data —— 要写入的原始字节
    返回：None
    """
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".doc-kit-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as handle:
            fd = None  # fdopen 成功，fd 归 handle 管；失败时留给 finally 关闭
            handle.write(data)
        try:
            status = os.lstat(path)  # lstat：叶子是符号链接时看链接本身，不跟到目标
        except FileNotFoundError:
            mode = None
        else:
            mode = None if stat.S_ISLNK(status.st_mode) else stat.S_IMODE(status.st_mode)
        if mode is None:
            # 新建文件，或叶子是符号链接（替换链接本身）：按 umask 收窄 0o666
            current_umask = os.umask(0)  # 取进程 umask 必须临时设成 0 再还原
            os.umask(current_umask)
            mode = 0o666 & ~current_umask
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


def write_text_atomic(path: str, text: str) -> None:
    """把文本原子地写进路径：先写同目录临时文件，再 `os.replace`。

    内容是 `text.encode("utf-8")`，换行原样写入（不做 `\\n` ↔ `\\r\\n`
    转换）；父目录不存在就先建出来；临时文件与目标在同一个目录，保证
    `os.replace` 不跨文件系统。`os.replace` 替换的是路径本身，叶子是符号
    链接时替换链接、不顺着链接写穿。目标文件已存在且是普通文件时保留它原来
    的权限位；新建文件或叶子是符号链接时权限是 `0o666 & ~umask`。写入或
    替换失败时删掉临时文件再抛出，目标文件保持原样。

    参数：path —— 目标文件路径
    参数：text —— 要写入的文本（UTF-8 编码）
    返回：None
    """
    _replace_file_bytes(path, text.encode("utf-8"))


def backup_file(path: str) -> str:
    """把文件复制到系统临时目录下新建的备份目录里，返回备份路径。

    文件不存在 → None。存在时用 `tempfile.mkdtemp(prefix="doc-kit-backup-")`
    每次新建一个目录，再用 `shutil.copy2` 把文件按原文件名复制进去（保留
    权限与时间戳）。原文件不动。

    参数：path —— 要备份的文件路径
    返回：str（备份文件的路径）或 None（文件不存在）
    """
    if not os.path.isfile(path):
        return None
    backup_dir = tempfile.mkdtemp(prefix="doc-kit-backup-")
    backup_path = os.path.join(backup_dir, os.path.basename(path))
    shutil.copy2(path, backup_path)
    return backup_path


def _without_kit_handlers(settings: dict,
                          language: str = doc_common.DEFAULT_LANGUAGE) -> dict:
    """深拷贝设置并摘掉本套件安装的钩子处理器。

    逐个事件、逐个分组地过滤分组里的 `hooks` 列表：只删除
    `doc_hooks.is_kit_handler` 为真的处理器；分组因此被摘空时整组删掉，
    分组里还有别的处理器或原本就没摘掉东西时原样保留。摘完为空的
    事件键删掉；hooks 自己也空了就连 hooks 键一起删掉。事件值不是列表、
    分组不是字典、分组的 hooks 不是列表这类畸形结构原样跳过，不替用户
    修文件。

    参数：settings —— 现有设置（不会被修改）
    返回：dict，摘除后的新设置
    异常：SettingsError —— settings 的 hooks 存在但不是 JSON 对象
    """
    stripped = copy.deepcopy(settings)
    if "hooks" not in stripped:
        return stripped
    hooks = stripped["hooks"]
    if not isinstance(hooks, dict):
        # 键存在但值不是对象（含 null）就中止，不猜用户想表达什么
        raise SettingsError(messages.t("install.err.settings_hooks_type", language))
    for event in list(hooks):
        groups = hooks[event]
        if not isinstance(groups, list):
            continue
        kept_groups = []
        for group in groups:
            if not isinstance(group, dict):
                kept_groups.append(group)
                continue
            handlers = group.get("hooks")
            if not isinstance(handlers, list):
                kept_groups.append(group)
                continue
            kept_handlers = [handler for handler in handlers
                             if not doc_hooks.is_kit_handler(handler)]
            if len(kept_handlers) == len(handlers):
                kept_groups.append(group)  # 没摘掉任何东西，整组原样保留
            elif kept_handlers:
                group["hooks"] = kept_handlers  # 深拷贝上的分组，可以就地改
                kept_groups.append(group)
            # 否则整组都是本套件的处理器，丢弃
        if len(kept_groups) == len(groups):
            continue
        if kept_groups:
            hooks[event] = kept_groups
        else:
            del hooks[event]
    if not hooks:
        del stripped["hooks"]
    return stripped


def _to_crlf(text: str) -> str:
    """把文本里的裸 LF 换成 CRLF，已经成对的 CRLF 不重复加 \\r。

    参数：text —— 任意换行的文本
    返回：str，换行统一为 \\r\\n
    """
    return re.sub(r"(?<!\r)\n", "\r\n", text)


def _splice(before: str, middle: str, after: str) -> str:
    """把块前、要留下的正文、块后接起来，收口成最多一个空行。

    before 去掉尾随换行，有内容就补一个空行；middle 同样处理并把内容
    留下；after 去掉开头的换行后接上。后面没有内容时以单个换行收尾；
    整体为空就返回空串。

    参数：before —— 块前文本
    参数：middle —— 要留下的块内正文（空串表示不留）
    参数：after  —— 块后文本
    返回：str，拼接后的文本
    """
    head = before.rstrip("\r\n")
    mid = middle.rstrip("\r\n")
    tail = after.lstrip("\r\n") if after else ""
    if not tail:
        pieces = [piece for piece in (head, mid) if piece]
        return "\n\n".join(pieces) + "\n" if pieces else ""
    result = ""
    if head:
        result += head + "\n\n"
    if mid:
        result += mid + "\n\n"
    return result + tail


def _h2_sections(text: str):
    """把文本切成「第一个二级标题之前的前言」与各个二级小节。

    每个小节是 (标题文字, 标题行, 正文, 原样片段)：标题行是 `## 标题`
    本身（含尾随空格），正文从标题行的下一行开始，原样片段从标题行
    一直到下一个二级标题之前。

    参数：text —— 要切的文本
    返回：tuple(preamble, sections)；没有二级标题时 sections 为空列表
    """
    matches = list(_H2_RE.finditer(text))
    if not matches:
        return text, []
    preamble = text[:matches[0].start()]
    sections = []
    for index, match in enumerate(matches):
        stop = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        raw = text[match.start():stop]
        title_end = match.end()
        if text.startswith("\r\n", title_end):
            body = text[title_end + 2:stop]
        elif text.startswith("\n", title_end):
            body = text[title_end + 1:stop]
        else:
            body = ""
        sections.append((match.group(1), match.group(0), body, raw))
    return preamble, sections


def _is_unfilled(body: str, todo: str = None) -> bool:
    """判断小节正文是不是还没填写：只有空白，或只有一行 TODO 占位。

    参数：body —— 小节正文
    参数：todo —— 该语言的「待填写」占位行；None 时用中文占位
    返回：bool，未填写为 True
    """
    text = body.strip()
    return not text or text == (todo or _TODO)


def _replace_body(title_line: str, old_body: str, new_body: str) -> str:
    """用预设正文替换一个未填写的小节，并保留原来的节尾空行。

    参数：title_line —— 原小节的标题行
    参数：old_body   —— 原小节正文（用来取节尾空行）
    参数：new_body   —— 预设里的正文
    返回：str，替换后的小节（标题行 + 空行 + 新正文 + 节尾空行）
    """
    tail = old_body[len(old_body.rstrip("\r\n")):]
    # tail 至少是行结束符本身；多出来的部分才是空行，原样接回去
    extra = tail[2:] if tail.startswith("\r\n") else tail[1:]
    return title_line + "\n\n" + new_body.strip("\n") + "\n" + extra


def _read_text(path: str) -> str:
    """按 UTF-8 读文本文件。

    参数：path —— 文件路径
    返回：str，文件内容
    """
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _git_stdout(target: str, *args: str):
    """在 target 下跑一条 git 命令并返回去掉首尾空白的标准输出。

    命令失败、目标不存在或系统没有 git（OSError）时返回 None，由调用方
    回落到默认值，绝不抛异常。

    参数：target —— git 命令的工作目录
    参数：args   —— git 子命令与参数
    返回：str（标准输出）或 None（失败）
    """
    try:
        proc = subprocess.run(["git", "-C", target, *args], stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


# 目标项目里已有的配置文件与符号表（相对项目根）：它们有各自的合并规则，
# 不从套件原样复制，所以单独处理、单独登记哈希。
_CONFIG_REL = "tools/doc_kit/config.json"
_SYMBOLS_REL = "tools/doc_kit/doc_symbols.json"

# 骨架里需要把预设检查规则填进去的那份文档（相对文档根）。它随语言变化：
# 中文 `代码检查/index.md`、英文 `code-review/index.md`，从剖面的
# `check_doc_glob` 第一段推导，避免再维护一份中英映射。
def _check_index_rel(language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """返回该语言「检查文档索引」的骨架相对路径。

    参数：language —— 语言代码，默认中文
    返回：str，形如 `代码检查/index.md` 或 `code-review/index.md`
    """
    return doc_common.profile(language)["check_index"]


def read_raw(path: str, language: str = doc_common.DEFAULT_LANGUAGE):
    """读项目里已有的文本文件，内容原样返回。

    用二进制方式读出后按 UTF-8 解码：BOM 与换行都保留，不做任何归一化，
    这样比较「内容有没有变」时不会把格式差异当成变化。文件不存在时返回
    None；读不出或不是 UTF-8 时抛 `InstallerError`（消息里带路径），由
    命令行入口按退出码 2 处理。

    参数：path     —— 文件路径
    参数：language —— 错误消息的语言
    返回：str（文件原文）或 None（文件不存在）
    异常：InstallerError —— 文件读不出或不是 UTF-8 编码
    """
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise InstallerError(messages.t("install.err.read_file", language,
                                        path=path, error=exc)) from exc
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InstallerError(messages.t("install.err.not_utf8", language,
                                        path=path, error=exc)) from exc


def _sha256_text(text: str) -> str:
    """计算一段文本按 UTF-8 编码后的 SHA-256，返回十六进制小写摘要。

    用于登记「这次写进去的内容」的哈希：文本还没落盘，不能调用
    `sha256_file`。`write_text_atomic` 按 UTF-8、不做换行转换地写入，
    因此这里直接对编码后的字节求摘要，与落盘后再算的结果一致。

    参数：text —— 要写进文件的文本
    返回：str，64 个字符的十六进制摘要
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _safe_target_path(target: str, rel: str,
                      language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """把相对路径变成目标目录内的绝对路径，拒绝祖先目录经符号链接逃出目标。

    安装与卸载所有要写的固定路径都先经过这里：`target` 的真实路径是根，
    `rel` 按 / 拼成的路径的**父目录** `realpath` 也必须仍在根内。父目录是
    指向目标外的符号链接时抛 `InstallerError`，在动手写之前中止；叶子本身
    是符号链接时不拦——`os.replace` 替换的是链接本身，不会写穿。

    参数：target —— 目标项目根
    参数：rel      —— 相对项目根的路径（用 / 分隔）
    参数：language —— 错误消息的语言
    返回：str，目标目录内的绝对路径
    异常：InstallerError —— 路径经祖先符号链接落在目标目录之外
    """
    target_abs = os.path.abspath(target)
    path = os.path.join(target_abs, *rel.split("/"))
    target_real = os.path.realpath(target_abs)
    if not _is_within(target_real, os.path.realpath(os.path.dirname(path))):
        raise InstallerError(messages.t("install.err.symlink_outside", language, path=rel))
    return path


def _write_with_backup(target: str, rel: str, text: str,
                       language: str = doc_common.DEFAULT_LANGUAGE) -> None:
    """把文本写进目标项目里的一个文件；文件已存在时先备份并打印一行。

    目标路径由 `_safe_target_path` 算出（祖先目录不能经符号链接逃出目标）。
    已存在的文件先 `backup_file` 复制到系统临时目录，并打印「已备份：<备份
    路径>（原文件：<相对路径>）」，再交给 `write_text_atomic` 原子写入
    （父目录自动创建）。

    参数：target —— 目标项目根
    参数：rel    —— 文件相对项目根的路径（用 / 分隔）
    参数：text     —— 要写入的文本
    参数：language —— 备份提示与错误消息的语言
    返回：None
    """
    path = _safe_target_path(target, rel, language)
    backup = backup_file(path)
    if backup is not None:
        print(messages.t("install.msg.backup", language, backup=backup, original=rel))
    write_text_atomic(path, text)


def _copy_with_backup(target: str, rel: str, source: str,
                      language: str = doc_common.DEFAULT_LANGUAGE) -> None:
    """把套件里的一个文件复制进目标项目；目标已存在时先备份并打印一行。

    源文件在套件根下，按同样的相对路径落到目标项目里。目标路径经
    `_safe_target_path` 校验。已存在时先 `backup_file` 并打印「已备份：<备份
    路径>（原文件：<相对路径>）」，再建父目录、读源文件字节、用
    `_replace_file_bytes` 原子替换。用「读字节 + `os.replace`」而不是
    `shutil.copy2`：后者会顺着目标处的叶子符号链接写穿到链接指向的文件。

    参数：target —— 目标项目根
    参数：rel    —— 文件相对项目根的路径（用 / 分隔）
    参数：source   —— 套件里的源文件绝对路径
    参数：language —— 备份提示与错误消息的语言
    返回：None
    """
    path = _safe_target_path(target, rel, language)
    backup = backup_file(path)
    if backup is not None:
        print(messages.t("install.msg.backup", language, backup=backup, original=rel))
    with open(source, "rb") as handle:
        data = handle.read()
    _replace_file_bytes(path, data)


def _has_foreign_install(target: str) -> bool:
    """判断目标项目里是否已有不属于本套件的安装痕迹。

    没有清单时，只要目标里存在 `tools/doc_kit/` 目录，或 `.claude/skills/`
    下任意一个以 `doc-` 开头的目录，就说明这里已经装过别的版本（或来路
    不明的同名文件）。安装器不猜它们是什么，直接中止，避免覆盖。

    参数：target —— 目标项目根
    返回：bool，发现外来安装痕迹时为 True
    """
    if os.path.isdir(os.path.join(target, "tools", "doc_kit")):
        return True
    skills_dir = os.path.join(target, ".claude", "skills")
    if os.path.isdir(skills_dir):
        for name in os.listdir(skills_dir):
            if name.startswith("doc-") and os.path.isdir(os.path.join(skills_dir, name)):
                return True
    return False


def _preset_rule_bodies(presets, kit_root: str = KIT_ROOT,
                        language: str = doc_common.DEFAULT_LANGUAGE) -> list:
    """按预设顺序收集各预设的检查规则正文（`check-rules.md`）。

    预设目录里没有该语言 `check-rules.md` 的跳过（例如当前只有 C/C++ 预设
    提供规则）。返回的是模板原文（已按 UTF-8 读入），未做任何渲染。

    参数：presets  —— 预设名序列，按顺序收集
    参数：kit_root —— 套件根，默认本文件所在目录
    参数：language —— 语言代码，默认中文
    返回：list[str]，各预设的规则正文，按 presets 的顺序
    """
    bodies = []
    for name in presets:
        rel = kit_source_path("kit/presets/%s/check-rules.md" % name, language)
        path = os.path.join(kit_root, *rel.split("/"))
        if os.path.isfile(path):
            bodies.append(_read_text(path))
    return bodies


def _fill_preset_rules(text: str, presets,
                       language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """把预设检查规则填进骨架文档里 `PRESET_RULES_MARKER` 那一行。

    标记行整行替换成各预设 `check-rules.md` 的正文，之间空一行；一个预设
    都没有规则正文时把标记行整行删掉，并顺手去掉因此会连在一起的那个
    空行（不留下两个连续空行）。没有标记行时原样返回。其余内容一个字节
    都不动。

    参数：text     —— 骨架文档的文本（已渲染）
    参数：presets  —— 预设名序列
    参数：language —— 语言代码，默认中文
    返回：str，填入规则后的文本
    """
    bodies = _preset_rule_bodies(presets, language=language)
    lines = text.splitlines(keepends=True)
    result = []
    skip_blank = False  # 删掉标记行后是否还要吞掉紧跟的一个空行
    for index, line in enumerate(lines):
        if skip_blank:
            skip_blank = False
            if not line.strip():
                continue
        if line.strip() == PRESET_RULES_MARKER:
            if bodies:
                result.append("\n\n".join(body.strip("\n") for body in bodies) + "\n")
            elif result and not result[-1].strip() and index + 1 < len(lines) \
                    and not lines[index + 1].strip():
                # 标记前后都是空行：删掉标记后只留一个空行。
                skip_blank = True
            continue
        result.append(line)
    return "".join(result)


def _remove_path(target: str, rel: str, language: str = doc_common.DEFAULT_LANGUAGE) -> None:
    """删除目标项目里的一个文件，并清掉因此变空的父目录。"""
    path = _safe_target_path(target, rel, language)
    if os.path.isfile(path):
        os.remove(path)
        _delete_empty_parents(path, target)


def _preset_sections(presets, project_name: str, docs_root: str,
                     language: str) -> dict:
    """收集这些预设里各二级标题的正文（已按项目名与文档根渲染）。

    返回 {标题: 正文}；同一标题以先出现的预设为准，与 `merge_h2_sections`
    的合并规则一致。
    """
    found = {}
    for name in presets:
        rel = kit_source_path("kit/presets/%s/conventions.md" % name, language)
        path = os.path.join(KIT_ROOT, *rel.split("/"))
        if not os.path.isfile(path):
            continue
        text = render_template(_read_text(path), project_name, docs_root)
        _preamble, sections = _h2_sections(text)
        for title, _title_line, body, _raw in sections:
            found.setdefault(title, body)
    return found


def _drop_preset_sections(text: str, presets, project_name: str, docs_root: str,
                          language: str) -> tuple:
    """从 AGENTS.md 的约定块里移除仍是预设原文的章节。

    只删正文与预设源（渲染后）逐字相同的章节；项目改过的章节保留。返回
    `(新文本, 删除数, 保留的标题列表)`；约定块不存在时原样返回。

    参数：text         —— AGENTS.md 全文
    参数：presets      —— 要卸下的预设名
    参数：project_name —— 渲染预设正文用的项目名
    参数：docs_root    —— 渲染预设正文用的文档根
    参数：language     —— 语言代码
    返回：tuple(str, int, list[str])
    """
    body = split_block(text, CONV_BEGIN, CONV_END)[1]
    if body is None:
        return (text, 0, [])
    known = _preset_sections(presets, project_name, docs_root, language)
    preamble, sections = _h2_sections(body)
    kept_raw = []
    kept_titles = []
    removed = 0
    for title, _title_line, section_body, raw in sections:
        if title in known and section_body.strip() == known[title].strip():
            removed += 1
            continue
        kept_raw.append(raw)
        if title in known:
            kept_titles.append(title)          # 预设章节被项目改过：保留并提示
    if not removed:
        return (text, 0, kept_titles)
    new_body = preamble + "".join(kept_raw)
    return (upsert_block(text, CONV_BEGIN, CONV_END, new_body), removed, kept_titles)


def _write_agents_with_removed_presets(target: str, text: str,
                                       language: str) -> None:
    """把移除预设章节后的 AGENTS.md 写回（备份 + 原子写）。"""
    _write_with_backup(target, "AGENTS.md", text, language)


def _update_action(existing, updated, begin: str, end: str,
                   created: str, replaced: str, appended: str,
                   skipped: str = None) -> tuple:
    """根据文本更新函数的结果，给出计划表里的动作名与动作类别。

    `update_agents_md` / `update_claude_md` / `update_gitignore` 都返回
    「新的完整文本」或 None。这里把它翻译成计划表的四类动作：
    没有变化 →（「跳过」, skip）；原文件不存在 →（created, add）；原文里
    已有受管块 →（replaced, replace）；没有块、是追加进去的 →
    （appended, add）。

    参数：existing —— 原文；文件不存在时为 None
    参数：updated  —— 更新函数的返回值；None 表示不用写
    参数：begin    —— 受管块的起始标记
    参数：end      —— 受管块的结束标记
    参数：created  —— 新建文件时的动作名（如「新建」）
    参数：replaced —— 替换已有受管块时的动作名（如「替换受管块」）
    参数：appended —— 追加受管块时的动作名（如「追加受管块」）
    返回：tuple(str, str)，(动作名, 动作类别)
    """
    if updated is None:
        return (skipped or messages.t("install.label.skip", doc_common.DEFAULT_LANGUAGE), "skip")
    if existing is None:
        return (created, "add")
    if split_block(existing, begin, end)[1] is not None:
        return (replaced, "replace")
    return (appended, "add")


def _index_links_file(text: str, index_path: str, target_rel: str) -> bool:
    """根索引是否已有指向 target_rel 的 Markdown 链接。

    按链接解析（支持锚点、URL 编码与 `./`），而不是做子串匹配；这样
    `[需求分析](%E9%9C%80.../index.md)` 之类的等价写法不会被误判为缺失。
    """
    target_abs = os.path.normpath(
        os.path.join(os.path.dirname(index_path), *target_rel.split("/")))
    for link in doc_lint.iter_links(text or ""):
        if doc_lint.is_external(link.target):
            continue
        path_part, _anchor = doc_lint.split_target(link.target)
        resolved = doc_lint.resolve_target(index_path, path_part)
        if resolved and os.path.normpath(resolved) == target_abs:
            return True
    return False


def _migration_language(text: str, configured: str) -> str:
    """迁移追加段用哪种语言：英文项目恒用 en；中文项目看根索引是否含中文。

    英文项目里出现中文项目名时仍应追加英文标题，所以先看配置语言；只有
    中文项目才按根索引内容判断（英文索引追加 `## Requirements`）。
    """
    if configured == "en":
        return "en"
    return "zh" if re.search(r"[\u4e00-\u9fff]", text or "") else "en"


def run_install(args) -> int:
    """执行一次安装或升级：预检 → 规划动作 → 执行 → 写清单 → 钩子自检。

    预检按固定顺序进行（任何一步不过就抛 `InstallerError`，此时还没有
    写过任何文件）：Python 版本、目标目录、套件完整性、现有清单、外来
    安装痕迹、选项合成与文档根校验、两个设置文件、现有配置。所有动作
    （复制、合并、追加受管块）都先算好内容、装进 `Plan`，`--dry-run` 只
    打印计划表；否则统一执行、写清单、按需跑钩子自检，最后打印结果。

    清单里的 `docs_root`、骨架写入与模板渲染、`.gitignore` 正文、config
    合并四处同源：都使用现有配置里的 `docs_root`（有的话）或本次选项值。

    参数：args —— `parse_args` 返回的命名空间
    返回：int，0 表示成功；有「保留（项目改过）」的文件或钩子自检没跑通
          时返回 1；预检不过抛 InstallerError
    异常：InstallerError —— 预检失败、设置文件不是严格 JSON、清单或配置损坏
    """
    # 早期错误（目标不存在、清单损坏）也要有语言可展示：命令行 --language
    # 已足够；解析出最终值后再覆盖。
    language = getattr(args, "language", None) or doc_common.DEFAULT_LANGUAGE

    # 1. Python 版本：低于 3.8 直接抛出，由命令行入口打印并返回 2。
    problem = check_python(language=language)
    if problem:
        raise InstallerError(problem)

    # 2. 目标目录必须已经存在。
    target = os.path.abspath(args.target)
    if not os.path.isdir(target):
        raise InstallerError(messages.t("install.err.target_missing", language, target=target))

    # 3. 读现有清单：有清单就是升级，没有就是首次安装。
    manifest = load_manifest(target, language)
    is_upgrade = manifest is not None
    manifest_files = manifest.get("files", {}) if manifest else {}
    same_as_kit = os.path.realpath(target) == os.path.realpath(KIT_ROOT)

    # 4. 没有清单、目标又不是套件自己，却已有安装痕迹：不能猜，直接中止。
    if not is_upgrade and not same_as_kit and _has_foreign_install(target):
        raise InstallerError(messages.t("install.err.foreign_install", language))

    # 5. 合成选项并校验文档根（resolve_options 内部已校验，这里取规范化结果）。
    options = resolve_options(args, manifest)
    language = options["language"]

    def L(key):
        """按本次安装语言取一条动作标签（install.label.*）。"""
        return messages.t("install.label." + key, language)

    option_docs_root = validate_docs_root(options["docs_root"], language)

    # 6. 套件自己必须完整：按最终语言检查，缺任何一个必备文件都没法装。
    missing = missing_kit_files(language=language)
    if missing:
        raise InstallerError(messages.t("install.err.kit_incomplete", language,
                                        files="\n".join(missing)))

    # 7. 两个设置文件都要在预检阶段读一遍：注释之类的坏文件现在就中止，
    #    而不是等规划完、写了一半才发现。路径先过安全校验：祖先目录经
    #    符号链接指向目标外时，连读都不能读。
    settings_paths = {key: _safe_target_path(target, rel)
                      for key, rel in SETTINGS_FILES.items()}
    settings_existing = {key: read_settings(path, language)
                         for key, path in settings_paths.items()}

    # 8. 读现有配置，并确定这次安装真正使用的文档根。
    config_path = os.path.join(target, *_CONFIG_REL.split("/"))
    config_raw = read_raw(config_path, language)
    existing_config = None
    if config_raw is not None:
        # 解析前去掉 UTF-8 BOM（项目里的编辑器可能自动加上）；落盘时仍由
        # write_text_atomic 按 UTF-8 写，不写 BOM。
        try:
            existing_config = json.loads(config_raw.lstrip(chr(0xFEFF)))
        except ValueError as exc:
            raise InstallerError(messages.t("install.err.config_bad_json", language,
                                            path=config_path, error=exc)) from exc
        if not isinstance(existing_config, dict):
            raise InstallerError(messages.t("install.err.config_not_object", language,
                                            path=config_path,
                                            type=type(existing_config).__name__))
        # 文档根必须是能直接使用的非空字符串；否则骨架会写到空路径或崩溃。
        if "docs_root" in existing_config:
            value = existing_config["docs_root"]
            if not isinstance(value, str) or not value:
                raise InstallerError(messages.t("install.err.config_docs_root_invalid",
                                                language, path=config_path, value=value))
    old_manifest_docs = (manifest or {}).get("docs_root")
    migrating = bool(getattr(args, "migrate_docs_root", False)
                     and isinstance(old_manifest_docs, str)
                     and validate_docs_root(old_manifest_docs, language) != option_docs_root)
    if migrating:
        # 显式迁移：让合并结果采纳新文档根，而不是被现配置里的旧值拽回去。
        if existing_config is None:
            existing_config = {}
        existing_config["docs_root"] = option_docs_root
    merged = merged_config(existing_config, option_docs_root, language)
    # 现有配置里的文档根也要按同一口径校验：`../escape`、绝对路径、空段
    # 都不能让骨架写到目标之外。校验结果（去掉反斜杠与结尾斜杠）就是本次
    # 安装真正使用的值。
    effective_docs_root = validate_docs_root(merged["docs_root"], language)
    merged["docs_root"] = effective_docs_root  # 配置落盘与清单、骨架保持同一个值
    # 显式给出的 --docs-root 必须与 existing config 决定的 effective 值一致：
    # 不一致时不能静默覆盖项目里漂移的配置，直接以「文档根」错误中止。
    cli_docs_root = getattr(args, "docs_root", None)
    if cli_docs_root is not None and validate_docs_root(cli_docs_root, language) != effective_docs_root:
        raise InstallerError(messages.t("install.err.docs_root_config_mismatch", language,
                                        cli=validate_docs_root(cli_docs_root, language),
                                        config=effective_docs_root))
    project_name = detect_project_name(target)
    presets = options["presets"]

    plan = Plan()          # 按顺序收集这次要做的全部动作
    files = {}             # 要写进清单的 {相对路径: 内容哈希}

    # 文档根显式迁移：旧根整棵移动到新根；新根已存在就中止，绝不覆盖。
    if migrating:
        old_abs = os.path.join(target, *validate_docs_root(
            old_manifest_docs, language).split("/"))
        new_abs = os.path.join(target, *effective_docs_root.split("/"))
        if os.path.exists(new_abs):
            raise InstallerError(messages.t("install.err.migrate_target_exists", language,
                                            target=effective_docs_root))
        if os.path.isdir(old_abs):
            plan.add(L("migrate"), "%s -> %s" % (old_manifest_docs, effective_docs_root),
                     "move", lambda old_abs=old_abs, new_abs=new_abs: shutil.move(old_abs, new_abs))
        elif not same_as_kit:
            raise InstallerError(messages.t("install.err.migrate_no_source", language,
                                            source=old_manifest_docs))

    # 遗留文件：清单登记过、套件源里已经不存在。默认保留并继续登记；
    # --prune 只删内容仍等于清单哈希的，被项目改过的一律保留并警告。
    # 例外是「被改名的旧 skill」：它们留在 .claude/skills 下会让 Claude 同时
    # 加载新旧两套流程，升级时自动清理未改过的；改过的保留并提示手动删除。
    owned_now = set(kit_owned_files(language=language))
    for rel in sorted(manifest_files):
        if rel in owned_now:
            continue
        recorded = manifest_files.get(rel)
        path = os.path.join(target, *rel.split("/"))
        if not os.path.isfile(path):
            # 清单登记过、但磁盘上已经不存在（例如 skill 改名后旧目录被移走）：
            # 没有文件需要保留，直接不再登记，否则遗留项会越积越多。
            continue
        unchanged = (isinstance(recorded, str)
                     and sha256_file(path, language) == recorded)
        superseded = _is_superseded_skill_rel(rel)
        if unchanged and (getattr(args, "prune", False) or superseded):
            plan.add(L("clean"), rel, "delete",
                     lambda rel=rel: _remove_path(target, rel, language))
            continue
        if superseded:
            print(messages.t("install.msg.superseded_skill_kept", language, rel=rel),
                  file=sys.stderr)
        elif getattr(args, "prune", False) and os.path.isfile(path):
            print(messages.t("install.msg.prune_modified", language, rel=rel),
                  file=sys.stderr)
        plan.add(L("keep"), rel, "keep")
        if isinstance(recorded, str):
            files[rel] = recorded

    # 套件文件（脚本与 skills）：按清单决定复制、跳过还是保留。技能源在
    # kit/skills/<语言>/ 下，目标路径仍是 .claude/skills/<名>/SKILL.md。
    for rel in kit_owned_files(language=language):
        if rel in (_CONFIG_REL, _SYMBOLS_REL):
            continue  # 这两个走各自的合并规则，不原样复制
        source_rel = kit_source_path(rel, language)
        source = os.path.join(KIT_ROOT, *source_rel.split("/"))
        new_hash = sha256_file(source)
        target_path = os.path.join(target, *rel.split("/"))
        if same_as_kit and os.path.exists(target_path):
            # 目标就是套件自己：已经存在的文件一个字节都不重写，只登记当前
            # 哈希。新加的资产（例如新增的 skill）目标里还没有，仍然要复制，
            # 否则自举仓库会缺一份安装产物。
            plan.add(L("skip"), rel, "skip")
            files[rel] = new_hash
            continue
        existed = os.path.exists(target_path)
        recorded = manifest_files.get(rel)
        action = decide_file_action(target_path, recorded, new_hash, getattr(args, "force", False))
        if action == "copy":
            label = L("replace") if existed else L("add")
            plan.add(label, rel, "replace" if existed else "add",
                     lambda rel=rel, source=source: _copy_with_backup(target, rel, source, language))
            files[rel] = new_hash
        elif action == "skip":
            plan.add(L("skip"), rel, "skip")
            files[rel] = new_hash
        else:
            # 保留项目改过的文件；清单里继续记旧哈希，下次才认得出「项目改过」。
            plan.add(L("keep"), rel, "keep")
            if recorded is not None:
                files[rel] = recorded

    # tools/doc_kit/config.json：不存在就写合并结果；存在就只在内容变化时重写。
    config_text = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    if same_as_kit:
        plan.add(L("skip"), _CONFIG_REL, "skip")
        files[_CONFIG_REL] = sha256_file(os.path.join(KIT_ROOT, *_CONFIG_REL.split("/")))
    elif config_raw is None:
        plan.add(L("add"), _CONFIG_REL, "add",
                 lambda: _write_with_backup(target, _CONFIG_REL, config_text, language))
        files[_CONFIG_REL] = _sha256_text(config_text)
    elif config_raw == config_text:
        plan.add(L("skip"), _CONFIG_REL, "skip")
        files[_CONFIG_REL] = manifest_files.get(_CONFIG_REL) or sha256_file(config_path)
    else:
        plan.add(L("merge_config"), _CONFIG_REL, "replace",
                 lambda: _write_with_backup(target, _CONFIG_REL, config_text, language))
        files[_CONFIG_REL] = _sha256_text(config_text)

    # tools/doc_kit/doc_symbols.json：只补缺失的顶层 rules 键，其余内容不动。
    symbols_path = os.path.join(target, *_SYMBOLS_REL.split("/"))
    if same_as_kit:
        plan.add(L("skip"), _SYMBOLS_REL, "skip")
        files[_SYMBOLS_REL] = sha256_file(os.path.join(KIT_ROOT, *_SYMBOLS_REL.split("/")))
    else:
        symbols_raw = read_raw(symbols_path, language)
        if symbols_raw is None:
            symbols_text = json.dumps({"rules": []}, ensure_ascii=False, indent=2) + "\n"
            plan.add(L("add"), _SYMBOLS_REL, "add",
                     lambda: _write_with_backup(target, _SYMBOLS_REL, symbols_text, language))
            files[_SYMBOLS_REL] = _sha256_text(symbols_text)
        else:
            try:
                symbols = json.loads(symbols_raw)
            except ValueError as exc:
                raise InstallerError(messages.t("install.err.symbols_bad_json", language,
                                            path=symbols_path, error=exc)) from exc
            if not isinstance(symbols, dict):
                raise InstallerError(messages.t("install.err.symbols_not_object", language,
                                                path=symbols_path,
                                                type=type(symbols).__name__))
            if "rules" in symbols:
                plan.add(L("skip"), _SYMBOLS_REL, "skip")
                files[_SYMBOLS_REL] = manifest_files.get(_SYMBOLS_REL) or sha256_file(symbols_path)
            else:
                # 语义不变：只补缺失的顶层 rules 键。写回时 json.dumps 会按
                # 两空格缩进重排整份文件，所以原文的空白、换行可能与原来
                # 不同；各键的值与顺序保留（rules 追加在末尾）。
                symbols["rules"] = []
                symbols_text = json.dumps(symbols, ensure_ascii=False, indent=2) + "\n"
                plan.add(L("merge"), _SYMBOLS_REL, "replace",
                         lambda: _write_with_backup(target, _SYMBOLS_REL, symbols_text, language))
                files[_SYMBOLS_REL] = _sha256_text(symbols_text)

    # 文档骨架：只补缺失的文件，已有的一个字节都不动，也不登记进清单。
    # 文档根已经过 validate_docs_root，这里再按真实路径做一次防御：解析
    # 符号链接后，每个骨架目标仍必须落在目标目录里，防止写穿到外面。
    target_real = os.path.realpath(target)
    for rel in doc_common.skeleton_files(language):
        dest_rel = effective_docs_root + "/" + rel
        dest_path = os.path.join(target, *dest_rel.split("/"))
        try:
            inside = os.path.commonpath([target_real, os.path.realpath(dest_path)]) == target_real
        except ValueError:  # Windows 跨盘符：commonpath 无法比较
            inside = False
        if not inside:
            raise InstallerError(messages.t("install.err.skeleton_outside", language,
                                            docs=effective_docs_root, rel=dest_rel))
        if os.path.exists(dest_path):
            plan.add(L("skip"), dest_rel, "skip")
            continue
        if rel.endswith(".gitkeep"):
            content = ""  # 占位文件：内容为空
        else:
            template_rel = kit_source_path("kit/docs/" + rel, language)
            template = _read_text(os.path.join(KIT_ROOT, *template_rel.split("/")))
            content = render_template(template, project_name, effective_docs_root)
            if rel == _check_index_rel(language):
                content = _fill_preset_rules(content, presets, language)
        plan.add(L("add"), dest_rel, "add",
                 lambda rel=dest_rel, content=content: _write_with_backup(target, rel, content, language))

    # 升级迁移：1.1.1 新增了需求分析索引。骨架循环只补缺失文件，不会改写存量
    # 项目的根索引；若不补链接，I01 会让它们一升级就 lint 失败。只在升级、
    # 根索引存在且尚无该链接时追加一段；只增不改，重复执行幂等。
    if is_upgrade:
        root_index_rel = effective_docs_root + "/index.md"
        root_index_text = read_raw(os.path.join(target, *root_index_rel.split("/")), language)
        requirement_rel = doc_common.profile(language)["requirement_index"]
        if root_index_text is not None and not _index_links_file(
                root_index_text, os.path.join(target, *root_index_rel.split("/")),
                requirement_rel):
            block_language = _migration_language(root_index_text, language)
            block = messages.t("install.migrate.requirement_block", block_language,
                               path=requirement_rel)
            new_text = root_index_text.rstrip("\n") + "\n" + block
            plan.add(L("migrate"), root_index_rel, "replace",
                     lambda: _write_with_backup(target, root_index_rel, new_text, language))

    # AGENTS.md：核心块升级时替换，约定块归项目、首次安装才写。
    core_rel = kit_source_path("kit/agents/core.md", language)
    core_body = render_template(_read_text(os.path.join(KIT_ROOT, *core_rel.split("/"))),
                                project_name, effective_docs_root)
    conventions_body = render_template(build_conventions(presets, language=language),
                                       project_name, effective_docs_root)
    agents_existing = read_raw(os.path.join(target, "AGENTS.md"), language)
    agents_updated = update_agents_md(agents_existing, core_body, conventions_body, is_upgrade, language)
    removed_presets = []
    if is_upgrade and getattr(args, "preset", None) is not None:
        old_presets = manifest.get("presets") if isinstance(manifest.get("presets"), list) else []
        removed_presets = [name for name in old_presets if name not in presets]
    preset_removed = 0
    kept_titles = []
    if removed_presets and agents_existing is not None:
        # 核心块没变时 update_agents_md 返回 None；预设章节仍要能卸下，
        # 所以以现有全文为底做移除，而不是要求 agents_updated 非空。
        base_text = agents_updated if agents_updated is not None else agents_existing
        changed_text, preset_removed, kept_titles = _drop_preset_sections(
            base_text, removed_presets, project_name, effective_docs_root, language)
        if preset_removed:
            agents_updated = changed_text
        for name in removed_presets:
            if preset_removed:
                print(messages.t("install.msg.preset_removed", language,
                                 name=name, count=preset_removed))
        for title in kept_titles:
            print(messages.t("install.msg.preset_kept", language,
                             name=removed_presets[0], title=title), file=sys.stderr)
    label, category = _update_action(agents_existing, agents_updated, CORE_BEGIN, CORE_END,
                                     L("new"), L("replace_block"), L("append_block"), L("skip"))
    if preset_removed:
        label = L("remove")
    plan.add(label, "AGENTS.md", category,
             None if agents_updated is None
             else lambda: _write_with_backup(target, "AGENTS.md", agents_updated, language))

    # CLAUDE.md：引用块升级时完全不动；文件被项目删掉时才重建。
    claude_skeleton = render_template(build_claude_skeleton(presets, language=language),
                                      project_name, effective_docs_root)
    claude_existing = read_raw(os.path.join(target, "CLAUDE.md"), language)
    claude_updated = update_claude_md(claude_existing, claude_ref_body(language=language),
                     claude_skeleton, is_upgrade, language)
    label, category = _update_action(claude_existing, claude_updated, CLAUDE_BEGIN, CLAUDE_END,
                                     L("new"), L("replace_ref"), L("insert_ref"), L("skip"))
    plan.add(label, "CLAUDE.md", category,
             None if claude_updated is None
             else lambda: _write_with_backup(target, "CLAUDE.md", claude_updated, language))

    # .gitignore：受管块正文来自套件模板，已有的忽略行不重复追加。
    gitignore_rel = kit_source_path("kit/agents/gitignore.txt", language)
    gitignore_body = render_template(
        _read_text(os.path.join(KIT_ROOT, *gitignore_rel.split("/"))),
        project_name, effective_docs_root)
    already_ignored = draft_already_ignored(target, gitignore_body.strip())
    gitignore_existing = read_raw(os.path.join(target, ".gitignore"), language)
    gitignore_updated = update_gitignore(gitignore_existing, gitignore_body, already_ignored, language)
    label, category = _update_action(gitignore_existing, gitignore_updated, GIT_BEGIN, GIT_END,
                                     L("new"), L("replace_block"), L("append_block"), L("skip"))
    plan.add(label, ".gitignore", category,
             None if gitignore_updated is None
             else lambda: _write_with_backup(target, ".gitignore", gitignore_updated, language))

    # 两个设置文件：选中的合并钩子，另一个摘掉本套件的钩子；内容变了才进计划。
    kit_hooks = doc_hooks.hook_settings(options["python_cmd"])
    for key, rel in SETTINGS_FILES.items():
        current = settings_existing[key]
        if options["hooks"] == "on" and key == options["settings"]:
            updated = merge_hook_settings(current, kit_hooks, language)
            action = L("merge_hooks")
        else:
            updated = strip_hook_settings(current)
            action = L("remove_hooks")
        if updated == current:
            continue  # 不变：不写、也不占计划表的一行
        text = dump_settings(updated)
        existed = os.path.exists(settings_paths[key])
        plan.add(action, rel, "replace" if existed else "add",
                 lambda rel=rel, text=text: _write_with_backup(target, rel, text, language))

    # 预检：计划里每个目标路径都不能经祖先符号链接逃出目标目录。放在
    # dry-run 之前、plan.run() 之前，保证越界时一个文件都还没写。清单路径
    # 不在 Plan 里，也在这里一并校验。
    for _action, rel, _category, _apply in plan.items:
        _safe_target_path(target, rel)
    manifest_path = _safe_target_path(target, MANIFEST)

    # --json 只服务于 --dry-run 的动作表；单独给 --json 是用法错误。
    if getattr(args, "json", False) and not getattr(args, "dry_run", False):
        raise InstallerError(messages.t("install.err.json_needs_dry_run", language))

    # --dry-run：计划已经在内存里算完，只打印，不执行、不写清单、不跑自检。
    if getattr(args, "dry_run", False):
        if getattr(args, "json", False):
            payload = {
                "language": language,
                "docs_root": effective_docs_root,
                "actions": [{"action": action, "path": rel, "category": category}
                            for action, rel, category, _apply in plan.items],
                "summary": {category: plan.count(category)
                            for category in ("add", "replace", "keep", "skip", "delete")},
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(messages.t("install.msg.dry_run", language))
            print(plan.table())
        return 0

    plan.run()

    # 清单：内容与现有文件相同就不写（重复安装不会白白改文件）。
    manifest_data = {
        "kit_version": kit_version(language=language),
        # 保留首次安装时间：重复安装若刷新时间戳，清单每次都变，
        # 「第二次安装不改任何文件」的幂等性就被破坏了。
        "installed_at": (manifest or {}).get("installed_at")
        or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "language": language,
        "docs_root": effective_docs_root,
        "presets": list(presets),
        "hooks": {"enabled": options["hooks"] == "on",
                  "settings": options["settings"],
                  "python_cmd": options["python_cmd"]},
        "files": {rel: files[rel] for rel in sorted(files)},
    }
    manifest_text = json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n"
    if read_raw(manifest_path, language) != manifest_text:
        write_text_atomic(manifest_path, manifest_text)

    # 钩子自检：按将来真实的执行方式跑一次 selftest；没跑通只警告、不中止。
    selftest_ok = True
    if options["hooks"] == "on":
        selftest_ok, message = run_hook_selftest(target, options["python_cmd"], language=language)
        if selftest_ok:
            print(message)
        else:
            # 警告与修复建议只写标准错误；标准输出只保留正常结果。
            print(messages.t("install.msg.hook_warning", language, message=message),
                  file=sys.stderr)
            suggestion = "py -3" if os.name == "nt" else sys.executable
            print(messages.t("install.msg.hook_suggestion", language,
                             target=target, python=suggestion), file=sys.stderr)

    presets_text = (messages.t("install.list_separator", language).join(presets)
                    if presets else L("none"))
    hook_form = "shell form" if options["python_cmd"] is None else options["python_cmd"]
    print(messages.t("install.msg.installed", language,
                     version=kit_version(language=language), target=target))
    print(messages.t("install.msg.summary", language, add=plan.count("add"),
                     replace=plan.count("replace"), keep=plan.count("keep"),
                     skip=plan.count("skip")))
    print(plan.table())
    print(messages.t("install.msg.settings", language, docs=effective_docs_root,
                     presets=presets_text, hooks=options["hooks"],
                     settings=SETTINGS_FILES[options["settings"]], form=hook_form))
    return 1 if plan.count("keep") or not selftest_ok else 0


def _uninstall_text_file(target: str, rel: str, existing: str, updated: str,
                         language: str = doc_common.DEFAULT_LANGUAGE) -> None:
    """卸载时收口一个受管文本文件：没变化不动，变了先备份，只剩空白就删掉。

    文件必须已经存在（`existing` 是读到的原文）；内容没有变化时一个字节
    都不写。有变化时先用 `backup_file` 备份并打印「已备份」那一行，再看
    结果：`updated.strip()` 为空说明套件内容全摘掉、项目没留下东西，直接
    删除文件；否则原子写回。

    参数：target   —— 目标项目根
    参数：rel      —— 文件相对项目根的路径（用 / 分隔）
    参数：existing —— 读到的原文（非 None）
    参数：updated  —— 摘掉受管块之后的新文本
    返回：None
    """
    if updated == existing:
        return
    path = _safe_target_path(target, rel, language)
    backup = backup_file(path)
    if backup is not None:
        print(messages.t("install.msg.backup", language, backup=backup, original=rel))
    if not updated.strip():
        os.remove(path)
        return
    write_text_atomic(path, updated)


def _manifest_path(target: str, rel,
                   language: str = doc_common.DEFAULT_LANGUAGE) -> str:
    """把清单里的相对路径变成目标目录内的绝对路径，拒绝任何越界写法。

    允许的只有「普通相对路径」：非空字符串、不以 `/` 或 `\\` 开头、不带
    盘符或 UNC 前缀、按 `/`（也接受 `\\`）拆开后没有空段 / `.` / `..`。
    然后做两次包含性检查：`abspath` 之后必须仍在目标目录内；父目录的
    `realpath` 也必须仍在目标目录内（父目录是指向外面的符号链接时拒绝）。
    路径最后一项本身是符号链接时不拦——`os.remove` 删的是链接本身，不会
    顺着链接删到外面。

    参数：target —— 目标项目根
    参数：rel    —— 清单里的相对路径；类型不对也按非法处理
    返回：str，目标目录内的绝对路径
    异常：InstallerError —— 路径不是字符串、为空、是绝对 / 盘符 / UNC 形式，
                           含 `.` / `..` / 空段，或解析后落在目标目录外
    """
    if not isinstance(rel, str) or not rel:
        raise InstallerError(messages.t("install.err.manifest_path_type", language, value=rel))
    normalized = rel.replace("\\", "/")
    drive, _rest = ntpath.splitdrive(normalized)  # 识别 C: 与 \\server\share
    if drive or normalized.startswith("/"):
        raise InstallerError(messages.t("install.err.manifest_path_not_relative", language,
                                        value=rel))
    parts = normalized.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise InstallerError(messages.t("install.err.manifest_path_segments", language,
                                        value=rel))
    target_abs = os.path.abspath(target)
    path_abs = os.path.abspath(os.path.join(target_abs, *parts))
    if not _is_within(target_abs, path_abs):
        raise InstallerError(messages.t("install.err.manifest_path_outside", language,
                                        value=rel))
    # 父目录再按真实路径检查一次：父目录是符号链接时 os.remove 会跟进去。
    parent_real = os.path.realpath(os.path.dirname(path_abs))
    if not _is_within(os.path.realpath(target_abs), parent_real):
        raise InstallerError(messages.t("install.err.manifest_path_symlink", language,
                                        value=rel))
    return path_abs


def _is_within(root: str, path: str) -> bool:
    """判断 path 是否等于 root 或在 root 之下（用 `os.path.commonpath`）。

    参数：root —— 根目录的绝对路径
    参数：path —— 要检查的绝对路径
    返回：bool，在 root 内为 True；跨盘符等无法比较时为 False
    """
    try:
        return os.path.commonpath([root, path]) == root
    except ValueError:  # Windows 跨盘符：commonpath 无法比较
        return False


def _delete_empty_parents(path: str, stop: str) -> None:
    """从被删文件的父目录开始往上删掉已经被清空的目录，到 stop 为止。

    只删内容为空的普通目录（非符号链接）；碰到非空目录、符号链接、`stop`
    本身（`os.path.abspath` 相等）或文件系统根就停。目标目录本身永远不删。

    参数：path —— 刚刚删除、且已经过 `_manifest_path` 校验的文件路径
    参数：stop —— 停止位置（目标项目根）
    返回：None
    """
    stop = os.path.abspath(stop)
    folder = os.path.dirname(os.path.abspath(path))
    while os.path.abspath(folder) != stop:
        if not os.path.isdir(folder) or os.path.islink(folder) or os.listdir(folder):
            return
        os.rmdir(folder)
        parent = os.path.dirname(folder)
        if parent == folder:  # 已经到文件系统根
            return
        folder = parent


def _is_uninstall_whitelisted(rel: str) -> bool:
    """判断清单里的路径是否属于卸载允许删除的范围。

    只认两类路径：`tools/doc_kit/` 目录下的文件，以及七个已知 skill 的
    `.claude/skills/<名>/SKILL.md`。清单可能被手改或混入伪造条目（例如
    把项目的 `AGENTS.md` 登记成套件文件），白名单之外的一律不删，计入
    保留并给出警告。

    参数：rel —— 清单里的相对路径；/ 与 \\ 分隔都接受
    返回：bool，在白名单内为 True
    """
    normalized = rel.replace("\\", "/")
    if normalized.startswith("tools/doc_kit/"):
        return True
    parts = normalized.split("/")
    return (len(parts) == 4 and parts[0] == ".claude" and parts[1] == "skills"
            and parts[2] in SKILLS and parts[3] == "SKILL.md")


def _is_superseded_skill_rel(rel: str) -> bool:
    """判断清单里的路径是不是被改名淘汰的旧 skill 文件。

    0.4.x 的 skill 目录叫 `doc-*`，1.0 起统一为 `doc-kit-*`。旧的
    `.claude/skills/doc-*/SKILL.md` 留在项目里会让 Claude 同时加载两套流程，
    所以升级时自动清理。只认这一种固定形状，且调用方只在内容仍等于清单哈希
    时才真正删除；被项目改过的保留并提示。

    参数：rel —— 清单里的相对路径；/ 与 \\ 分隔都接受
    返回：bool，是「已不在当前 SKILLS 里的 skill 文件」时为 True
    """
    parts = rel.replace("\\", "/").split("/")
    return (len(parts) == 4 and parts[0] == ".claude" and parts[1] == "skills"
            and parts[2] not in SKILLS and parts[3] == "SKILL.md")


def run_uninstall(args) -> int:
    """执行一次卸载：只删清单登记且未被项目修改的文件，项目内容一律保留。

    步骤：
    1. 目标目录必须存在；
    2. 必须能读到套件清单，没有清单就没法区分套件文件与项目文件，直接中止；
    3. 预检清单里的每个路径都必须落在目标目录内（`_manifest_path`），
       不安全就以退出码 2 中止，一个文件都不删；
    4. 预检 `AGENTS.md` / `CLAUDE.md` / `.gitignore` 的现有内容与摘块结果，
       两个设置文件的读取与 `strip_hook_settings` 也在这里完成——任何读取
       或解析失败都在删除之前中止；
    5. 预检清单 `files` 里每个文件的处置：不在白名单（`tools/doc_kit/` 或
       `.claude/skills/<SKILLS 里的名字>/SKILL.md`）→ 保留并警告；目标不
       存在 → 跳过；没给 `--force` 且当前哈希与登记值不同（项目改过）→
       保留；否则 → 删除；
    6. 预检通过后才执行：删除文件、写回受管文本与设置文件（写前备份）；
    7. 删除 `tools/doc_kit/__pycache__/`，最后才删清单（仅在没有保留时），
       再从每个删掉的文件往上清空空目录；
    8. 打印动作计数与「已保留」说明。

    卸载不碰 `docs/` 下的任何文件、约定块与 CLAUDE.md 补充区的正文，也不碰
    `tools/doc_kit/lint_baseline.json`。

    参数：args —— `parse_args` 返回的命名空间
    返回：int，0 表示没有保留的文件；1 表示有「保留（项目改过）」的文件
    异常：InstallerError —— 目标目录不存在、没有清单、清单路径越界或清单损坏
    """
    # 1. 目标目录必须已经存在（与安装一致，避免对着一片空白动手）。
    target = os.path.abspath(args.target)
    language = (getattr(args, "language", None) or _target_language(target))
    if not os.path.isdir(target):
        raise InstallerError(messages.t("install.err.target_missing", language, target=target))

    # 2. 没有清单就分不清哪些文件是套件装的，不猜，直接中止。
    manifest = load_manifest(target, language)
    if manifest is None:
        raise InstallerError(messages.t("install.err.no_manifest", language, target=target))

    force = getattr(args, "force", False)
    manifest_files = manifest.get("files", {})

    # 3. 预检清单路径：全部通过才继续；有越界路径就中止，不会删到目标外。
    entries = []  # [(相对路径, 目标内的绝对路径, 登记的哈希)]
    for rel in sorted(manifest_files):
        entries.append((rel, _manifest_path(target, rel, language), manifest_files[rel]))
    manifest_path = _manifest_path(target, MANIFEST, language)

    # 4a. 预检 AGENTS.md：核心块整块删，约定块只摘首尾标记、正文留给项目。
    #     固定路径同样先过 `_safe_target_path`：祖先目录是指向目标外的符号
    #     链接时，连读带写都要拒绝。
    agents_text = read_raw(_safe_target_path(target, "AGENTS.md", language), language)
    agents_updated = None
    if agents_text is not None:
        _ensure_complete_block(agents_text, CORE_BEGIN, CORE_END, language)
        _ensure_complete_block(agents_text, CONV_BEGIN, CONV_END, language)
        agents_updated = remove_block(agents_text, CORE_BEGIN, CORE_END)
        agents_updated = remove_block(agents_updated, CONV_BEGIN, CONV_END, keep_body=True)

    # 4b. 预检 CLAUDE.md：只摘引用块，项目补充区原样不动。
    claude_text = read_raw(_safe_target_path(target, "CLAUDE.md", language), language)
    claude_updated = None
    if claude_text is not None:
        _ensure_complete_block(claude_text, CLAUDE_BEGIN, CLAUDE_END, language)
        claude_updated = remove_block(claude_text, CLAUDE_BEGIN, CLAUDE_END)

    # 4c. 预检 .gitignore：草稿本还在就保留受管块；草稿本没了才摘。
    gitignore_text = read_raw(_safe_target_path(target, ".gitignore", language), language)
    if gitignore_text is not None:
        _ensure_complete_block(gitignore_text, GIT_BEGIN, GIT_END, language)
    gitignore_updated = None
    if gitignore_text is not None:
        profile = doc_common.profile(language)
        docs_root = manifest.get("docs_root")
        if not isinstance(docs_root, str) or not docs_root:
            docs_root = profile["docs_root"]
        draft_rel = docs_root + "/" + profile["memory_scratch"]
        draft_path = _manifest_path(target, draft_rel, language)
        if not os.path.isfile(draft_path):
            gitignore_updated = remove_block(gitignore_text, GIT_BEGIN, GIT_END)

    # 4d. 预检两个设置文件：读不出来（注释、非严格 JSON 等）就在这里中止。
    settings_plans = []  # [(相对路径, 要写回的文本)]
    for rel in SETTINGS_FILES.values():
        path = _safe_target_path(target, rel, language)
        current = read_settings(path, language)
        updated = strip_hook_settings(current)
        if updated != current:
            settings_plans.append((rel, dump_settings(updated)))

    # 5. 预检清单文件的处置（只读哈希，不删不写）。白名单之外的路径一律
    #    不删（清单可能被伪造），计入保留并在执行后给出警告。
    delete_paths = []  # 要删的文件（都已通过 _manifest_path 校验）
    kept_rels = []     # 保留（项目改过）的相对路径
    outside_whitelist = []  # 清单里不在卸载白名单内的路径（保留并警告）
    skipped = 0
    for rel, path, recorded in entries:
        if not _is_uninstall_whitelisted(rel):
            kept_rels.append(rel)
            outside_whitelist.append(rel)
            continue
        if not os.path.exists(path):
            skipped += 1
            continue
        if not force and (not isinstance(recorded, str)
                          or sha256_file(path, language) != recorded):
            kept_rels.append(rel)
            continue
        delete_paths.append(path)

    # 6. 预检全部通过，开始执行：先删套件文件，再写回受管文本与设置。
    for path in delete_paths:
        os.remove(path)

    if agents_text is not None:
        _uninstall_text_file(target, "AGENTS.md", agents_text, agents_updated, language)
    if claude_text is not None:
        _uninstall_text_file(target, "CLAUDE.md", claude_text, claude_updated, language)
    if gitignore_updated is not None:
        _uninstall_text_file(target, ".gitignore", gitignore_text, gitignore_updated, language)

    # 两个设置文件都摘掉本套件的钩子；外来的钩子与其它键原样保留。
    for rel, text in settings_plans:
        path = _safe_target_path(target, rel, language)
        backup = backup_file(path)
        if backup is not None:
            print(messages.t("install.msg.backup", language, backup=backup, original=rel))
        write_text_atomic(path, text)

    # 7. 清掉导入产生的字节码缓存；清单最后删，且只在没有保留的文件时删。
    shutil.rmtree(os.path.join(target, "tools", "doc_kit", "__pycache__"), ignore_errors=True)
    deleted = len(delete_paths)  # 清单登记的文件里真正删掉的个数（不含清单本身）
    if not kept_rels and os.path.exists(manifest_path):
        os.remove(manifest_path)
        delete_paths.append(manifest_path)
    for path in delete_paths:
        _delete_empty_parents(path, target)

    # 8. 打印计数与保留的文件；有保留时退出码 1。白名单外的清单条目单独
    #    写标准错误：它们是被拒绝删除的，不是「项目改过」。
    for rel in outside_whitelist:
        print(messages.t("install.uninstall.warn_out_of_scope", language, rel=rel),
              file=sys.stderr)
    print(messages.t("install.uninstall.summary", language, delete=deleted,
                     keep=len(kept_rels), skip=skipped))
    for rel in kept_rels:
        print(_action_line(messages.t("install.label.keep", language), rel))
    print(messages.t("install.uninstall.kept", language))
    return 1 if kept_rels else 0


def _target_language_from_manifest(target: str) -> str:
    """尽量从目标清单 / 配置取语言；读不到时用中文。"""
    try:
        manifest = load_manifest(target)
    except InstallerError:
        manifest = None
    if isinstance(manifest, dict) and manifest.get("language") in doc_common.LANGUAGES:
        return manifest["language"]
    return _target_language(target)


def _modified_files(target: str, manifest: dict, language: str) -> list:
    """清单登记过、但内容与登记哈希不同（或已丢失）的文件。"""
    changed = []
    for rel, recorded in (manifest.get("files") or {}).items():
        path = os.path.join(target, *rel.split("/"))
        if not os.path.isfile(path):
            changed.append(rel)
            continue
        if not isinstance(recorded, str) or sha256_file(path, language) != recorded:
            changed.append(rel)
    return sorted(changed)


def _leftover_files(manifest: dict, language: str) -> list:
    """清单登记过、套件源里已经不存在的文件（按语言资产范围）。"""
    owned = set(kit_owned_files(language=language))
    return sorted(rel for rel in (manifest.get("files") or {}) if rel not in owned)


def _parse_target_only(argv, prog: str, description: str, language: str):
    """解析 doctor / status 的公共参数：只有 --target。"""
    parser = argparse.ArgumentParser(prog=prog, description=description)
    parser.add_argument("--target", default=".", help=messages.t("install.cli.target_help", language))
    return parser.parse_args(argv)


def run_status(argv=None) -> int:
    """`doc-kit status`：只读摘要，不改任何文件。

    输出套件版本、文档根、语言、钩子开关与设置文件、清单记录的安装时间、
    遗留文件数与「被项目改过」的文件数。目标没有清单时返回 2。

    参数：argv —— 子命令之后的参数（只有 --target）
    返回：int，0 正常 / 2 没有清单或读取失败
    """
    args = _parse_target_only(argv or [], "doc-kit status",
                              messages.t("install.status.title_help", doc_common.DEFAULT_LANGUAGE),
                              doc_common.DEFAULT_LANGUAGE)
    target = os.path.abspath(args.target)
    language = _target_language_from_manifest(target)
    try:
        manifest = load_manifest(target, language)
    except InstallerError as exc:
        print(messages.t("install.msg.error", language, error=exc), file=sys.stderr)
        return 2
    if manifest is None:
        print(messages.t("install.status.no_manifest", language, target=target),
              file=sys.stderr)
        return 2
    hooks = manifest.get("hooks") if isinstance(manifest.get("hooks"), dict) else {}
    print(messages.t("install.status.title", language,
                     version=manifest.get("kit_version") or kit_version(language=language)))
    print(messages.t("install.status.docs_root", language,
                     value=manifest.get("docs_root") or ""))
    print(messages.t("install.status.language", language,
                     value=manifest.get("language") or doc_common.DEFAULT_LANGUAGE))
    print(messages.t("install.status.hooks", language,
                     state=messages.t("install.status.on" if hooks.get("enabled", True)
                                      else "install.status.off", language),
                     settings=SETTINGS_FILES.get(hooks.get("settings"), "")))
    print(messages.t("install.status.installed_at", language,
                     value=manifest.get("installed_at") or messages.t(
                         "install.version.unknown", language)))
    print(messages.t("install.status.leftovers", language,
                     count=len(_leftover_files(manifest, language))))
    print(messages.t("install.status.modified", language,
                     count=len(_modified_files(target, manifest, language))))
    return 0


def _doctor_add(results, level, key, language, **kwargs):
    """追加一条 doctor 结果并返回这条文本，便于立即打印。"""
    detail = messages.t(key, language, **kwargs)
    results.append(level)
    return messages.t("install.doctor.item", language,
                      level=messages.t("install.level." + level, language), detail=detail)


def run_doctor(argv=None) -> int:
    """`doc-kit doctor`：只读诊断，逐项给正常 / 警告 / 错误与修复建议。

    检查 Python 版本、套件源完整、清单可读与哈希格式、config 与清单一致、
    钩子条目与 selftest、文档骨架缺失、版本一致。退出码 0 全正常、1 有警告、
    2 有错误。

    参数：argv —— 子命令之后的参数（只有 --target）
    返回：int，退出码见上
    """
    args = _parse_target_only(argv or [], "doc-kit doctor",
                              messages.t("install.doctor.title_help", doc_common.DEFAULT_LANGUAGE),
                              doc_common.DEFAULT_LANGUAGE)
    target = os.path.abspath(args.target)
    language = _target_language_from_manifest(target)
    results = []
    lines = []

    def add(level, key, **kwargs):
        lines.append(_doctor_add(results, level, key, language, **kwargs))

    # 1. Python 版本
    problem = check_python(language=language)
    version = "%d.%d" % (sys.version_info[0], sys.version_info[1])
    if problem:
        add("error", "install.python.too_old", major=sys.version_info[0],
            minor=sys.version_info[1])
    else:
        add("ok", "install.doctor.python", version=version)

    # 2. 套件源完整（只在有源时检查）
    if os.path.isdir(os.path.join(KIT_ROOT, "kit")):
        missing = missing_kit_files(language=language)
        if missing:
            add("error", "install.doctor.source_missing", files="、".join(missing[:5]))
        else:
            add("ok", "install.doctor.source_ok")
    else:
        add("warning", "install.doctor.source_absent")

    try:
        manifest = load_manifest(target, language)
    except InstallerError as exc:
        add("error", "install.doctor.manifest_failed", error=exc)
        manifest = None
    else:
        if manifest is None:
            add("error", "install.doctor.manifest_failed",
                error=messages.t("install.status.no_manifest", language, target=target))
        else:
            add("ok", "install.doctor.manifest_ok")

    if manifest is not None:
        # 3. 哈希格式：清单里不合法的值已被规范成 None，统计这些键。
        raw_path = os.path.join(target, *MANIFEST.split("/"))
        bad_hashes = 0
        try:
            with open(raw_path, encoding="utf-8-sig") as handle:
                raw = json.load(handle)
            values = raw.get("files") if isinstance(raw, dict) else None
            if isinstance(values, dict):
                bad_hashes = sum(1 for value in values.values()
                                 if not (isinstance(value, str)
                                         and _HEX64_RE.fullmatch(value)))
        except (OSError, ValueError):
            pass
        if bad_hashes:
            add("warning", "install.doctor.hash_bad", count=bad_hashes)
        changed = _modified_files(target, manifest, language)
        missing_files = [rel for rel in changed
                         if not os.path.isfile(os.path.join(target, *rel.split("/")))]
        modified = [rel for rel in changed if rel not in missing_files]
        if missing_files:
            add("warning", "install.doctor.file_missing", count=len(missing_files),
                example=missing_files[0])
        elif modified:
            add("ok", "install.doctor.modified_ok", count=len(modified))

        # 4. config 与清单一致
        try:
            config = doc_common.load_config(target)
        except doc_common.ConfigError as exc:
            add("error", "install.doctor.config_failed", error=exc)
        else:
            config_problem = None
            for key in ("docs_root", "language"):
                if config.get(key) != manifest.get(key):
                    config_problem = (key, config.get(key), manifest.get(key))
                    break
            if config_problem:
                add("warning", "install.doctor.config_mismatch",
                    key=config_problem[0], config=config_problem[1],
                    manifest=config_problem[2])
            else:
                add("ok", "install.doctor.config_ok")

        hooks = manifest.get("hooks") if isinstance(manifest.get("hooks"), dict) else {}
        settings_rel = SETTINGS_FILES.get(hooks.get("settings"), SETTINGS_FILES["project"])
        settings_path = _safe_target_path(target, settings_rel, language)
        if hooks.get("enabled", True) and os.path.isfile(settings_path):
            try:
                settings_text = _read_text(settings_path)
            except InstallerError:
                settings_text = ""
            present = [name for _event, _matcher, name, _timeout in doc_hooks.HOOK_EVENTS
                       if name in settings_text]
            missing = [name for _event, _matcher, name, _timeout in doc_hooks.HOOK_EVENTS
                       if name not in present]
            if missing:
                add("warning", "install.doctor.hooks_missing", count=len(missing),
                    example=missing[0])
            else:
                ok, message = run_hook_selftest(target, hooks.get("python_cmd"),
                                                language=language)
                if ok:
                    add("ok", "install.doctor.hooks_ok")
                else:
                    add("warning", "install.doctor.hooks_selftest", reason=message)

        # 6. 骨架缺失
        profile = doc_common.profile(language)
        docs_root = manifest.get("docs_root") or profile["docs_root"]
        missing_skel = [rel for rel in doc_common.skeleton_files(language)
                        if not os.path.exists(os.path.join(target, *docs_root.split("/"),
                                                           *rel.split("/")))]
        if missing_skel:
            add("warning", "install.doctor.skeleton_missing", count=len(missing_skel),
                example=missing_skel[0])
        else:
            add("ok", "install.doctor.skeleton_ok")

        # 7. 版本一致
        source_version = kit_version(language=language)
        manifest_version = manifest.get("kit_version")
        if manifest_version != source_version:
            add("warning", "install.doctor.version_mismatch",
                manifest=manifest_version, source=source_version)
        else:
            add("ok", "install.doctor.version_ok", version=source_version)

    for line in lines:
        print(line)
    counts = {level: results.count(level) for level in ("ok", "warning", "error")}
    print(messages.t("install.doctor.summary", language, **counts))
    if counts["error"]:
        return 2
    if counts["warning"]:
        return 1
    return 0


def _legacy_task_artifacts(target: str, docs_root: str, language: str):
    """检测旧任务生成物：返回 (旧任务文档数, 旧索引模板, 冗余视图数)。

    冗余视图只在新格式索引上统计，避免旧索引同时报 migrate-index 与 compact
    两个提示；解析失败时按 0 处理，安装流程保持不中断。
    """
    prof = doc_common.profile(language)
    base = os.path.join(target, *docs_root.split("/"))
    index_path = os.path.join(base, *prof["task_index"].split("/"))
    text = read_raw(index_path, language) or ""
    headers = prof["task_registry_headers"]
    new_header = "%s | %s" % (headers["number"], headers["title"])
    old_index = (("按实施顺序" in text or "序号" in text
                  or "By implementation order" in text)
                 and new_header not in text)
    task_dir = os.path.join(base, *prof["task_dir"].split("/"))
    count = 0
    try:
        for name in os.listdir(task_dir):
            if name.endswith(prof["task_suffix"]):
                count += 1
    except OSError:
        pass
    views = 0
    if not old_index:
        try:
            import doc_flow
            views = len(doc_flow.legacy_task_views(text, prof))
        except Exception:
            views = 0
    if not old_index and count:
        # 索引已是新格式时，只提示尚未按编号登记的旧任务原文；已登记的
        # 历史原文（如 doc-kit-ref 自己的 tasks/*任务.md）不该每次升级都提醒。
        try:
            import doc_flow
            root = os.path.realpath(os.path.abspath(target))
            config = doc_common.load_config(root)
            count = len(doc_flow._unregistered_legacy_docs(root, config))
        except Exception:
            pass  # 计算失败时保留原始计数，保守提醒
    return count, old_index, views


def _print_legacy_hint(target: str, language: str) -> None:
    """升级后提示旧任务生成物的迁移 / 清理入口；没有旧生成物时静默。"""
    try:
        config = doc_common.load_config(target)
    except doc_common.ConfigError:
        return
    docs_root = os.path.relpath(doc_common.docs_root(target, config), target)
    docs_root = docs_root.replace(os.sep, "/")
    count, old_index, views = _legacy_task_artifacts(target, docs_root, language)
    if count or old_index:
        print(messages.t("install.msg.legacy_tasks", language, count=count))
    if views:
        print(messages.t("install.msg.legacy_task_views", language, count=views))


def _ask_language(args) -> None:
    """首次安装时问一次资产语言，把结果写回 `args.language`。

    只在「命令行没给 --language、目标还没有清单语言、且处于真实终端」时
    询问；`--yes`、非交互、升级（清单已有语言）都不问，保持默认中文。
    回车或任何不认识的值都按中文处理，避免把非法值写进清单。

    参数：args —— `parse_args` 返回的命名空间（会就地写 `language`）
    返回：None
    """
    if args.language is not None or getattr(args, "yes", False):
        return
    try:
        manifest = load_manifest(os.path.abspath(args.target))
    except InstallerError:
        return                       # 清单坏了：让 run_install 去报明确错误
    if isinstance(manifest, dict) and manifest.get("language"):
        return                       # 升级：沿用清单记录，不再追问
    title = messages.t("install.menu.language_title", doc_common.DEFAULT_LANGUAGE)
    options = [("zh", messages.t("install.menu.lang.zh", doc_common.DEFAULT_LANGUAGE)),
               ("en", messages.t("install.menu.lang.en", doc_common.DEFAULT_LANGUAGE))]
    choice = _select_menu(title, options, 0)
    if choice == "en":
        args.language = "en"


def main(argv=None) -> int:
    """安装器的命令行入口：统一编码、解析参数、分发到安装流程。

    先把标准输出与标准错误能 reconfigure 就设成 UTF-8（Windows 管道默认
    不是，中文会乱码），再解析命令行。`--uninstall` 为真时走卸载流程
    （与 `--dry-run` 同时给出会以退出码 2 拒绝），否则走安装流程。Python
    版本不够或流程抛出 `InstallerError`（含 `SettingsError`）与 `OSError`
    时，把中文消息以「错误：」开头写到标准错误并返回 2；其他异常照常往外
    抛，方便排查。

    参数：argv —— 命令行参数列表；None 表示读 `sys.argv[1:]`
    返回：int，安装或卸载流程的退出码（0 成功、1 有警告、2 中止）
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass  # 不是真实的文本流（如被重定向到不可重配的对象）：保持原样

    argv = _normalize_argv(list(sys.argv[1:] if argv is None else argv))
    if argv and argv[0] == "doctor":
        return run_doctor(argv[1:])
    if argv and argv[0] == "status":
        return run_status(argv[1:])
    if argv and argv[0] == "flow":
        # 轻量流程子命令：任务开始 / 检查 / 收尾；实现在 doc_flow.py。
        # 延迟导入，避免安装器在不需要时加载额外的模块。
        import doc_flow
        return doc_flow.main(argv[1:])
    args = parse_args(argv)
    language = args.language or doc_common.DEFAULT_LANGUAGE
    problem = check_python(language=language)
    if problem:
        print(messages.t("install.msg.error", language, error=problem), file=sys.stderr)
        return 2
    try:
        if args.uninstall:
            if args.dry_run:
                raise InstallerError(messages.t("install.err.uninstall_dry_run", language))
            return run_uninstall(args)
        interactive = _interactive() and not args.yes
        if not args.dry_run:
            print(messages.t("install.msg.setting_up", language,
                             target=os.path.abspath(args.target)))
        if not args.dry_run and interactive:
            _ask_language(args)
            language = args.language or doc_common.DEFAULT_LANGUAGE
            keeps = _keeps_preview(args.target, language)
            if keeps:
                print(messages.t("install.msg.keeps_found", language, count=len(keeps)))
                for rel in keeps[:10]:
                    print("  - " + rel)
                if len(keeps) > 10:
                    print(messages.t("install.msg.keeps_more", language, count=len(keeps)))
                if _ask(messages.t("install.ask.overwrite_all", language), False, language):
                    args.force = True
        code = run_install(args)
        if not args.dry_run:
            _offer_optional_deps(interactive, args.yes, language)
            print(messages.t("install.msg.next_step", language))
            _print_legacy_hint(args.target, language)
        return code
    except (InstallerError, OSError) as exc:
        print(messages.t("install.msg.error", language, error=exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
