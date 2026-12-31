# The ACE's state

Kept current by the ACE (`org/PROTOCOL.md` §10), so that a restart or compaction resumes cleanly. Read with
`ops/driver-log.md` and `ops/decisions.yaml`.

- **Now:** Mission 1 on the branch `mission/1` (snapshot `eef822c`, then the layout change into product, `org/`
  and `ops/`), decided through OD-24 and DIR-32; awaiting the chief engineer's walkthrough and merge (OD-1).
- **Open calls:** none.
- **Watching:** the consultants' findings are adopted or answered (OD-12, OD-20 to OD-23); nothing pending.
- **Alarms held:** none.
- **Risks held:** RK-4, RK-6, RK-11, RK-13 (`ops/risks.yaml`).
- **Day one, after the merge** (`org/PROTOCOL.md` §1, bootstrap):
  1. create `dev` from `main`; write the first worklog line (`note: manual`);
  2. start S0's gate PM and delivery PM (`.claude/agents/pm.md`), each in its own worktree;
  3. the delivery PM runs S0/WP1 (front-door review, subsystem folders, scheduled tasks, session and token checks) and
     S0/WP2 (`records.py` core) and S0/WP15 (CI, pins); until they land, every tool step is manual;
  4. set `tokens_per_window_max` from the first measured window;
  5. accept phase 0 against its gate (`org/PROTOCOL.md` §8), then let phase 1 begin.
- **Never waits on him:** his gates (M1 to M3, mission changes, outward acts) are asked once with a brief, listed
  in each of his reports until answered, and work continues around them (OD-19).

## Queue

Items the gate PM has queued for the ACE's next look, oldest first (`org/PROTOCOL.md` §10, The ACE's inbox). Empty
until the mission merges.
