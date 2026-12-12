# doc-kit: a portable documentation-driven development kit

[![test](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml/badge.svg)](https://github.com/wangwrvip/doc-kit/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/wangwrvip/doc-kit)](https://github.com/wangwrvip/doc-kit/releases)
[![License-MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![python-3.8](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)

A set of rules, document skeletons, memory files and check loops that can be
moved as a whole. Install it into any project and working with Claude Code
follows the same habits as the project it came from: documents first, memory
kept current, checks run by scripts, and every check landing in a fixed file.

[Chinese README](README.md)

## What it is

It addresses convention drift when AI writes code: every project invents its own
rules, structure and review process, quality depends on personal discipline, and
a new session loses the thread. The kit freezes the practices that survived into
seven parts, keeps rules in one place, turns checkable things into scripts, and
leaves hooks as the last safety net.

1. `AGENTS.md` / `CLAUDE.md` templates: a kit-owned core plus project conventions.
2. Document skeletons: one entry point, overview and detailed design, three memory
   files, code checks, task navigation, bug-fix records, specifications, test
   design and records.
3. 12 skills (`doc-kit-init / doc-kit-sync / doc-kit-memory / doc-kit-organize /
   doc-kit-check / doc-kit-audit / doc-kit-task / doc-kit-plan / doc-kit-resume /
   doc-kit-i18n / doc-kit-triage / doc-kit-release`).
4. `doc_lint.py`: 20 documentation rules, standard library only.
5. `doc_symbols.py`: verify that symbols declared in documents exist in code.
6. `doc_hooks.py` plus five hooks: context injection, check on save, progress guard.
7. `install.py`: install, upgrade and uninstall without overwriting project content.

## Install

Requirement: Python 3.8+ (standard library only). On Windows the hooks need Git
Bash, because the hook command is handed to a shell by default; Linux and macOS
use the system shell.

**Option 1: install as a command-line tool (recommended)**

```sh
pipx install git+https://github.com/wangwrvip/doc-kit.git
# or: python3 -m pip install git+https://github.com/wangwrvip/doc-kit.git
# from a source checkout: pipx install /path/to/doc-kit  (building needs setuptools>=61)

cd <project>
doc-kit init
```

`doc-kit init` and `doc-kit upgrade` install into the current directory
(equivalent to `--target .`); `doc-kit uninstall` removes the kit. After
installing, start `claude` in the project and run `/doc-kit-init` once. It reads
repository evidence, asks at most four questions per round over two rounds, then
fills the conventions section, the `CLAUDE.md` supplement and the symbol rule
table. Empty design documents trigger a question about generating them; existing
specs, plans or task records trigger a question about importing them.

Optional plugin: the installer detects superpowers and reports its version; if
missing it prints `/plugin install superpowers@claude-plugins-official` in Claude
Code (CLI: `claude plugin install superpowers@claude-plugins-official`).
`/doc-kit-init` also asks whether to use it or plain questions; `openspec` is not
a dependency.

Interactive install (real terminal) prints the target, asks once whether to
overwrite modified kit files (`y` overwrites, Enter keeps and exits 1), asks
whether to install missing superpowers (default yes) and CodeGraph (default no),
then prints the action table and "Next: /doc-kit-init". Pipes and CI never prompt;
`--yes` selects the non-interactive defaults.

To upgrade the tool itself, use `pipx reinstall doc-kit` (or
`pip install -U git+...`); to upgrade kit files in a project, run
`doc-kit upgrade` there again.

**Option 2: run from the source tree**

```sh
python3 /path/to/doc-kit/install.py --target <project>
# inside the project directory --target may be omitted
```

Command-line options:

| Option | Meaning |
| --- | --- |
| `--target DIR` | Target project root; defaults to the current directory |
| `--docs-root PATH` | Documents root relative to the project; default `docs/开发文档` |
| `--preset NAME[,NAME]` | Presets; none by default; `c-cpp-embedded` and `windows-powershell` are available |
| `--hooks on\|off` | Install the five hooks (default `on`) |
| `--settings project\|local` | Write hooks to `.claude/settings.json` (default) or the untracked `.claude/settings.local.json` |
| `--python-cmd CMD` | Pin the hook interpreter (for example `py -3`); `auto` returns to the shell form |
| `--force` | Overwrite kit files the project modified; uninstall also removes them |
| `--dry-run` | Print the plan only; write nothing |
| `--uninstall` | Remove installed kit files, keeping project content |
| `--yes` | Skip prompts and use the defaults |

Running the same command again upgrades; there is no separate `--upgrade`.
Values from the previous run are recorded in the manifest and reused.

## What gets installed

The target project gains exactly these additions:

```text
<project>/
├── AGENTS.md                    created, or two managed blocks appended
├── CLAUDE.md                    created, or an @AGENTS.md managed block inserted at the top
├── .gitignore                   managed block added: ignore the scratchpad
├── .claude/
│   ├── settings.json            five hook entries merged; existing content and other hooks kept
│   └── skills/doc-kit-*/        12 skills
├── tools/doc_kit/               scripts + config.json + doc_symbols.json + kit_manifest.json
└── docs/开发文档/               missing skeleton files only
```

- `AGENTS.md` combines a kit-owned core block (replaced on upgrade) with project
  conventions (untouched on upgrade); `CLAUDE.md` references it with `@AGENTS.md`
  and holds only project supplements.
- The skeletons cover the entry point, overview and detailed design, three memory
  files, test design and per-module cases, code checks, task navigation, bug
  fixes, specifications, test records and references. Existing files are never
  changed; only missing files are added.
- `tools/doc_kit/kit_manifest.json` records the version, hook choices and a
  SHA-256 per file; upgrade and uninstall use it to detect project modifications.

The 12 skills, one job each:

- `doc-kit-init`: first use after installing (conventions, supplement, symbol table, baseline).
- `doc-kit-sync` / `doc-kit-memory` / `doc-kit-organize`: progress, one lesson, memory cleanup.
- `doc-kit-check` / `doc-kit-audit`: code checks and documentation audits.
- `doc-kit-task` / `doc-kit-plan`: task navigation rows and two-way plan links.
- `doc-kit-resume` / `doc-kit-i18n` / `doc-kit-triage`: resume, bilingual sync, lint triage.
- `doc-kit-release`: version, CHANGELOG, release gate, tag.

The five hooks, one job each:

- SessionStart injects "In progress" plus a matching experience pointer.
- UserPromptSubmit records the turn start and detects temporary-task / context-low keywords.
- PostToolUse runs lint after a document is saved and flags unindexed new documents.
- PreCompact asks for a summary that keeps the task, memory paths, unfinished steps and open decisions.
- Stop blocks once when code changed but progress memory did not; with flow it lists gaps.

Every hook is fail-open: an internal error releases the turn and never blocks
work because of a kit failure.

## Workflow: from kickoff to close

After installation and `/doc-kit-init`, a normal task needs only two skills:
**`doc-kit-task` to start, `doc-kit-sync` to close**. The `doc-kit flow
start/check/close` commands are called by those skills.

| Stage | What you say | Skill | What happens automatically | What you do |
| --- | --- | --- | --- | --- |
| Start | "Turn this request into a task and start now" | `doc-kit-task` | Adds a TASK row to the navigation table; creates a requirement card when needed; after you confirm, runs `flow start` | Confirm scope and whether to start now |
| Build | — | — | — | Update design/docs first, then code; write tests; use `doc-kit-memory` for reusable lessons |
| Close | "Sync progress" | `doc-kit-sync` | `flow check` → fill gaps → `flow close` writes an entry with the TASK ID → `doc_lint` | Complete the conclusion and verification, confirm designs and indexes are in sync |

The task layer has two pieces: the navigation table in `tasks/index.md` and the
ledger in `memory/progress.md`. Five facts stand alone and are traced by ID:

- Requirement: `requirements/REQ-xxx.md` (why, acceptance criteria).
- Task: navigation row + progress memory (who, how far).
- Design: `detailed-design/<module>/README.md` (how it is implemented).
- Test case: `detailed-design/test-design/cases/<module>.md` (how it is verified).
- Results / review: `test-records/`, `code-review/` (what ran, review conclusion).

Minimal loop:

```text
You: Turn this request into a task and start now
Claude: doc-kit-task → navigation row + requirement card if needed → flow start

(build, test, update docs)

You: Sync progress
Claude: doc-kit-sync → flow check → fill gaps → flow close → doc_lint
```

- If you only say "note this task" and do not confirm the start, it is registered
  but `flow start` is not run.
- Closing works without flow state: `doc-kit-sync` rewrites "In progress" and
  adds a "Completed" entry directly.
- Manual commands: `doc-kit flow start --task N`; from a source checkout use
  `python3 install.py flow start --task N`. Before changing a module, run
  `doc-kit flow context <path>` to see which documents to read.

Checks at close:

| Check | Failure level | Trigger |
| --- | --- | --- |
| Task navigation row, "In progress" | strong | always |
| Module design and change log | strong | changes match `flow.modules` |
| Test case execution log | strong | test files changed this round |
| Requirement / design / test-case / review links | warning (`trace_level`) | the row has a link whose file is missing |
| Test design module row, test log, test report | warning | corresponding artifact exists |

`--strict` promotes warnings to errors and `--json` produces machine-readable
output; exit code 0 means pass, 1 a strong failure, 2 a state or configuration
error. Mappings and details are in "Flow checks" below.

Optional skills: `doc-kit-memory` (lessons), `doc-kit-check` (code review),
`doc-kit-audit` (docs audit), `doc-kit-plan` (implementation plan),
`doc-kit-resume` (resume), `doc-kit-triage` (triage lint), `doc-kit-i18n`
(Chinese/English sync), `doc-kit-organize` (memory cleanup), `doc-kit-release`
(release). After an interruption, run `/doc-kit-resume`; release after the task
is closed, with `/doc-kit-release`.

## Turning it off

Any of these works: set `DOC_KIT_HOOKS=off` (temporary); set `hooks.enabled` to
`false` in `tools/doc_kit/config.json`; or run
`python3 install.py --target . --hooks off` in the project root. Do not use Claude
Code's `disableAllHooks`: it also disables other hooks.

## Upgrade and uninstall

Upgrading means running the install command again. The installer compares each
file with the hash in `kit_manifest.json`:

- matching hash: replaced with the kit's new version;
- different hash (the project changed it): **kept with a warning** unless
  `--force` is given;
- `config.json` and `doc_symbols.json` are written only on the first install;
  later installs merge missing default keys only;
- document skeletons only add missing files, `AGENTS.md` only replaces the
  common core block, and the conventions body and `CLAUDE.md` supplement stay
  untouched;
- old 0.4.x skill directories (`.claude/skills/doc-*`) are cleaned up on upgrade:
  unmodified ones are removed, modified ones are kept with a notice, so Claude
  never loads both the old and the new processes.

Uninstall with `python3 install.py --target . --uninstall`:

- removes kit files that are recorded in the manifest and unmodified (modified
  ones are kept with a notice; `--force` removes them too);
- removes the common core block from `AGENTS.md` and the reference block from
  `CLAUDE.md`;
- strips only the begin/end markers of the project conventions block and keeps
  the body, because it was filled in by the project;
- keeps the `.gitignore` managed block while the scratchpad file exists, and
  removes it otherwise;
- removes the kit hook entries from `.claude/settings.json` and
  `.claude/settings.local.json`;
- always keeps document skeletons, the conventions body, the `CLAUDE.md`
  supplement, and the progress and experience memory files.

## Flow checks (optional)

`doc-kit flow` decides whether the documents that should exist actually do. It
checks presence, structure, numbering, dates and path mappings only — never
content quality — and the hooks stay fail-open.

```sh
doc-kit flow start --task 4   # record the task start, point "In progress" at task 4
doc-kit flow check            # check task doc, index, module change log, test records...
doc-kit flow close            # after checks pass, add a "Completed" skeleton and clear state
```

Module mappings live under `flow.modules` in `tools/doc_kit/config.json`:
`{"name": "calc", "paths": ["src/calc/**"], "design": "detailed-design/calc/README.md"}`.
`flow.test_paths` defines what counts as a test change; `require_report` turns the
test report into an error; `strict` turns every warning into an error. Missing
module mappings, a non-git project or absent configuration degrade to warnings.

## Known limitations

- **Allowed Windows skips.** CI runs the full suite on Windows; only cases that
  need administrator symlinks, `umask` / executable bits, a POSIX shell, or Git
  Bash are skipped with a reason. Other platform differences must be fixed.
- **Real Windows and macOS hardware was not tested manually**; CI covers them
  (macOS on `macos-15-intel` and `macos-latest`; development is on Linux). Windows
  hook behavior follows the design (Git Bash, `py`, placeholder programs);
  without Git Bash the shell form falls back to PowerShell and does nothing —
  use `--python-cmd` for the exec form.
- Hook behavior follows Claude Code **2.1.332** and its documentation (page last
  modified 2026-11-25). Semantics may change between versions; every hook is
  fail-open, so a break means "does nothing", not "blocks work".
- End-to-end `claude -p` verification (V10 in the design) **was not done**.
  Hooks are covered by unit tests such as `tests/test_hooks.py`; skills have a
  scenario harness in `tests/skill_scenarios.py`.
- The kit is only guaranteed for Claude Code. `AGENTS.md` is a generic file, so
  other tools can read the rules, but skills and hooks are not adapted.
- Bilingual assets live in `kit/**/zh` and `kit/**/en`; standard library only,
  Python 3.8+.

## Developing the kit

- Run all tests: `python3 -m unittest discover -s tests`; one file:
  `python3 -m unittest tests.test_docs -v`.
- Scenario harness: `python3 tests/skill_scenarios.py prepare <scenario>` builds a
  seeded project and a `prompt.md`; hand it to a subagent, then run
  `... check <scenario> <tempdir> <report>`. Scenarios: `doc-kit-sync`,
  `doc-kit-sync-temp`, `doc-kit-memory`, `doc-kit-organize`, `doc-kit-check`,
  `doc-kit-audit`, `doc-kit-task`, `doc-kit-task-problem`, `doc-kit-init`,
  `doc-kit-init-filled`.
- Self-hosting: `python3 install.py --target .` in the kit root only records hashes.
- Contributing: see [CONTRIBUTING.md](CONTRIBUTING.md) (Chinese).
