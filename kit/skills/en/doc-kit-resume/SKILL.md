---
name: doc-kit-resume
description: Use when resuming work or picking up a previous session: "resume work", "pick up where we left off", "where did we leave off", "resume the session", or "resume".
---

# doc-kit-resume

Reassemble "where we left off": read the task ledger, the user settings, the task
navigation row and its linked documents, check that they agree, and suggest the
next step. Read-only summary; it changes nothing and starts no work.

Document paths are relative to the documents root; project-root files
(`AGENTS.md`, `VERSION`, `tests/`) use the full project path.

## When to use / when not to

Use after a new session or a compacted context to continue earlier work, when
the user asks "where did we leave off" or "what is next", or to check that the
task and its plan still agree.

Do not use:

- To write the closing progress entry -> `doc-kit-sync`.
- To create a task or a plan -> `doc-kit-task` / `doc-kit-plan`.
- To look up a single file -> read it directly.

## Steps

1. **Read "In progress" in the progress memory.** It is the first entry point:
   the TASK ID, related document paths, watched files, done and remaining steps
   come from there. Read a "Completed" entry only when its detail is needed;
   never the whole file.
2. **Read the user settings.** The user settings in the experience memory take
   priority; then use the topic routing table at the top of the file to read only
   the matching sections. When they conflict with general lessons, follow the
   user settings and name the conflict in the summary.
3. **Locate the task row.** Use the TASK ID from "In progress" to find its row
   in the `tasks/index.md` navigation table, and read the requirement / design /
   test-case / review / plan paths. On large projects use
   `doc-kit flow task show TASK-xxx` to fetch one row instead of reading the
   whole index; archived tasks may live in `archive/*.md` and the command covers
   them. Do not look for the retired one-document-per-task file. If the ID is
   missing or wrong, infer from recent changes and the navigation table; if it
   is still ambiguous, stop and ask the user.
4. **Find the linked plan.** When the row's Document column points into
   `tasks/plans/` or `docs/superpowers/plans/`, read that plan; otherwise follow
   the requirement / design / test-case links as far as needed. When the plan and
   the task row disagree, list the difference as a conflict instead of deciding
   for the user.
5. **Check consistency.** When the progress memory, the task navigation row, the
   plan's remaining items and the recent `git log` disagree, list each difference
   explicitly; do not smooth it over to make the story look clean.
6. **Summarize.** Output the current task (TASK ID and name), what is done, what
   remains, decisions waiting for the user, and the recommended next step, each
   with the file it came from; keep it to about 10 lines and leave detail in the
   documents.

## Output

- A resume summary: current task, progress, conflicts, recommended next step.
- Paths to the progress memory, experience memory, task navigation row, and the
  requirement / design / test-case / review documents and plan.

## Common mistakes

- Concluding from the progress memory alone: remaining items in the navigation
  row and plan are missed.
- Treating a user setting as an ordinary lesson: following general experience
  when they conflict.
- Picking one record when three disagree: they should be listed for the user.
- Starting to change code right after resuming: this skill only summarizes; the
  user decides when work starts.
- Reading the whole experience memory: only the routed sections are in scope.

## What not to do

- Do not modify any file, including the progress memory and the task navigation
  table.
- Do not continue implementation or commit to git automatically.
- Do not decide conflicts or the next task for the user.
