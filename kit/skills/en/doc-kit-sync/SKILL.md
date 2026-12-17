---
name: doc-kit-sync
description: Use when wrapping up a round of work: a stage is complete, the user says sync progress, update progress memory or record progress, or the progress guard has just reminded you.
---

# doc-kit-sync

Sync progress at the end of a round: write "Completed", update affected documents, and self-check. `memory/progress.md` is the task ledger; entries keep only conclusions and pointers.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: a stage is complete; the user says "sync progress", "update progress memory", or "record progress"; after the progress guard reminder.
Do not use: recording a lesson (`doc-kit-memory`), organizing memory (`doc-kit-organize`), or a temporary-task round (enter, report, stop).

## Process

Use `doc-kit flow progress list/show` when you need progress entries; do not read the whole progress file.

1. Collect this round's changes (`git status --porcelain`, `git diff --stat`, and edited files); no changes → report only.
2. If the user declared a temporary task → do not write progress; report one line and stop.
3. If `.doc-kit/flow.json` exists, run `doc-kit flow check`; prefer `doc-kit flow close` to finish (checks, writes the Completed skeleton, archives automatically, clears state); fill missing docs first, then the conclusion/verification.
4. Without flow state: rewrite "In progress" ("(none)" when done); add one entry at the top of "Completed" starting with `- <number> (<date>) **TASK-xxx title**` with conclusion, verification and related requirement/design/test case/review; number continues from the previous entry; each entry ≤ 60 lines.
5. Sync documents per this round's changes: update `index.md` for doc add/delete/rename; update module design and change log for interface/flow changes; update task/requirement/case/test/convention docs and indexes; record reusable lessons in experience memory.
6. When task conclusions change, locate the `tasks/index.md` row with `doc-kit flow task show TASK-xxx` (do not grep or read the whole file) and update only that row and related paths; register new documents in `index.md`.
7. Self-check: `python3 tools/doc_kit/doc_lint.py`; when symbol rules are non-empty run `python3 tools/doc_kit/doc_symbols.py`; fix errors.
8. Report files written, check results, and open decisions.

## Output

- Rewritten "In progress" + one new "Completed" entry + synced index/design documents.

## Common mistakes

- Running-log entries; missing TASK ID/related paths; appending at the bottom; forgetting "In progress"; unregistered docs; recording temporary tasks; running `git commit` along the way.

## What not to do

- Do not commit; do not change unrelated documents; do not decide conflicts for the user.
