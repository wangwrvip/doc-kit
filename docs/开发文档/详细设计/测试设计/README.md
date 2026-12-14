# doc-kit-ref 测试设计

更新日期：2026-12-11

## 分层与目录

测试分三层，全部位于 `tests/`，不依赖第三方库：

- 单元测试：`tests/test_common.py`、`test_lint*.py`、`test_flow.py`、`test_hooks.py`、
  `test_messages.py`、`test_symbols.py`、`test_templates.py`、`test_i18n.py`，按模块
  白盒验证函数级行为。
- 集成测试：`tests/test_install.py`、`test_scenarios.py`、`test_bootstrap.py`、
  `test_cli.py`、`test_skills.py`、`test_docs.py`，用临时项目验证安装、升级、卸载、
  自举与 skill 文案之间的协作。
- 发布验收：`tests/test_community.py` 检查打包元数据与 sdist 文件清单；实际发布前
  另跑 `python3 -m build`，在全新虚拟环境里安装 wheel 并执行 `doc-kit init`。

本项目是纯 Python 命令行套件，没有上板测试。

## 编写顺序

先写单元测试锁定函数行为，再补集成测试覆盖模块协作，最后按风险排定发布验收；每层
先写失败用例，再写实现。跨平台的路径 / 编码 / 解释器探测问题优先补用例。

## 模块索引

| 模块 | 用例文档 | 状态 |
| --- | --- | --- |
| `install` | `tests/test_install.py`、`test_scenarios.py`、`test_bootstrap.py`、`test_cli.py` | 已通过 |
| `doc_common` | [用例/doc_common.md](用例/doc_common.md) | 已通过 |
| `doc_lint` | [用例/doc_lint.md](用例/doc_lint.md) | 已通过 |
| `doc_hooks` | [用例/doc_hooks.md](用例/doc_hooks.md) | 已通过 |
| `doc_flow` | [用例/doc_flow.md](用例/doc_flow.md) | 已通过 |
| `doc_symbols` | [用例/doc_symbols.md](用例/doc_symbols.md) | 已通过 |
| `messages` | `tests/test_messages.py`、`test_i18n.py` | 已通过 |

新增模块时按下面的写法补一行：

```text
| `<模块名>` | `<用例文档路径>` | <未开始 / 编写中 / 已通过> |
```

## 通过准则

- 全量 `python3 -m unittest discover -s tests` 通过；允许的跳过必须来自平台条件
  （如 Windows 专用路径），不能来自缺失依赖。
- `python3 tools/doc_kit/doc_lint.py` 为 0 error / 0 warning，
  `python3 tools/doc_kit/doc_symbols.py` 无 FAIL。
- 涉及安装、升级、打包的改动，必须在临时项目或全新虚拟环境里跑一遍端到端流程。
- 出现失败时先判断是否为预期失败；预期失败要有用例或文档说明，不能直接跳过。

## 执行入口

统一入口：

```sh
python3 -m unittest discover -s tests          # 全量
python3 -m unittest tests.test_flow -v         # 单个文件
python3 -m unittest tests.test_flow.TestCheck.test_strict_turns_warnings_into_errors -v
python3 tools/doc_kit/doc_lint.py              # 文档结构
python3 tools/doc_kit/doc_symbols.py           # 符号核对
```

执行结果与失败日志记录到 `测试记录/用例执行记录.md`、`测试记录/测试日志.md`，
阶段收尾时在 `测试记录/测试报告.md` 写阶段报告。
