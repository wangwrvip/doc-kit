# TASK-019 实施计划：精简 README 并补四档任务工作流

**Goal:** 精简中英文 README，只保留用户需要掌握的内容，并明确四档任务工作流（tweak / native / full / hotfix）。

**范围：** 只修改仓库根 `README.md`、`README.en.md`；不改应用代码。
**不包含：** 不改其他文档与实现；不涉及版本升级（纯文档改动）。

## 目标 / 范围 / 验收示例

- 目标：
  - README 只保留用户需要掌握的内容：是什么、安装/初始化、装了什么与常用 skill、开工到收尾流程（含四档任务工作流）、怎么关、升级卸载、已知限制。
  - 删除开发者向的冗长细节与过时描述，中英文内容保持对应。
- 范围：`README.md`、`README.en.md`。
- 验收示例：
  - `README.md` ≤ 250 行且保留 `tests/test_docs.py` 要求的 6 个固定小节与安装选项关键词；
  - `README.en.md` ≤ 300 行且包含四档任务工作流说明、列出全部 12 个 skill、与中文 README 互链；
  - `tests.test_community`、`tests.test_docs` 通过，`doc_lint.py` 0/0。

## 步骤

- [x] 登记 TASK-019（tweak 档位）并 flow start
- [x] 重写中文 README 为面向用户的精简版，补四档任务工作流
- [x] 重写英文 README 为对应的精简版
- [x] 运行 `tests.test_community`、`tests.test_docs`、`doc_lint.py` 验证
