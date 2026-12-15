---
name: doc-kit-organize
description: Use when memory files need trimming or de-duplication: the user asks to organize memory or tidy the memory, or experience memory or progress memory exceeds its size budget.
---

# doc-kit-organize

Organize experience memory and progress memory: trim, de-duplicate, and link scattered lessons. Organizing deletes things — produce a draft first, ask the user to review, and write back last; the six steps are in "Organize memory" in `AGENTS.md`, and this skill only handles the order, draft and review.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "organize memory" or "tidy the memory"; lint reports I03 (archive threshold), M06 (Completed entry count), M07 (Single progress entry size) or M08 (Experience memory size). When progress memory exceeds 30 entries, run `doc-kit flow archive --apply` to archive older entries automatically; do not ask the user to type a command.

Do not use:

- To record a single lesson -> `doc-kit-memory`.
- To sync progress at wrap-up -> `doc-kit-sync`.

## Process

1. **Follow the 6 steps in "Organize memory" in `AGENTS.md`.** The rules there are authoritative; this skill does not copy them, and only fixes the following points: the three-section structure of the scratchpad, stopping for review, and the self-check after writing back.
2. **Write the draft into the scratchpad first.** At the top of the scratchpad, state what is being organized and the date; organize the body under three subheadings:
   - "Merge" — list entry by entry which entries were merged, into which entry, and which date was kept.
   - "Remove" — list entry by entry which entries were deleted (outdated, temporary, already written back into code, conflicting with a user setting) and why.
   - "Extract" — list entry by entry the reusable conclusions extracted from progress memory into experience memory.
3. **Stop and ask the user to review.** Do not change the two memory files (experience memory, progress memory) before the user confirms. If the user is unavailable, leave the draft in the scratchpad, report "the draft is ready, waiting for your review", and wait; do not decide for the user.
4. **Write back after user confirmation.** Change the two memory files according to the scratchpad draft; if the user adds or removes items during review, change the scratchpad first and then follow it — do not edit the memory files directly.
5. **Self-check after writing back.** Run `python3 tools/doc_kit/doc_lint.py` on both memory files; when chapters are added, deleted or renamed, check the Contents index and Topic routing table required by `AGENTS.md` and confirm that anchors jump.
6. **Report.** Explain what was deleted, what was merged, which lessons were extracted, and the results of the lint and anchor checks.

## Common mistakes

- Writing back before the user reviews: the draft must stay in the scratchpad until confirmed.
- Deleting a large amount of historical experience at once: every deletion needs a reason; list uncertain items for confirmation.
- Contents index and routing table no longer match after organizing: whenever chapters are added, deleted or renamed, sync them and check anchors.
- Moving conclusions and details into experience memory together: keep the investigation process in progress memory and extract only reusable conclusions.

## What not to do

- Do not touch the two memory files before the user reviews.
- Do not move details from progress memory into experience memory (extract only reusable conclusions).
- Do not decide which entries to delete for the user: list each deletion and ask the user to confirm.
