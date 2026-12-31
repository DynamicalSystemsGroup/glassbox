# Software architecture review, round 2: glassbox, mission/1

Reviewer archetype: senior software architect for language tooling and multi-runtime systems. Read-only. Non-binding.

**Stance and limits.** Independent architect, second pass. I read the four front documents, my round-1 review, the ACE's response, the OD-26 diff, and the items named in the brief. I ran nothing. Each finding can be shown wrong by the evidence cited. Line numbers are in the current tree.

## Verdict

Last round's findings were taken up almost in full, as named decisions that WP4 and the trade studies must make. Deferring them there is sound for the paper decisions. It is not sound for the ones that only measurement can settle. Phase 1 as sequenced has two ordering problems that could let contracts harden around unmeasured assumptions. Both are cheap to fix.

## Were last round's findings addressed?

| Round-1 finding | Disposition | Where |
|---|---|---|
| 1 Status and labels in Rust | Decided as a WP4 task: one Lean library owns them, Rust relays | `S0/WP4` purpose, `plan.yaml:107-125` |
| 2 Transport and IR | Named as a WP4 task: supervised worker, streaming and cancellation, one schema | same |
| 3 Build vs adopt | R-37 now allows a supervised child; WP11..n compares it with Rust drivers, and the ledger records the outcome | `mission.yaml:529-539`; `plan.yaml:251-263` |
| 4 Lean sandbox | In R-20 with a planted `initialize` test | `mission.yaml:373-379` |
| 5 B3/B5 over MCP | WP4 task (Confirm pinned to reflection id and hash). R-42 adds B4's planted test | `mission.yaml:581-586` |
| 6 Module manifest | WP4 task, plus a negative test in R-24 | `mission.yaml:400-409` |
| 7 Skeleton width | D-13 and WP7 widened; contracts 0.x | `mission.yaml:219-228` |
| 8 Persistence | Decisions assigned to WP4; image carriage to WP10 | `plan.yaml:207-217` |
| 9 Performance | A benchmark added to WP7 | `plan.yaml:176-190` |
| 10 Build-unit column | WP4 | `plan.yaml:107-125` |

Two of my items were left out. First, tool-surface size and how each client renders structured MCP content (round-1 items 5 and 11). WP4 names a "client matrix" contract, but nothing schedules the per-client rendering test. Second, the local Loogle memory problem (about 13 GiB against R-14's 8 GB) is not visibly carried into WP11..n or WP7's benchmark.

## Findings, ranked

### 1. Decisions that need measurement are scheduled as paper decisions (High)

- **Evidence.**
  - WP4 (est 13) is a single package covering about a dozen architecture decisions, and a capability map. It also covers walkthroughs for U1–U4, the R-40 paper fits, an N² matrix and a contract per external interface (`plan.yaml:107-125`).
  - WP7, the skeleton and benchmark, depends on WP4 (`plan.yaml:184-186`).
  - The IR, the transport and the pool keys are therefore chosen before any code touches them.
  - WP11..n also depends on WP4 only, with est 8 for every trade study, including the Rust-vs-child comparison (`plan.yaml:251-263`).
- **Why it matters.** Pool keys per module header (2–4 GB each), Confirm rendering, cancellation latency and Beam alongside the REPL under 8 GB are empirical. If WP4 fixes them first, WPn+1 (`plan.yaml:297-300`) can only discover a wrong decision at contract-writing time. That is the rework this phase exists to prevent.
- **Recommendation.**
  - Split WP4 into WP4a (decomposition, capability map, paper walkthroughs, the decisions that are purely logical: the Lean-owned status enum, YAML for `links/`, the manifest schema) and WP4b (IR, transport, pool keys, cache and lease).
  - Make WP4b explicitly provisional until WP7 reports.
  - Start a half-skeleton, the transport and the REPL pool only, as soon as WP4a lands.
  - Add a stated feedback rule: a WP7 finding that contradicts a WP4b decision reopens it, with no change-control cost before M1.
- **Cost.** Replanning only, about half a day. It may lengthen the critical path by a few days, because WP7 and WP4b then overlap.

### 2. Reflection at scale is still unretired, and its end-to-end test is late (High)

- **Evidence.**
  - Round 1 listed this as the largest custom item. Spike 2 covered only +, −, ×, ^, ÷ over ℕ and ℤ.
  - The widened skeleton adds a "Mathlib real-number claim" (`mission.yaml:222`). It does not say that the claim passes through reflection.
  - ACE item M6 (`round-4-response.md`) puts the first thin optimisation claim end to end in phase 3's exit. R-24 first exercises a second module in phase 2.
- **Why it matters.** The IR is the contract everything hangs on. It is being versioned against a fragment that cannot express ℝ, sums, matrices or derivatives. B3, the project's central assurance, is therefore tested at the point where change is most expensive.
- **Recommendation.** State in D-13 and WP7 that the real-number slice runs through reflection, with at least one real-valued expression involving a sum or derivative. Add a reflection-scale spike to WP11..n, in order to size the IR. Pull M6's thin optimisation claim forward to the phase 2 skeleton.
- **Cost.** About 1 to 1.5 weeks of the engineer's time, or its agent equivalent. It is the best-spent time in phase 1.

### 3. The Rust-vs-child comparison is a desk study (Medium–High)

- **Evidence.** WP11..n says "comparing" (`plan.yaml:251-263`). R-37's wording "may also revisit" (`mission.yaml:536`) makes it optional. Item 1 remains the largest custom component, and it is the one the decision rule discourages.
- **Recommendation.** Require a half-day wrapping spike: lean-beam-mcp or lean-lsp-mcp behind a trivial adapter, measured for latency, restart time and version lag on the pinned toolchain. Make the revisit mandatory, not "may".
- **Cost.** Half a day to a day.

### 4. The "Rust relays, never classifies" rule has no test yet (Medium)

- **Evidence.** WP4 states the rule. Neither WP19 nor R-42 plants a case in which Rust could change a verdict (`sorry`, `implemented_by`, `partial def`) (`plan.yaml:277-290`).
- **Recommendation.** Add a contract test, with a fake Lean emitter producing a verdict the Rust layer must pass through unchanged, and a check that no Rust crate parses status text. Also settle whether `verify` (R-18) may include Python.
- **Cost.** One to two days, inside WPn+1.

### 5. Contracts at 0.x with a breaking-change rule are good, but one gap remains (Medium)

- **Evidence.** §9 says a breaking change bumps the version, both sides' tests change in one work package, and CI checks every consumer (`PROTOCOL.md:308-312`). WP10 runs fakes against contract tests only "once fakes exist".
- **Gap.** The allocated baseline is frozen at M1 and the product baseline at M3. Phase 2's heaviest rework would fall on subsystems with many PMs, whose active PM count is capped. A 0.x rule does not say who pays for a breaking change.
- **Recommendation.** Give breaking contract changes a cost in the record: S10 sizes them, and the register carries a count. A rising count is a signal to the chief engineer that M1 decisions were premature.
- **Cost.** Small.

### 6. Missing schedules: tool surface and client rendering (Medium)

- **Evidence.** Round 1 item 5 and item 11 (20 MCP tools; per-client rendering). In OD-26's WP4 text I find the client matrix named only as an interface needing a contract.
- **Recommendation.** One afternoon per client, inside WP7 or TC-4's mock-server run. Record the findings in the contract. Add Loogle's memory to the benchmark so that the local-index choice for 8 GB machines is decided, not assumed.
- **Cost.** Two to three days in total.

## What is now sound

- Round 1's high-severity items each have a named owner, a place in the plan and, for the sandbox and B4, a planted test.
- The baselines and the 0.x rule (§9) answer the "freeze at M1" objection correctly. The ACE was right to refuse "freeze nothing".
- R-22's carve-out for contract tests and fakes lets contract work proceed without a service-code exception.
- The image-carriage decision is correctly placed in WP10, and R-13 stays testable either way.
- The critical path is marked, and the contracts (WPn+1) depend on both the trade studies and the skeleton. That ordering is right.
- The honesty of R-37 (parity, adopt first, own code only if the tool proves immature) is good practice.

## Is phase 1 set up to settle the risks before contracts harden?

Partly. The decisions are in the right place, and the contracts do wait on the skeleton and the studies. But the skeleton waits on WP4, which makes the decisions that the skeleton should inform. Findings 1 to 3 are one fix: put measurement in front of the contract-shaping choices, and put reflection into the skeleton. Together they cost about two weeks of effort and avoid the failure round 1 warned of, contracts exercised for the first time in the most expensive phase.
