# T8 review of the WP1a watchdog fix unit (merged as ad26863)

Reviewed on a scratch clone of dev (045d3c4), checked out at ad26863 and adb4d6b. The clone itself was not touched. Commands used `UV_PYTHON_PREFERENCE=only-managed` throughout, or the gate's own `env -u` form for the scheduled suite.

## Verdict: PASS, with three low-severity items and one note. None blocks acceptance.

## Results
- Tests first. At adb4d6b (tests only) the scheduled suite gives 10 failed, 70 passed. The 10 are the 6 heartbeat tests, the 3 lock-wait tests and the new test_git clock test. The lock-wait tests fail with `AttributeError: no attribute LOCK_WAIT_SECONDS`. At ad26863 the suite gives 80 passed, exit 0. It is run exactly as the scheduled-pytest entry of org/tools/merge_gate.py CHECKS runs it.
- `ruff check org/tools` exits 0. `ruff format --check org/tools` exits 0 (86 files formatted). `uv lock --check --script org/tools/scheduled/watchdog.py` exits 0. No new dependency was added.
- LOCK_NAME and LOCK_NOT_HOLDER are gone from watchdog.py. The only remaining LOCK_NAME is records_lock's own, which is the owner's.
- Planted defects in the scratch copy. Each one was restored afterwards.
  - Dropped the bound (`if False:` for the deadline test): the lock test hangs. My external 120 s alarm killed it (exit 142). No clean assertion failure, see finding 2.
  - Age comparison flipped (`<=` to `>=`): test_a_fresh_heartbeat_writes_nothing fails.
  - Threshold cut from 2 periods to 1: the same test fails, since its heartbeat is 2 periods minus 0.1 h old.
  - `--now` dropped from the commit (`COMMIT_DATE = None`): test_the_watchdogs_commit_carries_the_clock_it_was_given fails, at test_git.py:256.

## Findings, by severity

### 1. Low: the failure path can wait a second 25 minutes, so the alert arrives late
watchdog.py:748 is used by both the main publish and by `fail()` (about line 905). A run that hits lock contention waits 25 minutes, fails, then `fail()` publishes its failure entry and waits up to 25 minutes more. The notification loop in `main()` runs only after `fail()` returns. Worst case is about 50 minutes of waiting, plus git calls with a 120 s timeout each, before the chief engineer's notification goes out. The docstring says so ("waits once more"). The bound is real but the margin under 3600 s is about 10 minutes, less if git hangs.
- Failure scenario: a hold of 25 min or more at the top of the hour. The run fails at +25 min and the alert is sent at about +50 min.
- Fix: cap the failure entry's wait at a few minutes. Alternatively, send the notification before the failure entry's publish. Not required for acceptance.

### 2. Low: the unbounded-wait defect is caught only by hanging
test_merge_lock.py:165-216. If the bound is removed, the "not released inside the bound" test loops forever. It does not fail. CI would catch it only by a job timeout.
- Fix: add a test-level timeout, for example a subprocess with `timeout=`, or a watchdog thread.

### 3. Low: how the stand-up reaches the heartbeat, and a negative age
- standup.yaml passes no `--state-file`, so the default `~/.glassbox/watchdog-last-run` is read by `os.path.expanduser`. That is the right file, the one the launchd job stamps (same HOME in the plist). It works only if the stand-up session runs as the same user with the real HOME and can read outside the repository. I could not verify this, because I started no session. If HOME differs or the path is blocked by a sandbox, the check reports "missing" and raises an alarm. That fails loud, not silent, so it is safe, but it is a false alarm.
- The check also does not call `check_state_file`, so there is no inside-repository guard. This is harmless for a read.
- watchdog.py, `check_heartbeat`: a heartbeat dated in the future gives a negative age and reads as fresh. A clock jump could hide a stale beat. Unlikely, and not worth blocking.
- A malformed file is reported as "missing": the same alarm, and the message is accurate enough.

### Note: checks that held
- Bound. `merge_lock` loops until `time.monotonic() >= deadline`, with LOCK_WAIT_SECONDS = 1500 s as the default. `--lock-timeout` still overrides it, which the tests use. The wait applies only on the commit path (`publish`), after the checks, and only when something is to be committed. So a quiet hour never waits.
- Against the TTL. The lock TTL is 20 minutes (ops/limits.yaml:56). A stale or dead-holder lock is reclaimed inside records_lock's `take`, so a wait on a hung holder ends by about 20 minutes, inside the 25-minute bound. The token-checked release is unchanged. A reclaimed lock makes the old holder's release fail with a warning, and the new holder's lock stays. That path is covered by the existing tests in test_merge_lock.py.
- Overlap. StartInterval is 3600 s. launchd does not start a new instance of a job that is still running, so it skips the tick. The next run starts after the first exits. Two watchdogs cannot overlap through launchd. A manual run beside the launchd one would wait on the same lock, and the token-checked release and the TTL keep that safe.
- Stale-heartbeat check. It reads the same default path as the stamp. It computes age with `hours(now - parse_ts(...))` against 2 × the period of `cadence.watchdog` from ops/limits.yaml. It does not restate the period, and test_the_threshold_follows_the_limits_file shows it follows the file. A missing or unreadable file raises the alarm. It does not fall through as fresh. It does not duplicate an open alarm, and a closed one allows a new alarm. It writes on disk only, and the stand-up is told to commit and merge.
- `--now` and production. `COMMIT_DATE = iso(now) if args.now else None`, and `git()` sets the date variables only when `ident and COMMIT_DATE`. Without `--now`, `env=None` is passed to `subprocess.run`, which inherits the environment as before, so production is unchanged. Only the watchdog's own ident commits are dated. The test now compares the commit time to NOW, so it no longer depends on wall time and can fail before 2027-01-10.
- The record. The register line from the ACE (664ac7c) matches the unit. It asks for a bound of 25 minutes, an alarm at two periods, and a fix unit built test-first.
