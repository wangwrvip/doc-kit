---
name: doc-kit-audit
description: Use when design documentation should be reviewed or checked against the implementation: the user says audit the documentation, docs audit, or design docs match the code.
---

# doc-kit-audit

Audit design documents against code using the project's audit standard and write a report; do not change implementation code.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "audit the documentation", "docs audit", or "design docs match the code".
Do not use: code checks (`doc-kit-check`) or progress sync (`doc-kit-sync`).

## Process

1. Read `standards/doc-review.md` for the audit standard and checklist; define scope.
2. Compare `overview-design.md`, `detailed-design/`, `requirements/` with code/tests; run `python3 tools/doc_kit/doc_symbols.py` for symbol checks.
3. Write `standards/document-review-report_<YYYYMMDD>.md` with issues, evidence and suggestions (template in standards).
4. Register the report in `index.md`; wrap up with `doc-kit-sync`.

## Output

- `standards/document-review-report_<YYYYMMDD>.md`, index entry, and issues with severity and suggestions.

## Common mistakes

- Reading docs without checking code; skipping symbol checks; no evidence or paths; editing code during an audit.

## What not to do

- Do not decide the fix scope for the user; do not auto-commit.
