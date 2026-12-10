---
name: doc-kit-audit
description: Use when design documentation should be reviewed or checked against the implementation: the user says audit the documentation, docs audit, or design docs match the code.
---

# doc-kit-audit

The rules and process for reviews live in `standards/doc-review.md`; this skill only handles "follow it, put the results in the fixed place, and hand over the list before fixing".

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: auditing one design document, one module, or all core documents.

Do not use:

- Checking code -> `doc-kit-check`.
- Running lint only without producing a report -> run the scripts directly.

## Process

1. **Confirm the scope and phase goal.** Confirm with the user the review scope (one document / one module / all core documents) and the phase goal. If the user has already stated them, do not ask again.
2. **Follow the 8 steps in the standard.** Execute the 8-step process in `standards/doc-review.md` (do not copy it; point back to it). **Symbol verification** uses `python3 tools/doc_kit/doc_symbols.py`; the machine part of the quick structure check uses `python3 tools/doc_kit/doc_lint.py`; record the results in the report.
3. **Produce the report.** Write `standards/doc-review-report_YYYYMMDD.md` (add a sequence number for multiple reports on the same day). Follow the report template in the standard: Scope, Verdict (pass / pass with conditions / fail), Findings (ID, level, document, location, finding, suggestion, status), Symbol check, Re-check. Give locatable evidence for every finding (path + line number).
4. **Hand over the list before fixing documents.** Before fixing documents, give the finding list to the user; after approval, revise the documents (sync the version number, update dates and indexes), then run a quick re-check and record closure status in the report.
5. **Record progress.** Add one entry in progress memory using the `doc-kit-sync` format.

## Common mistakes

- Wrong report location: placed in the wrong directory or renamed (it should be `standards/doc-review-report_YYYYMMDD.md`).
- Findings without locatable evidence: only "the interface is inconsistent", with no path or line number.
- Changing documents before the user agrees.
- Copying the standard's 8 steps or P0–P3 definitions into the skill or report, creating a second rule set.

## What not to do

- Do not change the audited documents before the user agrees.
- Do not create another set of review rules in the skill or report.
