# doc-kit v1.0 A2「英文资产与开关」实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让安装器支持 `--language zh|en`，补齐完整英文资产与双语消息，使中英两种安装都能通过同一套 lint；并加入 `doc-i18n` skill 与会话启动的「用户设定 + 当前任务」指针。

**Architecture:** 消息集中到 `tools/doc_kit/messages.py`，`t(key, language, **kwargs)` 是唯一取词入口；安装器把语言写进清单与 config，资产按 `kit/**/<lang>/` 取源；`doc_lint` / `doc_hooks` / `doc_symbols` 从配置语言取消息与剖面。英文资产按设计附录 A/B 的结构逐份补齐，双语完整性与源码级 CJK 扫描由用例守护。

**Tech Stack:** Python 3.8+ 标准库；unittest；现有 `tools/doc_kit/`、`install.py`、`kit/` 结构。

**Spec:** `docs/superpowers/specs/2026-12-10-doc-kit-general-release-design.md`（§4、§9、§13 A2、§14）

## Global Constraints

- 只依赖 Python 标准库，兼容 3.8+。
- 每个任务结束，`python3 -m unittest discover -s tests` 全过（新增用例使数字变大）、`python3 tools/doc_kit/doc_lint.py` 0 error / 0 warning。
- 中文行为零漂移：移到 `messages.py` 的中文文案与迁移前逐字相同；唯一有意的中文输出变化是 session-start 增加「用户设定 + 当前任务」一行。
- `messages.py` 是唯一允许含 CJK 运行时字符串的模块；`doc_common` 的中文剖面数据通过 allowlist 逐条豁免（每条写理由）。
- `--language` 默认 `zh`；无 `language` 记录的旧项目按中文处理。
- 升级切换语言只替换套件受管文件；项目已填写文档一个字节不动；docs_root 不因切换语言自动改变。
- 英文骨架的标题按设计附录 A 逐字使用；英文路径按附录 B；不得自行改名。
- 资产中不得出现来源项目专有值（HPM、STM32、IOTEG 等）；英文 skill 的 `description` 以 `Use when ...` 开头。
- 版本号是否升级由用户确认；本阶段不自行改 `VERSION`。

## Review Focus

1. **中文文案零漂移**：消息从代码常量搬进 `messages.py` 时，zh 的每个键值必须逐字不变；任何措辞变化都是缺陷。
2. **切换语言不碰项目内容**：升级 `--language en` 只替换清单登记过的套件文件；已填写的文档、约定区正文、CLAUDE 补充区不动。
3. **英文剖面与英文资产自洽**：英文项目用 `docs`、`memory/*.md`、`code-review/**` 等路径；M05 不把英文条目误判成旧写法；英文 lint 夹具无 error。
4. **CJK 扫描不能被放水**：allowlist 只允许中文剖面数据与确有必要的例外，每条有理由；扫描必须反向验证（删掉一条豁免后用例转红）。
5. **英文资产无中文残留**：`kit/**/en/**` 不得含 CJK；英文 skill 结构、行数、描述前缀与 zh 一致。
6. **wheel 完整**：`kit/**/en/**` 全部进 wheel；全新 venv 用 `doc-kit init --language en` 能装出可 lint 0/0 的英文项目。

---

### Task 1: 消息目录与取词 API

**Files:**
- Create: `tools/doc_kit/messages.py`
- Create: `tests/test_messages.py`

**Interfaces:**
- Produces:
  ```python
  LANGUAGES = ("zh", "en")
  DEFAULT_LANGUAGE = "zh"
  MESSAGES: dict[str, dict[str, str]]   # key -> {"zh": ..., "en": ...}
  def t(key: str, language: str = DEFAULT_LANGUAGE, **kwargs) -> str
  ```
- `t` 的规则：`language` 不在 `LANGUAGES` 时回落 zh；未知 key 抛 `KeyError`；带 kwargs 时用 `template % kwargs`（模板用 `%(name)s`），否则原样返回。

- [ ] **Step 1: 写失败测试**

```python
class TestMessages(unittest.TestCase):
    def test_every_key_has_both_languages(self):
        for key, values in messages.MESSAGES.items():
            for language in messages.LANGUAGES:
                self.assertIsInstance(values.get(language), str)
                self.assertTrue(values[language].strip(), key)

    def test_t_formats_named_placeholders(self):
        self.assertEqual(messages.t("test.greeting", "zh", name="世界"), "你好，世界")
        self.assertEqual(messages.t("test.greeting", "en", name="world"), "Hello, world")

    def test_unknown_language_falls_back_to_zh(self):
        self.assertEqual(messages.t("test.greeting", "fr", name="x"), "你好，x")

    def test_unknown_key_raises(self):
        with self.assertRaises(KeyError):
            messages.t("no.such.key", "zh")
```

- [ ] **Step 2: 运行确认失败**：`python3 -m unittest tests.test_messages -v` → `ModuleNotFoundError`。
- [ ] **Step 3: 实现 `messages.py`**：先只放 `test.greeting` 与 `t()`；模块 docstring 说明「唯一允许 CJK 的运行时模块」。
- [ ] **Step 4: 运行确认通过**；全量绿。
- [ ] **Step 5: 提交** `git commit -m "feat(messages): 双语消息目录与取词函数"`

---

### Task 2: `doc_common` 与 `doc_symbols` 消息迁移

**Files:**
- Modify: `tools/doc_kit/doc_common.py`
- Modify: `tools/doc_kit/doc_symbols.py`
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_common.py`、`tests/test_symbols.py`、`tests/test_messages.py`

**Interfaces:**
- `doc_common` 新增 `check_index` 剖面键：zh `代码检查/index.md`、en `code-review/index.md`；`install._check_index_rel` 改为读它。
- `doc_lint` 的中文常量改为从 `profile("zh")` 取值（保持名字与值不变）：
  `MEMORY_DOC`、`PROGRESS_DOC`、`DRAFT_DOC`、`D01_GLOBS`、`CHECK_DOC_GLOB`、
  `REQUIRED_MEMORY_CHAPTERS`、`ENTRY_RE`、`PROGRESS_ENTRY_RES`、`_PROGRESS_CHAPTERS`、`_REQUIRED_SKELETON`。
- `doc_common` / `doc_symbols` 的运行时消息全部改为 `t(...)`；语言来源：能拿到 config 时用
  `language_of(config)`，否则 `DEFAULT_LANGUAGE`。

- [ ] **Step 1: 写失败测试**
  - `test_profiles_have_check_index`：zh `代码检查/index.md`、en `code-review/index.md`，两语言键集合仍相同。
  - `test_common_messages_have_english`：`t("common.config.bad_json", "en", path="x")` 不含 CJK，含路径。
  - `test_symbols_messages_have_english`：规则错误与结果说明的 en 取词与 zh 不同且非空。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 实现**：逐条把中文消息搬进 `messages.py`（zh 原文逐字复制），调用处替换；`doc_lint` 常量改为剖面派生。
- [ ] **Step 4: 跑 `tests.test_common tests.test_symbols tests.test_lint` 与全量**；zh 断言应全部不变。
- [ ] **Step 5: 提交** `git commit -m "refactor(doc_common,doc_symbols): 消息迁移到双语目录，常量从剖面派生"`

---

### Task 3: `doc_lint` 消息迁移与英文 lint 用例

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_lint.py`、`tests/test_lint_en.py`（新建）

**Interfaces:**
- `LintContext` 新增 `def t(self, key, **kwargs) -> str`：等价 `messages.t(key, self.language, **kwargs)`。
- `RULE_TABLE` 的规则名、全部规则消息、CLI 用法 / 错误 / 报告表头改走 `t()`。
- `format_text(result, quiet_warnings=False, language=DEFAULT_LANGUAGE)`；CLI 传入配置语言。

- [ ] **Step 1: 写失败测试**
  - `TestEnglishProfile` 现有用例保持；新增断言：英文项目里 M01/L01/S01 的发现消息不含 CJK，且与 zh 消息不同。
  - `test_rule_names_have_both_languages`：20 条规则的名称在 `messages.MESSAGES` 里都有 zh/en。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 实现**：按规则号逐批替换（S→I→L→M→C→D→T），每批跑一次 `tests.test_lint`；错误消息中的固定中文（「错误」「警告」「汇总」等）也进消息目录。
- [ ] **Step 4: 跑 `tests.test_lint tests.test_lint_en` 与全量**。
- [ ] **Step 5: 提交** `git commit -m "refactor(doc_lint): 规则与 CLI 消息改用双语目录"`

---

### Task 4: `doc_hooks` 消息迁移与会话启动指针

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_hooks.py`

**Interfaces:**
- 现有中文常量保留为 zh 取值的兼容别名（`TEMP_REMINDER = t("hooks.temp_reminder", "zh")` 等），使用处改按配置语言取词。
- `_session_start` 在首行与摘要之间增加一行：
  ```text
  [doc-kit] 用户设定：<经验记忆相对路径>「用户设定」；当前任务：<任务文档相对路径或「见进度记忆」>
  ```
  任务文档路径从「正在执行」正文里匹配 `任务列表/tasks/*.md`（或英文 `tasks/*.md`）得到；找不到就写「见进度记忆」/「see progress memory」。

- [ ] **Step 1: 写失败测试**
  - 中文项目：session-start 输出第二行含 `用户设定` 与经验记忆路径；`TEMP_REMINDER` 内容不变。
  - 英文项目：第二行含 `User settings` 与 `memory/experience.md`，且 `In progress` 摘要仍能读到。
  - 进度正文含 `任务文档：docs/.../tasks/6.xxx.md` 时，第二行带该路径。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 实现**：消息迁移 + 指针；守卫提醒、post-tool 前缀、pre-compact 标签全部走消息目录。
- [ ] **Step 4: 跑 `tests.test_hooks` 与全量**。
- [ ] **Step 5: 提交** `git commit -m "feat(doc_hooks): 双语消息与会话启动指针"`

---

### Task 5: `install.py` 消息迁移与 `--language`

**Files:**
- Modify: `install.py`
- Modify: `tools/doc_kit/messages.py`
- Test: `tests/test_install.py`、`tests/test_cli.py`

**Interfaces:**
- `--language zh|en`（argparse choices，默认 None）。
- `resolve_options` 返回新增 `language`：命令行 → 清单 `language` → `DEFAULT_LANGUAGE`；非法值抛 `InstallerError`。
- 清单新增 `"language": language`；`merged_config(existing, docs_root, language)` 以该语言默认配置为底，
  合并后显式 `cfg["language"] = language`；docs_root 不因切换语言改变。
- `run_install` 的所有语言相关取值改用 `options["language"]`：`kit_owned_files(language=...)`、
  `missing_kit_files(language=...)`、`kit_source_path(..., language)`、`skeleton_files(language)`、
  `_check_index_rel(language)`、`build_conventions(..., language=...)`、
  `build_claude_skeleton(..., language=...)`、`_fill_preset_rules(..., language)`。
- 首次安装且未给 `--language`、在真实终端里时问一次「语言：中文 / English」（默认中文）；`--yes` 跳过、用 zh。
- 安装器全部输出 / 错误改走 `t(key, language)`；zh 文案逐字不变。

- [ ] **Step 1: 写失败测试**
  - `test_resolve_options_language_precedence`：CLI > 清单 > zh；非法值抛错。
  - `test_manifest_records_language`：`--language en` 后清单与 config 都是 en。
  - `test_merged_config_uses_requested_language`：zh 项目切 en 时 `language=en`、中文关键词换英文、docs_root 不变。
  - `test_chinese_output_is_unchanged`：默认安装的动作表与摘要文案与迁移前一致（用现有关键字断言）。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 实现**（先让 zh 路径全绿；en 资产在 Task 6~8 补齐）。
- [ ] **Step 4: 跑 `tests.test_install tests.test_cli` 与全量**。
- [ ] **Step 5: 提交** `git commit -m "feat(install): --language 开关、清单与 config 记录、双语消息"`

---

### Task 6: 英文 AGENTS / 约定 / CLAUDE 模板与预设

**Files:**
- Create: `kit/agents/en/core.md`
- Create: `kit/agents/en/conventions.md`
- Create: `kit/agents/en/CLAUDE.md.tmpl`
- Create: `kit/agents/en/gitignore.txt`
- Create: `kit/presets/c-cpp-embedded/en/{conventions.md,check-rules.md,claude-extra.md}`
- Create: `kit/presets/windows-powershell/en/conventions.md`
- Modify: `install.py`（`render_template` 增加 `{{PROJECT_NAME}}` / `{{DOCS_ROOT}}` 别名）
- Test: `tests/test_templates.py`

**Interfaces:**
- `render_template` 同时替换：`{{项目名}}` / `{{PROJECT_NAME}}` → 项目名，`{{文档根}}` / `{{DOCS_ROOT}}` → 文档根。
- 英文 AGENTS 核心保持 10 条规则、9 个二级章节与 zh 一一对应；英文标题由实现者翻译，但规则编号与顺序必须一致。
- 英文约定底稿七节：`Comment template` / `Code formatting` / `Build and test` / `Git commit format` / `Version and release notes` / `Platform rules` / `Temporary directories`，正文为 `<!-- TODO(doc-init) -->待填写` 的英文占位（`<!-- TODO(doc-init) -->To be filled`）。
- 英文 gitignore 正文对应英文文档根与记忆路径。

- [ ] **Step 1: 写失败测试**：`AGENTS_DIR` 改为按语言参数；断言 zh/en 四份文件同名；英文核心 10 条规则、9 章；英文约定七节且全为 TODO；en 预设文件集与 zh 相同；`render_template` 两套占位符都能替换。
- [ ] **Step 2: 确认失败**（en 文件不存在）。
- [ ] **Step 3: 写英文资产**；`kit/**/en` 不得含 CJK。
- [ ] **Step 4: 跑 `tests.test_templates` 与全量**。
- [ ] **Step 5: 提交** `git commit -m "feat(kit): 英文 AGENTS、约定模板与预设"`

---

### Task 7: 24 份英文文档骨架

**Files:**
- Create: `kit/docs/en/` 下 24 份文件（路径按设计附录 B）。
- Test: `tests/test_templates.py`

**Interfaces:**
- 文件集合必须等于 `doc_common.profile("en")["skeleton_files"]`；标题按设计附录 A 逐字使用。
- `.gitkeep` 为空文件；模板前缀 `_template`。

- [ ] **Step 1: 写失败测试**：`test_en_skeleton_matches_profile`、`test_en_skeleton_headings`（逐文件断言附录 A 的标题）、`test_en_skeleton_has_no_cjk`。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 逐份写英文骨架**（内容可精简，但标题、章节顺序与占位说明必须完整）。
- [ ] **Step 4: 跑 `tests.test_templates`、`tests.test_lint.TestEnglishProfile` 与全量**。
- [ ] **Step 5: 提交** `git commit -m "feat(kit): 24 份英文文档骨架"`

---

### Task 8: 英文 skills 与 `doc-i18n`

**Files:**
- Create: `kit/skills/en/doc-{init,sync,memory,organize,check,audit,task}/SKILL.md`
- Create: `kit/skills/{zh,en}/doc-i18n/SKILL.md`
- Modify: `install.py`（`SKILLS` 增加 `doc-i18n`）
- Modify: `.claude/skills/`（自举副本，运行安装器生成）
- Modify: `tests/kitpath.py`（`copy_kit` 的假 skill 名单增加 doc-i18n）
- Test: `tests/test_skills.py`、`tests/test_install.py`、`tests/test_cli.py`

**Interfaces:**
- `SKILLS` 变为 8 个；`kit_owned_files()` 目标路径快照增加 `.claude/skills/doc-i18n/SKILL.md`。
- 英文 skill：`description` 以 `Use when ...` 开头；正文结构触发 / 流程 / 产出 / 边界 / 常见错误 / 不做的事；每份 ≤150 行，且无 CJK。
- `doc-i18n`：比较 `kit/**/zh` 与 `kit/**/en` 的文件集合、骨架路径映射、skill 名称、预设文件；输出缺失项；不翻译项目已填写文档。

- [ ] **Step 1: 写失败测试**：两种语言各跑结构测试；8 个 skill 目录齐全；doc-i18n 的流程包含「文件集合 / 映射 / 缺失列表 / 不翻译项目文档」。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 写 8 份 en skill 与 zh doc-i18n**；运行 `python3 install.py --target .` 生成 `.claude/skills/doc-i18n`。
- [ ] **Step 4: 跑 `tests.test_skills tests.test_install` 与全量**。
- [ ] **Step 5: 提交** `git commit -m "feat(skills): 英文 skills 与 doc-i18n"`

---

### Task 9: 双语完整性、源码级 CJK 扫描与英文 lint 用例

**Files:**
- Create: `tools/doc_kit/lint_i18n_allowlist.json`
- Create: `tests/test_i18n.py`
- Test: `tests/test_lint_en.py`（补全每类规则的英文用例）

**Interfaces:**
- allowlist 每项：`{"file": "tools/doc_kit/doc_common.py", "value": "docs/开发文档", "reason": "中文剖面数据"}`；
  扫描对每个 CJK 字符串常量检查 `(file, value)` 是否命中；allowlist 里出现但代码里没有的条目也算失败（防止过期豁免）。
- 扫描范围：`install.py` + `tools/doc_kit/*.py`，排除 `messages.py`；跳过 docstring。
- 双语完整性：`kit/agents`、`kit/docs`、`kit/skills`、`kit/presets` 的 zh/en 文件集合对应；`kit/docs/zh` 与 `kit/docs/en` 按附录 B 一一映射。

- [ ] **Step 1: 写失败测试**：CJK 扫描（应报出尚未迁移的字符串）、双语集合、allowlist 过期检查。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 补 allowlist 并清理剩余 CJK**（只留中文剖面数据与必要例外，每条写理由）。
- [ ] **Step 4: 补英文 lint 用例**：S01/S02/S03、M01~M08、M09、C01/C02、D01、I01/I02、L01/L02、T01 各至少一条英文正例或反例。
- [ ] **Step 5: 跑全量**；反向验证：临时删掉一条 allowlist 或把一个 en 消息改回中文，确认扫描用例转红，再还原。提交 `git commit -m "test(i18n): 双语完整性、源码级 CJK 扫描与英文规则用例"`

---

### Task 10: 切换语言语义、端到端验收

**Files:**
- Modify: 文档与任务记录（`任务列表/tasks/6.doc-kit-v1.0通用化发布任务.md`、`进度记忆.md`）
- Test: `tests/test_scenarios.py`、`tests/test_cli.py`

**Interfaces:**
- 升级 `--language en`：仅替换清单登记过的套件文件；项目文档、约定区正文、CLAUDE 补充区逐字节不变；config/manifest 记录 en。
- 英文新装：`doc-kit init --language en` 生成 `docs/`、英文 AGENTS/CLAUDE、8 个 skills，lint 0/0。
- 中文新装行为与 A1 一致。

- [ ] **Step 1: 写失败测试**：zh 项目升级 en 后项目文档哈希不变；en 新装 `docs/index.md` 存在、中文路径不存在；非法 `--language fr` 退出 2。
- [ ] **Step 2: 确认失败**。
- [ ] **Step 3: 实现缺口并跑全量**。
- [ ] **Step 4: 验收**：`python3 install.py --target .` 全「跳过」；`pip wheel` 含 zh/en；全新 venv 分别 `doc-kit init` 与 `doc-kit init --language en`，两者 lint 0/0。
- [ ] **Step 5: 回填任务 6 与进度记忆；提交** `git commit -m "chore: A2 阶段验收（双语安装与切换语义）"`

---

## 阶段验收（A2 完成定义）

- `--language zh|en` 可用；清单与 config 记录语言；旧项目无记录仍按 zh。
- 升级切换语言只动套件文件，项目内容零改动；英文项目 lint 0/0。
- 8 个 skill、24 份骨架、AGENTS/CLAUDE 模板、预设在两种语言下齐全；英文资产无 CJK。
- 双语完整性、源码级 CJK 扫描与每类规则的英文用例全绿。
- `doc-i18n` 可用；session-start 能指向用户设定与当前任务。
- 全量用例通过、`doc_lint` 0/0；wheel 含 `kit/**/{zh,en}`，全新 venv 中英安装都成功。
