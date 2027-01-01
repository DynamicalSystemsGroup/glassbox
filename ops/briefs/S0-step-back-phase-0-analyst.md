# Phase-0 step-back: brief for the org-trade-analyst

Prepared by S0's gate PM at the ACE's direction, for the org-trade-analyst's study at the phase-0 step-back (step-back
pack IN-ACE-26). This is a brief, not a decision. The analyst proposes, and the ACE decides by a logged call
(PROTOCOL §14). It gathers four questions in one place. The measured data for the first is in
`ops/briefs/S0-step-back-window-1-dir38.md`, and the window-1 pack is `ops/briefs/S0-step-back-window-1.md`.

## 1. DIR-38: testing cadence and granularity as ACE-tuned limits

- **The direction.** Which tests run where and when (at the unit's review, at the merge gate under the lock, in CI
  after each push, on a schedule, before a release) becomes keys in `ops/limits.yaml`, each with a history entry.
- **What the data shows.**
  - Each merge gate run held the lock for about 7.7 minutes, whatever the change. Records-only changes paid the full
    main suite, which has grown to about 1500 tests.
  - Waits behind other holders ran from 0 to 14 minutes.
  - CI on dev was green on every run and caught nothing the gate had not already passed.
  - The units' fresh reviews caught most code defects. The gate caught two. The register audit caught the record and
    process defects the other layers cannot see.
- **Questions for the analyst.**
  - Which checks can be tiered by the paths a diff touches? For example, a records-only diff could run
    `records.py check` alone.
  - What does each tier save in lock time, and what does it risk in defects that escape? The cost of today's misses is
    in the DIR-38 brief, section 3.

## 2. DIR-39: work moves on events, not on waits; schedules are the backstop

- **The direction** (`ops/decisions.yaml`, 2027-01-01). Work that does not depend on an awaited result goes ahead at once.
  Only the step that needs the result waits, and it waits on the event itself (a file changing, a run finishing, a
  merge landing), not on a timer. Scheduled tasks stay as the backstop.
- **Timer-driven waits seen in phase 0.**
  - The gate PM was idle from 15:39Z to 20:32Z with no wake set. The watchdog's gate-pm-silent check at 17:40Z was the
    only thing that noticed.
  - The ACE and both PMs waited on timed checks of the watchdog's next run, at 00:50Z and 01:50Z. The ACE then moved to
    an event watcher.
  - Background merge gate runs waited on the lock by polling with `--wait`, with no queue and no notice to the waiter.
  - Acceptances waited on clock-bound evidence: the live kill test and the register audit's 6-hour cadence.
- **Events already available to trigger steps.**
  - A push to `dev`: every merge lands as one.
  - A CI run finishing.
  - The watchdog's heartbeat file changing.
  - A session going idle: the app's idle notice.
  - An inbox item appended.
- **Questions for the analyst.**
  - For each cadence in `ops/limits.yaml`, is it a backstop or a driver?
  - Which waits can move onto an event?
  - What would the merge lock look like as a queue that notifies the next holder?

## 3. The in-flight limit (IN-ACE-39, IN-ACE-47)

The ACE recorded a breach of `work_packages_in_flight_per_subsystem` (2) at register line 85. A temporary reading, which
did not count a package delivered and waiting only on acceptance, stayed in use after its end condition. The question is
whether the limit should count delivered packages, and at what value. Acceptance waits ran from about 0.5 to 10 hours,
because the evidence is bound to the clock. This ties to question 2: an acceptance that triggers on its evidence event
shortens the wait the limit is counting.

## 4. The watchdog gap, found and fixed

- **The failure.** The watchdog took the merge lock without waiting. Its runs at 21:40Z, 22:42Z, 23:44Z and 00:45Z
  failed while a merge gate run or an append held the lock. Its heartbeat stood at 20:40:11Z for more than four hours
  while work moved, and nothing alarmed beyond its own failures log.
- **The fix** (`ad26863`, under WP1a, reviewed fresh with a pass).
  - A bounded 25-minute wait for the lock.
  - A stale-heartbeat alarm from the scheduled stand-up when the heartbeat is more than 2 hours old.
  - Its commit test pinned to its own clock.
- **Still open, for the hardening unit after phase 0.**
  - The failure path can wait a second 25 minutes.
  - A lock test hangs rather than fails without the bound.
  - A future-dated heartbeat reads as fresh.
  - The watchdog runs the code it has and only then fast-forwards, so a fix reaches it one run late. The 00:45Z run
    still had the old code.
- **Links to questions 1 and 2.**
  - The watchdog's contention is a direct cost of long lock holds (question 1).
  - A stale heartbeat is an event that no one was listening for (question 2).
