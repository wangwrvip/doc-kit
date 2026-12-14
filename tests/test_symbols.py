import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpath  # noqa: E402

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from unittest import mock

import doc_symbols  # noqa: E402

HEADER = """typedef struct {
    int id;
    char name[16];
    void (*cb)(int);
} Dev_t;

struct Cfg { int len; };

class Outer {
public:
    class Inner {};
    int value;
};

extern int app_platform;
int counter = 0;

#  define MAX_DEV 8
#  define MAX_DEV_X 9
enum State { S0 };

void dev_init(void);
int  add (int a, int b);

#define APP_VERSION "1.0"

extern char extbuf[16];
char buf[16];
int flag : 1;

enum class Color { Red };
struct Derived : Cfg { int x; };
struct Finalized final { int y; };
"""


def project(rules):
    """搭一个含 a.h（内容是 HEADER）与规则表的临时项目，返回项目根。"""
    root = tempfile.mkdtemp(prefix="dockit-")
    with open(os.path.join(root, "a.h"), "w", encoding="utf-8") as fh:
        fh.write(HEADER)
    with open(os.path.join(root, "doc_symbols.json"), "w", encoding="utf-8") as fh:
        json.dump({"rules": [{"doc": "详细设计/a/README.md", "symbols": rules}]}, fh, ensure_ascii=False)
    return root


def sym(name, type_, file="a.h", **extra):
    """一条符号规则。"""
    return dict({"name": name, "type": type_, "file": file}, **extra)


def check(rules):
    """对临时项目跑一次检查，返回 [(符号, 状态, 位置), …]。"""
    root = project(rules)
    try:
        return [(r["name"], r["status"], r["location"])
                for r in doc_symbols.check(root, [{"doc": "详细设计/a/README.md", "symbols": rules}])]
    finally:
        shutil.rmtree(root, True)


class TestSimpleTypes(unittest.TestCase):
    def test_cases(self):
        cases = [
            (sym("a.h", "file"), ("a.h", "PASS", "a.h")),
            (sym("Dev_t", "struct"), ("Dev_t", "PASS", "a.h:5")),
            (sym("Cfg", "struct"), ("Cfg", "PASS", "a.h:7")),
            (sym("Outer", "class"), ("Outer", "PASS", "a.h:9")),
            (sym("Outer::Inner", "class"), ("Outer::Inner", "PASS", "a.h:11")),
            (sym("Outer::Missing", "class"), ("Outer::Missing", "FAIL", "")),
            (sym("MAX_DEV", "macro"), ("MAX_DEV", "PASS", "a.h:18")),
            (sym("MAX_DEV_X", "macro"), ("MAX_DEV_X", "PASS", "a.h:19")),
            (sym("MAX", "macro"), ("MAX", "FAIL", "")),           # MAX_DEV 里的 MAX 不算
            (sym("State", "enum"), ("State", "PASS", "a.h:20")),
            (sym("S0", "enum"), ("S0", "FAIL", "")),
            (sym("Color", "enum"), ("Color", "PASS", "a.h:31")),            # enum class
            (sym("Derived", "struct"), ("Derived", "PASS", "a.h:32")),      # 带基类列表
            (sym("Finalized", "struct"), ("Finalized", "PASS", "a.h:33")),  # final
            (sym("dev_init", "function"), ("dev_init", "PASS", "a.h:22")),
            (sym("add", "function"), ("add", "PASS", "a.h:23")),
            (sym("APP_VERSION", "regex", pattern=r'"\d+\.\d+"'), ("APP_VERSION", "PASS", "a.h:25")),
            (sym("APP_VERSION", "regex", pattern="zzz"), ("APP_VERSION", "FAIL", "")),
            (sym("示例", "example"), ("示例", "SKIP", "")),
        ]
        for rule, want in cases:
            with self.subTest("%s / %s" % (rule["type"], rule["name"])):
                self.assertEqual(check([rule]), [want])

    def test_regex_metacharacters_are_matched_literally(self):
        root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, root, True)
        with open(os.path.join(root, "a.cpp"), "w", encoding="utf-8") as fh:
            fh.write("bool operator==(const T& o) const;\nstruct A+B { } a_b;\n")
        rules = [sym("operator==", "function", file="a.cpp"), sym("A+B", "struct", file="a.cpp")]
        self.assertEqual([(r["name"], r["status"])
                          for r in doc_symbols.check(root, [{"doc": "d.md", "symbols": rules}])],
                         [("operator==", "PASS"), ("A+B", "PASS")])


class TestFailureMessages(unittest.TestCase):
    def test_not_found_message_includes_source_file(self):
        """FAIL 的原因里带出源文件相对路径，长报告里也能定位到要确认的文件。"""
        root = project([sym("Missing", "struct")])
        self.addCleanup(shutil.rmtree, root, True)
        results = doc_symbols.check(
            root, [{"doc": "详细设计/a/README.md", "symbols": [sym("Missing", "struct")]}])
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertIn("a.h", results[0]["message"])
        self.assertIn("（a.h）", doc_symbols.format_report(results))


class TestFieldLikeTypes(unittest.TestCase):
    def test_cases(self):
        cases = [
            (sym("Dev_t.id", "field"), ("Dev_t.id", "PASS", "a.h:2")),
            (sym("Dev_t.name", "field"), ("Dev_t.name", "PASS", "a.h:3")),
            (sym("Dev_t.cb", "field"), ("Dev_t.cb", "FAIL", "")),          # 函数指针字段不算普通字段
            (sym("Dev_t.cb", "field_func"), ("Dev_t.cb", "PASS", "a.h:4")),
            (sym("Dev_t.id", "field_func"), ("Dev_t.id", "FAIL", "")),
            (sym("Cfg.len", "field"), ("Cfg.len", "PASS", "a.h:7")),
            (sym("Outer.value", "field"), ("Outer.value", "PASS", "a.h:12")),
            (sym("Dev_t.len", "field"), ("Dev_t.len", "FAIL", "")),        # len 在 Cfg 里，不在 Dev_t 里
            (sym("app_platform", "variable"), ("app_platform", "PASS", "a.h:15")),
            (sym("counter", "variable"), ("counter", "PASS", "a.h:16")),
            (sym("buf", "variable"), ("buf", "PASS", "a.h:28")),           # 不带 extern 的数组定义
            (sym("flag", "variable"), ("flag", "PASS", "a.h:29")),         # 位域
            (sym("missing_var", "variable"), ("missing_var", "FAIL", "")),
        ]
        for rule, want in cases:
            with self.subTest("%s / %s" % (rule["type"], rule["name"])):
                self.assertEqual(check([rule]), [want])


class TestVariableBoundary(unittest.TestCase):
    def test_extern_name_requires_word_boundary(self):
        """extern 正则的 `.*` 与名字之间必须有单词边界，extbuf 不能替 buf 通过。"""
        root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, root, True)
        with open(os.path.join(root, "a.c"), "w", encoding="utf-8") as fh:
            fh.write("extern char extbuf[16];\n")
        rules = [sym("buf", "variable", file="a.c"), sym("extbuf", "variable", file="a.c")]
        results = doc_symbols.check(root, [{"doc": "d.md", "symbols": rules}])
        self.assertEqual([(r["name"], r["status"]) for r in results],
                         [("buf", "FAIL"), ("extbuf", "PASS")])


class TestErrorsAndRobustness(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.rules_path = os.path.join(self.root, "doc_symbols.json")

    def write_rules(self, data):
        with open(self.rules_path, "w", encoding="utf-8") as fh:
            if isinstance(data, str):
                fh.write(data)
            else:
                json.dump(data, fh, ensure_ascii=False)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = doc_symbols.main(["--root", self.root, *args])
        return code, out.getvalue(), err.getvalue()

    def test_rule_errors_name_the_index(self):
        def group(symbols):
            return {"rules": [{"doc": "d.md", "symbols": symbols}]}

        cases = [
            (group([sym("x", "file"), sym("y", "wat")]), "第 2 个符号"),      # 类型不认识
            (group([sym("Dev", "field")]), "第 1 个符号"),                    # 字段名里没有 .
            (group([sym("Dev_t.", "field")]), "第 1 个符号"),                  # 字段名段为空
            (group([sym(".id", "field_func")]), "第 1 个符号"),                # 结构体名段为空
            (group([sym("x", "regex")]), "第 1 个符号"),                      # regex 缺 pattern
            (group([{"name": "x", "type": "file"}]), "第 1 个符号"),          # 缺 file
            ({"rules": [{"symbols": [sym("x", "file")]}]}, "第 1 组"),         # 缺 doc
            ("{oops", "doc_symbols.json"),                                    # 不是 JSON
        ]
        for data, needle in cases:
            with self.subTest(needle):
                self.write_rules(data)
                with self.assertRaises(doc_symbols.RuleError) as cm:
                    doc_symbols.load_rules(self.rules_path)
                self.assertIn(needle, str(cm.exception))
                code, _, err = self.run_cli("--rules", self.rules_path)
                self.assertEqual((code, needle in err), (1, True))

    def test_missing_source_file_fails_all_its_symbols(self):
        rules = [sym("x", "class", file="moved.h"), sym("e", "example", file="moved.h")]
        found = doc_symbols.check(self.root, [{"doc": "d.md", "symbols": rules}])
        self.assertEqual([(r["name"], r["status"]) for r in found], [("x", "FAIL"), ("e", "SKIP")])
        self.assertIn("文件已移动", found[0]["message"])

    def test_empty_field_part_does_not_match_any_line(self):
        """未经 load_rules 校验的规则也不能因空字段名而假 PASS。"""
        with open(os.path.join(self.root, "a.h"), "w", encoding="utf-8") as fh:
            fh.write(HEADER)
        for name in ("Dev_t.", ".id"):
            with self.subTest(name):
                found = doc_symbols.check(
                    self.root, [{"doc": "d.md", "symbols": [sym(name, "field")]}])
                self.assertEqual(found[0]["status"], "FAIL")

    def test_gbk_source_is_readable(self):
        with open(os.path.join(self.root, "a.c"), "w", encoding="gbk") as fh:
            fh.write("int 温度 = 0;\n")
        found = doc_symbols.check(self.root, [{"doc": "d.md", "symbols": [sym("温度", "variable", file="a.c")]}])
        self.assertEqual([(r["name"], r["status"]) for r in found], [("温度", "PASS")])

    def test_cli_exit_codes_and_json_out(self):
        self.assertEqual(self.run_cli()[0], 0)                               # 默认规则表不存在：按空表处理
        self.write_rules({"rules": []})
        code, out, _ = self.run_cli("--rules", self.rules_path)
        self.assertEqual((code, "规则表为空" in out), (0, True))
        with open(os.path.join(self.root, "a.h"), "w", encoding="utf-8") as fh:
            fh.write(HEADER)
        self.write_rules({"rules": [{"doc": "d.md", "symbols": [sym("Dev_t", "struct"), sym("e", "example")]}]})
        out_path = os.path.join(self.root, "报告.json")
        code, out, _ = self.run_cli("--rules", self.rules_path, "--json-out", out_path, "--quiet")
        self.assertEqual((code, "汇总：1 PASS / 0 FAIL / 1 SKIP" in out), (0, True))
        self.assertEqual(len(out.strip().splitlines()), 1)                   # --quiet：只有汇总行
        with open(out_path, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual((sorted(data), data["summary"]),
                         (["results", "summary"], {"total": 2, "passed": 1, "failed": 0, "skipped": 1}))
        self.write_rules({"rules": [{"doc": "d.md", "symbols": [sym("Missing", "class")]}]})
        self.assertEqual(self.run_cli("--rules", self.rules_path)[0], 1)

    def test_cli_writes_nothing_without_json_out(self):
        self.write_rules({"rules": [{"doc": "d.md", "symbols": [sym("Missing", "class")]}]})
        before = sorted(os.listdir(self.root))
        self.run_cli("--rules", self.rules_path)
        self.assertEqual(sorted(os.listdir(self.root)), before)


class TestMessages(unittest.TestCase):
    """符号检查的规则错误与结果说明有英文版本，且不含 CJK。"""

    def test_rule_and_result_messages_have_english(self):
        import messages
        for key in ("symbols.rule.missing_doc", "symbols.rule.group_where",
                    "symbols.result.not_found", "symbols.type.struct",
                    "symbols.report.summary", "symbols.cli.no_rules"):
            with self.subTest(key):
                text = messages.t(key, "en", where="where", index=1, label="struct",
                                  name="Dev_t", file="a.h", doc="d.md",
                                  passed=1, failed=0, skipped=0, path="p.json")
                self.assertTrue(text)
                self.assertNotRegex(text, r"[一-鿿]")


class TestLowFindings(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="dockit-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_source_outside_project_is_rejected(self):
        outside = tempfile.mkdtemp(prefix="dockit-out-")
        self.addCleanup(shutil.rmtree, outside, True)
        path = os.path.join(outside, "x.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x = 1\n")
        rel = os.path.relpath(path, self.root).replace(os.sep, "/")
        results = doc_symbols.check(self.root, [{"doc": "d.md", "symbols": [
            {"name": "x", "type": "variable", "file": rel}]}])
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertIn("项目根", results[0]["message"])

    def test_invalid_utf8_and_gbk_is_unreadable(self):
        with open(os.path.join(self.root, "x.h"), "wb") as fh:
            fh.write(b"\xff\xff\xff")
        results = doc_symbols.check(self.root, [{"doc": "d.md", "symbols": [
            {"name": "x", "type": "variable", "file": "x.h"}]}])
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertIn("读", results[0]["message"])

    def test_json_write_is_atomic(self):
        path = os.path.join(self.root, "out.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('{"old": true}\n')
        with mock.patch("os.replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                doc_symbols._write_json(path, [])
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), '{"old": true}\n')

    def test_json_write_does_not_clobber_existing_tmp(self):
        path = os.path.join(self.root, "out.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write("sentinel")
        doc_symbols._write_json(path, [])
        with open(tmp, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "sentinel")
