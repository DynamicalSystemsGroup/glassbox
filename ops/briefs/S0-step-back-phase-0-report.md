# Phase-0 step-back: org-trade-analyst report

For the ACE (IN-ACE-26). Proposals only; the ACE decides by a logged call that cites this file (PROTOCOL §14). Data:
`ops/briefs/S0-step-back-window-1-dir38.md` (12 green gate runs, 2026-12-31 12:43Z to 21:46Z), `ops/logs/register.jsonl`,
`ops/limits.yaml` history, and three timings I took on this worktree (below). Times UTC.

## Recommendations

1. **Tier the merge gate by path, and leave the rest of the testing layers as they are (DIR-38).** Add a `testing:` block
   to `ops/limits.yaml`. Unclassified paths run the full tier, so a new directory fails safe.
2. **Do not build the notifying lock queue yet. Tier first, measure waits for one window, then build it.** If built, make it
   a FIFO that coalesces queued branches into one run (`merge_gate.py` already takes several branches).
3. **IN-ACE-39: keep the value 2, make the definition explicit, and add a second key for delivered packages.**
4. **Watchdog: no cadence change. Promote its hard-coded 25-minute wait to a key, with an ordering check, and add a
   heartbeat check to the merge gate.**
5. **Do not lower `merge_lock_ttl_minutes` after tiering.** The full tier still holds the lock about 7.7 minutes. Lowering
   it would be the first opposite retune of that limit.

## 1. DIR-38: the tiering

**Measured today.** The five checks take, run alone on this worktree: ruff check 1 s, ruff format 0 s, records-check 3 s,
scheduled-pytest 45 s, main pytest 417 s (1513 tests, 6 min 57 s). They sum to 7.7 minutes, equal to the median gate hold
(7.7 min, 7.3 to 8.6, dir38 brief section 1). So the lock is held by the checks and nothing else, and the main suite is 90
percent of it. The slowest test takes 7.7 s and the median test about 0.28 s, so it is a long tail of many tests, many of
them `test_real_*` runs over the real tree. The suite is single-process on a 10-core machine. Hold barely grows with test
count (7.4 min at 1153 tests, 7.5 at 1350), so the fixed cost of subprocess and tree walks dominates.
**CI on dev** (`gh run list`, 25 runs): median about 5.3 min wall, 23 of 25 success, none red today on a change the gate
had passed (the dir38 brief counts 22 of 22 green since 14:26Z).

**Where defects were caught** (dir38 brief section 3): unit fresh reviews, 13 units; merge gate, 2 (a `records.py check`
rule, rule-change-unlogged on `limits.schema.yaml`; and the OD-30 guard test on `.claude/settings.json`, a72de33); CI on
dev, 0; audit, the record and process defects the gate cannot see. The two red merges (12eec4b, 2a6fba9) predate
`merge_gate.py`.

**Proposed keys** (new top-level block):

```yaml
testing:
  unit_review: touched          # the unit's tests and ruff on touched paths, run by the builder and rerun by the fresh reviewer
  merge_gate_tiers:             # by the paths a diff touches; the highest tier touched wins; an unlisted path is full
    records:                    # ops/logs, ops/inbox, ops/briefs, ops/trades, ops/records, ops/work-packages
      checks: [ruff-check, ruff-format, records-check]
    scheduled:                  # org/tools/scheduled/**
      checks: [ruff-check, ruff-format, records-check, scheduled-pytest]
    full:                       # everything else, .claude/**, org/**, ops/limits.yaml, ops/decisions.yaml, build, .github
      checks: all five
  merge_gate_pytest_workers: 1  # 1 now; try 4 before narrowing the full tier (untested here)
  ci_on_dev: full, both architectures, every push   # unchanged; the backstop for the gate's narrowing
  full_suite_schedule: every 6 hours                # on dev's head, folded into cadence.clean_rebuild; catches tier escapes
  pre_release: full, clean rebuild, pin and link checks, acceptance reports
```

Tier names and paths must be defined once, beside `CHECKS` in `org/tools/merge_gate.py` (the place the five checks are
written down, WP2b-R11), reading these keys.

**What it saves.** All 12 measured runs were records-only. Their hold falls from about 7.7 min to about 5 s of checks plus
git time, and the scheduled tier to about 0.9 min. That is about 90 of the 93 lock-minutes the gate PM's runs held
between 12:43Z and 21:46Z (about 17 percent of that span), before counting the delivery PM's and the scheduled jobs' holds,
which the brief did not record. The observed waits (median 5 min, maximum 14) are queue time behind other holders' holds,
so they shrink with the holds; I cannot say by how much without the other holders' logs.

**What it risks.** Of today's two gate catches, the first is made by records-check (in tier records) and the second only by
a guard test, which is why `.claude/**` and `org/**` are full: had a72de33 been classed records-only, the gate would have
missed it, and CI would have caught it after the push. Under this map no known catch is lost. What is not known: whether a
records-only diff can break a `test_real_*` test (they check the real tree, so a malformed record can fail them). The
catch would move to CI, 5 minutes after the push, and to the 6-hourly full run. The cost of an escape is a red dev for up
to one CI run, against the `dev_red_hours` 0.25 alarm, which a 5-minute CI run can just meet.
Parallel workers cut the full tier without narrowing coverage and should be tried first for code diffs.

**Not fitted.** I ran no tradespace fit. There are 12 rows, every one of one tier, with hold varying 5 percent and wait
varying with arrivals rather than with any setting; no option was evaluated. A fit would report exponents from noise. The
trade is a trilemma by construction: gate hold (and the waits behind it), escaped defects (rework and red dev), and audit
load (`merged_unit_sample_rate` is the checking that covers what the gate skips). It is **high-dimensional**. Tune it as a
whole: a change to the tier map should come with a look at the audit sample rate and `dev_red_hours`, not one at a time.
Window 2 gives the data: per tier, hold, wait, escapes found by CI or the scheduled run.

## 2. DIR-39: events, not waits

| Wait seen | Kind today | Event available | Keep a schedule? |
|---|---|---|---|
| Gate PM idle 15:39Z to 20:32Z, no wake set | a missing wake | the ACE's inbox item appended; the idle notice | yes: watchdog gate-pm-silent (17:40Z), as designed |
| ACE and PMs on timed checks of the watchdog run (00:50Z, 01:50Z) | timer | the heartbeat file changing | no; the ACE already moved to a watcher |
| `merge_gate.py --wait` polling | poll | the lock file released | TTL as backstop |
| Acceptance on clock-bound evidence (0.5 h to 10 h) | timer | the evidence file or the run it waits on appearing, a register-audit run finishing | the 6-hourly audit as backstop |
| `clean_rebuild` every 6 h, `running_skeleton` every 2 h | drivers | a push to dev (CI already runs on every one) | yes, as backstop only |
| `register_audit` every 6 h | driver | N merges or register lines appended since the last run | yes |

Cadences by role. Backstops (keep): `watchdog`, `standup`, `clean_rebuild`, `running_skeleton`, `register_audit`, and
`watch` (the outside world emits no event). Drivers that should move to an event with the schedule behind them:
`sync`, `running_skeleton`, and acceptance. `watercooler` is a driver by design. The watchdog cannot become an
event: a dead process emits nothing, so it stays a timer.

**The lock as a notifying queue.** Not now. Hold is the cause of queueing (the longest waits, 14 min at 15:17Z, were behind
full holds), so tiering removes most of what the queue would manage. When built, the queue is a FIFO of tickets with three
properties: the releaser wakes the next waiter, the TTL remains the backstop, and the next holder takes all queued branches
in one run (one suite per N branches). It needs a short-hold lane for the watchdog. Trigger for building it: window-2
median wait above `gates.latency_target_hours` after tiering.

## 3. IN-ACE-39: the in-flight limit

The breach came from an unlogged reading, not from a value that was wrong. The value never changed in `limits.yaml`
history, yet its effective meaning moved three times: line 50 (excluded delivered packages, temporary), the audit exception
at line 74 (counted them again, found 3 over 2), and 6eec35b made it standing. That is a **shadow retune cycle**: the limit
moved up and down without a history entry. Evidence on value: no defect is attributable to the three counted; the one
consequence was bookkeeping (WP1a with no delivered line). Delivered packages hold no agents, and they cost acceptance
attention. If counted, with waits up to 10 h in an 11 h window, the limit would serialize a subsystem behind the clock. The
resource really bound is `agents_per_subsystem` (4) plus the lock.

Recommendation: define it, compute it, cap the waiting separately.

```yaml
concurrency:
  work_packages_in_flight_per_subsystem: 2        # unchanged; counts started and not yet delivered
  work_packages_awaiting_acceptance_per_subsystem: 3   # delivered, not accepted or returned; new key
  # computed from the worklog (started, delivered, accepted, returned lines), never by reading; a delivered line missing is a count of in flight
```

Three is an estimate from today's peak of about 3, not a fit. The pair trades against acceptance wait (shortened by
event-triggered acceptance, recommendation 2's table) and merge contention: four or more contenders, so retune together.

## 4. The watchdog gap

- Lock wait: `LOCK_WAIT_SECONDS` 1500 is hard-coded, and must stay above `merge_lock_ttl_minutes` (20) and below
  `cadence.watchdog` (60). Make it `time_boxes.watchdog_lock_wait_minutes: 25`, with a records rule that ttl < wait < period.
  Moving the TTL then cannot silently break the watchdog. The fix-unit review (finding 1) found a second 25-minute wait on
  the failure path: a hardening item, not a limit.
- Detection: a stale heartbeat is caught by the stand-up every 2 h, so the worst case is the 2-period threshold plus a
  stand-up interval (up to about 4 h, and the beat stood stale more than 4 h). The merge gate holds the lock on every
  merge, so have it check heartbeat age and write the alarm. That is an event, costs nothing, and needs no new limit.
- The fix reaching the watchdog a run late (it runs its code, then fast-forwards) is ordering in the tool, not a limit.
  Put it on the hardening unit. Future-dated heartbeats reading as fresh likewise (review finding 3).
- No change to `cadence.watchdog` (hourly). Tiering removes most of the contention that starved it.

## Cycle and dimension watch

- **Shadow cycle**: `work_packages_in_flight_per_subsystem` (section 3).
- **Predicted cycle**: `merge_lock_ttl_minutes` (10 to 20 at 10:51Z) against tiering. A 0.2-min records tier invites a cut
  back to 10; the full tier still needs 20. The TTL is also pinned by the watchdog's wait.
- **Pair to tune together**: `unit_target_hours` and `work_package_max_points` (window-1 study), and the new
  gate-tier map with `merged_unit_sample_rate` and `dev_red_hours`.
- **High-dimensional now**: the gate tier trade (three metrics) and the in-flight trade (four). No one-at-a-time retune.

## Limits of this study

One day, one subsystem, 12 gate runs of one kind. Other holders' holds are not in the data. Escape rates per tier are
unmeasured. I ran the records, ruff, scheduled and main suites once each on this worktree at 2ac45ba; I
did not test parallel workers. One JSON parse of `gh` output used the host's `python3`, against the uv-only rule; it read
nothing from the repository and changed nothing.
