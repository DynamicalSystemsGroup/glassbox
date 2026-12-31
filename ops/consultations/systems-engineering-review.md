# Systems engineering review of Mission 1 (branch mission/1)

Reviewer archetype: senior systems engineer (INCOSE Handbook, ISO/IEC/IEEE 15288 and 29148). Read-only. Non-binding. Words: about 1,400.

**Overall.** The structure is unusually disciplined for a pre-build mission. The scope hierarchy, the contract-plus-fake pattern, the self-approval audit and the data-driven gates are sound. The weak point is the join between the layers. The mission's own data model cannot yet express the trace the rules say it computes. The gates that matter most (M1, M2, M3) have no exit criteria. Several phase plans cannot meet their own gates. Findings are ranked below.

## Findings, ranked

**1. The goal → requirement → deliverable → subsystem chain is not in the data, so the trace is not computable from the mission.**
- Evidence: `org/schemas/mission.schema.yaml` gives a requirement only `id, requirement, source, checked_by`.
  - `source` is free prose ("B1, B2", "OD-6; OD-12", "DIR-20; OD-23 (SC-4)").
  - There is no goals field, no allocated-to-subsystem field, no verification-method field and no owner.
  - Deliverables have `serves: [goals]` only. Subsystems link to nothing.
- The only R→MG edges are asserted later, per work package, in each scope's `traces_to: [R-n, MGn]` (`org/SCOPES.md` §6.2 example). Nothing checks that those agree across scopes.
- `records.py trace` (S0/WP8, phase 1) can therefore find a requirement no scope covers. It cannot find a requirement attached to no goal, or a goal with no requirement.
- Prediction: when run, MG5, MG8 and MG9 will show requirements whose goal mapping exists only in scope front matter.
- Recommendation: add `serves: [MGn]`, `allocated_to: [Sn]`, `method: test|inspection|analysis|demonstration` and `owner` to each requirement. Add `satisfies: [R-n]` to deliverables. Give each `checked_by` a stable id (`V-R12-1`) that scopes cite as `verified_by`.
- Cost: about a day of ACE edits, with a schema change and a records.py rule "no orphan R, MG or D". Do it before the M1 scopes are written, so the trace is built forward and not back-filled.

**2. B1–B13 coverage has gaps, although MG3 promises "each with a test".**
- Evidence: `grep` of `mission.yaml` finds no `B4` anywhere. The V&V boundary (unconfirmed claims do not advance as "meaning what was intended") is only partly carried by R-4.
- B8's "never adds an axiom, never bypasses Confirm" is not in R-24. R-24 checks only the core diff and one claim per module.
- Recommendation: a boundary-to-requirement-to-test matrix, generated from `source`. Add a requirement for B4, and a module-level negative test for B8 (a module that adds an `axiom` is rejected).
- Cost: low. This is also the cheapest trust-assurance win.

**3. M1, M2 and M3 are decisions with no entry or exit criteria.**
- Evidence: `org/gates.yaml` lines 150–152 give each only `held_by` and `when`. Phase 0 has an `all_of` list. The milestone gate (line 98) lists `checks: [rehearsal-review, consultants, spot-checks]`, which are activities, not criteria.
- Nothing says what baseline is frozen. In 15288 terms M1 is a combined requirements, architecture and preliminary design review. M2 is an integration readiness review. M3 is a qualification and configuration audit.
- Recommendation: add `all_of` lists as data. For M1: the trace has zero orphans; every contract has a Hosting section, a version and a fake that passes its own tests; every `docs/users.md` §8 item is settled; the skeleton has been run against each contract; the top risks have owners; the R-30 thresholds are recorded, flagged provisional where they rest on desk data. Add an M3 audit that the as-built tree matches the contracts and the ledger (a functional and physical configuration audit).
- Cost: half a day.

**4. The M1 baseline does not exist as a named set of configuration items, and the contract freeze is undefined.**
- Evidence: `MISSION.md` ("before they freeze") and R-26 use "freeze", but nothing defines it.
- PM-to-PM renegotiation is allowed (`MISSION.md`, "When the PMs start"). `PROTOCOL.md` §9 says the office decides contract changes.
- Four things are not versioned as items: fixtures (the seeded misformalisation set), trade-study outputs, thresholds and the capability map.
- Recommendation: define baselines. Functional = mission.yaml plus thresholds. Allocated = scopes, contracts and the capability map at M1. Product = the M3 commit. For each contract state a compatibility rule (a major bump needs both sides' tests changed in one work package, as §9 already says) and a version-compatibility matrix that CI checks.
- Cost: one page in `org/PROTOCOL.md` §9 plus a records.py check.

**5. Several phases cannot meet their own gates as written.**
- (a) Phase 0 gate and D-1. `gates.yaml` `phase-0-accepted` requires "D-1 accepted". D-1's description includes the records tool "S0/WP2, WP8, WP9", but `plan.yaml` puts WP8 and WP9 in phase 1. Either D-1 is split or the gate can never close.
- (b) R-22 against fakes. R-22 says "no kept service code before M1", checked by the first non-`spikes/` service-code commit on `dev`. Yet S0/WPn+1 (phase 1) delivers "interface contracts, with fakes". S0/WP10 runs those fakes in CI before M1. Fakes are kept code, and the term "service code" is undefined. Fix: put fakes under `docs/design/contracts/` and state that they are not service code, or reword R-22.
- (c) R-30 thresholds at M1. The detection-rate threshold is set at M1 from phase-1 evidence. That evidence is "agent user-testers on mocked content" (S0/WP6b) and desk data, because reflection does not yet exist. The TC-5 and human TC-2 and TC-9 runs are in phase 2 (S0/WP13). The M1 lock is therefore provisional by construction. It is honestly labelled, but M1 should say it commits to a method, not a number.
- (d) Highest-risk integration is last. The worked example is the one claim that exercises all eight journeys. It is built in phase 4 (D-7), after M2. Phase 3 integrates through the smoke claim `n-1+1=n` and the basic-maths module only. A contract flaw that only an optimisation claim exposes would therefore surface after the M2 baseline. R-24's core-diff check on the third module also falls after M2.
  - Fix: add a thin optimisation claim end to end (reflection, experimentation, Confirm) to phase 3's exit, or move the M2 criteria to include it.
  - Cost: a re-sequencing of S9, which phase 2 already starts.
- (e) The image digest. D-2 says "pinned by its local digest, publishing not needed". A locally built multi-architecture image has no portable digest. R-13 ("rebuilds in the image pinned by digest") and TC-5 (a clean 16 GB laptop) need either a reproducible build or a registry reference. Decide which digest, per architecture, and whether TC-5's timer includes the build.

**6. Requirement quality.** Several requirements fail the "singular, verifiable" tests of 29148.
- Compound:
  - R-28 holds about ten shalls (journeys, two clients, two vendors, humans, 20-claim detection, Confirm and refusal, merge, rebuild, `verify`).
  - R-36 covers conformance, a matrix, a bridge, setup guides and timing.
  - R-10 covers five rules, R-14 three, R-29 about six, R-30 four, R-38 six, R-41 six.
- Process or organisational, not product: R-22, R-25, R-27, R-29, R-31. These are good rules, but they are tagged as requirements on the system. They need a separate class (project requirements), or they distort "R-1..R-41 met".
- Unverifiable or open-ended as worded:
  - R-15 ("no code path differs by kind of user") is a negative universal.
  - R-17 is checked by "a review".
  - R-23's "why its shape survives" is prose.
  - R-34's list ("types, coercions … junk values") is open, and a 20-claim sample gives no coverage claim.
  - R-8 is a universal quantifier checked on one example.
  - R-20 sets caps with no values.
  - R-37 ("at least what lean-lsp-mcp offers") references a moving, unversioned target. Pin a version.
  - R-9 is partly design ("default zoom is one leg per named theorem").
- Conditional or stretch inside a "met" definition: R-32, R-33, R-35 and R-40's stretch clause conflict with "good enough: R-1 to R-41 met" (`MISSION.md`, Definitions). R-33 may be non-applicable.
- Not testable yet: R-30 and R-14 give no numbers (thresholds are TBD at M1).
- Recommendation: a split pass producing about 70 singular shalls, each with `method` and `owner`. Add a `status: tbd|conditional|stretch|process` field so "good enough" is computable. Cost: about two days of ACE and reviewer time, best done before M1 scopes.

**7. The verification and validation plan has a structural hole and one circularity.**
- Evidence: `PROTOCOL.md` §7's tiers 0 to 2 are cadence tiers (author, PM, acceptance). They are all verification. There is no verification matrix and no qualification-level definition (unit, contract, integration, system, acceptance). Validation is entirely user tests (TC-*), mostly non-blocking human tasks, with agent stand-ins.
- Circularity: the 20-claim seeded set is built by S0/WP6b, then owned by S5, then reused for R-34's regression and R-28's acceptance detection rate. Builders tune to the acceptance set. Keep a held-out partition, authored and sealed by someone not on S5, and report the partition.
- Agent testers and agent builders on the same model family give correlated errors. R-36 requires two vendors for drafters, which helps, but not for reviewers.
- The verifier of record is unbuilt. R-29, R-31, the trace and the gates all rely on `records.py`, which has no stated verification (S0/WP2 is type T8). Give it its own test suite and a planted-defect corpus.
- Cost: a V&V plan page at `docs/design/` (the integration test plan is already a deliverable), plus the held-out set.

**8. A hazard analysis is missing for a system whose only product is assurance.**
- The principal hazard is false assurance: a "valid" or "confirmed" status shown when the claim is misformalised, a tool timed out, or the audit missed a trusted construct.
- Not covered:
  - degraded-mode semantics: a Lean timeout, an out-of-memory kill or a pool crash must yield "unknown", never "valid" or a retry that hides it;
  - R-7's floor kinds are a closed list: `implemented_by`, `extern`, `partial def`. Others (for example `unsafe`, `@[csimp]`, `native_decide`'s axiom, and macros or elaborators in dependencies) need a "what does the audit not see" statement.
- Prompt-injection and tool-description trust: reflected content flows to LLM clients. There is no threat model or STPA-style control-structure analysis. R-20 covers sandboxing only.
- No non-functional requirements: latency, concurrency for swarms (§8 item 8 is a trade study, not a requirement), crash recovery, log retention.
- Recommendation: a one-week STPA or FMEA over the six transitions, producing requirements, a hazard log tied to `ops/risks.yaml`, and trust-reviewer test cases. Cost: medium, high value.

**9. Interface management is thin on external and system-boundary interfaces.**
- Contracts cover subsystem pairs. The "every contract pair has an integration test" rule (R-26) needs the pair list. Produce an N² matrix from the capability map first. Nine providers imply up to about 36 pairs, so size S10's work from it.
- The external interfaces that dominate risk have no owner or ICD: the MCP specification, Lean REPL, Beam, the language server, Loogle, the git exchange, the container and host boundary, and the client matrix. D-2 pins versions, and S0/WP5 scouts them, but there is no contract-style document per external interface (data format, errors, ordering, timing, version policy, and what breaks on a bump).
- Recommendation: treat each external interface as a contract with an adapter test, owned by the subsystem that touches it, listed in the capability map. Cost: low, because the ledger's "what breaks on a bump" already holds the content.

**10. The scope-change flow is consistent but heavily manual.**
- Mission to subsystem to work package to unit traces up, and the register records calls. But the register and trace checks stand on `org/tools/records.py`, which does not exist (`org/tools/` is empty). `evaluation/cards/` does not exist either, although `triggers.yaml` says every card there has a row.
- The pre-registration claim for the test cards (R-30, "pre-registered before its data is gathered") needs the cards committed with a timestamped hash before S0/WP6x starts. Add that to the phase-0 gate.

## What is good (do not change)
- Contract plus provider-shipped fake, with fakes tested against their own contract tests (`PROTOCOL.md` §7).
- Acceptance item by item against scope, with fresh reviewers, and an audit of every self-approval.
- Provisional locks that expire at release.
- Trace in front matter only, with no second copy.

## Suggested order (cheapest first)
1. Finding 5(a) and (b): small edits.
2. Findings 1 and 2: schema and matrix.
3. Finding 3: exit criteria.
4. Finding 6: requirement split, before M1 scopes.
5. Findings 7 and 8: V&V plan and hazard analysis, in phase 1, as inputs to the contracts.
6. Finding 5(d): re-sequence the optimisation claim before M2.

Files cited:
- org/missions/1/mission.yaml
- org/missions/1/MISSION.md
- org/gates.yaml
- org/schemas/mission.schema.yaml
- org/PROTOCOL.md (§7–§9, §18)
- org/SCOPES.md (§6.2)
- ops/work-packages/S0/plan.yaml
- evaluation/triggers.yaml
