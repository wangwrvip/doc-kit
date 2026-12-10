# Bug Fixes

| Attribute | Value |
| --- | --- |
| Current version | <current version> |
| Last updated | <YYYY-MM-DD> |

## Naming and evidence

- Issue documents live in `{{DOCS_ROOT}}/bug-fixes/list/<number>.<name>-issue.md`; numbers increase across the project.
- Evidence lives in `{{DOCS_ROOT}}/bug-fixes/res/<number>.<name>/`, matching the issue number and name.
- Copy evidence into the evidence directory and describe only symptoms and conclusions in the document, so moving the original does not break references.

## Issue document template

```markdown
# Issue N: <name>

## Description

<symptom, impact and conditions>

## Related documents

- `<design, task or review document>`

## Environment

- Version / platform: <environment>
- Reproduction: <step by step>

## Options

<options, trade-offs and the chosen reason>

## Fix

### Implementation

<root cause and fix>

### Changed files

| File | Change |
| --- | --- |
| `<file>` | <what changed> |

### Verification

<cases, commands and expected results, with before/after evidence>
```

## Records

| Number | Issue | Date | Status | Document |
| --- | --- | --- | --- | --- |
