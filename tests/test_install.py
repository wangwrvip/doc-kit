"""安装器的文本装配测试。

覆盖受管块的切分 / 替换 / 删除、约定区与 CLAUDE.md 的合并规则、
模板渲染、.gitignore 去重以及项目名识别。测试把安装器的行为钉在
设计 5.2 / 5.9 的约定上，后续任务按这些函数签名装配实际文件。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import argparse  # noqa: E402
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402

import doc_common  # noqa: E402
import doc_hooks  # noqa: E402
import doc_lint  # noqa: E402
import install  # noqa: E402
import test_templates as tpl  # noqa: E402

copy_kit = kitpath.copy_kit  # noqa: E402

KIT = kitpath.KIT_ROOT
CORE_B, CORE_E = install.CORE_BEGIN, install.CORE_END


class TestConstants(unittest.TestCase):
    def test_markers_and_names_are_fixed(self):
        self.assertEqual([install.CORE_BEGIN, install.CORE_END, install.CONV_BEGIN, install.CONV_END,
                          install.CLAUDE_BEGIN, install.CLAUDE_END],
                         ["<!-- doc-kit:core begin -->", "<!-- doc-kit:core end -->",
                          "<!-- doc-kit:conventions begin -->", "<!-- doc-kit:conventions end -->",
                          "<!-- doc-kit:claude begin -->", "<!-- doc-kit:claude end -->"])
        self.assertEqual((install.GIT_BEGIN, install.GIT_END), ("# >>> doc-kit begin >>>", "# <<< doc-kit end <<<"))
        self.assertEqual(install.PRESET_RULES_MARKER, "<!-- doc-kit:preset-check-rules -->")
        self.assertEqual(install.SKILLS, ("doc-kit-init", "doc-kit-sync", "doc-kit-memory",
                                          "doc-kit-organize", "doc-kit-check", "doc-kit-audit",
                                          "doc-kit-task", "doc-kit-plan", "doc-kit-resume",
                                          "doc-kit-i18n", "doc-kit-triage", "doc-kit-release"))
        self.assertEqual(install.PRESETS, ("c-cpp-embedded", "windows-powershell"))
        self.assertEqual(install.MANIFEST, "tools/doc_kit/kit_manifest.json")
        self.assertEqual(install.CLAUDE_REF_BODY,
                         "@AGENTS.md\n\n> 上面一行把 `AGENTS.md` 的规则引进本文件；这个块由 doc-kit 维护，"
                         "安装后不再改动。下面是这个项目自己的补充内容。\n")


class TestBlocks(unittest.TestCase):
    def test_render_block(self):
        self.assertEqual(install.render_block("<b>", "<e>", "正文\n\n"), "<b>\n正文\n<e>\n")

    def test_split_block(self):
        self.assertEqual(install.split_block("甲\n<b>\n块内\n<e>\n乙\n", "<b>", "<e>"), ("甲\n", "块内\n", "乙\n"))
        self.assertEqual(install.split_block("甲\n", "<b>", "<e>"), ("甲\n", None, ""))
        self.assertEqual(install.split_block("甲\n<b>\n块内\n", "<b>", "<e>"), ("甲\n", "块内\n", ""))

    def test_upsert_appends_with_one_blank_line(self):
        self.assertEqual(install.upsert_block("甲\n", "<b>", "<e>", "新"), "甲\n\n<b>\n新\n<e>\n")
        self.assertEqual(install.upsert_block("", "<b>", "<e>", "新"), "<b>\n新\n<e>\n")

    def test_upsert_replaces_and_keeps_the_rest_byte_for_byte(self):
        text = "甲\r\n<b>\r\n旧\r\n<e>\r\n乙\r\n"
        self.assertEqual(install.upsert_block(text, "<b>", "<e>", "新"), "甲\r\n<b>\r\n新\r\n<e>\r\n乙\r\n")
        self.assertEqual(install.upsert_block("甲\n<b>\n旧\n<e>\n\n乙\n", "<b>", "<e>", "新"), "甲\n<b>\n新\n<e>\n\n乙\n")

    def test_remove_block(self):
        remove = install.remove_block
        self.assertEqual(remove("甲\n\n<b>\n旧\n<e>\n\n乙\n", "<b>", "<e>"), "甲\n\n乙\n")
        self.assertEqual(remove("<b>\n旧\n<e>\n\n乙\n", "<b>", "<e>"), "乙\n")
        self.assertEqual(remove("甲\n\n<b>\n旧\n<e>\n", "<b>", "<e>"), "甲\n")
        self.assertEqual(remove("甲\n\n乙\n", "<b>", "<e>"), "甲\n\n乙\n")            # 没有块：原样

    def test_remove_block_keeping_the_body(self):
        remove = install.remove_block
        self.assertEqual(remove("甲\n\n<b>\n约定正文\n<e>\n\n乙\n", "<b>", "<e>", keep_body=True), "甲\n\n约定正文\n\n乙\n")
        self.assertEqual(remove("甲\n\n<b>\n\n<e>\n\n乙\n", "<b>", "<e>", keep_body=True), "甲\n\n乙\n")


class TestAgentsAndClaude(unittest.TestCase):
    CORE = "核心正文\n"
    CONV = "## 甲\n\n待填写\n"
    SKEL = "# 项目\n\n骨架\n"

    def test_new_agents_md(self):
        self.assertEqual(install.update_agents_md(None, self.CORE, self.CONV, False),
                         CORE_B + "\n" + self.CORE + CORE_E + "\n\n"
                         + install.CONV_BEGIN + "\n" + self.CONV + install.CONV_END + "\n")

    def test_existing_agents_md_gets_blocks_appended_once(self):
        out = install.update_agents_md("我的规则\n", self.CORE, self.CONV, False)
        self.assertTrue(out.startswith("我的规则\n\n" + CORE_B))
        self.assertTrue(out.endswith(install.CONV_END + "\n"))
        self.assertIsNone(install.update_agents_md("我的规则\n", self.CORE, self.CONV, True))     # 升级不补回

    def test_upgrade_replaces_core_but_never_the_conventions(self):
        old = install.update_agents_md(None, self.CORE, self.CONV, False)
        edited = install.upsert_block(old, install.CONV_BEGIN, install.CONV_END, "## 甲\n\n项目改过的约定\n")
        out = install.update_agents_md(edited, "新核心\n", self.CONV, True)
        self.assertEqual(install.split_block(out, CORE_B, CORE_E)[1], "新核心\n")
        self.assertEqual(install.split_block(out, install.CONV_BEGIN, install.CONV_END)[1], "## 甲\n\n项目改过的约定\n")
        self.assertIsNone(install.update_agents_md(out, "新核心\n", "随便\n", True))                # 没有变化

    def test_removed_block_is_not_added_back_on_upgrade(self):
        text = install.remove_block(install.update_agents_md(None, self.CORE, self.CONV, False), CORE_B, CORE_E)
        self.assertIsNone(install.update_agents_md(text, "新核心\n", self.CONV, True))     # 升级不补回被删的块

    def test_new_claude_md(self):
        out = install.update_claude_md(None, "引用正文", self.SKEL, False)
        self.assertEqual(out, install.CLAUDE_BEGIN + "\n引用正文\n" + install.CLAUDE_END + "\n\n" + self.SKEL)

    def test_claude_md_cases(self):
        new_ref = install.CLAUDE_BEGIN + "\n新\n" + install.CLAUDE_END
        old_ref = install.CLAUDE_BEGIN + "\n旧\n" + install.CLAUDE_END
        # 升级：引用块已存在就完全不动（不读不写），正文保持项目的样子
        self.assertIsNone(install.update_claude_md(old_ref + "\n\n正文\n", "新", None, True))
        # 首次安装：引用块已存在则写成这次的内容
        self.assertEqual(install.update_claude_md(old_ref + "\n\n正文\n", "新", "骨架\n", False),
                         new_ref + "\n\n正文\n")
        self.assertIsNone(install.update_claude_md("# 项目\n\n@AGENTS.md\n\n正文\n", "新", None, True))   # 已有引入
        self.assertIsNone(install.update_claude_md("# 项目\n\n正文\n", "新", None, True))               # 升级不补
        self.assertEqual(install.update_claude_md("# 项目\n\n正文\n", "新", None, False),             # 首次：插到顶部
                         new_ref + "\n\n# 项目\n\n正文\n")
        self.assertEqual(install.update_claude_md(None, "新", "骨架\n", True),                       # 升级时文件被删了：重建
                         new_ref + "\n\n骨架\n")


class TestGitignoreAndName(unittest.TestCase):
    def test_gitignore(self):
        draft = "docs/开发文档/记忆/草稿本.md"
        block = install.GIT_BEGIN + "\n" + draft + "\n" + install.GIT_END + "\n"
        self.assertEqual(install.update_gitignore(None, draft, False), block)
        self.assertEqual(install.update_gitignore("build/\n", draft, False), "build/\n\n" + block)
        self.assertIsNone(install.update_gitignore("build/\n", draft, True))        # 已被别的规则忽略：不加
        self.assertIsNone(install.update_gitignore(draft + "\n", draft, False))     # 原来的文件里已有这一行：不重复
        self.assertIsNone(install.update_gitignore(block, draft, False))            # 已经一样：不加
        moved = install.update_gitignore(block, "docs/记忆/草稿本.md", False)       # 换了文档根：改受管块
        self.assertEqual(moved, install.GIT_BEGIN + "\ndocs/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_project_name(self):
        root = kitpath.make_project(git=True)
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(install.detect_project_name(root), os.path.basename(root))       # 没有 origin → 目录名
        kitpath.git("remote", "add", "origin", "http://example.invalid/team/Widget.git", cwd=root)
        self.assertEqual(install.detect_project_name(root), "Widget")
        kitpath.git("remote", "set-url", "origin", "git@example.invalid:team/gadget.git", cwd=root)
        self.assertEqual(install.detect_project_name(root), "gadget")
        sub = os.path.join(root, "子项目")                                     # 仓库里的子目录：用目录名
        os.mkdir(sub)
        self.assertEqual(install.detect_project_name(sub), "子项目")


class TestCompose(unittest.TestCase):
    def section(self, text, title):
        return text.split("## " + title + "\n", 1)[1].split("\n## ", 1)[0]

    def test_merge_h2_sections(self):
        base = "# 底稿\n\n## 甲\n\n待填写\n\n## 乙\n\n底稿乙\n"
        part = "预设前言\n\n## 乙\n\n预设乙\n\n## 丙\n\n预设丙\n"
        # 甲：parts 里没有同名节，原样保留；乙：底稿已有实际正文，原样保留、不追加预设；丙：base 没有，丢弃
        self.assertEqual(install.merge_h2_sections(base, part),
                         "# 底稿\n\n## 甲\n\n待填写\n\n## 乙\n\n底稿乙\n")

    def test_merge_h2_sections_fills_only_todo_sections(self):
        base = "# 底稿\n\n## 甲\n\n<!-- TODO(doc-init) -->待填写\n\n## 乙\n\n<!-- TODO(doc-init) -->待填写\n"
        part = "## 甲\n\n预设甲\n\n## 乙\n\n预设乙\n"
        # 两节都还是 TODO 占位：被预设替换（不是把预设追加在 TODO 后面）
        self.assertEqual(install.merge_h2_sections(base, part),
                         "# 底稿\n\n## 甲\n\n预设甲\n\n## 乙\n\n预设乙\n")
        empty = "# 底稿\n\n## 甲\n\n   \n"
        self.assertEqual(install.merge_h2_sections(empty, part),
                         "# 底稿\n\n## 甲\n\n预设甲\n")                 # 正文只有空白也算未填

    def test_build_conventions(self):
        self.assertEqual(install.build_conventions(()), tpl.read(tpl.CONVENTIONS))
        both = install.build_conventions(install.PRESETS)
        self.assertEqual(tpl.h2(both), tpl.CONVENTION_SECTIONS)
        self.assertIn("@brief", self.section(both, "注释模板"))
        self.assertIn("-LiteralPath", self.section(both, "平台执行规范"))
        self.assertEqual(both.count(tpl.TODO), 2)                  # 没有预设的「构建与测试」「临时目录」仍是占位
        only_ps = install.build_conventions(("windows-powershell",))
        self.assertNotIn("@brief", self.section(only_ps, "注释模板"))
        self.assertIn("-LiteralPath", self.section(only_ps, "平台执行规范"))

    def test_build_claude_skeleton(self):
        tmpl = tpl.read(tpl.CLAUDE_TMPL)
        self.assertEqual(install.build_claude_skeleton(()), tmpl)
        self.assertEqual(install.build_claude_skeleton(("windows-powershell",)), tmpl)
        with_cpp = install.build_claude_skeleton(("c-cpp-embedded",))
        self.assertTrue(with_cpp.startswith(tmpl))
        self.assertIn("### 构建与测试速查", with_cpp)

    def test_render_template(self):
        self.assertEqual(install.render_template("{{项目名}} 在 {{文档根}}，规则写 {{DOCS_ROOT}}", "小工具", "docs"),
                         "小工具 在 docs，规则写 docs")

    def test_rendered_helper_matches_the_installer(self):
        # 目的：任务 7 的 rendered() 是安装器 render_template 的手写副本。这条断言把两份逻辑钉在一起，
        # 以后任何一边改了占位符规则，这里都会立刻失败，而不是等到安装场景测试才发现两边不一致。
        text = tpl.read(tpl.skeleton("index.md"))
        self.assertEqual(tpl.rendered(text), install.render_template(text, "示例项目", kitpath.DOCS))


def write(path, text):
    """写一个 UTF-8 文本文件（父目录不存在就建，换行原样写），返回路径。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return path


FOREIGN = {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "echo 外来的钩子"}]}


class SettingsCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.path = os.path.join(self.root, "设置 目录", "settings.json")     # 带空格和中文，父目录还不存在


class TestReadSettings(SettingsCase):
    def test_missing_file_is_empty(self):
        self.assertEqual(install.read_settings(self.path), {})

    def test_strict_json_with_bom(self):
        write(self.path, '﻿{"hooks": {}, "x": 1}\n')
        self.assertEqual(install.read_settings(self.path), {"hooks": {}, "x": 1})

    def test_comments_abort(self):
        write(self.path, '{\n  // 团队约定：不许自动提交\n  "hooks": {}\n}\n')
        with self.assertRaises(install.SettingsError) as caught:
            install.read_settings(self.path)
        self.assertIn(self.path, str(caught.exception))

    def test_not_strict_json_aborts(self):
        for text in ('["x"]\n', "{oops}\n", '{"a": 1,}\n', ""):
            write(self.path, text)
            with self.subTest(text), self.assertRaises(install.SettingsError):
                install.read_settings(self.path)

    def test_directory_path_aborts(self):
        os.makedirs(self.path)
        with self.assertRaises(install.SettingsError) as caught:
            install.read_settings(self.path)
        message = str(caught.exception)
        self.assertTrue(message.startswith("设置文件"))
        self.assertIn(self.path, message)

    @unittest.skipIf(os.name != "posix" or not hasattr(os, "geteuid") or os.geteuid() == 0,
                     "root 不受目录权限限制")
    def test_unreadable_parent_aborts(self):
        parent = os.path.dirname(self.path)
        os.makedirs(parent, exist_ok=True)
        write(self.path, "{}")
        os.chmod(parent, 0)
        self.addCleanup(os.chmod, parent, 0o700)
        with self.assertRaises(install.SettingsError) as caught:
            install.read_settings(self.path)
        message = str(caught.exception)
        self.assertTrue(message.startswith("设置文件"))
        self.assertIn(self.path, message)

    def test_invalid_utf8_aborts(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "wb") as fh:
            fh.write(b'{"x":"\xff"}')
        with self.assertRaises(install.SettingsError) as caught:
            install.read_settings(self.path)
        message = str(caught.exception)
        self.assertTrue(message.startswith("设置文件"))
        self.assertIn(self.path, message)


class TestMergeHookSettings(unittest.TestCase):
    def setUp(self):
        self.kit = doc_hooks.hook_settings()

    def test_empty_settings_get_exactly_the_kit_hooks(self):
        self.assertEqual(install.merge_hook_settings({}, self.kit), self.kit)
        self.assertEqual(install.merge_hook_settings({"hooks": {}}, self.kit), self.kit)

    def test_foreign_hooks_survive_untouched(self):
        mine = {"permissions": {"allow": ["Bash(ls)"]}, "hooks": {"PostToolUse": [FOREIGN], "Stop": [FOREIGN]}}
        out = install.merge_hook_settings(mine, self.kit)
        self.assertEqual(out["permissions"], mine["permissions"])
        self.assertEqual(out["hooks"]["PostToolUse"], [FOREIGN] + self.kit["hooks"]["PostToolUse"])   # 外来的在前
        self.assertEqual(out["hooks"]["Stop"], [FOREIGN] + self.kit["hooks"]["Stop"])

    def test_idempotent_and_switches_form(self):
        once = install.merge_hook_settings({}, self.kit)
        self.assertEqual(install.merge_hook_settings(once, self.kit), once)
        switched = install.merge_hook_settings(once, doc_hooks.hook_settings("py -3"))
        self.assertEqual(switched, doc_hooks.hook_settings("py -3"))         # 旧的 shell form 条目被换掉，不会跑两遍

    def test_kit_handler_inside_a_foreign_group_is_removed_selectively(self):
        foreign, mine = FOREIGN["hooks"][0], self.kit["hooks"]["Stop"][0]["hooks"][0]
        mixed = {"hooks": {"Stop": [{"matcher": "", "hooks": [foreign, mine]}]}}
        self.assertEqual(install.strip_hook_settings(mixed), {"hooks": {"Stop": [{"matcher": "", "hooks": [foreign]}]}})

    def test_strip_removes_kit_and_empty_events(self):
        once = install.merge_hook_settings({"hooks": {"Stop": [FOREIGN]}}, self.kit)
        self.assertEqual(install.strip_hook_settings(once), {"hooks": {"Stop": [FOREIGN]}})
        self.assertEqual(install.strip_hook_settings(install.merge_hook_settings({}, self.kit)), {})

    def test_inputs_are_not_mutated(self):
        mine = {"hooks": {"Stop": [FOREIGN]}}
        snapshot = json.loads(json.dumps(mine))
        kit_snapshot = json.loads(json.dumps(self.kit))
        install.merge_hook_settings(mine, self.kit)
        install.strip_hook_settings(mine)
        self.assertEqual((mine, self.kit), (snapshot, kit_snapshot))

    def test_hooks_key_that_is_not_an_object_aborts(self):
        for bad in ({"hooks": []}, {"hooks": "x"}, {"hooks": None}):
            with self.subTest(bad), self.assertRaises(install.SettingsError):
                install.merge_hook_settings(bad, self.kit)
            with self.subTest(bad), self.assertRaises(install.SettingsError):
                install.strip_hook_settings(bad)

    def test_malformed_structures_are_preserved(self):
        malformed = {
            "hooks": {
                "Stop": "not-a-list",
                "Other": [42, {"hooks": "nope"}, {"matcher": "", "hooks": [FOREIGN["hooks"][0]]}],
            }
        }
        merged = install.merge_hook_settings(malformed, self.kit)
        self.assertEqual(merged["hooks"]["Stop"], "not-a-list")
        self.assertEqual(merged["hooks"]["Other"], malformed["hooks"]["Other"])
        self.assertEqual(install.strip_hook_settings(malformed), malformed)


class TestWriteAndBackup(SettingsCase):
    def test_atomic_write(self):
        install.write_text_atomic(self.path, "甲\r\n乙\n")
        with open(self.path, "rb") as fh:
            self.assertEqual(fh.read(), "甲\r\n乙\n".encode("utf-8"))            # 换行不转换
        self.assertEqual(os.listdir(os.path.dirname(self.path)), ["settings.json"])   # 不留临时文件

    @unittest.skipIf(os.name == "nt", "Windows 没有 POSIX 权限位")
    def test_atomic_write_keeps_existing_mode(self):
        write(self.path, "旧\n")
        os.chmod(self.path, 0o640)
        install.write_text_atomic(self.path, "新\n")
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)

    def test_backup(self):
        self.assertIsNone(install.backup_file(self.path))
        write(self.path, "原内容\n")
        backup = install.backup_file(self.path)
        self.assertNotEqual(backup, self.path)
        self.assertTrue(os.path.basename(os.path.dirname(backup)).startswith("doc-kit-backup-"))
        self.assertEqual(tpl.read(backup), "原内容\n")
        self.assertEqual(tpl.read(self.path), "原内容\n")                        # 原文件不动

    def test_dump_settings(self):
        self.assertEqual(install.dump_settings({"hooks": {"Stop": []}, "说明": "中文"}),
                         '{\n  "hooks": {\n    "Stop": []\n  },\n  "说明": "中文"\n}\n')


class TestFileDecisions(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "f.txt")

    def test_sha256_file(self):
        write(self.path, "abc")
        self.assertEqual(install.sha256_file(self.path), hashlib.sha256(b"abc").hexdigest())

    def test_sha256_file_wraps_read_errors(self):
        with self.assertRaises(install.InstallerError) as caught:
            install.sha256_file(self.dir)                       # 目录：open 会抛 OSError
        message = str(caught.exception)
        self.assertTrue(message.startswith("无法读取"), message)
        self.assertIn(self.dir, message)

    def test_decide_file_action(self):
        digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()
        decide = install.decide_file_action
        self.assertEqual(decide(self.path, None, digest("新"), False), "copy")        # 还没有这个文件
        write(self.path, "新")
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), False), "skip")     # 内容已经一样
        write(self.path, "旧")
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), False), "copy")     # 上次装的、没改过 → 覆盖
        write(self.path, "项目改过")
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), False), "keep")     # 项目改过 → 保留
        self.assertEqual(decide(self.path, digest("旧"), digest("新"), True), "copy")      # --force
        self.assertEqual(decide(self.path, None, digest("新"), False), "keep")      # 清单里没登记过的文件


class TestFindGitBash(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "可执行位只在 POSIX 上有意义")
    def test_env_var_must_point_to_an_executable(self):
        base = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, base, True)
        bash = write(os.path.join(base, "bash"), "")
        old = os.environ.get("CLAUDE_CODE_GIT_BASH_PATH")
        self.addCleanup(self._restore_env, old)
        os.environ["CLAUDE_CODE_GIT_BASH_PATH"] = bash
        os.chmod(bash, 0o755)
        self.assertEqual(install.find_git_bash(), bash)          # 可执行：直接用它
        os.chmod(bash, 0o644)
        self.assertNotEqual(install.find_git_bash(), bash)       # 不可执行：不认，回落到 PATH

    @staticmethod
    def _restore_env(old):
        if old is None:
            os.environ.pop("CLAUDE_CODE_GIT_BASH_PATH", None)
        else:
            os.environ["CLAUDE_CODE_GIT_BASH_PATH"] = old


class TestKitFiles(unittest.TestCase):
    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)

    def test_owned_and_missing_files(self):
        owned = install.kit_owned_files(self.kit)
        self.assertEqual(owned, sorted(owned))
        for rel in ("tools/doc_kit/doc_common.py", "tools/doc_kit/doc_hooks.py", "tools/doc_kit/config.json",
                    "tools/doc_kit/doc_symbols.json", ".claude/skills/doc-kit-init/SKILL.md",
                    ".claude/skills/doc-kit-task/SKILL.md"):
            self.assertIn(rel, owned)
        self.assertFalse(any("manifest" in rel or "__pycache__" in rel or rel.endswith(".pyc") for rel in owned))
        self.assertFalse(any(rel.startswith("kit/") for rel in owned))
        self.assertEqual(install.missing_kit_files(self.kit), [])

    def test_missing_files_are_reported(self):
        os.remove(os.path.join(self.kit, "tools", "doc_kit", "doc_hooks.py"))
        os.remove(os.path.join(self.kit, "kit", "docs", "zh", "记忆", "草稿本.md"))
        self.assertEqual(install.missing_kit_files(self.kit),
                         ["kit/docs/zh/记忆/草稿本.md", "tools/doc_kit/doc_hooks.py"])

    def test_missing_preset_files_are_reported(self):
        os.remove(os.path.join(self.kit, "kit", "presets", "windows-powershell", "zh", "conventions.md"))
        os.remove(os.path.join(self.kit, "kit", "presets", "c-cpp-embedded", "zh", "conventions.md"))
        self.assertEqual(install.missing_kit_files(self.kit),
                         ["kit/presets/c-cpp-embedded/zh/conventions.md",
                          "kit/presets/windows-powershell/zh/conventions.md"])

    def test_owned_files_exclude_bootstrap_artifacts(self):
        # copy_kit 已经剔掉了这些文件，副本里本来就没有；这里手动放回去，
        # 否则删掉 kit_owned_files 的过滤，这条断言也不会红。
        tool_dir = os.path.join(self.kit, "tools", "doc_kit")
        for rel in ("kit_manifest.json", "lint_baseline.json", "stray.pyc",
                    "__pycache__/x.pyc", "keep_me.txt"):
            write(os.path.join(tool_dir, *rel.split("/")), "占位\n")
        owned = install.kit_owned_files(self.kit)
        for rel in ("tools/doc_kit/kit_manifest.json", "tools/doc_kit/lint_baseline.json",
                    "tools/doc_kit/stray.pyc", "tools/doc_kit/__pycache__/x.pyc"):
            self.assertNotIn(rel, owned)
        self.assertIn("tools/doc_kit/keep_me.txt", owned)       # 对照组：不在排除项里的文件要列出

    def test_version(self):
        self.assertEqual(install.kit_version(self.kit), tpl.read(os.path.join(KIT, "VERSION")).strip())
        self.assertEqual(install.kit_version(self.base), "未知")


class TestManifestAndConfig(unittest.TestCase):
    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.target = os.path.join(self.base, "proj")
        os.mkdir(self.target)
        self.path = os.path.join(self.target, *install.MANIFEST.split("/"))

    def test_load_manifest(self):
        self.assertIsNone(install.load_manifest(self.target))
        data = {"kit_version": "0.1.0", "docs_root": "docs", "presets": [], "hooks": {},
                "files": {"a": "a" * 64}}
        write(self.path, json.dumps(data))
        self.assertEqual(install.load_manifest(self.target), data)
        for text in ("{oops", "[]", '{"files": 3}'):
            write(self.path, text)
            with self.subTest(text), self.assertRaises(install.InstallerError) as caught:
                install.load_manifest(self.target)
            self.assertTrue(str(caught.exception).startswith("套件清单"), caught.exception)

    def test_load_manifest_tolerates_bom(self):
        data = {"kit_version": "0.1.0", "files": {"a": "a" * 64}}
        write(self.path, "﻿" + json.dumps(data))
        self.assertEqual(install.load_manifest(self.target), data)

    def test_load_manifest_treats_invalid_hashes_as_unregistered(self):
        data = {"files": {"not-hex": "not-a-hash", "short": "00", "number": 3, "null": None,
                          "trailing-newline": "a" * 64 + "\n"}}
        write(self.path, json.dumps(data))
        self.assertEqual(install.load_manifest(self.target)["files"],
                         {"not-hex": None, "short": None, "number": None, "null": None,
                          "trailing-newline": None})

    def test_load_manifest_lowercases_valid_hashes(self):
        data = {"files": {"upper": "A" * 64}}
        write(self.path, json.dumps(data))
        self.assertEqual(install.load_manifest(self.target)["files"], {"upper": "a" * 64})

    def test_merged_config_for_a_fresh_project(self):
        cfg = install.merged_config(None, "docs")
        self.assertEqual(cfg["docs_root"], "docs")
        self.assertEqual(cfg["guard"]["ignore"], ["docs/**", "tools/doc_kit/**", ".claude/**"])
        self.assertEqual(cfg["limits"], doc_common.default_config()["limits"])

    def test_merged_config_only_fills_missing_keys(self):
        existing = json.loads(json.dumps(doc_common.default_config()))
        existing["rules"] = {"S01": "warning"}
        existing["limits"]["index_line_chars"] = 120
        del existing["guard"]["temp_keywords"]
        cfg = install.merged_config(existing, "docs/开发文档")
        self.assertEqual((cfg["rules"], cfg["limits"]["index_line_chars"]), ({"S01": "warning"}, 120))
        self.assertEqual(cfg["guard"]["temp_keywords"], doc_common.default_config()["guard"]["temp_keywords"])

    def test_merged_config_follows_the_existing_docs_root(self):
        cfg = install.merged_config({"docs_root": "docs"}, "docs/开发文档")
        self.assertEqual((cfg["docs_root"], cfg["guard"]["ignore"][0]), ("docs", "docs/**"))
        self.assertEqual(cfg["guard"]["ignore"][1:], ["tools/doc_kit/**", ".claude/**"])   # 其余条目保留

    def test_merged_config_rewrites_a_stale_docs_root_pattern(self):
        existing = doc_common.default_config()          # 旧安装写下的 ignore 仍指向默认文档根
        existing["docs_root"] = "docs"                  # 项目后来只改了 docs_root
        cfg = install.merged_config(existing, "docs/开发文档")
        self.assertEqual(cfg["docs_root"], "docs")
        self.assertEqual(cfg["guard"]["ignore"], ["docs/**", "tools/doc_kit/**", ".claude/**"])

    def test_merged_config_keeps_unrelated_ignore_entries(self):
        existing = {"docs_root": "docs",
                    "guard": {"ignore": ["docs/开发文档/**", "build/**", "tools/doc_kit/**"]}}
        cfg = install.merged_config(existing, "docs")
        self.assertEqual(cfg["guard"]["ignore"], ["docs/**", "build/**", "tools/doc_kit/**"])


class TestDraftIgnored(unittest.TestCase):
    def test_draft_already_ignored(self):
        draft = "docs/开发文档/记忆/草稿本.md"
        root = kitpath.make_project(git=True)
        self.addCleanup(shutil.rmtree, root, True)
        self.assertFalse(install.draft_already_ignored(root, draft))
        with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("*.md\n")
        self.assertTrue(install.draft_already_ignored(root, draft))
        plain = kitpath.make_project()
        self.addCleanup(shutil.rmtree, plain, True)
        self.assertFalse(install.draft_already_ignored(plain, draft))            # 不是 git 仓库


class TestSelftest(unittest.TestCase):
    """安装器自检必须分得清「跑通」和「静默失效」——后者退出码也是 0。"""

    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.target = os.path.join(self.base, "项目 dir")                       # 路径带空格和中文
        os.mkdir(self.target)
        shutil.copytree(os.path.join(self.kit, "tools"), os.path.join(self.target, "tools"))   # 脚本放进「项目」
        self.script = os.path.join(self.target, "tools", "doc_kit", "doc_hooks.py")
        # 环境用完整副本而不是只留 PATH：Windows 的 Python 3.8 少了
        # SYSTEMROOT 等系统变量时会直接退出且不输出，exec form 会被误判成
        # 「解释器都跑不起来」。PATH 仍然把当前解释器目录放最前，shell form
        # 才能稳定找到同一个 python。
        self.env = dict(os.environ)
        self.env["PATH"] = os.pathsep.join(
            [os.path.dirname(sys.executable), os.environ.get("PATH", "")])

    def test_shell_form_passes(self):
        ok, line = install.run_hook_selftest(self.target, env=self.env)
        self.assertTrue(ok, line)
        self.assertRegex(line, r"^doc-kit selftest: python=\d+\.\d+\.\d+ exe=.+ root=.+ hooks=(on|off)$")

    def test_silent_failure_is_detected(self):
        os.remove(self.script)
        ok, reason = install.run_hook_selftest(self.target, env=self.env)
        self.assertFalse(ok)
        self.assertIn("没有任何输出", reason)

    @unittest.skipIf(os.name == "nt", "用 PATH 模拟「一个解释器都没有」，只在 POSIX 上可靠")
    def test_no_interpreter_is_detected(self):
        empty = os.path.join(self.base, "空 目录")
        os.mkdir(empty)
        ok, reason = install.run_hook_selftest(self.target, env={"PATH": empty})
        self.assertFalse(ok)
        self.assertIn("没有任何输出", reason)

    def test_exec_form(self):
        ok, line = install.run_hook_selftest(self.target, sys.executable, env=self.env)
        self.assertTrue(ok, line)
        ok, reason = install.run_hook_selftest(self.target, os.path.join(self.base, "没有这个解释器"), env=self.env)
        self.assertFalse(ok)
        self.assertIn("启动失败", reason)

    def test_timeout_and_missing_shell(self):
        write(self.script, "import time\ntime.sleep(5)\n")
        ok, reason = install.run_hook_selftest(self.target, timeout=1, env=self.env)
        self.assertFalse(ok)
        self.assertIn("超过", reason)
        ok, reason = install.run_hook_selftest(self.target, shell="", env=self.env)
        self.assertFalse(ok)
        self.assertIn("Git Bash" if os.name == "nt" else "sh", reason)


class TestPlan(unittest.TestCase):
    def test_plan_records_then_runs_in_order(self):
        plan, calls = install.Plan(), []
        plan.add("新增", "a", "add", lambda: calls.append("a"))
        plan.add("保留", "b", "keep")
        plan.add("新增", "c", "add", lambda: calls.append("c"))
        self.assertEqual((plan.count("add"), plan.count("keep"), plan.count("skip")), (2, 1, 0))
        self.assertEqual(plan.rels("add"), ["a", "c"])
        plan.run()
        self.assertEqual(calls, ["a", "c"])
        lines, widths = plan.table().split("\n"), set()
        for line, rel in zip(lines, ["a", "b", "c"]):
            self.assertTrue(line.endswith(" " + rel))
            prefix = line[: line.index(" " + rel)]
            widths.add(len(prefix) + sum(1 for ch in prefix if ord(ch) > 0x2E7F))
        self.assertEqual((len(lines), len(widths)), (3, 1))         # 三行，路径对齐在同一列

    def test_table_pads_mixed_width_actions_to_fourteen_columns(self):
        plan = install.Plan()
        plan.add("add", "a", "add")                                 # ASCII 动作：宽 3
        plan.add("新增", "b", "add")                                # 中文动作：宽 4
        plan.add("保留文件", "c", "keep")                            # 更长的中文动作：宽 8
        lines = plan.table().split("\n")
        self.assertEqual(len(lines), 3)
        for line, rel in zip(lines, ["a", "b", "c"]):
            self.assertTrue(line.endswith(" " + rel))
            prefix = line[: line.index(" " + rel)]
            width = len(prefix) + sum(1 for ch in prefix if ord(ch) > 0x2E7F)
            self.assertEqual(width, 14)                             # 前缀显示宽度恰好 14 列


class TestOptions(unittest.TestCase):
    def args(self, **kwargs):
        values = dict(language=None, docs_root=None, preset=None, hooks=None,
                      settings=None, python_cmd=None)
        values.update(kwargs)
        return argparse.Namespace(**values)

    def test_first_install_defaults_and_cli_wins(self):
        self.assertEqual(install.resolve_options(self.args(), None),
                         {"language": "zh", "docs_root": "docs/开发文档", "presets": (),
                          "hooks": "on", "settings": "project", "python_cmd": None})
        self.assertEqual(install.resolve_options(self.args(preset=" windows-powershell , c-cpp-embedded ", hooks="off",
                                                            settings="local", python_cmd="py -3", docs_root="文档"),
                                                 None),
                         {"language": "zh", "docs_root": "文档",
                          "presets": ("windows-powershell", "c-cpp-embedded"), "hooks": "off",
                          "settings": "local", "python_cmd": "py -3"})
        self.assertEqual(install.resolve_options(self.args(preset="none"), None)["presets"], ())

    def test_upgrade_reuses_the_manifest(self):
        manifest = {"docs_root": "docs", "presets": ["windows-powershell"],
                    "hooks": {"enabled": False, "settings": "local", "python_cmd": "py -3"}}
        self.assertEqual(install.resolve_options(self.args(), manifest),
                         {"language": "zh", "docs_root": "docs",
                          "presets": ("windows-powershell",), "hooks": "off",
                          "settings": "local", "python_cmd": "py -3"})
        opts = install.resolve_options(self.args(python_cmd="auto", hooks="on"), manifest)
        self.assertEqual((opts["hooks"], opts["python_cmd"]), ("on", None))

    def test_resolve_options_language_precedence(self):
        """语言：命令行 > 清单 > 默认（zh）；清单里的非法值中止。"""
        manifest_en = {"language": "en"}
        self.assertEqual(install.resolve_options(self.args(), manifest_en)["language"], "en")
        self.assertEqual(install.resolve_options(self.args(language="zh"), manifest_en)["language"], "zh")
        self.assertEqual(install.resolve_options(self.args(), None)["language"], "zh")
        with self.assertRaises(install.InstallerError):
            install.resolve_options(self.args(), {"language": "fr"})
        with self.assertRaises(install.InstallerError):
            install.resolve_options(self.args(language="fr"), None)

    def test_first_install_language_changes_default_docs_root(self):
        opts = install.resolve_options(self.args(language="en"), None)
        self.assertEqual((opts["language"], opts["docs_root"]), ("en", "docs"))

    def test_bad_manifest_types_are_rejected(self):
        bad_manifests = [
            ({"docs_root": 3, "hooks": {}}, "套件清单"),                       # 文档根不是字符串
            ({"docs_root": "docs", "hooks": []}, "套件清单"),                  # hooks 不是对象
            ({"docs_root": "docs", "hooks": {}, "presets": "c-cpp-embedded"}, "套件清单"),  # presets 不是列表
            ({"docs_root": "docs", "hooks": {}, "presets": ["unknown"]}, "预设"),           # 预设名不认识
        ]
        for manifest, prefix in bad_manifests:
            with self.subTest(manifest), self.assertRaises(install.InstallerError) as caught:
                install.resolve_options(self.args(), manifest)
            self.assertTrue(str(caught.exception).startswith(prefix), str(caught.exception))

    def test_bad_manifest_hook_fields_are_rejected(self):
        bad_hooks = ({"enabled": "yes"}, {"enabled": 1}, {"settings": "team"}, {"settings": []},
                     {"settings": {}}, {"python_cmd": 3}, {"python_cmd": ""}, {"python_cmd": "   "})
        for hooks in bad_hooks:
            with self.subTest(hooks), self.assertRaises(install.InstallerError) as caught:
                install.resolve_options(self.args(), {"docs_root": "docs", "presets": [], "hooks": hooks})
            self.assertTrue(str(caught.exception).startswith("套件清单"), str(caught.exception))

    def test_manifest_python_cmd_is_stripped(self):
        options = install.resolve_options(
            self.args(), {"docs_root": "docs", "presets": [], "hooks": {"python_cmd": " py -3 "}})
        self.assertEqual(options["python_cmd"], "py -3")
        self.assertIsNone(install.resolve_options(
            self.args(), {"docs_root": "docs", "presets": [], "hooks": {"python_cmd": None}})["python_cmd"])

    def test_rejected_options(self):
        manifest = {"docs_root": "docs", "presets": [], "hooks": {}}
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(preset="foo"), None)                 # 不认识的预设
        self.assertIn("foo", str(caught.exception))
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(docs_root="docs2"), manifest)        # 升级不能换文档根
        self.assertTrue(str(caught.exception).startswith("文档根"))

    def test_python_cmd_is_stripped_and_empty_is_rejected(self):
        self.assertEqual(install.resolve_options(self.args(python_cmd=" py -3 "), None)["python_cmd"], "py -3")
        self.assertIsNone(install.resolve_options(self.args(python_cmd=" auto "), None)["python_cmd"])  # 带空白的 auto 也回壳形式
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(python_cmd=""), None)               # 显式空串：不能静默变成 shell form
        self.assertIn("--python-cmd", str(caught.exception))
        with self.assertRaises(install.InstallerError) as caught:
            install.resolve_options(self.args(python_cmd="   "), None)            # 纯空白也一样
        self.assertIn("不能为空", str(caught.exception))

    def test_validate_docs_root(self):
        self.assertEqual(install.validate_docs_root("docs"), "docs")
        self.assertEqual(install.validate_docs_root("文档\\设计"), "文档/设计")
        self.assertEqual(install.validate_docs_root("docs/"), "docs")
        for bad in ("", "\\", "/abs/docs", "../docs", "docs/../x", "a//b", "./docs",
                    "C:/abs", "C:\\abs"):
            with self.subTest(bad), self.assertRaises(install.InstallerError) as caught:
                install.validate_docs_root(bad)
            self.assertTrue(str(caught.exception).startswith("文档根"))

    def test_python_version_gate(self):
        self.assertIsNone(install.check_python((3, 8, 0)))
        self.assertIn("3.8", install.check_python((3, 7, 9)))

    def test_parse_args(self):
        args = install.parse_args(["--target", "某 处", "--preset", "none", "--hooks", "off", "--settings", "local",
                                   "--python-cmd", "py -3", "--force", "--dry-run"])
        self.assertEqual((args.target, args.preset, args.hooks, args.settings, args.python_cmd),
                         ("某 处", "none", "off", "local", "py -3"))
        self.assertTrue(args.force and args.dry_run)
        defaults = install.parse_args([])
        self.assertEqual((defaults.target, defaults.docs_root, defaults.preset, defaults.hooks,
                          defaults.settings, defaults.python_cmd), (".", None, None, None, None, None))
        for bad in (["--hooks", "maybe"], ["--settings", "team"], ["--preset"]):
            with self.subTest(bad), self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(io.StringIO()):
                install.parse_args(bad)
            self.assertEqual(caught.exception.code, 2)


def tree(root):
    """目录快照：{相对路径（/ 分隔）: 内容}，不含 .git。"""
    snapshot = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [name for name in dirs if name != ".git"]
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as fh:
                snapshot[os.path.relpath(path, root).replace(os.sep, "/")] = fh.read()
    return snapshot


def run_install(kit, target, *args, env=None):
    """用子进程跑 <kit>/install.py --target <target> *args，返回 (退出码, 标准输出, 标准错误)。

    工作目录故意设在套件目录：安装器不能依赖当前目录。子进程的环境里去掉宿主和调试用的变量。
    """
    cmd = [sys.executable, os.path.join(kit, "install.py"), "--target", target] + list(args)
    child = dict(os.environ if env is None else env)
    for name in ("DOC_KIT_HOOKS", "DOC_KIT_DEBUG", "DOC_KIT_STATE_DIR", "CLAUDE_PROJECT_DIR"):
        child.pop(name, None)
    child["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(cmd, cwd=kit, env=child, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")


class InstallCase(unittest.TestCase):
    """场景测试的公共部分：临时目录里一份套件副本 + 一个空的目标项目。"""

    def setUp(self):
        self.base, self.kit = copy_kit()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.target = os.path.join(self.base, "proj")
        os.mkdir(self.target)

    def install(self, *args, **kwargs):
        return run_install(self.kit, self.target, *args, **kwargs)

    def path(self, rel):
        return os.path.join(self.target, *rel.split("/"))

    def text(self, rel):
        """目标项目里某个文件的原文（不存在或读不出返回 None）。"""
        try:
            with open(self.path(rel), "rb") as fh:
                return fh.read().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            return None

    def body(self, rel, begin, end):
        """目标项目里某个受管块的正文；没有块返回 None。"""
        return install.split_block(self.text(rel) or "", begin, end)[1]

    def set_body(self, rel, begin, end, body):
        """替换目标项目里某个受管块的正文。"""
        install.write_text_atomic(self.path(rel), install.upsert_block(self.text(rel) or "", begin, end, body))

    def json(self, rel):
        return json.loads(self.text(rel))


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestPreflight(InstallCase):
    def test_missing_target(self):
        code, _, err = run_install(self.kit, os.path.join(self.base, "没有这个目录"))
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("错误："), err)
        self.assertIn("目标目录", err)

    def test_foreign_files_abort_before_anything_is_written(self):
        write(self.path("tools/doc_kit/别人的文件.txt"), "x")
        code, _, err = self.install()
        self.assertEqual((code, tree(self.target)), (2, {"tools/doc_kit/别人的文件.txt": b"x"}))
        self.assertIn("不是本套件", err)

    def test_foreign_doc_skill_aborts_before_anything_is_written(self):
        write(self.path(".claude/skills/doc-kit-init/SKILL.md"), "别人的 skill\n")
        before = tree(self.target)
        code, _, err = self.install()
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("不是本套件", err)

    def test_bad_options_abort(self):
        for args, needle in ((("--preset", "foo"), "foo"), (("--docs-root", "../x"), "文档根"),
                             (("--hooks", "maybe"), "--hooks")):
            with self.subTest(args):
                code, _, err = self.install(*args)
                self.assertEqual((code, tree(self.target)), (2, {}))
                self.assertIn(needle, err)

    def test_docs_root_cannot_change_on_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        before = tree(self.target)
        code, _, err = self.install("--docs-root", "docs")
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("文档根", err)

    def test_commented_settings_aborts_and_touches_nothing(self):
        settings = self.path(".claude/settings.json")
        write(settings, '{\n  // 团队约定：不许自动提交\n  "hooks": {}\n}\n')
        write(self.path("AGENTS.md"), "# 我的规则\n")
        before = tree(self.target)
        for args in ((), ("--dry-run",), ("--hooks", "off",)):
            with self.subTest(args):
                code, _, err = self.install(*args)
                self.assertEqual((code, tree(self.target)), (2, before))
                self.assertIn(settings, err)

    def test_existing_config_docs_root_must_be_a_non_empty_string(self):
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/config.json"
        for bad in ("", 3, None, ["docs"]):
            with self.subTest(bad):
                config = self.json(rel)
                config["docs_root"] = bad
                write(self.path(rel), json.dumps(config, ensure_ascii=False, indent=2) + "\n")
                before = tree(self.target)
                code, _, err = self.install()
                self.assertEqual((code, tree(self.target)), (2, before))
                self.assertTrue(err.startswith("错误：文档根"), err)

    def test_existing_config_docs_root_cannot_escape_the_target(self):
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/config.json"
        outside = os.path.join(self.base, "outside-docs")     # 绝对路径：POSIX 与 Windows 盘符路径都非法
        for bad in ("../escape", outside):
            with self.subTest(bad):
                config = self.json(rel)
                config["docs_root"] = bad
                write(self.path(rel), json.dumps(config, ensure_ascii=False, indent=2) + "\n")
                before = tree(self.target)
                code, _, err = self.install()
                self.assertEqual((code, tree(self.target)), (2, before))
                self.assertTrue(err.startswith("错误：文档根"), err)

    def test_cli_docs_root_conflicting_with_existing_config_aborts(self):
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/config.json"
        config = self.json(rel)
        config["docs_root"] = "docs2"                         # 配置漂移：与清单记录的 docs/开发文档 不同
        write(self.path(rel), json.dumps(config, ensure_ascii=False, indent=2) + "\n")
        before = tree(self.target)
        code, _, err = self.install("--docs-root", "docs/开发文档")   # 显式 CLI 与 effective 不一致
        self.assertEqual((code, tree(self.target)), (2, before))      # 不静默覆盖配置，也不写任何文件
        self.assertTrue(err.startswith("错误：文档根"), err)

    def test_existing_config_with_bom_is_read(self):
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/config.json"
        config = self.json(rel)
        config["docs_root"] = "docs"
        write(self.path(rel), chr(0xFEFF) + json.dumps(config, ensure_ascii=False, indent=2) + "\n")
        code, out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertIn("文档根：docs；", out)                                  # BOM 不影响解析与生效值
        self.assertTrue(os.path.exists(self.path("docs/index.md")))


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestIncompleteManagedBlocks(InstallCase):
    """受管块标记残缺（有 begin 没有 end）时必须失败关闭，不能把剩余正文当成块。"""

    def test_upgrade_with_missing_core_end_aborts_and_keeps_the_file(self):
        self.assertEqual(self.install()[0], 0)
        agents = self.text("AGENTS.md")
        broken = agents.replace(install.CORE_END + "\n", "", 1)             # 删掉核心块的结束标记
        self.assertNotEqual(broken, agents)
        write(self.path("AGENTS.md"), broken)
        before = tree(self.target)
        code, _, err = self.install()
        self.assertEqual((code, tree(self.target)), (2, before))             # 文件一个字节都不动
        self.assertIn("受管块标记不完整", err)
        self.assertIn("请手工修复或删除整块", err)

    def test_orphan_end_before_begin_cannot_mask_a_missing_end(self):
        self.assertEqual(self.install()[0], 0)
        agents = self.text("AGENTS.md")
        broken = install.CORE_END + "\n" + agents.replace(install.CORE_END + "\n", "", 1)
        write(self.path("AGENTS.md"), broken)                                # 顶部多余 end，真正的 end 已删
        before = tree(self.target)
        code, _, err = self.install()
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("受管块标记不完整", err)

    def test_uninstall_with_an_orphan_end_before_begin_aborts(self):
        self.assertEqual(self.install()[0], 0)
        claude = self.text("CLAUDE.md")
        broken = install.CLAUDE_END + "\n" + claude.replace(install.CLAUDE_END + "\n", "", 1)
        write(self.path("CLAUDE.md"), broken)
        before = tree(self.target)
        code, _, err = run_install(self.kit, self.target, "--uninstall")
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("受管块标记不完整", err)

    def test_duplicate_begin_before_the_real_block_aborts_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        agents = self.text("AGENTS.md")
        broken = install.CORE_BEGIN + "\n项目自己的正文\n" + agents        # 真块前再插一个 BEGIN 夹项目正文
        write(self.path("AGENTS.md"), broken)
        before = tree(self.target)
        code, _, err = self.install()
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("受管块标记不完整", err)

    def test_duplicate_begin_before_the_real_block_aborts_uninstall(self):
        self.assertEqual(self.install()[0], 0)
        claude = self.text("CLAUDE.md")
        broken = install.CLAUDE_BEGIN + "\n项目自己的正文\n" + claude
        write(self.path("CLAUDE.md"), broken)
        before = tree(self.target)
        code, _, err = run_install(self.kit, self.target, "--uninstall")
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("受管块标记不完整", err)

    def test_uninstall_with_missing_claude_end_aborts_and_keeps_everything(self):
        self.assertEqual(self.install()[0], 0)
        claude = self.text("CLAUDE.md")
        broken = claude.replace(install.CLAUDE_END + "\n", "", 1)           # 删掉引用块的结束标记
        self.assertNotEqual(broken, claude)
        write(self.path("CLAUDE.md"), broken)
        before = tree(self.target)
        code, _, err = run_install(self.kit, self.target, "--uninstall")
        self.assertEqual((code, tree(self.target)), (2, before))
        self.assertIn("受管块标记不完整", err)
        self.assertIn("请手工修复或删除整块", err)


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestFreshInstall(InstallCase):
    def test_fresh_install(self):
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        snapshot = tree(self.target)
        for rel in ("AGENTS.md", "CLAUDE.md", ".gitignore", ".claude/settings.json", "tools/doc_kit/kit_manifest.json",
                    "tools/doc_kit/doc_lint.py", "tools/doc_kit/config.json", "tools/doc_kit/doc_symbols.json"):
            self.assertIn(rel, snapshot)
        for rel in install.SKILLS:
            self.assertIn(".claude/skills/%s/SKILL.md" % rel, snapshot)
        for rel in doc_common.SKELETON_FILES:
            self.assertIn("docs/开发文档/" + rel, snapshot)
        self.assertEqual(self.json("tools/doc_kit/doc_symbols.json"), {"rules": []})
        self.assertIn("/doc-kit-init", out)

    def test_manifest(self):
        self.assertEqual(self.install()[0], 0)
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        self.assertEqual(manifest["kit_version"], tpl.read(os.path.join(KIT, "VERSION")).strip())
        self.assertEqual((manifest["docs_root"], manifest["presets"]), ("docs/开发文档", []))
        self.assertEqual(manifest["language"], "zh")
        self.assertEqual(self.json("tools/doc_kit/config.json")["language"], "zh")
        self.assertEqual(manifest["hooks"], {"enabled": True, "settings": "project", "python_cmd": None})
        self.assertEqual(manifest["docs_root"], self.json("tools/doc_kit/config.json")["docs_root"])  # 清单与实际配置一致
        self.assertEqual(sorted(manifest["files"]), install.kit_owned_files(self.kit))
        for rel, recorded in manifest["files"].items():
            self.assertEqual(recorded, install.sha256_file(self.path(rel)), rel)

    def test_existing_doc_symbols_gains_only_the_missing_rules_key(self):
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/doc_symbols.json"
        write(self.path(rel), json.dumps({"说明": "项目自己的规则表"}, ensure_ascii=False) + "\n")
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.json(rel), {"说明": "项目自己的规则表", "rules": []})   # 只补 rules，其他键不动
        before = self.text(rel)
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text(rel), before)                                    # 已有 rules：再升级也不改

    def test_gitignore_comes_from_the_kit_template(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/开发文档/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_existing_gitignore_line_is_not_duplicated(self):
        write(self.path(".gitignore"), "build/\n\ndocs/开发文档/记忆/草稿本.md\n")
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text(".gitignore"), "build/\n\ndocs/开发文档/记忆/草稿本.md\n")  # 已有同样一行：原样保留

    def test_agents_md_and_claude_md(self):
        self.assertEqual(self.install()[0], 0)
        core = self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END)
        self.assertNotIn("{{", self.text("AGENTS.md"))
        self.assertIn("docs/开发文档/index.md", core)
        self.assertEqual(tpl.h2(self.body("AGENTS.md", install.CONV_BEGIN, install.CONV_END)), tpl.CONVENTION_SECTIONS)
        self.assertIn("\n@AGENTS.md\n", self.text("CLAUDE.md"))
        self.assertNotIn("{{", self.text("CLAUDE.md"))
        self.assertRegex(self.text("CLAUDE.md"), r"(?m)^# proj$")              # 项目名 = 目录名

    def test_hooks_are_valid_json_and_shell(self):
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        self.assertIn("doc-kit selftest:", out)                               # 自检那一行打印出来了
        if not shutil.which("sh"):
            self.skipTest("没有 POSIX shell")
        settings = self.json(".claude/settings.json")
        for event, groups in doc_hooks.hook_settings()["hooks"].items():
            handlers = [handler for group in settings["hooks"][event] for handler in group["hooks"]]
            self.assertEqual([handler["command"] for handler in handlers],
                             [group["hooks"][0]["command"] for group in groups])
            for command in [handler["command"] for handler in handlers]:
                proc = subprocess.run(["sh", "-n", "-c", command], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_lint_is_clean_on_the_installed_project(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(doc_lint.lint_project(self.target)["findings"], [])


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestExistingContent(InstallCase):
    FOREIGN_HOOK = {"hooks": [{"type": "command", "command": "echo bye"}]}
    EXISTING = {
        "AGENTS.md": "# 我的规则\n\n不许自动提交。\n",
        "CLAUDE.md": "# 项目说明\n\n@AGENTS.md\n\n这是项目自己的补充。\n",
        "docs/开发文档/index.md": "# 入口\n\n项目原有的入口。\n",
        "docs/开发文档/记忆/进度记忆.md": "# 进度\n\n## 正在执行\n\n（无）\n",
        ".gitignore": "build/\n",
        ".claude/settings.json": json.dumps({"hooks": {"Stop": [FOREIGN_HOOK]}}, ensure_ascii=False, indent=2) + "\n",
    }

    def test_existing_files_are_kept_byte_for_byte(self):
        for rel, text in self.EXISTING.items():
            write(self.path(rel), text)
        code, out, _ = self.install()
        self.assertEqual(code, 0, out)
        for rel in ("CLAUDE.md", "docs/开发文档/index.md", "docs/开发文档/记忆/进度记忆.md"):
            self.assertEqual(self.text(rel), self.EXISTING[rel], rel)           # 已有的内容一个字节都不动
        agents = self.text("AGENTS.md")
        self.assertTrue(agents.startswith(self.EXISTING["AGENTS.md"] + "\n"))    # 两个块追加在末尾
        self.assertIsNotNone(self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END))
        self.assertTrue(self.text(".gitignore").startswith("build/\n\n" + install.GIT_BEGIN))
        self.assertTrue(os.path.exists(self.path("docs/开发文档/概要设计.md")))  # 缺的骨架照补
        self.assertEqual(self.json(".claude/settings.json")["hooks"]["Stop"][0], self.FOREIGN_HOOK)
        backup = re.search(r"已备份：(\S+)（原文件：\.claude/settings\.json）", out)
        self.assertIsNotNone(backup, out)                                     # 改写已有文件之前先备份、打印路径
        self.assertEqual(tpl.read(backup.group(1)), self.EXISTING[".claude/settings.json"])

    def test_claude_md_without_import_gets_the_block_on_top(self):
        write(self.path("CLAUDE.md"), "# 项目说明\n\n正文。\n")
        self.assertEqual(self.install()[0], 0)
        self.assertTrue(self.text("CLAUDE.md").startswith(install.CLAUDE_BEGIN))
        self.assertTrue(self.text("CLAUDE.md").endswith("\n\n# 项目说明\n\n正文。\n"))
        before = self.text("CLAUDE.md")
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text("CLAUDE.md"), before)


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestIdempotent(InstallCase):
    def test_second_install_changes_nothing(self):
        self.assertEqual(self.install()[0], 0)
        before = tree(self.target)
        code, out, _ = self.install()
        self.assertEqual((code, tree(self.target)), (0, before))
        self.assertIn("新增 0 / 替换 0 / 保留（项目改过）0", out)

    def test_dry_run_prints_the_plan_and_writes_nothing(self):
        code, out, _ = self.install("--dry-run")
        self.assertEqual((code, tree(self.target)), (0, {}))
        for rel in ("tools/doc_kit/doc_lint.py", ".claude/skills/doc-kit-init/SKILL.md", "AGENTS.md", "CLAUDE.md",
                    ".gitignore", ".claude/settings.json", "docs/开发文档/index.md", "tools/doc_kit/config.json"):
            self.assertIn(rel, out)


@unittest.skipIf(os.name == "nt", "Windows 创建符号链接需要额外权限")
class TestDiagnostics(InstallCase):
    """status / doctor / prune / 预设移除 / docs_root 迁移 / dry-run JSON。"""

    def out(self, func, *args):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = func(*args)
        return code, buffer.getvalue()

    def test_status_summarizes_the_install(self):
        self.assertEqual(self.install()[0], 0)
        code, text = self.out(install.run_status, ["--target", self.target])
        self.assertEqual(code, 0)
        self.assertIn("doc-kit", text)
        self.assertIn("docs/开发文档", text)
        self.assertIn("安装时间", text)

    def test_doctor_is_clean_on_a_fresh_install(self):
        self.assertEqual(self.install()[0], 0)
        code, text = self.out(install.run_doctor, ["--target", self.target])
        self.assertEqual(code, 0, text)
        self.assertIn("0 警告", text)

    def test_doctor_warns_about_missing_skeletons(self):
        self.assertEqual(self.install()[0], 0)
        os.remove(self.path("docs/开发文档/概要设计.md"))
        code, text = self.out(install.run_doctor, ["--target", self.target])
        self.assertEqual(code, 1, text)
        self.assertIn("文档骨架", text)

    def test_doctor_errors_without_a_manifest(self):
        code, text = self.out(install.run_doctor, ["--target", self.target])
        self.assertEqual(code, 2, text)

    def test_prune_removes_unmodified_leftovers_only(self):
        self.assertEqual(self.install()[0], 0)
        clean = self.path("tools/doc_kit/obsolete.py")
        dirty = self.path("tools/doc_kit/obsolete_dirty.py")
        for rel, text in (("tools/doc_kit/obsolete.py", "x\n"),
                          ("tools/doc_kit/obsolete_dirty.py", "old\n")):
            path = self.path(rel)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        manifest["files"]["tools/doc_kit/obsolete.py"] = install.sha256_file(clean)
        manifest["files"]["tools/doc_kit/obsolete_dirty.py"] = install.sha256_file(dirty)
        with open(self.path("tools/doc_kit/kit_manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False)
        with open(dirty, "w", encoding="utf-8") as fh:
            fh.write("project changed\n")
        code, _, err = self.install("--prune")
        self.assertEqual(code, 1)                  # 保留了改过的遗留文件：退出码 1
        self.assertFalse(os.path.exists(clean))
        self.assertTrue(os.path.exists(dirty))
        self.assertIn("obsolete_dirty.py", err)

    def test_missing_leftovers_are_dropped_from_the_manifest(self):
        """清单登记过、磁盘上已经不存在的遗留项不再保留登记。

        skill 改名后旧目录会整体消失；如果还把它们写回清单，`status` 会永远
        报一条不存在的遗留文件。
        """
        self.assertEqual(self.install()[0], 0)
        rel = "tools/doc_kit/gone.py"
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        manifest["files"][rel] = "0" * 64
        with open(self.path("tools/doc_kit/kit_manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False)
        self.assertEqual(self.install()[0], 0)
        self.assertNotIn(rel, self.json("tools/doc_kit/kit_manifest.json")["files"])

    def add_legacy_skill(self, rel, content, recorded=None):
        """在目标项目里造一个 0.4.x 时代的 skill 文件并登记进清单。"""
        path = self.path(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        manifest["files"][rel] = recorded or install.sha256_file(path)
        with open(self.path("tools/doc_kit/kit_manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False)
        return path

    def test_upgrade_removes_renamed_skills_without_prune(self):
        """旧版 doc-* skill 改名后，升级要自动清掉，不能留两套流程。"""
        self.assertEqual(self.install()[0], 0)
        rel = ".claude/skills/doc-sync/SKILL.md"
        path = self.add_legacy_skill(rel, "旧的 skill 正文\n")
        self.assertEqual(self.install()[0], 0)                  # 没给 --prune
        self.assertFalse(os.path.exists(path))
        self.assertFalse(os.path.isdir(os.path.dirname(path)))  # 空目录一并清掉
        self.assertNotIn(rel, self.json("tools/doc_kit/kit_manifest.json")["files"])

    def test_modified_legacy_skill_is_kept_with_a_warning(self):
        self.assertEqual(self.install()[0], 0)
        rel = ".claude/skills/doc-check/SKILL.md"
        path = self.add_legacy_skill(rel, "项目改过的旧 skill\n", recorded="0" * 64)
        code, _, err = self.install()
        self.assertEqual(code, 1)                  # 有保留项：退出码 1，提示人工处理
        self.assertTrue(os.path.isfile(path))
        self.assertIn(rel, self.json("tools/doc_kit/kit_manifest.json")["files"])
        self.assertIn("旧 skill", err)

    def test_removing_a_preset_drops_its_unchanged_sections(self):
        self.assertEqual(self.install("--preset", "c-cpp-embedded")[0], 0)
        self.assertIn("## 注释模板", self.text("AGENTS.md"))
        code, _, _ = self.install("--preset", "none")
        self.assertEqual(code, 0)
        self.assertNotIn("## 注释模板", self.text("AGENTS.md"))

    def test_migrating_docs_root_moves_the_tree(self):
        self.assertEqual(self.install("--docs-root", "docs/开发文档")[0], 0)
        code, _, _ = self.install("--docs-root", "docs2", "--migrate-docs-root")
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(self.path("docs/开发文档/概要设计.md")))
        self.assertTrue(os.path.isfile(self.path("docs2/概要设计.md")))
        self.assertEqual(self.json("tools/doc_kit/config.json")["docs_root"], "docs2")

    def test_changing_docs_root_without_the_flag_aborts(self):
        self.assertEqual(self.install()[0], 0)
        code, _, _ = self.install("--docs-root", "docs2")
        self.assertEqual(code, 2)

    def test_dry_run_json_lists_actions(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = install.main(["init", "--dry-run", "--json", "--target", self.target])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertTrue(data["actions"])
        self.assertEqual(data["language"], "zh")
        for item in data["actions"]:
            self.assertEqual(sorted(item), ["action", "category", "path"])


class TestSymlinkDocsRoot(InstallCase):
    def test_symlinked_docs_root_cannot_escape_the_target(self):
        self.assertEqual(self.install("--docs-root", "docs2")[0], 0)
        docs2 = self.path("docs2")
        outside = os.path.join(self.base, "outside-docs")
        os.mkdir(outside)
        shutil.rmtree(docs2)
        os.symlink(outside, docs2)                                            # 文档根变成指向目标外的链接
        code, _, err = self.install()
        self.assertEqual((code, tree(outside)), (2, {}))                      # 目标外零写入
        self.assertTrue(err.startswith("错误：文档根"), err)


@unittest.skipIf(os.name == "nt", "Windows 创建符号链接需要额外权限")
class TestWritePathSafety(InstallCase):
    """安装侧所有写路径都要经祖先目录的真实路径检查，不能顺着符号链接写到目标外。"""

    def test_tools_symlink_to_outside_is_refused_before_anything_is_written(self):
        outside = os.path.join(self.base, "outside-tools")
        os.mkdir(outside)
        os.symlink(outside, self.path("tools"))                               # tools 指向目标外
        code, _, err = self.install()
        self.assertEqual((code, os.listdir(outside)), (2, []))                # 目标外零写入
        self.assertIn("目标目录之外", err)

    def test_claude_symlink_to_outside_is_refused_before_anything_is_written(self):
        outside = os.path.join(self.base, "outside-claude")
        os.mkdir(outside)
        os.symlink(outside, self.path(".claude"))                             # .claude 指向目标外
        code, _, err = self.install()
        self.assertEqual((code, os.listdir(outside)), (2, []))
        self.assertIn("目标目录之外", err)

    def test_dangling_leaf_symlink_is_not_followed(self):
        self.assertEqual(self.install()[0], 0)
        victim = os.path.join(self.base, "victim.py")                         # 链接目标：目标外的一个不存在的文件
        leaf = self.path("tools/doc_kit/doc_lint.py")
        os.remove(leaf)
        os.symlink(victim, leaf)                                              # 悬空链接：安装时不能顺着它写穿
        code, _, _ = self.install()
        self.assertIn(code, (0, 2))                                           # 安全拒绝或安全替换都可以
        self.assertFalse(os.path.exists(victim))                              # 关键：目标外零写入
        if code == 0:                                                         # 安全替换：叶子不再是符号链接
            self.assertFalse(os.path.islink(leaf))

    def test_normal_install_then_uninstall_still_works(self):
        self.assertEqual(self.install()[0], 0)
        code, out, err = run_install(self.kit, self.target, "--uninstall")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(os.path.exists(self.path("tools")))                  # 正常卸载不因安全守卫而中断
        self.assertFalse(os.path.exists(self.path(".claude/skills")))


@unittest.skipIf(os.name == "nt", "Windows 没有 umask 语义")
class TestNewFileMode(SettingsCase):
    def test_new_file_gets_umask_adjusted_mode(self):
        old = os.umask(0o027)
        self.addCleanup(os.umask, old)
        install.write_text_atomic(self.path, "新\n")
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)    # 0o666 & ~0o027

    def test_existing_file_mode_is_still_kept(self):
        write(self.path, "旧\n")
        os.chmod(self.path, 0o640)
        old = os.umask(0o027)
        self.addCleanup(os.umask, old)
        install.write_text_atomic(self.path, "新\n")
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)

    def test_symlink_leaf_is_treated_as_a_new_file(self):
        target = write(os.path.join(self.root, "真实文件"), "原内容\n")
        os.chmod(target, 0o600)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        os.symlink(target, self.path)                                  # 叶子是指向已有文件的符号链接
        old = os.umask(0o027)
        self.addCleanup(os.umask, old)
        install.write_text_atomic(self.path, "新\n")
        self.assertFalse(os.path.islink(self.path))                    # 替换链接本身，不写穿
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)   # 不继承链接目标的 0o600
        self.assertEqual(tpl.read(target), "原内容\n")                  # 目标文件一个字节不动


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestOptionsInPractice(InstallCase):
    def test_custom_docs_root(self):
        code, out, _ = self.install("--docs-root", "docs")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(self.path("docs/index.md")))
        self.assertFalse(os.path.exists(self.path("docs/开发文档")))
        cfg = self.json("tools/doc_kit/config.json")
        self.assertEqual((cfg["docs_root"], cfg["guard"]["ignore"]),
                         ("docs", ["docs/**", "tools/doc_kit/**", ".claude/**"]))
        self.assertIn("docs/index.md", self.text("AGENTS.md"))
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/记忆/草稿本.md\n" + install.GIT_END + "\n")
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["docs_root"], "docs")
        self.assertEqual(doc_lint.lint_project(self.target)["findings"], [])

    def test_existing_config_docs_root_is_used_everywhere(self):
        self.assertEqual(self.install()[0], 0)
        cfg = self.json("tools/doc_kit/config.json")
        cfg["docs_root"] = "docs"
        write(self.path("tools/doc_kit/config.json"), json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
        code, out, _ = self.install()                       # 升级不带 --docs-root：existing config 的值生效
        self.assertEqual(code, 0, out)
        self.assertEqual(self.json("tools/doc_kit/config.json")["docs_root"], "docs")
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["docs_root"], "docs")
        self.assertTrue(os.path.exists(self.path("docs/index.md")))            # 骨架写到 effective 根
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_project_name_from_git_remote(self):
        subprocess.run(["git", "init", "-q", self.target], check=True)
        kitpath.git("remote", "add", "origin", "http://example.invalid/team/Widget.git", cwd=self.target)
        self.assertEqual(self.install()[0], 0)
        self.assertTrue(self.text("docs/开发文档/index.md").startswith("# Widget"))
        self.assertRegex(self.text("CLAUDE.md"), r"(?m)^# Widget$")

    def test_preset_rules_only_merged_into_a_new_check_index(self):
        check = "docs/开发文档/代码检查/index.md"
        self.assertEqual(self.install("--preset", "c-cpp-embedded")[0], 0)
        text = self.text(check)
        self.assertEqual(re.findall(r"^### ([GC]\d) ", text, flags=re.M),
                         ["G%d" % n for n in range(1, 9)] + ["C%d" % n for n in range(1, 7)])
        self.assertNotIn(install.PRESET_RULES_MARKER, text)
        rules = os.path.join(self.kit, "kit", "presets", "c-cpp-embedded", "zh", "check-rules.md")
        write(rules, tpl.read(rules) + "\n### C7 以后版本新增的规则\n\n说明。\n")
        self.assertEqual(self.install()[0], 0)
        self.assertNotIn("### C7", self.text(check))                 # 已存在的骨架文档一个字节都不动

    def test_preset_none(self):
        code, _, _ = self.install("--preset", "none")
        self.assertEqual(code, 0)
        check = self.text("docs/开发文档/代码检查/index.md")
        self.assertNotIn("### C1", check)
        self.assertNotIn(install.PRESET_RULES_MARKER, check)          # 没有预设规则：标记那一行删掉
        self.assertNotIn("\n\n\n", check)                             # 删标记行后不留两个连续空行
        conventions = self.body("AGENTS.md", install.CONV_BEGIN, install.CONV_END)
        self.assertEqual(tpl.h2(conventions), tpl.CONVENTION_SECTIONS)
        self.assertEqual(conventions.count("<!-- TODO(doc-init) -->"), len(tpl.CONVENTION_SECTIONS))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["presets"], [])


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestHookChoices(InstallCase):
    def test_hooks_off_and_remembered(self):
        code, _, _ = self.install("--hooks", "off")
        self.assertEqual((code, os.path.exists(self.path(".claude/settings.json"))), (0, False))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"],
                         {"enabled": False, "settings": "project", "python_cmd": None})
        self.assertEqual(self.install()[0], 0)                              # 升级不带参数：沿用 off
        self.assertFalse(os.path.exists(self.path(".claude/settings.json")))

    def test_hooks_off_removes_installed_hooks(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.install("--hooks", "off")[0], 0)
        self.assertNotIn("doc_kit/doc_hooks.py", self.text(".claude/settings.json"))

    def test_settings_local_moves_the_entries(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.install("--settings", "local")[0], 0)
        self.assertNotIn("doc_kit/doc_hooks.py", self.text(".claude/settings.json"))      # 不会两处都留着
        self.assertIn("doc_kit/doc_hooks.py", self.text(".claude/settings.local.json"))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["settings"], "local")

    def test_settings_move_back_from_local_to_project(self):
        self.assertEqual(self.install("--settings", "local")[0], 0)
        self.assertIn("doc_kit/doc_hooks.py", self.text(".claude/settings.local.json"))
        self.assertEqual(self.install("--settings", "project")[0], 0)        # 反向迁移
        self.assertNotIn("doc_kit/doc_hooks.py", self.text(".claude/settings.local.json"))
        self.assertIn("doc_kit/doc_hooks.py", self.text(".claude/settings.json"))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["settings"], "project")

    def test_python_cmd_is_recorded_and_reused(self):
        self.assertIn(self.install("--python-cmd", "py -3")[0], (0, 1))   # 本机有没有 py 启动器，退出码不一样
        handler = self.json(".claude/settings.json")["hooks"]["Stop"][0]["hooks"][0]
        self.assertEqual((handler["command"], handler["args"][0]), ("py", "-3"))
        self.assertEqual(handler["args"][-2:], ["${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py", "stop"])
        self.assertIn(self.install()[0], (0, 1))                           # 升级不带参数：沿用 exec form
        self.assertEqual(self.json(".claude/settings.json")["hooks"]["Stop"][0]["hooks"][0]["command"], "py")
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["python_cmd"], "py -3")
        code, out, _ = self.install("--python-cmd", "auto")               # auto：回到跨平台的 shell form
        self.assertEqual((code, "doc-kit selftest:" in out), (0, True))
        self.assertNotIn("args", self.json(".claude/settings.json")["hooks"]["Stop"][0]["hooks"][0])
        self.assertIsNone(self.json("tools/doc_kit/kit_manifest.json")["hooks"]["python_cmd"])

    def test_warning_when_the_hook_cannot_run(self):
        code, out, err = self.install("--python-cmd", "no-such-python-3")
        self.assertEqual(code, 1)
        self.assertNotIn("doc-kit selftest:", out)
        self.assertRegex(err, r"钩子在本机不会生效（启动失败")              # 警告只写标准错误
        self.assertIn("--python-cmd", err)                                 # 给出改法


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestKeepWhatTheProjectChanged(InstallCase):
    def test_modified_skill_is_kept_reported_and_overwritten_only_with_force(self):
        self.assertEqual(self.install()[0], 0)
        rel = ".claude/skills/doc-kit-sync/SKILL.md"
        write(self.path(rel), tpl.read(self.path(rel)) + "\n项目自己补充的说明。\n")
        source_rel = install.kit_source_path(rel, "zh")
        source = os.path.join(self.kit, *source_rel.split("/"))
        write(source, tpl.read(source) + "\n新版本改了这里。\n")
        code, out, _ = self.install()
        self.assertEqual(code, 1)
        self.assertIn("项目自己补充的说明", self.text(rel))
        self.assertNotIn("新版本改了这里", self.text(rel))
        self.assertRegex(out, r"(?m)^\s*保留\s+" + re.escape(rel) + r"$")
        self.assertIn("新增 0 / 替换 0 / 保留（项目改过）1", out)
        self.assertEqual(self.install("--force")[0], 0)
        self.assertIn("新版本改了这里", self.text(rel))

    def test_modified_conventions_survive_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        self.set_body("AGENTS.md", install.CONV_BEGIN, install.CONV_END, "## 构建与测试\n\n本项目：make all\n")
        core = os.path.join(self.kit, "kit", "agents", "zh", "core.md")
        write(core, tpl.read(core) + "\n新版本加进来的一句话。\n")
        code, _, _ = self.install()
        self.assertEqual(code, 0)
        self.assertEqual(self.body("AGENTS.md", install.CONV_BEGIN, install.CONV_END), "## 构建与测试\n\n本项目：make all\n")
        self.assertIn("新版本加进来的一句话。", self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END))

    def test_reference_block_is_not_rewritten_on_upgrade(self):
        self.assertEqual(self.install()[0], 0)
        body = "@AGENTS.md\n\n项目自己改过的引用块。\n"
        self.set_body("CLAUDE.md", install.CLAUDE_BEGIN, install.CLAUDE_END, body)
        before = self.text("CLAUDE.md")
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.text("CLAUDE.md"), before)                    # 升级不读不写引用块（设计 5.2）
        self.assertEqual(self.body("CLAUDE.md", install.CLAUDE_BEGIN, install.CLAUDE_END), body)


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestPathsAndEnvironment(InstallCase):
    def test_path_with_spaces_and_chinese(self):
        self.target = os.path.join(self.base, "项目 dir（测试）")
        os.mkdir(self.target)
        code, out, err = self.install()
        self.assertEqual(code, 0, out + err)
        self.assertIn("doc-kit selftest:", out)                            # 钩子自检在这样的路径下也跑得通
        self.assertIsNotNone(self.body("AGENTS.md", install.CORE_BEGIN, install.CORE_END))
        self.assertEqual(self.json("tools/doc_kit/kit_manifest.json")["docs_root"], "docs/开发文档")

    @unittest.skipIf(os.name == "nt", "用 PATH 模拟「一个解释器都没有」只在 POSIX 上可靠")
    def test_unusable_interpreters_produce_a_warning(self):
        empty = os.path.join(self.base, "空目录")
        os.mkdir(empty)
        code, out, err = self.install(env={"PATH": empty})
        self.assertEqual(code, 1)
        self.assertIn("钩子在本机不会生效", err)                            # 警告只写标准错误
        self.assertIn("没有任何输出", err)                                 # 原因要说清楚，不能只是一句「失败」
        self.assertIn("--python-cmd", err)
        self.assertNotIn("doc-kit selftest:", out)


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestUninstall(InstallCase):
    """卸载场景：只删清单登记且未被项目修改的文件，项目内容与文档骨架保留。"""

    def uninstall(self, *args):
        """在目标项目里跑一次卸载，返回 (退出码, 标准输出, 标准错误)。"""
        return run_install(self.kit, self.target, "--uninstall", *args)

    def customize(self):
        """装好之后让项目「用过」一遍：填了约定区、写了进度、加了外来钩子。"""
        self.set_body("AGENTS.md", install.CONV_BEGIN, install.CONV_END, "## 构建与测试\n\n本项目：make all\n")
        write(self.path("docs/开发文档/记忆/进度记忆.md"), "# 进度\n\n## 正在执行\n\n- 正在做卸载测试。\n")
        settings = self.json(".claude/settings.json")
        settings["hooks"]["Stop"].insert(0, {"hooks": [{"type": "command", "command": "echo bye"}]})
        write(self.path(".claude/settings.json"), install.dump_settings(settings))

    def test_uninstall_removes_the_kit_and_keeps_project_content(self):
        self.assertEqual(self.install()[0], 0)
        self.customize()
        os.remove(self.path("docs/开发文档/记忆/草稿本.md"))       # 草稿本删了：.gitignore 的受管块也该走
        code, out, _ = self.uninstall()
        self.assertEqual(code, 0, out)
        for rel in ("tools", ".claude/skills", ".gitignore"):
            self.assertFalse(os.path.exists(self.path(rel)), rel)      # 套件自己的东西清干净，空目录也清
        agents = self.text("AGENTS.md")
        self.assertNotIn("doc-kit:", agents)
        self.assertEqual(agents, "## 构建与测试\n\n本项目：make all\n")   # 约定区只摘标记
        claude = self.text("CLAUDE.md")
        self.assertNotIn("doc-kit:", claude)
        self.assertNotIn(install.CLAUDE_BEGIN, claude)                 # 引用块删掉
        self.assertNotIn(install.CLAUDE_REF_BODY, claude)              # 引用块正文也不见了
        self.assertNotIn("\n@AGENTS.md\n", claude)                     # 引用行独立成行时才算引用
        self.assertRegex(claude, r"(?m)^# proj$")                       # 项目补充区的骨架留着
        self.assertEqual(self.json(".claude/settings.json")["hooks"]["Stop"],
                         [{"hooks": [{"type": "command", "command": "echo bye"}]}])   # 外来的钩子还在
        self.assertIn("正在做卸载测试", self.text("docs/开发文档/记忆/进度记忆.md"))
        self.assertTrue(os.path.exists(self.path("docs/开发文档/index.md")))

    def test_gitignore_block_stays_while_the_draft_exists(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.uninstall()[0], 0)
        self.assertEqual(self.text(".gitignore"),
                         install.GIT_BEGIN + "\ndocs/开发文档/记忆/草稿本.md\n" + install.GIT_END + "\n")

    def test_uninstall_strips_hooks_from_settings_local(self):
        self.assertEqual(self.install("--settings", "local")[0], 0)
        self.assertIn("doc_kit/doc_hooks.py", self.text(".claude/settings.local.json"))
        code, out, err = self.uninstall()
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("doc_kit/doc_hooks.py", self.text(".claude/settings.local.json"))
        self.assertEqual(self.json(".claude/settings.local.json"), {})       # 只摘钩子，文件本身留下
        self.assertFalse(os.path.exists(self.path(".claude/skills")))

    def test_forged_manifest_entry_outside_the_kit_is_never_deleted(self):
        self.assertEqual(self.install()[0], 0)
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        manifest["files"]["AGENTS.md"] = install.sha256_file(self.path("AGENTS.md"))   # 伪造：把项目文件登记成套件文件
        write(self.path("tools/doc_kit/kit_manifest.json"),
              json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        code, out, err = self.uninstall("--force")                             # 即便 --force 也不删白名单外的路径
        self.assertEqual(code, 1, out + err)                                   # 计入保留
        self.assertTrue(os.path.exists(self.path("AGENTS.md")))                # 文件本身没被删除
        self.assertNotIn(install.CORE_BEGIN, self.text("AGENTS.md"))           # 正常卸载仍会摘掉受管块
        self.assertIn("AGENTS.md", out)
        self.assertIn("不在卸载范围", err)
        self.assertTrue(os.path.exists(self.path("tools/doc_kit/kit_manifest.json")))   # 有保留时清单留着

    def test_modified_files_are_kept_until_force(self):
        self.assertEqual(self.install()[0], 0)
        kept = (".claude/skills/doc-kit-sync/SKILL.md", "tools/doc_kit/doc_lint.py")
        for rel in kept:
            write(self.path(rel), tpl.read(self.path(rel)) + "\n# 项目改过\n")
        code, out, _ = self.uninstall()
        self.assertEqual(code, 1)
        for rel in kept:
            self.assertIn("# 项目改过", self.text(rel))
            self.assertRegex(out, r"(?m)^\s*保留\s+" + re.escape(rel) + r"$")
        self.assertTrue(os.path.exists(self.path("tools/doc_kit/kit_manifest.json")))   # 留着清单，才能加 --force 再卸一次
        self.assertEqual(self.uninstall("--force")[0], 0)
        self.assertEqual([rel for rel in kept if os.path.exists(self.path(rel))], [])
        self.assertFalse(os.path.exists(self.path("tools")))

    def test_without_manifest_aborts(self):
        code, _, err = self.uninstall()
        self.assertEqual((code, tree(self.target)), (2, {}))
        self.assertIn("清单", err)

    def test_untouched_conventions_stay_as_plain_text(self):
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.uninstall()[0], 0)
        agents = self.text("AGENTS.md")
        self.assertEqual(tpl.h2(agents), tpl.CONVENTION_SECTIONS)            # 没填过的约定区也留着
        # 默认不装预设：七个约定小节都还是 TODO（由 doc-kit-init 按证据填）
        self.assertEqual(agents.count("<!-- TODO(doc-init) -->"), len(tpl.CONVENTION_SECTIONS))

    def test_dry_run_is_rejected(self):
        self.assertEqual(self.install()[0], 0)
        before = tree(self.target)
        code, _, err = self.uninstall("--dry-run")
        self.assertEqual((code, tree(self.target)), (2, before))             # 卸载不接受 --dry-run，什么都不动
        self.assertIn("--uninstall", err)
        self.assertIn("--dry-run", err)

    def test_manifest_path_rejects_unsafe_entries(self):
        """清单路径只接受目标目录内的普通相对路径；盘符、UNC、..、空段都拒绝。"""
        for rel in ("", ".", "..", "../x", "a/../b", "a//b", "/abs/x", "\\abs\\x",
                    "C:/x", "C:\\x", "C:x", "//server/share/x", "\\\\server\\share\\x",
                    None, 3, ["x"]):
            with self.subTest(rel), self.assertRaises(install.InstallerError):
                install._manifest_path(self.target, rel)
        self.assertEqual(install._manifest_path(self.target, "tools/doc_kit/x.py"),
                         os.path.join(self.target, "tools", "doc_kit", "x.py"))

    def test_manifest_entry_cannot_escape_the_target(self):
        victim = write(os.path.join(self.base, "victim.txt"), "别删我\n")
        self.assertEqual(self.install()[0], 0)
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        manifest["files"]["../victim.txt"] = install.sha256_file(victim)
        write(self.path("tools/doc_kit/kit_manifest.json"),
              json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        code, _, err = self.uninstall("--force")                              # 即便 --force 也不能越界
        self.assertEqual(code, 2)
        self.assertEqual(tpl.read(victim), "别删我\n")
        self.assertTrue(os.path.exists(self.path("tools/doc_kit/kit_manifest.json")))
        self.assertIn("清单", err)

    @unittest.skipIf(os.name == "nt", "Windows 创建符号链接需要额外权限")
    def test_symlinked_manifest_directory_cannot_escape(self):
        outside = os.path.join(self.base, "outside")
        os.mkdir(outside)
        victim = write(os.path.join(outside, "victim.txt"), "别删我\n")
        self.assertEqual(self.install()[0], 0)
        os.symlink(outside, self.path("linkdir"))                             # 指向目标外的目录
        manifest = self.json("tools/doc_kit/kit_manifest.json")
        manifest["files"]["linkdir/victim.txt"] = install.sha256_file(victim)
        write(self.path("tools/doc_kit/kit_manifest.json"),
              json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        code, _, err = self.uninstall("--force")
        self.assertEqual(code, 2)
        self.assertEqual(tpl.read(victim), "别删我\n")
        self.assertIn("清单", err)

    def test_broken_settings_abort_before_deleting_anything(self):
        self.assertEqual(self.install()[0], 0)
        settings = self.path(".claude/settings.json")
        write(settings, '{\n  // 团队约定：不许自动提交\n  "hooks": {}\n}\n')
        before = tree(self.target)
        code, _, err = self.uninstall()
        self.assertEqual((code, tree(self.target)), (2, before))              # 预检失败：套件文件与清单都还在
        self.assertIn(settings, err)


# 迁移到按语言分目录之前，kit_owned_files() 的完整目标路径清单。目标项目里的
# 路径不能因为资产换位置而变化，这份快照就是「清单键零漂移」的判据。
TARGET_SNAPSHOT = [
    ".claude/skills/doc-kit-audit/SKILL.md",
    ".claude/skills/doc-kit-check/SKILL.md",
    ".claude/skills/doc-kit-i18n/SKILL.md",
    ".claude/skills/doc-kit-init/SKILL.md",
    ".claude/skills/doc-kit-memory/SKILL.md",
    ".claude/skills/doc-kit-organize/SKILL.md",
    ".claude/skills/doc-kit-plan/SKILL.md",
    ".claude/skills/doc-kit-release/SKILL.md",
    ".claude/skills/doc-kit-resume/SKILL.md",
    ".claude/skills/doc-kit-sync/SKILL.md",
    ".claude/skills/doc-kit-task/SKILL.md",
    ".claude/skills/doc-kit-triage/SKILL.md",
    "tools/doc_kit/config.json",
    "tools/doc_kit/doc_common.py",
    "tools/doc_kit/doc_flow.py",
    "tools/doc_kit/doc_hooks.py",
    "tools/doc_kit/doc_lint.py",
    "tools/doc_kit/doc_symbols.json",
    "tools/doc_kit/doc_symbols.py",
    "tools/doc_kit/messages.py",
]


class TestMergedConfigLanguage(unittest.TestCase):
    """安装器合并配置时按项目语言取默认值，不能把中文默认值写进英文项目。"""

    def test_language_switch_refreshes_language_defaults_but_keeps_docs_root(self):
        """zh 配置切 en：关键词等旧默认值换英文，docs_root 与项目改动保留。"""
        existing = doc_common.default_config("zh")
        existing["docs_root"] = "docs/开发文档"
        existing["guard"]["ignore"].append("custom/**")
        cfg = install.merged_config(existing, "docs/开发文档", "en")
        self.assertEqual(cfg["language"], "en")
        self.assertEqual(cfg["docs_root"], "docs/开发文档")          # 文档根不因语言切换改变
        self.assertEqual(cfg["memory_keywords"],
                         list(doc_common.profile("en")["memory_keywords"]))
        self.assertEqual(cfg["guard"]["temp_keywords"],
                         list(doc_common.profile("en")["temp_keywords"]))
        self.assertEqual(cfg["guard"]["context_keywords"],
                         list(doc_common.profile("en")["context_keywords"]))
        self.assertIn("custom/**", cfg["guard"]["ignore"])           # 项目自己加的忽略项保留

    def test_en_existing_config_gets_english_defaults(self):
        cfg = install.merged_config({"language": "en", "docs_root": "docs"}, "docs")
        zh = doc_common.profile("zh")
        en = doc_common.profile("en")
        self.assertEqual(cfg["language"], "en")
        self.assertEqual(cfg["memory_keywords"], list(en["memory_keywords"]))
        self.assertNotEqual(cfg["memory_keywords"], list(zh["memory_keywords"]))
        self.assertEqual(cfg["guard"]["temp_keywords"], list(en["temp_keywords"]))
        self.assertEqual(cfg["guard"]["context_keywords"], list(en["context_keywords"]))
        self.assertEqual(cfg["pre_compact_text"], en["pre_compact_text"])
        self.assertIn("docs/**", cfg["guard"]["ignore"])
        self.assertNotIn("docs/开发文档/**", cfg["guard"]["ignore"])

    def test_en_custom_docs_root_leaves_no_chinese_ignore(self):
        cfg = install.merged_config({"language": "en", "docs_root": "docz"}, "docz")
        self.assertEqual(cfg["guard"]["ignore"][0], "docz/**")
        self.assertNotIn("docs/**", cfg["guard"]["ignore"])
        self.assertNotIn("docs/开发文档/**", cfg["guard"]["ignore"])

    def test_target_language_reads_the_project_config(self):
        root = kitpath.make_project({}, {"language": "en", "docs_root": "docs"})
        self.addCleanup(shutil.rmtree, root, True)
        self.assertEqual(install._target_language(root), "en")


class TestAssetLanguageLayout(unittest.TestCase):
    """资产按语言分目录：目标路径冻结、源码映射覆盖四类资产、自举副本一致。"""

    def test_kit_owned_targets_are_frozen(self):
        self.assertEqual(install.kit_owned_files(), TARGET_SNAPSHOT)

    def test_kit_source_path_maps_every_asset_kind(self):
        self.assertEqual(install.kit_source_path(".claude/skills/doc-kit-sync/SKILL.md", "zh"),
                         "kit/skills/zh/doc-kit-sync/SKILL.md")
        self.assertEqual(install.kit_source_path("kit/agents/core.md", "en"),
                         "kit/agents/en/core.md")
        self.assertEqual(install.kit_source_path("kit/docs/index.md", "zh"),
                         "kit/docs/zh/index.md")
        self.assertEqual(install.kit_source_path(
            "kit/presets/c-cpp-embedded/conventions.md", "zh"),
            "kit/presets/c-cpp-embedded/zh/conventions.md")
        self.assertEqual(install.kit_source_path("tools/doc_kit/doc_lint.py", "en"),
                         "tools/doc_kit/doc_lint.py")

    def test_copy_kit_fake_skills_live_in_language_source(self):
        # 夹具必须同时写目标副本与套件源：安装器从 kit/skills/zh 取源，
        # 只写 .claude/skills 会让自举用例拿假 skill 去比真 skill。
        base, kit = copy_kit()
        self.addCleanup(shutil.rmtree, base, True)
        for name in install.SKILLS:
            with self.subTest(name):
                copy = tpl.read(os.path.join(kit, ".claude", "skills", name, "SKILL.md"))
                src = tpl.read(os.path.join(kit, "kit", "skills", "zh", name, "SKILL.md"))
                self.assertEqual(copy, src)
                self.assertIn("假的 skill", src)

    def test_repo_skills_copy_matches_kit_source(self):
        # `.claude/skills` 是仓库自己的安装产物；套件源在 kit/skills/zh。两者必须
        # 逐字节一致，否则安装器复制出去的内容与仓库里被检查的 skills 不是一份。
        for name in install.SKILLS:
            with self.subTest(name):
                copy = os.path.join(kitpath.KIT_ROOT, ".claude", "skills", name, "SKILL.md")
                src = os.path.join(kitpath.KIT_ROOT, "kit", "skills", "zh", name, "SKILL.md")
                self.assertEqual(tpl.read(copy), tpl.read(src))


@unittest.skipIf(os.name == "nt", "Windows 的 Git Bash 行为未实测")
class TestBootstrap(unittest.TestCase):
    def test_target_is_the_kit_itself(self):
        base, kit = copy_kit()
        self.addCleanup(shutil.rmtree, base, True)
        owned = install.kit_owned_files(kit)
        before = {rel: install.sha256_file(os.path.join(kit, *rel.split("/"))) for rel in owned}
        code, out, err = run_install(kit, kit)
        self.assertEqual(code, 0, out + err)
        for rel in ("AGENTS.md", "CLAUDE.md", ".gitignore", ".claude/settings.json", "tools/doc_kit/kit_manifest.json",
                    "docs/开发文档/index.md", "docs/开发文档/记忆/草稿本.md"):
            self.assertTrue(os.path.exists(os.path.join(kit, *rel.split("/"))), rel)
        after = {rel: install.sha256_file(os.path.join(kit, *rel.split("/"))) for rel in owned}
        self.assertEqual(after, before)                                   # 目标 == 源：自己的文件一个字节都不重写
        self.assertEqual(json.loads(tpl.read(os.path.join(kit, *install.MANIFEST.split("/"))))["files"], after)
        self.assertEqual(doc_lint.lint_project(kit)["findings"], [])      # 自举后的套件目录：lint 干净
        self.assertEqual(run_install(kit, kit, "--dry-run")[0], 0)        # 再装一次（升级）也走得通


class TestUpgradeAddsRequirementIndexLink(InstallCase):
    """1.1.0 升级迁移：新增的需求分析索引要能从根索引到达，否则 I01 失败。"""

    def test_upgrade_appends_requirement_link_once(self):
        self.assertEqual(self.install()[0], 0)
        rel = "docs/开发文档/index.md"
        original = self.text(rel)
        stripped = "\n".join(line for line in original.splitlines()
                             if "需求分析/index.md" not in line) + "\n"
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(stripped)
        self.assertNotIn("需求分析/index.md", self.text(rel))

        self.assertEqual(self.install()[0], 0)
        upgraded = self.text(rel)
        self.assertEqual(upgraded.count("需求分析/index.md"), 1)
        self.assertTrue(upgraded.startswith(stripped.rstrip("\n")))

        self.assertEqual(self.install()[0], 0)          # 幂等：不再追加
        self.assertEqual(self.text(rel).count("需求分析/index.md"), 1)

    def test_url_encoded_requirement_link_is_recognized(self):
        """迁移按链接解析：URL 编码的等价链接不应被当成缺失。"""
        self.assertEqual(self.install()[0], 0)
        rel = "docs/开发文档/index.md"
        original = self.text(rel)
        encoded = original.replace(
            "需求分析/index.md",
            "%E9%9C%80%E6%B1%82%E5%88%86%E6%9E%90/index.md")
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(encoded)
        self.assertEqual(self.install()[0], 0)
        self.assertNotIn("## 需求分析", self.text(rel))

    def test_english_index_gets_english_heading(self):
        """根索引是英文时，迁移段也用英文标题。"""
        self.assertEqual(self.install()[0], 0)
        rel = "docs/开发文档/index.md"
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# Documentation\n\n- [Overview](overview-design.md)\n")
        self.assertEqual(self.install()[0], 0)
        text = self.text(rel)
        self.assertIn("## Requirements", text)
        self.assertNotIn("## 需求分析", text)

    def test_english_config_keeps_english_heading_even_with_cjk_name(self):
        """英文项目名里带中文时，迁移段仍用英文标题。"""
        self.assertEqual(self.install("--language", "en")[0], 0)
        rel = "docs/index.md"
        with open(self.path(rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# Docs 中文名\n")
        self.assertEqual(self.install("--language", "en")[0], 0)
        text = self.text(rel)
        self.assertIn("## Requirements", text)
        self.assertNotIn("## 需求分析", text)

    def test_upgrade_hints_legacy_tasks(self):
        """升级发现未登记的旧任务文档时，提示迁移命令。"""
        self.assertEqual(self.install()[0], 0)
        legacy = self.path("docs/开发文档/任务列表/tasks/9.旧任务任务.md")
        with open(legacy, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# 任务 9：旧任务\n")
        code, out, _ = self.install()
        self.assertEqual(code, 0)
        self.assertIn("migrate-index", out)

    def test_registered_legacy_docs_do_not_trigger_hint(self):
        """索引已是新格式且旧任务原文已按编号登记时，不再提示迁移。"""
        self.assertEqual(self.install()[0], 0)
        index = ("# 任务列表\n\n## 任务导航\n\n"
                 "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 档位 | 文档 |\n"
                 "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                 "| TASK-001 | 旧任务 | — | — | — | — | — | 已完成 | full | — |\n")
        with open(self.path("docs/开发文档/任务列表/index.md"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(index)
        legacy = self.path("docs/开发文档/任务列表/tasks/1.旧任务任务.md")
        with open(legacy, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# 任务 1：旧任务\n")
        code, out, _ = self.install()
        self.assertEqual(code, 0)
        self.assertNotIn("migrate-index", out)

    def test_old_index_template_still_triggers_hint(self):
        """索引仍是旧「按实施顺序」模板时，继续提示迁移。"""
        self.assertEqual(self.install()[0], 0)
        old_index = ("# 任务列表\n\n## 任务导航\n\n### 按实施顺序\n\n"
                     "| 序号 | 任务 | 状态 | 文档 |\n"
                     "| --- | --- | --- | --- |\n")
        with open(self.path("docs/开发文档/任务列表/index.md"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(old_index)
        code, out, _ = self.install()
        self.assertEqual(code, 0)
        self.assertIn("migrate-index", out)

    def test_redundant_views_trigger_compact_hint(self):
        """新格式索引仍含三张冗余视图时，升级提示 flow task compact。"""
        self.assertEqual(self.install()[0], 0)
        index = ("# 任务列表\n\n## 任务导航\n\n"
                 "| 编号 | 标题 | 需求 | 设计 | 用例 | 审核 | 模块 | 状态 | 档位 | 文档 |\n"
                 "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                 "| TASK-001 | 主任务 | — | — | — | — | — | 已完成 | full | — |\n\n"
                 "### 按模块\n\n"
                 "| 模块 | 编号 | 标题 | 状态 |\n"
                 "| --- | --- | --- | --- |\n"
                 "| m | TASK-001 | 主任务 | 已完成 |\n")
        with open(self.path("docs/开发文档/任务列表/index.md"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(index)
        code, out, _ = self.install()
        self.assertEqual(code, 0)
        self.assertIn("flow task compact", out)
        self.assertNotIn("migrate-index", out)
