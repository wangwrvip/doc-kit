---
name: doc-kit-triage
description: Use when lint findings need triage: "triage lint findings", "which ones must we fix", "handle the baseline", "what about existing issues", or "triage".
---

# doc-kit-triage

Triage `doc_lint.py` findings into "fix / accept / baseline" and update the baseline; do not decide trade-offs for the user.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "triage lint findings", "which ones must we fix", "handle the baseline", or "what about existing issues".
Do not use: fixing code (use `doc-kit-check`) or releasing (`doc-kit-release`).

## Process

1. Run `python3 tools/doc_kit/doc_lint.py` (add `--json` if needed) and group findings by rule and file.
2. For each finding suggest fix now / accept / add to baseline, with reasons and impact; summarize groups by rule.
3. After user confirmation, fix only confirmed items; record accepted ones with `python3 tools/doc_kit/doc_lint.py --write-baseline`, then re-run full lint to confirm only accepted findings remain.
4. Report the triage table and re-check results.

## Output

- Triage table (fix / accept / baseline) + baseline update + re-check results.

## Common mistakes

- Deciding acceptance for the user; updating baseline without reasons; partial fixes without re-checking.

## What not to do

- Do not decide what to fix for the user; do not auto-commit.
