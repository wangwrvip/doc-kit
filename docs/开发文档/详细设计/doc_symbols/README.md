# doc_symbols 模块详细设计

更新日期：2026-12-11

## 模块概述

`tools/doc_kit/doc_symbols.py` 按外置规则表核对文档声明的符号在源文件中是否存在。
规则表默认是 `tools/doc_kit/doc_symbols.json`，每条符号写明名称、类型、源文件与可选
匹配方式；脚本逐条产出 `PASS` / `FAIL` / `SKIP`，供文档与实现「名字对不上」时兜底。

## 职责与边界

负责：

- 校验规则文件结构：顶层分组、每组的 `doc` / `symbols`、每条符号的 `name` / `type` /
  `file`，以及 `regex`、`field`、`field_func` 的附加字段。
- 支持 `file`、`class`、`struct`、`function`、`field`、`field_func`、`variable`、
  `macro`、`enum`、`regex`、`example` 十一种类型；`example` 不检查，直接计 SKIP。
- 按 UTF-8（含 BOM）→ GBK 解码源文件；都失败按「读不出」处理，并缓存已读文件。
- 生成人读报告，或用 `--json-out` 写机器结果。

不负责：

- 不修改源文件或文档；唯一写入口是显式给出的 `--json-out`。
- 不判断符号语义是否正确，只判断声明的位置能否找到。
- 不维护规则表内容；规则表由项目按实际代码填写。

## 接口定义

```text
int main(argv=None)
  参数：[--root DIR] [--rules FILE] [--json-out FILE] [--quiet]
  返回：0 全部 PASS / SKIP；1 有 FAIL 或规则文件有问题；2 用法或输出文件错误

dict load_rules(path, language="zh")
  参数：规则文件路径与报告语言
  返回：校验后的规则字典
  抛出：RuleError —— 顶层结构、分组或符号字段不合法

str | None read_source(project_root, rel)
  参数：项目根与源文件相对路径
  返回：解码后的正文；文件不存在或读不出时返回 None

list[dict] check(project_root, rules, cache=None, language="zh")
  参数：项目根、规则字典、可选的已读缓存、语言
  返回：[{doc, name, type, status, file, line, message}] 形式的结果列表

str format_report(results, quiet=False, language="zh")
  参数：检查结果与是否只输出摘要
  返回：人读报告文本
```

## 数据结构

规则文件顶层是 `{"groups": [...]}`；每组包含：

| 字段 | 含义 |
| --- | --- |
| `doc` | 声明这些符号的文档路径（相对项目根） |
| `symbols` | 符号列表；每项含 `name`、`type`、`file` |

符号的 `type` 决定匹配函数：`class` / `struct` / `function` / `macro` / `enum` 按语言
关键字定位；`field` / `field_func` 需在结构体上下文中查找；`variable` 按声明行匹配；
`regex` 用规则里给出的正则；`example` 跳过。

## 流程

```text
main
  ├─ 解析参数 → load_rules 校验规则表
  ├─ 对每个分组、每条符号：read_source（带缓存）→ 按 type 选匹配函数
  ├─ 命中记 PASS 并记行号；未命中记 FAIL；example 记 SKIP
  ├─ format_report 输出；--json-out 时另写 JSON
  └─ 有 FAIL 或规则错误 → 退出 1
```

## 依赖

- Python 标准库：`argparse`、`json`、`os`、`re`、`sys`。
- 同目录：`doc_common`（路径与配置约定）、`messages.t`（错误与类型标签）。
- 以脚本方式运行时设置 `sys.dont_write_bytecode = True`，不在目标项目里留 `.pyc`。

## 测试要点

- 十一种类型的命中与未命中；`field` / `field_func` 的结构体上下文边界。
- 规则文件结构错误、未知类型、坏正则都转成 `RuleError` 与退出码 1。
- 源文件编码顺序：UTF-8 BOM、GBK；都失败按「读不出」处理；缓存不重复读文件。
- `--json-out` 写不出去时退出 2；`--quiet` 只输出摘要。
- 用例：`tests/test_symbols.py`。

## 修改日志

| 日期 | 版本 | 说明 |
| --- | --- | --- |
| 2026-12-03 | 0.1.0 | 初版：规则表校验、十一类符号、人读 / JSON 报告 |
| 2026-12-11 | 1.1.0 | 补模块详细设计并纳入 `flow.modules` 映射 |
| 2026-12-14 | 1.1.2 | 源文件越界拒绝、原子 JSON、去掉 Latin-1 兜底 |
| 2026-12-14 | 1.1.3 | JSON 唯一临时文件；编码注释同步 |
