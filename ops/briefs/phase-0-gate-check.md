# Phase-0 gate check (draft for the ACE)

Drafted by S0's gate PM at the ACE's request, against `org/gates.yaml` gate `phase-0-accepted` (held by the ACE), on
`origin/dev` at `98395da`, 2027-01-01 about 00:35Z (first drafted at `9473165`, 22:30Z; final wording 2027-01-01 about 01:45Z). **A draft, not a decision:** the ACE holds this gate and judges it.
Each condition below is marked met or open, with the commit or record that shows it.

## Conditions (`all_of`)

| # | Condition | State | Evidence |
|---|---|---|---|
| 1 | dev exists and is protected by convention | **met** | `origin/dev` exists. Every merge into dev goes through `org/tools/merge_gate.py` (PROTOCOL §12, rewritten at `6767846`; merge procedure switch `41b0d54`). The gate refuses `--base main` and pushes only with all five checks green while the lock token is held. Today it refused at least two red runs (the delivery PM's 12:52Z run, and `a72de33` at 21:30Z). The convention is not enforced by host-side branch protection: repository settings are the chief engineer's. |
| 2 | D-1's and D-2's phase-0 parts accepted: S0/WP1a, WP1b, WP2a, WP2b, WP2c and WP15 | **open: WP1a, recommended accept** | Accepted, in `ops/logs/register.jsonl`: WP2a at 06:04:50Z, WP2c at 08:29:07Z, WP1b at 08:47:28Z, WP2b at 12:43:01Z (`aaca344`), WP15 at 22:03:45Z (`9473165`; reports `2610cd2`). WP1a: record at `98395da`; acceptance reports `045d3c4` (acceptance-reviewer: accept with worklog-closed open; T8 code-reviewer: pass with stated limits); the watchdog fix unit `ad26863` reviewed (pass, `ops/briefs/S0-WP1a-fix-unit-review.md`). Open until the ACE's decision and, by the ACE's direction, one OK watchdog run on the fixed code. Register-audit run 3 (IN-ACE-49) questions accepting over an item left `unmet` (PROTOCOL section 8 step 4); WP1a's one unmet item, worklog-closed, wants only the accepted line the decision itself triggers. |
| 3 | `records.py check` passes on every record | **met** (at `98395da`) | `uv run org/tools/records.py check`: 0 findings, exit 0; rerun by every merge gate run and CI on dev (all green). Recheck at the head on the gate's day. |
| 4a | The scheduled tasks run, the watchdog included | **met** | Watchdog entries on dev: `642a709` (audit-missed), `43b2e0e` (17:40Z, inbox-stale and gate-pm-silent), `7595f6d` (18:40Z, inbox-incomplete). Stand-ups: 10 by 19:02Z (`c999d83`), the latest at `ee2137e`. Register audit: runs at about 13:38Z and 17:29Z (`c7ed8f2`, `7f4d6cd`). Reporting window: the step-back pack (IN-ACE-26). Sync: worklog line of 14:02:19Z. The job definitions are in `org/tools/scheduled/jobs/` (10 jobs). Not every job has run yet: for example the chief engineer's report, the clean rebuild and the weekly watch. Whether "run" means each has fired once is the ACE's reading. |
| 4b | The watchdog's kill test: S0/WP1a accepted with the kill test judged on the fixture, and run once live at the real thresholds with its wall-clock time recorded (WP1a stops the gate PM; an entry reaches the inbox) | **met once WP1a is accepted** | Fixture: WP1a R9 and D7 (the T8 code review confirms the fixture enters the same `main()`, check, upsert and write path as the live run). Live: the real event, the gate PM silent from 15:17:25Z, IN-CE-6 raised 17:40:02Z (2 h 22 min 37 s against the 2 h limit), the ACE's call `c7603e5`, merged with WP1a's record (`3d38eb7`); IN-CE-6 closed citing it (`1fb0650`). Not shown in the repository: the live desktop notification (only the fixture shows that path). |
| 5 | The scheduled audit task dispatches every register audit; the delivery PM's bootstrap dispatch has ended | **met** | Bootstrap ended with the first scheduled run (worklog 264). Runs 1, 2 and 3 dispatched by the scheduled task `glassbox-register-audit` (worklog 265, 270, 281; run 3 at `13db325`, 12 auditor lines, 8 exceptions filed as IN-ACE-44 to 51), on the 6-hour cadence without a hand. |
| 6 | S0/WP1b's probes recorded either way (sessions reaching each other, token counts, extra usage) | **met** | `ops/probes/P1-session-reach.md` (partial), `P2-token-counts.md` (partial), `P3-extra-usage.md` (yes) and `P4-watercooler.md`, accepted with WP1b (08:47:28Z). |
| 7 | Paid extra usage observable, or a named proxy recorded; if neither, `ops/state.md` says the spend alarm is not live | **met** | `ops/state.md`: "Spend alarm: live, through the app's usage tool in a session (the extraUsage amount spent, account level)". P3 is yes. Per-package spend is by session hours and per-turn token sums only. |

**Net:** 6 conditions are met (1, 3, 4a, 5, 6, 7). Conditions 2 and 4b turn on S0/WP1a's acceptance, which the gate PM
recommends, pending one OK watchdog run on the fixed code (the first such run is due about 01:45Z: the 00:45Z
run still had the old code, because the watchdog fast-forwards after it runs).

## The gate's note

- "Phase 1 never starts with the register or audit sampling done by hand (OD-24)." Audit sampling is scheduled (5). The
  register is written through `records.py append`. `records.py set` is still not built, so inbox edits and
  `gate_pm_stamp` are direct file edits, checked by `records.py check`. The ACE should judge whether that counts as "by
  hand".
- S0/WP17 (finish factoring the rules into data, T10, 13 points) is `proposed` in `ops/work-packages/S0/plan.yaml`. It
  is not a condition. It must land by the start of phase 1 or be deferred by a logged ACE call.
- S0/WP3 is phase 1's, due by M1.

## For the report to the chief engineer (not gate conditions)

- **Found and fixed: the watchdog failed on merge-lock contention.** It took the lock without waiting, so its runs at
  21:40:12Z, 22:42:14Z and 23:44:19Z failed while a merge gate run or an append held it, and its heartbeat stood at
  20:40:11Z for hours while work moved: the dead-man check was blind exactly when it mattered, and nothing alarmed
  beyond its failures log. Found by S0's gate PM from the WP1a acceptance review; the ACE called it a defect
  (`664ac7c`). Fixed under WP1a by `ad26863`: a bounded 25-minute wait for the lock, a stale-heartbeat alarm from the
  scheduled stand-up when the heartbeat is older than 2 h, and the commit-order test pinned to its clock. Reviewed
  fresh: pass, three low items (the failure path can wait a second 25 minutes; a lock test hangs rather than fails
  without the bound; a future-dated heartbeat reads fresh), and a fourth found in the first run after the merge: the
  watchdog runs the code it has and only then fast-forwards, so a fix reaches it one run late. All four go to the
  hardening unit after phase 0.
- **DIR-38 and DIR-39 go to the org-trade-analyst at the step-back:** testing cadence and granularity as tuned limits,
  and work moving on events with schedules as the backstop. The brief, with the limit question of IN-ACE-39 and the
  watchdog gap, is `ops/briefs/S0-step-back-phase-0-analyst.md`.
- **Register-audit runs 1 to 3** gave 25 exceptions in all. Each is triaged, and the office closed those it could.
  The ACE's calls extend IN-ACE-28 to every approval and acceptance that lacked a specialist review (register lines
  64, 81 and 107), and record fresh reviews after merge for the py312 unit and the two section 6 units.

- **The OD-30 host-Python guard and the project allowlist are inactive in desktop worktree sessions** until `main`
  carries `.claude/settings.json`, because those sessions read the main checkout's settings. The guard is on dev
  (`e8fa354`); merging dev into main is the chief engineer's act. The settings test now admits a `permissions.allow` of
  exact entries beside the one hook, with no wildcard over an interpreter, shell or runner (`a256ae9`, stricter helper
  `7c97473`). The allowlist on dev holds 22 exact read-only entries (`3c0d7f2`, then the union with the ACE's five at
  `08b6bd3`, both approved by the chief engineer). Exact entries are admitted by design, so every allowlist change
  needs a reviewer.
- **The limit breach** IN-ACE-39 (register line 85) is recorded as the ACE's breach and goes to the step-back.
- **Phase-0 rule changes under IN-ACE-9** are listed in `ops/briefs/phase-0-rule-changes.md`. Five of them have no
  recorded fresh review.
- **The pin-check hardening unit** (the wider U2b list from WP15's code review) is due before any release tag.
- **DIR-38** (testing cadence and granularity as tuned limits) goes to the org-trade-analyst at the step-back. Its data
  is in `ops/briefs/S0-step-back-window-1-dir38.md`.
