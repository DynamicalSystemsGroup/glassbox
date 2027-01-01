# Decomposition (test fixture: S8 and S10 merge, S3 splits)

| subsystem | verdict | reason |
|---|---|---|
| S1 | keep | it owns the MCP surface |
| S2 | keep | it owns the Lean runtime |
| S3 | split into S3a, S3b | routes and directions are two bodies of work |
| S4 | keep | it owns projection |
| S5 | keep | it owns reflection |
| S6 | keep | it owns the interpretive runtime |
| S7 | keep | it owns persistence |
| S8 | merge into S7 | verify shares the record's reader |
| S9 | keep | it owns domain modules |
| S10 | merge into S9 | the suite runs the module's worked example |

## Open items

| item | owner |
|---|---|
| 1 | S2 |
| 2 | S3a |
| 6 | S9 |

## Active PM count

5 of 6 (`pm_sessions`)
