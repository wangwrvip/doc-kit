---
name: doc-kit-init
description: Use when the documentation kit was just installed and a project uses it for the first time, or the user asks to initialize the documentation kit or fill in project conventions.
---

# doc-kit-init

First use after the kit is installed: **read the repository first, ask only a few confirmations, and write last.** Only user-confirmed content and facts verified from the repository go into the conventions section; the single source of rules and checklists is the project documentation, and this skill only handles the order of interviews and landing changes.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the first session after the installer has run; the user wants to fill in or modify project conventions.

Do not use:

- Routine wrap-up progress sync -> `doc-kit-sync`.
- Upgrading the kit -> rerun `install.py` from the kit directory; no interview is needed.

## Process

0. **Check dependencies and offer installation (do this before anything else).** Look at the skills available in the current session, or run `claude plugin list` to check for `superpowers`: if installed, note the version; if not, ask the user whether to install it now — in-session use `/plugin install superpowers@claude-plugins-official` (command-line equivalent `claude plugin install superpowers@claude-plugins-official`). **Run it only after the user agrees**; after installation, remind the user that "the new plugin takes effect after restarting `claude`". If the user declines or installation fails, record "this project does not use superpowers" and treat every related step below as "not available". `openspec` is not a dependency of this kit and is not installed proactively; only when the user explicitly wants it to manage changes, tell them how to install it.
1. **Read the repository first and form recommendations.** Read the install manifest `tools/doc_kit/kit_manifest.json` and `tools/doc_kit/config.json`; then inspect the evidence:
   - **Platform**: CI configuration, `Makefile`, script suffixes (`.sh` / `.ps1` / `.bat`), run commands in the README, and whether there are Windows-only paths or PowerShell syntax. Use evidence to decide whether this project actually runs on Linux/bash or Windows/PowerShell; do not carry over the installation preset.
   - **Build, test, format**: build files, test entry points, formatter configuration (`.clang-format`, `.prettierrc`, `ruff.toml`, `pyproject.toml`, and so on).
   - **State of design documentation**: whether `overview-design.md` and `detailed-design/` contain only skeletons, `<!-- TODO(doc-init) -->To be filled`, or empty sections.
   - **Historical work records**: `docs/superpowers/specs/`, `openspec/`, `.comet/`, `docs/plans/`, `docs/tasks/`, `CHANGELOG*`, issue exports, and any existing records that look like requirements / designs / tasks.
   - **Commits and versions**: commit history format, the file that holds the version number, and the release-notes file.
2. **Interview, at most 4 questions per round, up to two rounds; do not ask what the repository already answers, only ask for confirmation.**
   - Round one (four fixed items): (a) **Platform and preset** — based on the evidence from step 1, state "this project actually runs on Linux/bash (or Windows/PowerShell)" and ask whether the preset fits; if the preset has sections that do not match (for example a Linux project carrying Windows/PowerShell platform rules), explain that those sections will be replaced with the project's actual commands and syntax and ask the user to confirm. (b) Build / test / format commands. (c) Commit format and version rules (location, when to bump). (d) Hooks on or off.
   - Round two (ask only when the corresponding evidence exists): (e) **Design documentation** — when the overview design / detailed design is empty or skeleton-only, ask whether to generate it now and which document to write first. (f) **Import historical tasks** — when candidates from step 1 exist, list "source / entry count / proposed destination" and ask whether to import them into the task list. (g) **How new tasks work** — first confirm whether the current session has `superpowers:brainstorming` (check available skills; when unsure, run `claude plugin list` to see whether `superpowers` is installed). If **present**, ask: "When creating a new task, parsing requirements or breaking down a task, should superpowers brainstorming be used first to clarify goals, boundaries and trade-offs?" — ask about **how all future new tasks work**, do not narrow it to "only when generating design documentation". If **absent**, tell the user how to install it (in-session `/plugin install superpowers@claude-plugins-official`, or command line `claude plugin install superpowers@claude-plugins-official`) and let the user choose: continue after installing, or skip it this round and use ordinary questions. If the user is unavailable, put the question in the report and wait for an answer.
3. **Write the conventions section.** After user confirmation, write the project conventions section of `AGENTS.md` and the project supplement section of `CLAUDE.md`: fill in the confirmed content, remove the matching `<!-- TODO(doc-init) -->To be filled`; do not touch the common core block. **The way new tasks work (whether to run `superpowers:brainstorming` first) must become an entry in the conventions section**; `doc-kit-task` follows it when creating task documents and `doc-kit-check` follows it when analyzing requirements. **Write the platform rules for the project's actual system** (for Linux/bash write bash command and path rules; keep PowerShell only when the repository really is developed on Windows) — replace preset sections that do not match the project; do not leave them as-is. For "Architecture at a glance" and "Hard constraints most easily violated", write only verified facts; if there are none, leave the headings empty.
4. **Complete the tool files.** If `tools/doc_kit/doc_symbols.json` or `tools/doc_kit/config.json` is missing, rerun the installer: use `python3 <kit directory>/install.py --target .` from the kit directory (the target project does not have `install.py`, so do not write `python3 install.py`; it only adds missing files).
5. **Run lint once on existing documentation.** `python3 tools/doc_kit/doc_lint.py`; if there are errors that are pre-existing (not introduced this time) -> `python3 tools/doc_kit/doc_lint.py --write-baseline` and tell the user. Skip this step for a brand-new project.
6. **Complete skeletons and run lint again.** When document skeletons are missing, likewise use `python3 <kit directory>/install.py --target .` from the kit directory, then run `python3 tools/doc_kit/doc_lint.py` again as in step 5.
7. **Generate design documentation (when the user chose "yes" in round two).** Clarify according to the new-task working mode confirmed in round two: if `superpowers:brainstorming` is enabled, use it first to go through goals, boundaries and trade-offs one question at a time; if ordinary questions were chosen, use ordinary questions to accomplish the same; never force-invoke a skill that is not installed. Once the scope is clear, write `overview-design.md` / `detailed-design/<module>/README.md`; write only user-confirmed content, register it in `index.md`, and run lint.
8. **Import historical tasks (when the user chose "yes" in round two).** Turn each confirmed record into `tasks/list/<number>.<name>-task.md` (number = current maximum + 1), **copy** the original evidence into `tasks/res/<number>.<name>/`, and register the source and correspondence in `tasks/index.md`; list entries whose ownership cannot be determined for the user to decide, and never merge or rewrite the original text on your own.
9. **Report.** Explain what was written, what the platform rules were replaced with, how design documentation and historical tasks were handled, how the 10 skills are used, and the current hook state.

## Common mistakes

- Asking too much: more than 4 questions in one round, or asking things the repository already shows.
- **Keeping the installation preset's platform sections**: the project actually runs on Linux/bash, but the Windows/PowerShell rules remain in the conventions section.
- **Design documentation is empty but no question is asked**: the user may need the overview design or module detailed design generated now.
- **Historical work records are found but never mentioned**: the user is not offered an import into the task list and has to move them manually.
- **Narrowing the question about "how new tasks work"**: asking only "which clarification method to use when generating design documentation" when the user needs to decide whether all future task creation, requirement parsing and task breakdown should start with `superpowers:brainstorming`; after asking, write it into the conventions section.
- **Writing an uninstalled skill into the conventions section**: writing "run superpowers:brainstorming first" when the user has no superpowers, or force-invoking it and failing; ask first: "install it and then use it / switch to ordinary questions".
- Writing the conventions section before the user answers.
- Touching the common core block, or changing the managed block of `CLAUDE.md`.
- Writing unverified architecture details into "Architecture at a glance" or "Hard constraints most easily violated".
- Running `python3 install.py` in the target project: use the installer in the kit directory to add files.

## What not to do

- **Do not write business documentation for the project**; design documentation must be confirmed by the user, and goals and boundaries must be clarified first (use `superpowers:brainstorming` if available, otherwise ordinary questions).
- Do not import or rewrite historical records on your own — copy and register only after confirmation this round.
- Do not change the common core block.
- Do not commit to git.
