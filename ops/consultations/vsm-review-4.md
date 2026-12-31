**Record.** The fourth VSM review (outside consultant, non-binding, `org/PROTOCOL.md` §18), 2026-12-30. I read the files you listed and checked them against my round-3 report. I did not run `records.py`, which still does not exist.

# VSM pass 4: the event-driven ACE and its chief of staff

**Verdict.** Structurally the system is more viable than at round 3. The factoring into data, the gate PM's chief-of-staff role and the standing scout all answer my earlier findings. The single point of failure has not gone away. It has moved from the ACE's session to the gate PM's session, and two silent-failure modes have appeared that nothing detects.

## 1. What improved and what regressed since round 3

**Improved**
- **S3 and S5 are separated better.** The ACE keeps no recurring work (`org/ORG.md` "The ACE runs on events"). That ends the S5-doing-S3 drift I flagged. The step-back pack, the weekly report draft and the limit proposals now come from others (`PROTOCOL.md` §10).
- **My round-3 risk 2 is adopted.** The gate PM now closes non-trust alarms (`signals.yaml`, `closers`). Only `trust-breach` and `spend` go to the ACE now.
- **Structured data in place of prose.** Rules, gates, lifecycle and signals are now YAML that `records.py check` can verify (`gates.yaml` header, `signals.yaml` header). That moves S3* from reading to checking.
- **The OD-24 phase-0 gate exists.** `gates.yaml` `named_gates.phase-0-accepted` says "phase 1 never starts with the register or audit sampling done by hand". That was my round-3 risk 1.
- **S4 has a standing role.** The scout has a beat file and runs daily (`scout.md`, `limits.yaml` `cadence.watch`). That is faster than the weekly watch I criticised.
- **The chief engineer's channel is better.** His inbox is a file, and gates are "listed by age at the top of each report" (`state.md`, last bullet). That was my round-3 risk 3.

**Regressed or new**
- Findings 1 to 6 below.
- The reading load grew: `PROTOCOL.md` is now about 9,000 words, plus eight `org/*` files. The YAML cuts ambiguity, but each PM's fixed reading cost is still unaddressed.

## 2. Findings, ranked

### 1. The gate PM is now the single S3, S3* and algedonic chokepoint, and the audit of it is weak
Falsifiable: show an independent path by which a gate PM failure reaches anyone.

The gate PM is one session that:
- triages everything addressed to the ACE;
- is the only writer of the ACE's inbox (`PROTOCOL.md` §10);
- exercises every office gate (`gates.yaml`, `exercised_by: S0-gate`);
- closes most alarms;
- dispatches the register auditors for S1 to S10 self-approvals (`pm.md`, line 15 to 16);
- writes the delivery records.

The audit that watches it is thin in two ways.
- The auditors sample the gate PM's triage by looking at what is in the inbox (`ORG.md`, Audit by agents). Items never entered are invisible. Alarms are the exception: `alarms.jsonl` is raised by any agent and is independent of the inbox, so the cross-check is possible. But the text never requires the auditors to compare `alarms.jsonl` against the inbox, and every other event class (PM escalations, audit exceptions, intent-gap candidates) is written only by the gate PM.
- The gate PM dispatches the auditors for the PMs' self-approvals. The scheduled task starts the register audit, but the dispatch line in `pm.md` makes the audited party the dispatcher.

Recommendation, in two parts.
- Have a scheduled task (haiku) cross-check mechanically: every alarm record and every PM escalation in the worklog must appear in the inbox within the gate-latency target, with exceptions going to the auditors' report. Cost: one `records.py` check, which should be added to S0/WP2.
- Move auditor dispatch for S1 to S10 into the scheduled task and out of `pm.md`. Cost: one line.

### 2. Silence is indistinguishable from health, and the escalation timer depends on the party that is stuck
Falsifiable: kill the gate PM session and trace what happens.

- The ACE only acts on events. If the gate PM is hung, no events arrive, so the ACE's quiet looks like a healthy system. No heartbeat or dead-man's check appears anywhere (I grepped for wake, heartbeat, watchdog and found nothing relevant).
- The `restarts` and `guard-refusal` alarms have `closers: [S0-gate, ACE]` and triage `office` (`signals.yaml`). The rule "goes to the ACE after `alarm_open_hours`" has no named mechanism. The only agent positioned to apply it is the gate PM.
- Nothing states what starts the ACE session on an event. A queue item "waits for the ACE's next look" (`ORG.md`, line 53). Nothing bounds how long, and `office_inbound_queue: 10` bounds the office's inbound queue, not the ACE's.

Beer's point is that the algedonic channel must bypass the filter. After DIR-33 it passes through the filter, and the filter is a single LLM session.

Recommendation, in two parts.
- A mechanical watchdog, a scheduled task that does not use a model: if any inbox item is older than N hours, any alarm is older than `alarm_open_hours`, or the gate PM has written nothing for M hours, write straight to `chief-engineer.yaml` and notify him. This is the one place the "only the ACE writes his inbox" rule needs an exception, written into `records.yaml`. Cost: one task and one limits entry.
- Add a maximum queue age for the ACE's pile (a `queue_max_hours` in `limits.yaml`).

### 3. The spend alarm has no sensor
Falsifiable: find where paid extra usage is observed.

- DIR-35 rests on detecting "paid extra usage beyond the plan's allocation", but `decisions.yaml` itself says "S0/WP1 checks whether extra usage can be detected" (line 894).
- If it cannot be detected, the one spend control is inert, and its only fallback is the chief engineer noticing a bill.
- The `session_hours_per_window_guide` and token guides are guidance only, by his direction.

His choice of a soft limit is sound. The loop cannot be called closed until a measurement exists. Recommendation: make "extra usage observable, or a named proxy" an item in `phase-0-accepted` (`gates.yaml`). If it cannot be observed, record that in `state.md` so the chief engineer knows the alarm is not live. Cost: one line.

### 4. S4 is better, but still one beat, and its link to S3 runs through one overloaded PM
Falsifiable: count what the delivery PM carries.

- The delivery PM is a single session carrying all of S0's own work packages, the step-back pack, the weekly report draft, the risk register, user evidence (S0/WP5) and the scout's findings (`scout.md`: "a change that matters goes to S0's delivery PM"). This is the round-3 concern again, with more load. S4 plus S3 plus S0's own build work all pass through one session.
- Only the Lean ecosystem beat exists (`ops/scouts/`). User evidence and market evidence, the real outside, have no standing watcher. Nothing is watching the other direction either (competing tools, scientific-user needs).
- The S3-S4 homeostat is the step-back question list, answered by the ACE in its own session (`PROTOCOL.md` §10). This is acceptable. The conflict between "build now" and "the outside changed" is resolved at the ACE, with a pack assembled by the party with the heaviest delivery interest.

Recommendations, in two parts.
- Give the second standing scout beat to user and market evidence, with the same beat-file mechanism. Cost: one scout role instance and one beat file.
- Have the scout send its summary straight into the ACE's inbox through the gate PM, rather than only through the delivery PM. This removes S3's chance to defer S4's message. Cost: one rule edit.

### 5. The S5 loop is closed by the audited party
Falsifiable: find a rule change that has an independent check.

- `gates.yaml` `rules-and-library` is held and run by the ACE. The only control is that rule changes are listed in the weekly report and "always in his sample" (OD-20). The chief engineer's sample is human-clock and limited by his attention.
- The first-pass delegation in `gates.yaml` (T2, S0) says the reviewers' verdict "stands as the ACE's unless it dissents within `latency_target_hours`". That is acceptance by silence. It is safe with a one-hour window only if the ACE is always reachable, and finding 2 says it may not be.

Recommendation: let the scheduled audit also review any rule change touching `org/*.yaml` against its schema and diff, so the policy-checking is mechanical. Cost: one check in S0/WP2. Make silence count as assent only after a logged wake-up of the ACE.

### 6. Variety at the chief engineer and the ACE
This is a lesser finding.
- The chief engineer's attention is protected well: a short inbox, gates by age, the weekly report.
- The ACE's variety is attenuated by the gate PM's bounded stance (`pm.md`, line 10 to 12: "does not reopen settled calls"). That fits S3 but not S5 triage. A gate PM that cannot reopen settled calls is badly placed to notice that a settled call has become wrong. The weekly step-back is the only counter. Mitigation exists in the auditors' sampling, but only for held-back items, not for stale decisions.

Recommendation: add "has any settled call been contradicted by new evidence" to the auditors' sample frame, with the scout's outputs as the evidence. Cost: one line.

### 7. Recursion, a carry-over
Recursion 1's S4 and S3* are still described only for the office. PMs of S1 to S10 have the self-approval audit but no outside watch other than "read learnings" (`pm.md`). With one beat, this is acceptable for phase 1. Revisit it when the second beat exists.

## 3. Does the event-driven design create a bottleneck or a blind spot?

- **Bottleneck.** The ACE itself is no longer one, because the recurring work moved. The gate PM and the delivery PM have taken its place, and both are single sessions on a shared `pm_sessions: 6` (`limits.yaml`). Since S0 uses two, only four subsystem PMs run at once. The throughput target of the system is therefore limited by the office, not by S1 to S10. The limits history records no decision on this.
- **Blind spot.** Finding 2. The design assumes no news is good news.

## 4. Top three, with cost

1. **Mechanical watchdog plus an inbox-completeness check** (findings 1 and 2). Cost: two small `records.py` tasks and one limits entry. This is the cheapest and most important fix, and it belongs in S0/WP2 before phase 1.
2. **A sensor for extra usage as a phase-0 acceptance item** (finding 3). Cost: one line, and possibly a manual proxy.
3. **Separate the audit dispatch from the audited gate PM, and widen S4** (findings 1, 4 and 5). Cost: one rule edit and one more scout beat.

**Overall.** The structure is viable, and better than at round 3 on S3/S5 separation, S3* and the chief engineer's channel. It is still unproven in operation. The residual risk is the lack of independent observation of the office's own health, and it stays open until the machinery exists.

Files: `org/ORG.md`, `org/PROTOCOL.md`, `org/signals.yaml`, `org/gates.yaml`, `ops/limits.yaml`, `.claude/agents/pm.md`, `.claude/agents/scout.md`.
