# Systems engineering review, round 2 (Mission 1, branch mission/1)

Reviewer archetype: senior systems engineer (INCOSE Handbook, ISO/IEC/IEEE 15288 and 29148). Read-only and non-binding. I read the schema, `mission.yaml`, `gates.yaml`, PROTOCOL §9, S0 WP18 and WP19, and the diff since c1b285e. Line numbers below are from the current tree, except `gates.yaml` and PROTOCOL §9, which I cite by section. I did not look at `records.py`, which is unbuilt.

## Verdict

Round-1 findings 1 to 5 are addressed in design. Finding 6, the requirement split, is only half done. Findings 7 to 10 are planned in WP18 and WP19 but not yet delivered.

Deferring the requirement data to WP18 in phase 1 is acceptable. I attach two conditions (findings 1 and 2).

The main residual risk is that the M1 criteria are written well, but nothing yet enforces them.

## Status of round-1 findings

| # | Round 1 | Now |
|---|---|---|
| 1 | Trace not in the data | Schema fields added (`mission.schema.yaml`: `serves`, `allocated_to`, `method`, `status`; deliverable `satisfies`). Not yet filled, because WP18 is `proposed`. Partly addressed. |
| 2 | B4 and B8 gaps | R-42 added for B4. R-24 gains a planted axiom-adding module test. Closed in text. |
| 3 | M1 to M3 have no criteria | `gates.yaml` M1, M2 and M3 now have `all_of` lists and name their 15288 review type. Closed. |
| 4 | No baselines | PROTOCOL §9 defines the functional, allocated and product baselines, plus 0.x versioning and a CI consumer check. Mostly closed (finding 5). |
| 5a to 5e | Gate defects | 5a: the phase-0 gate now lists work packages, not deliverables. 5b: R-22 exempts contract tests and fakes. 5c: thresholds are "provisional where desk or agent evidence". 5d: M2 requires one thin optimisation claim. 5e: image digest per architecture, as an OCI archive or a reproducible build. All closed. |
| 6 | Compound and process requirements | `status` is set on only 9 of 42. Compound requirements are untouched (finding 2). Partly addressed. |
| 7 and 8 | V&V plan and hazard analysis | Scheduled as WP19, which is `proposed` (finding 4). |
| 9 | N² matrix and external interface contracts | Named as inputs to WP4. I did not confirm they landed in the WP18, WP19 or contract work packages. Open. |
| 10 | Cards pre-registered | I did not re-verify. Round-4 response D lists it as the first act of WP6a. |

## Findings, ranked

### 1. Deferring WP18 is acceptable, but nothing stops M1 scopes starting on unpopulated data

- WP18 (`plan.yaml:264-276`) depends only on WP4. `WPn+2`, the initial scopes, depends on WP18 and WP19 (`plan.yaml:310-311`). That ordering is correct.
- Weak point: the schema makes `serves`, `allocated_to`, `method` and `status` optional. The `serves` description says "required from M1", but no schema rule enforces it. If `records.py trace` is late (WP8 is due by M1), a gap can pass silently.
- Recommendation: make WP18's first output a failing check. Add `records.py check` rules, "every R has a serves, an allocated_to and a method", with a dated expiry, and fail the WP18 acceptance if the check is not live.
- Cost: under half a day, since the rule is a few lines.
- Condition 1: WP8's `trace` must be accepted before WP18 is, not merely before M1.

### 2. Requirement quality is unchanged in the text; the split is the real work

- WP18's `est: 8` units covers filling about 42 requirements, splitting compounds, building the B1 to B13 matrix, and filling deliverables' `satisfies`. That is probably light.
- The compounds I measured by word count: R-28 (171 words, `mission.yaml`, R-28 block), R-36 (148), R-30 (142), R-41 (123), R-37 (111), R-32 (102). These are untouched.
- `status` use is inconsistent:
  - R-40 carries `status: firm`, but its text has a stretch clause (`mission.yaml:564-569`).
  - `stretch` is defined in the schema and in `MISSION.md:194` but is applied nowhere.
  - R-30 and R-14 still have no numbers.
- Process requirements R-22, R-25, R-27, R-29 and R-31 are now tagged, which is good. R-20 is also tagged `process`, yet its text is a product requirement (sandboxing). I suspect a tagging error. Check it.
- Recommendation:
  - Split R-40 into a firm paper-fit requirement and a stretch module requirement.
  - Add a WP18 acceptance rule that no requirement exceeds one "shall" or about 40 words without a stated reason.
  - Re-tag R-20.
- Cost: about one day on top of WP18.
- Condition 2: the split must land before the M1 scopes and keep R-ids stable (suffixes such as R-28.1) so the trace and the history do not break.

### 3. M1 to M3 criteria: mostly verifiable, five are not yet

- Verifiable as written:
  - M1's zero-orphan trace, "contracts name provider, consumers and 0.x version", and "fake passes its own tests".
  - M2's "every contract pair has a passing integration test".
  - M3's "R-28 acceptance run with transcripts".
- Not yet verifiable:
  - M1 "every open design item of `docs/users.md` §8 that phase 1 settles is settled". It is self-qualifying: the set is whatever phase 1 chooses to settle. Fix it by listing the item numbers in the gate.
  - M1 "the top risks have owners". "Top" is undefined. Fix it as "every risk at or above a stated score".
  - M1 "walking skeleton run against each contract". Name the evidence artifact, for example a transcript per contract.
  - M2 "every subsystem accepted". This is circular unless M2 says what accepted means, which it does not.
  - M3 "as-built tree matches the contracts and the ledger". No method is given. Say who runs the audit, and with what: a records.py report, with a fresh reviewer.
- Also, M2 has no entry criteria and no stated baseline, though PROTOCOL §9 promises baselines at M1, M2 and M3. §9 defines only functional, allocated and product baselines (M1 and M3). M2's integration baseline is missing.
- Recommendation: edit the five items; add a one-line M2 baseline.
- Cost: about two hours.

### 4. The V&V plan and hazard analysis are scheduled late and untied to the contracts

- WP19 is phase 1, `critical`, 8 units, depending on WP4. Yet `WPn+1`, the contracts and fakes (`plan.yaml:290-300`), depends on WP11..n and WP7, not on WP19. The hazard log therefore cannot shape the contracts, which was the point of finding 8.
- Suggested ordering: WP19's STPA control-structure pass comes before the contracts, and its requirements feed WP18's split.
- The M1 criterion "the V&V plan and the hazard log exist" checks existence, not content.
  - Strengthen it: every hazard maps to a requirement or a risk-register entry.
  - Add a floor of hazard coverage: a timeout, crash or out-of-memory kill yields "unknown", never "valid".
  - Name the audit-blind-spot statement for R-7's open list of floor constructs, since R-7 lists three and acknowledges none beyond them.
- The held-out partition for the seeded 20-claim set is an adopted action (round-4 response D), but I do not see it in WP19 or WP6b. Place it in one named work package.
- Cost: add a dependency edge and two M1 criteria rewrites, about one hour. The sequencing cost is small if WP19's first half is short.

### 5. Baselines are defined, but their change control is thin

- §9 says a breaking change needs "both sides' tests changed in one work package", with a CI consumer check. That is correct.
- Still missing:
  - Where the baseline lists live (a manifest, or the merge-commit tag).
  - A version-compatibility matrix as data, in a named file, so the CI check has something to read.
  - Fixtures, thresholds and trade-study outputs as configuration items. They were in round-1 finding 4 and are not mentioned in §9.
- Recommendation: add a `baseline.yaml` listing configuration items and versions at M1, produced by WP18 or `WPn+2`. This is also the M3 audit's checklist.
- Cost: half a day.

### 6. B1 to B13 coverage: complete by source tag, thin by test

- Every B appears in some requirement's text or `source`: B1 and B2 (R-1), B3 (R-2), B4 (R-42), B5 (R-4), B6 (R-5), B7 (R-21), B8 (R-24), B9 (R-3), B10 (R-16), B11 (R-17), B12 (R-10 and R-12), B13 (R-7). That is a clear improvement.
- Concerns:
  - B1, B2, B3 and B9 each hang on one requirement of 13 to 17 words. These are among the most important boundaries.
  - Several `checked_by` entries are still review-based (for example R-17, "a review").
  - WP18's B1-B13 matrix is not yet built. MG3's promise "each with a test" is therefore unproved until it is.
- Recommendation: the matrix needs three columns: boundary, requirement, named negative test. WP18 should fail if any cell is empty or its method is "review". Cost: inside WP18.

### 7. Smaller points

- R-20 and R-42 verification is strong, planted tests including a malicious `initialize`. Keep it.
- M1 `all_of` includes "D-1 and D-2 complete" but phase 0's gate allows `Cargo.lock`, `lake-manifest.json` and the image to slip to M1. That is an end-loaded dependency; give each a WP and a date before M1.
- The weekly-cadence change (DIR-36) is sensible. For forecasting, record the first ten answered items by hand, as stated.

## What is now sound

- The data model supports the full trace, once filled. `satisfies`, `serves`, `allocated_to`, `method` and `status` are the right fields, and the schema encodes the statuses.
- Gates M1 to M3 carry criteria as data, with 15288 review types named. This is the largest improvement since round 1.
- The phase-0 gate no longer depends on phase-1 work (the original impossibility).
- R-22's treatment of fakes; the image digest per architecture; the thin optimisation claim before M2; the widened walking skeleton.
- B4 and B8 now have requirements and planted negative tests.
- Good-enough is computable: firm and process requirements, plus conditional ones where triggered.
- Baselines exist as a concept in §9, and WP19 names an STPA scope that fits the product's actual hazard (false assurance).

## Suggested order

1. Findings 1 and 2 conditions, built into WP18's acceptance.
2. Finding 4's dependency edge.
3. Finding 3's five criteria edits.
4. Finding 5's baseline manifest.
5. Finding 6's matrix, as part of WP18.
