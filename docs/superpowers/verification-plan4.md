# 设计第 7 节 V1~V12 对照（计划 4 收尾）

- 执行日期：2026-12-09
- 范围：doc-kit 四份实施计划全部完成后的最终验证
- 依据：`docs/superpowers/specs/2026-11-28-doc-kit-design.md` 第 7 节

| 编号 | 验证内容 | 对应计划 / 任务 / 用例 | 结果 |
| --- | --- | --- | --- |
| V1 | 单元测试全通过、只依赖标准库 | 计划 1~4 的全部测试；最终入口为计划 4 任务 11 Step 6 | `python3 -m unittest discover -s tests`：**417 通过 / 0 失败 / 2 跳过**，退出 0；全部导入只依赖标准库，无第三方依赖 / requirements 文件 |
| V2 | lint 20 条规则的「该报 / 不该报」夹具 | 计划 1 任务 3~10（`tests/test_lint.py`） | 全部通过（含在 V1 全量内） |
| V3 | 真实锚点 slug 回归 | 计划 1 任务 5，`tests/test_lint.py::TestRealAnchors` | 通过（4 个 IOTEG_HPM 真实锚点均可解析） |
| V4 | 钩子契约（异常输入一律放行、项目根解析、中文不乱码） | 计划 2 任务 1~6（`tests/test_hooks.py`） | 全部通过（含在 V1 全量内） |
| V5 | Stop 守卫场景 | 计划 2 任务 5（`tests/test_hooks.py`） | 全部通过（含在 V1 全量内） |
| V6 | 安装器场景（幂等、不覆盖、合并、卸载、选项沿用、自检） | 计划 3 任务 8~15，重点任务 13、15（`tests/test_install.py`） | 全部通过（含在 V1 全量内） |
| V7 | 对 IOTEG_HPM 只读运行 | 计划 1 任务 14 Step 3 | 1.93 s；70 error / 416 warning / 0 被基线抑制；运行前后 `git status --porcelain` 完全一致（进度记忆条目 2）。设计要求点名的三类已知问题均有命中：索引超长（I02 6）、经验记忆超重（M08 4、M05 106）、旧格式条目（M01 44），分规则统计见 `docs/开发文档/记忆/进度记忆.md` 条目 2 |
| V8 | 套件自检（对套件自身 lint；骨架模板可过 lint） | 计划 3 任务 7；计划 4 任务 11 Step 6 | 0 error / 0 warning / 0 条被基线抑制，退出 0 |
| V9 | 反向验证（破坏检查逻辑后用例转红再恢复） | 计划 1 任务 14 Step 5 | L01、M05、`fnmatch_path` 三次破坏均按预期转红，原样还原后 `git diff` 为空（进度记忆条目 2） |
| V10 | 端到端 `claude -p`（可选，需用户同意） | 未做 | 默认不做；需要用户同意并消耗额度后才能执行 |
| V11 | skills 走查；`doc-sync`、`doc-memory` 在套件自己的文档上实跑 | 计划 4 任务 3~9（每个 skill 的 RED / GREEN / REFACTOR）；任务 11 Step 4 实跑 | 7 个 skill 均完成场景走查；实跑记录见 `docs/开发文档/记忆/进度记忆.md` 第 5 条、`docs/开发文档/记忆/经验记忆.md` 的 2026-12-09 条与 `docs/开发文档/测试记录/测试日志.md` 的记录行（本地补充：`.superpowers/sdd/2026-11-30-doc-kit-4-skills-bootstrap/task-11b-v11-report.md`），无阻塞点、未改任何 `SKILL.md` |
| V12 | 钩子命令模板（假的 `python3` / `python` / `py`、shell 兼容、退出码原样传递） | 计划 2 任务 7（`tests/test_hooks.py`） | 全部通过（含在 V1 全量内） |

## 说明

- V2、V4、V5、V6、V12 没有单独的「验收任务」，它们的用例已并入 `tests/` 的套件测试，由 V1 的全量运行统一证明。
- V10 是唯一没有执行的验证：设计明确标注「可选，需用户同意，默认不做」。
- Windows / macOS 真机上的钩子行为没有实测（本机为 Linux），与设计第 9 节的已知限制一致。
