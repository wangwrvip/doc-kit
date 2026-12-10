"""自举之后套件自身的一致性检查。

套件目录自己就是第一个装好套件的项目（Task 11 自举）：
安装器写出的 AGENTS.md / CLAUDE.md、清单与钩子配置要和模板及安装器的
约定一致，再装一遍应当什么也不改，套件自己的文档要通过 lint。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import re  # noqa: E402
import subprocess  # noqa: E402
import unittest  # noqa: E402
import install  # noqa: E402
import doc_hooks  # noqa: E402
import doc_lint  # noqa: E402
import test_templates as tpl  # noqa: E402

KIT = kitpath.KIT_ROOT


class TestBootstrappedKit(unittest.TestCase):
    def test_the_kit_is_its_own_first_project(self):
        name = install.detect_project_name(KIT)
        agents = tpl.read(os.path.join(KIT, "AGENTS.md"))
        core = install.render_template(tpl.read(tpl.CORE), name, kitpath.DOCS)
        conv = install.split_block(agents, install.CONV_BEGIN, install.CONV_END)[1]
        self.assertEqual(install.split_block(agents, install.CORE_BEGIN, install.CORE_END)[1], core.rstrip("\n") + "\n")
        self.assertIsNotNone(conv)                                                   # 约定块存在
        for title in ("构建与测试", "代码格式化", "git 提交格式", "版本与更新说明"):   # 约定块由项目维护，只核结构不逐字比渲染结果
            self.assertIn("## " + title, conv)
        self.assertIn("\n@AGENTS.md\n", tpl.read(os.path.join(KIT, "CLAUDE.md")))
        self.assertEqual(install.missing_kit_files(), [])
        manifest = install.load_manifest(KIT)
        self.assertEqual((manifest["docs_root"], manifest["hooks"]["enabled"]), (kitpath.DOCS, True))
        self.assertEqual(sorted(manifest["files"]), install.kit_owned_files())
        settings = install.read_settings(os.path.join(KIT, ".claude", "settings.json"))
        for event, groups in doc_hooks.hook_settings()["hooks"].items():
            handlers = [handler for group in settings["hooks"][event] for handler in group["hooks"]]
            self.assertEqual([handler["command"] for handler in handlers if doc_hooks.is_kit_handler(handler)],
                             [group["hooks"][0]["command"] for group in groups], event)

    def test_reinstall_would_change_nothing_and_lint_is_clean(self):
        # 草稿本被 .gitignore 忽略，干净 clone 里不存在；它是安装器按骨架补的
        # 文件，不属于「重装会改文件」的范畴。先补上再断言零动作。
        scratch = os.path.join(KIT, *kitpath.DOCS.split("/"), "记忆", "草稿本.md")
        if not os.path.exists(scratch):
            os.makedirs(os.path.dirname(scratch), exist_ok=True)
            with open(scratch, "w", encoding="utf-8"):
                pass
        proc = subprocess.run([sys.executable, os.path.join(KIT, "install.py"), "--target", ".", "--dry-run"],
                              cwd=KIT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        out = proc.stdout.decode("utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8"))
        self.assertEqual(re.findall(r"(?m)^(新增|替换|保留|新建|合并|追加|插入|移除)\S*\s", out), [], out)
        result = doc_lint.lint_project(KIT)
        self.assertEqual(result["errors"], 0, result["findings"])
