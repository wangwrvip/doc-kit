---
name: doc-kit-task
description: Use when a request should become a task or an issue should become a bug-fix record: the user says create a task document, turn this request into a task, or bug-fix record.
---

# doc-kit-task

The task layer has two pieces: the navigation table in `tasks/index.md` and the task ledger in `memory/progress.md`. This skill registers a new task in the navigation table, creates a plan only when needed, and hands the task off; it no longer creates one large document per task.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: registering a request as a task; turning an issue into a bug-fix record.

Do not use:

- Checking code -> `doc-kit-check`.
- Syncing progress fully (wrap-up, "Completed" entries) -> `doc-kit-sync`; this skill's start handoff only updates "In progress".

## Process

### Registering a task

1. Read the "Task navigation" table in `tasks/index.md`. **First apply the `AGENTS.md` convention: decide whether requirement parsing and task breakdown for a new task should start with `superpowers:brainstorming`** (filled in by `doc-kit-init`); if so, clarify goals, boundaries and trade-offs first.
2. Add one row: `TASK-<id>` (at least three zero-padded digits, e.g. `TASK-001`; beyond 999 use four digits, e.g. `TASK-1000`), title, requirement, design, test case, review, module, status, plan. Number = the current maximum in the table + 1 (use `doc-kit flow task next-id` on large projects instead of reading the whole index); write `—` in the requirement column for pure refactors and chores.
3. Write link paths relative to the docs root; write `—` when absent. Create a new requirement card at `requirements/REQ-xxx.md` first (a new requirement must have a REQ); design and test cases are one file per module.
4. **Create a plan only for complex tasks.** When the task spans phases or modules, or needs a decision record, use `doc-kit-plan` to create `tasks/plans/TASK-<id>.md` with decisions only; do not create it by default. Put evidence in `tasks/res/TASK-<id>/`.
5. **Start handoff.** If this task is what happens next, run `doc-kit flow start --task <N>`: it records the start, points the progress memory's "In progress" at this task, and writes the requirement / design / test-case / review paths. Whether to start now is the user's call; if it is unclear that this is the current task, ask first.

### Bug-fix record

1. Read the issue document template in `bug-fixes/index.md`.
2. Create `bug-fixes/list/<number>.<name>-issue.md`, again with number = current maximum + 1; **always create a new record**. Do not rewrite an existing document even if the title or symptom is the same (to merge an old record, ask the user first).
3. **Copy** evidence such as logs into `bug-fixes/res/<number>.<name>/`; in the document write the location of the copy, not a reference to the original path.
4. Register it in the "Records" table of `bug-fixes/index.md`.

### Both types

After registering, run `python3 tools/doc_kit/doc_lint.py` and fix errors you introduced; use `doc-kit-sync` for wrap-up progress.

## Common mistakes

- Creating another all-in-one task document: task facts belong in the progress ledger; the navigation table holds only links.
- Wrong number: starting from 1, or reusing an existing number.
- Writing only the path to evidence instead of copying it.
- Not registering the new task in the navigation table.
- Finding an existing issue with the same name / symptom and rewriting the old document instead of creating a new one: create the next number and leave the old record unchanged.
- Filling in the decision log for the user.

## What not to do

- Do not make requirement decisions for the user.
- Do not decide whether work starts now.
- Do not touch code (a task writes only the plan).
