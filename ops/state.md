# The ACE's state

Kept current by the ACE (`org/PROTOCOL.md` §10), so that a restart or compaction resumes cleanly. Read with
`ops/driver-log.md` and `ops/decisions.yaml`.

- **Now:** Mission 1 on the branch `mission/1` (snapshot `eef822c`, then the layout change into product, `org/`
  and `ops/`), decided through OD-25 and DIR-35; awaiting the chief engineer's walkthrough and merge (OD-1).
- **Open calls:** none.
- **Watching:** the consultants' findings are adopted or answered (OD-12, OD-20 to OD-24); nothing pending.
- **Alarms held:** none.
- **Risks held:** RK-4, RK-6, RK-11, RK-13 (`ops/risks.yaml`).
- **Day one, after the merge** (`org/PROTOCOL.md` §1, bootstrap; every tool step manual and logged `note: manual`
  until S0/WP2 lands):
  1. the ACE starts S0's gate PM and delivery PM (`.claude/agents/pm.md`), each in its own worktree; the gate PM
     opens `ops/inbox/ACE.yaml` and runs the cadences by hand until S0/WP1's scheduled tasks exist;
  2. the delivery PM scopes S0/WP1, WP2 and WP15; the ACE approves each (S0's work is its own gate), recorded in the
     register by hand;
  3. S0/WP1 creates `dev` from `main` and writes the first worklog line, reviews the front doors, makes the subsystem
     folders and scheduled tasks, and checks sessions and token counts; then S0/WP2 (`records.py` core) and S0/WP15
     (CI, pins); S0/WP3 and WP17 follow WP2;
  4. spend is guidance, not a cap (DIR-35): the ACE sets `tokens_per_window_guide` from the first measured window;
     work slows only if paid extra usage recurs;
  5. the ACE accepts phase 0 against `gate:phase-0-accepted` (`org/gates.yaml`, `named_gates`), then phase 1 begins.
- **Never waits on him:** his gates (M1 to M3, mission changes, releases, outward acts) sit in his inbox
  (`ops/inbox/chief-engineer.yaml`), asked once with a brief, listed by age at the top of each of his reports until
  answered, and work continues around them (OD-19, DIR-34).
