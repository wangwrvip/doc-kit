# doc-kit v1.0 A4（诊断与清理）实施计划

> **执行方式**：Native。A4 是任务 6 的第四阶段。

**目标**：`doc-kit doctor` / `doc-kit status` 可只读诊断项目；升级支持遗留文件
`--prune`、预设正文移除、`--dry-run --json`、显式 `--migrate-docs-root`；
新增 `doc-triage` skill。

**设计依据**：`docs/superpowers/specs/2026-12-10-doc-kit-general-release-design.md`
§6、§7、§13 的 A4 与 §14 补充项。

## 约束

- doctor / status 只读，不改文件；退出码 0 正常 / 1 警告 / 2 错误。
- 清理只删「内容仍等于清单哈希」的遗留文件；项目改过的一律保留并警告。
- 预设章节只在正文仍逐字等于预设原文时移除；改过的保留并提示 `doc-init`。
- 新开关默认关闭：`--json` 只配合 `--dry-run`；`--migrate-docs-root` 必须显式给。
- 所有输出按项目语言取词；中文文案不变。

## Task 1：清单记录安装时间与 status

- 安装完成时写入 `installed_at`（UTC ISO 8601）。
- `run_status(argv)`：版本、文档根、语言、钩子开关与设置文件、安装时间、
  遗留文件、被项目改过的套件文件数。
- `doc-kit status` 与 `python3 install.py status` 等价；消息进 `messages.py`。

## Task 2：doctor 七项检查

- 检查 Python、套件源完整、清单可读与哈希格式、config 与清单一致、钩子条目
  与 selftest、骨架缺失、版本一致。
- 每项输出「正常 / 警告 / 错误 + 修复建议」；汇总决定退出码。

## Task 3：升级清理语义

- 遗留文件默认保留并列出；`--prune` 删除未改过的，改过的警告保留。
- 预设从 `--preset` 中移除时，删除 AGENTS 约定区里仍是预设原文的章节；
  改过的保留并提示 `doc-init`；动作名「清理」「移除」。
- `--dry-run --json` 输出动作表 JSON。

## Task 4：docs_root 显式迁移

- `--migrate-docs-root` 允许升级时改变文档根：新根已存在则中止；否则移动
  旧根整棵目录、更新 config 与清单，动作名「迁移」。
- 未给该开关时保持 A2 行为（文档根不一致即中止）。

## Task 5：`doc-triage` skill

- 中英两份；流程：收集 lint 发现 → 分类（修 / 接受 / 基线）→ 基线只收
  存量、逐条写理由 → 不替用户决定业务取舍。
- `SKILLS` 扩为 9；自举副本、快照与结构测试同步。

## 验收

- 全量 `unittest` 通过、`doc_lint` 0/0。
- doctor 三种退出码、status 摘要、prune、预设移除、docs_root 迁移均有用例。
- 自举仍为零重写；回填任务 6 与进度记忆。
