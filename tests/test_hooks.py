import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock

import doc_common  # noqa: E402
import doc_hooks  # noqa: E402
import doc_lint  # noqa: E402

PROGRESS = ("# 进度记忆\n\n## 正在执行\n\n- 当前任务：示例任务（任务 3）\n- 关注文件：a.cpp\n\n"
            "## 计划执行\n\n（无）\n\n## 已执行\n\n")
HEADER = "[doc-kit] 恢复工作时先读进度记忆的「正在执行」：docs/开发文档/记忆/进度记忆.md"
POINTER = ("[doc-kit] 用户设定：docs/开发文档/记忆/经验记忆.md「用户设定」；"
           "当前任务：见进度记忆")


def norm(path):
    """比较路径之前先归一化（含符号链接真实路径）。"""
    return os.path.normcase(os.path.normpath(os.path.realpath(path)))


def payload_for(root, **extra):
    """一个典型的事件输入：cwd 在项目根，会话号 s1。"""
    data = {"cwd": root, "session_id": "s1"}
    data.update(extra)
    return data


def state(sid, **fields):
    """一份完整的轮次状态。"""
    data = {"version": 1, "session_id": sid, "project_root": "/p", "turn_start": 1.0, "snapshot": [],
            "blocks": 0, "temp_mode": False, "temp_released_at": None}
    data.update(fields)
    return data


class HookCase(unittest.TestCase):
    """钩子测试的公共准备：状态目录指到临时目录，环境变量清到已知状态。"""

    def setUp(self):
        self.state_dir = tempfile.mkdtemp(prefix="dockit-state-")
        self.addCleanup(shutil.rmtree, self.state_dir, True)
        patcher = unittest.mock.patch.dict(os.environ, {"DOC_KIT_STATE_DIR": self.state_dir,
                                                        "CLAUDE_PROJECT_DIR": ""})
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("DOC_KIT_HOOKS", None)
        os.environ.pop("DOC_KIT_DEBUG", None)

    def not_installed(self):
        """返回一个上下文：把脚本位置指到空处。

        测试里脚本在套件目录下，项目根解析的第 3 步（脚本所在目录的上两级）会落到套件根。
        这个上下文配合「cwd 与环境变量都不指向任何项目」，用来模拟哪里都没装。
        """
        return unittest.mock.patch.object(
            doc_hooks, "__file__", os.path.join(self.state_dir, "nowhere", "tools", "doc_kit", "doc_hooks.py"))

    def project(self, files=None, config=None, git=False):
        """搭一个装了套件的临时项目（有 config.json，默认还有一份进度记忆），返回项目根。"""
        root = kitpath.make_project(files if files is not None else {"记忆/进度记忆.md": PROGRESS},
                                    {} if config is None else config, git=git)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def run_main(self, args, stdin=""):
        """跑命令行入口，返回 (退出码, 标准输出, 标准错误)。"""
        out, err = io.StringIO(), io.StringIO()
        # contextlib 没有 redirect_stdin（标准库只有 stdout / stderr 两个），
        # 用 patch.object 达到同样的「把标准输入换成给定文本」的效果。
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                unittest.mock.patch.object(sys, "stdin", io.StringIO(stdin)):
            code = doc_hooks.main(args)
        return code, out.getvalue(), err.getvalue()

    def at(self, now, name, payload):
        """把时钟拨到 now，跑一次子命令。"""
        with unittest.mock.patch.object(doc_hooks, "_now", return_value=now):
            return doc_hooks.handle(name, payload)


class TestFailOpen(HookCase):
    """V4：钩子契约——读不到输入、输入不是 JSON、内部异常，一律放行。"""

    def test_bad_stdin_releases(self):
        for name in ("session-start", "prompt-submit", "post-tool", "pre-compact", "stop"):
            for stdin in ("", "不是 JSON", "[1, 2]", '{"x":'):
                with self.subTest(name=name, stdin=stdin):
                    self.assertEqual(self.run_main([name], stdin), (0, "", ""))

    def test_internal_exception_releases(self):
        boom = unittest.mock.patch.object(doc_hooks, "handle", side_effect=RuntimeError("boom"))
        with boom:
            self.assertEqual(self.run_main(["stop"], "{}"), (0, "", ""))
        with boom, unittest.mock.patch.dict(os.environ, {"DOC_KIT_DEBUG": "1"}):
            code, out, err = self.run_main(["stop"], "{}")
            self.assertEqual((code, "RuntimeError" in err), (0, True))

    def test_unknown_subcommand_is_usage_error(self):
        self.assertEqual(self.run_main(["nope"], "{}")[0], 2)

    def test_broken_config_releases(self):
        root = self.project()
        with open(os.path.join(root, "tools", "doc_kit", "config.json"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        payloads = [("session-start", payload_for(root)),
                    ("prompt-submit", payload_for(root, prompt="x")),
                    ("post-tool", payload_for(root, tool_input={"file_path": root + "/x.md"})),
                    ("pre-compact", payload_for(root)),
                    ("stop", payload_for(root))]
        for name, payload in payloads:
            with self.subTest(name):
                self.assertEqual(self.run_main([name], json.dumps(payload)), (0, "", ""))


class TestRealStdinProcess(unittest.TestCase):
    """V4 的真实管道分支：`run_main` 用 StringIO 只走 in-process，覆盖不到
    `_read_stdin_payload` 读 `sys.stdin.buffer` 的 bytes 解码路径。"""

    SCRIPT = os.path.join(kitpath.KIT_ROOT, "tools", "doc_kit", "doc_hooks.py")

    def run_hook(self, stdin):
        """用子进程跑一次 `stop`，返回 (退出码, 标准输出, 标准错误)。

        参数：stdin —— 直接写进子进程标准输入的 bytes
        返回：tuple，`(退出码, 标准输出文本, 标准错误文本)`
        """
        state_dir = tempfile.mkdtemp(prefix="dockit-stdin-")
        self.addCleanup(shutil.rmtree, state_dir, True)
        env = dict(os.environ)
        env.pop("DOC_KIT_HOOKS", None)
        env.pop("DOC_KIT_DEBUG", None)
        env["DOC_KIT_STATE_DIR"] = state_dir
        proc = subprocess.run([sys.executable, self.SCRIPT, "stop"], input=stdin,
                              capture_output=True, env=env)
        return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
                proc.stderr.decode("utf-8", "replace"))

    def test_valid_json_releases(self):
        payload = json.dumps(payload_for(kitpath.KIT_ROOT)).encode("utf-8")
        self.assertEqual(self.run_hook(payload), (0, "", ""))

    def test_chinese_json_releases(self):
        payload = json.dumps(payload_for(kitpath.KIT_ROOT, hook_event_name="会话开始"),
                             ensure_ascii=False).encode("utf-8")
        self.assertEqual(self.run_hook(payload), (0, "", ""))

    def test_invalid_utf8_and_empty_input_release(self):
        for stdin in (b"\xff\xfe{\x00", b""):
            with self.subTest(stdin=stdin):
                code, out, err = self.run_hook(stdin)
                self.assertEqual((code, out), (0, ""))
                self.assertNotIn("Traceback", err)


class TestProjectRoot(HookCase):
    def setUp(self):
        super().setUp()
        self.base = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = os.path.join(self.base, "proj")
        kitpath.write_config(self.root, {})
        self.env = {"CLAUDE_PROJECT_DIR": self.root}
        # 除了专门测第 3 步回落的那个用例，都把脚本位置指到空处
        self.real_file = doc_hooks.__file__
        doc_hooks.__file__ = os.path.join(self.base, "nowhere", "tools", "doc_kit", "doc_hooks.py")
        self.addCleanup(setattr, doc_hooks, "__file__", self.real_file)

    def test_walks_up_from_the_start(self):
        deep = os.path.join(self.root, "platform", "gcc")
        os.makedirs(deep)
        self.assertEqual(norm(doc_hooks.find_project_root(deep, self.env)), norm(self.root))

    def test_falls_back_to_claude_project_dir(self):
        other = os.path.join(self.base, "elsewhere")
        os.makedirs(other)
        self.assertEqual(norm(doc_hooks.find_project_root(other, self.env)), norm(self.root))

    def test_missing_start_still_falls_back(self):
        gone = os.path.join(self.root, "deleted", "dir")
        self.assertEqual(norm(doc_hooks.find_project_root(gone, self.env)), norm(self.root))

    def test_none_when_nowhere_installed(self):
        other = os.path.join(self.base, "elsewhere")
        os.makedirs(other)
        self.assertIsNone(doc_hooks.find_project_root(other, {"CLAUDE_PROJECT_DIR": other}))

    def test_falls_back_to_the_script_location(self):
        # 套件自己就是第一个被安装的项目：脚本所在目录的上两级是套件根，那里有 config.json
        doc_hooks.__file__ = self.real_file
        self.assertEqual(norm(doc_hooks.find_project_root(self.base, {})), norm(kitpath.KIT_ROOT))

    def test_windows_style_start(self):
        # 只靠第 1 步（从起点向上找）：清空 CLAUDE_PROJECT_DIR，脚本位置也已
        # 指到空处（见 setUp），否则回退分支会让这条用例「碰巧」通过。
        deep = os.path.join(self.root, "platform").replace(os.sep, "\\")
        self.assertEqual(norm(doc_hooks.find_project_root(deep, {})), norm(self.root))


class TestState(HookCase):
    def test_save_load_close(self):
        doc_hooks.save_state(state("s1", project_root="/x"))
        self.assertEqual(doc_hooks.load_state("s1")["project_root"], "/x")
        doc_hooks.close_turn("s1")
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_session_id_cannot_escape_the_state_dir(self):
        for bad in ("../../evil", "a/b", "..\\..\\x", "中文 会话"):
            with self.subTest(bad=bad):
                path = doc_hooks.state_path(bad)
                self.assertEqual(norm(os.path.dirname(path)), norm(self.state_dir))
                self.assertNotIn(os.sep, os.path.basename(path))
                doc_hooks.save_state(state(bad))
        self.assertEqual(len(os.listdir(self.state_dir)), 4)

    def test_missing_session_id_means_no_state(self):
        self.assertIsNone(doc_hooks.state_path(""))
        self.assertIsNone(doc_hooks.load_state(""))
        doc_hooks.save_state(state(""))
        self.assertEqual(os.listdir(self.state_dir), [])

    def test_corrupt_state_file_means_no_turn(self):
        with open(doc_hooks.state_path("s1"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_cleanup_removes_only_old_states(self):
        doc_hooks.save_state(state("old"))
        doc_hooks.save_state(state("new"))
        stale = time.time() - 2 * 86400
        os.utime(doc_hooks.state_path("old"), (stale, stale))
        self.assertEqual(doc_hooks.cleanup_old_states(now=time.time()), 1)
        self.assertIsNone(doc_hooks.load_state("old"))
        self.assertIsNotNone(doc_hooks.load_state("new"))

    def test_every_run_cleans_up(self):
        doc_hooks.save_state(state("old"))
        stale = time.time() - 2 * 86400
        os.utime(doc_hooks.state_path("old"), (stale, stale))
        doc_hooks.handle("selftest", {})
        self.assertIsNone(doc_hooks.load_state("old"))

    def test_save_creates_a_missing_state_directory(self):
        # 状态目录（含多级父目录）不存在时 save_state 要自己建出来，
        # 首次运行不能因为目录缺失丢掉记录。
        nested = os.path.join(self.state_dir, "missing", "state")
        self.assertFalse(os.path.exists(nested))
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_STATE_DIR": nested}):
            doc_hooks.save_state(state("s1", project_root="/x"))
            self.assertEqual(doc_hooks.load_state("s1")["project_root"], "/x")
        self.assertTrue(os.path.isdir(nested))


class TestSelftest(HookCase):
    def selftest(self, root, extra_env=None):
        environ = {"CLAUDE_PROJECT_DIR": root} if root else {}
        environ.update(extra_env or {})
        with unittest.mock.patch.dict(os.environ, environ), \
                unittest.mock.patch.object(doc_hooks, "_cwd", return_value=root or self.state_dir):
            return doc_hooks.handle("selftest", {})

    def test_first_line_format(self):
        root = self.project()
        code, out, err = self.selftest(root)
        self.assertEqual((code, err), (0, ""))
        first = out.splitlines()[0]
        self.assertRegex(first, r"^doc-kit selftest: python=\d+\.\d+\.\d+ exe=.+ root=.+ hooks=(on|off)$")
        self.assertTrue(first.endswith("root=%s hooks=on" % doc_hooks.find_project_root(root)))

    def test_reports_off_when_disabled(self):
        root = self.project()
        code, out, _ = self.selftest(root, {"DOC_KIT_HOOKS": "off"})
        self.assertEqual((code, out.splitlines()[0].endswith("hooks=off")), (0, True))

    def test_config_can_disable_hooks(self):
        root = self.project(config={"hooks": {"enabled": False}})
        code, out, _ = self.selftest(root)
        self.assertEqual((code, out.splitlines()[0].endswith("hooks=off")), (0, True))

    def test_broken_config_falls_back_to_defaults(self):
        root = self.project()
        with open(os.path.join(root, "tools", "doc_kit", "config.json"), "w", encoding="utf-8") as fh:
            fh.write("{oops")
        code, out, err = self.selftest(root)
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.splitlines()[0].endswith("hooks=on"))

    def test_always_exits_zero(self):
        boom = unittest.mock.patch.object(doc_hooks, "load_config", side_effect=RuntimeError("boom"))
        with boom:
            self.assertEqual(self.run_main(["selftest"]), (0, "", ""))


class TestSessionStart(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project()
        self.progress = kitpath.doc_path(self.root, "记忆/进度记忆.md")

    def write_progress(self, text):
        with open(self.progress, "w", encoding="utf-8") as fh:
            fh.write(text)

    def start(self):
        return doc_hooks.handle("session-start", payload_for(self.root))

    def test_injects_the_active_section(self):
        code, out, err = self.start()
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[0], HEADER)
        self.assertEqual(lines[1], POINTER)
        self.assertIn("- 当前任务：示例任务（任务 3）", out)

    def test_pointer_carries_the_task_document_path(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n"
                            "- 当前任务：通用化（任务 6），任务文档："
                            "docs/开发文档/任务列表/tasks/6.v1.0任务.md\n")
        pointer = self.start()[1].splitlines()[1]
        self.assertIn("docs/开发文档/任务列表/tasks/6.v1.0任务.md", pointer)

    def test_pointer_carries_registry_task_id(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n- TASK-001 登录验证码\n")
        pointer = self.start()[1].splitlines()[1]
        self.assertIn("TASK-001", pointer)

    def test_pointer_recognizes_task_id_without_ascii_boundary(self):
        """TASK 编号后面直接跟中文时也要识别；`\\b` 在 CJK 前不成立。"""
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n- TASK-001登录验证码\n")
        pointer = self.start()[1].splitlines()[1]
        self.assertIn("TASK-001", pointer)

    def test_pointer_ignores_task_ids_in_completed_section(self):
        """指针只看「正在执行」；「已执行」里的旧 TASK 不能当成当前任务。"""
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n（无）\n\n## 已执行\n\n"
                            "- 3（2026-12-01）**TASK-006 旧任务**\n")
        pointer = self.start()[1].splitlines()[1]
        self.assertNotIn("TASK-006", pointer)
        self.assertNotIn("tasks/6", pointer)

    def test_at_most_twenty_lines(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n" + "".join("- 第 %d 行\n" % i for i in range(40)))
        lines = self.start()[1].splitlines()
        # 首行 + 指针行 + 最多 20 行正文
        self.assertEqual((len(lines), lines[-1]), (22, "- 第 19 行"))

    def test_long_lines_are_truncated_and_total_is_capped(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n"
                            + "".join("- 第 %d 行 %s\n" % (i, "长" * 300) for i in range(40)))
        out = self.start()[1]
        lines = out.splitlines()
        self.assertEqual(lines[2], ("- 第 0 行 " + "长" * 300)[:200])
        self.assertTrue(all(len(line) <= 200 for line in lines[2:]))
        self.assertLessEqual(len("\n".join(lines[2:])), 1200)                # 含行间换行
        self.assertLessEqual(len(out), 1500)

    def test_empty_section_injects_the_path_only(self):
        self.write_progress("# 进度记忆\n\n## 正在执行\n\n## 计划执行\n\n（无）\n\n## 已执行\n\n")
        self.assertEqual(self.start(), (0, HEADER + "\n" + POINTER + "\n", ""))

    def test_missing_progress_injects_the_path_only(self):
        os.remove(self.progress)
        self.assertEqual(self.start(), (0, HEADER + "\n" + POINTER + "\n", ""))

    def test_not_installed_releases(self):
        with self.not_installed():
            self.assertEqual(doc_hooks.handle("session-start", payload_for(self.state_dir)), (0, "", ""))

    def test_disabled_releases(self):
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.start(), (0, "", ""))


class TestPreCompact(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project()

    def test_outputs_the_configured_text_and_memory_paths(self):
        code, out, err = doc_hooks.handle("pre-compact", payload_for(self.root))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), [
            doc_common.default_config()["pre_compact_text"],
            "记忆文件：docs/开发文档/记忆/草稿本.md、docs/开发文档/记忆/进度记忆.md、docs/开发文档/记忆/经验记忆.md",
        ])

    def test_text_is_configurable(self):
        kitpath.write_config(self.root, {"pre_compact_text": "自定义的压缩前文字"})
        out = doc_hooks.handle("pre-compact", payload_for(self.root))[1]
        self.assertEqual(out.splitlines()[0], "自定义的压缩前文字")

    def test_not_installed_or_disabled_releases(self):
        with self.not_installed():
            self.assertEqual(doc_hooks.handle("pre-compact", payload_for(self.state_dir)), (0, "", ""))
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(doc_hooks.handle("pre-compact", payload_for(self.root)), (0, "", ""))


class TestPromptSubmit(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project()

    def submit(self, prompt, now=None, sid="s1"):
        payload = payload_for(self.root, prompt=prompt, session_id=sid)
        return self.at(now, "prompt-submit", payload) if now is not None else doc_hooks.handle("prompt-submit", payload)

    def release_temp(self, at):
        """模拟临时模式下 Stop 放行时记下的时间（Stop 本身在任务 5 实现）。"""
        st = doc_hooks.load_state("s1")
        st["temp_released_at"] = at
        doc_hooks.save_state(st)

    def test_temp_keyword_sets_temp_mode_and_reminds(self):
        code, out, err = self.submit("临时任务：帮我看看这个报错")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 本轮按临时任务处理：不更新进度记忆")
        self.assertTrue(doc_hooks.load_state("s1")["temp_mode"])

    def test_context_keyword_reminds_with_the_progress_path(self):
        code, out, err = self.submit("上下文不足了，先记一下")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 用户提到上下文不足：先停下其他操作，把当前进度完整写入 "
                              "docs/开发文档/记忆/进度记忆.md 的「正在执行」（当前任务、已完成与未完成步骤、"
                              "待用户决策项、关注文件），写完再结束本轮")
        self.assertFalse(doc_hooks.load_state("s1")["temp_mode"])

    def test_first_prompt_opens_a_turn(self):
        self.assertEqual(self.submit("做一件事", now=1000.0), (0, "", ""))
        st = doc_hooks.load_state("s1")
        self.assertEqual((st["turn_start"], st["blocks"], st["temp_mode"]), (1000.0, 0, False))
        self.assertEqual(norm(st["project_root"]), norm(self.root))

    def test_an_open_turn_is_not_reset(self):
        self.submit("做一件事", now=1000.0)
        self.assertEqual(self.submit("继续", now=2000.0), (0, "", ""))
        self.assertEqual(doc_hooks.load_state("s1")["turn_start"], 1000.0)

    def test_temp_mode_continues_within_the_idle_window(self):
        self.submit("临时任务：改一下", now=1000.0)
        self.release_temp(1010.0)
        self.assertEqual(self.submit("追问一句", now=1810.0), (0, "", ""))     # 距上次放行 800 秒
        st = doc_hooks.load_state("s1")
        self.assertEqual((st["temp_mode"], st["turn_start"]), (True, 1000.0))

    def test_temp_mode_ends_after_the_idle_window(self):
        self.submit("临时任务：改一下", now=1000.0)
        self.release_temp(1010.0)
        self.assertEqual(self.submit("新任务", now=1911.0), (0, "", ""))       # 距上次放行 901 秒
        st = doc_hooks.load_state("s1")
        self.assertEqual((st["temp_mode"], st["turn_start"]), (False, 1911.0))

    def test_without_session_id_only_reminders(self):
        code, out, err = doc_hooks.handle("prompt-submit", {"cwd": self.root, "prompt": "临时任务"})
        self.assertEqual((code, out, err), (0, "[doc-kit] 本轮按临时任务处理：不更新进度记忆", ""))
        self.assertEqual(os.listdir(self.state_dir), [])

    def test_snapshot_records_paths_dirty_at_turn_start(self):
        root = self.project(git=True)
        # 快照用 -uall 逐个列未跟踪文件；先把初始文件提交掉，快照里才只剩
        # 之后弄脏的 app.cpp。
        kitpath.git("add", "-A", cwd=root)
        kitpath.git("commit", "-qm", "init", cwd=root)
        dirty = os.path.join(root, "app.cpp")
        with open(dirty, "w", encoding="utf-8") as fh:
            fh.write("int a;\n")
        # 固定 git 的全局配置，避免开发机上的 status.showUntrackedFiles / core.excludesFile
        # 改变未跟踪文件的折叠方式或把 app.cpp 忽略掉，导致这条用例误红或误绿。
        empty_excludes = os.path.join(self.state_dir, "empty-git-excludes")
        with open(empty_excludes, "w", encoding="utf-8"):
            pass
        with unittest.mock.patch.dict(os.environ, {
                "GIT_CONFIG_COUNT": "2",
                "GIT_CONFIG_KEY_0": "status.showUntrackedFiles",
                "GIT_CONFIG_VALUE_0": "normal",
                "GIT_CONFIG_KEY_1": "core.excludesFile",
                "GIT_CONFIG_VALUE_1": empty_excludes}):
            self.at(1000.0, "prompt-submit", payload_for(root, prompt="做一件事"))
        self.assertEqual([norm(p) for p in doc_hooks.load_state("s1")["snapshot"]], [norm(dirty)])

    def test_temp_and_context_keywords_output_two_lines(self):
        code, out, err = self.submit("临时任务，但上下文不足了")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 本轮按临时任务处理：不更新进度记忆\n"
                              "[doc-kit] 用户提到上下文不足：先停下其他操作，把当前进度完整写入 "
                              "docs/开发文档/记忆/进度记忆.md 的「正在执行」（当前任务、已完成与未完成步骤、"
                              "待用户决策项、关注文件），写完再结束本轮")

    def test_parse_porcelain_z_keeps_new_paths_and_drops_directories(self):
        text = "R  new.txt\0old.txt\0C  copy.txt\0src.txt\0?? docs/\0?? app.cpp\0"
        self.assertEqual(doc_hooks.parse_porcelain_z(text), ["new.txt", "copy.txt", "app.cpp"])

    def test_git_snapshot_of_a_non_git_directory_is_none(self):
        self.assertIsNone(doc_hooks.git_snapshot(self.state_dir))


FILES = {
    "index.md": "# 入口\n[a](b.md)\n[d](详细设计/a/README.md)\n",
    "b.md": "# b\n[坏](缺失.md)\n",
    "c.md": "# c\n",
    "详细设计/a/README.md": "# a 模块\n\n（还没写日期）\n",
    "记忆/经验记忆.md": kitpath.memory_md(),
    "记忆/进度记忆.md": PROGRESS,
}


class TestPostTool(HookCase):
    def setUp(self):
        super().setUp()
        self.root = self.project(dict(FILES))

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def call(self, rel, response_type="update", path=None, cwd=None):
        payload = {"cwd": cwd or self.root, "session_id": "s1",
                   "tool_input": {"file_path": path or kitpath.doc_path(self.root, rel)},
                   "tool_response": {"type": response_type}}
        return doc_hooks.handle("post-tool", payload)

    def test_clean_edit_releases(self):
        self.assertEqual(self.call("index.md"), (0, "", ""))

    def test_lint_error_is_reported_with_exit_2(self):
        code, out, err = self.call("b.md")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("L01", err)
        self.assertIn("缺失.md", err)

    def test_warning_only_releases(self):
        self.assertEqual(self.call("详细设计/a/README.md"), (0, "", ""))     # 没有 D01 要的日期，只是 warning

    def test_new_unlinked_doc_is_flagged(self):
        code, out, err = self.call("c.md", response_type="create")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("新文档还没登记到索引", err)
        self.assertNotIn("[I01]", err)

    def test_editing_an_unlinked_doc_is_flagged(self):
        code, out, err = self.call("c.md", response_type="update")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("I01", err)

    def test_docs_root_index_is_exempt(self):
        self.assertEqual(self.call("index.md", response_type="create"), (0, "", ""))

    def test_non_doc_files_release(self):
        for path, text in ((os.path.join(self.root, "app.cpp"), "int main(){}\n"),
                           (os.path.join(self.root, "README.md"), "# 说明\n")):
            self.write(path, text)
            self.assertEqual(self.call(None, path=path), (0, "", ""))

    def test_agents_md_is_checked(self):
        # 规格 5.8：有 error 才拦、warning 不报（T01 是 warning，所以用 L01 的坏链接来验证「AGENTS.md 确实被检查」）
        agents = os.path.join(self.root, "AGENTS.md")
        self.write(agents, "# 规则\n\n[坏](缺失.md)\n")
        code, out, err = self.call(None, path=agents)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("L01", err)

    def test_excluded_docs_release(self):
        self.write(kitpath.doc_path(self.root, "资料/x.md"), "[坏](缺失.md)\n")
        self.assertEqual(self.call("资料/x.md"), (0, "", ""))

    def test_windows_style_path(self):
        code, out, err = self.call("b.md", path=kitpath.doc_path(self.root, "b.md").replace(os.sep, "\\"))
        self.assertEqual(code, 2)

    def test_respects_the_baseline(self):
        doc_lint.write_baseline(self.root)
        self.assertEqual(self.call("b.md"), (0, "", ""))

    def test_root_comes_from_the_file_not_from_cwd(self):
        code, out, err = self.call("b.md", cwd=self.state_dir)              # cwd 与项目无关
        self.assertEqual((code, "缺失.md" in err), (2, True))

    def test_disabled_releases(self):
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.call("b.md"), (0, "", ""))

    def test_falls_back_to_the_state_project_root(self):
        # 文件所在目录解析不出项目根时，回落到本会话状态里登记的项目根。
        doc_hooks.save_state(state("s1", project_root=self.root))
        with unittest.mock.patch.object(doc_hooks, "resolve_project", return_value=None):
            code, out, err = self.call("b.md")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("L01", err)

    def test_fallback_still_respects_the_disabled_switch(self):
        # 从状态回落之前要重新读配置并判 hooks_enabled：钩子关掉时不能靠回落继续。
        doc_hooks.save_state(state("s1", project_root=self.root))
        with unittest.mock.patch.object(doc_hooks, "resolve_project", return_value=None), \
                unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.call("b.md"), (0, "", ""))

    def test_missing_file_path_releases(self):
        # 没有 tool_input、没有 file_path、file_path 为空串时一律放行。
        for payload in ({"cwd": self.root, "session_id": "s1",
                         "tool_response": {"type": "create"}},
                        {"cwd": self.root, "session_id": "s1", "tool_input": {},
                         "tool_response": {"type": "create"}},
                        {"cwd": self.root, "session_id": "s1", "tool_input": {"file_path": ""},
                         "tool_response": {"type": "create"}}):
            with self.subTest(payload=payload):
                self.assertEqual(doc_hooks.handle("post-tool", payload), (0, "", ""))


class TestStopGuard(HookCase):
    """V5：进度守卫的场景。用的是真实时钟，`_now` 拨到对应的时刻。"""

    def setUp(self):
        super().setUp()
        self.root = self.project({"index.md": "# 入口\n"}, git=True)
        self.progress = kitpath.doc_path(self.root, "记忆/进度记忆.md")
        self.code = os.path.join(self.root, "app.cpp")
        self.write(self.code, "int main(){}\n")
        self.commit_all()

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def commit_all(self):
        kitpath.git("add", "-A", cwd=self.root)
        kitpath.git("commit", "-qm", "init", cwd=self.root)

    def open_turn(self, prompt="改点代码", sid="s1"):
        """模拟一次用户提示词；返回当时的时间，后面的步骤以它为基准。"""
        now = time.time()
        self.at(now, "prompt-submit", payload_for(self.root, prompt=prompt, session_id=sid))
        return now

    def stop(self, sid="s1", now=None):
        return self.at(now or time.time(), "stop", {"session_id": sid})

    def test_no_open_turn_releases(self):
        self.assertEqual(self.stop(sid="nobody"), (0, "", ""))

    def test_code_change_without_progress_is_blocked_once(self):
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        code, out, err = self.stop(now=t0 + 5)
        self.assertEqual((code, err), (0, ""))
        data = json.loads(out)
        self.assertEqual(sorted(data), ["decision", "reason"])
        self.assertEqual(data["decision"], "block")
        for needle in ("app.cpp", "「正在执行」", "「已执行」", "/doc-kit-sync", "skip-once"):
            self.assertIn(needle, data["reason"])
        code, out, err = self.stop(now=t0 + 6)                              # 第二次：放行，给用户一条提示
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), {"systemMessage": "本轮有 1 个文件的改动没有同步到进度记忆"})
        self.assertIsNone(doc_hooks.load_state("s1"))                        # 轮次关闭

    def test_progress_update_releases_and_closes_the_turn(self):
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        self.write(self.progress, PROGRESS + "- 1（2026-11-30）**改了 app.cpp**\n  **结论**：略。\n")
        stamp = t0 + 10                                                      # 显式设 mtime，不依赖文件系统粒度
        os.utime(self.progress, (stamp, stamp))
        self.assertEqual(self.stop(now=t0 + 11), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_docs_only_change_releases(self):
        t0 = self.open_turn()
        self.write(kitpath.doc_path(self.root, "index.md"), "# 入口\n改了\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_scope_all_counts_docs_too(self):
        kitpath.write_config(self.root, {"guard": {"scope": "all"}})
        t0 = self.open_turn()
        self.write(kitpath.doc_path(self.root, "index.md"), "# 入口\n改了\n")
        self.assertEqual(json.loads(self.stop(now=t0 + 5)[1])["decision"], "block")

    def test_scope_off_releases(self):
        kitpath.write_config(self.root, {"guard": {"scope": "off"}})
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))

    def test_guard_ignore_patterns(self):
        kitpath.write_config(self.root, {"guard": {"ignore": ["docs/开发文档/**", "tools/doc_kit/**",
                                                              ".claude/**", "generated/**"]}})
        t0 = self.open_turn()
        self.write(os.path.join(self.root, "generated", "x.cpp"), "int x;\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))

    def test_files_inside_a_new_directory_count_as_changes(self):
        # 新建目录后往里放代码是最常见的改动形态；git 默认会把整个未跟踪目录
        # 折叠成 `?? src/newmod/`，变更集必须用 -uall 逐个列出文件。
        self.write(os.path.join(self.root, "src", "keep.cpp"), "int k;\n")
        self.commit_all()
        t0 = self.open_turn()
        self.write(os.path.join(self.root, "src", "newmod", "mod.cpp"), "int m;\n")
        reason = json.loads(self.stop(now=t0 + 5)[1])["reason"]
        self.assertIn("src/newmod/mod.cpp", reason)

    def test_new_file_and_deleted_file_count_as_changes(self):
        t0 = self.open_turn()
        self.write(os.path.join(self.root, "new.cpp"), "int n;\n")
        os.remove(self.code)
        reason = json.loads(self.stop(now=t0 + 5)[1])["reason"]
        self.assertIn("new.cpp", reason)
        self.assertIn("app.cpp", reason)

    def test_rename_entry_does_not_crash(self):
        t0 = self.open_turn()
        kitpath.git("mv", "app.cpp", "renamed.cpp", cwd=self.root)
        code, out, err = self.stop(now=t0 + 5)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("renamed.cpp", json.loads(out)["reason"])

    def test_more_than_ten_files_are_folded(self):
        t0 = self.open_turn()
        for i in range(12):
            self.write(os.path.join(self.root, "f%02d.cpp" % i), "int f;\n")
        reason = json.loads(self.stop(now=t0 + 5)[1])["reason"]
        self.assertIn("f09.cpp", reason)
        self.assertNotIn("f10.cpp", reason)
        self.assertIn("等 12 个", reason)

    def test_files_dirty_before_the_turn_do_not_count(self):
        self.write(os.path.join(self.root, "old.cpp"), "int o;\n")            # 轮次开始前就是脏的
        t0 = self.open_turn()
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))

    def test_untracked_files_before_the_turn_do_not_count(self):
        # 轮次开始前就存在的未跟踪目录：不用 -uall 时 git 只给出折叠项
        # `?? olddir/`，快照会漏掉里面的文件，stop 会把它误算成本轮改动。
        self.write(os.path.join(self.root, "olddir", "old.cpp"), "int o;\n")
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        reason = json.loads(self.stop(now=t0 + 5)[1])["reason"]
        self.assertIn("app.cpp", reason)
        self.assertNotIn("olddir/old.cpp", reason)

    def test_non_git_project_releases(self):
        root = self.project()                                                # 没有 git
        self.at(time.time(), "prompt-submit", payload_for(root, prompt="做一件事"))
        with open(os.path.join(root, "app.cpp"), "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        self.assertEqual(self.stop(), (0, "", ""))

    def test_temp_turn_is_released_and_kept_open(self):
        t0 = self.open_turn(prompt="临时任务：改点代码")
        self.write(self.code, "int main(){ return 1; }\n")
        self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        state = doc_hooks.load_state("s1")
        self.assertEqual((state["temp_mode"], state["temp_released_at"]), (True, t0 + 5))

    def test_disabled_releases(self):
        t0 = self.open_turn()
        self.write(self.code, "int main(){ return 1; }\n")
        with unittest.mock.patch.dict(os.environ, {"DOC_KIT_HOOKS": "off"}):
            self.assertEqual(self.stop(now=t0 + 5), (0, "", ""))
        self.assertIsNone(doc_hooks.load_state("s1"))


TASK_FLOW = """# 任务 1：示例

## 任务描述

x

## 任务环境

x

## 执行方案

x

## 任务拆解

x

## 完成定义（DoD）

x

## 测试方案

x
"""


class TestStopFlowGaps(HookCase):
    """Stop 顺带跑 flow check：缺口进拦截原因，不新增阻断。"""

    def flow_project(self, with_link=False):
        index = "# 任务列表\n\n## 任务导航\n\n- [1.示例任务.md](tasks/1.示例任务.md)\n" \
            if with_link else "# 任务列表\n\n## 任务导航\n\n- 空\n"
        root = self.project({
            "记忆/进度记忆.md": PROGRESS,
            "任务列表/index.md": index,
            "任务列表/tasks/1.示例任务.md": TASK_FLOW,
        }, git=True)
        self.write = lambda rel, body: open(os.path.join(root, *rel.split("/")), "w",
                                            encoding="utf-8").write(body)
        kitpath.git("add", "-A", cwd=root)
        kitpath.git("commit", "-qm", "init", cwd=root)
        _code, head = kitpath.git("rev-parse", "HEAD", cwd=root)
        state_dir = os.path.join(root, ".doc-kit")
        os.makedirs(state_dir, exist_ok=True)
        with open(os.path.join(state_dir, "flow.json"), "w", encoding="utf-8") as fh:
            json.dump({"version": 1, "task": 1,
                       "task_doc": "任务列表/tasks/1.示例任务.md",
                       "name": "示例", "title": "示例",
                       "start_date": time.strftime("%Y-%m-%d"),
                       "base_ref": head.strip(), "language": "zh"}, fh)
        return root

    def test_gaps_are_part_of_the_block_reason(self):
        root = self.flow_project()
        now = time.time()
        self.at(now, "prompt-submit", payload_for(root, prompt="改点代码"))
        with open(os.path.join(root, "app.cpp"), "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        blocked = self.at(now + 1, "stop", payload_for(root))
        reason = json.loads(blocked[1])["reason"]
        self.assertIn("产物检查", reason)
        self.assertIn("task-index", reason)

    def test_gaps_are_reported_even_when_progress_was_synced(self):
        root = self.flow_project()
        now = time.time()
        self.at(now, "prompt-submit", payload_for(root, prompt="改点代码"))
        with open(os.path.join(root, "app.cpp"), "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        progress = os.path.join(root, *kitpath.DOCS.split("/"), "记忆", "进度记忆.md")
        with open(progress, "a", encoding="utf-8") as fh:
            fh.write("\n- 1（%s）**改完了**\n" % time.strftime("%Y-%m-%d"))
        stamp = now + 10
        os.utime(progress, (stamp, stamp))
        _code, out, _err = self.at(now + 11, "stop", payload_for(root))
        data = json.loads(out)
        self.assertIn("产物检查", data["systemMessage"])
        self.assertIn("task-index", data["systemMessage"])

    def test_without_flow_state_there_are_no_flow_gaps(self):
        root = self.project()
        self.assertEqual(doc_hooks._flow_gaps(root, doc_common.load_config(root)), [])


class TestSkipAndGuardOn(HookCase):
    def test_skip_once_releases_a_blocked_turn(self):
        root = self.project(git=True)
        # 进度记忆是 setUp 刚写的：Windows 的文件时间戳粒度约 15.6ms，它可能
        # 与下面取的 turn_start 落在同一个刻度上，被当成「本轮已更新进度」而
        # 放行。显式把 mtime 调旧，让这个用例只验证「有代码改动且没同步」。
        progress = kitpath.doc_path(root, "记忆/进度记忆.md")
        old = time.time() - 60
        os.utime(progress, (old, old))
        now = time.time()
        self.at(now, "prompt-submit", payload_for(root, prompt="改点代码"))
        with open(os.path.join(root, "app.cpp"), "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        blocked = self.at(now + 1, "stop", payload_for(root))
        self.assertEqual(json.loads(blocked[1])["decision"], "block")
        self.assertEqual(doc_hooks.handle("skip-once", {}), (0, "[doc-kit] 已对 1 个开放轮次跳过进度守卫", ""))
        self.assertEqual(self.at(now + 2, "stop", payload_for(root)), (0, "", ""))
        self.assertTrue(doc_hooks.load_state("s1")["temp_mode"])

    def test_guard_on_ends_temp_mode(self):
        root = self.project()
        self.at(time.time(), "prompt-submit", payload_for(root, prompt="临时任务：随便看看"))
        self.assertEqual(doc_hooks.handle("guard-on", {}), (0, "[doc-kit] 已对 1 个开放轮次恢复进度守卫", ""))
        self.assertFalse(doc_hooks.load_state("s1")["temp_mode"])

    def test_acts_on_every_open_turn(self):
        root = self.project()
        for sid in ("s1", "s2"):
            self.at(time.time(), "prompt-submit", payload_for(root, prompt="做一件事", session_id=sid))
        code, out, err = doc_hooks.handle("skip-once", {})
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "[doc-kit] 已对 2 个开放轮次跳过进度守卫")
        self.assertTrue(all(doc_hooks.load_state(sid)["temp_mode"] for sid in ("s1", "s2")))

    def test_without_open_turns_says_so(self):
        self.assertEqual(doc_hooks.handle("skip-once", {}), (0, "[doc-kit] 当前没有开放的轮次", ""))
        self.assertEqual(doc_hooks.handle("guard-on", {}), (0, "[doc-kit] 当前没有开放的轮次", ""))


EXPECTED_TEMPLATE = (
    'P="${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py"; [ -f "$P" ] || exit 0; '
    "V='import sys; sys.exit(sys.version_info[0] != 3)'; "
    'if python3 -c "$V" </dev/null >/dev/null 2>&1; then exec python3 "$P" <子命令>; '
    'elif python -c "$V" </dev/null >/dev/null 2>&1; then exec python "$P" <子命令>; '
    'elif py -3 -c "$V" </dev/null >/dev/null 2>&1; then exec py -3 "$P" <子命令>; fi; exit 0'
)


class TestHookSettings(unittest.TestCase):
    def test_template_matches_the_spec(self):
        self.assertEqual(doc_hooks.HOOK_COMMAND_TEMPLATE, EXPECTED_TEMPLATE)
        self.assertEqual(doc_hooks.shell_command("stop"), EXPECTED_TEMPLATE.replace("<子命令>", "stop"))
        self.assertNotIn("\n", doc_hooks.shell_command("stop"))

    def test_shell_form_settings(self):
        settings = doc_hooks.hook_settings()
        self.assertEqual(list(settings["hooks"]),
                         ["SessionStart", "UserPromptSubmit", "PostToolUse", "PreCompact", "Stop"])
        self.assertEqual(settings["hooks"]["SessionStart"][0]["matcher"], "startup|resume|clear|compact|fork")
        self.assertEqual(settings["hooks"]["PostToolUse"][0]["matcher"], "Edit|Write")
        self.assertNotIn("matcher", settings["hooks"]["Stop"][0])
        expected = {"SessionStart": ("session-start", 10), "UserPromptSubmit": ("prompt-submit", 10),
                    "PostToolUse": ("post-tool", 20), "PreCompact": ("pre-compact", 10), "Stop": ("stop", 15)}
        for event, (sub, timeout) in expected.items():
            with self.subTest(event):
                self.assertEqual(settings["hooks"][event][0]["hooks"],
                                 [{"type": "command", "timeout": timeout,
                                   "command": doc_hooks.shell_command(sub)}])
        self.assertEqual(json.loads(json.dumps(settings, ensure_ascii=False)), settings)

    def test_exec_form_settings(self):
        settings = doc_hooks.hook_settings("py -3")
        self.assertEqual(settings["hooks"]["Stop"][0]["hooks"],
                         [{"type": "command", "timeout": 15, "command": "py",
                           "args": ["-3", "${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py", "stop"]}])
        settings = doc_hooks.hook_settings("/venv/bin/python")
        self.assertEqual(settings["hooks"]["Stop"][0]["hooks"][0]["args"],
                         ["${CLAUDE_PROJECT_DIR}/tools/doc_kit/doc_hooks.py", "stop"])

    def test_split_python_cmd(self):
        cases = [("py -3", ["py", "-3"]),
                 ("/venv/bin/python", ["/venv/bin/python"]),
                 ('"C:\\Program Files\\Python\\python.exe" -u', ["C:\\Program Files\\Python\\python.exe", "-u"])]
        for cmd, want in cases:
            with self.subTest(cmd):
                self.assertEqual(doc_hooks.split_python_cmd(cmd), want)
        # 相对路径的解释器两种分隔符都要转绝对路径：Windows 上常有
        # `venv/bin/python` 这种正斜杠写法，POSIX 上则是 `venv/python`。
        for relative in ("venv/bin/python", "venv" + os.sep + "python"):
            with self.subTest(relative=relative):
                self.assertTrue(os.path.isabs(doc_hooks.split_python_cmd(relative)[0]))

    def test_empty_python_cmd_is_rejected(self):
        for empty in ("", "   ", "\t\n"):
            with self.subTest(empty=empty):
                with self.assertRaises(ValueError) as raised:
                    doc_hooks.hook_settings(empty)
                self.assertIn("python_cmd 不能为空", str(raised.exception))

    def test_is_kit_handler(self):
        shell = doc_hooks.hook_settings()["hooks"]["Stop"][0]["hooks"][0]
        exec_form = doc_hooks.hook_settings("py -3")["hooks"]["Stop"][0]["hooks"][0]
        self.assertTrue(doc_hooks.is_kit_handler(shell))
        self.assertTrue(doc_hooks.is_kit_handler(exec_form))
        self.assertTrue(doc_hooks.is_kit_handler({"type": "command", "command": "python3",
                                                  "args": ["/opt/doc_kit/doc_hooks.py", "stop"]}))
        self.assertFalse(doc_hooks.is_kit_handler({"type": "command", "command": "python3 /x/other.py"}))
        self.assertFalse(doc_hooks.is_kit_handler({"type": "prompt", "prompt": "doc_kit/doc_hooks.py"}))


class TestHookCommand(unittest.TestCase):
    """V12：钩子命令模板在真实 shell 里的行为。假的解释器放在 PATH 最前面，模拟各种机器。"""

    STUB = ("#!/bin/sh\n"
            "echo 'Python was not found; run without arguments to install from the Microsoft Store' >&2\n"
            "exit 9009\n")

    def setUp(self):
        # 用绝对路径保存 shell：run_case 会把子进程的 PATH 收窄成假解释器目录，
        # subprocess 按这个 PATH 查找可执行文件，裸名字会找不到 sh/bash/dash。
        self.shells = [[shutil.which(candidate[0])] + candidate[1:]
                       for candidate in (["sh"], ["bash", "--posix"], ["dash"])
                       if shutil.which(candidate[0])]
        if not self.shells:
            self.skipTest("没有 POSIX shell")
        self.base = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.base, True)
        self.project = os.path.join(self.base, "项目 dir")             # 路径里故意带空格和中文
        self.script = os.path.join(self.project, "tools", "doc_kit", "doc_hooks.py")
        self.write(self.script, "import json, os, sys\n"
                                "print(json.dumps({'argv': sys.argv[1:], 'stdin': sys.stdin.read(),"
                                " 'via': os.environ.get('FAKE_NAME', 'python3')}))\n"
                                "sys.exit(int(sys.argv[2]) if len(sys.argv) > 2 else 0)\n")

    def write(self, path, text, executable=False):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        if executable:
            os.chmod(path, 0o755)

    def fake_bin(self, *names):
        """建一个目录并按名字放假的解释器，返回这个目录。

        stub3 / stubpy：跑不起来的占位程序（分别叫 python3 / python）
        python3 / python / py：转调真实解释器，py 会先吞掉 -3
        """
        real = sys.executable
        bin_dir = os.path.join(self.base, "bin%d" % len(os.listdir(self.base)))
        body = {"python3": "#!/bin/sh\nFAKE_NAME=python3 exec '%s' \"$@\"\n" % real,
                "python": "#!/bin/sh\nFAKE_NAME=python exec '%s' \"$@\"\n" % real,
                "py": "#!/bin/sh\nshift\nFAKE_NAME=py exec '%s' \"$@\"\n" % real,
                "stub3": self.STUB, "stubpy": self.STUB}
        file_names = {"stub3": "python3", "stubpy": "python"}
        for name in names:
            self.write(os.path.join(bin_dir, file_names.get(name, name)), body[name], executable=True)
        return bin_dir

    def run_case(self, shell, path, sub="post-tool", stdin='{"x": 1}', env_var=True):
        env = {"PATH": path, "HOME": self.base, "LANG": "C.UTF-8"}
        if env_var:
            env["CLAUDE_PROJECT_DIR"] = self.project
        proc = subprocess.run([*shell, "-c", doc_hooks.shell_command(sub)], input=stdin.encode("utf-8"),
                              capture_output=True, env=env)
        return (proc.returncode, proc.stdout.decode("utf-8", "replace").strip(),
                proc.stderr.decode("utf-8", "replace").strip())

    def check(self, fn):
        for shell in self.shells:
            with self.subTest(shell=" ".join(shell)):
                fn(shell)

    def test_normal_machine_uses_python3(self):
        def fn(shell):
            code, out, err = self.run_case(shell, os.path.dirname(sys.executable))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out), {"argv": ["post-tool"], "stdin": '{"x": 1}', "via": "python3"})
        self.check(fn)

    def test_store_stub_is_skipped_in_favour_of_real_python(self):
        def fn(shell):
            path = self.fake_bin("stub3", "python") + os.pathsep + os.path.dirname(sys.executable)
            code, out, err = self.run_case(shell, path)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out)["via"], "python")
        self.check(fn)

    def test_only_py_launcher(self):
        def fn(shell):
            code, out, err = self.run_case(shell, self.fake_bin("py"))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out)["argv"], ["post-tool"])
        self.check(fn)

    def test_no_usable_interpreter_releases_silently(self):
        def fn(shell):
            self.assertEqual(self.run_case(shell, self.fake_bin("stub3", "stubpy")), (0, "", ""))
            self.assertEqual(self.run_case(shell, self.fake_bin()), (0, "", ""))
        self.check(fn)

    def test_missing_script_or_env_releases_silently(self):
        def fn(shell):
            normal = os.path.dirname(sys.executable)
            self.assertEqual(self.run_case(shell, normal, env_var=False), (0, "", ""))
            # check() 对每个 shell 各跑一遍 fn，脚本只删得掉一次；已删过就跳过。
            if os.path.exists(self.script):
                os.remove(self.script)
            self.assertEqual(self.run_case(shell, normal), (0, "", ""))
        self.check(fn)

    def test_exit_code_and_stdin_pass_through(self):
        def fn(shell):
            normal = os.path.dirname(sys.executable)
            self.assertEqual(self.run_case(shell, normal, sub="post-tool 2", stdin="中文")[0], 2)
            code, out, err = self.run_case(shell, normal, stdin="")
            self.assertEqual((code, json.loads(out)["stdin"]), (0, ""))
        self.check(fn)


class TestEnglishProfileHooks(HookCase):
    """英文语言剖面：记忆路径、会话启动摘要与进度守卫都按英文路径/章节工作。"""

    PROGRESS_EN = ("# Progress\n\n## In progress\n\n- Current task: example\n\n"
                   "## Planned\n\nNone.\n\n## Completed\n\n")

    def english_project(self, files=None, git=False):
        return self.project(files if files is not None else
                            {"index.md": "# Documentation\n",
                             "memory/progress.md": self.PROGRESS_EN},
                            {"language": "en", "docs_root": "docs"}, git=git)

    def test_memory_paths_use_english_profile(self):
        root = self.english_project()
        config = doc_common.load_config(root)
        self.assertEqual(doc_hooks.progress_path(root, config),
                         os.path.join(root, "docs", "memory", "progress.md"))
        self.assertEqual(doc_hooks.memory_path(root, config),
                         os.path.join(root, "docs", "memory", "experience.md"))
        self.assertEqual(doc_hooks.draft_path(root, config),
                         os.path.join(root, "docs", "memory", "scratchpad.md"))

    def test_session_start_reads_english_active_section(self):
        root = self.english_project()
        code, out, err = doc_hooks.handle("session-start", payload_for(root))
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertIn("docs/memory/progress.md", lines[0])
        self.assertIn("User settings", lines[1])
        self.assertIn("docs/memory/experience.md", lines[1])
        self.assertIn("- Current task: example", out)

    def test_stop_guard_tracks_the_english_progress_file(self):
        root = self.english_project(git=True)
        code_path = os.path.join(root, "app.cpp")
        with open(code_path, "w", encoding="utf-8") as fh:
            fh.write("int main(){}\n")
        kitpath.git("add", "-A", cwd=root)
        kitpath.git("commit", "-qm", "init", cwd=root)
        t0 = time.time()
        self.at(t0, "prompt-submit", payload_for(root, prompt="edit code", session_id="s1"))
        with open(code_path, "w", encoding="utf-8") as fh:
            fh.write("int main(){ return 1; }\n")
        # 英文进度文件没更新 → 拦截
        code, out, err = self.at(t0 + 5, "stop", {"session_id": "s1"})
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["decision"], "block")
        # 更新英文进度文件后 → 放行
        progress = os.path.join(root, "docs", "memory", "progress.md")
        with open(progress, "a", encoding="utf-8") as fh:
            fh.write("- 1 (2026-12-10) **edit**\n  **Conclusion**: done.\n")
        stamp = t0 + 10
        os.utime(progress, (stamp, stamp))
        self.assertEqual(self.at(t0 + 11, "stop", {"session_id": "s1"}), (0, "", ""))


class TestStdinReadDeadline(unittest.TestCase):
    """写端不关闭时，读事件不能把钩子拖到框架超时。"""

    def test_blocking_stdin_is_abandoned(self):
        class BlockingStream:
            def read(self):
                time.sleep(5)
                return ""

        old = sys.stdin
        sys.stdin = BlockingStream()
        try:
            start = time.time()
            self.assertIsNone(doc_hooks._read_stdin_payload(0.2))
            self.assertLess(time.time() - start, 1.5)
        finally:
            sys.stdin = old

    def test_text_stream_still_parses(self):
        old = sys.stdin
        sys.stdin = io.StringIO('{"prompt": "x"}')
        try:
            self.assertEqual(doc_hooks._read_stdin_payload(1.0), {"prompt": "x"})
        finally:
            sys.stdin = old


class TestLocaleMessages(unittest.TestCase):
    """钩子的提示文案都有英文版本，且英文不含 CJK。"""

    def test_hook_messages_have_english(self):
        import messages
        for key in messages.MESSAGES:
            if not key.startswith("hooks."):
                continue
            with self.subTest(key):
                en = messages.t(key, "en")
                self.assertTrue(en)
                self.assertNotRegex(en, r"[\u4e00-\u9fff]")


class TestSessionStartExperience(unittest.TestCase):
    def test_routing_row_matching_active_text_is_injected(self):
        root = kitpath.make_project({
            "\u8bb0\u5fc6/\u7ecf\u9a8c\u8bb0\u5fc6.md": (
                "# \u7ecf\u9a8c\u8bb0\u5fc6\n\n## \u4e3b\u9898\u8def\u7531\u8868\uff08\u6309\u573a\u666f\u8df3\u8f6c\uff09\n\n"
                "| \u4f60\u6b63\u5728\u505a / \u9047\u5230 | \u5148\u8bfb | \u518d\u6df1\u5165 |\n| --- | --- | --- |\n"
                "| \u767b\u5f55\u9274\u6743 | \u8ba4\u8bc1\u7ecf\u9a8c | \u6743\u9650\u6a21\u578b |\n"),
            "\u8bb0\u5fc6/\u8fdb\u5ea6\u8bb0\u5fc6.md": (
                "# \u8fdb\u5ea6\u8bb0\u5fc6\n\n## \u6b63\u5728\u6267\u884c\n\n- TASK-001 \u767b\u5f55\u9a8c\u8bc1\u7801\n"),
        })
        self.addCleanup(shutil.rmtree, root, True)
        config = doc_common.load_config(root)
        code, out, err = doc_hooks._session_start(root, config)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("\u8ba4\u8bc1\u7ecf\u9a8c", out)
        self.assertIn("\u6743\u9650\u6a21\u578b", out)

    def test_experience_line_stays_within_body_cap(self):
        root = kitpath.make_project({
            "\u8bb0\u5fc6/\u7ecf\u9a8c\u8bb0\u5fc6.md": (
                "# \u7ecf\u9a8c\u8bb0\u5fc6\n\n## \u4e3b\u9898\u8def\u7531\u8868\uff08\u6309\u573a\u666f\u8df3\u8f6c\uff09\n\n"
                "| \u4f60\u6b63\u5728\u505a / \u9047\u5230 | \u5148\u8bfb | \u518d\u6df1\u5165 |\n| --- | --- | --- |\n"
                "| \u767b\u5f55 | %s | %s |\n" % ("\u957f" * 300, "\u957f" * 300)),
            "\u8bb0\u5fc6/\u8fdb\u5ea6\u8bb0\u5fc6.md": "# \u8fdb\u5ea6\u8bb0\u5fc6\n\n## \u6b63\u5728\u6267\u884c\n\n- \u767b\u5f55\n",
        })
        self.addCleanup(shutil.rmtree, root, True)
        out = doc_hooks._session_start(root, doc_common.load_config(root))[1]
        body = "\n".join(out.splitlines()[2:])
        self.assertLessEqual(len(body), 1200)

    def test_experience_pointer_counts_toward_twenty_lines(self):
        body = "".join("- \u767b\u5f55 \u7b2c %d \u884c\n" % i for i in range(30))
        root = kitpath.make_project({
            "\u8bb0\u5fc6/\u7ecf\u9a8c\u8bb0\u5fc6.md": (
                "# \u7ecf\u9a8c\u8bb0\u5fc6\n\n## \u4e3b\u9898\u8def\u7531\u8868\uff08\u6309\u573a\u666f\u8df3\u8f6c\uff09\n\n"
                "| \u4f60\u6b63\u5728\u505a / \u9047\u5230 | \u5148\u8bfb | \u518d\u6df1\u5165 |\n| --- | --- | --- |\n"
                "| \u767b\u5f55 | \u8ba4\u8bc1\u7ecf\u9a8c | \u6743\u9650\u6a21\u578b |\n"),
            "\u8bb0\u5fc6/\u8fdb\u5ea6\u8bb0\u5fc6.md": "# \u8fdb\u5ea6\u8bb0\u5fc6\n\n## \u6b63\u5728\u6267\u884c\n\n" + body,
        })
        self.addCleanup(shutil.rmtree, root, True)
        out = doc_hooks._session_start(root, doc_common.load_config(root))[1]
        self.assertLessEqual(len(out.splitlines()[2:]), 20)

    def test_generic_trigger_is_ignored(self):
        root = kitpath.make_project({
            "\u8bb0\u5fc6/\u7ecf\u9a8c\u8bb0\u5fc6.md": (
                "# \u7ecf\u9a8c\u8bb0\u5fc6\n\n## \u4e3b\u9898\u8def\u7531\u8868\uff08\u6309\u573a\u666f\u8df3\u8f6c\uff09\n\n"
                "| \u4f60\u6b63\u5728\u505a / \u9047\u5230 | \u5148\u8bfb | \u518d\u6df1\u5165 |\n| --- | --- | --- |\n"
                "| \u63a5\u53e3\u8bbe\u8ba1 | \u6a21\u5757\u89c4\u5219 | \u8fb9\u754c |\n"),
            "\u8bb0\u5fc6/\u8fdb\u5ea6\u8bb0\u5fc6.md": "# \u8fdb\u5ea6\u8bb0\u5fc6\n\n## \u6b63\u5728\u6267\u884c\n\n- \u8bbe\u8ba1\u6587\u6863\u6574\u7406\n",
        })
        self.addCleanup(shutil.rmtree, root, True)
        out = doc_hooks._session_start(root, doc_common.load_config(root))[1]
        self.assertNotIn("\u6a21\u5757\u89c4\u5219", out)
