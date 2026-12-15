---
name: doc-kit-sync
description: Use when wrapping up a round of work: a stage is complete, the user says sync progress, update progress memory or record progress, or the progress guard has just reminded you.
---

# doc-kit-sync

Sync progress when wrapping up a round of work. `memory/progress.md` is the task ledger; every step is recorded, but entries keep only conclusions and pointers. The record format and editing discipline live in `AGENTS.md`, and this skill only handles the order.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: a stage is complete; the user says "sync progress", "update progress memory" or "record progress"; after the progress guard (Stop hook) reminds you.

Do not use:

- To record a single lesson -> `doc-kit-memory`.
- To organize memory -> `doc-kit-organize`.
- On a round the user has declared a temporary task -> you may enter this skill, but stop after step 2.

## Process

1. **Collect this round's changes.** If the project uses git: `git status --porcelain` and `git diff --stat`, plus files edited in the conversation. If the project does not use git: only files edited in the conversation. No changes -> report only, do not write.
2. **Check whether this is a temporary task.** If the user said this round or at the start that it is a temporary task -> do not write progress; report one line and stop.
3. **Use the table below to decide which documents to sync**, row by row against this round's changes:

   | This round's change | Documents to sync |
   | --- | --- |
   | Documentation added / deleted / renamed | `index.md` (and the index of the directory concerned) |
   | Task, requirement or test-case scope or status changes | The navigation row in `tasks/index.md`, and the matching `requirements/REQ-...` and `detailed-design/test-design/cases/...` |
   | Interface, data structure, flow or file location changes | `detailed-design/<module>/README.md` + `tools/doc_kit/doc_symbols.json` |
   | Fix or review-type changes | Status in the matching `code-review/src/...` or `bug-fixes/list/...` |
   | Tests added or baseline changed | `detailed-design/test-design/...`, `test-records/` |
   | Convention changes such as comment template or build commands | `AGENTS.md` conventions section, `CLAUDE.md` project supplement section |
   | Reusable conclusion | Experience memory (merge using the `doc-kit-memory` format); information useful only this round goes into the scratchpad |

4. **Check first when a flow state exists.** If `.doc-kit/flow.json` exists, run `doc-kit flow check`; when a required artifact is missing (task navigation row, module change log, test records), fix the document instead of writing around it. After changing a module's code, run `doc-kit flow context <path>` to confirm that module's requirement / design / test-case / review paths.
5. **Rewrite "In progress"**: current task + related document paths + files in focus; move it out when the task ends (write "(none)"). Prefer `doc-kit flow close` to finish a task: it checks the artifacts, writes a skeleton entry with the TASK ID and links at the top of "Completed", and clears the state; then fill in the conclusion and verification. It also archives the task index and progress memory automatically when thresholds are met.
6. **Add one entry at the top of "Completed"** (when there is no flow state, or to record a small stage): start with `- <number> (<date>) **TASK-xxx title**`, and write the conclusion, verification and `**Related**: requirement ...; design ...; test case ...; review ...`; number = previous entry + 1, newest first, each entry at most 60 lines.
7. **Self-check**: run `python3 tools/doc_kit/doc_lint.py` (full); when the `rules` in `tools/doc_kit/doc_symbols.json` are non-empty, also run `python3 tools/doc_kit/doc_symbols.py`. Fix errors you introduced. If lint reports I03 (archive threshold), run `doc-kit flow archive --apply` yourself to archive; do not ask the user to type an archive command.
8. **Report**: which files were written, check results, and remaining decision items.

## Common mistakes

- Writing the entry as a running log: keep only conclusions and pointers; push details down into the code-review / requirement / design / test-case documents.
- An entry without the TASK ID or related paths: the ledger can no longer be traced to requirements and tests.
- Appending a new entry at the bottom of "Completed": the newest must be first.
- Forgetting to rewrite "In progress", leaving stale tasks behind.
- Not registering a new document in `index.md` (or the index of the directory concerned).
- Recording a temporary task in mainline progress.
- Running `git commit` along the way.

## What not to do

- Do not commit to git (a commit requires user permission).
- Do not change documents unrelated to this round's changes.
- Do not make decisions for the user: list anything uncertain under "remaining decision items".
