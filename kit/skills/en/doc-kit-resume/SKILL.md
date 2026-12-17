---
name: doc-kit-resume
description: Use when resuming work or picking up a previous session: "resume work", "pick up where we left off", "where did we leave off", "resume the session", or "resume".
---

# doc-kit-resume

Resume a session by summarizing the current task, progress, conflicts and suggested next step; read-only, do not decide for the user.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "resume work", "pick up where we left off", "where did we leave off", or "resume the session".
Do not use: syncing progress (`doc-kit-sync`) or creating tasks (`doc-kit-task`).

## Process

1. Read "In progress" in `memory/progress.md`; read "Completed" entries only when details are needed; `doc-kit flow progress list/show` can be used to query.
2. Read "User settings" in `memory/experience.md`; read the matching chapter only when needed.
3. Locate the task row with `doc-kit flow task show TASK-xxx` (prints location and raw row; do not grep or read `tasks/index.md` in full); completed tasks may be in `archive/*.md`; plans live in `plans/`.
4. Compare progress memory, the task row, unfinished plan items, and `git log`; list inconsistencies item by item.
5. Output a resume summary: current task, related document paths, done/undone, conflicts, suggested next step.

## Output

- A read-only resume summary (no files modified).

## Common mistakes

- Concluding from progress memory alone; ignoring the navigation row or plans; choosing between conflicts for the user.

## What not to do

- Do not modify any files; do not decide for the user; do not auto-commit.
