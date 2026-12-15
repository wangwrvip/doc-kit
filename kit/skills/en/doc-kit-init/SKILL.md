---
name: doc-kit-init
description: Use when the documentation kit was just installed and a project uses it for the first time, or the user asks to initialize the documentation kit or fill in project conventions.
---

# doc-kit-init

After installing the kit, first-time setup in a project: interview 4 questions based on repository evidence, fill project conventions, the `CLAUDE.md` project supplement, the symbol rule table and legacy baseline; do not write the project's business content for it.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: first use after installation; the user says "initialize the documentation kit" or "fill in project conventions".
Do not use: requirement clarification (`superpowers:brainstorming`) or daily tasks (`doc-kit-task`).

## Process

1. **Inspect repository evidence**: platform (Linux/bash or Windows/PowerShell), build/test commands, current design docs, and any historical work (`docs/superpowers/`, tasks/plans).
2. **Two rounds, at most 4 questions each**: ask only what repository evidence cannot answer; prefer selectable choices; never write answers on the project's behalf.
3. **Write conventions**: after confirmation fill the project conventions block in `AGENTS.md` (remove the unfinished TODO placeholder; record whether new tasks start with `superpowers:brainstorming`; make platform rules match the real system; verify architecture notes and hard constraints) and the `CLAUDE.md` supplement; never touch the common core block.
4. **Symbol rule table**: put key symbols declared in docs into `tools/doc_kit/doc_symbols.json`; run `python3 tools/doc_kit/doc_symbols.py`.
5. **Legacy baseline**: for existing non-compliant documents, run `python3 tools/doc_kit/doc_lint.py --write-baseline` only after user consent.
6. Self-check with `doc_lint.py`, then report what was filled and what remains.

## Output

- Conventions block, `CLAUDE.md` supplement, symbol rule table, legacy baseline.

## Common mistakes

- Asking without checking evidence; more than 4 questions at once; deciding for the project; keeping the wrong platform preset; writing a baseline unconfirmed; omitting the new-task workflow rule.

## What not to do

- Do not write business content for the project; do not auto-commit.
