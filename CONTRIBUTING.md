# 参与 doc-kit

感谢愿意一起完善这套件。改动之前先读 [`AGENTS.md`](AGENTS.md)：规则、文档结构与检查
流程都写在那里，这个文件只讲「怎么跑、怎么提交、怎么验收」。

## 环境

- Python 3.8+，只依赖标准库；不需要创建虚拟环境也能跑测试。
- Windows 上钩子的 shell form 需要 Git Bash；Linux / macOS 用系统 shell。
- 打包需要 `setuptools>=61`（`pip install --upgrade setuptools build`）。

## 常用命令

```sh
python3 -m unittest discover -s tests        # 全量测试
python3 -m unittest tests.test_skills -v     # 单个文件
python3 tools/doc_kit/doc_lint.py            # 套件自身文档自检，必须 0 error / 0 warning
python3 tools/doc_kit/doc_symbols.py         # 文档声明的符号是否存在
python3 install.py --target .                # 自举安装（只登记哈希，不改套件自有文件）
python3 -m build                             # 生成 sdist 与 wheel
```

场景测试台用于人工/子代理验证 skill 的产出：

```sh
python3 tests/skill_scenarios.py prepare doc-kit-sync
python3 tests/skill_scenarios.py check doc-kit-sync <临时目录> <汇报文件>
```

## 目录速览

- `install.py`：安装 / 升级 / 卸载 / 诊断的入口。
- `tools/doc_kit/`：共享库、lint、符号核对、钩子与消息目录。
- `kit/agents/`、`kit/docs/`、`kit/presets/`、`kit/skills/`：装进目标项目的资产，
  中英各一份（`zh/`、`en/`）。
- `.claude/skills/`：自举产物，必须与 `kit/skills/zh/` 逐字节一致。
- `tests/`：单元测试与场景测试台。
- `docs/开发文档/`：套件自己的文档（设计、任务、记忆、测试记录）。

## 改动约定

1. **文档优先**：代码改动前先看设计文档；改了行为就同步相关文档与 `CHANGELOG.md`。
2. **中英同步**：改动 `kit/**/zh` 必须同步 `kit/**/en`，消息键两边都要有；新增资产要有
   双侧结构测试。
3. **只用标准库、兼容 3.8+**：不引入第三方运行时依赖。
4. **钩子 fail-open**：任何内部异常都要静默放行，读标准输入最多等 2 秒。
5. **不写死中文路径或章节名**：规则从 `LintContext.profile` / `doc_common.profile()`
   取值。
6. **测试先失败后通过**：行为变化要有能复现问题的用例；修 bug 先写会红的用例。
7. **注释**：模块、函数、类与关键分支写清「为什么」，模板见 `AGENTS.md` 的项目约定区。

## 提交

使用 Conventional Commits，提交信息用中文说明「做了什么、为什么」：

- `feat(<scope>): …` 新功能
- `fix(<scope>): …` 修复
- `docs: …` 文档
- `refactor(<scope>): …` 行为不变的重构
- `test: …` 测试
- `chore: …` 构建、依赖、杂务

一次提交只做一类事；内容多就分批。破坏性变更在正文写 `BREAKING CHANGE:`。

## 发布

- 版本号唯一来源是 `VERSION`；只有应用代码或配置变化才升版本，升版本前必须经维护者
  确认，一次提交内只升一次。
- 更新说明写在 `CHANGELOG.md`（Keep a Changelog 格式）。
- 发布流程见 `doc-kit-release` skill：跑门禁 → 更新 CHANGELOG → 用户确认 → 打
  `v<版本>` tag → release 工作流构建并创建 Release。
- 提交、打 tag、push 与创建 Release 都是独立的对外动作，逐项确认。

## 合并前检查

- [ ] 全量测试通过（Linux 上不应有失败；Windows 的已知 skip 有原因）。
- [ ] `doc_lint.py` 0 error / 0 warning。
- [ ] 行为变化有先失败后通过的用例。
- [ ] 中英资产与消息键同步；`kit/skills/zh` 与 `.claude/skills` 一致。
- [ ] 相关文档、设计说明与 `CHANGELOG.md` 已更新。
- [ ] 没有提交草稿本、临时文件、密钥或本机路径。

## 报告问题

请带上：复现步骤、期望与实际结果、Python 版本与操作系统、相关日志或测试输出。
安全问题不要公开贴出利用细节，先联系维护者。
