---
name: doc-kit-memory
description: Use when a lesson or a user setting should be recorded in project memory: the user says remember this lesson, this is a user setting, from now on ..., or note this pitfall.
---

# doc-kit-memory

Record one reusable lesson or user setting in `experience.md`: locate the right chapter, merge into an existing entry, and avoid duplicates.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "remember this lesson", "this is a user setting", "from now on...", or "note this pitfall".
Do not use: organizing all memory (`doc-kit-organize`) or task progress (`doc-kit-sync`).

## Process

1. Read the experience-memory rules in `AGENTS.md` and the "How to use", "Contents", "Topic routing" sections at the top of `memory/experience.md`.
2. Use topic routing to find the chapter; put user settings in "User settings"; if a setting conflicts, user settings win and the old lesson is deleted/updated, not kept alongside.
3. Merge or add one entry with a date + criteria/counterexample/re-evaluation condition; merge same-topic entries and keep original dates and criteria.
4. When chapters change, sync "Contents" and "Topic routing" anchors; run `doc_lint.py`.

## Output

- One merged or new entry in experience memory (with index/routing updates if needed).

## Common mistakes

- Duplicate entries; conclusions without criteria; keeping conflicting old lessons; forgetting index/routing updates.

## What not to do

- Do not rewrite the whole file; do not auto-commit.
