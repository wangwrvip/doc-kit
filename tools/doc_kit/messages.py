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
