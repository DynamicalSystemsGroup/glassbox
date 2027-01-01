# Limits step-back, reporting window 1 (2026-12-31T01:32Z to about 12:50Z)

Proposals only; the ACE decides by a logged call citing this file. Source: `ops/logs/worklog.jsonl` (254 lines, all
S0; S1 to S10 empty), `ops/logs/register.jsonl` (59), `ops/inbox/*.yaml`, `ops/limits.yaml` history. Not a tradespace
study: units are too few (about 30) and the limits do not yet trade against each other measurably.

## Verified figures (my recount, first `started` to last `done` per unit, zero-length excluded)
- 32 units done (PM: 31), 29 with a real cycle; median 0.66 h (PM 0.59), p85 3.8 h (PM 2.4); 12 of 29 exceed 2 h.
  Differences come from how restarted units are paired; p85 is the uncertain figure. Re-count before relying on it.
- Agent-hours per realized point: 0.43 over 32 units whose done line carries `realized` (PM: 0.43 over 23). Holds.
- Gate waits delivered to accepted: WP2a 1.9 h (lines 129 to 180), WP2c 0.2 h (200 to 206), WP1b 0.2 h (211 to 223).
  WP2b delivered 12:25Z, not yet accepted. Median 0.2 h, mean 0.8 h, one outlier.
- 15 pushback lines, 6 are time corrections (lines 145 to 178, 05:59Z); about 9 distinct, as the PM reports.

## Proposals
1. `gates.hours_per_point_guess` 0.5 -> **0.45** (hold at 0.5 is defensible). Evidence: 0.43 h/point, n=32; the guess was
   recalibrated "at the first step-back". Cost of retuning on one window: small. Reverse if window 2 gives above 0.55,
   or if units written late (zero-length) are shown to understate the cycle.
2. `concurrency.step_back_units` 50 -> **hold**. 32 units landed in about 11 h, so 50 falls inside window 2 and the daily
   window already fires first. Do not lower it: it would add a second trigger for the same event. Reverse if a window
   closes with under 20 units while the daily trigger fires (the unit rule then never binds; delete it, not retune it).
3. `gates.latency_target_hours` 1 -> **hold**. Two of three gates met it (0.2 h each). WP2a missed (1.9 h, line 129 to
   180), carrying a 22-point split and a recheck. One miss in three is too thin to retune. Reverse if window 2 shows
   median above 1 h. This limit has already moved twice (24 -> 8 -> 1, same direction, DIR-15 rescale): no further move
   without a second window.
4. `time_boxes.unit_target_hours` 2 -> **hold**, but examine. Median is 0.66 h yet 12 of 29 exceed 2 h (WP1a U3 4.0 h, U4
   3.3 h, WP1b U1 3.8 h). The spread, not the centre, is the finding. Tightening to 1 h would fire on about half of
   units; loosening hides the tail. Reverse (raise to 4) only if the long units prove to be 3 to 5 point units, as a
   per-point target (0.45 h x points) would then fit better than a flat one.
5. `scope_caps.work_package_max_points` 21 -> **hold**. Scope grew 49 -> 75 approved points, but the cap did its job:
   WP2a U10 at 22 was refused and split into WP2c (register 02:17Z superseded by 02:18Z; worklog lines 82, 116). WP2b
   grew 8 -> 21 and now sits at the cap, so the next requirement added to it (R10, R11 already) forces a split.
   Raising it would remove the only check on growth; the growth is from review findings, not the estimates. Reverse if
   two more packages hit 21 in window 2 with splits that add coordination cost.
6. `time_boxes.merge_lock_ttl_minutes` 20 -> **hold**. Raised 10 -> 20 once (register 10:51Z; a merge step holds it
   about 8 min). Not retuned in the opposite direction. Reverse if a lock is reclaimed while its holder is live.
7. `spend.tokens_per_window_guide` null -> **stay null, name the gap**. No tokens recorded, so the guide the pack must show
   cannot be set. `session_hours_per_window_guide` 60 is untested here: one active subsystem; propose keeping it.
8. Constraint closest to binding: **the chief engineer's attention, not tokens or calendar.** IN-CE-1 (register audit
   stopped at an approval prompt) open about 10 h; the audit cadence of 6 h has been missed once, and the approval
   prompt is outside any limit. `human.chief_engineer_silent_days` 3 is far off (10 h of 72). Proposal: no limit change;
   fix the prompt (allow the job's commands). Second nearest: the 21-point cap (item 5). Tokens: unmeasured.

## Cycling check
No limit has been retuned in opposite directions, and no two against each other. Repeated retuning, same direction:
`latency_target_hours` (24 -> 8 -> 1), `dev_red_hours` (4 -> 1 -> 0.25), `step_back_units` (10 -> 50),
`merge_lock_ttl_minutes` (10 -> 20, once). The first two are the DIR-15 clock rescale, not a cycle. Watch the pair
`unit_target_hours` and `work_package_max_points`: a tighter unit target pushes work into more, smaller units and
more gates, which raises gate waits (item 3). That is the trade to tune along, not across.

## Limits of this file
One window, about 11 h, one subsystem, about 30 units. Windows with more than one PM will change gate waits and
merge-lock contention. Nothing here is a tradespace fit.
