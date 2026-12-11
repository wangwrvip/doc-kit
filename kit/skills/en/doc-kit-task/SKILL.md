---
name: doc-kit-task
description: Use when a request should become a task document or an issue should become a bug-fix record: the user says create a task document, turn this request into a task, or bug-fix record.
---

# doc-kit-task

Two document types, two templates and two destinations, all defined in the project documentation; this skill only handles "create from the template, continue the numbering, and register in the index".

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: turning a request into a task document; turning an issue into a bug-fix record.

Do not use:

- Checking code -> `doc-kit-check`.
- Syncing progress fully (wrap-up, "Completed" entries) -> `doc-kit-sync`; this skill's start handoff only updates "In progress".

## Process

### Task document

1. Read the task document template in `tasks/index.md`. **First apply the `AGENTS.md` convention: decide whether requirement parsing and task breakdown for a new task should start with `superpowers:brainstorming`** (filled in by `doc-kit-init`); if so, clarify goals, boundaries and trade-offs first, then write the sections below.
2. Create `tasks/list/<number>.<name>-task.md`, where number = **the current maximum number in the directory + 1**.
3. Write the description, environment, plan, breakdown, file-level placement and development checklist, development order, definition of done and test plan; during implementation, backfill the implementation, changed files, self-test and task record; points that need a user decision go into the "Decision log".
4. Register it in the "Task navigation" section of `tasks/index.md`.
5. Put evidence in `tasks/res/<number>.<name>/`.
6. **Start handoff.** If this task is what happens next, run
   `doc-kit flow start --task <N>`: it records the task start
   (`.doc-kit/flow.json`), points the progress memory's "In progress" at this
   task, and exposes `doc-kit flow check` / `doc-kit flow close`. Whether to
   start now is the user's call; when it is unclear that this is the current
   task, ask first.

### Bug-fix record

1. Read the issue document template in `bug-fixes/index.md`.
2. Create `bug-fixes/list/<number>.<name>-issue.md`, again with number = current maximum + 1; **always create a new record**. Do not rewrite an existing document even if the title or symptom is the same (to merge an old record, ask the user first).
3. **Copy** evidence such as logs into `bug-fixes/res/<number>.<name>/`; in the document write the location of the copy, not a reference to the original path.
4. Register it in the "Records" table of `bug-fixes/index.md`.

### Both types

After registering a new document, run `python3 tools/doc_kit/doc_lint.py` and fix errors you introduced; use `doc-kit-sync` for wrap-up progress.

## Common mistakes

- Wrong number: starting from 1, or reusing an existing number.
- Writing only the path to evidence instead of copying it.
- Not registering the new document.
- Finding an existing issue with the same name / symptom and rewriting the old document instead of creating a new one: create the next number and leave the old record unchanged.
- Filling in the "Decision log" for the user.

## What not to do

- Do not make requirement decisions for the user.
- Do not decide whether work starts now.
- Do not touch code (a task document writes only the plan).
