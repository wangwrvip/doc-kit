---
name: doc-kit-memory
description: Use when a lesson or a user setting should be recorded in project memory: the user says remember this lesson, this is a user setting, from now on ..., or note this pitfall.
---

# doc-kit-memory

Record one lesson in project memory. One lesson records only one reusable conclusion and its criteria; the format and editing discipline live in `AGENTS.md`, and this skill only handles "where to write and how to merge".

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "remember this lesson", "this is a user setting", "from now on ..." or "note this pitfall"; a reusable pitfall conclusion, user setting or environment fact has appeared.

Do not use:

- To organize or trim memory files -> `doc-kit-organize`.
- To sync progress at wrap-up -> `doc-kit-sync` (it merges into experience memory using this skill's format when needed).

## Process

1. **Determine the type.** User setting / development experience / pitfall conclusion / environment fact; choose one.
2. **Locate the section.** Check the Contents index and Topic routing table of experience memory; if no section fits -> propose a new section name to the user.
3. **Search for old entries on the same topic.** Search by topic keywords (same module, same rule / check item, same command or same pitfall); if they discuss the same object it is a hit — even when the conclusion or emphasis differs, **merge into the old entry** (keep the original date and criteria; the entry count does not increase). If no entry discusses the same object -> add a new entry at the top of that chapter (newest first). When unsure whether it is the same object, treat it as a merge and ask the user to confirm in the report.
4. **Write in the unified format.** `- YYYY-MM-DD: **one-line conclusion**: background; criteria / counterexample / re-evaluate condition`. User settings go into the "User settings" chapter and are marked `(user setting)`.
5. **Handle conflicts.** If a user setting conflicts with an old lesson -> delete the old entry or mark it "void (date, superseded by XX)"; the two must not coexist; explain the deletion to the user before doing it.
6. **Sync the index.** If chapters are added, deleted or renamed -> sync the Contents index (including keyword lines) and the Topic routing table.
7. **Self-check and report.** Run `python3 tools/doc_kit/doc_lint.py --file <path to experience memory>`; report which chapter was written and whether it was an addition or a merge.

See the "Experience memory" section of `AGENTS.md` for editing discipline.

## Common mistakes

- Creating a duplicate entry: the same topic should merge into the old entry, and the count should not increase.
- Treating different sides of the same rule as two topics: if they discuss the same object, merge them even when the emphasis differs.
- Writing only a conclusion without criteria: an entry must carry a trigger condition, counterexample or re-evaluate condition.
- Recording a user setting as ordinary experience: user settings go into the "User settings" chapter and are marked `(user setting)`.
- Forgetting to register a new chapter in the Contents index and Topic routing table: anchors must jump.

## What not to do

- Do not organize memory in bulk (that is `doc-kit-organize`).
- Do not delete old entries that have not been superseded.
