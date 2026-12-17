# messages 模块详细设计

更新日期：2026-12-16

## 模块概述

`tools/doc_kit/messages.py` 是套件的双语运行时消息目录：安装器输出与错误、lint 规则
说明、符号检查结果、钩子注入文本、flow 提示都集中在这里。其它脚本只通过
`t(key, language, **kwargs)` 取词，不再各自写死中文或英文。

## 职责与边界

负责：

- 维护 `MESSAGES`：消息键到 `{"zh": 模板, "en": 模板}` 的映射，键按模块分段
  （`install` / `lint` / `hooks` / `symbols` / `flow` / `common`）。
- 提供 `t()`：按语言取模板并用 `%(name)s` 占位符渲染。
- 作为**唯一允许出现 CJK 运行时字符串**的模块（另有一处豁免是 `doc_common` 的中文
  剖面数据，由 allowlist 逐条列明）。

不负责：

- 不做文案排版、换行或终端宽度处理；调用方决定输出位置。
- 不读取配置文件；语言由调用方传入。
- 不翻译文档骨架；骨架在 `kit/docs/{zh,en}`。

## 接口定义

```text
str t(key, language="zh", **kwargs)
  参数：消息键、语言代码（"zh" / "en"）、模板占位符
  返回：渲染后的文本；无 kwargs 时原样返回模板
  抛出：KeyError —— 键不存在；KeyError / TypeError —— 占位符与 kwargs 不匹配
```

## 数据结构

| 名称 | 含义 |
| --- | --- |
| `LANGUAGES` | 支持的语言，`("zh", "en")`，与 `doc_common` 一致 |
| `DEFAULT_LANGUAGE` | 未指定或语言非法时的回落，当前为 `"zh"` |
| `MESSAGES` | 键 → `{"zh": ..., "en": ...}`；每个键两侧都必须是非空字符串 |

键的命名约定：`<模块>.<子段>.<用途>`，例如 `flow.hint.module_log`、`hooks.stop.flow_gaps`。
新增键必须同时给中英两版，测试逐项检查缺漏。

## 流程

```text
t(key, language, **kwargs)
  ├─ 语言不在 LANGUAGES → 回落 DEFAULT_LANGUAGE
  ├─ 取 MESSAGES[key][language]
  └─ 有 kwargs 时 template % kwargs，否则原样返回
```

## 依赖

- 只依赖 Python 内建能力，无同目录依赖；被 `doc_lint`、`doc_symbols`、`doc_hooks`、
  `doc_flow`、`install.py` 导入。
- 模块本身不产生 I/O，便于在测试里直接断言文案。

## 测试要点

- 每个键的 `zh` / `en` 都存在且非空；两侧占位符集合一致。
- 未知语言回落中文；`t()` 的占位符渲染与缺参行为。
- 运行时字符串扫描：除本模块与 allowlist 外，其它模块不得出现 CJK 文案。
- 用例：`tests/test_messages.py`、`tests/test_i18n.py`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-03 | 0.1.0 | 初版：双语消息目录与 `t()` |
| 2026-12-10 | 0.4.0 | 补齐英文文案与占位符一致性测试 |
| 2026-12-11 | 1.1.0 | 新增 flow 提示与 Stop 钩子缺口文案；补模块详细设计 |
| 2026-12-12 | 1.1.1 | 新增任务导航、追溯链、flow context 与经验指针文案 |
| 2026-12-14 | 1.1.2 | flow 校验消息、t() 错误带 key、重复键守护 |
| 2026-12-14 | 1.1.3 | flow 编号分隔符与模块校验文案 |
| 2026-12-14 | 1.2.0 | flow task 查询与迁移提示文案 |
| 2026-12-15 | 1.4.0 | flow progress/progress 档位检查提示、hotfix 与安装器菜单文案 |
| 2026-12-16 | 1.5.0 | 新增 flow task 位置/原行、compact 清理与安装器冗余视图提示文案 |
