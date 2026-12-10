# doc-kit v1.0 A3（CI 与发布）实施计划

> **执行方式**：Native（本会话内逐任务实现，最后自审）。A3 是任务 6 的第三阶段，
> 不新建任务文档。

**目标**：提交与 PR 触发三平台测试矩阵；推送 `v*` tag 时校验 `VERSION` 并产出
sdist + wheel、创建 GitHub Release；README 顶部显示徽章并写明 Windows 已知限制。

**设计依据**：`docs/superpowers/specs/2026-12-10-doc-kit-general-release-design.md` §5。

## 约束

- 不引入运行时第三方依赖；CI 里安装 `build` 仅用于发布。
- 版本号唯一来源是 `VERSION`；tag 去掉 `v` 必须与它逐字相等。
- 测试矩阵：ubuntu 3.8/3.12、windows 3.8/3.12、macos-15-intel 3.8、macos-latest 3.12。
- CI 必须绿；Windows 允许带原因的 skip，但要在 README「已知限制」列明。
- 工作流只做文本断言（不引入 YAML 解析依赖）。

## Task 1：测试矩阵工作流

- 新建 `.github/workflows/test.yml`：`push` / `pull_request`；六种矩阵组合；
  checkout → setup-python → `python -m unittest discover -s tests` →
  `python tools/doc_kit/doc_lint.py`。
- 测试：`tests/test_ci.py` 断言矩阵覆盖六种组合、两条命令与触发条件。

## Task 2：发布工作流

- 新建 `.github/workflows/release.yml`：只由 `v*` tag 触发；校验
  `VERSION == tag 去掉 v`；`python -m build`；校验 dist 里版本号；用
  `gh release create` 附上 sdist 与 wheel。
- 测试：断言 tag 过滤、版本校验、构建与发布步骤、产物路径。

## Task 3：README 徽章与已知限制

- README 顶部加测试矩阵、最新 Release、MIT 许可、Python 3.8+ 四个徽章。
- 「已知限制」补 Windows 的四类带原因 skip（符号链接权限、umask/可执行位、
  依赖 POSIX shell 的钩子用例、未装 Git Bash 的行为），并把「只做中文」改为中英双语。
- 测试：`tests/test_ci.py` 断言徽章与四类限制在 README 中出现。

## 验收

- 全量 `unittest` 通过、`doc_lint` 0/0。
- `python -m build` 能产出 sdist 与 wheel（本地验证一次，产物放 `/tmp`）。
- 工作流文本与设计 §5 一致；README 徽章链接指向 `wangwrvip/doc-kit`。
- 回填任务 6 的 A3 记录与进度记忆。
