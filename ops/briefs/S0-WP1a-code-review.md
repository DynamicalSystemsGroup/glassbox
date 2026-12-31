# S0/WP1a code review (T8), dev at ea3f1c5

Reviewer: code-reviewer, for the office of the ACE. Nothing was pushed, no branch was made, and no launchd agent, scheduled task, session or watchdog run against the real repository was started. Mutations and runs happened in scratch copies under the scratchpad.

## Verdict: pass with stated limits

There is no blocking finding. The watchdog does what the scope says, and its tests catch nearly every planted defect. Items 1 to 4 below are real but small. The fixture kill test is not a duplicate of the live path (see "Fixture versus live").

## What was run (exit codes read)

- Scheduled suite, run exactly as the scheduled-pytest entry in org/tools/merge_gate.py: `env -u UV_PYTHON_PREFERENCE uv run --no-project --managed-python --with pytest --with pyyaml --with jsonschema python -m pytest org/tools/scheduled/tests -q`. Result: 70 passed, exit 0.
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q -k "inbox or register or schema"`: 161 passed, 1352 deselected, exit 0.
- `uv run ruff check org/tools`: all checks passed, exit 0. `ruff format --check org/tools`: 85 files already formatted.
- `uv lock --check --script org/tools/scheduled/watchdog.py`: exit 0, so the lock is current.
- The script run as `env -i HOME=<real home> PATH=/opt/homebrew/bin uv run --script --locked --offline watchdog.py --root <fixture> --state-file <fixture>`: exit 0, heartbeat written, and gate-pm-silent and audit-missed entries written to a scratch chief-engineer inbox. With a throwaway HOME the same command fails with "No interpreter found ... offline". That is expected, because the managed Python lives under the real HOME. The plist sets the real HOME, so this is not a defect. The agent's install note could say that the managed interpreter must already be installed for that HOME.
- A watchdog holding the merge lock was SIGKILLed. The lock file held `watchdog pid <N>`, and the next `records_lock take` reclaimed it at once ("its process N on this host no longer exists"). The pid recorded is the watchdog's own python, not the short-lived `uv` wrapper. Release is by token. test_merge_lock.py also shows that a lock reclaimed by another taker is not deleted by the watchdog's release.
- Mutation run of 13 planted defects in a scratch copy, full scheduled suite each time:
  - Killed: gate-pm window tripled; gate-pm ignoring "moving"; queue boundary inverted; queue ignoring the pile; inbox-incomplete always satisfied; audit-missed ignoring "moving"; audit-missed interval x100; release with a wrong token; fail() stamping the heartbeat; notification removed; moving window unbounded; git timeout removed.
  - Survived: the gate-pm check counting the watchdog's own commits (finding 1).
  - One mutation was a no-op by my own error and is not counted.
- Red-first: the history shows tests-first commits (b40a87f, c579878, e103853, f39333b), each labelled failing before its fix. The planted-defect results above confirm the tests can fail.

## Findings, by severity

### 1. Medium: a test that cannot fail before 2027-01-10 (org/tools/scheduled/tests/test_git.py:82-103)
test_watchdog_commits_count_neither_as_gate_pm_activity_nor_as_movement relies on the watchdog's own commit being newer than the fixture clock. The fixture NOW is 2027-01-10T12:00Z (conftest.py:20), but the watchdog's commit gets the real wall-clock time (watchdog.py:`git(... ident=True)`). On any date before 2027-01-10 the commit is in the "past", so the final assertion (gate-pm-silent fires) holds whether or not the watchdog's commits are excluded.
- Failure scenario: someone changes `last_not_ours(r.root, ACE)` (watchdog.py:~436) to count the watchdog's own commits. The watchdog copies an auditor exception into ACE.yaml, and that read as gate-PM activity would mask a silent gate PM. The suite stays green today. I reproduced this: the mutant survived all 70 tests.
- Rule broken: R9 and R13 ("watchdog commits count neither as gate PM activity nor as movement") and the review rule that a test which cannot fail is not a test.
- Fix: give the fixture's watchdog commit the fixture's time, by passing GIT_COMMITTER_DATE and GIT_AUTHOR_DATE through `git()` when `--now` is given. Or set NOW from the real clock in that test. Add the surviving mutant as a case.

### 2. Low: dead code in watchdog.py
- `LOCK_NAME` (line 52) and `LOCK_NOT_HOLDER` (line 216) are unused since WP2b-U8, and `LOCK_NAME` now documents a lock the script no longer names. Delete both.
- Rule: size of custom code. Fix: remove the two lines.

### 3. Low: a stale "open" entry escalates by its original age (watchdog.py:upsert, ~line 590)
An entry is never closed by the watchdog when its check clears, and the step is computed from the entry's original `ts`. If a check fires, clears and fires again days later with the first entry still open, the "recurrence" jumps straight to step 24 and notifies again. The scope says only "updated in place", so this meets the letter. It is a noise issue.
- Fix: leave it, or state in the agent's definition that the chief engineer or the ACE must close entries to reset the count.

### 4. Low: time is read from committer dates (watchdog.py:commits, `%ct`)
A rebase or cherry-pick of an old gate-PM stamp commit gives it a fresh committer time. That would reset the gate-pm-silent window, a false negative. This is the same family as the stated limitation "a stamp committed by anyone but the gate PM is not detected", and I do not ask for a fix. It should be named in the limits.

### 5. Info: audit-missed fires from the first run when no auditor entry has ever existed, whatever the cadence (watchdog.py:check_audit_missed, no-runs branch, age 0.0)
This is correct for a standing phase-0 rule, but it fires on a fresh repository before one interval has passed. R9 reads "the cadence passed". Acceptable; worth a line in the record.

### 6. Info: write_item replaces an entry up to the first blank or unindented line (watchdog.py:Pending.write_item)
A hand-edited watchdog entry with a blank line inside it would leave the tail as an orphan, and the post-write parse check would then raise. The check fails closed with the alarm. Low risk, since watchdog entries are machine-written.

## Specific points asked about

- U3 ruff escape (4a63efc): ruff check and format are clean on org/tools, and merge_gate.py's CHECKS now run both (`ruff-check`, `ruff-format`) beside the scheduled suite, so the same defect now stops a merge. The follow-up changed about 400 lines of watchdog.py, and the suite plus the mutations show behaviour held.
- 7da47ee: a two-line change to ops/README.md and org/README.md (front-door wording on what the records tool does today). It is not code. No test is needed.
- merge_lock path (WP2b-U8): the watchdog calls org/tools/records_lock.py from its own worktree (RECORDS_LOCK = parent of the scheduled folder), with the same interpreter (`sys.executable`). The PATH is built from absolute entries only (the git directory, /usr/bin, /bin, and the absolute inherited entries). That is what the env -i agent needs, because records_lock runs bare `git` and `ps`. Take waits on exit 3 until `--lock-timeout`, a legacy directory lock fails closed, release is by token, and a failed release only warns. Verified live by the SIGKILL run above. The lock path is the common git directory, as in org/PROTOCOL.md section 12.
- gate-pm-silent window: computed as `now - committer time of the newest non-watchdog commit touching ops/inbox/ACE.yaml`, compared with `gates.gate_pm_silent_hours`, and only when work is moving (some non-watchdog commit, or a worklog line, within `gates.moving_hours`). A last touch at 15:17Z and a first hourly run past 17:17Z (here 17:40Z, 2.4 h) gives a correct fire. Equality at exactly the limit does not fire (`<=`), which is right. The window is tested by the "doubled window" mutant (killed) and the kill-test timing test. The gate PM stamp's value is not read, only the commit, which agrees with signals.yaml.
- Fixture versus live kill test: both enter through the same `main()`, `run()`, `Records`, `check_gate_pm_silent`, `upsert` and `Pending.write_item`. The fixture differs in three ways: lowered limits, an injected notifier, and (in test_killtest.py) no `--sync --commit --push`. The commit, push and lock path for a silent gate PM at the real thresholds is covered separately in test_git.py (silent_gate_pm, a bare remote) and test_merge_lock.py. Two steps are not exercised by any fixture and only the live run will show them: the real osascript notification (only the argument vector is tested, test_failure.py last test) and launchd's own environment, which the plist test checks only as static content. This matches the scope's split, with the live run kept as a gate:phase-0-accepted condition.

## Scope conformance

- Writes only its own entries: the watchdog writes chief-engineer.yaml entries with `source: watchdog`, and copies a missing auditor exception into ACE.yaml, which is stated in signals.yaml and the schema title. Test: tests assert the entry shapes, in-place update, and one commit per raised or escalated entry and none otherwise.
- No model: a test greps the script and the plist outside comments for claude, model, anthropic and llm. It passes.
- Bounded timeouts: every git call (120 s), the lock tool (120 s), the notifier (30 s) and the lock wait (60 s default).
- env -i environment: the plist's EnvironmentVariables are exactly HOME and PATH (uv's directory), and StartInterval 3600 equals the watchdog cadence in ops/limits.yaml (tested). The script ran under env -i above.
- A failed run alarms: corrupt limits, missing root and unreadable log tests assert non-zero exit, heartbeat unchanged, a notification, and a watchdog-failed entry or the failures log beside the heartbeat. The heartbeat is refused inside the repository.
- Hygiene: no /Users/ paths, no Co-Authored-By, and no bare python in org/tools/scheduled (greps, and a test of the last). PEP 723 header with one pin (pyyaml 6.0.3) and a current lock. One dependency, pyyaml, was already approved for the tools.
- Size: watchdog.py is 916 lines for six checks, a git/lock/commit path and failure handling. It is on the large side, but the unused code is small (finding 2). No second implementation of the lock: it uses records_lock.py.
- Schema changes (_defs, delivery, register, inbox) and signals.yaml: the 161 inbox, register and schema tests pass, and the inbox schema test shows watchdog_last_run rejected and gate_pm_stamp accepted.

## Notes on how I ran things

Running `uv run ruff` created an untracked `.venv` inside the clone (ignored by git, git status stayed clean). It can be deleted.

## Items for the office

Accept with the limits: findings 3 and 4 and the two unexercised live steps. Ask for the fix to finding 1 in the next unit that touches the scheduled tests, or earlier if the ACE wants the exclusion pinned now. Finding 2 can ride along.
