"""doc-kit 的双语消息目录与取词函数。

所有面向用户的运行时文案集中在这里：安装器输出与错误、lint 规则说明、
符号检查结果、钩子注入文本与守卫提醒。其它脚本只通过 `t(key, language,
**kwargs)` 取词，不再各自写死中文或英文。

本模块是**唯一允许出现 CJK 运行时字符串**的模块（另一处豁免是
`doc_common` 的中文剖面数据，由 allowlist 逐条列明）。`MESSAGES` 的每个键
必须同时有 `zh` 与 `en` 两个非空值，测试逐项检查。

占位符用 `%(name)s` 命名形式，`t()` 用 `template % kwargs` 渲染；没有
kwargs 时原样返回模板。这样与仓库现有 `%` 格式化风格一致，也不会和
文档里的 `{{...}}` 冲突。
"""
from __future__ import annotations

LANGUAGES = ("zh", "en")  # 支持的语言代码，与 doc_common.LANGUAGES 保持一致
DEFAULT_LANGUAGE = "zh"   # 未指定或语言非法时的回落

# 消息键 -> {"zh": 模板, "en": 模板}。键按模块分段（install / lint / hooks /
# symbols / common），后段用点号继续细分，便于查找与测试。
MESSAGES = {
    "test.greeting": {"zh": "你好，%(name)s", "en": "Hello, %(name)s"},

    # ---- doc_common：配置读取与校验 ----
    "common.profile.unknown_language": {
        "zh": "未知的语言：%(value)s（可选：%(languages)s）",
        "en": "Unknown language: %(value)s (choose from: %(languages)s)"},
    "common.config.not_file": {
        "zh": "配置文件不是普通文件：%(path)s",
        "en": "Config path is not a regular file: %(path)s"},
    "common.config.missing": {
        "zh": "配置文件不存在：%(path)s",
        "en": "Config file does not exist: %(path)s"},
    "common.config.unreadable": {
        "zh": "配置文件无法读取：%(path)s（%(error)s）",
        "en": "Config file cannot be read: %(path)s (%(error)s)"},
    "common.config.not_utf8": {
        "zh": "配置文件不是 UTF-8 编码：%(path)s（%(error)s）",
        "en": "Config file is not UTF-8: %(path)s (%(error)s)"},
    "common.config.bad_json": {
        "zh": "配置文件不是合法 JSON：%(path)s（%(error)s）",
        "en": "Config file is not valid JSON: %(path)s (%(error)s)"},
    "common.config.top_level_not_object": {
        "zh": "配置文件顶层必须是 JSON 对象：%(path)s",
        "en": "Config file top level must be a JSON object: %(path)s"},
    "common.config.bad_language": {
        "zh": "配置文件里的 language 必须是 %(languages)s 之一：%(value)r（%(path)s）",
        "en": "Config language must be one of %(languages)s: %(value)r (%(path)s)"},
    "common.config.bad_docs_root": {
        "zh": "配置文件里的 docs_root 必须是非空字符串：%(value)r（%(path)s）",
        "en": "Config docs_root must be a non-empty string: %(value)r (%(path)s)"},
    "common.config.bad_exclude": {
        "zh": "配置文件里的 exclude 必须是字符串列表：%(value)r（%(path)s）",
        "en": "Config exclude must be a list of strings: %(value)r (%(path)s)"},
    "common.config.bad_memory_keywords": {
        "zh": "配置文件里的 memory_keywords 必须是字符串列表：%(value)r（%(path)s）",
        "en": "Config memory_keywords must be a list of strings: %(value)r (%(path)s)"},
    "common.config.bad_guard": {
        "zh": "配置文件里的 guard 必须是对象：%(value)r（%(path)s）",
        "en": "Config guard must be an object: %(value)r (%(path)s)"},
    "common.config.bad_rules": {
        "zh": "配置文件里的 rules 必须是对象：%(path)s",
        "en": "Config rules must be an object: %(path)s"},
    "common.config.bad_rule_level": {
        "zh": "配置文件里规则 %(rule)s 的级别 %(level)r 非法（只能是 error / warning / off）：%(path)s",
        "en": "Config rule %(rule)s has an invalid level %(level)r (allowed: error / warning / off): %(path)s"},
    "common.config.bad_limits": {
        "zh": "配置文件里的 limits 必须是对象：%(path)s",
        "en": "Config limits must be an object: %(path)s"},
    "common.config.bad_limit_value": {
        "zh": "配置文件里 limits.%(limit)s 必须是正整数：%(value)r（%(path)s）",
        "en": "Config limits.%(limit)s must be a positive integer: %(value)r (%(path)s)"},

    # ---- doc_symbols：规则表校验 ----
    "symbols.rule.not_object": {
        "zh": "%(where)s：必须是 JSON 对象",
        "en": "%(where)s: must be a JSON object"},
    "symbols.rule.missing_doc": {
        "zh": "%(where)s：缺少字符串字段 doc",
        "en": "%(where)s: missing string field doc"},
    "symbols.rule.bad_symbols": {
        "zh": "%(where)s：symbols 必须是列表",
        "en": "%(where)s: symbols must be a list"},
    "symbols.rule.group_where": {
        "zh": "规则表第 %(index)d 组",
        "en": "Rule table group #%(index)d"},
    "symbols.rule.symbol_where": {
        "zh": "规则表第 %(index)d 个符号（%(name)s）",
        "en": "Rule table symbol #%(index)d (%(name)s)"},
    "symbols.rule.symbol_not_object": {
        "zh": "规则表第 %(index)d 个符号（?）：必须是 JSON 对象",
        "en": "Rule table symbol #%(index)d (?): must be a JSON object"},
    "symbols.rule.missing_name": {
        "zh": "%(where)s：缺少字符串字段 name",
        "en": "%(where)s: missing string field name"},
    "symbols.rule.missing_type": {
        "zh": "%(where)s：缺少字符串字段 type",
        "en": "%(where)s: missing string field type"},
    "symbols.rule.unknown_type": {
        "zh": "%(where)s：未知的类型 %(type)r",
        "en": "%(where)s: unknown type %(type)r"},
    "symbols.rule.regex_missing_pattern": {
        "zh": "%(where)s：regex 类型缺少字符串字段 pattern",
        "en": "%(where)s: regex type is missing the string field pattern"},
    "symbols.rule.bad_field_name": {
        "zh": "%(where)s：%(type)s 类型的 name 必须写成「结构体名.字段名」，两段都不能为空",
        "en": "%(where)s: %(type)s type name must be \"Struct.field\"; neither part may be empty"},
    "symbols.rule.missing_file": {
        "zh": "%(where)s：缺少字符串字段 file",
        "en": "%(where)s: missing string field file"},
    "symbols.rule.file_missing": {
        "zh": "规则文件不存在：%(path)s",
        "en": "Rule file does not exist: %(path)s"},
    "symbols.rule.file_unreadable": {
        "zh": "规则文件无法读取：%(path)s（%(error)s）",
        "en": "Rule file cannot be read: %(path)s (%(error)s)"},
    "symbols.rule.file_not_utf8": {
        "zh": "规则文件不是 UTF-8 编码：%(path)s（%(error)s）",
        "en": "Rule file is not UTF-8: %(path)s (%(error)s)"},
    "symbols.rule.file_bad_json": {
        "zh": "规则文件不是合法 JSON：%(path)s（%(error)s）",
        "en": "Rule file is not valid JSON: %(path)s (%(error)s)"},
    "symbols.rule.file_top_level": {
        "zh": "规则文件顶层必须是 JSON 对象：%(path)s",
        "en": "Rule file top level must be a JSON object: %(path)s"},
    "symbols.rule.file_rules_not_list": {
        "zh": "规则文件里的 rules 必须是列表：%(path)s",
        "en": "Rule file rules must be a list: %(path)s"},

    # ---- doc_symbols：单条符号检查 ----
    "symbols.check.missing_pattern": {
        "zh": "符号 %(name)s（regex）缺少字符串字段 pattern",
        "en": "Symbol %(name)s (regex) is missing the string field pattern"},
    "symbols.check.bad_pattern": {
        "zh": "符号 %(name)s（regex）的 pattern 不是合法正则：%(error)s",
        "en": "Symbol %(name)s (regex) pattern is not a valid regex: %(error)s"},
    "symbols.check.doc_symbol_not_object": {
        "zh": "文档 %(doc)s 的符号规则必须是 JSON 对象：%(symbol)r",
        "en": "Symbol rule for document %(doc)s must be a JSON object: %(symbol)r"},
    "symbols.check.doc_symbol_missing_name": {
        "zh": "文档 %(doc)s 的符号规则缺少字符串字段 name：%(symbol)r",
        "en": "Symbol rule for document %(doc)s is missing the string field name: %(symbol)r"},
    "symbols.check.doc_symbol_missing_type": {
        "zh": "文档 %(doc)s 的符号 %(name)s 缺少字符串字段 type",
        "en": "Symbol %(name)s in document %(doc)s is missing the string field type"},
    "symbols.check.doc_symbol_missing_file": {
        "zh": "文档 %(doc)s 的符号 %(name)s 缺少字符串字段 file",
        "en": "Symbol %(name)s in document %(doc)s is missing the string field file"},
    "symbols.check.doc_symbol_unknown_type": {
        "zh": "文档 %(doc)s 的符号 %(name)s 使用了未知类型：%(type)r",
        "en": "Symbol %(name)s in document %(doc)s uses an unknown type: %(type)r"},

    # ---- doc_symbols：结果与报告 ----
    "symbols.result.example": {"zh": "示例条目，不检查", "en": "Example entry; not checked"},
    "symbols.result.file_exists": {"zh": "文件存在", "en": "File exists"},
    "symbols.result.file_missing": {
        "zh": "文件不存在：%(file)s（文件已移动？）",
        "en": "File does not exist: %(file)s (moved?)"},
    "symbols.result.source_unreadable": {
        "zh": "源文件存在但无法读取：%(file)s",
        "en": "Source file exists but cannot be read: %(file)s"},
    "symbols.result.source_missing": {
        "zh": "源文件不存在：%(file)s（文件已移动？）",
        "en": "Source file does not exist: %(file)s (moved?)"},
    "symbols.result.not_found": {
        "zh": "源文件里没有找到%(label)s：%(name)s（%(file)s）",
        "en": "Cannot find %(label)s in source file: %(name)s (%(file)s)"},
    "symbols.result.found": {"zh": "找到%(label)s", "en": "Found %(label)s"},
    "symbols.report.summary": {
        "zh": "汇总：%(passed)d PASS / %(failed)d FAIL / %(skipped)d SKIP",
        "en": "Summary: %(passed)d PASS / %(failed)d FAIL / %(skipped)d SKIP"},
    "symbols.report.doc": {"zh": "文档：%(doc)s", "en": "Document: %(doc)s"},
    "symbols.cli.no_rules": {
        "zh": "没有规则表：%(path)s（跳过符号检查）",
        "en": "No rule file: %(path)s (skipping symbol checks)"},
    "symbols.cli.empty_rules": {
        "zh": "规则表为空，没有要检查的符号",
        "en": "Rule table is empty; nothing to check"},
    "symbols.cli.json_write_failed": {
        "zh": "JSON 结果写入失败：%(error)s",
        "en": "Failed to write JSON result: %(error)s"},
    "symbols.cli.description": {
        "zh": "doc-kit 符号存在性检查",
        "en": "doc-kit symbol existence checks"},
    "symbols.cli.root_help": {
        "zh": "项目根目录（默认当前目录）",
        "en": "Project root (default: current directory)"},
    "symbols.cli.rules_help": {
        "zh": "规则表路径（默认 <项目根>/tools/doc_kit/doc_symbols.json）",
        "en": "Rule file path (default: <project>/tools/doc_kit/doc_symbols.json)"},
    "symbols.cli.json_help": {
        "zh": "把结果写成 JSON 到这个路径（不给就不写文件）",
        "en": "Write results as JSON to this path (no file unless given)"},
    "symbols.cli.quiet_help": {
        "zh": "只输出最后的汇总行",
        "en": "Print only the summary line"},

    # ---- doc_symbols：类型说明 ----
    "symbols.type.file": {"zh": "文件", "en": "file"},
    "symbols.type.class": {"zh": "类", "en": "class"},
    "symbols.type.struct": {"zh": "结构体", "en": "struct"},
    "symbols.type.function": {"zh": "函数", "en": "function"},
    "symbols.type.field": {"zh": "字段", "en": "field"},
    "symbols.type.field_func": {"zh": "函数指针字段", "en": "function-pointer field"},
    "symbols.type.variable": {"zh": "变量", "en": "variable"},
    "symbols.type.macro": {"zh": "宏", "en": "macro"},
    "symbols.type.enum": {"zh": "枚举", "en": "enum"},
    "symbols.type.regex": {"zh": "正则匹配", "en": "regex match"},

    # ---- doc_lint：规则名称 ----
    "lint.rule.D01": {"zh": "文档头元信息", "en": "Document header metadata"},
    "lint.rule.S01": {"zh": "骨架完整性", "en": "Skeleton completeness"},
    "lint.rule.S02": {"zh": "经验记忆必备四章", "en": "Experience memory required chapters"},
    "lint.rule.S03": {"zh": "进度记忆三章与顺序", "en": "Progress memory chapters and order"},
    "lint.rule.I01": {"zh": "索引可达性", "en": "Index reachability"},
    "lint.rule.I02": {"zh": "索引体量预算", "en": "Index size budget"},
    "lint.rule.L01": {"zh": "相对链接目标存在", "en": "Relative link target exists"},
    "lint.rule.L02": {"zh": "锚点可解析", "en": "Anchor resolves"},
    "lint.rule.M01": {"zh": "经验条目格式", "en": "Experience entry format"},
    "lint.rule.M02": {"zh": "经验条目带判据", "en": "Experience entry has criteria"},
    "lint.rule.M03": {"zh": "章节 ↔ 目录索引同步", "en": "Chapters synced with contents"},
    "lint.rule.M04": {"zh": "路由表可解析", "en": "Routing table parses"},
    "lint.rule.M05": {"zh": "进度条目与编号", "en": "Progress entries and numbers"},
    "lint.rule.M06": {"zh": "已执行条数", "en": "Completed entry count"},
    "lint.rule.M07": {"zh": "单条进度体量", "en": "Single progress entry size"},
    "lint.rule.M08": {"zh": "经验记忆体量", "en": "Experience memory size"},
    "lint.rule.M09": {"zh": "草稿本不入库", "en": "Scratchpad not tracked"},
    "lint.rule.C01": {"zh": "检查文档编号唯一", "en": "Review issue ids unique"},
    "lint.rule.C02": {"zh": "决策项引用有效", "en": "Decision references valid"},
    "lint.rule.T01": {"zh": "模板占位符残留", "en": "Template placeholders left"},

    # ---- doc_lint：规则消息 ----
    "lint.read.message": {
        "zh": "文件无法按 UTF-8 解码，已跳过检查",
        "en": "File cannot be decoded as UTF-8; skipped"},
    "lint.i01.unreachable": {
        "zh": "没有从 index.md 链接到本文档",
        "en": "This document is not linked from index.md"},
    "lint.l01.unbracketed": {
        "zh": "链接目标含空格且没有用尖括号包起来：请写成 `<路径 含空格>` 或把空格写成 %%20：%(raw)s",
        "en": "Link target contains spaces but is not wrapped in angle brackets; write `<path with spaces>` or encode spaces as %%20: %(raw)s"},
    "lint.l01.missing": {
        "zh": "相对链接目标不存在：%(path)s",
        "en": "Relative link target does not exist: %(path)s"},
    "lint.l02.bad_anchor": {
        "zh": "锚点无法解析：%(anchor)s",
        "en": "Anchor cannot be resolved: %(anchor)s"},
    "lint.m01.bad_entry": {
        "zh": "主题章节「%(title)s」的条目必须以「- YYYY-MM-DD：」开头",
        "en": "Entries under topic chapter \"%(title)s\" must start with \"- YYYY-MM-DD:\""},
    "lint.m02.missing_criteria": {
        "zh": "经验条目缺少判据（含缩进续行在内都没有判据关键词）",
        "en": "Experience entry has no criteria (no criteria keyword in the entry or its continuation lines)"},
    "lint.m03.missing_index": {
        "zh": "主题章节「%(title)s」没有在目录索引里登记锚点链接 #%(slug)s",
        "en": "Topic chapter \"%(title)s\" has no anchor link #%(slug)s in the contents section"},
    "lint.m04.bad_route_row": {
        "zh": "路由表这一行没有任何单元格能匹配到现有二级章节",
        "en": "No cell in this routing row matches an existing level-2 chapter"},
    "lint.m05.duplicate": {
        "zh": "进度条目编号 %(number)d 重复",
        "en": "Duplicate progress entry number %(number)d"},
    "lint.m05.increasing": {
        "zh": "进度条目编号 %(number)d 比上一条 %(previous)d 大，应按从大到小排列",
        "en": "Progress entry number %(number)d is greater than the previous %(previous)d; order should be descending"},
    "lint.m05.old_format": {
        "zh": "进度条目使用了旧写法，应写成「- 编号（日期）」",
        "en": "Progress entry uses the legacy format; write \"- number (date)\""},
    "lint.m06.too_many": {
        "zh": "「已执行」有 %(count)d 条，超过 %(limit)d 条上限；请把较早的条目删除或归档",
        "en": "The completed section has %(count)d entries, over the limit of %(limit)d; delete or archive older entries"},
    "lint.m07.too_long": {
        "zh": "进度条目 %(number)d 有 %(count)d 行，超过单条 %(limit)d 行的上限；细节应下沉到检查文档 / 任务文档",
        "en": "Progress entry %(number)d has %(count)d lines, over the limit of %(limit)d; move details to a review or task document"},
    "lint.m08.total_too_long": {
        "zh": "经验记忆全文 %(total)d 行，超过 %(limit)d 行上限",
        "en": "Experience memory has %(total)d lines, over the limit of %(limit)d"},
    "lint.m08.chapter_too_long": {
        "zh": "章节「%(title)s」正文 %(count)d 行，超过 %(limit)d 行上限",
        "en": "Chapter \"%(title)s\" has %(count)d lines, over the limit of %(limit)d"},
    "lint.m09.tracked": {
        "zh": "草稿本已被 git 跟踪，草稿本不应入库（请 `git rm --cached` 后加入 .gitignore）",
        "en": "The scratchpad is tracked by git; run `git rm --cached` and add it to .gitignore"},
    "lint.m09.not_ignored": {
        "zh": "草稿本没有被 .gitignore 忽略，存在被误提交的风险",
        "en": "The scratchpad is not ignored by .gitignore and may be committed by mistake"},
    "lint.c01.duplicate": {
        "zh": "问题编号 %(id)s 重复（首次出现在第 %(line)d 行）",
        "en": "Issue id %(id)s is duplicated (first seen on line %(line)d)"},
    "lint.c02.missing_ref": {
        "zh": "决策项引用了不存在的问题编号 %(id)s（本文档没有对应的三级标题）",
        "en": "Decision references missing issue id %(id)s (no matching level-3 heading in this document)"},
    "lint.s01.missing_required": {
        "zh": "缺少必需的骨架文档 %(path)s，请重跑安装器补建",
        "en": "Required skeleton document is missing: %(path)s; rerun the installer to create it"},
    "lint.s01.missing": {
        "zh": "缺少骨架文档 %(path)s，建议重跑安装器补建",
        "en": "Skeleton document is missing: %(path)s; rerun the installer to create it"},
    "lint.s02.missing_chapter": {
        "zh": "经验记忆缺少二级章节「%(chapter)s」",
        "en": "Experience memory is missing the level-2 chapter \"%(chapter)s\""},
    "lint.s03.missing_chapter": {
        "zh": "进度记忆缺少二级章节「%(chapter)s」",
        "en": "Progress memory is missing the level-2 chapter \"%(chapter)s\""},
    "lint.s03.bad_order": {
        "zh": "进度记忆的三章顺序应为「%(chapters)s」",
        "en": "Progress memory chapters should be in this order: %(chapters)s"},
    "lint.i02.long_lines": {
        "zh": "索引有 %(count)d 行超过 %(limit)d 字符（最长 %(longest)d 字符）",
        "en": "The index has %(count)d lines over %(limit)d characters (longest: %(longest)d)"},
    "lint.i02.too_large": {
        "zh": "索引全文 %(total)d 字符，超过预算 %(limit)d 字符",
        "en": "The index has %(total)d characters, over the budget of %(limit)d"},
    "lint.d01.missing_h1": {
        "zh": "文档头缺少一级标题（第一个非空行应为 `# 标题`）",
        "en": "Document header is missing a level-1 heading (the first non-empty line should be `# Title`)"},
    "lint.d01.missing_date": {
        "zh": "文档头前 30 行缺少更新日期（YYYY-MM-DD）",
        "en": "Document header has no update date (YYYY-MM-DD) in the first 30 lines"},
    "lint.t01.placeholder": {
        "zh": "模板占位符残留：%(marker)s",
        "en": "Template placeholder left: %(marker)s"},

    # ---- doc_lint：命令行与报告 ----
    "lint.cli.description": {"zh": "doc-kit 文档自检", "en": "doc-kit document self-check"},
    "lint.cli.init_description": {"zh": "生成 doc-kit 的默认配置", "en": "Write the default doc-kit config"},
    "lint.cli.root_help": {"zh": "项目根目录（默认当前目录）", "en": "Project root (default: current directory)"},
    "lint.cli.config_help": {
        "zh": "配置文件路径（默认 <项目根>/tools/doc_kit/config.json）",
        "en": "Config file path (default: <project>/tools/doc_kit/config.json)"},
    "lint.cli.json_help": {"zh": "以 JSON 输出结果", "en": "Print results as JSON"},
    "lint.cli.only_help": {"zh": "只跑这些规则，规则号用逗号分隔", "en": "Run only these rules (comma-separated ids)"},
    "lint.cli.strict_help": {"zh": "有 warning 时也以退出码 1 结束", "en": "Exit 1 on warnings too"},
    "lint.cli.quiet_help": {
        "zh": "文本输出里不列出 warning 行（汇总照常计数）",
        "en": "Do not list warning lines in text output (still counted in the summary)"},
    "lint.cli.ignore_baseline_help": {"zh": "忽略基线，全部照报", "en": "Ignore the baseline and report everything"},
    "lint.cli.write_baseline_help": {
        "zh": "把当前发现写入基线，只打印基线路径后退出",
        "en": "Write current findings to the baseline, print its path, and exit"},
    "lint.cli.file_help": {
        "zh": "只检查给定文件（可重复，每次可给多个；相对路径按当前工作目录解释）",
        "en": "Check only the given files (repeatable; relative paths use the current directory)"},
    "lint.cli.staged_help": {"zh": "只检查 git 已暂存的文档", "en": "Check only staged documents"},
    "lint.cli.target_config_help": {
        "zh": "目标配置文件路径（默认 <项目根>/tools/doc_kit/config.json）",
        "en": "Target config file path (default: <project>/tools/doc_kit/config.json)"},
    "lint.cli.init_exists": {
        "zh": "配置文件已存在，不覆盖：%(path)s",
        "en": "Config file already exists; not overwritten: %(path)s"},
    "lint.cli.init_failed": {
        "zh": "配置文件写入失败：%(error)s",
        "en": "Failed to write config file: %(error)s"},
    "lint.cli.baseline_failed": {
        "zh": "基线文件写入失败：%(error)s",
        "en": "Failed to write baseline file: %(error)s"},
    "lint.cli.not_git": {
        "zh": "当前项目不在 git 仓库里，不能用 --staged",
        "en": "This project is not inside a git repository; --staged cannot be used"},
    "lint.cli.git_list_failed": {
        "zh": "无法获取 git 暂存列表：%(error)s",
        "en": "Failed to get the staged file list from git: %(error)s"},
    "lint.git.unavailable": {
        "zh": "git 命令不可用（退出码 127）",
        "en": "git is unavailable (exit code 127)"},
    "lint.git.inside_failed": {
        "zh": "git rev-parse --is-inside-work-tree 执行失败（退出码 %(code)d）：%(error)s",
        "en": "git rev-parse --is-inside-work-tree failed (exit code %(code)d): %(error)s"},
    "lint.git.toplevel_failed": {
        "zh": "git rev-parse --show-toplevel 执行失败（退出码 %(code)d）：%(error)s",
        "en": "git rev-parse --show-toplevel failed (exit code %(code)d): %(error)s"},
    "lint.git.toplevel_empty": {
        "zh": "git rev-parse --show-toplevel 没有输出仓库根目录",
        "en": "git rev-parse --show-toplevel printed no repository root"},
    "lint.git.diff_failed": {
        "zh": "git diff --cached 执行失败（退出码 %(code)d）：%(error)s",
        "en": "git diff --cached failed (exit code %(code)d): %(error)s"},
    "lint.cli.skip_outside": {
        "zh": "跳过不在文档根下的文件：%(path)s",
        "en": "Skipping file outside the documents root: %(path)s"},
    "lint.config.unknown_rule": {
        "zh": "配置里出现未知的规则号：%(id)s",
        "en": "Unknown rule id in config: %(id)s"},
    "lint.config.unknown_only": {
        "zh": "未知的规则号：%(id)s",
        "en": "Unknown rule id: %(id)s"},
    "lint.baseline.unreadable": {
        "zh": "基线文件无法读取，按没有基线继续：%(path)s（%(error)s）",
        "en": "Baseline file cannot be read; continuing without it: %(path)s (%(error)s)"},
    "lint.baseline.bad_format": {
        "zh": "基线文件格式不正确，按没有基线继续：%(path)s",
        "en": "Baseline file has an invalid format; continuing without it: %(path)s"},
    "hooks.session_start.first": {
        "zh": "[doc-kit] 恢复工作时先读进度记忆的「正在执行」：%(path)s",
        "en": "[doc-kit] When resuming, read the progress memory's \"In progress\" first: %(path)s"},
    "hooks.session_start.pointer": {
        "zh": "[doc-kit] 用户设定：%(memory)s「%(chapter)s」；当前任务：%(task)s",
        "en": "[doc-kit] User settings: %(memory)s \"%(chapter)s\"; current task: %(task)s"},
    "hooks.session_start.no_task": {"zh": "见进度记忆", "en": "see the progress memory"},
    "hooks.temp_reminder": {
        "zh": "[doc-kit] 本轮按临时任务处理：不更新进度记忆",
        "en": "[doc-kit] This turn is treated as a temporary task: the progress memory is not updated"},
    "hooks.context_reminder": {
        "zh": "[doc-kit] 用户提到上下文不足：先停下其他操作，把当前进度完整写入 %(path)s 的「正在执行」"
              "（当前任务、已完成与未完成步骤、待用户决策项、关注文件），写完再结束本轮",
        "en": "[doc-kit] The user says the context is running out: stop other work and write the "
              "current progress into \"In progress\" of %(path)s (current task, done and pending "
              "steps, decisions waiting for the user, files in focus), then end this turn"},
    "hooks.post_tool_prefix": {
        "zh": "[doc-kit] 文档自检发现问题，修掉后继续：\n",
        "en": "[doc-kit] The document self-check found problems; fix them before continuing:\n"},
    "hooks.new_doc_reminder": {
        "zh": "新文档还没登记到索引，请在 index.md（或所在目录的索引）加链接后继续",
        "en": "The new document is not linked from an index yet; add a link in index.md "
              "(or the index of its directory) before continuing"},
    "hooks.no_open_turns": {
        "zh": "[doc-kit] 当前没有开放的轮次",
        "en": "[doc-kit] There are no open turns"},
    "hooks.skip_once": {
        "zh": "[doc-kit] 已对 %(count)d 个开放轮次跳过进度守卫",
        "en": "[doc-kit] Skipped the progress guard for %(count)d open turn(s)"},
    "hooks.guard_on": {
        "zh": "[doc-kit] 已对 %(count)d 个开放轮次恢复进度守卫",
        "en": "[doc-kit] Re-enabled the progress guard for %(count)d open turn(s)"},
    "hooks.stop.header": {
        "zh": "[doc-kit] 本轮改了 %(count)d 个文件，还没有同步到进度记忆：",
        "en": "[doc-kit] This turn changed %(count)d file(s) that are not yet synced to the "
              "progress memory:"},
    "hooks.stop.more": {
        "zh": "  …（等 %(count)d 个）",
        "en": "  ... (%(count)d more)"},
    "hooks.stop.instructions": {
        "zh": "收尾前把本轮进展写入进度记忆：重写「正在执行」，在「已执行」顶部新增一条（可用 /doc-sync）。",
        "en": "Before finishing, write this turn's progress into the progress memory: rewrite "
              "\"In progress\" and add an entry at the top of \"Completed\" (/doc-sync can do it)."},
    "hooks.stop.temp_hint": {
        "zh": "用户已说明这是临时任务 → 执行 `%(python)s %(script)s skip-once` 后即可结束。",
        "en": "The user said this is a temporary task -> run `%(python)s %(script)s skip-once` "
              "to finish."},
    "hooks.stop.max_blocks": {
        "zh": "本轮有 %(count)d 个文件的改动没有同步到进度记忆",
        "en": "%(count)d file(s) changed this turn were not synced to the progress memory"},
    "hooks.pre_compact.paths": {
        "zh": "记忆文件：%(draft)s、%(progress)s、%(memory)s",
        "en": "Memory files: %(draft)s, %(progress)s, %(memory)s"},
    "hooks.python_cmd_required": {
        "zh": "python_cmd 不能为空；要使用 shell form 请传 None",
        "en": "python_cmd must not be empty; pass None to use the shell form"},
    "hooks.cli.usage": {
        "zh": "用法：python3 doc_hooks.py <子命令>；子命令：%(commands)s",
        "en": "Usage: python3 doc_hooks.py <subcommand>; subcommands: %(commands)s"},
    "lint.report.summary": {
        "zh": "汇总：%(errors)d error，%(warnings)d warning，%(suppressed)d 条被基线抑制",
        "en": "Summary: %(errors)d error, %(warnings)d warning, %(suppressed)d suppressed by baseline"},
}



def t(key: str, language: str = DEFAULT_LANGUAGE, **kwargs) -> str:
    """按语言取一条消息，并用命名参数渲染。

    参数：key      —— 消息键；不存在时抛 KeyError（不能静默返回空串）
    参数：language —— 语言代码；不在 LANGUAGES 里时回落 DEFAULT_LANGUAGE
    参数：kwargs   —— 模板的命名参数，对应 `%(name)s`
    返回：str，渲染后的消息；没有 kwargs 时返回模板原文
    """
    values = MESSAGES[key]
    if language not in LANGUAGES:
        language = DEFAULT_LANGUAGE
    template = values[language]
    return template % kwargs if kwargs else template
