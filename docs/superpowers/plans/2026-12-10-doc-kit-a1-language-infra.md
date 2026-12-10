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
      # 键（全部必存在，值不可变）：
      # docs_root, skeleton_files, builtin_excludes, template_prefix,
      # memory_experience, memory_progress, memory_scratch,
      # d01_globs, check_doc_glob, required_skeleton,
      # experience_chapters, progress_chapters,
      # memory_entry_re, progress_entry_res,
      # memory_keywords, temp_keywords, context_keywords, pre_compact_text
  ```
- 现有常量保留、值不变：`DEFAULT_DOCS_ROOT`、`SKELETON_FILES`、`BUILTIN_EXCLUDES`、`TEMPLATE_PREFIX`；它们等于 `profile("zh")` 的对应项。

- [ ] **Step 1: 写失败测试**

```python
class TestLanguageProfile(unittest.TestCase):
    def test_zh_profile_matches_existing_constants(self):
        zh = doc_common.profile("zh")
        self.assertEqual(zh["docs_root"], doc_common.DEFAULT_DOCS_ROOT)
        self.assertEqual(zh["skeleton_files"], doc_common.SKELETON_FILES)
        self.assertEqual(zh["builtin_excludes"], doc_common.BUILTIN_EXCLUDES)
        self.assertEqual(zh["template_prefix"], doc_common.TEMPLATE_PREFIX)
        self.assertEqual((zh["memory_experience"], zh["memory_progress"], zh["memory_scratch"]),
                         ("记忆/经验记忆.md", "记忆/进度记忆.md", "记忆/草稿本.md"))

    def test_en_profile_uses_english_paths(self):
        en = doc_common.profile("en")
        self.assertEqual(en["docs_root"], "docs")
        self.assertEqual((en["memory_experience"], en["memory_progress"], en["memory_scratch"]),
                         ("memory/experience.md", "memory/progress.md", "memory/scratchpad.md"))
        self.assertIn("references/**", en["builtin_excludes"])
        self.assertIn("**/scratchpad.md", en["builtin_excludes"])
        self.assertEqual(en["template_prefix"], "_template")
        self.assertEqual(len(en["skeleton_files"]), len(doc_common.SKELETON_FILES))

    def test_profiles_have_same_keys_and_are_frozen(self):
        keys = set(doc_common.profile("zh"))
        self.assertEqual(set(doc_common.profile("en")), keys)
        with self.assertRaises(ValueError):
            doc_common.profile("fr")
```

- [ ] **Step 2: 运行确认失败**

Run: `python3 -m unittest tests.test_common -v`
Expected: ERROR（`profile` 不存在）

- [ ] **Step 3: 实现剖面**

把英文路径/章节常量按设计附录 A/B 写成 `_EN_PROFILE`；中文剖面由现有常量组装。`skeleton_files` 用元组，`builtin_excludes` 用元组；`experience_chapters` 是四个前缀（中文现有四章，英文对应 `How to use` 等？**注意**：S02 的「四个必备章」中文是「使用说明 / 目录索引 / 主题路由表 / 用户设定?」——以 `doc_lint._MEMORY_CHAPTERS` 的现有值为准，英文取附录 A 同名章节）；`progress_chapters` 中文为现有三章，英文 `("In progress", "Planned", "Completed")`。

`memory_entry_re` 与 `progress_entry_res` 也进剖面：中文是现有全角写法（`- YYYY-MM-DD：`、`- 5（YYYY-MM-DD）`），英文用 ASCII（`- YYYY-MM-DD:`、`- 5 (YYYY-MM-DD)`）。实现时把 `profile` 结果缓存在模块级 `_PROFILES` 字典（纯 dict 字面量，静态阶段不分配业务对象）。

- [ ] **Step 4: 运行确认通过**

Run: `python3 -m unittest tests.test_common -v` → PASS
Run: `python3 -m unittest discover -s tests` → 433 通过、2 跳过

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_common.py tests/test_common.py
git commit -m "feat(doc_common): 语言剖面（zh/en）与冻结的英文路径常量"
```

---

### Task 2: `doc_common` 的路径、排除项与配置默认值改用剖面

**Files:**
- Modify: `tools/doc_kit/doc_common.py`
- Test: `tests/test_common.py`

**Interfaces:**
- Produces:
  ```python
  def language_of(config: dict) -> str          # 缺失/非法 → "zh"
  def skeleton_files(language: str = DEFAULT_LANGUAGE) -> tuple
  def is_excluded(rel_to_docs: str, config: dict) -> bool   # 已存在，改为按 config 语言取剖面
  ```
- `DEFAULT_CONFIG` 增加 `"language": "zh"`；`load_config` 校验 `language` 必须是 `LANGUAGES` 之一（否则 `ConfigError`，消息含「language」）。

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
```

- [ ] **Step 2: 运行确认失败**

Run: `python3 -m unittest tests.test_common -v` → FAIL/ERROR

- [ ] **Step 3: 实现**

`is_excluded` 用 `profile(language_of(config))`；`is_template` 增加 `language` 参数或从 `rel` 前缀判断时用当前语言剖面（保持签名兼容：`is_template(path, template_prefix=TEMPLATE_PREFIX)`）。`DEFAULT_CONFIG` 与 `load_config` 的校验按上面接口。

同时把配置默认值接上剖面：`default_config(language="zh")` 产出的 `memory_keywords`、`guard.temp_keywords`、`guard.context_keywords`、`pre_compact_text` 按语言取剖面值（英文默认关键词见设计 §4.6）；`merged_config` 在合并前先按实际语言取底稿，项目显式写过的键仍然优先。中文默认值必须与迁移前逐字一致。

- [ ] **Step 4: 运行**

Run: `python3 -m unittest discover -s tests` → 433 通过、2 跳过

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_common.py tests/test_common.py
git commit -m "feat(doc_common): 排除项、模板前缀与配置默认值按语言剖面"
```

---

### Task 3: `doc_lint` 常量与规则改用剖面

**Files:**
- Modify: `tools/doc_kit/doc_lint.py`
- Modify: `tests/kitpath.py`（`make_project` 接受 config 里的 `docs_root`，并按 `make_project` 的语言建骨架占位目录）
- Test: `tests/test_lint.py`（追加英文剖面用例，用 `make_project` 造英文骨架）

**Interfaces:**
- `lint_project(root, config_path=None)` / `lint_files(root, paths, ...)` 内部按 `doc_common.language_of(cfg)` 取剖面；规则函数通过新增的 `ctx["profile"]` 读取：
  - `MEMORY_DOC`、`PROGRESS_DOC`、`DRAFT_DOC`、`D01_GLOBS`、`CHECK_DOC_GLOB`、`_REQUIRED_SKELETON`、经验/进度章节名全部改为剖面值；
  - 模块级常量保留为中文别名（现有测试与钩子引用）。

- [ ] **Step 1: 写失败测试**（英文剖面下 S01/S02/S03/M06 各一条）

```python
def test_english_profile_rules_use_english_paths_and_headings(self):
    files = {
        "index.md": "# Documentation\n\n## Contents\n- [Progress](memory/progress.md)\n",
        "memory/progress.md": "# Progress\n\n## In progress\n\n- (none)\n\n## Planned\n\n- (none)\n\n## Completed\n\n",
        "memory/experience.md": ("# Experience\n\n## How to use\n\n…\n\n## Contents\n\n…\n\n"
                                 "## Topic routing\n\n…\n\n## User settings\n\n(none)\n\n"
                                 "## Development experience\n\n"),
    }
    root = kitpath.make_project(files, {"language": "en", "docs_root": "docs"})  # 需先支持 docs_root
    result = doc_lint.lint_project(root)
    self.assertEqual(result["errors"], 0, result["findings"])
```

（这四个英文必备章与 `profile("en")["experience_chapters"]` 逐字一致：`How to use` / `Contents` / `Topic routing` / `User settings`。）

- [ ] **Step 2: 运行确认失败** → 现有规则按中文路径找文件，英文树必报 S01/M06

- [ ] **Step 3: 实现**：常量化 `ctx`；逐条替换 20 条规则中的路径/标题引用；`only`/`levels`/baseline 逻辑不动。

- [ ] **Step 4: 运行**

Run: `python3 -m unittest tests.test_lint -v`；`python3 -m unittest discover -s tests`

- [ ] **Step 5: 提交**

```bash
git add tools/doc_kit/doc_lint.py tests/test_lint.py
git commit -m "feat(doc_lint): 规则改用语言剖面（英文路径与章节名）"
```

---

### Task 4: `doc_hooks` 按剖面取记忆路径

**Files:**
- Modify: `tools/doc_kit/doc_hooks.py`
- Test: `tests/test_hooks.py`

**Interfaces:**
- `progress_path(project_root, config)`、`memory_path`、`scratch_path`（若现有代码是内联拼接，抽成函数）从 `doc_common.profile(doc_common.language_of(config))` 取值；会话启动注入文本仍为中文（A2 再双语）。

- [ ] **Step 1: 写失败测试**：`language=en` 的项目里 `progress_path` 指向 `docs/memory/progress.md`；`stop` 守卫在该文件未更新时拦截，中文项目行为不变。

- [ ] **Step 2–4**：实现、跑 `tests.test_hooks`、全量。

- [ ] **Step 5: 提交** `git commit -m "feat(doc_hooks): 记忆路径按语言剖面"`

---

### Task 5: 资产迁移到 `kit/**/zh/`

**Files:**
- Move（git mv）：
  - `kit/agents/{core.md,conventions.md,CLAUDE.md.tmpl,gitignore.txt}` → `kit/agents/zh/…`
  - `kit/docs/**` → `kit/docs/zh/**`
  - `.claude/skills/<名>/SKILL.md` → `kit/skills/zh/<名>/SKILL.md`
  - `kit/presets/<名>/{conventions.md,check-rules.md,claude-extra.md}` → `kit/presets/<名>/zh/…`
- Modify: `install.py` 的读取路径（改为 `kit/agents/<lang>/…`、`kit/docs/<lang>/…`、`kit/skills/<lang>/…`、`kit/presets/<名>/<lang>/…`）
- Modify: `setup.py`（`STAGED_DIRS` 改为 `("kit", "tools/doc_kit")`；不再 stage `.claude`）
- Modify: `MANIFEST.in`（`recursive-include kit *`；去掉 `.claude/skills` 行）
- Test: `tests/test_templates.py`、`tests/test_install.py`（路径常量）

**Interfaces:**
- Produces: `kit_source_path(rel: str, language: str) -> str`（install.py）：
  - `".claude/skills/<名>/SKILL.md"` → `"kit/skills/<lang>/<名>/SKILL.md"`
  - 其他 rel 原样返回。
- `kit_owned_files(language=DEFAULT_LANGUAGE)` 的目标相对路径**完全不变**。
- `missing_kit_files(language=DEFAULT_LANGUAGE)` 按 `kit_source_path` 检查源文件。

- [ ] **Step 1: 写失败测试**（源码映射与目标清单不变）

```python
def test_skill_source_path_maps_language(self):
    self.assertEqual(install.kit_source_path(".claude/skills/doc-sync/SKILL.md", "zh"),
                     "kit/skills/zh/doc-sync/SKILL.md")
    self.assertEqual(install.kit_source_path("tools/doc_kit/doc_lint.py", "en"),
                     "tools/doc_kit/doc_lint.py")

def test_kit_owned_files_targets_do_not_change(self):
    self.assertEqual(install.kit_owned_files(), install.kit_owned_files("zh"))
```

- [ ] **Step 2–4**：迁移、改路径、跑全量。仓库自身 `.claude/skills` 在迁移后由 `python3 install.py --target .` 重新生成。
- [ ] **Step 5: 提交** `git commit -m "refactor(kit): 资产按语言分目录，安装器改用源码映射"`

---

### Task 6: 测试夹具与自举一致性

**Files:**
- Modify: `tests/kitpath.py`（`copy_kit` 的 fake skill 写到 `kit/skills/zh/<名>/SKILL.md`；`make_project` 用 `skeleton_files("zh")`）
- Test: `tests/test_bootstrap.py`、`tests/test_templates.py`

**Interfaces:**
- 新测试：仓库里 `.claude/skills/<名>/SKILL.md` 与 `kit/skills/zh/<名>/SKILL.md` 内容一致（自举产物与源同步）。

- [ ] Step 1 写失败测试 → Step 2 失败 → Step 3 改夹具 → Step 4 全量绿 → Step 5 提交。

---

### Task 7: 自举、打包与阶段验收

**Files:** 无新增；验证为主。

- [ ] **Step 1**：`python3 install.py --target .` → 退出 0，动作全「跳过」（源映射生效后自举幂等）。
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
