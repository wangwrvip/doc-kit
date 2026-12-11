# <module> test cases

| Attribute | Value |
| --- | --- |
| Module | <module path> |
| Related design | <module README path> |
| Last updated | <YYYY-MM-DD> |

## Case list

| ID | Requirement | Preconditions | Steps | Expected | Automation |
| --- | --- | --- | --- | --- | --- |
| TC-<module>-001 | REQ-001 / — | <preconditions> | <1. … 2. …> | <observable result> | <test file or case name / manual> |

## Maintenance rules

- One file per module; TC IDs increase within the file. Cross-module cases live in the primary module and say so.
- Write `REQ-xxx` for the related requirement; write `—` for pure refactors and chores.
- Under Automation, name the test file and case so the case-execution log can link back.
