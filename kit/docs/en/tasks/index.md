# Tasks

| Attribute | Value |
| --- | --- |
| Current version | <current version> |
| Last updated | <YYYY-MM-DD> |

## Naming and evidence

- Task documents live in `{{DOCS_ROOT}}/tasks/list/<number>.<name>-task.md`; numbers increase across the project.
- Evidence such as logs and result data lives in `{{DOCS_ROOT}}/tasks/res/<number>.<name>/`, matching the task number and name.
- Create the document from the template below, then add a link to "Task navigation" when the task is done.

## Task document template

```markdown
# Task N: <name>

## Description

<goal and background>

## Environment

Runtime: <language / version / OS>. Modules: `<module path>`. Constraints: `<requirement or design document>`.

## Plan

<approach, steps and file-level order>

## Breakdown

| Subtask | Content | Output | Done when |
| --- | --- | --- | --- |
| N.1 | <content> | <output> | <verifiable criterion> |

## Definition of done

- Behavior meets the acceptance criteria.
- Tests and regression pass.
- This document is backfilled with implementation, changed files and self-test results.

## Decision log

| ID | Decision point | Conclusion | Date |
| --- | --- | --- | --- |
| D1 | <question> | <user decision> | <YYYY-MM-DD> |
```

## Task navigation

Keep the three views below in sync after a task completes.

### By implementation order

| Number | Task | Status | Document |
| --- | --- | --- | --- |

### By module

| Module | Task | Document |
| --- | --- | --- |

### By phase

| Phase | Task | Document |
| --- | --- | --- |
