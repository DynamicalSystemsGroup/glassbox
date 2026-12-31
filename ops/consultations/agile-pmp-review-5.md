# Programme review, round 5 (senior programme manager: PMBOK 7, Kanban flow, critical path, forecasting)

Reviewer archetype: senior programme manager, PMP and agile. Read-only. Non-binding.

Scope: the plan after OD-26 and DIR-36. I read `plan.yaml`, `gates.yaml`, `limits.yaml`, `risks.yaml`, the OD-26 and DIR-36 diff, and PROTOCOL §10 and §14 by targeted reads. I did not re-read `mission.yaml` or MISSION.md in full.

**Verdict.** The plan is ready for the mission to merge. The round-4 blocker is fixed. Phase 0 can run as written, but its estimates are optimistic. Phase 1 is serial and large, and it needs a calendar model that the human-time rules do not yet give it. Most findings below are first-step-back items. Only finding 1 is worth a one-line fix before the merge.

## Round-4 findings: status

| Round-4 finding | Status | Evidence |
|---|---|---|
| 1. Phase-0 gate unmeetable | Fixed, with a leftover (finding 1 below) | `org/gates.yaml:140` names the phase-0 parts by work package. |
| 2. No estimates or critical path | Done, with weak numbers (finding 2) | `est:` and `critical:` are on the path work packages. WP1 and WP2 are split. |
| 3. WP2 waits on the probes | Fixed | `plan.yaml:44-45`: WP2a depends on WP1a only. |
| 4. No limit on work behind a human gate | Fixed in rule form | PROTOCOL.md line 411: no work starts beyond a blocking gate. |
| 5. No hours budget or availability risk | Fixed, and better after DIR-36 | RK-14 (`ops/risks.yaml:136`); `limits.yaml:51-55`; hours estimate on each ask (PROTOCOL.md line 363). |
| 6. Gate latency unmeasured | Partly open | I find no entry for logging the first ten gate waits by hand. Low cost, but it is not in the plan. |
| 7. First forecasts indicative | Fixed | `plan.yaml` WP8. |
| 8. RK-11 not linked to the spend alarm | Fixed | `risks.yaml:110`. |

## Findings, ranked

**1. The phase-0 gate has a duplicated, partly inconsistent condition (low, fix before the merge).**
- `gates.yaml:140` lists WP1a, WP1b, WP2a, WP2b and WP15 as one condition.
- Lines 141-142 repeat WP2a, WP2b and WP15 as separate conditions.
- The note at line 148 calls WP3 "phase 0's too", but `plan.yaml:101` puts WP3 in phase 1, "due by M1".
- WP17 is phase 0 and is 13 points with no `critical` mark. The gate says it "lands at this boundary" but does not require it.
- The check that WP17 lands is therefore a prose note, not a gate condition. WP17 is the first test of the phase-boundary rule change.
- Recommendation: delete lines 141-142 and correct the WP3 phrase. Say "WP17 lands by the phase-1 start, or is deferred by a logged ACE call". Cost: about 5 lines.

**2. WP2a is probably more than 13 points, and the unit of estimate is not tied to time (medium).**
- `plan.yaml:33-48` puts all of the following in WP2a at 13 points:
  - `check` and `append`;
  - the schemas;
  - a worklog replay against the lifecycle;
  - signal-driven alarm closers;
  - the three OD-26 checks (run-before-card, inbox completeness, rule-diff);
  - its own test suite and a planted-defect corpus.
- The three OD-26 checks were added in the last round on top of an item that was already the largest in phase 0. The estimate was not revisited.
- It is the head of the phase-0 critical path, with WP1a before it. The path is 5 + 13 + max(8, 8), about 26 points, as WP2b and WP15 run in parallel.
- Nothing states what a point is worth in agent-clock hours, so "26 points" cannot become a calendar date. `unit_target_hours: 2` and units of at most 8 points imply about 0.25 hours per point, but this is not stated anywhere.
- Falsifiable check: if WP2a needs more than 6 units, or does not land inside two reporting windows, the estimate was low.
- Recommendation: split the three OD-26 checks into a WP2a-ii off the critical path, or accept that WP2a is the one 21-point package. State the point-to-hours conversion as a guess to be recalibrated at the first step-back. Cost: a plan edit and one line in `limits.yaml`.

**3. Phase 1's critical path is a 55-point serial chain with weak estimates, and the scopes cost the most (medium).**
- The chain is WP4 (13), WP11..n (8), WPn+1 (21) and WPn+2 (13), at `plan.yaml:107-127, 250-298`.
- WP4 carries about 15 distinct architecture decisions (`plan.yaml:109-121`). It looks like a bundle at the cap, not a 13-point item.
- WP11..n is "one trade study per open item" at 8 points. One trade-study time box alone is `trade_study_hours: 8`, so many items cannot cost 8 points.
- WPn+1 is at the 21-point cap. It covers contracts with fakes for ten subsystems, plus the N² matrix. By rule 4 (`limits.yaml:45`) it should be split.
- WP16, WP8, WP9, WP10, WP12 and WP14 have no estimate. WP10 is a gate input for M1.
- Recommendation: split WPn+1 by contract group, so the first contracts can be accepted while others are in progress. Estimate the six unestimated packages. Cost: about an hour of the delivery PM's time.

**4. The human-time model under DIR-36 is right in principle, but the critical path ignores it (medium).**
- Right: availability is stated as cadence, not a rate (`limits.yaml:51-55`). Forecasts "use that estimate" (PROTOCOL.md lines 412-413). RK-14 reads measured cadence. Batched inbox items are meant to be answerable in one sitting.
- Missing 1: no human item appears on any critical-path mark. WP6c (12 interviews, 6 outside his network, recruited by him) feeds M1 through the primary-user recommendation. It has no estimate and is not marked critical.
- Missing 2: M1 is a review (`gates.yaml:153-165`) with eight conditions, and `design-review` is a second gate at the same moment. Each is a long single sitting. The plan does not say how many hours the M1 pack asks of him, or what the ACE does if he does not appear within some window.
- Missing 3: nothing converts "5 hours a week, bursty" into a first guess for phase 0's and phase 1's calendar. Estimating after the fact is honest, but the first window needs a prior. State a prior and mark the first forecast "no cadence data".
- Missing 4: RK-14's trigger is "inbox items ageing past a week", which is too long. `human_task_stale_days: 14` and the weekly report both lag it. For a bursty person, a trigger of "no answer to anything for N days while the agents are blocked" is better.
- Recommendation: give WP6c an estimate in his hours, and treat the M1 pack as the largest ask, with a stated hours figure. Add a rule for when the clock is blocked on him: the ACE continues only with work that does not need his decision, and records the idle time. Cost: a few lines of YAML, about 3 hours of PM time.

**5. The watchdog has no view of his inbox (medium-low).**
- `limits.yaml:17-18` and `org/signals.yaml:57` cover the ACE's inbox and the gate PM only.
- His own inbox is the stated binding constraint on the whole mission (RK-14, impact high). It has no mechanical staleness reading except the weekly report.
- This is cheap. The watchdog already reads inbox files. Add "oldest item in his inbox, and whether it blocks a phase", reported in the next notification. Cost: one signal entry.

**6. The risk register is complete for scheduling but thin on the new machinery (low).**
- All 14 risks are `open`, and I find no review date on any of them. RK-14's trigger is the only one tied to DIR-36.
- The watchdog, records tool and the 11-check `records.py` rule set are new and have no risk: a mechanical check that is wrong produces false alarms for a person whose attention is the scarce resource.
- Recommendation: add a risk for false-alarm load on the chief engineer, with a trigger such as "more than N watchdog notifications per week", and a review date on RK-9, RK-11 and RK-14. Cost: one entry and a field.

**7. Things that look overbuilt, to watch rather than cut (low).**
- Phase 0 is now WP1a, WP1b, WP2a, WP2b, WP15 and WP17 (about 52 points) before any product work. WP17 factors rules that already work, and could move to the phase-1 start without risk to the gate.
- WP18 and WP19 (requirements as data, a V&V plan and an STPA hazard analysis) add two critical work packages before M1. They suit a safety-aware product, but they push the first user-visible evidence later. They are right if the primary-user recommendation will not wait.
- Recommendation: decide at the phase-0 gate whether WP17 moves out. No change now.

## What is now sound

- The phase-0 gate is closed against concrete work packages. No contradiction remains between D-1, D-2 and the phase tags.
- WP1 and WP2 are split along the dependency that mattered. WP2a does not wait for open-ended probes.
- Spend is guidance with a recurring-extra-cost alarm (DIR-35), and RK-11 points to it. There is no cap that lacks a measurement.
- The chief engineer's time is treated as a measured, bursty resource, with a risk, an hours estimate on each ask and batching. That is the correct response to DIR-36.
- No work starts beyond a gate that blocks a phase. That is a real WIP rule on the human-gated queue.
- The change-control rule is stable: rule changes land at phase boundaries, as data.

## Ready for the mission to merge?

Yes. The mission is a plan, and its defects are in estimates, not in structure. Do these before or just after the merge:
1. Before the merge: finding 1, about 5 lines.
2. In the first hour of day one: the point-to-hours conversion and the estimate gaps (findings 2 and 3), and a hours figure on the M1 ask (finding 4).
3. At the first step-back: findings 5 and 6, and recalibrate on the measured cadence and throughput.

Falsifiable checks for the first two windows:
1. WP1a lands in one window and WP2a in two. If not, finding 2 is confirmed.
2. The ACE can state the point-to-hours rate, and the first forecast carries a "no cadence data" label.
3. The first ten gate waits are logged and their median is under 1 hour.
