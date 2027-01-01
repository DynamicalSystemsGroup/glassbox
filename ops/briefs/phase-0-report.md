# Phase 0 report to the chief engineer

From the ACE, 2027-01-01. Phase 0 is accepted (`gate:phase-0-accepted`, register line 113). Phase 1 starts on your nod
to this report, not before. Four questions for you are at the end.

## 1. What phase 0 delivered

- **Six packages accepted:** S0/WP1a (the front doors, folders, scheduled tasks, watchdog), WP1b (the probes), WP2a
  and WP2c (the records tool: `check`, `append`, its rules), WP2b (the merge lock, sampling, the merge gate), and WP15
  (CI on arm64 and amd64, and the pins). Each was accepted on a fresh acceptance review plus a specialist review.
  WP15 was accepted with stated limits (realized 6 against 8).
- **The machinery runs without a hand:** every merge to `dev` goes through `merge_gate.py` (five checks under the
  lock). The scheduled jobs (stand-up, sync, reporting window, register audit, watch) run in auto mode, and the
  watchdog runs hourly through launchd. Three register audits ran and dispatched fresh auditors. CI on `dev` is green
  on both architectures.
- **A fresh agent keeps the rules unprompted.** After the rules of PROTOCOL §6 moved into AGENTS.md (which every
  session loads), a reviewer with a real brief asked nothing and kept every rule. WP1a's R4 probe showed this.
- **Spend alarm:** live, read through the app's usage tool.

## 2. Found and fixed along the way

- **The watchdog was blind while work moved.** It gave up on the merge lock at once, so it failed for about five
  hours in the evening while merges ran back to back. Fixed (`ad26863`): it waits up to 25 minutes for the lock, and
  the stand-up alarms if the watchdog misses two hours. Both halves have now run for real: the alarm at 01:01Z, and a
  clean run at 01:46Z. Also, a fix reaches the watchdog one run late, because it updates itself after it runs.
- **The Python guard and the allowlist are not live yet.** The app's worktree sessions read settings from your main
  checkout, and `main` has no `.claude/settings.json`. Both take effect when you merge `dev` into `main`.
- **The register audits found 25 record-keeping gaps, all today's.** Mostly these were approvals that didn't cite
  their review. Each is closed by a correcting call or a fresh review after merge, and none changed a decision.

## 3. Rule changes made inside phase 0

These were made under IN-ACE-9: changes to rule files inside approved S0 scopes. The full list is
`ops/briefs/phase-0-rule-changes.md`: 15 changes to `org/` files and 7 to the records tools' behaviour. Four small
ones (#6, #7, #9, #10) get a fresh review before phase 1 starts; the rest are reviewed.

My own breach: from 06:04Z I applied an unlogged reading of the in-flight limit (IN-ACE-39). It is recorded, and the
step-back answers it (below).

## 4. The step-back's proposals (`ops/briefs/S0-step-back-phase-0-report.md`)

- **Tests (DIR-38).** The full suite is about 90% of each 7.7-minute merge hold. The proposal is three gate tiers by
  path: records-only (about 5 seconds), scheduled, and full. Rule files, `.claude/` and anything unlisted stay full,
  and CI stays as the backstop. Neither of today's two real catches would be lost. Trying parallel test workers comes
  first.
- **Events (DIR-39).** Lock waiters, acceptances and the rebuild move to events. The watchdog, audit, stand-up and
  watch stay on schedules as the backstop. The merge gate checks the watchdog's heartbeat on every merge. No notifying
  lock queue yet; tiering removes most of the need.
- **The in-flight limit.** It stays at 2, defined as started and not yet delivered, counted from the worklog. A new
  limit of 3 awaiting acceptance per subsystem. The analyst flags a cycle in how the limit was read, and warns against
  cutting the merge-lock timeout from 20.
- **The watchdog's lock wait** becomes a limit, with its timeout, wait and period kept in order.

I would apply these as logged calls at the start of phase 1, with the test tiering as the first unit.

## 5. Phase 1 plan

Phase 1 is design, not code. Its outputs are the subsystem decomposition and capability map, the interface contracts
with fakes, a trade study per phase-1 item, the integration test plan, the walking skeleton (throwaway), the user test
cards, and the documentation site's skeleton. It ends at M1, your design review, taken in tranches.

- **First window:** S0's two PMs only. The work is WP4a (confirm the decomposition and capability map), WP5 (the Lean
  ecosystem scout, with DIR-37's look at the dimensional-calculus repository), WP7 (the walking skeleton spike), WP3
  (revise the agent library), and the test-tiering unit.
- **Then:** once WP4a confirms the decomposition, the subsystem PMs start on the critical path first, up to
  `pm_sessions: 6` at once (four beyond S0's two). Each scopes its subsystem, and the scopes reach you in tranches.
- **Deferred into phase 1:** WP17 (the rest of the rules as data), due by M1.

**Spend.** Your plan's weekly limit for all models is at 57%, and it resets on 2027-01-04 at 01:00Z. Extra usage so far
is 0 against the 500-credit monthly limit. Phase 0 ran two PMs plus reviewers for about a day. Four more PMs would use
the remaining 43% before the reset. Extra usage is enabled, and under DIR-35 spend is guidance and not a cap.

## Questions for you

1. Start phase 1?
2. Pacing until Monday's reset: run the first window with S0's two PMs only and add subsystem PMs after the reset
   (my pick), or start them as soon as WP4a confirms the decomposition and let extra usage cover the gap?
3. Apply the step-back's proposals as above?
4. Merge `dev` into `main` when you're ready? That turns on the Python guard and the allowlist, and gives the scheduled
   jobs the day's fixes.
