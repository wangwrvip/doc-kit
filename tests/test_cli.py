"""`doc-kit` 控制台入口（子命令归一）与打包元数据的测试。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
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
        version = open(os.path.join(KIT, "VERSION"), encoding="utf-8").read().strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        # setup.py 从 VERSION 读取版本号，pyproject 里不重复写
        setup_text = open(os.path.join(KIT, "setup.py"), encoding="utf-8").read()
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
        for rel in ("kit/skills/zh/doc-sync/SKILL.md", "kit/docs/zh/index.md",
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
    """交互问答与冲突预览的小工具。"""

    def test_ask_uses_default_on_empty_and_eof(self):
        with unittest.mock.patch("builtins.input", return_value=""):
            self.assertTrue(install._ask("继续？", True))
            self.assertFalse(install._ask("继续？", False))
        with unittest.mock.patch("builtins.input", side_effect=EOFError):
            self.assertTrue(install._ask("继续？", True))

    def test_ask_parses_yes_and_no(self):
        for answer in ("y", "yes", "是", "Y"):
            with unittest.mock.patch("builtins.input", return_value=answer):
                self.assertTrue(install._ask("继续？", False), answer)
        for answer in ("n", "no", "否"):
            with unittest.mock.patch("builtins.input", return_value=answer):
                self.assertFalse(install._ask("继续？", True), answer)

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
