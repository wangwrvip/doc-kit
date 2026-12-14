# Tasks

| Attribute | Value |
| --- | --- |
| Current version | <current version> |
| Last updated | <YYYY-MM-DD> |

## Naming and evidence

- Task IDs increase globally: `TASK-<three digits>`, for example `TASK-001`.
- `memory/progress.md` is the task ledger: current, planned and completed tasks live there.
- This file is navigation only: IDs, titles, requirement / design / case / review links and status. It does not copy task content.
- Evidence lives at `{{DOCS_ROOT}}/tasks/res/TASK-<three digits>/`.
- A complex task may add a plan at `plans/TASK-<three digits>.md`; plans hold decisions only and are optional.
- On large projects move completed tasks to `archive/<year>.md` and keep only active / recent rows here; `doc-kit flow task show|list|search` queries the main table and archives.

## Task navigation

Add one row for a new task; keep the three views in sync.

| ID | Title | Requirement | Design | Test case | Review | Module | Status | Document |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-<three digits> | <title> | REQ-001 / — | <design> | <cases> | <review> | <module> | <status> | <plan> / — |

Write docs-root-relative plain-text paths; write `—` when absent. If you use a
Markdown link, it resolves against this file's directory, so use `../` to reach
the docs root. Pure refactors and chores write `—` in the Requirement column.

### By implementation order

| ID | Title | Status | Document |
| --- | --- | --- | --- |

### By module

| Module | ID | Title | Status |
| --- | --- | --- | --- |

### By phase

| Phase | ID | Title | Status |
| --- | --- | --- | --- |
