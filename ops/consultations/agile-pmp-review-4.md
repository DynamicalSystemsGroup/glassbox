# Programme review, round 4 (senior programme manager: PMBOK 7, Kanban flow, Scrum, SAFe)

Scope: deliverability of the first hours and phase 0, the plan, flow, forecasting, gates, change control, risk, reporting and the chief engineer's load. I read the files named in the brief. I did not read the 56 KB PROTOCOL.md or the 31 KB mission.yaml in full. I used targeted reads of PROTOCOL.md §1, §4, §10, §12 and §13, and searches of mission.yaml.

**Verdict.** The mission can be merged. The first hours can start: day-one steps 1 to 3 in `ops/state.md` are sequenced and bootstrapped by hand. Phase 0 can finish only after one contradiction is fixed. That contradiction is finding 1.

## Findings, ranked

**1. The phase-0 gate cannot be met as written (high).**
- `org/gates.yaml` `named_gates.phase-0-accepted` requires "D-1 and D-2 accepted".
- `org/missions/1/mission.yaml` D-1 includes "the records tool (`org/tools/records.py`, S0/WP2, WP8, WP9)". WP8 and WP9 are phase 1 in `ops/work-packages/S0/plan.yaml`.
- D-1 also includes the agent library "tried on phase 0's own work packages". That is S0/WP3, which the gate does not list.
- D-2 includes "the image definition, built reproducibly and pinned by its local digest". That is S0/WP10, phase 1.
- Read literally, phase 1 can never start. Read loosely, "D-1 and D-2" is dead text, and the real gate is the other bullets.
- The same ambiguity covers S0/WP17 (phase 0, "lands at the phase-0 boundary") and WP3 (phase 0). The gate does not list either.
- Check: compare the gate's `all_of` with the `phase: 0` entries in plan.yaml, which are WP1, WP2, WP15, WP17 and WP3.
- Fix: replace "D-1 and D-2 accepted" with "the phase-0 slices of D-1 and D-2", listing WP1, WP2, WP3, WP15 and WP17 explicitly. Alternatively, move WP3 and WP17 to phase 1, and say which of WP8 to WP10 are the remaining parts of D-1 and D-2. Cost: about 10 lines of YAML, before the merge.

**2. The critical path and the estimates are not in the plan (high).**
- `ops/work-packages/S0/plan.yaml` has no points, no critical-path tag and no duration for any work package.
- The path is: WP1, then WP2, then WP15 and the gate, then WP4, WP7, WP11..n, WPn+1, WPn+2, M1. It is serial, and every step runs through S0's two PMs and the ACE.
- WP2 is a large T8 work package. It covers check, append, merge-lock, sample, schemas, a worklog replay against lifecycle.yaml, signals-driven alarm closers, and cross-checks of three YAML files.
- `limits.yaml` caps a work package at 21 points (`scope_caps.work_package_max_points`). Nothing shows WP2 fits under that cap.
- WP1 bundles eight unrelated checks: creating `dev`, folders, scheduled tasks, session reachability, token readability, extra-usage detection, and front-door review. Its acceptance depends on probes whose outcome is unknown. Round 3 asked for the same split of WP2 (R6); WP15 was split out, but WP2 itself was not.
- The 14-plus work packages sit behind the ACE as the single gate holder. Round 3's N5 is unchanged.
- Check: grep `plan.yaml` for `est` or `points`; none is found.
- Fix: add `est` points and `critical: true` to the path work packages. Split WP2 into 2a (check and append, which are what the gate needs) and 2b (merge-lock and sample), and split WP1 into WP1a (`dev`, folders, scheduled tasks) and WP1b (the probes). Cost: about an hour of the delivery PM's time.

**3. Day-one dependency on the first probe (medium).**
- WP2 and WP15 depend on WP1 and the gate's "the scheduled tasks run". The scheduled tasks are built in WP1, but the file that defines them, `org/cadences.yaml`, is built in WP17 (after WP2).
- Until then the cadences are manual (§1 bootstrap), and the gate PM runs them by hand. That is acceptable.
- The risk is that WP1's open-ended probes (can sessions reach each other, are tokens readable) hold up WP2.
- Fix: make WP2 depend on WP1a only, not on the probes. Cost: one line.

**4. Flow and WIP limits are set but untuned, and nothing limits work behind a human gate (medium).**
- Round 3's N2 (cap units behind an unanswered human gate) is not adopted.
- `limits.yaml` has `work_packages_in_flight_per_subsystem: 2` and `office_inbound_queue: 10`.
- It has no WIP limit on work waiting at the chief engineer's gates: M1, M2, `design-review`, the checkpoint, and human tasks WP6c and WP13.
- The agent clock is daily and the chief engineer's report is weekly, so there are about 7 windows between his looks.
- Phase 1 ends at M1, which is his gate. The rule is "work continues around gates" (OD-19, DIR-34). At M1 there is nothing to continue with except the next phase, which M1 gates.
- Fix: add "if his inbox holds an item older than N days that blocks a phase, the ACE does not start work beyond the gate, and says so in his report". Cost: one rule line.

**5. Governance load on the chief engineer is unquantified (medium).**
- His commitments are the mission merge, `design-review`, M1, M2, M3, releases, checkpoints before each sleep, the weekly report with an audit sample, the consultant rounds, and human-clock tasks.
- The human tasks are 12 Mom Test interviews (at least 6 outside his network), WP13's 5 testers recruited by him, and his own team's module tests.
- Nowhere is his weekly hour budget stated. That is a PMBOK "resource" gap on the one non-agent resource, and it is the binding constraint on the clock (OD-13).
- `ops/risks.yaml` has no risk for his availability or for human-task recruitment slippage. RK-1 depends on TC-1's 12 interviews.
- The weekly report is long (PROTOCOL §10: more than 15 listed items).
- Fix: add one risk (RK-14, owner ACE: his weekly hours under the need). Put an hours estimate in each ask (the `ask` event already exists). Put a one-page summary at the head of the report, with the full pack linked. Cost: one risk entry and a report template.

**6. Gate latency is better designed, but unmeasured and untested (low to medium).**
- The target is 1 hour (`limits.yaml`, `gates.latency_target_hours`). It was 8 hours in the second round and is 1 hour now.
- Round 3's check stands: the median gate wait should be under 1 hour.
- Improved: the gate PM is Opus at medium effort, first-pass verdicts stand for T2 (OD-20), `first_pass` is defined, and S0's approvals are audited by a scheduled task.
- The risk is the 1-hour target on a serial ACE and gate PM, for T3, T10 and trust-touching gates. Meeting it depends on reviewer sessions fitting under `pm_sessions: 6`.
- The gate wait is measured from the worklog by `records.py`, which does not exist until WP2 is accepted. Phase 0's own latency is therefore measured by hand. That is fine, but it should be said.
- Fix: log the first 10 gate waits by hand in phase 0 and set the target from them. Cost: negligible.

**7. Forecasting: sound design, empty inputs (low).**
- The Monte Carlo over throughput and cycle time (PROTOCOL §10) is the right design. It needs history that does not exist yet.
- `forecast` is built in WP8 (phase 1), and the first usable forecast needs about 20 units to land.
- The first forecast is therefore not available until some way into phase 1. M1's forecast range for the whole mission will rest on very few samples.
- `spend.tokens_per_window_guide: null` is fine under DIR-35. It is set from the first window.
- Fix: label the first two forecasts "indicative, fewer than N samples" in his report. Cost: one line.

**8. Change control and risk register (low).**
- Improved: `rules-and-library` is a logged ACE call at phase boundaries, and the rules are factored into YAML (OD-25), so a change is a diff against one file.
- Open: WP17 changes the rules at the phase-0 boundary, so it is the first test of that rule, and it falls outside the gate (finding 1).
- The register has 13 risks. All are `open`, and RK-9 (gate queue) and RK-11 (usage limits) have triggers, but no entry says when or how DIR-35's spend alarm feeds RK-11.
- Fix: link RK-11 to `spend.extra_usage_windows`. Cost: one line.

## What improved since round 3
- Token measurement is no longer a spend gate: DIR-35 replaces the hard cap with guidance and a recurring-extra-cost alarm. That removes my round-3 R7 concern, because there is no cap to lack. Detecting extra usage remains an open probe in WP1.
- WP15 was split from WP2 (R6 partly addressed).
- A unit duration target exists on the agent clock (`unit_target_hours: 2`; PROTOCOL.md line 493), which closes N1.
- The alarm threshold is counted as unreverted time (N3).
- A PM start order is in WPn+2, which closes the sequencing of R4.
- Alarms, inbox and gates are data (YAML, OD-25), and the ACE no longer runs scheduled entries (DIR-31).

## What regressed or remains
- Round 3's N2 (units behind a human gate) and N5 (the ACE as the single gate) are unchanged.
- The phase-0 gate wording, finding 1, is new. It is a defect introduced when D-1 and D-2 were folded into the gate.
- WP2 was only partly split (finding 2).
- There is no hours budget for the chief engineer (finding 5).

## Falsifiable checks for the first two windows
1. WP1a, WP2a and WP15 are accepted within 2 reporting windows. If not, finding 2 is confirmed.
2. The median gate wait is under 1 hour across the first 10 gates. If not, finding 6 is confirmed.
3. The ACE can state, without reading code, which work packages and deliverables make up `gate:phase-0-accepted`. If not, finding 1 is confirmed.

Priority: fix finding 1 before the merge; do 2 and 3 in the first hour of day one; the rest can wait for the first step-back.
