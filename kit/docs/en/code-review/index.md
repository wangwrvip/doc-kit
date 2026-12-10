# Code Review

Create one review document per source file, mirroring the code path:
`{{DOCS_ROOT}}/code-review/src/<mirrored path>.md`, copied from
`src/_template_code-review.md`. A header and its implementation belong to the
same module and may share one document.

## Rules

Record findings before changing code. Discuss one issue at a time and confirm the fix before editing. Add comments explaining intent, constraints or reasons.

### G1 Control-flow completeness

Cover all branches, include `default` in switches, prove loop termination, and give recursion a base case and a depth limit.

### G2 Error handling and return values

Check return values and do not swallow errors. Log key failure paths once. Keep exception safety, or handle allocation failure when exceptions are disabled.

### G3 Resource pairing and release

Pair acquisition and release for memory, file descriptors, sockets, locks and connections on every path, releasing in reverse order.

### G4 Concurrency and shared state

Protect shared data with locks or atomics, wait on condition variables in a loop, keep lock ordering consistent and critical sections short.

### G5 Clarity, performance and over-design

Keep logic direct. Avoid per-iteration allocation, needless deep copies, hot-path logging and busy polling. Comments must match the implementation.

### G6 Entry-argument checks

Validate arguments at public, thread, callback and protocol entry points. Check pointers together with lengths, and ranges for integers, enums, timeouts and flags. Fail early without side effects.

### G7 Comment completeness and freshness

Comment functions, classes, structs, macros, globals and key fields. Comment protocol steps, state changes, resource handling, boundaries and error returns. Keep comments current.

### G8 Keep code concise

Express the same logic with fewer syntax elements while preserving readability. Prefer early returns and flat structure; avoid redundant branches, temporaries and nesting.

<!-- doc-kit:preset-check-rules -->

## Re-check

After a review or fix round, run another round if a new issue appears, until no new issue remains. Re-check after changes to public interfaces, concurrency, resource management or error handling.

## Results

This table is an index only; details live in the module review documents.

| Date | Module | Document | Regression | Status |
| --- | --- | --- | --- | --- |

Row example:

```markdown
| <YYYY-MM-DD> | <module> | [<review document>](src/<mirrored path>.md) | <command and result> | <status and conclusion> |
```

## Decisions

Record user decisions and unresolved findings here. Allowed status values: pending decision / pending user review / fixed (date) / handled / won't fix (reason).
