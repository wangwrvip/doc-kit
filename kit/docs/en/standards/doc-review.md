# Documentation Review

Last updated: 2026-12-10

## Purpose

Keep documentation consistent across documents, complete in goals and boundaries, actionable for developers, traceable from requirement to acceptance, and maintainable over time.

## Scope

All engineering documents under `{{DOCS_ROOT}}/`, with emphasis on overview design, detailed design, standards and review documents. Reference material is supporting evidence, not the primary source of constraints.

When documents conflict, the overview design wins, then the detailed design, then standards, then the index, then `README.md`, then other material.

## Steps

Run the steps in order; do not skip ahead when a step fails.

1. Confirm scope: the documents under review and the phase goal.
2. Quick structure check: headings, numbering, links and references.
3. Consistency check: key statements across documents, terminology and constraints.
4. Quality check: completeness, accuracy and actionability.
5. Symbol check: run `python3 tools/doc_kit/doc_symbols.py` and `python3 tools/doc_kit/doc_lint.py`; record the scope and a result summary. A symbol declared as existing but not found in code is P1; planned items must be marked "to be implemented" or "example".
6. Risk check: open questions, missing boundaries and risks.
7. Conclusion: produce the finding list and the verdict.
8. Regression re-check: after fixes, re-check and close the findings.

Grading: P0 blocks the phase, P1 must be fixed this phase, P2 is fixed before phase close, P3 is a suggestion. The verdict is pass (no P0/P1 and no key open item), pass with conditions (no P0, few P1/P2 with a fix plan), or fail (any P0 or unresolved key decision).

## Report template

```markdown
# Documentation Review Report

## Scope
- Documents:
- Phase:
- Reviewer:
- Date:

## Verdict
- Result: pass / pass with conditions / fail
- Summary:

## Findings
| ID | Level | Document | Location | Finding | Suggestion | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | P1 | detailed-design/<module>/README.md | Section 3.1 | <finding> | <suggestion> | Open |

## Symbol check
| Symbol | Document | Code | Result |
| --- | --- | --- | --- |
| <symbol> | <location> | <location> | pass |

## Re-check
- Date:
- Closed:
- Remaining:
```
