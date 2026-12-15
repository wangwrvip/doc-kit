# Tasks

| Attribute | Value |
| --- | --- |
| Current version | <current version> |
| Last updated | <YYYY-MM-DD> |

## Naming and evidence

- Task IDs increase globally with at least three zero-padded digits, for example `TASK-001` (beyond 999 they naturally use four digits, e.g. `TASK-1000`).
- The `Tier` column takes `tweak` (simple), `native` (regular feature: REQ + design + review),
  `full` (complex, full traceability), or `hotfix` (bug fix: bug-fix record + regression evidence);
  a missing column or empty cell means `full`.
- `memory/progress.md` is the task ledger: current, planned and completed tasks live there.
- This file is navigation only: IDs, titles, requirement / design / case / review links and status. It does not copy task content.
- Evidence lives at `{{DOCS_ROOT}}/tasks/res/TASK-<id>/`.
- A complex task may add a plan at `plans/TASK-<id>.md`; plans hold decisions only and are optional.
- Move the oldest completed tasks to `archive/<year>.md` when a completed task is older
  than 90 days or the main table exceeds 100 rows (limits: `limits.task_archive_days` /
  `task_archive_keep` in `tools/doc_kit/config.json`); `flow close` and
  `doc-kit flow archive --apply` archive automatically, and AI runs it when it sees lint
  warning I03 without asking the user to type a command. `doc-kit flow task show|list|search`
  queries both the main table and archives.

## Task navigation

Add one row for a new task; keep the three views in sync.

| ID | Title | Requirement | Design | Test case | Review | Module | Status | Tier | Document |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TASK-<id> | <title> | REQ-001 / — | <design> | <cases> | <review> | <module> | <status> | tweak / native / full / hotfix | <plan> / — |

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
