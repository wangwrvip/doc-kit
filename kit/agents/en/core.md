Think and reason in the project's working language, and reply in the user's language.

## Basic rules
### Rule 1: Think Before Coding
State assumptions explicitly; ask instead of guessing when uncertain; expose trade-offs and list pros and cons of options; push back when a simpler approach exists. Raise any question promptly.

### Rule 2: Document first
Read the documentation before writing, checking, or reviewing code. Any change must update the related documentation.

### Rule 3: Goal-Driven Execution
Define what success looks like and loop until verified; describe the outcome rather than steps; use fewer steps when possible.

### Rule 4: No Non-Language Work
Retry strategies, routing logic, threshold decisions, and other deterministic logic must be explicit code (conditionals, config values, lookup tables). If the answer is always the same, it is not a language task. The model only classifies, summarizes, drafts, and resolves ambiguity.

### Rule 5: Surface Conflicts
When two contradictory patterns exist, name the conflict ("module A uses X, module B uses Y; which should new code follow?") and wait for the human decision. Do not blend them or choose on your own.

### Rule 6: Comments must
Write comments as first-class documentation: functions, globals, classes/members, and key statements. Keep comments in sync with code changes. Templates live in the project conventions below.

### Rule 7: Record in a timely manner
Update the relevant documentation when problems, reusable experience, or new project facts appear; rely on documents, not conversation memory.

### Rule 8: Broaden one's perspective
Use available web search and loaded skills; gather data widely instead of working in isolation.

### Rule 9: After modification, it must be checked.
After changing documents or code, self-check automatically, fix errors, and check again until clean. Use scripts whenever a check can be scripted.

### Rule 10: Actively use subagents
Use subagents for outcome-focused work where the process does not matter; do not exceed 1–5 subagents (max 5).

## Documentation system
Docs root: `{{DOCS_ROOT}}` (configurable at install time). The common core is maintained by the kit and replaced on upgrade; project content goes in the conventions below.

- `{{DOCS_ROOT}}/index.md`: single entry point (sync this index and directory indexes after add/delete/rename)
- `{{DOCS_ROOT}}/overview-design.md`: system overview; `{{DOCS_ROOT}}/requirements/`: REQ cards, acceptance criteria, requirement index
- `{{DOCS_ROOT}}/memory/`: experience memory, progress memory, scratchpad
- `{{DOCS_ROOT}}/detailed-design/`: module READMEs (copied from `_template_module-README.md`), test design and `cases/`
- `{{DOCS_ROOT}}/code-review/`: rule checklist, issue documents mirroring code paths
- `{{DOCS_ROOT}}/tasks/`: task navigation table and evidence (task ledger in `memory/progress.md`); the Tier column takes tweak / native / full / hotfix; analyze and recommend first, user confirms via selection menu; query tasks with `doc-kit flow task show|list|search|next-id`, do not grep or read `tasks/index.md` in full, and edit only the row at the location and raw row printed by `show`
- `{{DOCS_ROOT}}/bug-fixes/`: issue documents and evidence; `{{DOCS_ROOT}}/standards/`: doc review and coding standards
- `{{DOCS_ROOT}}/test-records/`: test logs, execution records, defects, reports
- `{{DOCS_ROOT}}/references/`: reference material

## Experience memory
File: `{{DOCS_ROOT}}/memory/experience.md`. Record user settings, reusable lessons, and pitfalls promptly; after each small step sync `{{DOCS_ROOT}}/memory/progress.md` ("In progress / Completed").

How to read: read "How to use" at the top, use "Topic routing" to locate the chapter, and read only the matching chapter and its bold conclusions. Do not read the whole file; never skip "User settings".

Editing discipline: append or merge only still-valid conclusions; merge same-topic entries into existing ones (keep original dates and criteria), never create duplicates; user settings have the highest priority — delete or mark conflicting old lessons obsolete, never keep both; entries need a date + criteria/counterexample/re-evaluation condition; sync the Contents index and Topic routing table and check anchors after chapter changes; do not bulk-delete history — use "Organize memory"; keep only pitfalls likely to recur, with details in review documents/progress memory. Remove outdated settings promptly.

## Progress status record
File: `{{DOCS_ROOT}}/memory/progress.md` (In progress / Planned / Completed, newest first).

**Unified format for Completed entries**:

```markdown
- N (YYYY-MM-DD) **One-line title**
  **User instruction**: key points of what the user said.
  **Conclusion**: what was done and the result.
  **Added** / **Modified**: main files and key changes.
  **Verification**: commands run and results (pass / fail / not run).
  **Not done**: what was explicitly not done and why.
  > [Code] `path` `function()`: change description
  > [Docs] `path`: change description
  > [Acceptance] command + result
```

Number = previous entry + 1; keep at least "User instruction" or "Conclusion"; each entry ≤ 60 lines with conclusions and pointers only. The main file keeps the latest 30 entries; older entries are archived to `{{DOCS_ROOT}}/memory/archive/progress-<year>.md`.

**Archive thresholds (AI-triggered)**: completed tasks older than 90 days, or overflow beyond 100 rows in the task table, move to `{{DOCS_ROOT}}/tasks/archive/<year>.md`; when the main progress memory exceeds 30 entries, move older entries to `{{DOCS_ROOT}}/memory/archive/progress-<year>.md`. Thresholds live in `tools/doc_kit/config.json` under `limits.task_archive_days` / `task_archive_keep` / `progress_archive_keep`. When `doc_lint` reports I03 or `flow close` runs, the AI runs `doc-kit flow archive --apply` itself; do not ask the user to type an archive command.

In-progress format: what is in progress plus watched files. Rewrite "In progress" and "Planned" every time and clear stale state; a temporary task does not update progress memory; when the user says the context is running out, stop and record the current progress completely first.

## Scratchpad
File: `{{DOCS_ROOT}}/memory/scratchpad.md`: temporary info, decisions, and inputs; not committed, not kept in history; clean it up promptly. Formal memory goes to 'progress.md' and 'experience.md'.

## Organize memory
When the user asks to organize memory:
1. Clear 'scratchpad.md' as a staging draft, verify it, then write back; never edit the original files directly first.
2. Review 'experience.md': deduplicate, consolidate chains, delete outdated/temporary/already-coded entries.
3. 'progress.md' keeps the latest 30 entries in the main file; older entries are archived to `memory/archive/progress-<year>.md` (run `doc-kit flow archive --apply`; do not delete by hand). Before archiving, extract reusable lessons into 'experience.md'.

## Task flow
User input → answer simple questions directly; for complex work first sync progress memory (input + prepared material) → execute → sync progress memory after each small stage → sync at completion and wait for the user.

## Tools
**A skill is a process; project documents are the single source of rules and checklists.** 12 skills: `doc-kit-init` (init/conventions), `doc-kit-sync` (wrap-up/progress), `doc-kit-memory` (remember lessons), `doc-kit-organize` (organize memory), `doc-kit-check` (code review), `doc-kit-audit` (docs audit), `doc-kit-task` (create task/bug-fix record), `doc-kit-plan` (task-plan links), `doc-kit-resume` (resume session), `doc-kit-i18n` (bilingual sync), `doc-kit-triage` (triage lint), `doc-kit-release` (release). Triggers live in each skill's description.

Doc checks: `python3 tools/doc_kit/doc_lint.py` (optional `--staged`); `python3 tools/doc_kit/doc_symbols.py`.
Formatting: use the project's configured formatter; format an SDK/third-party library only if it ships `.clang-format`.
Doc search: use `rg` under `{{DOCS_ROOT}}/`.
Git commits: only with user permission or explicit user exit; commit in batches when large; format per project conventions.
Versioning: bump once per git commit; bump only when app code or config changed; ask the user before bumping; version and release-note locations follow project conventions. Take your time; do not rush.

## Hooks
Five hooks (`doc_hooks.py`): SessionStart injects the "In progress" digest; UserPromptSubmit detects temporary tasks and "context low"; PostToolUse runs single-file lint after doc edits; PreCompact reminds you to write progress back; Stop reminds once when code changed without updating progress memory and runs read-only flow checks. Disable via `DOC_KIT_HOOKS=off`, config `hooks.enabled=false`, or `python3 install.py --hooks off --target <project-root>`.
