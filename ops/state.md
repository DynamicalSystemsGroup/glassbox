# The ACE's state

Kept current by the ACE (`org/PROTOCOL.md` §10), so that a restart or compaction resumes cleanly. Read with
`ops/driver-log.md` and `ops/decisions.yaml`.

- **Now:** phase 0 accepted (gate:phase-0-accepted, 2027-01-01). All six phase-0 packages accepted (S0/WP1a, WP1b, WP2a, WP2b, WP2c, WP15). Next: the step-back with the org-trade-analyst (IN-ACE-26, DIR-38, DIR-39), then the phase-0 report to the chief engineer; phase 1 starts on his nod. S0/WP17 deferred into phase 1, due by M1.
- **Cadences:** scheduled, not by hand. The bootstrap's by-hand dispatch has ended: the last stand-up by hand was 08:29Z on 2026-12-31, and the scheduled tasks have run every cadence since (in auto permission mode from about 13:40Z). The scheduled register-audit task dispatches every register audit (run 1 at 13:20Z, run 2 at 17:12Z), and auditors write their own register entries (IN-ACE-34).
- **Settings:** `.claude/settings.json` (the OD-30 hook, the read-only allowlist) is on `dev` only. Desktop worktree sessions read the main checkout's settings, so neither is active until `main` carries it.
- **Open calls:** none.
- **Watching:** the consultants' findings are adopted or answered (OD-12, OD-20 to OD-24, OD-26, OD-27); nothing pending.
- **Alarms held:** none.
- **Spend alarm:** live, through the app's usage tool in a session (the `extraUsage` amount spent, account level). It is
  read by a session that holds the tool, not by a scheduled shell task; a missed reading is recorded as missed;
  per-package spend is by session hours and per-turn token sums only (probe P3, S0/WP1b accepted).
- **Watercooler:** off until probe P4 is run and answers yes; P4 is `no: not run`, since starting sessions is not
  permitted (S0/WP1b). P1 and P2 are `partial` and P3 is `yes`; none blocks the spend alarm.
- **Risks held:** RK-4, RK-6, RK-11, RK-12, RK-13, RK-14, RK-15 (`ops/risks.yaml`).
- **Day one, after the merge** (`org/PROTOCOL.md` §1, bootstrap; every tool step manual and logged `note: manual`
  until S0/WP2a lands):
  1. the ACE starts S0's gate PM and delivery PM (`.claude/agents/pm.md`), each in its own worktree; the gate PM
     opens `ops/inbox/ACE.yaml` and runs the cadences by hand until S0/WP1a's scheduled tasks exist;
  2. the delivery PM scopes S0/WP1a, WP1b, WP2a, WP2b and WP15; the ACE approves each (S0's work is its own gate), recorded in the
     register by hand;
  3. S0/WP1a creates `dev` from `main` and writes the first worklog line, reviews the front doors, makes the subsystem
     folders and the scheduled tasks (the watchdog included); S0/WP1b runs the probes (sessions, token counts, extra
     usage); S0/WP2a (`records.py` check and append), WP2b (merge-lock, sample) and WP15 (CI, pins) follow WP2a;
     S0/WP17 follows WP2a; S0/WP3 (phase 1) is due by M1;
  4. spend is guidance, not a cap (DIR-35): the ACE sets `tokens_per_window_guide` from the first measured window;
     work slows only if paid extra usage recurs;
  5. the ACE accepts phase 0 against `gate:phase-0-accepted` (`org/gates.yaml`, `named_gates`), then phase 1 begins.
- **Never waits on him:** his gates (M1 to M3, mission changes, releases, outward acts) sit in his inbox
  (`ops/inbox/chief-engineer.yaml`), asked once with a brief, listed by age at the top of each of his reports until
  answered, and work continues around them (OD-19, DIR-34).
