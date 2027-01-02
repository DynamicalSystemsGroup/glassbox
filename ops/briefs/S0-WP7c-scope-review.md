# Trust and architecture review of the scope of S0/WP7c, after the fact

Commissioned by the ACE on 2027-01-02, after the register audit (audit-exception correcting the S0/WP7c approval at register line 193) found the scope approved with `reviewers: []` although its own front matter says the trust and architecture reviewers attend (org/PROTOCOL.md §4; org/gates.yaml work-package-approval). These reviews are that attendance, held late. No WP7c work has started; a scope-update pass is planned after S0/WP7's acceptance.

- Scope: ops/work-packages/S0/WP7c-scope-of-work.md (T1, feeding contracts); parent S0/WP7
- Read at: dev f9601ec; reference review ops/briefs/S0-WP7-scope-review.md
- Roles: trust reviewer and architecture reviewer, read-only; nothing run

## Verdicts: trust PASS WITH CONDITIONS; architecture PASS WITH CONDITIONS

The scope is honestly throwaway. Its capability owners (S7, S2, S9, S1, S8, S10) match the capability map, the module-hook and lean-module directories keep B8 in S9's and S5's territory without building a loader, and certifies-versus-leaves is honest apart from conditions 2 and 3.

## Conditions

1. **Boundaries** (:7 against :230, :43, :91, :144). Make the approval line and the factoring list agree (B1 and B7 are missing from the approval line), and add B2 (Beam's reply never becomes a status) and B6 (say how module Lean reaches Lean: from the user's or the repository's files, never from Python).
2. **R2's axiom refusal** (:86, :90-91) comes from Lean's own audit (`#print axioms` plus the emitter's floor check) run on the module Lean. A hook-side text scan may reject earlier, never accept.
3. **R3 and Python** (:107-109, :115). Say where the reflection is re-derived for the tamper plant. If outside the Python-free re-check, say so, and keep "Lean's status" apart from "validation status".
4. **The B13 floor.** R3's re-check shows the floor items, and R5 plants `native_decide`, `partial def` and `implemented_by` besides `sorry` and a user `axiom`, with one plant in the R3 re-check.
5. **The definition of done** (:213, :358). The delivery record cites results/bench.json and results/two-sessions.json from a gated run, and every `holds` row cites its own log entry.
6. **Acceptance** (:361). The trust reviewer's three yes/no answers are a reading of the findings and accept nothing.
7. **The Lean plant table** (:315-320, and verified_by in R2, R3, R5) carries the skeleton's plants: symlink escape from container output (U12's fetched tree and session clone, U15's results directory); a statement-rewriting `macro_rules`, a claim through an `abbrev` alias, an `initialize` block, an axiom claim or axiom-dependent proof (U14's module Lean and R5's claim files); the prelude bypass (a module or claim file redefining `Nat` or `Eq` must not bind); and the binding rule (the harness's own modules only, Init plus the pinned Mathlib, never the claim's or a module's; a module is never a harness module, B8).
8. **WP7's text and the nested zones** (WP7:347 against WP7c:417-427). WP7c edits only LOG.md among WP7's files (the ACE rules open decisions 1 and 3 that way, below); WP7 gets a one-line correction through change control; WP7c's PM checks that WP7's hygiene names both zones before any unit starts.
9. **The Confirm refusals** (R1, :66, against capability-map.yaml:307). The six are the spike's choice; the findings hand WPn+1a the difference from S7's list; the spike defines nothing of S7's.
10. **Pre-deciding.** R7's version line (:196) becomes "observations relevant to the version"; the start-up-parameter designation (:66, :396) is labelled "the spike's stand-in, not a proposal".
11. **Running beside WP7b.** WP7c's bench and two-sessions and WP7b's Loogle runs never share a window; the PM sequences them.

## Rulings

- Open decisions 1 and 3 take their defaults: WP7c edits none of WP7's `server/`, `all` or `hygiene`, and appends only to LOG.md.
- All conditions go into the planned scope-update pass, before any WP7c unit starts.
