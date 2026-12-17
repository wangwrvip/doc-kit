---
name: doc-kit-task
description: Use when a request should become a task or an issue should become a bug-fix record: the user says create a task document, turn this request into a task, or bug-fix record.
---

# doc-kit-task

Register a requirement as a task or record a problem as a bug-fix document. The task layer has only the `tasks/index.md` navigation table and the `memory/progress.md` ledger.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "create a task document", "turn this request into a task", or "bug-fix record".
Do not use: checking code (`doc-kit-check`) or syncing progress (`doc-kit-sync`).

## Registering a task

1. Query existing tasks with `doc-kit flow task show|list|search` and get the next ID with `doc-kit flow task next-id`; do not grep or read `tasks/index.md` in full; follow the `AGENTS.md` convention and use `superpowers:brainstorming` first when required.
2. **Analyze and recommend a tier**: read the request and inspect related modules/files; recommend `hotfix` (existing behavior bug), `tweak` (small change), `native` (regular feature needing REQ + design + review), or `full` (complex/cross-module/architecture) with reasons and affected modules; present choices and let the user confirm or pick another; no typed parameters.
3. Add one row: `TASK-<id>` (at least three zero-padded digits), title, tier, requirement, design, test case, review, module, status, document; number = current maximum + 1 (use `doc-kit flow task next-id`); write `—` for pure refactors/chores. When editing an existing row, use only the location and raw row printed by `flow task show`.
4. Create artifacts for the tier: `tweak` writes a short target/scope/acceptance brief in `tasks/plans/TASK-xxx.md`; `native` creates the REQ card, module design, and code review; `full` uses the full requirement/design/case/review/plan chain; `hotfix` creates `bug-fixes/list/N.<name>-issue.md` registered in `bug-fixes/index.md` with symptom, root cause, fix, and regression evidence.
5. Write docs-root-relative paths; register new documents in `index.md`.
6. Start handoff: when the user confirms starting, run `doc-kit flow start --task <N>` (records the base and switches "In progress"); whether to start now is the user's call.

## Bug-fix record

1. Read the template in `bug-fixes/index.md`.
2. Create `bug-fixes/list/<number>.<name>-issue.md` (number = current maximum + 1; always a new record); do not overwrite old records (ask before merging).
3. **Copy** evidence into `bug-fixes/res/<number>.<name>/` and write the copy location in the document.
4. Register it in the `bug-fixes/index.md` records table.

## Output

- Navigation row (or issue document + evidence copies) and started state after user confirmation.

## Common mistakes

- Creating a big all-in-one task document; wrong ID; citing original paths instead of copying evidence; missing registration; rewriting an existing same-name issue.

## What not to do

- Do not decide requirements for the user; do not decide whether to start now; do not auto-commit.
