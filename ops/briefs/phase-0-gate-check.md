# Phase-0 gate check (draft for the ACE)

Drafted by S0's gate PM at the ACE's request, against `org/gates.yaml` gate `phase-0-accepted` (held by the ACE), on
`origin/dev` at `9473165`, 2026-12-31 about 22:30Z. **A draft, not a decision:** the ACE holds this gate and judges it.
Each condition below is marked met or open, with the commit or record that shows it.

## Conditions (`all_of`)

| # | Condition | State | Evidence |
|---|---|---|---|
| 1 | dev exists and is protected by convention | **met** | `origin/dev` exists. Every merge into dev goes through `org/tools/merge_gate.py` (PROTOCOL §12, rewritten at `6767846`; merge procedure switch `41b0d54`). The gate refuses `--base main` and pushes only with all five checks green while the lock token is held. Today it refused at least two red runs (the delivery PM's 12:52Z run, and `a72de33` at 21:30Z). The convention is not enforced by host-side branch protection: repository settings are the chief engineer's. |
| 2 | D-1's and D-2's phase-0 parts accepted: S0/WP1a, WP1b, WP2a, WP2b, WP2c and WP15 | **open: WP1a** | Accepted, in `ops/logs/register.jsonl`: WP2a at 06:04:50Z, WP2c at 08:29:07Z, WP1b at 08:47:28Z, WP2b at 12:43:01Z (merged as `aaca344`), and WP15 at 22:03:45Z (merged as `9473165`; with stated limits, reports at `2610cd2`). WP1a is still open. Its probe session ran, R4 passed and R10 is met by the real event. R6 and R7 are being brought up to date, and then it comes to acceptance review (specialist plus fresh acceptance-reviewer). |
| 3 | `records.py check` passes on every record | **met** (at `9473165`) | `uv run org/tools/records.py check`: "checked: 0 finding(s), 71 superseded", exit 0. Each merge gate run reruns it, and so does CI on dev (22 of 22 green since 14:26Z). Recheck at the head on the day of the gate. |
| 4a | The scheduled tasks run, the watchdog included | **met** | Watchdog entries on dev: `642a709` (audit-missed), `43b2e0e` (17:40Z, inbox-stale and gate-pm-silent), `7595f6d` (18:40Z, inbox-incomplete). Stand-ups: 10 by 19:02Z (`c999d83`), the latest at `ee2137e`. Register audit: runs at about 13:38Z and 17:29Z (`c7ed8f2`, `7f4d6cd`). Reporting window: the step-back pack (IN-ACE-26). Sync: worklog line of 14:02:19Z. The job definitions are in `org/tools/scheduled/jobs/` (10 jobs). Not every job has run yet: for example the chief engineer's report, the clean rebuild and the weekly watch. Whether "run" means each has fired once is the ACE's reading. |
| 4b | The watchdog's kill test: S0/WP1a accepted with the kill test judged on the fixture, and run once live at the real thresholds with its wall-clock time recorded (WP1a stops the gate PM; an entry reaches the inbox) | **open: on WP1a** | The fixture test is in WP1a's R10, as revised by the ACE (register lines 36 and 37, `47a1187`). The live run was the real event: the gate PM was silent from 15:17Z, and IN-CE-6 was raised at 17:40Z, 2 h 23 min later against the 2 h limit. That is the ACE's call on `ace/wp1a-live-kill` (`c7603e5`), not yet on dev; it merges with WP1a's record. IN-CE-6 was closed citing it (`1fb0650`). It counts once WP1a is accepted. |
| 5 | The scheduled audit task dispatches every register audit; the delivery PM's bootstrap dispatch has ended | **met** (one confirmation due) | The bootstrap dispatch ended with the first scheduled run (worklog 264: "the delivery PM's bootstrap dispatch ends"). Runs 1 and 2 were dispatched by the scheduled task `glassbox-register-audit` (worklog 265 and 270). Since IN-ACE-34 (`cff72b9`), auditors write their own register lines (`by: auditor`). The next run is due about 23:30Z at the 6-hour cadence; it confirms the cadence holds without a hand. |
| 6 | S0/WP1b's probes recorded either way (sessions reaching each other, token counts, extra usage) | **met** | `ops/probes/P1-session-reach.md` (partial), `P2-token-counts.md` (partial), `P3-extra-usage.md` (yes) and `P4-watercooler.md`, accepted with WP1b (08:47:28Z). |
| 7 | Paid extra usage observable, or a named proxy recorded; if neither, `ops/state.md` says the spend alarm is not live | **met** | `ops/state.md`: "Spend alarm: live, through the app's usage tool in a session (the extraUsage amount spent, account level)". P3 is yes. Per-package spend is by session hours and per-turn token sums only. |

**Net:** 5 conditions are met (1, 3, 4a, 6, 7), and 5 waits only on its next scheduled run. Conditions 2 and 4b are open,
both on S0/WP1a's acceptance.

## The gate's note

- "Phase 1 never starts with the register or audit sampling done by hand (OD-24)." Audit sampling is scheduled (5). The
  register is written through `records.py append`. `records.py set` is still not built, so inbox edits and
  `gate_pm_stamp` are direct file edits, checked by `records.py check`. The ACE should judge whether that counts as "by
  hand".
- S0/WP17 (finish factoring the rules into data, T10, 13 points) is `proposed` in `ops/work-packages/S0/plan.yaml`. It
  is not a condition. It must land by the start of phase 1 or be deferred by a logged ACE call.
- S0/WP3 is phase 1's, due by M1.

## For the report to the chief engineer (not gate conditions)

- **The OD-30 host-Python guard and any project allowlist are inactive in desktop worktree sessions** until `main`
  carries `.claude/settings.json`, because those sessions read the main checkout's settings. The guard is merged to dev
  (`e8fa354`); merging dev into main is the chief engineer's act. The committed settings file is pinned to the one hook
  by `test_settings_json_has_exactly_the_one_hook`. That test refused the allowlist `a72de33` at the merge gate, so an
  allowlist in the committed file first needs a call on that test.
- **The limit breach** IN-ACE-39 (register line 85) is recorded as the ACE's breach and goes to the step-back.
- **Phase-0 rule changes under IN-ACE-9** are listed in `ops/briefs/phase-0-rule-changes.md`. Five of them have no
  recorded fresh review.
- **The pin-check hardening unit** (the wider U2b list from WP15's code review) is due before any release tag.
- **DIR-38** (testing cadence and granularity as tuned limits) goes to the org-trade-analyst at the step-back. Its data
  is in `ops/briefs/S0-step-back-window-1-dir38.md`.
