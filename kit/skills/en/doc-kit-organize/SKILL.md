---
name: doc-kit-organize
description: Use when memory files need trimming or de-duplication: the user asks to organize memory or tidy the memory, or experience memory or progress memory exceeds its size budget.
---

# doc-kit-organize

Organize experience memory and progress memory: trim, de-duplicate, link. It deletes things, so draft first, ask the user to review, then write back.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "organize memory" or "tidy the memory"; lint reports M06/M07/M08.
Do not use: recording one lesson (`doc-kit-memory`) or syncing progress (`doc-kit-sync`).

## Process

1. Follow the steps in "Organize memory" in `AGENTS.md`; those rules are authoritative.
2. Write the draft into `scratchpad.md` under three sections ("Merge", "Remove", "Extract"), item by item with reasons and kept dates; do not edit originals directly.
3. Stop and ask the user to review; do not change the two memory files before confirmation. If the user is away, leave the draft in the scratchpad and report "the draft is ready, waiting for your review".
4. Write back after confirmation; run `doc_lint.py`, check Contents/routing anchors, and report changes and results.

## Output

- Cleaned-up experience and progress memory (written back after user review).

## Common mistakes

- Writing back before review; bulk deletions without reasons; skipping index/routing sync; moving details into experience memory.

## What not to do

- Do not touch the memory files before review; do not decide deletions for the user; do not auto-commit.
