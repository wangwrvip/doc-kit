---
name: doc-kit-plan
description: Use when a task and an implementation plan need to be connected: "write an implementation plan", "turn this task into a plan", "import a plan", "link the plan to the task", or "plan".
---

# doc-kit-plan

Create bidirectional links between tasks and implementation plans and register indexes; it does not replace `superpowers:writing-plans`.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "write an implementation plan", "turn this task into a plan", "import a plan", or "link the plan to the task".
Do not use: requirement clarification (`superpowers:brainstorming`), task registration (`doc-kit-task`), or resuming (`doc-kit-resume`).

## Process

1. Decide the direction (task→plan or plan→task); if both are missing, register the task first. Clarify requirements with `superpowers:brainstorming` first.
2. Task→plan: read the task row and location with `doc-kit flow task show TASK-xxx` (do not grep or read `tasks/index.md` in full); write the plan with `superpowers:writing-plans` under the project's plan directory (default `tasks/plans/TASK-xxx.md`); put the TASK link and Spec path at the top and write the plan path into the navigation row's "Document" column.
3. Plan→task: get the ID with `doc-kit flow task next-id`, add a `TASK-xxx` row to the navigation table with requirement/design/case/review cells (`—` when absent); write the task ID back into the plan header; never import the same plan twice.
4. Verify the bidirectional link: IDs and titles match on both sides; do not copy plan content into task rows.

## Output

- One plan (or task row) + bidirectional links + index registration.

## Common mistakes

- Skipping brainstorming; writing steps on both sides; importing one plan twice; updating only one link.

## What not to do

- Do not replace `superpowers:writing-plans`; do not make requirement trade-offs for the user; do not auto-commit.
