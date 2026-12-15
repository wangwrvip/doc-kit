"""`doc-kit` 控制台入口（子命令归一）与打包元数据的测试。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import install  # noqa: E402

KIT = kitpath.KIT_ROOT


class TestNormalizeArgv(unittest.TestCase):
    """覆盖 `doc-kit init/upgrade/uninstall` 到安装器选项的映射。"""

    def test_init_and_upgrade_drop_the_word(self):
        self.assertEqual(install._normalize_argv(["init"]), [])
        self.assertEqual(install._normalize_argv(["upgrade", "--force"]), ["--force"])
        self.assertEqual(install._normalize_argv(["init", "--docs-root", "docs"]),
                         ["--docs-root", "docs"])

    def test_uninstall_becomes_the_switch(self):
        self.assertEqual(install._normalize_argv(["uninstall", "--force"]),
                         ["--uninstall", "--force"])

    def test_other_words_pass_through(self):
        self.assertEqual(install._normalize_argv(["--help"]), ["--help"])
        self.assertEqual(install._normalize_argv(["unknown"]), ["unknown"])
        self.assertEqual(install._normalize_argv([]), [])


class TestEntryPointBehaviour(unittest.TestCase):
    """直接调用 main()，验证子命令确实走到安装 / 卸载流程。"""

    def setUp(self):
        self.target = tempfile.mkdtemp(prefix="dockit-cli-")
        self.addCleanup(__import__("shutil").rmtree, self.target, True)

    def test_init_dry_run_succeeds_on_empty_directory(self):
        out = StringIO()
        with redirect_stdout(out):
            code = install.main(["init", "--dry-run", "--target", self.target])
        self.assertEqual(code, 0)
        self.assertIn("新增", out.getvalue())

    def test_uninstall_dry_run_is_rejected(self):
        err = StringIO()
        old = sys.stderr
        sys.stderr = err
        try:
            code = install.main(["uninstall", "--dry-run", "--target", self.target])
        finally:
            sys.stderr = old
        self.assertEqual(code, 2)
        self.assertIn("--uninstall 不支持 --dry-run", err.getvalue())


class TestPackagingMetadata(unittest.TestCase):
    """打包后 `doc_kit.install` 能找到的路径，必须与仓库里的源码一一对应。"""

    def test_version_file_is_single_source(self):
        with open(os.path.join(KIT, "VERSION"), encoding="utf-8") as fh:
            version = fh.read().strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        # setup.py 从 VERSION 读取版本号，pyproject 里不重复写
        with open(os.path.join(KIT, "setup.py"), encoding="utf-8") as fh:
            setup_text = fh.read()
        self.assertIn('ROOT / "VERSION"', setup_text)

    def test_staged_sources_exist(self):
        for rel in ("install.py", "VERSION", "kit", "tools/doc_kit", "kit/skills/zh"):
            self.assertTrue(os.path.exists(os.path.join(KIT, *rel.split("/"))), rel)

    def test_every_skill_source_is_staged(self):
        for name in install.SKILLS:
            path = os.path.join(KIT, "kit", "skills", "zh", name, "SKILL.md")
            self.assertTrue(os.path.isfile(path), name)

    def test_build_py_drops_stale_staged_dirs_and_includes_kit(self):
        # 增量构建时，已从 STAGED_DIRS 移除的旧目录（.claude）不能残留在
        # build_lib 里被 get_outputs() 当成产物带进 wheel。
        build_lib = tempfile.mkdtemp(prefix="dockit-build-")
        self.addCleanup(shutil.rmtree, build_lib, True)
        stale = os.path.join(build_lib, "doc_kit", ".claude", "skills", "stale", "SKILL.md")
        os.makedirs(os.path.dirname(stale))
        with open(stale, "w", encoding="utf-8") as fh:
            fh.write("stale\n")
        proc = subprocess.run(
            [sys.executable, "setup.py", "build_py", "--build-lib", build_lib],
            cwd=KIT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(os.path.exists(os.path.join(build_lib, "doc_kit", ".claude")))
        for rel in ("kit/skills/zh/doc-kit-sync/SKILL.md", "kit/docs/zh/index.md",
                    "kit/agents/zh/core.md"):
            self.assertTrue(
                os.path.isfile(os.path.join(build_lib, "doc_kit", *rel.split("/"))), rel)


class TestSuperpowersGuidance(unittest.TestCase):
    """安装收尾对可选插件 superpowers 的检测与引导。"""

    def test_detects_installed_plugin(self):
        home = tempfile.mkdtemp(prefix="dockit-home-")
        self.addCleanup(__import__("shutil").rmtree, home, True)
        plugins = os.path.join(home, ".claude", "plugins")
        os.makedirs(plugins)
        with open(os.path.join(plugins, "installed_plugins.json"), "w", encoding="utf-8") as fh:
            fh.write('{"plugins": {"superpowers@claude-plugins-official": '
                     '[{"version": "1.2.3"}]}}')
        self.assertEqual(install.superpowers_status(home), (True, "1.2.3"))
        self.assertIn("1.2.3", install.superpowers_hint(home))

    def test_missing_plugin_shows_install_command(self):
        home = tempfile.mkdtemp(prefix="dockit-home-")
        self.addCleanup(__import__("shutil").rmtree, home, True)
        self.assertEqual(install.superpowers_status(home), (False, None))
        hint = install.superpowers_hint(home)
        self.assertIn("/plugin install superpowers@claude-plugins-official", hint)


class TestInteractiveHelpers(unittest.TestCase):
    """交互选择菜单与冲突预览的小工具。"""

    def test_select_menu_navigation_enter_and_digits(self):
        out = StringIO()
        opts = [("zh", "中文"), ("en", "English")]
        self.assertEqual(install._select_menu("语言", opts, 0,
                                              keys=["enter"], out=out), "zh")
        self.assertEqual(install._select_menu("语言", opts, 0,
                                              keys=["down", "enter"], out=out), "en")
        self.assertEqual(install._select_menu("语言", opts, 0,
                                              keys=["up", "enter"], out=out), "en")
        self.assertEqual(install._select_menu("语言", opts, 0,
                                              keys=["digit:2"], out=out), "en")
        self.assertEqual(install._select_menu("语言", opts, 1,
                                              keys=["digit:1"], out=out), "zh")

    def test_select_menu_cancel_and_non_interactive_default(self):
        out = StringIO()
        opts = [("yes", "是"), ("no", "否")]
        self.assertEqual(install._select_menu("继续？", opts, 0,
                                              keys=["cancel"], out=out), "yes")
        self.assertEqual(install._select_menu("继续？", opts, 1,
                                              keys=[], out=out), "no")
        buf = StringIO()
        self.assertEqual(install._select_menu("继续？", opts, 1,
                                              interactive=False, out=buf), "no")
        self.assertEqual(buf.getvalue(), "")

    def test_ask_y_uses_menu_and_default(self):
        selected = []
        def fake_menu(title, options, default=0, **kwargs):
            selected.append((title, options, default))
            return options[default][0]
        with unittest.mock.patch.object(install, "_select_menu", side_effect=fake_menu):
            self.assertTrue(install._ask("继续？", True))
            self.assertFalse(install._ask("继续？", False))
        self.assertEqual(selected[0][2], 0)
        self.assertEqual(selected[1][2], 1)
        self.assertEqual([opt[0] for opt in selected[0][1]], ["yes", "no"])

    def test_keeps_preview_lists_modified_kit_file(self):
        target = tempfile.mkdtemp(prefix="dockit-keeps-")
        self.addCleanup(__import__("shutil").rmtree, target, True)
        rel = "tools/doc_kit/doc_hooks.py"
        path = os.path.join(target, *rel.split("/"))
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# 项目改过的版本\n")
        manifest = os.path.join(target, "tools", "doc_kit", "kit_manifest.json")
        with open(manifest, "w", encoding="utf-8") as fh:
            json.dump({"docs_root": "docs/开发文档", "files": {rel: "0" * 64}}, fh)
        self.assertIn(rel, install._keeps_preview(target))

    def test_yes_flag_is_parsed(self):
        args = install.parse_args(["--yes", "--target", "."])
        self.assertTrue(args.yes)


if __name__ == "__main__":
    unittest.main()


class TestOptionalDeps(unittest.TestCase):
    """可选依赖的安装命令缺失时要报出原因，而不是抛异常或静默。"""

    def test_missing_command_is_reported(self):
        err = StringIO()
        with redirect_stderr(err):
            ok = install._run_installer_command(["doc-kit-no-such-command"], "演示依赖")
        self.assertFalse(ok)
        self.assertIn("无法自动安装", err.getvalue())
        self.assertIn("doc-kit-no-such-command", err.getvalue())


class TestLanguageInstall(unittest.TestCase):
    """`--language` 的端到端行为：英文新装、zh->en 升级、非法值。"""

    def setUp(self):
        self.target = tempfile.mkdtemp(prefix="dockit-lang-")
        self.addCleanup(shutil.rmtree, self.target, True)

    def main(self, *args):
        out = StringIO()
        # 语言安装用例不关心可选依赖：CI 上没有 claude 命令，真实地走
        # install_superpowers() 会在测试日志里打印「无法自动安装」，看起来像
        # 失败。这里把依赖引导隔离掉，缺失命令的行为由 TestOptionalDeps 单独钉住。
        with redirect_stdout(out), unittest.mock.patch.object(install, "_offer_optional_deps"):
            code = install.main(list(args) + ["--target", self.target, "--yes"])
        return code, out.getvalue()

    def path(self, *parts):
        return os.path.join(self.target, *parts)

    def read_bytes(self, path):
        with open(path, "rb") as handle:
            return handle.read()

    def read_text(self, rel):
        with open(self.path(*rel.split("/")), encoding="utf-8") as handle:
            return handle.read()

    def test_english_install_uses_english_paths_and_lints_clean(self):
        code, _out = self.main("init", "--language", "en")
        self.assertEqual(code, 0)
        self.assertTrue(os.path.isfile(self.path("docs", "index.md")))
        self.assertFalse(os.path.exists(self.path("docs", "开发文档")))
        config = json.loads(self.read_text("tools/doc_kit/config.json"))
        manifest = json.loads(self.read_text("tools/doc_kit/kit_manifest.json"))
        self.assertEqual((config["language"], manifest["language"]), ("en", "en"))
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.assertNotRegex(self.read_text(name), r"[\u4e00-\u9fff]", name)
        import doc_lint
        result = doc_lint.lint_project(self.target)
        self.assertEqual((result["errors"], result["warnings"]), (0, 0))

    def test_zh_to_en_upgrade_keeps_project_documents(self):
        self.assertEqual(self.main("init")[0], 0)
        project_doc = self.path("docs", "开发文档", "概要设计.md")
        with open(project_doc, "a", encoding="utf-8") as fh:
            fh.write("\n项目自己补充的内容。\n")
        before = self.read_bytes(project_doc)
        agents_before = self.read_text("AGENTS.md")
        conventions_before = install.split_block(
            agents_before, install.CONV_BEGIN, install.CONV_END)[1]
        code, _out = self.main("upgrade", "--language", "en")
        self.assertEqual(code, 0)
        self.assertEqual(self.read_bytes(project_doc), before)         # 项目文档零改动
        conventions_after = install.split_block(
            self.read_text("AGENTS.md"), install.CONV_BEGIN, install.CONV_END)[1]
        self.assertEqual(conventions_after, conventions_before)        # 约定区正文零改动
        core = self.read_text("AGENTS.md").split(install.CONV_BEGIN)[0]
        self.assertIn("Rule 1: Think Before Coding", core)            # 核心块已换英文
        self.assertNotIn("规则 1", core)
        config = json.loads(self.read_text("tools/doc_kit/config.json"))
        self.assertEqual(config["language"], "en")
        self.assertEqual(config["docs_root"], "docs/开发文档")           # 文档根不被语言切换改写

    def test_invalid_language_exits_2(self):
        with self.assertRaises(SystemExit) as cm:
            install.main(["init", "--language", "fr", "--target", self.target])
        self.assertEqual(cm.exception.code, 2)
