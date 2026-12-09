"""`doc-kit` 控制台入口（子命令归一）与打包元数据的测试。"""

import os
import sys
import tempfile
import unittest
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
        for rel in ("install.py", "VERSION", "kit", "tools/doc_kit", ".claude/skills"):
            self.assertTrue(os.path.exists(os.path.join(KIT, *rel.split("/"))), rel)

    def test_every_skill_source_is_staged(self):
        for name in install.SKILLS:
            path = os.path.join(KIT, ".claude", "skills", name, "SKILL.md")
            self.assertTrue(os.path.isfile(path), name)


if __name__ == "__main__":
    unittest.main()
