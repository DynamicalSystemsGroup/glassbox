# Step-back pack, reporting window 1 (draft for the ACE)

Assembled by S0's delivery PM through the scheduled reporting-window job (`org/tools/scheduled/jobs/reporting_window.yaml`),
`org/PROTOCOL.md` §10. **A draft: nothing in it is a decision.** Window 1 runs from the mission merge
(2026-12-31T01:32Z, `d973863`) to the job's run (2026-12-31T12:50Z), on `origin/dev` at `6419c6d`. Figures are by hand
from `ops/logs/worklog.jsonl`, `ops/logs/register.jsonl` and the inboxes: `records.py burnup` and `forecast` are not
built yet (S0/WP8), so every figure here is indicative (fewer than ten gate waits logged). Only S0 is active; S1 to S10
have empty plans and boards.

## Burnup

Scope is the latest approved points of each phase-0 work package (worklog `approved` lines).

| Work package | Approved points | State at window end | Realized |
|---|---|---|---|
| S0/WP1a | 7 | delivered, delivery record recommends return (R4, R6, R7 open); no decision yet | units 7 |
| S0/WP1b | 5 | accepted 08:47Z on stated gaps | 4 |
| S0/WP2a | 21 | accepted 06:04Z | 25 |
| S0/WP2b | 21 (8 at 02:01Z) | delivered 12:25Z, recommendation accept, awaiting the ACE | 14 |
| S0/WP2c | 13 (added 02:18Z, grew 1 to 13) | accepted 08:29Z | 14 |
| S0/WP15 | 8 | staffed and started 12:35Z, 4 units planned (6 points) | 0 |

- **Accepted:** 39 of 75 points (52%), three work packages of six.
- **Scope growth:** 49 points at 02:01Z (five packages) to 75 (+53%): WP2c was added and grew six times; WP2b grew from 8
  to 21 by R10 to R12. 14 `scope-revised` register entries in the window (WP2c 8, WP2b 3, WP1a 2, WP2a 1).
- **Throughput:** 31 units done across S0 (2 dropped), about 2.7 units an hour over 11.3 hours; 3 packages accepted.
- **Cycle time** (started to done, excluding zero-length lines written late): median 0.59 h, 85th percentile 2.4 h, over
  23 units, pairing each unit's first started with its first done. The org trade analyst, pairing first started with
  last done, counts median 0.66 h and 85th percentile 3.8 h over 29 units, 12 of them over 2 h. The tail depends on how
  restarted units are paired; recount with `records.py forecast` once it exists before relying on it. Both counts give
  0.43 agent-clock hours per realized point (`hours_per_point_guess` is 0.5).
- **Gate waits** (delivered to accepted): WP2a 1.7 h to the register's acceptance, 1.9 h to the worklog's (over `latency_target_hours` 1), WP2c 0.2 h, WP1b 0.2 h. WP1a has
  waited on its acceptance decision since its delivery record; WP2b since 12:25Z.
- **Step-back triggers:** window end (this pack). `step_back_units` 50 not reached (31). No phase boundary, no subsystem
  acceptance.

## Forecast (indicative)

Phase 0's gate (`org/gates.yaml`, `phase-0-accepted`) still needs: WP1a accepted (rework of R4, R6, R7 if returned, and
its live kill test), WP2b accepted, WP15 delivered and accepted, and **the scheduled audit task dispatching every
register audit**. At the window's unit rate, WP15's four units take about 2 to 4 hours of agent clock; WP1a's rework
is similar. The agent-clock work left in phase 0 is about half a window. **The phase-0 date is set by IN-CE-1, not by
agent work** (next section). WP17 (phase 0 in `plan.yaml`, 13 points) is held for the chief engineer and is not in the
gate's list.

## The constraint closest to binding

**The chief engineer's time.** IN-CE-1 (the scheduled register audit stopped at its first shell command, waiting for an
approval no one was awake to give) has been open about 10 hours. No register audit has run by schedule in the window,
and the phase-0 gate requires the scheduled task to dispatch every audit. Under `org/PROTOCOL.md` §10 this item blocks
a phase, so no package beyond that gate starts executing; scopes may be drafted. Tokens cannot be judged: no unit
recorded `tokens` and `tokens_per_window_guide` is unset (probe P2 partial). The calendar is not binding: agent work
left in phase 0 is about half a window.

## Thrash signals (`org/SCOPES.md` §2, rule 8)

1. **Scope churn on the records tool:** WP2c revised eight times and WP2b three times in one window, together 34 points
   that were 9 at the window's start. Each revision answered a review finding, so the churn tracks real gaps; it also
   means the records tool's scopes were written before their reviews could inform them.
2. **One rule breached repeatedly:** the uv-only rule (Python only through uv) was breached seven times (four by the
   delivery PM, three by unit builders), each self-reported or caught at review, none changing the tree. The guard
   proposed in WP17 is held for the chief engineer.
3. **Worklog lines written late or with estimated times:** four correction lines (05:59Z) for times written ahead of the
   clock, and WP1b's U1 to U3 lines written at once after the work. `append` now stamps the clock, which should end the
   estimated times; it cannot end lateness.
4. **Repeated review of one unit:** WP2b-U2 was reviewed three times (four defects, then its file set).
5. **Not seen:** no unit re-estimated, no push-back given twice for the same reason on one unit, no dev-red after A-S0-1
   (3 min 51 s, 03:03Z).

## Learnings clusters and proposed changes

`ops/logs/learnings.jsonl` held no entry at the window's end; the three accepted packages' learnings lines are posted
with this pack. Clusters below come from the push-backs (worklog `pushback`, 11 distinct, 4 more are corrections of
earlier lines).

Push-backs by role pushed back: S0's delivery PM 7, python-developer 3, the ACE (the records tool) 1. (The org trade
analyst counts about 9 distinct, treating two more lines as corrections; the four lines carrying `corrects` are excluded
here.)

| Cluster | Evidence | Proposed change (the ACE's call) |
|---|---|---|
| A host-environment rule broken by reflex | 7 uv-only breaches, 03:25Z to 10:23Z | a mechanical guard rather than a brief line (WP17's guard, held for the chief engineer); until then, each builder's brief repeats the rule with the exact `uv run` form to use |
| Reviews that skip a check the gate later runs | WP1a-U3 merged with 77 ruff errors, its reviews ran no ruff | the reviewer's brief runs the merge gate's five checks itself; `merge_gate.py` now runs them under the lock, so this may already be closed |
| A tool that accepts what its checker rejects | 06:38Z: `append` wrote a line `check` rejected | closed by WP2c R12; keep as a pattern for every write path the records tool gains (WP8, WP9) |
| Records written after the fact | 4 corrections, WP1b U1 to U3 | write each worklog line when the state changes, through `append`, never batched after; the hourly batch is for commits only |
| Scopes written ahead of their reviews | WP2b, WP2c growth | for tool packages, a review of the first unit before the remaining units are planned |

## The org trade analyst's proposals for the limits

`ops/trades/limits-2026-12-31-window-1.md`, commissioned for this pack. Proposals only, the ACE decides by a logged call.

- `hours_per_point_guess` 0.5 to 0.45 (holding at 0.5 also defensible): 0.43 h per realized point measured.
- Hold `step_back_units` 50, `latency_target_hours` 1, `unit_target_hours` 2, `work_package_max_points` 21,
  `merge_lock_ttl_minutes` 20: one window, one miss in three gates, too thin to retune. The unit target's spread, not
  its centre, is the finding to watch.
- `tokens_per_window_guide` stays unset: no tokens recorded.
- Constraint closest to binding: the chief engineer's attention (IN-CE-1); the fix is the approval prompt, not a limit.
  Second: the 21-point cap, which WP2b now sits at.
- Cycling check: no limit retuned in opposite directions; watch `unit_target_hours` against
  `work_package_max_points`.

## Risks

No risk was reassessed in this pack. RK-6 (agent failure modes reach dev) showed in A-S0-1 and the WP1a-U3 ruff escape,
both caught; RK-9 (the office's gates become a queue) showed once (WP2a's 1.7 h wait); RK-11 (usage limits cap
concurrency) cannot be judged without token figures.

## What may need the chief engineer

IN-CE-1, open about 10 hours, blocks the phase-0 gate: allow the register-audit job's commands, or run it by hand.

## Debriefs due

None. No work package ran longer than a reporting window (the oldest started 01:57Z), none was returned by its gate
holder (WP1a's delivery record recommends return; the decision is the ACE's), and no milestone was reached. If the ACE
returns WP1a, its debrief falls due, its notes under ops/debriefs/S0/.
