# Documentation

This directory is the single entry point for all project documentation.

Docs root: `{{DOCS_ROOT}}`

**After adding, deleting or renaming a document, update this index.**

## Contents

| Document | Description |
| --- | --- |
| [Overview Design](overview-design.md) | System architecture, module boundaries and key flows. |
| [Requirements](requirements/index.md) | Requirement IDs, acceptance criteria and change log. |
| [Experience](memory/experience.md) | Long-term lessons; read "User settings" first. |
| [Progress](memory/progress.md) | Current task, plan and completed work. |
| [Test Design](detailed-design/test-design/README.md) | Test layers, writing order and pass criteria. |
| [Code Review](code-review/index.md) | Review rules and per-module results. |
| [Tasks](tasks/index.md) | Task conventions, template and navigation. |
| [Bug Fixes](bug-fixes/index.md) | Issue records and fix history. |
| [Documentation Review](standards/doc-review.md) | Review workflow and checklist. |
| [Coding Standards](standards/coding-standards.md) | Naming, comments and formatting rules. |
| [Test Records](test-records/README.md) | Test logs, case execution and reports. |
| [References](references/) | Reference material and external sources. |

## Module designs

Each module has a `README.md`. When adding a module, append one row:

```text
| [<module>](detailed-design/<module>/README.md) | one-line conclusion |
```

## Where to start

New to the project: read [Overview Design](overview-design.md), then "In progress" in [Progress](memory/progress.md), then "User settings" in [Experience](memory/experience.md).
