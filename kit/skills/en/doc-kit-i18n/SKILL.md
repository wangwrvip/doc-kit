---
name: doc-kit-i18n
description: Use when English assets must be synced or checked: "update the English assets", "sync English", "bilingual sync", "check the English skeleton", or "i18n".
---

# doc-kit-i18n

Sync or verify the kit's bilingual assets so `kit/**/zh` and `kit/**/en` stay aligned; edit kit sources only, do not translate project content.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "update the English assets", "sync English", "bilingual sync", "check the English skeleton", or "i18n".
Do not use: translating project documents or changing business code.

## Process

1. Compare the path sets/contents of `kit/**/zh` and `kit/**/en` and list missing/extra/drifted assets.
2. Sync assets: message keys live in `messages.py` (both zh and en required); English assets must contain no Chinese; add new runtime literals to `lint_i18n_allowlist.json` with a reason.
3. Run `python3 tools/doc_kit/doc_lint.py` and related tests (`tests.test_i18n`, `tests.test_skills`); verify `.claude/skills` matches `kit/skills/zh`.

## Output

- Bilingual alignment report and completed English assets or message keys.

## Common mistakes

- Updating one side only; Chinese left in English; allowlist entries without reason or stale entries; editing project docs instead of kit sources.

## What not to do

- Do not translate; only edit kit sources; do not auto-commit.
