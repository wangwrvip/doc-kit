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
be imported into the task list, or when the plan and task document do not
reference each other.

Do not use:

- Before the requirement is clear -> run `superpowers:brainstorming` first.
- To write the plan body -> use `superpowers:writing-plans`; this skill decides
  where it lives and how it is registered.
- To create a task document only -> `doc-kit-task`.
- To review progress when resuming -> `doc-kit-resume`.

## Steps

1. **Pick the direction first.** Either "a task exists, a plan is missing" or "a
   plan exists, a task is missing"; when both are missing, create the task first.
   If the direction is unclear, ask the user; do not guess.
2. **Clarify before planning.** When goals, boundaries or trade-offs are unclear,
   follow the working mode recorded in `AGENTS.md` and run
   `superpowers:brainstorming`; write no plan before that is done.
3. **Task -> plan.** Read the task's goal and breakdown; write the plan with
   `superpowers:writing-plans` into the project's plan directory (by default
   `docs/superpowers/plans/`), with the task document link and the spec path at
   the top; add the plan path to the task document's execution section. Plan step
   numbers match the task breakdown one-to-one.
4. **Plan -> task.** Create a document from the task template in the task index,
   with the next number after the current maximum, and map the plan's work items
   onto the task breakdown; record the plan's source path in the document. One
   plan maps to one task; do not import it twice.
5. **Link both ways.** The task document points at the plan, the plan header
   points back at the task, and the task index lists it. Titles and numbers must
   match on both sides; rename both when either changes.
6. **Do not copy the body.** Keep only a summary and a link in the task document;
   the plan remains the single detailed source.

## Output

- An implementation plan (or a new task document), with links both ways.
- The task index entry, plus the spec and plan paths when relevant.

## Common mistakes

- Writing a plan without brainstorming: goals and boundaries are unsettled and
  the plan gets rewritten.
- Keeping steps in both the plan and the task: the two drift apart.
- Importing the same plan as several tasks: numbers and the index become a mess.
- Renaming one side only: the two-way link breaks.
- Copying the plan body into the task document: two texts to maintain.

## What not to do

- Do not replace `superpowers:brainstorming` or `superpowers:writing-plans`.
- Do not decide requirement trade-offs, plan scope or task priority for the user.
- Do not commit to git automatically.
