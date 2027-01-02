# Trust and architecture review of the scope of S0/WP7b, after the fact

Commissioned by the ACE on 2027-01-02, after the register audit (audit-exception correcting the S0/WP7b approval at register line 194) found the scope approved with `reviewers: []` although it touches B3, B4 and B7 and feeds contracts (org/PROTOCOL.md §4; org/gates.yaml work-package-approval). These reviews are the attendance at that approval, held late. No WP7b work has started; it waits on S0/WP7's acceptance.

- Scope: ops/work-packages/S0/WP7b-scope-of-work.md (T1); parent S0/WP7
- Read at: dev f9601ec; reference review ops/briefs/S0-WP7-scope-review.md
- Roles: trust reviewer and architecture reviewer, read-only; nothing run

## Verdicts: trust PASS WITH CONDITIONS; architecture PASS WITH CONDITIONS

Both confirm planted failures exist for R1, R3, R5, R6 and R8; non-goals leave decisions and acceptance to the product; Lean stays the only source of truth; the blast zone's four paths match the deliverables.

## Conditions

1. **Attendance** (scope:7, :392, :431-432, :284-288). The trust reviewer attends the whole scope, not only U9's residual-check text; add the architecture reviewer to the team, approval and acceptance, since WP7b feeds the client-matrix and Loogle contracts.
2. **Boundaries** (scope:271). One line per boundary naming the requirement that touches it. Justify B4 (R-42's unconfirmed field) or drop it; add B5 (R2(d) measures the reflection reaching the agent unaltered), B10 (the vendor-name scrubber, the C1–C4 keys) and B11 (the replay stub).
3. **A two-way dependency** (scope:136, :283, :289; WP7:147-148). WP7's LD2 view-integrity row reads WP7b's "accepted by" header while WP7b depends on WP7, and non-goal :40 says findings are never acceptance evidence of a trust property. WP7's row stays `not exercised` until WP7b is accepted; WP7b owns that row in its own rows file, or WPn+1b reads the header; "accepted by" certifies the package, never the property.
4. **Vacuous paths in R2** (scope:89-97). Add an outcome for a client that never calls the tool (`not called`), with a planted transcript; plant a run whose reply the harness altered; keep the trust reviewer's reading as the gate for findings-cite (it cannot catch a sentence that claims more than its transcript); name the vendor-name list's file.
5. **The Loogle pin** (scope:152-163). A commit hash, with a planted branch or tag reference that fails env-check.
6. **Carry-forwards from the WP7 skeleton reviews.** Replay recordings come only from a WP7-accepted skeleton with the statement-binding fix, and findings say nothing about status truth. In R8/R9: writes to results/, run files and anything copied from a container use no-follow opens and refuse non-regular entries, with a symlink plant at results/. The host-unchanged check uses `git status --porcelain --ignored` including .git, a before-and-after list of `glassbox-` containers, volumes and images by id, and a check that the cache mount is `:ro`; never mtime or size, never excluding .git.
7. **The stub MCP server** (R1, :52-60) is declared in capabilities_touched as "a stub MCP server, throwaway, replay only (S1's capability, never kept)", with a ledger line.
8. **Pre-deciding.** R4's LD2 text (:129, :146) is "proposed text", adopted only by S0's own decision; R7 (:203) keeps "recommends none" and its planted check.
9. **Running beside WP7c** (with WP7c R6). WP7b's Loogle runs and WP7c's bench and two-sessions never share a window; the PM sequences them, and WP7b reuses WP7c's gate.sh read-only once it exists, or records its own glue in the ledger.

## Ruling

All conditions go into the scope-update pass planned after S0/WP7's acceptance, before any WP7b unit starts.
