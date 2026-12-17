import json
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402
import tempfile  # noqa: E402
import doc_common  # noqa: E402
import tempfile  # noqa: E402
import doc_common  # noqa: E402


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


class TestKitpathGit(unittest.TestCase):
    def test_overrides_local_signing_and_hooks(self):
        """开发者全局 / 仓库本地配置（签名、钩子）不能漏进测试。"""
        root = kitpath.make_project({"x.md": "x\n"}, git=True)
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "-C", root, "config", "commit.gpgsign", "true"], check=True)
        subprocess.run(["git", "-C", root, "config", "gpg.program", "false"], check=True)
        hooks = os.path.join(root, "hooks")
        os.makedirs(hooks)
        hook = os.path.join(hooks, "pre-commit")
        with open(hook, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("#!/bin/sh\nexit 1\n")
        os.chmod(hook, 0o755)
        subprocess.run(["git", "-C", root, "config", "core.hooksPath", hooks], check=True)
        code, out = kitpath.git("add", "-A", cwd=root)
        self.assertEqual(code, 0, out)
        code, out = kitpath.git("commit", "-qm", "x", cwd=root)
        self.assertEqual(code, 0, out)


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

    def test_non_object_limits_raises_config_error(self):
        kitpath.write_config(self.root, {"limits": "200"})
        with self.assertRaises(doc_common.ConfigError) as raised:
            doc_common.load_config(self.root)
        self.assertIn("limits", str(raised.exception))

    def test_non_integer_limit_raises_config_error(self):
        kitpath.write_config(self.root, {"limits": {"index_line_chars": "200"}})
        with self.assertRaises(doc_common.ConfigError) as raised:
            doc_common.load_config(self.root)
        self.assertIn("index_line_chars", str(raised.exception))

    def test_wrongly_typed_config_values_raise_config_error(self):
        cases = [
            ({"exclude": "旧文档/**"}, "exclude"),          # 写成字符串会被逐字符拆开
            ({"docs_root": 123}, "docs_root"),
            ({"memory_keywords": 123}, "memory_keywords"),
            ({"exclude": ["旧文档/**", 1]}, "exclude"),     # 列表里混了非字符串
        ]
        for config, key in cases:
            with self.subTest(key):
                kitpath.write_config(self.root, config)
                with self.assertRaises(doc_common.ConfigError) as raised:
                    doc_common.load_config(self.root)
                message = str(raised.exception)
                self.assertIn("配置文件", message)
                self.assertIn(key, message)

    def test_bad_flow_types_raise_config_error(self):
        cases = [
            ({"flow": "x"}, "flow"),
            ({"flow": {"modules": "x"}}, "modules"),
            ({"flow": {"test_paths": "tests"}}, "test_paths"),
            ({"flow": {"modules": [{"paths": "src/**"}]}}, "paths"),
            ({"flow": {"modules": [{"paths": [1]}]}}, "paths"),
            ({"flow": {"modules": [1]}}, "modules"),
            ({"flow": {"trace_level": "loud"}}, "trace_level"),
            ({"flow": {"require_report": "yes"}}, "require_report"),
            ({"flow": {"strict": 1}}, "strict"),
            ({"flow": {"escalate_files": 0}}, "escalate_files"),
            ({"flow": {"escalate_files": "6"}}, "escalate_files"),
            ({"flow": {"escalate_files": True}}, "escalate_files"),
        ]
        for config, key in cases:
            with self.subTest(key):
                kitpath.write_config(self.root, config)
                with self.assertRaises(doc_common.ConfigError) as raised:
                    doc_common.load_config(self.root)
                self.assertIn(key, str(raised.exception))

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


class TestNoBytecodeWrites(unittest.TestCase):
    """安装后以脚本方式运行不得写 __pycache__：用子进程跑真实脚本观察目录。"""

    def snapshot(self, root):
        """递归列出 root 下的全部目录与文件（相对路径、已排序）。"""
        entries = []
        for dirpath, dirnames, filenames in os.walk(root):
            for name in dirnames + filenames:
                entries.append(os.path.relpath(os.path.join(dirpath, name), root))
        return sorted(entries)

    def test_scripts_do_not_create_pycache(self):
        root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, root, True)
        tool_dir = os.path.join(root, "tools", "doc_kit")
        os.makedirs(tool_dir)
        for name in ("doc_common.py", "doc_lint.py", "doc_symbols.py", "doc_hooks.py"):
            shutil.copyfile(os.path.join(kitpath.KIT_ROOT, "tools", "doc_kit", name),
                            os.path.join(tool_dir, name))
        # doc_hooks 的 selftest 要按 config.json 找项目根；给一个最小配置。
        with open(os.path.join(tool_dir, "config.json"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write('{\n  "version": 1\n}\n')
        os.makedirs(os.path.join(root, "docs", "开发文档"))
        with open(os.path.join(root, "docs", "开发文档", "index.md"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write("# 入口\n")
        before = self.snapshot(root)
        # 三个脚本各跑一次：doc_lint 会因骨架文档缺失退出 1，doc_symbols 默认
        # 规则表不存在退出 0，doc_hooks selftest 恒为 0；退出码本身不是本用例
        # 的断言目标，重点是运行后项目里不新增任何文件（尤其 __pycache__）。
        # 子进程会继承测试进程的环境；外部若带 PYTHONDONTWRITEBYTECODE=1
        # （计划里的全量命令就是这样），Python 本来就不写 .pyc，本用例的
        # 「不新增文件」断言会失去负向控制力，所以复制一份 env 并清掉它。
        child_env = dict(os.environ)
        child_env.pop("PYTHONDONTWRITEBYTECODE", None)
        for script, args in (("doc_lint.py", ["--root", root]),
                             ("doc_symbols.py", ["--root", root]),
                             ("doc_hooks.py", ["selftest"])):
            proc = subprocess.run(
                [sys.executable, os.path.join(tool_dir, script)] + args,
                cwd=root, env=child_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace")
            self.assertIn(proc.returncode, (0, 1), proc.stderr)
            self.assertEqual(self.snapshot(root), before, "%s 运行后新增了文件" % script)
        self.assertFalse(os.path.exists(os.path.join(tool_dir, "__pycache__")))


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


# 中文剖面的冻结值：迁移前的常量与文案逐字复制，任何一项改动都必须先改本表。
ZH_EXPECTED = {
    "docs_root": "docs/开发文档",
    "template_prefix": "_模板",
    "memory_experience": "记忆/经验记忆.md",
    "memory_progress": "记忆/进度记忆.md",
    "memory_scratch": "记忆/草稿本.md",
    "index_title": "目录索引", "routing_title": "主题路由表",
    "decision_title": "决策项汇总", "completed_title": "已执行",
    "experience_chapters": ("使用说明", "目录索引", "主题路由表", "用户设定"),
    "progress_chapters": ("正在执行", "计划执行", "已执行"),
}
# 中文骨架与默认值的冻结副本：逐字写死，不再从被测试的常量自引用，
# 否则同时改常量和剖面时用例仍会通过，钉不住真实漂移。
ZH_SKELETON = (
    "index.md", "概要设计.md", "需求分析/index.md", "需求分析/_模板_需求卡.md",
    "记忆/经验记忆.md", "记忆/进度记忆.md",
    "记忆/草稿本.md", "详细设计/_模板_模块README.md", "详细设计/测试设计/README.md",
    "详细设计/测试设计/用例/_模板_模块用例.md",
    "代码检查/index.md", "代码检查/src/_模板_代码检查.md", "任务列表/index.md",
    "任务列表/tasks/.gitkeep", "任务列表/res/.gitkeep", "错误修正/index.md",
    "错误修正/list/.gitkeep", "错误修正/res/.gitkeep", "规范/文档审核.md",
    "规范/代码规范.md", "测试记录/README.md", "测试记录/测试日志.md",
    "测试记录/用例执行记录.md", "测试记录/缺陷与异常.md", "测试记录/测试报告.md",
    "测试记录/证据/.gitkeep", "资料/.gitkeep",
)
ZH_EXCLUDES = ("**/res/**", "**/证据/**", "资料/**", "**/草稿本.md")
ZH_PRE_COMPACT = (
    "[doc-kit] 写压缩摘要时逐项保留：当前任务的编号与名称；三个记忆文件的路径（见下一行）；"
    "已完成与未完成的步骤；待用户决策的问题（保留用户原话）；已跑过的验证命令与结果；"
    "用户在本会话里给出的设定与纠正。压缩后恢复工作时先读进度记忆的「正在执行」。")

# 英文骨架的 27 条路径：设计附录 B 的逐字映射，顺序与中文骨架一一对应。
EN_SKELETON = (
    "index.md", "overview-design.md", "requirements/index.md",
    "requirements/_template_requirement.md", "memory/experience.md", "memory/progress.md",
    "memory/scratchpad.md", "detailed-design/_template_module-README.md",
    "detailed-design/test-design/README.md",
    "detailed-design/test-design/cases/_template_module-cases.md",
    "code-review/index.md",
    "code-review/src/_template_code-review.md", "tasks/index.md", "tasks/list/.gitkeep",
    "tasks/res/.gitkeep", "bug-fixes/index.md", "bug-fixes/list/.gitkeep",
    "bug-fixes/res/.gitkeep", "standards/doc-review.md", "standards/coding-standards.md",
    "test-records/README.md", "test-records/test-log.md", "test-records/case-execution.md",
    "test-records/defects.md", "test-records/report.md", "test-records/evidence/.gitkeep",
    "references/.gitkeep",
)


class TestLanguageProfile(unittest.TestCase):
    def test_zh_values_are_pinned(self):
        zh = doc_common.profile("zh")
        for key, value in ZH_EXPECTED.items():
            self.assertEqual(zh[key], value, key)
        self.assertEqual(zh["skeleton_files"], ZH_SKELETON)
        self.assertEqual(zh["builtin_excludes"], ZH_EXCLUDES)
        self.assertEqual(zh["d01_globs"], ("概要设计.md", "详细设计/**", "规范/*.md",
                                           "代码检查/src/**", "任务列表/tasks/**", "错误修正/list/**"))
        self.assertEqual(zh["check_doc_glob"], "代码检查/src/**")
        self.assertEqual(zh["memory_entry_re"].pattern, r"^- (\d{4}-\d{2}-\d{2})：")
        self.assertEqual([r.pattern for r in zh["progress_entry_res"]],
                         [r"^-\s*(\d+)\s*（(\d{4}-\d{2}-\d{2})）",
                          r"^-\s*(\d+)\s*\((\d{4}-\d{2}-\d{2})\)",
                          r"^-\s*(\d+)：(\d{4}-\d{2}-\d{2})"])
        # 结构之外的默认值也必须与迁移前的常量逐字一致。
        self.assertEqual(zh["required_skeleton"],
                         ("index.md", "记忆/经验记忆.md", "记忆/进度记忆.md"))
        self.assertEqual(zh["memory_keywords"],
                         ("判据", "反例", "再评估", "触发条件", "适用条件", "前提", "否则", "依据"))
        self.assertEqual(zh["temp_keywords"], ("临时任务", "不记进度"))
        self.assertEqual(zh["context_keywords"],
                         ("上下文不足", "上下文不够", "上下文快满", "上下文要溢出"))
        self.assertEqual(zh["pre_compact_text"], ZH_PRE_COMPACT)

    def test_en_paths_and_chapters_are_pinned(self):
        en = doc_common.profile("en")
        self.assertEqual(en["docs_root"], "docs")
        self.assertEqual(en["skeleton_files"], EN_SKELETON)
        self.assertEqual(en["template_prefix"], "_template")
        self.assertEqual(en["experience_chapters"],
                         ("How to use", "Contents", "Topic routing", "User settings"))
        self.assertEqual(en["progress_chapters"], ("In progress", "Planned", "Completed"))
        self.assertEqual((en["index_title"], en["routing_title"], en["decision_title"],
                          en["completed_title"]),
                         ("Contents", "Topic routing", "Decision log", "Completed"))
        self.assertEqual((en["memory_experience"], en["memory_progress"], en["memory_scratch"]),
                         ("memory/experience.md", "memory/progress.md", "memory/scratchpad.md"))
        self.assertIn("references/**", en["builtin_excludes"])
        self.assertIn("**/scratchpad.md", en["builtin_excludes"])
        self.assertEqual(en["builtin_excludes"],
                         ("**/res/**", "**/evidence/**", "references/**", "**/scratchpad.md"))
        self.assertEqual(en["d01_globs"], ("overview-design.md", "detailed-design/**",
                                           "standards/*.md", "code-review/src/**",
                                           "tasks/list/**", "bug-fixes/list/**"))
        self.assertEqual(en["check_doc_glob"], "code-review/src/**")
        self.assertEqual(en["required_skeleton"],
                         ("index.md", "memory/experience.md", "memory/progress.md"))
        self.assertEqual(en["memory_entry_re"].pattern, r"^- (\d{4}-\d{2}-\d{2}):")
        self.assertEqual([r.pattern for r in en["progress_entry_res"]],
                         [r"^-\s*(\d+)\s*\((\d{4}-\d{2}-\d{2})\)"])

    def test_en_default_keywords_are_frozen(self):
        en = doc_common.profile("en")
        self.assertEqual(en["memory_keywords"],
                         ("criteria", "counterexample", "re-evaluate", "reassess"))
        self.assertEqual(en["temp_keywords"],
                         ("temporary task", "one-off task", "quick task"))
        self.assertEqual(en["context_keywords"],
                         ("context is running out", "context low", "compact soon"))
        self.assertEqual(en["pre_compact_text"],
                         "Heads-up: the context is about to be compacted. "
                         "Write the current progress back to the progress memory first.")

    def test_profiles_have_same_keys_and_reject_unknown_language(self):
        keys = set(doc_common.profile("zh"))
        self.assertEqual(set(doc_common.profile("en")), keys)
        with self.assertRaises(ValueError):
            doc_common.profile("fr")

    def test_language_constants_are_pinned(self):
        self.assertEqual(doc_common.LANGUAGES, ("zh", "en"))
        self.assertEqual(doc_common.DEFAULT_LANGUAGE, "zh")

    def test_profile_returns_shallow_copy(self):
        first = doc_common.profile("zh")
        first["docs_root"] = "changed"
        self.assertEqual(doc_common.profile("zh")["docs_root"], "docs/开发文档")

    def test_profile_nested_mapping_is_read_only(self):
        """profile() 只做浅拷贝，嵌套的表头映射必须不可变，避免污染全局剖面。"""
        prof = doc_common.profile("zh")
        with self.assertRaises(TypeError):
            prof["task_registry_headers"]["number"] = "changed"
        self.assertEqual(prof["task_registry_headers"]["number"], "编号")

    def test_profiles_have_tier_and_bugfix_keys(self):
        zh, en = doc_common.profile("zh"), doc_common.profile("en")
        self.assertEqual(zh["task_registry_headers"]["tier"], "档位")
        self.assertEqual(en["task_registry_headers"]["tier"], "Tier")
        self.assertEqual(zh["bugfix_index"], "错误修正/index.md")
        self.assertEqual(en["bugfix_index"], "bug-fixes/index.md")
        self.assertIn("问题描述", zh["bugfix_headings"])
        self.assertIn("Description", en["bugfix_headings"])
        self.assertEqual(doc_common.default_config()["flow"]["escalate_files"], 6)

    def test_profiles_have_check_index(self):
        self.assertEqual(doc_common.profile("zh")["check_index"], "代码检查/index.md")
        self.assertEqual(doc_common.profile("en")["check_index"], "code-review/index.md")
        self.assertEqual(set(doc_common.profile("zh")), set(doc_common.profile("en")))
        self.assertEqual(tuple(doc_common.profile("zh")["task_legacy_views"]),
                         ("按实施顺序", "按模块", "按阶段"))
        self.assertEqual(tuple(doc_common.profile("en")["task_legacy_views"]),
                         ("By implementation order", "By module", "By phase"))

    def test_common_messages_have_english(self):
        import messages
        text = messages.t("common.config.bad_json", "en", path="p", error="e")
        self.assertNotRegex(text, r"[一-鿿]")
        self.assertIn("p", text)


class TestKitpathLanguageFixtures(unittest.TestCase):
    """测试夹具按 config 的 docs_root / language 建骨架，而不是固定中文。"""

    def test_make_project_uses_config_docs_root_and_language(self):
        # 只给 language，不给 docs_root：文档根也要按剖面回落到英文的 docs。
        root = kitpath.make_project({"index.md": "# Documentation\n"},
                                    {"language": "en"})
        self.addCleanup(shutil.rmtree, root, True)
        self.assertTrue(os.path.isfile(os.path.join(root, "docs", "index.md")))
        # 英文骨架的 .gitkeep 占位目录建在 docs/ 下，而不是 docs/开发文档/。
        for rel in ("tasks/list", "tasks/res", "bug-fixes/list",
                    "test-records/evidence", "references"):
            self.assertTrue(os.path.isdir(os.path.join(root, "docs", *rel.split("/"))), rel)
        self.assertFalse(os.path.exists(os.path.join(root, "docs", "开发文档")))


class TestLanguageConfig(unittest.TestCase):
    """语言相关配置：排除项、模板前缀、默认配置底稿与非法语言校验。"""

    def test_config_language_switches_excludes_and_prefix(self):
        # 只给 language 的最小配置也必须能选出英文剖面：排除项与模板前缀随语言切换。
        cfg = {"language": "en"}
        self.assertTrue(doc_common.is_excluded("references/a.md", cfg))
        self.assertTrue(doc_common.is_excluded("memory/scratchpad.md", cfg))
        self.assertTrue(doc_common.is_excluded("detailed-design/_template_x.md", cfg))
        self.assertFalse(doc_common.is_excluded("memory/progress.md", cfg))

    def test_unknown_language_in_config_is_rejected(self):
        root = kitpath.make_project({"index.md": "# 入口\n"},
                                    {"language": "fr", "docs_root": "docs/开发文档"})
        self.addCleanup(shutil.rmtree, root, True)
        with self.assertRaises(doc_common.ConfigError):
            doc_common.load_config(root)

    def test_load_config_uses_language_default_base(self):
        root = kitpath.make_project({"index.md": "# x\n"},
                                    {"language": "en", "docs_root": "docs"})
        self.addCleanup(shutil.rmtree, root, True)
        cfg = doc_common.load_config(root)
        self.assertEqual(cfg["memory_keywords"],
                         list(doc_common.profile("en")["memory_keywords"]))
        self.assertEqual(cfg["guard"]["temp_keywords"],
                         list(doc_common.profile("en")["temp_keywords"]))
