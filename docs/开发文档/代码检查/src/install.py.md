# install.py 模块代码检查

检查日期：2026-12-14
检查依据：`docs/开发文档/代码检查/index.md`、`docs/开发文档/规范/代码规范.md`
检查文件：`install.py`

## 状态日志

| 日期 | 状态 | 说明 |
| --- | --- | --- |
| 2026-12-14 | 已完成 | 首轮通读与安装 / 升级 / 自举测试；记录 2 个低等问题；后续已修复（见文末） |
| 2026-12-16 | 已完成 | TASK-020 复核：升级检测冗余视图并提示 compact；无新增问题 |

## 检查范围

覆盖受管块（渲染、拆分、upsert、移除）、AGENTS.md / CLAUDE.md 升级、gitignore、模板
渲染、settings 读取与钩子合并、安全目标路径、文件处置、清单与哈希、卸载、自举，以及
1.1.0→1.1.1 根索引迁移。不覆盖 `doc_common` 的配置校验与 `doc_symbols` 的规则检查。

## 检查方法

- 通读 `install.py`，对照 G1–G8 与项目 Python 约束。
- 运行 `python3 -m unittest tests.test_install tests.test_bootstrap -v`（全部通过）。
- 运行 `python3 install.py --target . --dry-run`（自举计划只登记哈希）。
- 重点核对：受管块成对性、项目内容保留、`_safe_target_path` 的符号链接逃逸、原子写、
  清单哈希、钩子设置的第三方条目、升级迁移的幂等与只增不改。

## 当前结论

无高 / 中严重度问题；所有低等问题已修复并加回归用例。

## 中

（无）

## 低

### L1 迁移用子串判断是否已有需求分析链接（低）【已修复】

- 位置：`install.py:2498`，`run_install()` 的升级迁移。
- 现象：`requirement_rel not in root_index_text` 只认 `需求分析/index.md` 这个精确
  字符串。若项目写成 `./需求分析/index.md`、带锚点的链接，或只链接 `需求分析/`
  目录，迁移会认为缺少链接并再追加一段。
- 影响：根索引可能出现重复的「需求分析」小节；内容无害，但不够干净。
- 建议：用链接解析（`doc_lint.iter_links` + 目标归一化）判断，或检查是否已有同名
  二级标题。
- 用户决策：已修复（见文末「低问题修复记录」）。

### L2 迁移追加的章节标题按配置语言，而不是索引实际语言（低）【已修复】

- 位置：`install.py:2522-2528`，配合 `messages.install.migrate.requirement_block`。
- 现象：标题与链接文案由 `language` 决定（配置里的 zh / en）。如果项目配置是中文、
  根索引却用英文写，迁移会插入一段中文标题。
- 影响：索引出现中英混排；功能不受影响。
- 建议：按根索引现有内容的语言选择文案，或只追加一行链接、不加标题。
- 用户决策：已修复（见文末「低问题修复记录」）。

## 修复轮复检

（无。本轮只记录，未改代码；修复后需复跑 `tests/test_install.py`、
`tests/test_bootstrap.py` 与 `doc_lint`。）

## 已核实可接受（不列为问题）

- `_safe_target_path` 拒绝祖先目录经符号链接逃出目标；叶子是符号链接时 `os.replace`
  替换链接本身，不会写穿。
- `decide_file_action` 对清单未登记、项目改过的文件一律 keep；`--force` 才覆盖。
- 所有写文件走 `write_text_atomic` / `_replace_file_bytes`，失败不会留下半截文件。
- 升级只替换套件受管块与未改过的套件文件；预设章节只删仍是原文的部分。
- 自举（target == source）只登记哈希，不重写套件自有文件。

## 低问题修复记录（2026-12-14）

| 编号 | 处理与回归 |
| --- | --- |
| L1 | 迁移按链接解析；`TestUpgradeAddsRequirementIndexLink.test_url_encoded_requirement_link_is_recognized` |
| L2 | 迁移标题按索引语言；`TestUpgradeAddsRequirementIndexLink.test_english_index_gets_english_heading` |

## 复核 nit（2026-12-14）

### N1 迁移语言按任意 CJK 判断（低）【已修复】

- 位置：`install.py:2236-2244`，`_migration_language()`。
- 现象：只要根索引含任意中文（例如英文项目名 `中文名`）就追加中文标题，即使项目配置
  是 `--language en`。
- 用户决策：已修复。英文项目恒用英文标题；中文项目才按根索引内容判断；回归用例
  `TestUpgradeAddsRequirementIndexLink.test_english_config_keeps_english_heading_even_with_cjk_name`。

## 复核记录（2026-12-16，TASK-020 / REQ-003）

- 范围：`_legacy_task_artifacts()` 返回三元组并统计新格式索引的冗余视图数；
  `_print_legacy_hint()` 增加「运行 `flow task compact`」提示。
- 核对：旧索引模板仍只提示 `migrate-index`，避免双提示；新格式索引含视图时只提示
  compact；导入 `doc_flow` 失败按 0 处理，升级不中断；不改写用户索引。
- 回归：`python3 -m unittest tests.test_install tests.test_bootstrap -v` 通过；全量
  721 通过 / 2 跳过。
- 结论：无新增高 / 中 / 低问题。

