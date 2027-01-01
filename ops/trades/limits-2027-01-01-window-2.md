# Limits step-back, reporting window 2 (2026-12-31T12:50Z to 2027-01-01T12:57Z, 24.1 h)

Proposals only; the ACE decides by a logged call citing this file. Sources: `ops/logs/worklog.jsonl` (lines 255 to
356, all S0), `ops/logs/register.jsonl` (lines 60 to 161), `ops/inbox/ACE.yaml`, `ops/inbox/chief-engineer.yaml`,
`ops/limits.yaml` and its history, `ops/decisions.yaml` (OD-31 to OD-33), and window 1's file. The checkout is
`origin/dev` at b965858 (commit time 11:27:53Z), so records after that are not seen; ages at window end (12:57Z) are
computed and marked. Not a tradespace study: 16 units, one subsystem, two windows, and most limits do not yet trade
measurably. Counted by hand with a script kept outside the tree.

## Verified figures (my recount)
- **Units:** 17 unit `done` lines, 16 distinct units (WP15-U2 done twice, once as a correction); 0 dropped; 0 pushback
  lines in the window (16 in the whole worklog, all in window 1). 6 done lines carry `realized`, 12 carry `est`. 39
  `done` lines in all, the rest are manual cadence lines. Window 1 landed 32 units in 11.3 h; window 2, 16 in 24.1 h.
  The work is paced by approvals and pacing (OD-31), not by a limit.
- **Cycle** (first `started` to first `done`): 16 units, 3 zero-length (WP4a U3, U5, U8, written together), 13 with a
  cycle. Median **0.29 h** (PM: 0.37), p85 **0.68 h** (PM: 0.72; nearest rank, interpolated 0.69), max 0.79 h, none over
  2 h. The PM's figures are within pairing choice; I cannot reproduce 0.37 from the lines.
- **Measurement quality:** 33 of 102 lines in the window are out of timestamp order; 15 carry "late", "recorded late"
  or "correction"; 7 of 37 unit start/done lines are so marked. WP4a's U5 and U6 were "recorded late, in order". No
  tokens recorded anywhere. Usage read at the stand-up "has no record yet" (stand-up channel lines).
- **Hours per point:** 4.26 h over 40 points (13 units) = **0.11 h per point**, against 0.43 in window 1 and the guess
  0.5. The cycle of batched lines is shortened by how they were written, so this is a floor, not a measure.
- **Gate waits (delivered to accepted), worklog basis:** WP15 6.9 h (register accepted 22:03Z: 6.4 h), WP1a 2.3 h (register
  2.1 h), WP5 0.6 h (register 0.4 h). WP4a delivered 06:27Z, register accepted 08:06Z: 1.6 h, no worklog `accepted`
  line. Median on the register basis 1.9 h (four cases), three of four over `latency_target_hours` 1. WP2b's worklog
  `accepted` line is 12:52Z (register 12:43Z, before the window).
- **Approvals:** register has 7 `approved` in window (WP5, WP4a, WP7, WP20, WP3, WP21, WP22); the worklog has 4 (WP5,
  WP4a, WP20, WP3). WP7, WP21 and WP22 are register-only. Register `accepted`: WP15, WP1a, phase-0 gate, WP5, WP4a.
- **Audit:** register has 26 `audit-exception` and 24 `audit-held` entries in window (exception share 52%). Four runs
  (17:14Z, 23:14Z, 05:17Z, 11:14Z), six hours apart, the last after OD-33 set the limit to 12 h.
- **Inbox (ages at window end):** stamp 07:20:36Z is 5.6 h old (4.1 h at the dev tip), over `gate_pm_silent_hours` 4.
  IN-ACE-54 to 57 (queue, open since 07:19:34Z) are 5.6 h against `queue_max_hours` 8. Run 2's five exceptions
  (11:14Z to 11:27Z) were not in the inbox at the tip. Chief engineer's open items: IN-CE-5 (19.3 h), IN-CE-8 (13.2 h),
  IN-CE-9 (8.1 h), IN-CE-10 (5.6 h), all watchdog entries; none blocks a phase.

## Was window 1's proposal taken?
No. `hours_per_point_guess` is 0.5: no history entry, no register call on 0.45 (or on any of window 1's eight
proposals; the only limits calls in the window are OD-32 and OD-33, both the chief engineer's).

## Proposals
1. `gates.hours_per_point_guess` 0.5 -> **hold at 0.5** (do not take 0.45 either). Window 2 reads 0.11 but from batched and
   late lines (above). Reverse (retune to the measured value) once 20 units have live-written start and done lines and
   agree within 0.2 h per point; the move is then in one direction (0.5 down), not a cycle.
2. `concurrency.step_back_units` 100 -> **hold one more window, then delete if it never fires.** Window 1's reversal
   trigger (a window under 20 units with the daily trigger firing) is met: 16 units. At 16 to 32 a day, 100 is 3 to 6
   days; the daily window always fires first. Subsystem PMs start after 2027-01-04T01:00Z (OD-31), which could change
   the rate, so test that window first. Delete if the window after the reset lands under 100 units.
3. `gates.gate_pm_silent_hours` 4 -> **6.** Observed stamp gaps were 15:17Z to 20:32Z (5.3 h, IN-CE-6) and 02:11Z to
   07:20Z (5.2 h, IN-CE-9 at 2.7 h under the old limit), and 07:20Z to the tip 4.1 h and rising. A gate PM that stamps
   when there is something to triage sits at about 5 h; 4 h fires on ordinary quiet, as the limit's own comment says it
   should not. Cost: two more hours before a dead gate PM is noticed; the 1 h unfiled-event check (item 4) still catches
   a dead gate PM with work waiting. Reverse if a real silence over 6 h leaves items unfiled.
4. **Decouple the inbox-incomplete check from `gates.latency_target_hours`** (`org/signals.yaml` uses it: an event not
   in the inbox within 1 h). OD-33 loosened the gate PM's silence to 4 h but left this at 1 h, so the two limits fight:
   IN-CE-7 (1.4 h) and IN-CE-10 (2.0 h) woke the chief engineer for events the gate PM was within its silence limit
   to not yet have filed. Propose a separate `gates.inbox_complete_hours` 4, equal to `gate_pm_silent_hours` before
   item 3 is applied, 6 after. Reverse if unfiled audit exceptions wait past 6 h.
5. `gates.latency_target_hours` 1 -> **hold.** Window 1's trigger (median above 1 h) is met on the register basis
   (1.9 h, n=4), but three of the four waits are the ACE's acceptance, not an office gate, and moving to 2 h would be
   the first opposite-direction move after 24 -> 8 -> 1. Instead report acceptance waits apart from office-gate waits
   in the next pack (no limit change). Reverse if office-gate waits (not acceptance) exceed 1 h in median.
6. `gates.queue_max_hours` 8, `time_boxes.unit_target_hours` 4, `merge_lock_ttl_minutes` 30, `work_package_max_points`
   21 -> **hold all four.** Queue: oldest item 5.6 h, 70% of the limit. Unit target: longest cycle 0.79 h, so it never
   binds (window 1's 12 units over 2 h do not recur; that may be the late-writing, not the work). Lock: the
   watchdog's lock refusal recurred (IN-CE-8; also heartbeat alarms IN-ACE-52 and -53, "the merge lock has no queue");
   the fix is WP20 (event triggers), not a longer ttl, already raised 10 -> 20 -> 30. `watchdog_lock_wait_minutes` (OD-31)
   is not yet in `limits.yaml`; it must sit between 30 and 60 (OD-33). Points cap: WP20 approved at 20 of 21; WP4a
   7 units plus U8, no split. Reverse queue to 4 if an item is lost past 8 h; lock if a live holder is reclaimed.
7. **Cadence limits the running tasks do not follow (no limit change; an ACE action).** Stand-ups ran 05:02Z, 07:02Z,
   09:02Z, 11:02Z, two hours apart, after OD-33 set 4 h; register audits ran at 6 h spacing (05:17Z, 11:14Z) against
   12 h. The jobs are registered by hand and read the limit only when re-registered. Until then OD-33's loosening of
   those two cadences is not in effect, and the exception rate (52%) argues against loosening the audit anyway. Align
   one of them, or record which is in force.
8. **Measurement gap: retuning is safe only for limits read from commits and inbox stamps.** Safe: items 3, 4, 7.
   Unsafe: anything read from unit cycles or realized points (items 1, 5, 6's unit target), because 7 of 37 unit lines are
   late and 6 of 17 done lines carry `realized`. Ask: live `started` and `done` lines, `realized` on every done line,
   tokens or credits read per stand-up. No limit change.
9. `spend.tokens_per_window_guide` null -> **stay null.** Nothing recorded. The credit reading OD-32 requires at each
   stand-up has no record, so the 80-credit alarm and 100-credit stop rest on an unlogged reading.

## Constraint closest to binding
**The gate PM's triage, measured: its stamp is at 140% of its limit, and two of four audit runs in window woke the chief
engineer through the 1 h inbox check. Unmeasured and potentially nearest: the 100-credit extra-usage line** (OD-32), the
one firm limit, with no usage reading logged and the weekly reset at 2027-01-04T01:00Z. The chief engineer's attention
is consumed by watchdog duplicates, not by decisions: four open entries aged 5.6 to 19.3 h, none blocking a phase, far
from `chief_engineer_silent_days` 3. The ACE can answer IN-CE-5, -8, -9 and -10 by one logged call (their causes are
closed or transient: IN-ACE-26 closed 02:10Z, lock refusal transient). Calendar and tokens: the weekly reset is four
days out; tokens are unmeasured. Step-back units, queue age and unit time do not bind.

## Cycling check
One reversal in the history: `dev_red_hours` 4 -> 1 -> 0.25 (tightening, OD-20, DIR-15) then 0.25 -> 1 (OD-33);
`guard_block_hours`, `alarm_open_hours` and `unit_target_hours` (2 -> 4) likewise loosened back after being tightened.
It is the chief engineer's policy turn, not a cycle yet: the trade is lockout time against detection speed. Do not
re-tighten without an observed problem (OD-33); a second swing would make the cycle. Other repeat moves are in one
direction (`step_back_units` 10 -> 50 -> 100, `merge_lock_ttl_minutes` 10 -> 20 -> 30, `queue_max_hours` 4 -> 8,
`gate_pm_silent_hours` 2 -> 4, proposed 6). Two limits now act against each other: **`gate_pm_silent_hours` (loosened)
against the 1 h inbox check (not)**; item 4 removes the conflict. The trade to tune along: silence time against
time to detection. It is two-dimensional today, with detection cost carried by the chief engineer's alerts.

## Limits of this file
One window of 24 h, one subsystem, 16 units; cycle and points depend on late lines. Records after 11:27:53Z not seen, so
run 2's unfiled exceptions and any watchdog entry after that are unchecked. Gate waits use two bases; n is 3 to 4.
No tradespace fit: two windows is two rows, and no two metrics trade measurably yet.
