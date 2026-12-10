---
name: doc-kit-triage
description: Use when lint findings need triage: "triage lint findings", "which ones must we fix", "handle the baseline", "what about existing issues", or "triage".
---

# doc-kit-triage

Sort `doc_lint.py` findings into three buckets: fix now, accept, or baseline,
and record every decision. The rules live in the project documentation; this
skill only owns triage and baseline discipline.

Document paths are relative to the documents root; project-root files
(`tools/doc_kit/...`) use the full project path.

## When to use / when not to

Use when lint reports a batch of findings, when the user asks which ones must
be fixed, or when existing debt needs a baseline.

Do not use:

- To change code or document structure -> triage first, then fix by the
  project rules; this skill does not fix for you.
- To re-check after fixes -> `doc-kit-check` or rerun lint.
- To compare design docs with code -> `doc-kit-audit`.

## Steps

1. **Run the full check.** `python3 tools/doc_kit/doc_lint.py`, and keep the
   raw output; do not look only at `--staged` or one file.
2. **Classify every finding.** Exactly one of:
   - **fix now**: introduced by this change, an error affecting the entry
     point, indexes or memory structure, or explicitly requested by the user;
   - **accept**: the rule does not apply to that document and there is a clear
     reason (generated file, external material); write the reason in the report;
   - **baseline**: existing debt left untouched this round but recorded to keep
     the signal clean. Baseline only findings that are real and deferred.
3. **Baseline discipline.** Run `--write-baseline` once, after triage. The
   baseline is a ledger of existing debt, not a shelter for new problems; new
   findings are fixed first, never baselined by reflex.
4. **Write a reason per item.** For accept and baseline, give the rule id, the
   file, why it is not fixed, and when to re-evaluate.
5. **Hand decisions back.** Business trade-offs, whether a document stays, and
   whether to change structure belong to the user; give a recommendation and
   its impact only.
6. **Re-check.** Rerun the full check after fixes; baselined items must not
   reappear in the current findings.

## Output

- A triage table: `rule | file:line | decision (fix/accept/baseline) | reason
  or re-evaluation condition`.
- A baseline update and re-check result when needed.

## Common mistakes

- Dropping new findings straight into the baseline: it grows until real
  problems are buried in noise.
- Triaging from `--staged` only: the existing debt stays invisible.
- Accepting without a reason: nobody knows next round why it was skipped.
- Deciding business trade-offs for the user: which document stays and whether
  structure changes is theirs.
- Not re-checking: whether baselined items disappeared and fixes introduced
  new findings stays unverified.

## What not to do

- Do not change code or document structure (triage first, then fix through the
  matching skill or rule).
- Do not commit to git automatically.
- Do not treat the baseline as a substitute for the release gate.
