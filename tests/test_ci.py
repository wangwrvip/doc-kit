"""CI 与发布工作流的文本断言。

项目不引入 YAML 解析依赖，工作流只用文本匹配钉住设计 §5 的硬要求：
测试矩阵的六种平台 / Python 组合、两条检查命令、tag 触发的发布与版本校验，
以及 README 的徽章与 Windows 已知限制。真正的执行结果以 GitHub Actions 为准。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

KIT = kitpath.KIT_ROOT
TEST_WORKFLOW = os.path.join(KIT, ".github", "workflows", "test.yml")
RELEASE_WORKFLOW = os.path.join(KIT, ".github", "workflows", "release.yml")
README = os.path.join(KIT, "README.md")
REPO = "wangwrvip/doc-kit"


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def workflow_jobs(text):
    """把 `` jobs: `` 之后的文本原样交出；工作流很小，不需要 YAML 解析。"""
    marker = "\njobs:"
    assert marker in text, "工作流里没有 jobs:"
    return text.split(marker, 1)[1]


class TestTestWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = read(TEST_WORKFLOW)
        self.jobs = workflow_jobs(self.text)

    def test_triggers_on_push_and_pull_request(self):
        self.assertRegex(self.text, r"(?m)^on:")
        self.assertIn("push:", self.text)
        self.assertIn("pull_request:", self.text)

    def test_matrix_covers_three_platforms_and_two_pythons(self):
        pairs = [
            ("ubuntu-22.04", "3.8"), ("ubuntu-latest", "3.12"),
            ("windows-2022", "3.8"), ("windows-latest", "3.12"),
            ("macos-15-intel", "3.8"), ("macos-latest", "3.12"),
        ]
        blocks = re.split(r"(?m)^\s*-\s*\{?", self.jobs)
        for os_name, version in pairs:
            with self.subTest(os=os_name, python=version):
                self.assertTrue(
                    any(os_name in block and re.search(r'["\']?%s["\']?' % re.escape(version),
                                                       block)
                        for block in blocks),
                    "矩阵缺少 %s / %s" % (os_name, version))

    def test_runs_tests_and_doc_lint(self):
        self.assertIn("python -m unittest discover -s tests", self.jobs)
        self.assertIn("python tools/doc_kit/doc_lint.py", self.jobs)

    def test_uses_checkout_and_setup_python(self):
        self.assertIn("actions/checkout@", self.jobs)
        self.assertIn("actions/setup-python@", self.jobs)


class TestReleaseWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = read(RELEASE_WORKFLOW)
        self.jobs = workflow_jobs(self.text)

    def test_only_runs_for_v_tags(self):
        self.assertIn("tags:", self.text)
        self.assertRegex(self.text, r"tags:\s*\n\s*-\s*['\"]?v\*")

    def test_checks_version_matches_the_tag(self):
        self.assertIn("VERSION", self.jobs)
        self.assertIn("GITHUB_REF_NAME", self.jobs)
        self.assertRegex(self.jobs, r"GITHUB_REF_NAME#v")

    def test_builds_sdist_and_wheel(self):
        self.assertIn("python -m build", self.jobs)
        self.assertIn("dist/", self.jobs)

    def test_creates_a_github_release_with_artifacts(self):
        self.assertIn("gh release create", self.jobs)
        self.assertIn("dist/*", self.jobs)


class TestReadmeEntryPoints(unittest.TestCase):
    def setUp(self):
        self.text = read(README)

    def test_has_the_four_badges(self):
        for needle in ("actions/workflows/test.yml/badge.svg",
                       "img.shields.io/github/v/release/", "License-MIT",
                       "python-3.8"):
            with self.subTest(needle):
                self.assertIn(needle, self.text)
                self.assertIn(REPO, self.text)

    def test_lists_windows_known_skips(self):
        section = self.text.split("## 已知限制", 1)[1]
        for needle in ("符号链接", "umask", "POSIX shell", "Git Bash"):
            with self.subTest(needle):
                self.assertIn(needle, section)

    def test_states_bilingual_support(self):
        self.assertNotIn("只做中文", self.text)
        self.assertIn("中英", self.text)
