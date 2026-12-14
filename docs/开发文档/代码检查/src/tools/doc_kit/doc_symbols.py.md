# tools/doc_kit/doc_symbols.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`tools/doc_kit/doc_symbols.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与符号检查测试；记录 3 个低等问题；后续已修复（见文末） |

## 检查范围

覆盖规则表加载与校验、源文件路径解析与解码、简单类型 / 字段类型 / 变量 / 函数 / 宏 /
枚举的正则匹配、失败消息、命令行退出码与 JSON 输出。不覆盖文档侧的符号声明方式与
`doc_common` 的配置读取。

## 检查方法

- 通读 `tools/doc_kit/doc_symbols.py`，对照 G1–G8 与项目 Python 约束。
- 运行 `python3 -m unittest tests.test_symbols -v`（全部通过）。
- 运行 `python3 tools/doc_kit/doc_symbols.py`（当前规则表为空，输出「没有要检查的符号」）。
- 重点核对：规则表非法结构的错误定位、源文件解码、正则边界、CLI 与库职责分离、
  `--json-out` 的写文件行为。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

（无）

## 低

### L1 `_source_path()` 不限制源文件在项目内（低）【已修复】

- 位置：`tools/doc_kit/doc_symbols.py:109-122`，`_source_path()`。
- 现象：绝对路径原样使用，相对路径只做 `to_posix` 与拼接，没有检查结果是否仍在项目根
  之下。规则表来自项目自己，通常可信；但误写 `../../` 会读到项目外的文件。
- 影响：只读工具，不会写项目外文件；最坏情况是按外部文件的内容给出符号检查结果。
- 建议：用 `doc_common.rel_posix` 校验解析结果在项目根内，越界时按规则错误报出。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L2 `_write_json()` 不是原子写（低）【已修复】

- 位置：`tools/doc_kit/doc_symbols.py:633-656`，`_write_json()`。
- 现象：直接 `open(path, "w")` 写 JSON；写到一半崩溃会留下截断文件，读者可能解析到
  半个对象。套件其他写文件路径（状态、进度）都用临时文件 + `os.replace`。
- 影响：`--json-out` 的消费者可能读到损坏 JSON；概率低。
- 建议：复用 `doc_flow.write_text_atomic` 的思路，先写同目录临时文件再替换。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L3 解码失败回落到 Latin-1，可能产生误导性结果（低）【已修复】

- 位置：`tools/doc_kit/doc_symbols.py:124-152`，`read_source()`。
- 现象：UTF-8 / GBK 都失败后用 Latin-1 兜底，Latin-1 几乎不会失败，于是一个未知编码的
  源文件会被解成乱码继续匹配，而不是报「读不出」。
- 影响：符号检查可能给出 pass / fail，但依据的是错误解码的文本；用户难以发现。
- 建议：Latin-1 兜底时输出一条 warning，或在规则里允许显式指定编码。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

（无。本轮只记录，未改代码；修复后需复跑 `tests/test_symbols.py` 与 `doc_lint`。）

## 已核实可接受（不列为问题）

- 规则表非法结构抛 `RuleError`，消息带下标与字段名；CLI 把它转成退出码 2。
- 符号正则编译失败被捕获并转成规则错误，不会让脚本崩溃。
- 源文件不存在与存在但读不出给出不同失败消息，便于定位。
- `--json-out` 未给出时不写任何文件；`--json` 只影响标准输出。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | 源文件越界拒绝；`TestLowFindings.test_source_outside_project_is_rejected` |
| L2 | _write_json 原子写；`TestLowFindings.test_json_write_is_atomic` |
| L3 | 去掉 Latin-1 兜底；`TestLowFindings.test_invalid_utf8_and_gbk_is_unreadable` |

## 复核 nit（2026-12-14）

### N1 Latin-1 注释与文档未同步（低）【已修复】

- 位置：`tools/doc_kit/doc_symbols.py:7`、`:53-54`、`:155`，以及
  `详细设计/doc_symbols/README.md` 的编码顺序说明。
- 现象：代码已去掉 Latin-1 兜底，注释和设计文档仍写着 UTF-8→GBK→Latin-1。
- 用户决策：已修复。统一改为「UTF-8（含 BOM）→ GBK；都失败按读不出处理」。

### N2 `_write_json` 固定 `.tmp` 文件名有并发风险（低）【已修复】

- 位置：`tools/doc_kit/doc_symbols.py:666`，`_write_json()`。
- 现象：固定 `path + ".tmp"` 会被并发写同一路径的进程共享，可能互相覆盖或删除，也会
  破坏用户已有的同名 `.tmp` 文件。
- 用户决策：已修复。改用 `tempfile.mkstemp()` 在同目录创建唯一临时文件；回归用例
  `TestLowFindings.test_json_write_does_not_clobber_existing_tmp`。

