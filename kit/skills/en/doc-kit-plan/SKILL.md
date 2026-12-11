---
name: doc-kit-plan
description: Use when a task and an implementation plan need to be connected: "write an implementation plan", "turn this task into a plan", "import a plan", "link the plan to the task", or "plan".
---

# doc-kit-plan

Draw one traceable line in either direction: task -> implementation plan, or an
existing spec / plan -> task. Requirement clarification and plan writing stay
with `superpowers:brainstorming` and `superpowers:writing-plans`; this skill only
handles placement, registration and two-way links.

Document paths are relative to the documents root; project-root files
(`AGENTS.md`, `tests/`) use the full project path.

## When to use / when not to

Use when a task needs an implementation plan, when an existing spec or plan must
be imported into the task navigation table, or when the plan and the task row do
not reference each other.

Do not use:

- Before the requirement is clear -> run `superpowers:brainstorming` first.
- To write the plan body -> use `superpowers:writing-plans`; this skill decides
  where it lives and how it is registered.
- To register a task only -> `doc-kit-task`.
- To review progress when resuming -> `doc-kit-resume`.

## Steps

1. **Pick the direction first.** Either "a task exists, a plan is missing" or "a
   plan exists, a task is missing"; when both are missing, register the task
   first. If the direction is unclear, ask the user; do not guess.
2. **Clarify before planning.** When goals, boundaries or trade-offs are unclear,
   follow the working mode recorded in `AGENTS.md` and run
   `superpowers:brainstorming`; write no plan before that is done.
3. **Task -> plan.** Read the task's navigation row; write the plan with
   `superpowers:writing-plans` into the project's plan directory (by default
   `docs/superpowers/plans/`; project plans go in `tasks/plans/`), with the
   `TASK-xxx` link and the spec path at the top; then write the plan path into
   the row's Document column. Plan steps correspond to the row's scope.
4. **Plan -> task.** Add a `TASK-xxx` row to the `tasks/index.md` navigation
   table, filling the requirement / design / test-case / review columns (write
   `—` when absent); write the task ID back into the plan header. One plan maps
   to one task; do not register it twice.
5. **Link both ways.** The navigation row points at the plan and the plan header
   points back at the task. Titles and IDs must match on both sides; update both
   links when either changes.
6. **Do not copy the body.** Keep only a summary and a link in the task row; the
   plan remains the single detailed source.

## Output

- An implementation plan (or one new task row), with links both ways.
- The task navigation entry, plus the spec and plan paths when relevant.

## Common mistakes

- Writing a plan without brainstorming: goals and boundaries are unsettled and
  the plan gets rewritten.
- Keeping steps in both the plan and the task row: the two drift apart.
- Importing the same plan as several tasks: IDs and the navigation table become a
  mess.
- Renaming one side only: the two-way link breaks.
- Copying the plan body into the task row: two texts to maintain.

## What not to do

- Do not replace `superpowers:brainstorming` or `superpowers:writing-plans`.
- Do not decide requirement trade-offs, plan scope or task priority for the user.
- Do not commit to git automatically.
