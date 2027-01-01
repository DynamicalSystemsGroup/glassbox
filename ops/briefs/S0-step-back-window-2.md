# Step-back pack, reporting window 2 (draft for the ACE)

Assembled by S0's delivery PM through the scheduled reporting-window job (`org/tools/scheduled/jobs/reporting_window.yaml`),
`org/PROTOCOL.md` §10. **A draft: nothing in it is a decision.** Window 2 runs from window 1's end (2026-12-31T12:50Z) to
the job's run (2027-01-01T12:57Z), on `origin/dev` at `b965858`. Figures are by hand from `ops/logs/worklog.jsonl`,
`ops/logs/register.jsonl` and the two inboxes: `records.py burnup` and `forecast` are still not built (S0/WP8), so every
figure is indicative. Only S0 is active (OD-31: S0's two PMs only until the weekly reset, 2027-01-04T01:00Z); S1 to S10
have empty plans and boards. Step-back triggers fired in the window: the phase-0 boundary (gate:phase-0-accepted, register
line 113, 02:10:22Z), answered by the phase-0 step-back (`ops/briefs/S0-step-back-phase-0-report.md`), and now the window's
end (this pack). `step_back_units` (100 since OD-33) was not reached.

## Burnup

**Phase 0 closed.** All six phase-0 packages accepted; four of them in this window:

| Work package | Points approved | Delivered | Accepted (register) | Gate wait | Realized |
|---|---|---|---|---|---|
| S0/WP2b | 21 | 12-31 12:25Z | 12-31 12:43Z | 0.3 h | 14 |
| S0/WP15 | 8 | 12-31 15:39Z | 12-31 22:03Z, with stated limits | 6.4 h | 6 |
| S0/WP1a | 7 | delivery record in window 1; `delivered` line written late, 23:45Z | 01-01 01:53Z | about 13 h from its record | 7 |
| S0/WP5 (phase 1) | 16, then 13 after WP5b split out | 01-01 05:04Z | 01-01 05:29Z | 0.4 h | 13 |
| S0/WP4a (phase 1) | 21 | 01-01 06:27Z | 01-01 08:06Z | 1.6 h | 20 |

- **Phase 1 so far:** approved in the register this window: WP5 (13 after the split), WP4a 21, WP7 21, WP20 21, WP3 8,
  WP21 3, WP22 8, together **95 points**; **34 accepted (36%)** (WP5, WP4a). S0's phase-1 plan holds about 255 estimated
  points (three T9 packages unestimated), so about 13% of the planned phase-1 scope is accepted. S1 to S10 are not
  planned yet, so phase 1's total is not known.
- **WP4a has no worklog `accepted` line**: the register accepts it at line 149, the worklog stops at `delivered`. Until it
  is written, a burnup drawn from the worklog shows 13 accepted, not 34.
- **In flight:** WP20 (U1 done, U4 started 06:10Z), WP3 (U2 and U3 merged at `7835f7c`, no `done` lines for U1 to U3),
  WP22 (U2 merged at `4f5f876`, no worklog lines at all for WP22's approval or units). **Queued:** WP7, WP21 (approved).
  WP5b split out at register line 122; its own approval is not in the register.
- **Throughput:** 17 unit `done` lines (16 units: WP15-U2 is logged done twice), 0 dropped; 5 packages accepted. 467 commits
  on `dev` in the window.
- **Cycle time** (first started to first done, zero-length lines excluded): median 0.37 h, 85th percentile 0.72 h over 13
  units. Four units have a zero-length cycle (started and done written together), so the real cycle is longer than this.
- **Points per hour:** only 6 of the 17 `done` lines carry `realized` (9 points), so the hours-per-point check of window
  1's proposal cannot be repeated from unit lines; the package-level realized points (60 across the five accepted
  packages) are in the delivery records.
- **Gate waits:** median 1.6 h over five, over `latency_target_hours` (1); WP15 and WP1a carried rulings (the WP1a R4
  probes, the WP15 limits) rather than queueing.

## Forecast (indicative)

No phase-1 forecast can be drawn yet: the phase's scope is only S0's, and subsystem PMs start after the reset (OD-31).
For S0's queue at this window's pace (five packages accepted in about 24 h, with two in flight at a time until OD-33
raised the limit to four), the approved but unaccepted packages (WP7, WP20, WP3, WP21, WP22: 61 points) take about one
more window of agent clock. The weekly usage limit is covered by extra usage up to 100 credits until the reset (OD-32);
no reading of it is recorded since the 06:00Z figure (62% used).

## The constraint closest to binding

**The office's triage, feeding the chief engineer's inbox.** The ACE's inbox was last stamped by the gate PM at 07:20:36Z
(about 5.6 h before this run, over `gate_pm_silent_hours` 4). IN-ACE-54 to 57 (register-audit run 1 exceptions, copied
by the watchdog) have waited in the queue pile since 07:19Z (about 5.6 h, under `queue_max_hours` 8). Register-audit run
2 of 2027-01-01 (11:14Z to 11:27Z) recorded five exceptions (register lines 152, 158, 159, 160, 161); the watchdog copied four of them
into the inbox at 12:19Z as IN-ACE-58 to 61 (drained into `dev` after this pack's base), and line 161 (S0/WP5-U2's merge)
is not yet there. None of the nine open exceptions has been triaged by the gate PM. The chief engineer holds four open watchdog escalations, all consequences of office lag or lock contention:
IN-CE-5 (inbox-stale, raised 12-31 17:40Z, naming IN-ACE-26, which closed at 02:10Z), IN-CE-8 (watchdog failed on the
merge lock; S0/WP22-U2 has since taken the watchdog off the lock), IN-CE-9 (gate-pm-silent, raised 04:53Z) and IN-CE-10
(inbox-incomplete, IN-ACE-54 to 57, since filed). Three of the four look cleared at their cause; only the ACE writes that
inbox. **Tokens** are still unmeasured (no worklog line carries `tokens`; `tokens_per_window_guide` unset). **The
calendar** is not binding: phase 1 is paced by the reset, by decision.

## Thrash signals (`org/SCOPES.md` §2, rule 8)

1. **Audit exceptions at half the sample.** 26 of the 50 auditor lines in the window are exceptions (52%). Most name a
   record that does not match what happened: an acceptance over items the delivery record leaves open (WP15 line 90,
   WP4a line 149), a unit merged without a review covering a scope requirement (WP5-U1), a lifecycle line missing or late.
   The work itself was mostly sound; the records lag it.
2. **Worklog written in batches after the fact.** Stand-ups 16 to 18 each saw lines land in one batch with earlier times;
   four zero-length unit cycles; the WP1a `delivered` line written about 11 h late in answer to an audit (IN-ACE-39 part
   2); WP4a's `accepted` and all of WP22's lines missing; WP3-U1 to U3 merged with no `done`. The S0 board is still empty
   with four packages in flight or approved (asked at sync 2).
3. **`realized` missing** on 11 of 17 `done` lines, so points-based checks cannot run per unit.
4. **Scope churn, lower than window 1:** 6 `scope-revised` entries (WP5, WP7 twice, WP4a, WP20, WP3) against 14.
5. **Acceptance with stated limits, twice:** WP15 and WP4a were accepted while their records named unmet or missing
   verification; both drew audit exceptions and a later ACE correction (line 109 for WP15).
6. **Not seen:** no push-back line in the window (reviews pushed back, but no `pushback` line was written, see item 2), no
   dev-red, no alarm raised, no unit re-estimated.

## Learnings clusters and proposed changes

Five learnings lines are posted with this pack, one per package accepted in the window (`ops/logs/learnings.jsonl`). The
WP4a line cites the WP15 line (`seen_also`): the same pattern twice. The push-back rates by role cannot be drawn for this
window: no `pushback` line was written.

| Cluster | Evidence | Proposed change (the ACE's call) |
|---|---|---|
| Accepting over items the record leaves open | WP15 (line 90, IN-ACE-49, corrected line 109), WP4a (line 149, exception line 160) | the acceptance reviewer's brief and the gate PM's stance: an item met with a limit is recorded `met` with the limit, or the scope is amended by a logged call, before acceptance; never accepted over `unmet` |
| Lifecycle lines written late or not at all | 2 stand-ups flagged batches; WP1a `delivered` 11 h late; WP4a `accepted`, WP22, WP3 `done` missing | the merge gate or the acceptance call writes the lifecycle line itself (a `records.py` hook in S0/WP8 or WP9), so the record cannot lag the act; until then, the PM's merge checklist ends with the `done` line and its `realized` |
| A review's gates miss a scope-specific check | WP5-U1 (the R11 name grep, IN-ACE-57) | each unit's review brief lists the scope's own checks (greps, counts) beside the five gate checks |
| Watchdog escalations that outlive their cause | IN-CE-5, IN-CE-8, IN-CE-9 open after their causes cleared | the watchdog, or the ACE at each burst brief, closes an escalation whose condition no longer holds, with the reading that shows it |
| The office's triage falls behind when the gate PM is not running | inbox stamp 07:20Z; nine audit exceptions open untriaged, filed only by the watchdog | the gate PM's session is scheduled at the register-audit cadence, or the audit job files its own exceptions through the spool (S0/WP22) |

## The org trade analyst's proposals for the limits

`ops/trades/limits-2027-01-01-window-2.md`, commissioned for this pack. Proposals only; the ACE decides by a logged call.
Its recount differs from this pack's in places: median cycle 0.29 h and 85th percentile 0.68 h over the same 13 units
(this pack 0.37 h and 0.72 h; the pairing of restarted units differs, as in window 1); median gate wait 1.9 h over four
packages (this pack 1.6 h over five, WP2b included); WP1a's wait 2.1 h counted from its late `delivered` line (this pack
counts about 13 h from its delivery record). 33 of the window's 102 worklog lines are out of time order.

- Window 1's `hours_per_point_guess` 0.45 was **not taken** (no history entry, no call). Proposal: hold at 0.5; window
  2's 0.11 h per point, read from batched lines, is a floor, not a measure.
- `step_back_units` 100: hold one more window, then delete it if the window after the weekly reset lands under 100 units
  (it never binds at 16 to 32 units a day).
- `gate_pm_silent_hours` 4 to **6**: it binds (observed stamp gaps about 5.2 to 5.3 h).
- Add `gates.inbox_complete_hours` (4, or 6 with the item above): the watchdog's inbox-incomplete check still reads
  `latency_target_hours` 1, against the loosened limits, and woke the chief engineer twice (IN-CE-7, IN-CE-10).
- `latency_target_hours` 1: hold; three of the four waits are the ACE's acceptances, not office gates. Report acceptance
  waits apart from office-gate waits in the next pack.
- Hold `queue_max_hours` 8, `unit_target_hours` 4 (longest cycle 0.79 h), `merge_lock_ttl_minutes` 30 and the 21-point
  cap; OD-31's `watchdog_lock_wait_minutes` is not yet in `limits.yaml` and must sit between the ttl (30) and the watchdog
  period (60).
- An action, not a limit: the scheduled stand-up and register-audit tasks still ran every 2 h and 6 h after OD-33 set 4 h
  and 12 h; the ACE re-registers them or records why not.
- Measurement asks, no limit change: live `started` and `done` lines, `realized` on every `done` line, tokens or credits
  read at each stand-up. `tokens_per_window_guide` stays null.
- Closest to binding, measured: the gate PM's triage (the stamp at 140% of its limit). Unmeasured and possibly nearer: the
  100-credit extra-usage line of OD-32, which has no logged reading.
- Cycling: one opposite-direction retune, `dev_red_hours` 4 to 1 to 0.25 and back to 1 under OD-33 (with
  `guard_block_hours`, `alarm_open_hours` and `unit_target_hours` loosened back): the chief engineer's policy turn, not yet
  a cycle. The live conflict is the loosened silence limit against the unchanged 1 h inbox check.

## Risks

No risk was reassessed in this pack (the register is the delivery PM's and is reviewed at the ACE's step-back). Moved in
the window, on the evidence above: RK-9 (the office's gates become a queue): showed twice (WP15 6.4 h, WP1a about 13 h),
and the inbox stamp is stale; RK-6 (agent failure modes reach dev): the audit exception rate; RK-16 and RK-17 were added
in the window. RK-11 (usage limits cap concurrency) is eased to the reset by OD-32.

## What may need the chief engineer

Nothing new. Four watchdog escalations sit in his inbox (IN-CE-5, 8, 9, 10); three look cleared at their cause and may be
closed by the ACE with the readings that show it, so his next burst is not spent on them. The `dev` to `main` pull
request of OD-31 question 4 is his act.

## Debriefs due

None. No work package ran longer than a reporting window (WP1a, the longest, opened 12-31 01:57Z and was accepted 01-01
01:53Z), none was returned by its gate holder, and no milestone was reached. The phase-0 boundary is a step-back, not a
debrief. S0/WP20 (started 05:19Z) and S0/WP3 (started 06:36Z) fall due if still open at about 05:20Z and 06:36Z on
2027-01-02.

## The end-of-window round

Posted to `ops/logs/channel.jsonl` by this job. Only S0 is active; S0's gate PM and delivery PM are the round. No other
PM session is open to join it.
