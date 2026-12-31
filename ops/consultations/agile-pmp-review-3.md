> **Record.** A fresh agile and programme-management consultant's third-round review, after the layout change
> (commit ee67d3a). Saved verbatim; non-binding (`org/PROTOCOL.md` §18). Written 2026-12-30.

# Round 3 review: agile and PMP view (read-only desk review, commit ee67d3a)

## 1. Effect of the rearrangement

Overall it is **better** for traceability, reporting and gates. It is **neutral** for scope control and risk. It is **unchanged on integration** (the same weak point as round 2), and **worse in one respect**: the plan is now heavier than the tooling that must carry it.

- **Flow: better.**
  - Round 2 R1 (tier 1 run under the merge lock) is fixed. `org/PROTOCOL.md` §12 (about lines 468-476) runs tier 1 outside the lock.
  - Under the lock it does only a re-merge, affected tests and a push.
  - Record appends are batched hourly, and ids carry the writer, so no lock is needed for them.
  - Revert-first is in the protocol (line 462).
- **Gates: better.**
  - Round 2 R2 is fixed. The office has a delivery PM (OD-20) who self-approves T1 and T9 under full audit (§4, about line 148).
  - Past `office_inbound_queue`, PMs now stop submitting (§4, line 153).
  - The gate target is 1 hour (`ops/limits.yaml`).
- **Integration: neutral.**
  - The walking skeleton (S0/WP7) and S10's running skeleton are described, but nothing is built.
  - `ops/limits.yaml` sets `running_skeleton: every 2 hours`, but "a first cut joins the skeleton within N days" is still not an acceptance condition for S1-S9.
- **Scope control: neutral.**
  - The split into work packages (committed-to) and records (delivered) is clean.
  - `org/tools/` is empty, and `ops/records/` is empty.
  - The "untraced requirement" refusal and the trace therefore exist only as prose until S0/WP2 and WP8 land.
- **Traceability: better.** Delivery records cite commits and work packages, and the register is kept by pointer.
- **Risk: neutral.** `ops/risks.yaml` now holds the rate-limit risk (about line 105, round 2 R4). RK-7 to RK-13 are listed.
- **Bootstrap clause: good.** PROTOCOL §1 (lines 22-28) states the by-hand fallbacks and requires `note: manual` in the worklog. A `jsonschema` check is pinned.

## 2. Round-2 findings

**Resolved**
- R1 (merge lock).
- R2 (office as sole gate), including queue overflow behaviour.
- R3 (M1 as one batch): M1 now arrives in tranches (§4, lines 303-305).
- R9 (alarm noise): partly, see below.
- R10 (revert-first).
- R7: `step_back_units` raised to 50.

**Remain**
- **R4: `pm_sessions: 6` against 11 PMs.**
  - Evidence: `ops/limits.yaml`. I found no sequencing rule beyond "critical path first".
  - The VSM review also flagged that a queued PM stalls its consumers.
  - Cheapest fix: S0/WPn+2 must output a start order, or merged subsystems, so the number of active PMs is at most `pm_sessions`.
- **R6: S0/WP2 is still oversized.**
  - It bundles CI on two architectures, the pins, and the records tool's check, append, set, board and merge-lock.
  - Phase-0 acceptance depends on it, and so does everything else (WP8, WP9, WP10, WP14).
  - Cheapest fix: split it into WP2a (CI and pins) and WP2b (records core).
- **R7: token measurement.** It is still only proposed in S0/WP1. `tokens_per_window_max: null` means the token constraint is unmeasured until then.
- **R8: lateral mechanisms.** They are retained but now carry review points. This is acceptable.
- **R11: layered verification.** Not visibly trimmed.

**New**
1. **N1: stale human-scale sizing next to the DIR-15 rescaling.**
   - Evidence: PROTOCOL.md line 486 says a unit lands "within a day or two", while spikes are 4 hours and trade studies 8.
   - The unit sizing has not been rescaled.
   - Falsifiable: if the median unit lead time is over 4 hours in the first window, this is confirmed.
   - Fix: state a unit duration target on the agent clock.
2. **N2: the two clocks create a mismatch at the human gates.**
   - The agent window is daily, but the chief engineer's report is weekly (`limits.yaml`). That is about 7 agent windows between his looks.
   - Gate:mission-merge, M1, and the human tasks WP6c and WP13 all sit on the human clock.
   - Work in flight may therefore pile up unreviewed.
   - Fix: cap the number of units in flight behind an unanswered human gate, using the existing `work_packages_in_flight_per_subsystem`.
3. **N3: the alarm thresholds do not suit Lean builds.**
   - The 15-minute red-`dev` and guard-block alarms are tighter than a Lean plus Rust plus Python tier-1 run, and `clean_rebuild` runs every 6 hours.
   - Fix: base the alarm on unrevertable time, not on build time.
4. **N4: S0 plan dependencies.**
   - WP14 (release engineering) depends on WP10 (image).
   - WP7 (walking skeleton) depends on WP4 (the capability map and decomposition), which is gated on phase-0 acceptance.
   - WP6a, WP6b, WP6c and WP12 are phase-1 user-evidence work that does not need WP4, so they are not on the critical path.
   - The critical path is WP1, WP2, phase-0 gate, WP4, WP7, WP11..n, WPn+1, WPn+2, M1.
   - Fix: tag the critical path in `plan.yaml`.
5. **N5: S0's two PMs and one ACE hold phases 0, 1 and 5.** That is about 14 work packages. The ACE is still a single context, and the ACE-as-gate risk from round 2 survives on the T2, T3 and T10 work.

## 3. Readiness and top three risks

The organisation is **not yet ready** for autonomous running, because the tools it relies on do not exist. It is ready for the mission merge, with phase 0 run by hand under the bootstrap clause.

1. **The records tool is the single point of failure (R6).**
   - Evidence: `org/tools/` is empty, yet CI and every agent depend on it.
   - Cheapest fix: split WP2 and make `check` and `append` the only hard dependency for phase-0 acceptance.
2. **Concurrency is not sequenced (R4).**
   - Eleven PMs, six sessions, four Lean slots, and rate limits.
   - Cheapest fix: a PM start-order rule and a measured first window before any limit is raised.
3. **Token cost and agent reachability are unmeasured (R7).**
   - Without them the spend alarm is inactive (`tokens_per_window_max: null`) while agents run around the clock.
   - Cheapest fix: make "tokens readable, or a fallback logged" an acceptance gate of S0/WP1, and put a hard daily spend cap in `limits.yaml` until the measurement exists.

**Falsifiable checks for the first two windows**
- Median gate wait is under 1 hour.
- The `dev` alarm count is under 1 per window.
- S0/WP2 is accepted in one window.

If these hold, my concerns on flow and gates are retired.
