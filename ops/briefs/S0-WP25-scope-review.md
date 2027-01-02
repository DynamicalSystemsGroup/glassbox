# Trust review of the scope of S0/WP25, after the fact

Commissioned by the ACE on 2027-01-02, after the register audit (audit-exception correcting the S0/WP25 approval of 2027-01-02T04:00:16Z) found the scope approved with `reviewers: []` although it touches trust boundaries (org/PROTOCOL.md §4; org/gates.yaml work-package-approval). This review is the trust reviewer's attendance at that approval, held late.

- Scope: spikes/demo-knowledge-complex/SCOPE.md (S0/WP25, T1 spike, the knowledge-complex demonstrator)
- Read at: dev f9601ec (U0, U1, U2 on dev; U3 in the merge gate; U2b under review)
- Role: trust reviewer, read-only; nothing run or planted (the image and volume are needed for that)

## Verdict: PASS WITH CONDITIONS

No route was found for a language model to assert truth: R6 bars a model client, statuses come from the verdict record, and Decision 1 has Lean win on disagreement. What the spike certifies against what it leaves to the product is stated honestly (SCOPE.md:378-394).

## Conditions

1. **The approval record is false.** SCOPE.md:7-8 says "with the trust-reviewer attending"; none attended. Correct it to say this review, after the fact, is the attendance. The register line is not amended; a corrective line cites this brief.
2. **B6 (no back-flow) has no planted failure.** The emitter (projection) and the Lean-print reader (reflection) both sit in bridge/ (U3), exposing B6 and B9. Split them into modules that do not import each other, test that the Lean claim files import nothing generated except the data module, and add a back-flow plant. WP25b.
3. **The B13 floor is not audited.** R5 and R10 check only axioms and `sorry`. Require a scan of claim and data modules for `notation`, `macro`, `elab`, `implemented_by`, `extern`, `partial`, `unsafe` and `opaque`, with a plant for each, and state that a text scan is a hint and never the guarantee (the Expr-level gate is). U2's global `notation` hole (LOG.md:327) is the case the scope should have named. WP25b, or U2b if cheap.
4. **Isolation is tested too late.** The hygiene target and the writable-mount plant sit in U7 (WP25b), but containers already run in WP25a. Move both to Gate A.
5. **The definition of done can be met vacuously.** Route (b) "could not run" counts as met only with the finding handed to the ACE, and the claim then reads "route (a) only". Define "open item" as a list in DELIVERY.md.
6. **R6's no-model-client check is a text scan.** Label it a hint; the guarantee is the emitter's pinned imports plus the network off.

The trust reviewer attends U3, as the scope says (SCOPE.md:421); U3's trust review was held before its merge.

## Ruling

Conditions 1, 4 and 5 before Gate A; 2, 3 and 6 in the scope revision for WP25b. None holds a merge already under way.
