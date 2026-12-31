# The ACE's response to the fourth consultant round

Five reports, saved verbatim: `vsm-review-4.md`, `agile-pmp-review-4.md`, `market-ux-review-4.md`, and two first
reviews, `software-architecture-review.md` and `systems-engineering-review.md`. Consultants are non-binding
(`org/PROTOCOL.md` §18). The claims below that rest on a fact were checked against the files before proposing
anything (for example: `mission.yaml` names no B4; R-22 counts any kept code; WP8, WP9 and WP10 are phase 1 while
D-1 and D-2 include them). Nothing is adopted until the gate holder decides.

Three reviewers independently found the same defect the ACE raised at walkthrough stop 6: the phase-0 gate requires
D-1 and D-2, which include phase-1 work. That is item M1 below.

## For the chief engineer: changes to mission text (M)

| # | Proposal | From |
|---|---|---|
| M1 | Phase 0 delivers D-1's and D-2's phase-0 parts (front doors reviewed, records tree, records tool core, `dev`, CI, the pins that can exist); the rest (WP3, WP8, WP9, WP10, `Cargo.lock`, `lake-manifest.json`, the image) by M1. The gate lists work packages, not deliverables | PMP 1, SE 5a, ACE |
| M2 | R-22: contract tests and providers' fakes under `docs/design/contracts/` and `tests/contracts/` are not service code | SE 5b |
| M3 | Requirements carry data: `serves` (goals), `allocated_to` (subsystems), `method` (test, inspection, analysis, demonstration), `status` (firm, conditional, stretch, process); deliverables carry `satisfies`. The split of compound requirements into singular ones is done in phase 1, before the M1 scopes (new S0 work package) | SE 1, SE 6 |
| M4 | A requirement for B4 (an unconfirmed claim never advances as meaning what was intended), and a negative test for B8 (a module that adds an axiom is refused) | SE 2 |
| M5 | M1, M2 and M3 get entry and exit criteria as data in `org/gates.yaml` (M1: zero trace orphans, every contract versioned with a passing fake, every open design item settled, skeleton run against each contract, thresholds recorded; M3: a configuration audit of the as-built tree against contracts and ledger) | SE 3, SE 4 |
| M6 | Phase 3's exit includes one thin optimisation claim end to end (reflection, experimentation, Confirm), so the worked example's risk surfaces before M2 | SE 5d |
| M7 | The walking skeleton widened by one slice: a Mathlib real-number claim, one stub module hook, a session commit and fetch, a Confirm, two sessions; contracts versioned 0.x rather than frozen at M1 | Architect 7, SE 4 |
| M8 | The sandbox covers imported Lean too (no network, memory cap, process-group kill), with a planted malicious `initialize` test (R-20) | Architect 4, SE 8 |
| M9 | How the image is carried without publishing: an OCI archive per architecture, or a reproducible build whose digest is checked; R-13 and TC-5 say which | Architect 8, SE 5e |
| M10 | S0/WP11's parity study may also revisit "Rust drives Lean directly" (users.md §8 item 1) by comparing it with a supervised lean-lsp-mcp or lean-beam-mcp child; R-37 pins the lean-lsp-mcp version it measures against | Architect 3, SE 6 |
| M11 | A short "first 90 days after 0.1.0" in the mission: one channel (his outward act), one metric (external first reflected results), one named reader of the issue forms | Market 8 |
| M12 | His weekly hours for the mission, stated as a limit, with a risk (RK-14) if the need exceeds it | PMP 5 |

## Within the ACE's delegation (D)

Proposed for adoption together, on his word, as in earlier rounds.

**The office's own health (VSM 1, 2, 3, 5, 6; PMP 8).**
- A mechanical watchdog, a scheduled task with no model: an ACE inbox item past `queue_max_hours`, an alarm past
  `alarm_open_hours`, or the gate PM silent for `gate_pm_silent_hours` writes straight to his inbox and notifies him
  (the one exception to "only the ACE writes his inbox", stated in `org/records.yaml`).
- An inbox-completeness check: every alarm and every PM escalation appears in the ACE's inbox within the gate target.
- The scheduled task, not the gate PM, dispatches the register auditors for S1 to S10.
- Phase 0's gate adds: paid extra usage is observable, or a named proxy is recorded; if neither, `ops/state.md` says
  the spend alarm is not live. RK-11 points to the spend alarm.
- Rule changes to `org/*.yaml` are checked by the scheduled audit against schema and diff; first-pass assent by
  silence (T2) counts only after a logged wake of the ACE; the auditors' frame adds "a settled call contradicted by
  new evidence".

**Outside watch (VSM 4).** A second standing scout beat, user and market evidence; scouts' summaries enter the ACE's
inbox through the gate PM, not only through the delivery PM.

**Plan and flow (PMP 2, 3, 4, 6, 7).** Estimates and a critical-path mark on S0's work packages; WP1 split into
WP1a (`dev`, folders, scheduled tasks) and WP1b (the probes); WP2 into WP2a (check, append) and WP2b (merge-lock,
sample), with WP2 depending on WP1a only; when an item in his inbox blocks a phase, no work starts past that gate and
his report says so; the first ten gate waits logged by hand; the first forecasts marked indicative.

**Evidence (Market 1–7, 9; SE 7, 10).** The ten card skeletons committed as WP6a's first act, and a records-tool check
that no run predates its card; an "inconclusive" band with a named default on each trigger; TC-5 read as a screen,
with one more round before R-33's hosted path; a "triggers fired" line in his report; TC-1's "real instance" and
TC-7's fail line made sharper; one interview question on the four client domains; a README quickstart that does not
depend on the documentation site, and TC-5's time split by step; WP6a drafts the 0.1.0 cohort for his look at M1; the
seeded set gets a held-out partition sealed outside S5.

**Architecture inputs to phase 1 (Architect 1, 2, 5, 6, 8–11; SE 7–9).** Named as decisions S0/WP4 and the trade
studies must make before the contracts: one Lean library owns status and labels (Rust relays, never classifies); the
reflection IR and the Rust–Python transport; what B3 and B5 can guarantee over plain MCP, with Confirm pinned to a
hash; the module manifest and loading lifecycle; the shared Mathlib cache, session lease and toolchain refusal;
`links/` and `record/` as plain YAML; a realistic performance benchmark; a build-unit column in the capability map;
WebAssembly deferred; an N² contract-pair matrix and a contract per external interface; a V&V plan and a hazard
analysis (STPA) in phase 1, new S0 work packages; a baselines page in §9; `records.py` with its own planted-defect
tests.

## Not adopted

- Moving the ACE's gate load off the ACE (PMP, round-3 N5 repeated): the office already exercises every gate but
  S0's own; the ACE holds only S0's, by design (OD-20).
- Freezing nothing at M1 at all: contracts stay under change control after M1 (§9), versioned as M7 proposes.
