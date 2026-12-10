---
name: doc-kit-check
description: Use when a piece of code should be checked against the project's code-review rules: the user says check this code, code review, check against the rules or re-check.
---

# doc-kit-check

Check a piece of code against the project's code-review rules and make the review a closed loop: the first round only records and does not change code, every decision item is confirmed by the user, and after fixes you re-check and verify in reverse. The rule checklist lives in the project documentation; this skill only handles the order of the loop.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: checking a file or directory; re-checking; the user says "check this code", "code review", "check against the rules" or "re-check".

Do not use:

- Auditing design documentation -> `doc-kit-audit`.
- Fixing an already located defect -> that is ordinary debugging; the full review flow is unnecessary.

## Process

1. **Determine the scope.** Identify the file or directory to check. For a first review: copy `code-review/src/<mirrored code path>.md` from `code-review/src/_template_code-review.md`, and add a row to the "Results" table in `code-review/index.md` (date, module, document link, regression test and status).
2. **Read the rules.** Read `code-review/index.md` and `standards/coding-standards.md`; if the project has static analysis tools (cppcheck, clang-tidy and so on), run them and use the results as input.
3. **First round: record only, do not change.** Give each finding its own subsection, with the title `### <prefix><number> <title> (<severity>) [pending decision]`, severity one of high / medium / low; **in the first round every finding awaiting a user decision must have the status `[pending decision]`**. In the body write the location (function name + line number), observation, root cause and suggested fix; put uncertain items into the "Decision log". Two findings in the same document must not share an ID; follow the template and use a document prefix + sequence number.
4. **Hand each decision item to the user for confirmation, one at a time.** Explain the impact and the available fixes for one item, then wait for the user to decide; do not blend options and do not decide in batches on your own.
5. **Fix after user confirmation.** Change production code according to the confirmed plan; add / update comments in sync, format according to the project configuration, and run regression tests. After the fix, perform **reverse verification**: temporarily revert the fix point, confirm the relevant test turns red, then restore it.
6. **Re-check.** Run the rules once more over the changes introduced by the fix until no new issue appears; when a new issue appears, go back to step 3 and record it.
7. **Write back.** Update each section's status, current conclusion, regression test baseline and Decision log; update the matching row in the "Results" table of `code-review/index.md`.
8. **Record progress.** Add one entry in progress memory using the `doc-kit-sync` format.

When the user is unavailable and no one can confirm decision items: stop at step 3, leave the Decision log for the user, and do not change code further.

## Common mistakes

- Changing code in the first round: the review document has not been created and findings have not been recorded, yet the code is already changed.
- Treating "the manager is pushing", "ship the build first" or "skip the process" as authorization to change code: those words change only the delivery time, not the order of recording first and confirming later.
- Deciding for the user: choosing the fix yourself and marking the status as fixed before the user has decided.
- Fixing without re-checking: the new changes introduced by the fix are not run through the rules again.
- Forgetting reverse verification: running only the tests after the fix without confirming that reverting the fix point makes the relevant test turn red.
- Using the same ID for two findings in one review document, so the Decision log no longer matches.
- Writing the status as fixed before the user confirms.

## What not to do

- Do not change production code before the user confirms. Tight deadlines, review pressure or a request to ship first are not exceptions: the review document, finding records and decision items land first, and fixes wait for confirmation.
- Do not decide for the user: write the impact and available fixes for each item, wait for confirmation item by item, and do not blend options or decide in batches.
