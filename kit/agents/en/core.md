Please think and reason in English first, and output the final result in English.

## Basic rules
### Rule 1: Think Before Coding
State assumptions explicitly;
Where you are unsure, ask instead of guessing;
Surface trade-offs and list the pros and cons of each option;
If a simpler approach exists, argue for it.
!!! Raise any questions promptly !!!

### Rule 2: Document first
Documentation comes first; before writing, checking or reviewing code, read the documentation first.
Any change must update the related documentation in sync.

### Rule 3: Goal-Driven Execution
Define success criteria and loop until verification succeeds;
Do not tell Claude the steps to execute; define "what success looks like" and let it iterate on its own;
If it can be achieved in fewer steps, use fewer steps.

### Rule 4: No Non-Language Work
Deterministic decisions such as retry policies, routing logic and threshold checks must be written as explicit code (conditionals, config values, lookup tables);
If the answer is the same every time, it is not a language task;
The model is only responsible for classification, summarization, drafting and ambiguity resolution.

### Rule 5: Surface Conflicts
When two contradictory patterns exist in the codebase, point the conflict out explicitly ("module A uses pattern X, module B uses pattern Y; which should new code follow?") and wait for a human decision;
Do not blend the two patterns, and do not choose on your own.

### Rule 6: Comments must
You must write code comments; comments are the most direct documentation of the code and should be as detailed as possible!
Required comments: functions, global variables, classes and their members (including public fields), and key operations. When code changes, the comments must change with it.
See the project conventions below for the specific comment template.

### Rule 7: Record in a timely manner
When you run into a problem, draw a reusable lesson, or the project reaches a new situation, update the related documentation promptly; rely closely on the documentation rather than the current context.

### Rule 8: Broaden one's perspective
Actively use the web search tools available in the current environment and the skills already loaded; do not work in isolation.
Collect data widely to better serve the documentation and code.

### Rule 9: After modification, it must be checked.
For any change to documentation or code, after completing the change you must automatically perform at least one self-check; if errors are found, fix them yourself, then check again until there are no issues.
Checks that can be scripted should be run by scripts (see "Tools").

### Rule 10: Actively use subagents
Use subagents for work that does not require control over the process but does need results.

Note: do not use more than 5 agents.

## Documentation system
Docs root: `{{DOCS_ROOT}}` (configurable at install time). The common core is maintained by the kit and replaced wholesale on upgrade; the project's own content goes in the project conventions below.

- `{{DOCS_ROOT}}/index.md`: the single entry point for documentation
- `{{DOCS_ROOT}}/overview-design.md`: system overview
- `{{DOCS_ROOT}}/requirements/`: requirement cards and the requirement index (REQ IDs, acceptance criteria, change log)
- `{{DOCS_ROOT}}/memory/`: experience memory, progress memory, scratchpad
- `{{DOCS_ROOT}}/detailed-design/`: module READMEs (copied from `_template_module-README.md`), the test design overview and per-module test cases (`test-design/cases/`)
- `{{DOCS_ROOT}}/code-review/`: rule checklist and result index, issue documents mirroring code paths
- `{{DOCS_ROOT}}/tasks/`: task navigation table and evidence (the task ledger lives in `memory/progress.md`)
- `{{DOCS_ROOT}}/bug-fixes/`: issue documents and evidence
- `{{DOCS_ROOT}}/standards/`: documentation review standards, coding standards
- `{{DOCS_ROOT}}/test-records/`: test logs, execution records, defects and exceptions, test reports
- `{{DOCS_ROOT}}/references/`: reference material

**Single entry rule**: after adding, deleting or renaming documentation you must update `{{DOCS_ROOT}}/index.md`, and update the index of the directory concerned as well.

## Experience memory
File: `{{DOCS_ROOT}}/memory/experience.md` (see the top of the file for how to use it, the contents index and the topic routing table)

**When to record**: record promptly when you encounter user settings, reusable development experience, or lessons learned from pitfalls. **Each time you finish a small step** (finish a class / a window / a set of tests / a document), immediately sync the "In progress / Completed" sections of `{{DOCS_ROOT}}/memory/progress.md`; do not wait until the whole task is wrapped up, or details will be forgotten as the context grows.

**How to read**: read the "How to use" section at the top of the file first, then locate the relevant level-2 chapter via the "Topic routing" table, and read only the matched chapter; within a chapter, read the bold conclusion of an entry first and only read the body when you need details. **Do not read the whole file from the start, and do not skip user settings.**

**Editing discipline (be careful)**:

1. Only append or merge conclusions that still hold; before deleting/rewriting, confirm the content has been superseded by code/documentation, or that the user explicitly asked for it.
2. Prefer merging a new item into an existing entry on the same topic (keeping the original date and criteria); **do not create duplicate entries**.
3. User settings have the highest priority; old development experience that conflicts with them should be deleted or marked void, and **must not coexist**.
4. An entry must contain a date + criteria/counterexample/re-evaluation condition; an entry with only a conclusion and no trigger condition is invalid memory.
5. After adding, removing or renaming chapters, you must update the contents index and topic routing table at the top of the file, and check that the anchors still jump correctly.
6. Do not delete a large number of historical entries in one go; when cleanup is really needed, follow the "Organize memory" process below (verify in the scratchpad first).
7. Experience memory keeps only "pitfalls likely to be repeated next time"; write the full investigation in a code-review document / progress memory instead of copying it here.

Outdated settings should be removed promptly!

## Progress status record
Update the record promptly when you complete a segment of work: `{{DOCS_ROOT}}/memory/progress.md`.

- In progress: tasks currently running, read first; Planned: tasks scheduled later; Completed: finished work, newest first.

**Unified format for Completed entries**:

```markdown
- N (YYYY-MM-DD) **One-line title**
  **User instruction**: key points of what the user said.
  **Conclusion**: what was done and what the result was.
  **Added** / **Modified**: main files involved and the key changes.
  **Verification**: commands run and results (pass / fail / not run).
  **Not done**: what was explicitly not done and why.
  > [Code] `path` `function()`: change description
  > [Docs] `path`: change description
  > [Acceptance] command + result
```

Number = previous entry + 1, newest first; add or remove the small labels as needed, but keep at least one of "User instruction" and "Conclusion"; a single entry is <= 60 lines, with details pushed down to the code-review document / task document, leaving only conclusions and pointers in the entry. The main file keeps the latest 30 entries; older entries are archived to `{{DOCS_ROOT}}/memory/archive/progress-<year>.md`.

**Archive thresholds (AI-triggered)**: move completed tasks older than 90 days, or overflow beyond 100 rows in the task table, to `{{DOCS_ROOT}}/tasks/archive/<year>.md`; when the main progress memory exceeds 30 entries, move older entries to `{{DOCS_ROOT}}/memory/archive/progress-<year>.md`. Thresholds live in `tools/doc_kit/config.json` under `limits.task_archive_days` / `task_archive_keep` / `progress_archive_keep`. When `doc_lint` reports I03, the AI runs `doc-kit flow archive --apply` itself instead of asking the user to type an archive command; `doc-kit flow close` also archives automatically.

In progress format: what is in progress + the list of files being watched. Note:
- 'In progress' and 'Planned' must be rewritten every time; clear outdated state promptly
- If the user says this is a temporary task, do not update 'progress memory', to avoid inserting it into the mainline tasks
- When the user says something like 'the context is running out', the current session will end; at that point stop all operations and give priority to completely recording the current progress memory

## Scratchpad
File: `{{DOCS_ROOT}}/memory/scratchpad.md`. Purpose: store temporary memory; it is not committed to git and is not stored in history. Use it to record temporary content during the process.

- Temporary information, such as key log points and network fetch results
- Temporary decisions: draft a process before making it official, for easy review and adjustment
- Temporary user input: because the input box is small, the user can use the 'scratchpad' to record content to send to the AI

Why it is needed: the AI context keeps growing, so details are easily forgotten; these temporary details need to be kept in the scratchpad to avoid relying entirely on context memory.

Note: clean up the scratchpad promptly; formal memory should be written to 'progress.md' and 'experience.md'

## Organize memory
When the user input asks for (memory organization / organize memory / tidy up the memory):
1. First clear 'scratchpad.md' to use as a staging area for edits, avoiding direct modification of the original file; write to the scratchpad first, verify it, then write it back!
2. First go through the user settings and development experience in 'experience.md', check for duplicates, and delete the old memory where there is duplication.
3. Some development experience comes in chains; if it is split too finely, consolidate and link it.
4. Some experience is outdated, temporary, or unused by the current project and can be deleted.
5. If experience with too narrow a scope has already been written back into the code, it does not need to be repeated here.
6. 'progress.md' keeps only the latest 30 entries in the main file; older entries are archived to `memory/archive/progress-<year>.md` (run `doc-kit flow archive --apply`; do not delete them by hand). Before archiving, check whether the content contains anything worth keeping as experience and record it in 'experience.md'.

Note: write to 'scratchpad.md' first, do not modify the file directly; verify the scratchpad version and then write it back

## Task flow
1. User input
2. Gather material -> answer simple questions directly; for work that needs complex operations, continue with the flow below
3. Sync progress memory, recording the user input and the prepared material
4. Start executing
5. After completing a small stage, sync progress memory
6. When execution is fully finished, sync progress memory
7. Flow complete, wait for user input

## Tools
### skills

**skill = process; the single source of rules and checklists is the project documentation.** Triggers and outputs of the twelve skills:

| skill | Trigger | Output |
| --- | --- | --- |
| `doc-kit-init` | First use after installation; "initialize the documentation kit / fill in project conventions" | Conventions section, CLAUDE.md project supplement section, symbol rule table, existing baseline |
| `doc-kit-sync` | Wrap-up; completing a stage; "sync progress / update progress memory / note the progress" | Rewritten "In progress" + one new "Completed" entry + design / index documents that should be synced |
| `doc-kit-memory` | "Note this experience / this is a user setting / from now on... / record this pitfall" | One merged or new entry in experience memory |
| `doc-kit-organize` | "Organize memory / memory organization / tidy up the memory" | A cleaned-up version of experience memory and progress memory (written back after user review) |
| `doc-kit-check` | "Check the xxx code / check against rules / re-check / code review" | Code-review document + fixes after user confirmation + baseline written back |
| `doc-kit-audit` | "Review the documentation / documentation review / do the design docs and code match" | Documentation review report |
| `doc-kit-task` | "Create a task document / turn this requirement into a task"; "Record this issue / bug-fix record" | Task navigation row (optional plan for complex tasks) or issue document + evidence copy + point "In progress" at this task at start |
| `doc-kit-plan` | "Write an implementation plan / turn this task into a plan / import a plan / link the plan to the task" | Two-way links between task and plan, plus the index entry |
| `doc-kit-resume` | "Resume work / pick up where we left off / where did we leave off" | Resume summary (current task, progress, conflicts, next step) |
| `doc-kit-i18n` | "Update the English assets / sync English / bilingual sync" | Bilingual alignment report + English assets or message keys added |
| `doc-kit-triage` | "Triage lint findings / which ones must we fix / handle the baseline" | Triage table (fix / accept / baseline) + baseline update and re-check |
| `doc-kit-release` | "Cut a release / publish a new version / bump the version / write release notes / tag it" | Version and CHANGELOG entry + release-gate results + the tag / release the user approved |

Documentation checks: `python3 tools/doc_kit/doc_lint.py` (structure check; add `--staged` before committing); `python3 tools/doc_kit/doc_symbols.py` (symbol verification).

### Code formatting

When modifying or adding code, format the code files with the formatter configured for the project (see project conventions).

Note: for SDKs and some third-party libraries, if the library contains a `.clang-format`, use the one inside the library; if it does not, do not format.

### Documentation search

**Use the ripgrep (rg) tool to search documentation content.** Example:

```bash
rg "keyword" {{DOCS_ROOT}}/
rg -n "keyword" {{DOCS_ROOT}}/
rg -t md "keyword" {{DOCS_ROOT}}/
```

### Git commit format

1. Commit trigger: only when the user allows it or the user exits on their own; never commit automatically
2. When there is a lot to commit, split it into batches
3. Commit message format: see project conventions

### Version and release notes

- The version may be updated only once within a single git commit
- The version number may only be updated when application code changes; if only documentation and test examples changed without touching project code or configuration, the version must not be updated
- Confirm with the user before updating the version number

See project conventions for the location of the version number and "release notes". Closing note: there is plenty of time; do not rush!

## Hooks
Five hooks are installed (`doc_hooks.py`):

1. Session start (SessionStart): after start / resume / compaction, inject the "In progress" summary.
2. Submit prompt (UserPromptSubmit): recognize temporary tasks and phrases like "context is running out".
3. Check after write (PostToolUse, Edit|Write): run lint once immediately after a document is saved.
4. Before compaction (PreCompact): remind you to write key progress back to the documentation.
5. Wrap-up guard (Stop): when code changed this turn but progress memory did not, block once and remind you; when the task is managed by `doc-kit flow`, it also runs a read-only artifact check and lists the gaps.

Reminders you will see: the "In progress" summary at the start of a session; lint issues right after saving a document; the progress guard reminder at wrap-up.

Three ways to turn them off: the environment variable `DOC_KIT_HOOKS=off`; `hooks.enabled=false` in the config; or run `python3 install.py --hooks off --target <project root>` in the kit directory.
