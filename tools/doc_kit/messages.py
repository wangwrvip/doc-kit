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
