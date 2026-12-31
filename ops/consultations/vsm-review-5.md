# VSM review 5: the watchdog, the moved audit dispatch, the second beat and a bursty chief engineer

**Record.** Fifth VSM review (outside consultant, non-binding, `org/PROTOCOL.md` §18), 2026-12-30. I read `vsm-review-4.md`, `round-4-response.md`, the diff `c1b285e..HEAD` and the current `org/` and `ops/` files. `records.py` and the scheduled tasks still do not exist, so everything below is judged on the text.

**Verdict.** All six of my round-4 findings were taken up, and the top two were taken up properly. The structure is viable on paper. What remains is the monitor itself: it is a single point nobody watches, and it is untested. I judge the organisation ready for the mission to merge. The three findings I rank highest are conditions for phase-0 acceptance, not for merge.

## 1. Round-4 findings: addressed?

| R4 | Finding | Status |
|---|---|---|
| 1 | Gate PM is the S3, S3* and algedonic chokepoint | Mostly. `inbox-incomplete` (`org/signals.yaml:58`) now cross-checks alarms and escalations mechanically. Audit dispatch moved to the scheduled task (`org/ORG.md:35-40`, `pm.md`). A gap remains (finding 2 below). |
| 2 | Silence read as health | Addressed well. A model-free watchdog has four checks (`signals.yaml:51-59`), a bounded queue (`limits.yaml:17`), and an exception to the single-writer rule is written into `records.yaml:42`. |
| 3 | Spend alarm has no sensor | Addressed. `gates.yaml:146` requires extra usage to be observable, or a named proxy, or a statement in `state.md` that the alarm is not live. That is the correct honest fallback. |
| 4 | One scout beat, S4 routed through S3 | Half. The second beat exists (`ops/scouts/user-evidence.md`). Scout findings still go to the ACE only through the gate PM (`scout.md`:25-27), so S3 can still delay S4's message. |
| 5 | S5 audited by itself | Addressed. Auditors now check every `org/*.yaml` change against schema and diff (`ORG.md`:40-41). Silence counts as assent only from a logged wake (`gates.yaml:83`, `PROTOCOL.md:253`). |
| 6 | Settled calls never reopened | Addressed. Auditors sample for settled calls that the scouts' evidence contradicts (`ORG.md`:39-40). |

## 2. Findings, ranked

### 1. Nothing watches the watchdog, and "while work is moving" is undefined
Falsifiable: stop the scheduled-task runner and trace who finds out.
- The watchdog is now the only independent path for an alarm to reach the chief engineer. It runs hourly "while work is moving" (`limits.yaml:32`; `signals.yaml:53`). Nothing defines "moving". If it is derived from the gate PM's worklog, then a dead gate PM turns the watchdog off, and the `gate-pm-silent` check never fires (`signals.yaml:58`).
- A model-free task depends on the host being awake and the app notifying. Neither is named, and there is no heartbeat visible to him.
- Recommendation: define "moving" from an independent signal, such as git or worklog activity by any agent in the last N hours. Have the watchdog write a last-run stamp that the weekly report shows, plus a missed-run line. Make the S0/WP1a test of the task a kill test (stop the gate PM, then check that an entry arrives). The gate already requires that "the scheduled tasks run, the watchdog included" (`gates.yaml:144`), so this extends one line. Cost: small.

### 2. Audit exceptions about the gate PM are carried by the gate PM
Falsifiable: have an auditor find a gate-PM fault and trace how it reaches the ACE.
- Exceptions "reach the ACE as an event" (`ORG.md:41`), and only the gate PM writes the ACE's inbox (`PROTOCOL.md:417`). The `inbox-incomplete` check lists alarms and PM escalations only (`signals.yaml:58`), not auditor exceptions. So the one party an exception may be about still lands it.
- The dispatch is now independent. The report path is not.
- Recommendation: add "an auditor exception" to `inbox-incomplete`, so that the watchdog sees it. Also let the scheduled task write auditor exceptions to the inbox itself, as a second permitted writer in `records.yaml`. Cost: one clause.

### 3. Alarm volume and the bursty chief engineer
Falsifiable: leave his inbox untouched for three days under a hung ACE queue.
- The watchdog writes to his inbox and notifies him hourly, with no stated de-duplication, escalation ladder or rate limit (`signals.yaml:60`). With bursty availability (DIR-36), either he returns to a pile of near-identical entries, or he mutes the notification. Either way the one channel that bypasses the filter loses its meaning, which is Beer's alarm-fatigue failure.
- Recommendation: one open entry per check id, updated in place with its age and count. Notify on first raise and again only on a step (4 hours, 24 hours). Cost: a few lines for WP2a.

### 4. A phase-blocking item plus unpredictable availability gives idle capacity with no S3 response
Falsifiable: put a phase-blocking item in his inbox, then wait 10 days.
- "No work starts beyond that gate" (`PROTOCOL.md:411`). Under bursty availability the stall duration is unbounded, while `pm_sessions: 6` and the limits keep their steady-state values. `RK-14` (`risks.yaml:136`) names the risk, but its response is to plan against measured cadence. A measured cadence needs many samples, so it will not exist during phase 0, the period it matters most.
- Recommendation: (a) a standing rule for what the office does while a gate is blocked, such as pre-staging the next phase's scopes and pulling forward non-gated work, written into `PROTOCOL.md` §10; (b) a "burst brief", a one-page digest generated whenever he opens a session, to supplement the fixed weekly report (`limits.yaml:29`). The weekly rhythm is a steady-clock assumption sitting inside a bursty design. Cost: one rule and one report mode.

### 5. Cadence estimated from `closed_at` is confounded
Falsifiable: compare his real session times against `closed_at`.
- `closed_at` records when he answered, which depends on when an item was ready and visible. An empty inbox gives no evidence of absence. `limits.yaml:54` should state the estimator: cluster answer times into bursts and report burst gap and burst size, not hours. The "5 hours" is correctly marked a guide, and the `null` plan for forecasts is honest. Cost: one line.

### 6. The second beat has no input yet, and its route stays single-path
- The user-evidence scout surveys public sources only, first pass in S0/WP5 (`user-evidence.md`). That is a stand-in for the outside, since the real users are the interviews he runs by hand, and his bursts are the very limiting resource. A beat that reports "nothing found" will read like health. Mitigation: let it record "coverage" (what was and was not looked at), so a silent beat differs from a blind one.
- Add "a scout finding addressed to the ACE" to the `inbox-incomplete` check. Cost: one clause.

### 7. Smaller points
- Bootstrap: until WP1a, the delivery PM dispatches the audit of the gate PM's approvals (`PROTOCOL.md:27`). Both are S0 sessions under one ACE. Acceptable for days, but write the end date into the phase-0 gate.
- `register_audit` has no "did it run" check. Add `audit-missed` to the watchdog. Cost: one line.
- Reading load: `PROTOCOL.md` is still large. Nobody has measured the fixed cost per PM session.

## 3. What is now sound
- The ACE is event-driven with no recurring work. The gate PM and the delivery PM carry the load. The ACE wake is logged, and silence counts only from a logged wake.
- Policy is data (YAML), and rule changes are checked mechanically. That is real S3* progress.
- A single mechanically enforced rule (one writer, with the named watchdog exception) is the right shape of algedonic bypass.
- Spend is guidance, and its sensor is a gate item with an honest fallback.
- The chief engineer's inbox is batched, listed by age and held in a file. That is the correct match to ad hoc availability. DIR-36 is correctly recorded as cadence estimated after the fact.

## 4. Merge readiness
The organisation is ready for the mission to merge. Nothing above blocks it, because every finding sits in machinery that phase 0 builds. Before phase 0 is accepted, I would add findings 1, 2 and 3 to the S0/WP1a and WP2a acceptance checks (kill test, exception path, de-duplication). They cost roughly a day of agent work.

## Top three, with cost
1. Independent definition of "moving", a heartbeat visible to him, and a kill test (finding 1). Small.
2. Close the exception path around the gate PM (finding 2). One clause plus a second writer entry.
3. De-duplicate and escalate in steps (finding 3), then add a blocked-gate rule and a burst brief (finding 4). A few lines each.
