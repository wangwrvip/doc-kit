---
name: doc-kit-check
description: Use when a piece of code should be checked against the project's code-review rules: the user says check this code, code review, check against the rules or re-check.
---

# doc-kit-check

Check code item by item against the project's code-check rules and record results; record only, do not fix on your own.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "check this code", "code review", "check against the rules", or "re-check".
Do not use: documentation audits (`doc-kit-audit`) or progress sync (`doc-kit-sync`).

## Process

1. Read `code-review/index.md` and `standards/coding-standards.md`; confirm rules, scope and IDs.
2. Check each rule item by item and record evidence and conclusions in `code-review/src/<code-path>.md` (template in the index); "Decision log" references must use valid IDs.
3. Reverse-check every issue with reproducible evidence; on re-check compare with previous results.
4. Update the baseline with `doc_lint.py --write-baseline` only with user consent; finish with `doc-kit-sync`.

## Output

- Review document(s) mirroring code paths + index row + issue list (level/location/suggestion).

## Common mistakes

- Checking from memory; issues without evidence; IDs not matching decisions; recording without reverse-checking; editing baseline or source without confirmation.

## What not to do

- Do not decide which findings to accept for the user; do not auto-commit.
