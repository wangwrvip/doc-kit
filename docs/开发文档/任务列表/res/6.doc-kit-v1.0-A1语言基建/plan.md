# doc-kit v1.0 · 阶段 A1「语言基建」实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把路径、章节名、配置默认值从中文硬编码改成「语言剖面」驱动，并把资产目录迁移到 `kit/**/<lang>/`；本阶段不暴露 `--language`、不发布英文资产，中文行为与 433 个用例保持不变。

**Architecture:** 剖面集中在 `doc_common`：`profile(language)` 返回一份只读字典，包含文档根、骨架清单、排除项、模板前缀、记忆/进度/草稿路径、规则用 glob 与章节名、配置默认关键词。`doc_lint`、`doc_hooks`、`install.py` 只通过剖面取值；中文剖面等于现有常量（用测试钉住），英文剖面按设计附录 A/B 冻结。资产从 `kit/agents`、`kit/docs`、`.claude/skills`、`kit/presets/<名>` 平移到 `kit/.../zh/`，安装器用 `kit_source_path()` 把「目标项目相对路径」映射回对应语言的源文件。

**Tech Stack:** Python 3.8+ 标准库；unittest；现有 `tools/doc_kit/` 与 `install.py` 结构。

**Spec:** `docs/superpowers/specs/2026-12-10-doc-kit-general-release-design.md`（§4、附录 A/B、§13）

## Global Constraints

- 只依赖 Python 标准库，兼容 3.8+。
- 每个任务结束，`python3 -m unittest discover -s tests` 必须 433 个用例全过（新增用例会让数字变大）、2 个跳过；`python3 tools/doc_kit/doc_lint.py` 0 error / 0 warning。
- 本阶段**不新增 `--language` 选项**；`en` 剖面只存在代码与测试夹具里，用户不可达。
- 中文剖面的每个值必须与迁移前常量逐字相等（任务 1 用测试钉死）；不得顺手改中文文案或骨架内容。
- 迁移用 `git mv` 保留历史；仓库自己的 `.claude/skills` 是安装产物，迁移后由 `python3 install.py --target .` 重新生成并提交。
- 不新增第三方依赖；不引入 dataclass 以外的新抽象层；剖面就是普通字典，键集合由测试钉住。
- 设计文档附录 A/B 的英文字符串是实现依据，不得自行改写。

## Review Focus

1. **中文零漂移**：剖面化之后，`zh` 的每条规则、每个路径、每个默认关键词都必须与 0.4.0 完全一致；任何中文输出或文档结构的变化都是缺陷。
2. **源码映射不可漏**：`.claude/skills/<名>/SKILL.md` 这类「目标路径 ≠ 源路径」的映射一旦漏掉，安装器会复制失败或复制错语言。
3. **清单与哈希**：资产移动后 `kit_owned_files()` 的**目标相对路径不变**，清单键不能变；`missing_kit_files()` 必须按语言检查真实源文件。
4. **打包完整性**：`setup.py` 的构建必须把 `kit/**` 全部收进 wheel；`pip install` 后在临时项目里仍能安装。
5. **测试夹具**：`kitpath.copy_kit(fake_skills=True)` 必须写到新的 skill 源位置，否则场景测试会拿旧路径。

---

### Task 1: `doc_common` 的语言剖面

**Files:**
- Modify: `tools/doc_kit/doc_common.py`
- Test: `tests/test_common.py`（追加）

**Interfaces:**
- Produces:
  ```python
  LANGUAGES = ("zh", "en")
  DEFAULT_LANGUAGE = "zh"

  def profile(language: str = DEFAULT_LANGUAGE) -> dict:
      # 键（全部必存在）：
      # docs_root, skeleton_files, builtin_excludes, template_prefix,
      # memory_experience, memory_progress, memory_scratch,
      # d01_globs, check_doc_glob, required_skeleton,
      # experience_chapters, progress_chapters,
      # memory_entry_re, progress_entry_res,
      # index_title, routing_title, decision_title, completed_title,
      # memory_keywords, temp_keywords, context_keywords, pre_compact_text
  ```
- 现有常量保留、值不变：`DEFAULT_DOCS_ROOT`、`SKELETON_FILES`、`BUILTIN_EXCLUDES`、`TEMPLATE_PREFIX`；它们等于 `profile("zh")` 的对应项。
- 中文取值必须逐字等于迁移前：`experience_chapters` = `doc_lint.REQUIRED_MEMORY_CHAPTERS`（`("使用说明","目录索引","主题路由表","用户设定")`），`progress_chapters` = `("正在执行","计划执行","已执行")`，`progress_entry_res` = 现有三条正则（全角括号、半角括号、旧冒号），`index_title="目录索引"`、`routing_title="主题路由表"`、`decision_title="决策项汇总"`、`completed_title="已执行"`。
- 英文取值按设计附录 A/B：24 条路径逐字对应；`experience_chapters = ("How to use","Contents","Topic routing","User settings")`；`progress_chapters = ("In progress","Planned","Completed")`；`index_title="Contents"`、`routing_title="Topic routing"`、`decision_title="Decision log"`、`completed_title="Completed"`；英文正则用 ASCII（`^- (\d{4}-\d{2}-\d{2}):`、`^-\s*(\d+)\s*\((\d{4}-\d{2}-\d{2})\)`）。
- 英文默认关键词（冻结值，测试逐字钉住）：
  ```python
  memory_keywords = ("criteria", "counterexample", "re-evaluate", "reassess")
  temp_keywords = ("temporary task", "one-off task", "quick task")
  context_keywords = ("context is running out", "context low", "compact soon")
  pre_compact_text = "Heads-up: the context is about to be compacted. Write the current progress back to the progress memory first."
  ```

- [ ] **Step 1: 写失败测试**（**逐项钉住 zh 与 en 的每个键**，不只抽样）

```python
ZH_EXPECTED = {
    "docs_root": "docs/开发文档",
    "template_prefix": "_模板",
    "memory_experience": "记忆/经验记忆.md",
    "memory_progress": "记忆/进度记忆.md",
    "memory_scratch": "记忆/草稿本.md",
    "index_title": "目录索引", "routing_title": "主题路由表",
    "decision_title": "决策项汇总", "completed_title": "已执行",
    "experience_chapters": ("使用说明", "目录索引", "主题路由表", "用户设定"),
    "progress_chapters": ("正在执行", "计划执行", "已执行"),
}
EN_SKELETON = (
    "index.md", "overview-design.md", "memory/experience.md", "memory/progress.md",
    "memory/scratchpad.md", "detailed-design/_template_module-README.md",
    "detailed-design/test-design/README.md", "code-review/index.md",
    "code-review/src/_template_code-review.md", "tasks/index.md", "tasks/list/.gitkeep",
    "tasks/res/.gitkeep", "bug-fixes/index.md", "bug-fixes/list/.gitkeep",
    "bug-fixes/res/.gitkeep", "standards/doc-review.md", "standards/coding-standards.md",
    "test-records/README.md", "test-records/test-log.md", "test-records/case-execution.md",
    "test-records/defects.md", "test-records/report.md", "test-records/evidence/.gitkeep",
    "references/.gitkeep",
)

class TestLanguageProfile(unittest.TestCase):
    def test_zh_values_are_pinned(self):
        zh = doc_common.profile("zh")
        for key, value in ZH_EXPECTED.items():
            self.assertEqual(zh[key], value, key)
        self.assertEqual(zh["skeleton_files"], doc_common.SKELETON_FILES)
        self.assertEqual(zh["builtin_excludes"], doc_common.BUILTIN_EXCLUDES)
        self.assertEqual(zh["d01_globs"], ("概要设计.md", "详细设计/**", "规范/*.md",
                                           "代码检查/src/**", "任务列表/tasks/**", "错误修正/list/**"))
        self.assertEqual(zh["check_doc_glob"], "代码检查/src/**")
        self.assertEqual(zh["memory_entry_re"].pattern, r"^- (\d{4}-\d{2}-\d{2})：")
        self.assertEqual([r.pattern for r in zh["progress_entry_res"]],
                         [r"^-\s*(\d+)\s*（(\d{4}-\d{2}-\d{2})）",
                          r"^-\s*(\d+)\s*\((\d{4}-\d{2}-\d{2})\)",
                          r"^-\s*(\d+)：(\d{4}-\d{2}-\d{2})"])

    def test_en_paths_and_chapters_are_pinned(self):
        en = doc_common.profile("en")
        self.assertEqual(en["docs_root"], "docs")
        self.assertEqual(en["skeleton_files"], EN_SKELETON)
        self.assertEqual(en["template_prefix"], "_template")
        self.assertEqual(en["experience_chapters"],
                         ("How to use", "Contents", "Topic routing", "User settings"))
        self.assertEqual(en["progress_chapters"], ("In progress", "Planned", "Completed"))
        self.assertEqual((en["index_title"], en["routing_title"], en["decision_title"],
                          en["completed_title"]),
                         ("Contents", "Topic routing", "Decision log", "Completed"))
        self.assertEqual((en["memory_experience"], en["memory_progress"], en["memory_scratch"]),
                         ("memory/experience.md", "memory/progress.md", "memory/scratchpad.md"))
        self.assertIn("references/**", en["builtin_excludes"])
        self.assertIn("**/scratchpad.md", en["builtin_excludes"])

    def test_profiles_have_same_keys_and_reject_unknown_language(self):
        keys = set(doc_common.profile("zh"))
        self.assertEqual(set(doc_common.profile("en")), keys)
        with self.assertRaises(ValueError):
            doc_common.profile("fr")
```

- [ ] **Step 2: 运行确认失败**

Run: `python3 -m unittest tests.test_common -v` → ERROR（`profile` 不存在）

- [ ] **Step 3: 实现剖面**

两个模块级 dict 字面量 `_ZH_PROFILE`、`_EN_PROFILE`，键集合相同；中文项引用现有常量或逐字复制，英文按附录 A/B。`profile()` 先校验 `language in LANGUAGES`（否则 `ValueError`），返回 dict 的浅拷贝（防止调用方改常量）。不做 dataclass、不做缓存类。

- [ ] **Step 4: 运行确认通过**

Run: `python3 -m unittest tests.test_common -v` → PASS
Run: `python3 -m unittest discover -s tests` → 433 通过、2 跳过

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_common.py tests/test_common.py
git commit -m "feat(doc_common): 语言剖面（zh/en）与冻结的英文路径常量"
```

---

### Task 2: `doc_common` 的路径、排除项、默认配置与 `load_config`

**Files:**
- Modify: `tools/doc_kit/doc_common.py`
- Test: `tests/test_common.py`

**Interfaces:**
- Produces:
  ```python
  def language_of(config: dict) -> str          # 缺失/非法 → "zh"
  def skeleton_files(language: str = DEFAULT_LANGUAGE) -> tuple
  def default_config(language: str = DEFAULT_LANGUAGE) -> dict
  def is_excluded(rel_to_docs: str, config: dict) -> bool   # 已存在，改为按 config 语言取剖面
  ```
- `DEFAULT_CONFIG` 增加 `"language": "zh"`；`load_config` 校验 `language` 必须是 `LANGUAGES` 之一（否则 `ConfigError`，消息含「language」）；`load_config` 以 `default_config(language_of(existing))` 为底稿再合并项目配置。
- `is_template(path, template_prefix=TEMPLATE_PREFIX)` 保持签名兼容。

- [ ] **Step 1: 写失败测试**

```python
def test_config_language_switches_excludes_and_prefix(self):
    cfg = {"language": "en"}
    self.assertTrue(doc_common.is_excluded("references/a.md", cfg))
    self.assertTrue(doc_common.is_excluded("memory/scratchpad.md", cfg))
    self.assertTrue(doc_common.is_excluded("detailed-design/_template_x.md", cfg))
    self.assertFalse(doc_common.is_excluded("memory/progress.md", cfg))

def test_unknown_language_in_config_is_rejected(self):
    root = kitpath.make_project({"index.md": "# 入口\n"},
                                {"language": "fr", "docs_root": "docs/开发文档"})
    self.addCleanup(shutil.rmtree, root, True)
    with self.assertRaises(doc_common.ConfigError):
        doc_common.load_config(root)

def test_load_config_uses_language_default_base(self):
    root = kitpath.make_project({"index.md": "# x\n"}, {"language": "en", "docs_root": "docs"})
    self.addCleanup(shutil.rmtree, root, True)
    cfg = doc_common.load_config(root)
    self.assertEqual(cfg["memory_keywords"], list(doc_common.profile("en")["memory_keywords"]))
    self.assertEqual(cfg["guard"]["temp_keywords"],
                     list(doc_common.profile("en")["temp_keywords"]))
```

- [ ] **Step 2–4**：实现（`load_config` 先读原始文件拿 language，再用 `default_config(language)` 合并）、跑 `tests.test_common` 与全量。

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_common.py tests/test_common.py
git commit -m "feat(doc_common): 按语言取默认配置、排除项与模板前缀"
```

---

### Task 3: `doc_lint` 常量、辅助函数与 20 条规则改用剖面

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Modify: `tests/kitpath.py`（`make_project` 接受 config 的 `docs_root`，骨架占位目录按 `skeleton_files(language)` 建）
- Test: `tests/test_lint.py`

**Interfaces:**
- `lint_project(root, config=None)` / `lint_files(root, paths, ...)` 保持现有签名（第二参是配置字典，不是路径）；函数内部按 `doc_common.language_of(cfg)` 取 `prof = doc_common.profile(...)`。
- 辅助函数改为显式接收剖面（默认 zh，保持现有调用兼容）：
  ```python
  def memory_chapters(text: str, prof: dict = None) -> list
  def memory_entries(text: str, prof: dict = None) -> list
  def progress_entries(text: str, prof: dict = None) -> list
  def _is_required_chapter(title: str, prof: dict = None) -> bool
  ```
- 模块常量 `MEMORY_DOC`、`PROGRESS_DOC`、`DRAFT_DOC`、`D01_GLOBS`、`CHECK_DOC_GLOB`、`REQUIRED_MEMORY_CHAPTERS`、`ENTRY_RE`、`PROGRESS_ENTRY_RES` 保留，但**以剖面为准**；规则不再直接引用它们（引用视为缺陷）。
- 旧写法（冒号）判定只在中文剖面生效：`language == "zh"` 时用第三条正则区分旧写法；英文条目只有一种写法，不得把正常条目误判为旧格式。
- 章节名硬编码四处改为剖面键：`completed_title`（`_executed_entries`）、`index_title`（M03）、`routing_title`（M04）、`decision_title`（I03/C 类决策表）。
- S01 的骨架循环用 `prof["skeleton_files"]`。

- [ ] **Step 1: 写失败测试**（按规则分组，不用一个聚合断言；夹具必须自洽）

夹具：`index.md` 同时链接 `memory/experience.md`、`memory/progress.md`；experience 按 `en["experience_chapters"]` 建四章且 `Contents` 下有锚点；progress 有 3 章且「Completed」下有一条 `- 5 (2026-12-10)`。分别为：

```python
def test_en_profile_s01_uses_english_skeleton(self):
    files = {"index.md": INDEX_EN, "memory/experience.md": EXPERIENCE_EN,
             "memory/progress.md": PROGRESS_EN}
    root = kitpath.make_project(files, {"language": "en", "docs_root": "docs"})
    self.addCleanup(shutil.rmtree, root, True)
    errors = [f for f in doc_lint.lint_project(root)["findings"] if f[3] == "error"]
    self.assertEqual(errors, [])

def test_en_profile_s02_s03_m01_m03_accept_english_structure(self):
    ...  # 同上夹具；断言 S02/S03/M01（ASCII 冒号）/M03（Contents 锚点）无对应告警

def test_zh_structure_still_uses_chinese_paths(self):
    ...  # 现有中文夹具，保证 433 不漂移
```

（`INDEX_EN`/`EXPERIENCE_EN`/`PROGRESS_EN` 作为模块级常量写死，内容与附录 A 一致。）

- [ ] **Step 2: 运行确认失败**（英文夹具下 S01 先报 18 份中文骨架缺失）

- [ ] **Step 3: 实现**：先把常量替换为剖面取值，再改辅助函数与四条规则、S01 循环；每改一类跑一次相关子用例。

- [ ] **Step 4: 运行**

Run: `python3 -m unittest tests.test_lint -v`；`python3 -m unittest discover -s tests`

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/kitpath.py tests/test_lint.py
git commit -m "feat(doc_lint): 规则、辅助函数与骨架遍历改用语言剖面"
```

---

### Task 4: `doc_hooks` 按剖面取记忆路径与章节名

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`

**Interfaces:**
- 现有 `draft_path(...)`、`progress_path(...)`、`memory_path(...)`（以真实函数名为准）内部改取剖面；会话启动读取「正在执行」用 `prof["progress_chapters"][0]`，不再用写死的 `ACTIVE_TITLE`。
- 提示文本仍为中文（A2 再双语）。

- [ ] **Step 1: 写失败测试**：`language=en` 的项目里 `progress_path` 指向 `docs/memory/progress.md`；`stop` 守卫在该文件未更新时拦截；`session-start` 能从英文进度文件读到 `In progress` 摘要；中文项目行为不变。

- [ ] **Step 2–4**：实现、跑 `tests.test_hooks`、全量。

- [ ] **Step 5: 提交** `git commit -m "feat(doc_hooks): 记忆路径与进度章节按语言剖面"`

---

### Task 5: 资产按语言分目录与安装器源码映射

**Files:**
- Move（git mv）：
  - `kit/agents/{core.md,conventions.md,CLAUDE.md.tmpl,gitignore.txt}` → `kit/agents/zh/…`
  - `kit/docs/**` → `kit/docs/zh/**`
  - `kit/presets/<名>/{conventions.md,check-rules.md,claude-extra.md}` → `kit/presets/<名>/zh/…`
- Copy（保留源仓库里的安装产物）：`.claude/skills/<名>/SKILL.md` → `kit/skills/zh/<名>/SKILL.md`（`.claude/skills` 不删除，仍是被安装的副本）
- Modify: `install.py`（读取路径、`kit_source_path`、`kit_owned_files`/`missing_kit_files` 签名、`_keeps_preview` 与主循环取源、`_CHECK_INDEX_REL`）
- Modify: `setup.py`（`STAGED_DIRS` 改为 `("kit", "tools/doc_kit")`）、`MANIFEST.in`
- Test: `tests/test_templates.py`、`tests/test_install.py`、`tests/test_skills.py`、`tests/test_cli.py`

**Interfaces:**
- ```python
  def kit_source_path(rel: str, language: str) -> str:
      # ".claude/skills/<名>/SKILL.md" -> "kit/skills/<lang>/<名>/SKILL.md"
      # "kit/agents/<文件>"            -> "kit/agents/<lang>/<文件>"
      # "kit/docs/<相对路径>"          -> "kit/docs/<lang>/<相对路径>"
      # "kit/presets/<名>/<文件>"      -> "kit/presets/<名>/<lang>/<文件>"
      # 其余（tools/doc_kit/**）原样返回
  ```
- `kit_owned_files(kit_root=KIT_ROOT, language=DEFAULT_LANGUAGE)`、`missing_kit_files(kit_root=KIT_ROOT, language=DEFAULT_LANGUAGE)`：**保持首参 `kit_root` 兼容**，语言用关键字参数；目标相对路径完全不变（用固定快照测试钉住）。
- 所有取套件源的位置统一走 `kit_source_path(rel, language)`：`_keeps_preview`、`run_install` 主循环、`build_conventions`、`build_claude_skeleton`、`_preset_rule_bodies`、骨架模板读取、`missing_kit_files`。
- `_CHECK_INDEX_REL` 按剖面取（中文 `代码检查/index.md`；英文 `code-review/index.md`）。

- [ ] **Step 1: 写失败测试**（固定快照 + 映射 + 自举副本一致）

```python
TARGET_SNAPSHOT = [...]  # 迁移前 kit_owned_files() 的完整列表，逐项写死

def test_kit_owned_targets_are_frozen(self):
    self.assertEqual(install.kit_owned_files(), TARGET_SNAPSHOT)

def test_kit_source_path_maps_every_asset_kind(self):
    self.assertEqual(install.kit_source_path(".claude/skills/doc-sync/SKILL.md", "zh"),
                     "kit/skills/zh/doc-sync/SKILL.md")
    self.assertEqual(install.kit_source_path("kit/agents/core.md", "en"),
                     "kit/agents/en/core.md")
    self.assertEqual(install.kit_source_path("kit/docs/index.md", "zh"),
                     "kit/docs/zh/index.md")
    self.assertEqual(install.kit_source_path("kit/presets/c-cpp-embedded/conventions.md", "zh"),
                     "kit/presets/c-cpp-embedded/zh/conventions.md")
    self.assertEqual(install.kit_source_path("tools/doc_kit/doc_lint.py", "en"),
                     "tools/doc_kit/doc_lint.py")

def test_repo_skills_copy_matches_kit_source(self):
    for name in install.SKILLS:
        copy = os.path.join(kitpath.KIT_ROOT, ".claude", "skills", name, "SKILL.md")
        src = os.path.join(kitpath.KIT_ROOT, "kit", "skills", "zh", name, "SKILL.md")
        self.assertEqual(tpl.read(copy), tpl.read(src))
```

- [ ] **Step 2–4**：迁移与改路径；跑 `test_templates`、`test_install`、`test_skills`、`test_cli` 与全量；**不改 `.claude/skills`**，自举无需重建。
- [ ] **Step 5: 提交** `git commit -m "refactor(kit): 资产按语言分目录，安装器统一源码映射"`

---

### Task 6: 测试夹具适配新布局

**Files:**
- Modify: `tests/kitpath.py`（`copy_kit(fake_skills=True)` 写 `kit/skills/zh/<名>/SKILL.md`；`make_project` 按 config 的 `language`/`docs_root` 建骨架）
- Test: `tests/test_scenarios.py`、`tests/test_bootstrap.py`、`tests/test_templates.py`、`tests/test_install.py`

**Interfaces:**
- `make_project` 的默认仍是中文（`language` 缺省 → zh），显式 `config={"language": "en", ...}` 时按英文骨架建目录；**不再**同时要求「固定 zh」和「语言感知」——以 config 为准。

- [ ] Step 1 写失败测试（fake skill 位置、en make_project 骨架）→ Step 2 失败 → Step 3 改夹具 → Step 4 全量绿 → Step 5 提交。

### Task 7: 自举、打包与阶段验收

**Files:** 无新增；验证为主。

- [ ] **Step 1**：`python3 install.py --target .` → 退出 0，动作全「跳过」（目标==套件源时安装器只登记哈希、不复制；`.claude/skills` 是被安装副本，由 T5 的一致性用例守护，不靠自举重建）。
- [ ] **Step 2**：`python3 -m unittest discover -s tests` → 全过。
- [ ] **Step 3**：`pip wheel . -w /tmp/dockit-a1-dist --no-deps` → wheel 内含 `doc_kit/kit/skills/zh/*`、`doc_kit/kit/docs/zh/*`、`doc_kit/kit/agents/zh/*`；在全新 venv 安装后对空项目 `doc-kit init` 成功、lint 0/0。
- [ ] **Step 4**：`python3 tools/doc_kit/doc_lint.py` → 0/0；提交若有产物变化。

提交：`git commit -m "chore: A1 阶段验收（自举幂等、wheel 完整）"`

---

## 阶段验收（A1 完成定义）

- 中文行为零变化：433+ 用例全过，lint 0/0；
- `--language` 尚不存在，但 `profile("en")` 与全部英文路径常量已冻结并被测试覆盖；
- 资产布局为 `kit/{agents,docs,skills,presets/<名>}/zh/`，仓库自举产物与 `kit/skills/zh` 一致；
- wheel 含完整 `kit/**`；安装器源码映射无遗漏；
- 下一阶段 A2（`--language` + 英文资产）可以直接在剖面上填内容，不再改结构。
