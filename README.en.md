# doc-kit: a portable documentation-driven development kit

[![test](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml/badge.svg)](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/wangwrvip/doc-kit)](https://github.com/wangwrvip/doc-kit/releases)
[![License-MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![python-3.8](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)

[Chinese](README.md)

Install a shared set of rules, document skeletons, memory files, skills and check
scripts into any project so Claude Code follows one consistent way of working:
documentation first, prompt recording, and script-checked quality.

## What it is

doc-kit prevents convention drift and context loss while AI codes: the reusable core
rules live in `AGENTS.md`, project conventions stay in their own block; requirements,
designs, test cases, test records and code reviews are separate facts, while the task
layer is navigation only; checks run as scripts and hooks cover only the easiest-to-miss
cases.

## Install

Requires Python 3.8+ and only the standard library. Linux and macOS work directly;
Windows needs Git Bash for hook commands.

```sh
pipx install git+https://github.com/wangwrvip/doc-kit.git
cd <project>
doc-kit init            # install into the current directory (same as --target .)
# or from a source checkout: python3 install.py --target <project>
```

Start `claude` in the project and run `/doc-kit-init` once: it inspects repository
evidence, asks at most two rounds of questions about platform, build/test commands,
design docs and history, then fills the conventions block, `CLAUDE.md` supplement,
symbol rule table and legacy baseline.

Interactive installation uses terminal single-select menus for language, overwriting
project-modified files, and optional superpowers / CodeGraph installation (↑/↓ + Enter,
number shortcuts); non-interactive runs and `--yes` use defaults.

Useful options: `--target DIR`, `--docs-root PATH`, `--preset c-cpp-embedded,windows-powershell|none`,
`--hooks on|off`, `--settings project|local`, `--python-cmd CMD`, `--force`, `--dry-run`,
`--uninstall`, `--yes`. `doc-kit init` and `doc-kit upgrade` both install into the current
directory; running the same command again upgrades.

## What gets installed

```text
AGENTS.md / CLAUDE.md        reusable core block + project conventions; CLAUDE.md references rules
.claude/skills/doc-kit-*/    12 skills
.claude/settings.json        5 hooks (disable with --hooks off or DOC_KIT_HOOKS=off)
tools/doc_kit/               doc_lint.py, doc_symbols.py, doc_flow.py, config.json, manifest
docs/开发文档/               27 skeleton documents (only missing files are added)
```

Upgrade compares SHA-256 hashes in `kit_manifest.json`: files modified by the project are
kept with a warning (`--force` overwrites); skeletons only fill gaps and the rules block
only replaces the common core.

The 12 skills: `doc-kit-init` (first-time conventions), `doc-kit-sync` (wrap-up progress),
`doc-kit-memory` (lessons/settings), `doc-kit-organize` (memory cleanup), `doc-kit-check`
(code checks), `doc-kit-audit` (docs audit), `doc-kit-task` (create tasks/bug-fix records,
recommend task tiers), `doc-kit-plan` (task-plan links), `doc-kit-resume` (resume session),
`doc-kit-i18n` (bilingual assets), `doc-kit-triage` (lint triage), `doc-kit-release`
(release).

Five fail-open hooks: SessionStart injects an "In progress" digest; UserPromptSubmit
detects temporary tasks and "context low"; PostToolUse lints saved documents; PreCompact
reminds you to write progress back; Stop reminds once when code changed without progress
updates and runs a read-only flow check.

## Workflow: from kickoff to close

After `/doc-kit-init`, remember two skills for normal work: **`doc-kit-task` to start,
`doc-kit-sync` to close**. Flow commands:

```sh
doc-kit flow start --task N    # record the start and point "In progress" at task N
doc-kit flow check             # check artifacts for the task tier
doc-kit flow close             # write the "Completed" skeleton, archive, clear state
doc-kit flow context <path>    # show requirement/design/case/review docs for a module
doc-kit flow progress list/show  # read progress memory without loading the whole file
```

### Four task tiers

Each task records a tier in the `Tier` column of the task navigation table (`tweak`,
`native`, `full`, `hotfix`; old 9-column tables without the column default to `full`).
When creating a task, `doc-kit-task` analyzes the request and code impact, recommends a
tier with reasons, and the user confirms or picks another via a selection menu. During
work, escalation signals (cross-module changes, new capability, API/data/architecture
changes, or changed files over `flow.escalate_files`, default 6) pause and let the user
continue or upgrade to `full`.

| Tier | Use for | Required artifacts | Not required / trimmed checks |
| --- | --- | --- | --- |
| `tweak` | Simple tasks: config, docs, prompts, single-point edits | Task row + progress memory + a short brief in `tasks/plans/TASK-xxx.md`; update existing design change logs when module behavior changes | No REQ, new design, test cases, review, or test records; flow checks task, progress, plan, and matched module change logs |
| `native` | Medium tasks: regular features with controlled scope | REQ card + module design (with change log) + code review + task/progress; add one minimal test record when tests change | No test-case docs, test report, or standalone plan; checks REQ/design/review links and the minimal test record |
| `full` | Complex tasks: cross-module, new capability, API/data/architecture changes | Requirement, design, test-case docs, test records (log/execution/report), code review, plan, task/progress | None; keeps the full traceability chain and all artifact checks |
| `hotfix` | Fixing existing behavior bugs without new capability/API/architecture | Task row + progress memory + `bug-fixes/list/N.<name>-issue.md` (symptom, root cause, fix, regression evidence); failing reproduction/regression evidence first | No REQ/design/test cases/review; checks task, progress, and the bug-fix document |

The task layer has two pieces: the navigation table in `tasks/index.md` and the ledger in
`memory/progress.md`; requirements, designs, test cases, test records and code reviews
stay separate and link by ID. Minimal loop:

```text
You: Turn this request into a task and start now
Claude: doc-kit-task (analyze -> recommend tier -> user selects -> register) -> flow start
You: Sync progress
Claude: doc-kit-sync -> flow check -> fill gaps -> flow close -> doc_lint
```

Close checks follow the task tier; `--strict` promotes warnings to errors and `--json`
gives machine output; exit code 0 pass, 1 strong failure, 2 state/config error. Module
mappings, `flow.test_paths`, `require_report` and `flow.escalate_files` live in
`tools/doc_kit/config.json`; details are in the project documentation guide.

## Turning it off

1. Temporarily: set `DOC_KIT_HOOKS=off`.
2. Config: set `hooks.enabled` to `false` in `tools/doc_kit/config.json`.
3. Remove entries: `python3 install.py --target . --hooks off` (reinstall restores them).

Do not use Claude Code's `disableAllHooks`, which disables other hooks too.

## Upgrade and uninstall

- Upgrade: run `doc-kit upgrade` again (or `python3 install.py --target <project>`); only
  unmodified kit files are replaced, project-modified files are kept with warnings, and
  missing skeleton files are added.
- Uninstall: `python3 install.py --target . --uninstall`. Removes unmodified kit files and
  hook entries; project conventions, supplements, document content and memory are kept.
- Conflicting or modified files are kept unless `--force` is given.

## Known limitations

- Real Windows and macOS machines were not tested; only CI covers them (some Windows cases
  skip for admin rights or POSIX shell requirements), and the dev machine is Linux. Windows
  hooks need Git Bash or `--python-cmd` for exec form.
- Hook behavior follows Claude Code **2.1.332**; later versions may change semantics, but
  hooks are fail-open and only stop working rather than blocking.
- End-to-end `claude -p` verification was not done; skills are covered by structural and
  scenario tests.
- Only Claude Code is guaranteed; `AGENTS.md` is readable by other tools but skills and
  hooks are not adapted.
