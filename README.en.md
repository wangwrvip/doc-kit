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
rules, document structure and review process, quality depends on personal
discipline, and a new session or a compacted context loses the thread. The kit
freezes the practices that survived into seven parts, keeps the rules in one
place, turns whatever can be checked into a script, and leaves hooks as the
last safety net for the few things people forget.

The seven parts:

1. `AGENTS.md` / `CLAUDE.md` templates: a common core owned by the kit plus a
   project conventions section owned by the project;
2. document skeletons: `index.md` as the only entry point, overview and detailed
   design, three memory files, code checks, task list, bug-fix records,
   specifications, test design and records;
3. 12 skills (`doc-kit-init / doc-kit-sync / doc-kit-memory / doc-kit-organize /
   doc-kit-check / doc-kit-audit / doc-kit-task / doc-kit-plan / doc-kit-resume /
   doc-kit-i18n / doc-kit-triage / doc-kit-release`) that hold the processes;
4. `doc_lint.py`: 20 documentation rules, standard library only;
5. `doc_symbols.py`: verify that symbols declared in documents exist in code,
   driven by an external JSON rule table;
6. `doc_hooks.py` plus five Claude Code hooks: context injection, check on save,
   progress guard;
7. `install.py`: install, upgrade and uninstall without overwriting project
   content.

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
installing, start `claude` in the project and run `/doc-kit-init` once. It first
reads repository evidence (Linux/bash or Windows/PowerShell, build and test
commands, state of the design documents, existing work records), then asks at
most four questions per round over two rounds, and finally fills the conventions
section, the `CLAUDE.md` supplement and the symbol rule table. Empty overview or
detailed design documents trigger a question about generating them (after
brainstorming); existing specs, plans or task records trigger a question about
importing them into the task list.

Optional plugin: the installer detects superpowers (brainstorming and other
ways of working come from it). If present it reports the version; if missing it
prints the install command, `/plugin install superpowers@claude-plugins-official`
in Claude Code (the CLI equivalent is
`claude plugin install superpowers@claude-plugins-official`). Restart `claude`
after installing. `/doc-kit-init` also asks whether to install it now or use
plain questions instead. `openspec` is not a dependency of the kit.

Interactive install (when `doc-kit init` runs in a real terminal):

1. Prints "Setting up doc-kit: <path>".
2. If kit files were modified by the project, lists them and asks "Overwrite
   all?". Answer `y` to overwrite; Enter keeps them (the command exits 1).
3. If superpowers is installed, reports the version; otherwise asks whether to
   install it now (default yes) and runs `claude plugin install`.
4. If CodeGraph is missing, asks whether to install it (default no) and runs
   `npm install -g @colbymchenry/codegraph`.
5. Prints the action table and "Next: /doc-kit-init".

Pipes and CI environments never prompt; they print the hints instead. `--yes`
selects the non-interactive defaults explicitly.

To upgrade the tool itself, use `pipx reinstall doc-kit` (or
`pip install -U git+...`); to upgrade the kit files in a project, run
`doc-kit upgrade` there again.

**Option 2: run from the source tree**

```sh
python3 /path/to/doc-kit/install.py --target <project>
# inside the project directory --target may be omitted
```

This path shares the same source as option 1 and is useful for trying the kit or
changing the kit itself.

Command-line options:

| Option | Meaning |
| --- | --- |
| `--target DIR` | Target project root; defaults to the current directory |
| `--docs-root PATH` | Documents root relative to the project; default `docs/开发文档` |
| `--preset NAME[,NAME]` | Presets; **none by default**; `c-cpp-embedded` and `windows-powershell` are available, `none` installs nothing |
| `--hooks on\|off` | Install the five hooks (default `on`); `off` removes installed entries |
| `--settings project\|local` | Write hooks to the committable `.claude/settings.json` (default) or the untracked `.claude/settings.local.json` |
| `--python-cmd CMD` | Pin the hook interpreter (for example `py -3`) and use the exec form; `auto` returns to the cross-platform shell form |
| `--force` | Overwrite kit files the project modified; uninstall also removes them |
| `--dry-run` | Print the plan only; write nothing |
| `--uninstall` | Remove the files the kit installed, keeping project content |
| `--yes` | Skip prompts and use the defaults: keep conflicts, install missing superpowers, only hint about CodeGraph |

Running the same command again upgrades; there is no separate `--upgrade`.
Values from the previous run (`--hooks`, `--settings`, `--python-cmd`) are
recorded in the manifest and reused when omitted.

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

- `AGENTS.md` combines a common core block (owned by the kit, replaced on
  upgrade) with a project conventions block (owned by the project, untouched on
  upgrade).
- `CLAUDE.md` references the rules with `@AGENTS.md` and holds only project
  supplements (build and test quick reference, architecture overview, hard
  constraints most easily violated).
- The skeletons include `index.md`, the overview design, the three memory files,
  detailed-design and test-design templates, code-check templates and index, the
  task list and bug-fix records, specifications (document review, code
  conventions), test records and a references directory. Existing files are
  never changed; only missing files are added.
- `tools/doc_kit/kit_manifest.json` records the kit version, the three hook
  choices and a SHA-256 for every kit file; upgrade and uninstall use it to tell
  which files the project modified.

The 12 skills, one job each:

| Skill | When to use | Output |
| --- | --- | --- |
| `doc-kit-init` | First use after installing | Conventions section, supplement, symbol rule table, existing-debt baseline |
| `doc-kit-sync` | End of a round or a stage, or after the progress guard | Rewritten "In progress", one new "Completed" entry, synced design and index documents |
| `doc-kit-memory` | "Remember this lesson / this is a user setting / from now on..." | One merged or new experience-memory entry |
| `doc-kit-organize` | "Organize memory" | Tidied memory files (written back after user review) |
| `doc-kit-check` | "Check this code / check against the rules / re-check" | Code-check document, fixes after confirmation, baseline update |
| `doc-kit-audit` | "Audit the documentation / do design docs match the code" | Documentation audit report |
| `doc-kit-task` | "Create a task document / record this bug" | Task or bug-fix document, index entry, evidence copies, and "In progress" pointed at the task |
| `doc-kit-plan` | "Write an implementation plan / turn this task into a plan / import a plan" | Two-way links between task and plan, plus the index entry |
| `doc-kit-resume` | "Resume work / pick up where we left off / where did we leave off" | Resume summary: current task, progress, conflicts, next step |
| `doc-kit-i18n` | "Update the English assets / sync English / bilingual sync" | Bilingual alignment report and the missing English assets or message keys |
| `doc-kit-triage` | "Triage lint findings / which ones must we fix / handle the baseline" | Triage table (fix / accept / baseline) and a baseline update with re-check |
| `doc-kit-release` | "Cut a release / bump the version / write release notes / tag it" | Version and CHANGELOG entry, release-gate results, the tag or release the user approved |

The five hooks, one job each:

| Event | Behavior |
| --- | --- |
| SessionStart | Inject a summary of the progress memory's "In progress" section on start, resume or after compaction |
| UserPromptSubmit | Record the turn start; detect "temporary task" and "context running out" keywords and remind |
| PostToolUse | Run lint right after a document is saved; remind when a new document is not linked from any index |
| PreCompact | Give a summary instruction before compaction: keep the task, memory paths, unfinished steps and open decisions |
| Stop | Progress guard: block once when code changed but progress memory did not, pointing at `/doc-kit-sync`; with a flow state it also lists artifact gaps |

Every hook is fail-open: an internal error releases the turn and never blocks
work because of a kit failure.

## Workflow: from kickoff to close

After installation and `/doc-kit-init`, a normal task needs only two skills:
**`doc-kit-task` to start, `doc-kit-sync` to close**. The `doc-kit flow
start/check/close` commands are called by those skills; you do not run them by
hand.

| Stage | What you say | Skill | What happens automatically | What you do |
| --- | --- | --- | --- | --- |
| Start | "Create a task document for ... and start now" | `doc-kit-task` | Creates the task document and index entry; after you confirm the start, runs `flow start` to record the base point and point "In progress" at the task | Confirm scope and whether to start now |
| Build | — | — | — | Update design/docs first, then code; write tests; use `doc-kit-memory` for reusable lessons |
| Close | "Sync progress" | `doc-kit-sync` | Runs `flow check` when flow state exists; on success `flow close` writes a "Completed" skeleton; then runs `doc_lint` | Fill the gaps, complete the skeleton's conclusion and verification, confirm designs and indexes are in sync |

Minimal loop:

```text
You: Create a task for the login captcha and start now
Claude: doc-kit-task → task document + index entry + flow start

(build, test, update docs)

You: Sync progress
Claude: doc-kit-sync → flow check → fill gaps → flow close
        → complete the "Completed" entry → doc_lint
```

- If you only say "note this task" and do not confirm the start, the task
  document is created but `flow start` is not run; run it later when you begin.
- Closing works without flow state: `doc-kit-sync` rewrites "In progress" and
  adds a "Completed" entry directly, just without the scripted checks.
- Manual commands: `doc-kit flow start --task N`; from a source checkout use
  `python3 install.py flow start --task N`.

Checks at close:

| Check | Failure level | Trigger |
| --- | --- | --- |
| Task document, index entry, "In progress" | strong | always |
| Module design and change log | strong | changes match `flow.modules` |
| Test case execution log | strong | test files changed this round |
| Test design module row, test log, test report | warning | corresponding artifact exists |
| Unmapped code changes | warning | code changed but matched no module |

`--strict` promotes warnings to errors and `--json` produces machine-readable
output; exit code 0 means pass, 1 a strong failure, 2 a state or configuration
error. Mappings and details are in "Flow checks" below.

Optional skills, when the situation calls for them:

| Situation | Skill |
| --- | --- |
| Record a lesson, user setting or pitfall | `doc-kit-memory` |
| Check code against the project rules | `doc-kit-check` |
| Audit docs against the code | `doc-kit-audit` |
| Turn a task into an implementation plan | `doc-kit-plan` |
| Resume after an interruption | `doc-kit-resume` |
| Triage lint findings | `doc-kit-triage` |
| Sync Chinese/English assets | `doc-kit-i18n` |
| Organize experience/progress memory | `doc-kit-organize` |
| Release | `doc-kit-release` |

After an interruption, run `/doc-kit-resume` before continuing; release after
the task is closed, with `/doc-kit-release`.

## Turning it off

Any one of these works:

1. Temporarily: set `DOC_KIT_HOOKS=off`; every hook releases immediately.
2. By configuration: set `hooks.enabled` to `false` in
   `tools/doc_kit/config.json`.
3. By removing the entries: run
   `python3 install.py --target . --hooks off` in the project root; a later
   install command can add them back.

Do not use Claude Code's `disableAllHooks`: it also disables other hooks.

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

- **Allowed Windows skips.** CI runs the full suite on Windows; the following
  cases are skipped with a reason instead of being fixed: tests that need
  administrator rights to create symlinks, tests that depend on `umask` or
  executable bits, hook tests that depend on a POSIX shell, and the shell-form
  behavior when Git Bash is missing. Other platform differences must be fixed.
- **Real Windows and macOS hardware was not tested manually**; only CI covers
  them. macOS runs the full suite on `macos-15-intel` (Intel, Python 3.8) and
  `macos-latest` (Python 3.12); the development machine is Linux. Windows hook
  behavior follows the documented design (Git Bash, the `py` launcher, the
  built-in placeholder programs). Without Git Bash the shell-form command falls
  back to PowerShell and does not run (the failure is non-blocking); use
  `--python-cmd` to switch to the exec form.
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

- Run all tests: `python3 -m unittest discover -s tests` (591 tests, 2 skipped
  on Linux). Single file: `python3 -m unittest tests.test_docs -v`.
- Scenario harness: `python3 tests/skill_scenarios.py prepare <scenario>` builds
  a seeded project with the kit installed and prints the temp directory and a
  `prompt.md`; give the prompt to a subagent, then check its work with
  `python3 tests/skill_scenarios.py check <scenario> <tempdir> <report>`. The
  scenarios are `doc-kit-sync`, `doc-kit-sync-temp`, `doc-kit-memory`,
  `doc-kit-organize`, `doc-kit-check`, `doc-kit-audit`, `doc-kit-task`,
  `doc-kit-task-problem`, `doc-kit-init` and `doc-kit-init-filled`.
- Self-hosting: the kit repository is its own first installed project. Running
  `python3 install.py --target .` in the kit root makes the installer recognize
  "target equals source" and only record hashes; the kit uses its own process
  while being developed, which also exercises the installer.
- Contributing: see [CONTRIBUTING.md](CONTRIBUTING.md) (Chinese).
