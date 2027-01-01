---
id: S0/WP20
title: the merge gate's test tiers, the in-flight limit and the watchdog's hardening, as data and as checks
type: T8
subsystem: S0
status: draft
approval: the ACE, for S0's own work (org/PROTOCOL.md §4; T8 is not a PM self-approval type); in the register
acceptance: the ACE, in ops/records/S0/WP20.yaml and the register
goals:
  - {id: S0/WP20-G1, text: "a merge that changes only records holds the merge lock for seconds, not the 7 to 8 minutes of the full suite, while a change to code, a rule or any path not classified still runs every check: the merge gate's test tiers are keys of `ops/limits.yaml` the ACE tunes (DIR-38), and parallel test workers are tried and measured first"}
  - {id: S0/WP20-G2, text: "the limit on work packages in flight has one written definition, computed from the worklog and never by reading, and a second key caps delivered packages waiting for acceptance (IN-ACE-39)"}
  - {id: S0/WP20-G3, text: "the watchdog's open hardening items are closed (it runs the code it just fetched, a future-dated heartbeat is never fresh); the watchdog's lock wait is no longer this package's: S0/WP22 (approved at 99ddb7e) takes the watchdog off the lock, so nothing waits on it and the wait's limit, ordering rule and bounds are dropped (the ACE's ruling of 2027-01-01)"}
  - {id: S0/WP20-G4, text: "a stale watchdog heartbeat is found on every merge, an event, not only at a timed stand-up, and the event triggers adopted under DIR-39 are named with the schedules that stay behind them as backstops"}
non_goals:
  - "the notifying lock queue: the report says tier first, measure one window, then build; this package only makes the window's data available (R4's summary line) and records the trigger for building it"
  - "the watchdog's lock wait is S0/WP22's: the key `time_boxes.watchdog_lock_wait_minutes`, the ordering rule ttl < wait < period, the bound on the failure path's lock waiting and the test of the held lock are not built here (R6, R7, R11, R12 and U5 are dropped, the ACE's ruling of 2027-01-01 after S0/WP22 was approved at 99ddb7e); S0/WP22 removes `LOCK_WAIT_SECONDS`, `--lock-timeout` and the lock and publish code of `watchdog.py`"
  - "lowering `time_boxes.merge_lock_ttl_minutes` (20): the full tier still holds the lock about 7.7 minutes"
  - "any change to `cadence.watchdog` (hourly) or any other cadence value"
  - "any permission or settings change: `.claude/settings.json`, the OD-30 hook and the allowlist are not touched; no session is started; no scheduled task is registered, changed or re-registered; the launchd plist is not edited and the watchdog's worktree is not updated by an agent (the chief engineer's acts)"
  - "a retune of `audit.merged_unit_sample_rate`, `alarms.dev_red_hours` or any limit other than the two blocks named in the section `The limits the ACE writes`; the report says the tier map is tuned together with them, at window 2, by the ACE"
  - "CI (`.github/workflows/**`, S0/WP15's): CI on `dev` stays full, on both architectures, single-process, on every push; it is the backstop for the gate's narrowing and is not changed"
  - "the 6-hourly full run on `dev`'s head: its command is the `clean_rebuild` job's, which waits on S0/WP10; this package records the key (R2) and names it. The ACE's ruling: CI on every push to `dev` (full, both architectures) is the backstop for the gate's narrowing until S0/WP10 gives `clean_rebuild` a command; the reversal trigger is S0/WP10 landing, when the 6-hourly full run is built there"
  - "event triggers that need a session started or a task registered (a model-driven cadence started by an event): named in R13, built by their owners or by the ACE and the chief engineer, not here"
  - "moving tier names, check commands or cadences into `org/checks.yaml` and `org/cadences.yaml` (S0/WP17, deferred into phase 1); this package writes them where the gate and the jobs read them today, and WP17 takes them in"
  - "`records.py`'s own command list and the `board`, `query` and `burnup` commands (S0/WP8): the counting function of R5 is a library function WP8 will call, and no command is added here"
  - "the chief engineer's acts: merging to `main`, the phase-1 start (on his nod to the phase-0 report), reloading the watchdog's launchd agent"
deliverables:
  - {id: S0/WP20-D1, path: org/tools/merge_gate.py, serves: [S0/WP20-G1, S0/WP20-G4]}
  - {id: S0/WP20-D2, path: org/tools/tests/wp20/, serves: [S0/WP20-G1, S0/WP20-G2, S0/WP20-G4]}
  - {id: S0/WP20-D3, path: "org/tools/recordslib/worklog_flight.py (the one counting function), org/tools/recordslib/rules/inflight.py (new; discovered by `check`), with its planted-defect cases under org/tools/tests/corpus/", serves: [S0/WP20-G2]}
  - {id: S0/WP20-D4, path: "ops/limits.yaml (the ACE's hunks, R14) and org/schemas/limits.schema.yaml", serves: [S0/WP20-G1, S0/WP20-G2]}
  - {id: S0/WP20-D5, path: "org/tools/scheduled/watchdog.py and org/tools/scheduled/tests/", serves: [S0/WP20-G3, S0/WP20-G4]}
  - {id: S0/WP20-D6, path: "org/tools/scheduled/jobs/ (the `note:` lines of the jobs R13 names; no prompt, runner or cadence changes)", serves: [S0/WP20-G4]}
  - {id: S0/WP20-D7, path: "org/PROTOCOL.md (§7 item 4 and the Tier 1 paragraph of §7, and §12, where the gate's five checks and `the full suite` are named; §14, the two concurrency keys: one or two sentences each)", serves: [S0/WP20-G1, S0/WP20-G2]}
  - {id: S0/WP20-D8, path: "pyproject.toml (the root `dev` group gains `pytest-xdist`), uv.lock (the tool's own rewrite) and org/tools/tests/toolchain/test_workspace.py (the assertion that the dev group is exactly pytest and ruff)", serves: [S0/WP20-G1]}
  - {id: S0/WP20-D9, path: ops/briefs/S0-WP20-workers-measurement.md, serves: [S0/WP20-G1]}
requirements:
  - id: S0/WP20-R1
    text: >-
      Parallel test workers are tried first and measured before any tier is built. On the merge gate's own command
      (`pytest org/tools/tests -q` at the repository root, through uv) `pytest-xdist` is run with one, two, four and
      all workers, one run each on an otherwise idle machine, one run of the chosen count under load (beside another suite run, as the gate runs beside other sessions; a count at or below half the cores is preferred), and the chosen count three times in a row. The first measure in the brief is the code reviewer's run of the scope's review, `pytest org/tools/tests -n 4` on `origin/dev`: 1513 passed in 148 s, one run, against the report's 417 s single process; it is the number the unit's own runs confirm or beat Each run's
      wall time, exit status and pass count are reported, and the before (one worker, the gate's command as it is
      today) and after (the chosen count) times are stated side by side. A test that passes alone and fails under
      workers is fixed, or pinned to one worker with an `xdist_group` marker, and is listed by name; the tests that
      fail only by order or by a shared path are the evidence, and no test is deleted or weakened
    traces_to: [MG9]
    verified_by: >-
      `ops/briefs/S0-WP20-workers-measurement.md` holds the commands, exit statuses and wall times of every run, and the
      machine's core count; the chosen count's three runs all exit 0 with the same pass count as one worker, and `UV_PYTHON_PREFERENCE=only-managed uv lock --check` exits 0 with `pytest-xdist` added (the main suite's `test_uv_lock_check_passes_from_the_root` and the edited `test_workspace.py` assertion are green); a fresh
      reviewer reruns the chosen count once (`UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q -n
      <count>`, exit 0, the same pass count, wall time within 25 percent of the report's); no tier unit (U2, U3) is
      merged before this brief is
    validated_by: >-
      the full tier's hold falls without narrowing what it covers, which the report proposes as the first thing to try
      for code diffs; and the ACE sets `merge_gate_pytest_workers` from a measurement, not a guess
  - id: S0/WP20-R2
    text: >-
      `ops/limits.yaml` has a top-level `testing:` block, validated by `org/schemas/limits.schema.yaml`, with the keys
      `unit_review`, `merge_gate_tiers`, `merge_gate_pytest_workers`, `ci_on_dev`, `full_suite_schedule` and
      `pre_release`. `merge_gate_tiers` maps a tier name to the path prefixes it owns and the checks it runs; the
      tiers ordered lowest to highest are `records`, `scheduled`, `full`. `records` and `scheduled` own the prefixes they
      list; `full` runs every check, and owns every path that matches no prefix and any prefix it lists itself (a longer
      prefix of `full` wins over a shorter one of a lower tier, so one file read by the main suite can be carved out of
      a records directory). Check names are those of `CHECKS` in `org/tools/merge_gate.py`, the one place the checks'
      commands are written; the tier map is the one place tiers and their paths are written. A prefix may not be listed in two tiers, and a lower tier's checks must be a subset of the next higher tier's. Before it takes the lock
      the gate validates the map in its own worktree's `ops/limits.yaml` (as `records_lock` reads the ttl there) and
      refuses a tier naming a check `CHECKS` does not have, or a `full` tier that lacks one, with exit status 2; in
      `--checks-file` mode the names are validated against the checks file instead of `CHECKS`. An absent or unreadable
      `testing` block, or a `merge_gate_pytest_workers` that is not a whole number of one or more (a YAML `true` is
      not one), runs every check with one worker and says so on stderr (fails safe). The workers argument is put on a
      copy of the `pytest` check's argv; `CHECKS` itself is never changed
    traces_to: [MG9]
    verified_by: >-
      tests in `org/tools/tests/wp20/`, each red before the change: the real `ops/limits.yaml` validates against the
      schema; every check name in the real tier map exists in `CHECKS` and `full` equals all of `CHECKS`; a planted tier
      naming a missing check, a planted `full` without one check, a planted empty `full`, a prefix in two tiers, a `scheduled` tier with a check `full` lacks, a missing block and a
      `merge_gate_pytest_workers` of 0, 1.5, `true` and "four" each give exit 2 or the fail-safe run as stated; with the
      workers key at 1 or absent the `pytest` check's argv is byte-equal to today's, and at N above 1 it gains
      `-n N` and no other check's argv changes, and `checks_for(None) is CHECKS` still holds after a run with workers
    validated_by: "the ACE retunes the gate by editing data, with a history entry (DIR-38), and a typo can only make the gate run more"
  - id: S0/WP20-R3
    text: >-
      After the merges and the clean-tree check, and before the first check, the gate classifies the merge. The tier
      map it classifies with is read from the base tree, `<remote>/<base>` after the fetch (`git show
      <remote>/<base>:ops/limits.yaml`, dev's head before the merge; `--remote` and `--base` as the gate already takes
      them), never from the branch being merged, so a merge cannot narrow its own checks. That one read supplies both the
      tiers and `merge_gate_pytest_workers`. A base map is usable only if it passes R2's validation (names in `CHECKS`,
      `full` complete, no prefix listed in two tiers, each lower tier's checks a subset of the next higher tier's, so
      that a mixed diff never skips a check a lower tier runs); an unusable or absent base map runs every check with one
      worker and says so on stderr (so the first merge of this package runs full). The worktree validation before the
      lock only refuses a bad edit early. A diff that touches any of the three paths of the constant `FORCED_FULL` in
      `merge_gate.py` (`ops/limits.yaml`, `org/schemas/limits.schema.yaml`, `org/tools/merge_gate.py`) is `full` whatever
      the map says, a floor the ACE's map cannot lower: a change to the map itself, or to the gate, runs the full tier.
      The paths are those of `git diff --name-only --no-renames -z <remote>/<base>..HEAD` (renames counted as delete and add), each by
      the longest tier prefix it starts with, the highest tier touched winning. A path matching no prefix is `full`; an
      empty diff, and a diff `git` cannot produce, are `full`. If the heartbeat check of R8 made its alarm commit, it
      comes first and the merged head is re-read after it, before the classification; the merge's diff is taken before the
      alarm commit (an otherwise empty merge stays `full`), and the alarm commit's one path, `ops/inbox/ACE.yaml`, joins it
      as a records path. The gate then runs exactly the
      tier's checks, in the order of `CHECKS`, each decided by its exit status alone, as today; a red check in any tier
      exits 5 and pushes nothing; the lock, the token check before the push and every other step are unchanged
    traces_to: [MG9, R-31]
    verified_by: >-
      throwaway-repository tests (the gate's own harness, `--checks-file` replaced by named stub checks that record their
      run, the remote's `ops/limits.yaml` carrying a tier map): a diff of `ops/logs/worklog.jsonl` alone runs exactly
      `ruff-check`, `ruff-format`, `records-check`; a diff of `org/tools/scheduled/watchdog.py` runs what the map says for
      it; a diff of `org/tools/records.py`, of `org/schemas/limits.schema.yaml`, of `.claude/settings.json`, of
      `ops/limits.yaml` and of a file in a new top-level directory each run every check (the two defects the gate
      caught on 2026-12-31 stay caught: their paths are full); a diff mixing a records path and a full path runs every
      check; an empty diff and a repository where `git diff` fails run every check; the planted case of a branch that
      edits the map on its own branch to move `org/tools/` into the records tier and also changes `org/tools/records.py`
      runs every check; a base without a `testing` block runs every check; a base whose map is present but fails R2's validation (two tiers share a prefix, or `scheduled` has a check `full` lacks) runs every check with one worker and a stderr line; a diff of
      `ops/work-packages/S0/WP2a-scope-of-work.md` alone runs every check (the known escape of R4) and one of
      `ops/work-packages/S0/plan.yaml` alone runs the records tier; a red check in the records tier exits 5 and the
      remote has not moved
    validated_by: >-
      no known catch is lost: each of the gate's defect catches of window 1 (the report, section 1) falls in a tier that
      still runs the check that made it, a path nobody classified cannot skip a check, and a merge cannot choose its own
      tier
  - id: S0/WP20-R4
    text: >-
      The records tier is shown safe, path by path, and the scheduled tier likewise, before the tier map is approved as
      the ACE's `limits.yaml` value. The evidence is data, `org/tools/tests/wp20/tier_escapes.yaml`, one row per path
      prefix of each non-full tier and one per known escape: the planted defect (a malformed line in a log, a broken inbox
      item, a record that breaks its schema, a broken reference, a defect in a scheduled script or job file), whether the
      tier's checks caught it, whether `pytest org/tools/tests -q` and the scheduled suite caught it, and the verdict. A
      prefix where the full suite fails and the tier's checks pass is carved out to `full` (by its longest path, R2) or
      moved, by the ACE's value, before the map is approved; none is left in a lower tier on a hope. The known escape
      is the first row: `ops/work-packages/` is in the records tier but the main suite reads
      `ops/work-packages/S0/WP2a-scope-of-work.md` (`test_workspace.py`), which `records.py check` does not catch, so that
      one file is a `full` path in the tier map. A second planned escape is `org/tools/scheduled/watchdog.py`: U7 puts tests in the main suite's `org/tools/tests/wp20/` that run it (R8's gate tests), so a watchdog-only diff would skip them in the `scheduled` tier; it is a `full` path from the start, and U3's data lists it as one planned row, for R8's gate-test file, named by a literal path, which U7 flips to existing in its own hunk of the data file, so no row is ever half true. (The second planned row, for R7's parser-agreement test file, is dropped with R7 and U5, the ACE's ruling of 2027-01-01.) U3's test allows a planned row only if it names that literal path (a test cannot know the future), and U3's test fails, at U7's merge, if the row still says planned once its file exists. The gate also prints, as its last line on stderr, after the lock is
      released, `merge-gate: tier=<t> wait=<s> hold=<s> exit=<n>`: wait is the time from the start to holding the lock
      (to the refusal when it is never held), hold the time from holding it to the end (0 when never held), and tier is
      `none` for a run that ends before it classifies (exit 2, 3 or a signal), so that window 2's waits and holds per
      tier can be read from the runs' logs without a new record type
    traces_to: [MG9]
    verified_by: >-
      a test loads `tier_escapes.yaml` and requires that its prefixes equal the real map's non-full prefixes plus its
      carved-out `full` paths, that every row has a verdict, and that no prefix whose row says the full suite caught what
      the tier's checks missed is in a lower tier without a longer `full` path over the escaping file; a planted escape
      (the row edited to an uncarved prefix) turns it red; a planted row that says planned but names a file no unit will add is red, and so is
      one that says planned while its file exists; the table is quoted in the unit's report; a test reads the
      summary line from a stub run in each tier, from a refused run (exit 2, `tier=none`) and from a run whose lock is
      held (exit 3), and requires it to be the last line of stderr
    validated_by: "the report's one unknown (whether a records-only diff can break a `test_real_*` test) is answered by a run and one file is carved out, not hoped away; window 2 can count wait and hold per tier"
  - id: S0/WP20-R5
    text: >-
      `work_packages_in_flight_per_subsystem` keeps its value (2) and has one written definition, by the lifecycle's
      states (`org/lifecycle.yaml`): a work package is in flight while it is `in execution`, from a package-level
      `started` worklog line (its first, or the one that restarts it after `returned`) until its `delivered` or `dropped`
      line (a missing `delivered` line counts as in flight); it is awaiting acceptance from `delivered` until `accepted`,
      `returned` or `dropped`; a `returned` package is in neither set until its next `started`, and that restart is a
      legal line, refused only if the cap is honestly breached like any start. A new key
      `concurrency.work_packages_awaiting_acceptance_per_subsystem` is 3, an estimate and not a fit (the worklog's peak
      awaiting on 2026-12-31 was 1). Both counts are computed from the worklog, per the `subsystem` of each line and for
      package-level lines only (`unit` empty; unit-level `started` lines are not counted), by one library function in
      `org/tools/recordslib/` that reads the event names from `org/lifecycle.yaml` (no literal list of events, as
      `test_no_literal_lists.py` requires) and reuses the lifecycle replay's own order and correction handling, not a
      second replay, and by nothing read off a board or a note. A `records.py check` rule REFUSES (a finding that turns
      `check`, and so `append` and the merge gate, red; it is not a report) a package-level `started` line after which the
      subsystem would have more packages in flight than the first key, or more awaiting acceptance than the second,
      naming the packages (so a `delivered` line is never refused, and the cap on waiting acts on the next start). It applies to lines whose `ts`, parsed to UTC (not compared as text: `2026-12-31T22:15Z` sorts after `2026-12-31T22:15:30Z`), is at or after the `ts`, parsed the same way, of the first `history` entry of
      `ops/limits.yaml` whose `change` names the awaiting key, and is silent (a note, no finding) when there is no
      `ops/limits.yaml`, no such entry or no worklog
    traces_to: [R-29, MG9]
    verified_by: >-
      tests with planted worklogs, each red first: a planted log in which a third package-level `started` comes while two
      are in flight (the shape of S0/WP1b's start at 08:35:59Z on 2026-12-31, the one real breach by this definition) is
      refused; a package delivered and not accepted leaves in-flight and enters awaiting; a `returned` line leaves both
      sets, and its restart `started` is accepted with one other package in flight and refused with two; a
      `started` while four packages are awaiting acceptance (above the cap of 3; the `delivered` that made the fourth is itself
      never refused) is refused, and one while three are awaiting is accepted; an `accepted` line and a `dropped` line each free
      both; a package with no `delivered` line counts as in flight; unit-level `started` lines and a second subsystem's lines
      are not counted; a line before the rule's `ts` is never refused, including one with seconds against a history `ts` without, and one without a zone; each planted refusal is refused by `check` and by
      `append`; a tree with no `ops/limits.yaml`, one with no matching history entry and one with no worklog are
      silent (`core/test_check.py::test_empty_tree_is_clean` stays green); the real `ops/limits.yaml` has exactly one
      history entry naming the awaiting key (a test, so a misspelt entry cannot silently disable the rule); a corpus case
      under `org/tools/tests/corpus/worklog/` catches the rule alone; `records.py check` is green on the real repository
    validated_by: >-
      IN-ACE-39 cannot recur by reading: a PM cannot append a `started` line that breaches either cap, and the ACE
      changes the cap by one edited value with a history entry; acceptance waits are bounded separately from work in
      progress
  - id: S0/WP20-R6
    status: dropped
    text: >-
      DROPPED (the ACE's ruling of 2027-01-01). It was `time_boxes.watchdog_lock_wait_minutes` (25) as a key of
      `ops/limits.yaml` in place of the watchdog's constant `LOCK_WAIT_SECONDS`. S0/WP22 (approved at 99ddb7e) takes the
      watchdog off the merge lock, so nothing waits on it and the key would bound nothing; S0/WP22 removes the constant
      and `--lock-timeout` itself (its R4). The key is never added to `ops/limits.yaml` or the schema by this package.
      The id stays so that references in the worklog and the register resolve
    traces_to: [R-31, MG9]
    verified_by: "none: dropped; S0/WP22's tests cover the removal of the constant and of the wait"
    validated_by: "none: dropped; the wait it would have tuned no longer exists"
  - id: S0/WP20-R7
    status: dropped
    text: >-
      DROPPED (the ACE's ruling of 2027-01-01). It was the `records.py check` rule ttl < wait < period (the file
      `org/tools/recordslib/rules/limits_order.py`) and its parser-agreement test. With no wait there is nothing to order
      between the lock's time to live and the watchdog's period; the rule is not built. The id stays so that references
      resolve
    traces_to: [R-31, MG9]
    verified_by: "none: dropped"
    validated_by: "none: dropped; with the wait gone, moving the lock's time to live cannot break the watchdog"
  - id: S0/WP20-R8
    text: >-
      The merge gate checks the watchdog's heartbeat under the lock it already holds, after the merges and the
      clean-tree check and S0/WP22's drain step (its R3: a commit apart from this one, which runs first) and before the classification and the checks, by running the merged tree's `watchdog.py
      --check-heartbeat --report-unreadable --root <top>` with the gate's own interpreter (`sys.executable`, which has
      pyyaml; no second `uv` resolution), bounded at 60 seconds; the script is the one implementation of the beat and
      of the threshold of two watchdog periods (no second parser), and it runs read-only except for `ops/inbox/ACE.yaml`.
      A stale, missing (no file) or future-dated beat appends the one alarm of the stand-up's check (source watchdog,
      kind alarm, ref `watchdog:heartbeat-stale`, pile now) to `ops/inbox/ACE.yaml`, never a second while one is open,
      and the gate commits that file alone, as its own commit on the merged head before the checks run, so the tree
      checked is the tree pushed. The new `--report-unreadable` flag makes a beat that exists but cannot be read (a
      permission error) exit 3 with no alarm; without the flag the stand-up's behaviour is unchanged (every unreadable
      beat reads as missing and alarms), so its prompt does not change. The gate never refuses a merge for a stale beat: an
      exit 3, any other non-zero exit, a run past the bound and a machine with no heartbeat path leave the merge going,
      write no alarm and say so on stderr. The heartbeat path is the watchdog's default (`~/.glassbox/watchdog-last-run`
      under `HOME`); the gate has no option for it. No limit is added
    traces_to: [R-31, MG9]
    verified_by: >-
      throwaway-repository tests with a fixture heartbeat file under a temporary `HOME` (the gate tests set it, as the
      scheduled `conftest.py` does) and the gate's `--checks-file` mode, red first: a three-hour-old beat (two-period
      threshold, one-hour cadence) yields one inbox alarm committed before the checks and pushed with the merge, and
      `records.py check` is green on the result; a one-hour-old beat yields none and a clean diff; a second run while the
      alarm is open adds none; a missing file alarms; an unreadable one (mode 000) exits 3 from the script, writes no
      alarm and the merge goes on; a script forced to fail or to sleep past its bound does not stop the merge, and the run's
      exit status is the merge's; the alarm commit touches `ops/inbox/ACE.yaml` only; the merged head is re-read after it
      so the gate's own HEAD check does not fire
    validated_by: >-
      the worst case for finding a stalled watchdog falls from the two-period threshold plus a stand-up interval (about
      four hours in window 1) to the two-period threshold plus the gap to the next merge; the stand-up's timed check
      stays as the backstop for a day with no merges
  - id: S0/WP20-R9
    text: >-
      The watchdog fast-forwards first and runs the code it just fetched. In the script's `__main__` path (not in `main()`,
      which the tests call in process), with `--sync`, it fetches and fast-forwards `origin/<branch>` at the very start of a
      run, having hashed `watchdog.py` before; if the file's hash then differs, the run re-executes itself once with
      the same interpreter and arguments (`sys.executable`, `sys.argv`; a guard variable stops a second hop), so a fix
      reaches the watchdog on the run after it lands, not the one after that. If the inline script metadata (the
      `# /// script` block) changed in that fast-forward, the run does not re-execute, because the environment `uv` built
      was for the old one: it carries on as today and the next launchd run, which starts `uv` afresh, takes the change. The fast-forward stays one implementation, a helper that `run()` already calls for the in-process tests; `__main__` calls the same helper first and `run()`'s call then finds nothing to do. A
      fetch or fast-forward that fails in `__main__`, which runs before `main()` has its alarm machinery, is left to `run()`'s own call of the helper, which then fails the run through `fail()` with the alarm as today (after S0/WP22-U2, `fail()` records the failure in the spool instead of publishing it; what R9 asks, that the run fails loud and not silent, is the same); a worktree that is not clean is still
      refused before any of it
    traces_to: [R-31, MG9]
    verified_by: >-
      a test that runs the script as a subprocess on a copy inside a clone (the scheduled suite's `remote_setup`), red
      first: a commit that changes a marker in `watchdog.py` is pushed, the clone's watchdog is run with `--sync`, and the
      output shows the new marker in that same run; a second hop is refused (the guard); a commit that changes the
      metadata block does not re-execute and the run still completes; a non-fast-forwardable clone fails the run with the
      alarm; a dirty clone is refused before the fetch
    validated_by: "the watchdog's own fix unit (ad26863) would have taken effect on its first run after merging, not its second (the ACE's note at WP1a's acceptance)"
  - id: S0/WP20-R10
    text: >-
      A heartbeat dated later than the clock by more than five minutes (a named constant of the script, for clock
      skew, not a limit) reads as stale in `--check-heartbeat` and is reported as future-dated; it is never fresh. One
      beat exactly at the clock or up to five minutes ahead reads as fresh
    traces_to: [R-31, MG9]
    verified_by: "scheduled-suite tests with `--now`, red first: a beat one hour ahead raises the alarm and prints `future-dated`; one two minutes ahead and one equal to now are fresh; the existing stale and missing tests stay green"
    validated_by: "a clock jump cannot hide a stalled watchdog (fix-unit review, finding 3)"
  - id: S0/WP20-R11
    status: dropped
    text: >-
      DROPPED (the ACE's ruling of 2027-01-01). It was the total bound on one watchdog run's lock waiting, carried to the
      failure path's `publish`. S0/WP22 removes the lock and publish code from the watchdog, so the run waits for nothing
      and the failure path has no second wait to bound. The id stays so that references resolve
    traces_to: [R-31, MG9]
    verified_by: "none: dropped"
    validated_by: "none: dropped; the wait that a hold at the top of the hour delayed no longer exists (S0/WP22)"
  - id: S0/WP20-R12
    status: dropped
    text: >-
      DROPPED (the ACE's ruling of 2027-01-01). It was the bound on the scheduled suite's held-lock test. With no lock
      wait in the watchdog there is no held-lock test to bound; S0/WP22 removes that test with the code. The id stays so
      that references resolve
    traces_to: [MG9]
    verified_by: "none: dropped"
    validated_by: "none: dropped"
  - id: S0/WP20-R13
    text: >-
      Event triggers in place of timers (DIR-39), as far as this package can build them without starting a session
      or registering a task: (a) built: the merge gate's heartbeat check (R8) replaces the stand-up's timed check as
      the way a stalled watchdog is found, which stays as the backstop for a day with no merge; the watchdog itself
      remains a timer, because a dead process emits no event. (b) named, event defined, schedule kept as the backstop,
      built by its owner: `clean_rebuild` and `running_skeleton` (event: a push to `dev`, which CI already runs on;
      their commands arrive with S0/WP10 and S10's skeleton), `register_audit` (event: N merges or register lines
      since the last run), `sync` (event: a unit merged or a board change) and acceptance (event: the evidence file or
      run it waits on appearing). (c) unchanged, timers by nature: `watch` (the outside world emits none), `standup`,
      `reporting_window`, `watercooler`, `chief_engineer_report`. Each job file of (a) and (b) carries one `note:` line
      stating its event and that the cadence is the backstop; no job's runner, cadence, brief or prompt changes
    traces_to: [MG9]
    verified_by: >-
      a scheduled-suite test, red first: `standup.yaml`, `clean_rebuild.yaml`, `running_skeleton.yaml`,
      `register_audit.yaml` and `sync.yaml` each have a `note:` that starts `event:` and contains `backstop`; the
      existing tests on one job per cadence key, the fields and no restated interval stay green; a test compares each job file's parsed `runner`, `cadence` and `brief`, and a hash of its `prompt`, with literals pinned in the test file (taken from `dev` before the unit) and finds them equal; the notes contain no interval string (no "every 2
      hours", "hourly", "each reporting window"), so `test_no_job_restates_an_interval` stays green
    validated_by: "a reader of the job files, and S0/WP17 building `org/cadences.yaml`, finds which wait is an event and which schedule catches what no event reported"
  - id: S0/WP20-R14
    text: >-
      The ACE logs ONE call at approval, naming in `evidence` every rule-file and shared-file change this package
      makes: `ops/limits.yaml`, `org/schemas/limits.schema.yaml`, `org/PROTOCOL.md`, `pyproject.toml` and `uv.lock`, and
      approving the new dependency `pytest-xdist` and the `execnet` it brings into `uv.lock` (as the call of 2026-12-31T13:05:23Z named the pair of files it
      changed). Of these, `rulechange.py` watches mechanically only `org/*.yaml` and `org/schemas/*.yaml`, so only
      `org/schemas/limits.schema.yaml` is a watched rule path, and the rule is already satisfied for it by an earlier entry
      that names the file, so it cannot show that the new call is present; `ops/limits.yaml`, `org/PROTOCOL.md`,
      `pyproject.toml` and `uv.lock` are not watched, and their calls are kept by process (`org/PROTOCOL.md` §14;
      `shared_files` in `org/records.yaml`, where `org/PROTOCOL.md`, `org/schemas/**`, `pyproject.toml` and `uv.lock` are
      listed). Every change to `ops/limits.yaml` has a `history` entry with its `call`, one per block of the limits block
      above. `org/tools/` (the gate, the watchdog, the records rules, their tests, the job files) is records-tool and
      scheduled-job code, not rule files, and needs no call of its own. `.claude/agents/pm.md` says once that the gate
      runs the five checks; it is not changed here and not in the call; that line is known drift until a later edit of the library (the Risks say so)
    traces_to: [MG9]
    verified_by: >-
      the reviewer reads the register call and finds each of the five files and the dependency named in it (`grep -c` of each
      name in the call's line, each at least 1); `ops/limits.yaml`'s `history` has one entry per block, each with a `call`;
      `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0 on `dev` after each unit that touches
      one of the five files. No red `rule-change-unlogged` run is promised: the rule cannot produce one for the schema
    validated_by: "the limits' history shows each change and its reason, and no retune or dependency is unlogged (PROTOCOL §14)"
blast_zone:
  - "org/tools/merge_gate.py"   # U2, then U7 at the heartbeat step, after S0/WP22-U2's drain step there
  - "org/tools/tests/wp20/**"
  - "org/tools/tests/toolchain/test_workspace.py"   # U1 only: the dev-group assertion (lines 56-59) gains pytest-xdist
  - "org/tools/tests/**"   # U1 only, isolation fixes or `xdist_group` pins for tests that fail only under workers, each named in the brief
  - "org/tools/tests/wp2b/test_wp2b_merge_gate.py"   # only if an existing assertion on CHECKS or the summary output must move with U2; named in that unit's report
  - "org/tools/tests/corpus/**"   # a new case file for the new rule only
  - "org/tools/recordslib/rules/inflight.py"
  - "org/tools/recordslib/worklog_flight.py"   # the one counting function (R5); a new module
  - "org/tools/scheduled/watchdog.py"   # U6 (R9, R10) and U7 (`--check-heartbeat` only), both after S0/WP22-U2, which edits it first and removes its lock and publish code
  - "org/tools/scheduled/tests/**"
  - "org/tools/scheduled/jobs/standup.yaml"
  - "org/tools/scheduled/jobs/clean_rebuild.yaml"
  - "org/tools/scheduled/jobs/running_skeleton.yaml"
  - "org/tools/scheduled/jobs/register_audit.yaml"
  - "org/tools/scheduled/jobs/sync.yaml"
  - "org/schemas/limits.schema.yaml"
  - "ops/limits.yaml"   # the ACE's hunks only (R14)
  - "org/PROTOCOL.md"   # §7 item 4 and the Tier 1 paragraph, §12 and §14 only
  - "pyproject.toml"   # the root dev group only
  - "uv.lock"
  - "ops/briefs/S0-WP20-workers-measurement.md"
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "the merge gate and merge lock", owner: S0}
    - {capability: "the watchdog and scheduled jobs", owner: S0}
    - {capability: "the records tool's check rules", owner: S0}
    - {capability: "limits and their schema", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "ops/limits.yaml (the ACE writes it; `org/records.yaml`): two blocks, each with its history entry and its `call`, carried on the unit branch as the ACE gives them so that schema and data land in one merge. (1) `testing:` (below, U2). (2) `concurrency.work_packages_awaiting_acceptance_per_subsystem: 3`, and a comment on `work_packages_in_flight_per_subsystem` that carries R5's definition in one line (no value changes; U4). (The third block, `time_boxes.watchdog_lock_wait_minutes: 25` (U5), is dropped: the ACE's ruling of 2027-01-01, S0/WP22.) The two blocks are requested together in the one logged call of R14. The tier map's `scheduled` tier and any path of R4's table that escapes are the ACE's values, and may change after U3's report by a second call"
    - "org/schemas/limits.schema.yaml (S0's, a shared file under `org/schemas/**`): declare the `testing` block and the new concurrency key; units U2 and U4 each add their own section, so their merges go one after another, each rebased by its author; the schema change is an org/schemas change and is in the one call of R14"
    - "org/PROTOCOL.md (a shared file, the ACE's): the sentences in §7 item 4 and §12 that say the gate runs the five checks become `the checks of the tier the diff's paths set (ops/limits.yaml, testing)`, and §14 gains one sentence defining in flight and awaiting acceptance; rule text lands at the phase boundary or under the ACE's logged call (OD-20, IN-ACE-9), which this request asks for, naming the file"
    - "pyproject.toml (root) and uv.lock (shared files, and a new dependency the ACE approves in R14's call): add `pytest-xdist` to the root `dev` group (U1); the lock is rewritten by uv with the pinned version; the main suite's `test_workspace.py` asserts the dev group is exactly pytest and ruff (lines 56-59), so U1 edits that assertion and keeps `uv lock --check` green; pytest-xdist is pure Python (with `execnet`); CI's commands are not changed"
    - "org/tools/ (`merge_gate.py`, the watchdog, `recordslib/`, the job files) are S0's tools, edited through units; `org/tools/records.py` is not edited (the new rules are discovered by `check`, and no command is registered)"
team:
  - {role: build-engineer, units: 6, points: 14}
  - {role: reviewer, units: 6, points: 3}
depends_on: [S0/WP1a, S0/WP2b]
---

# S0/WP20 — the merge gate's test tiers, the in-flight limit and the watchdog's wait

## Purpose

The step-back at the end of phase 0 studied one day of the organisation's own records and the ACE adopted three of
its proposals, with the events-not-waits direction (DIR-39): `ops/briefs/S0-step-back-phase-0-report.md` sections 1
(tier the merge gate by path), 3 (define the in-flight limit and cap delivered packages separately) and 4 (the
heartbeat check at the merge gate; its proposal of the watchdog's wait as a limit is overtaken by S0/WP22), and the hardening items the WP1a acceptance
sent forward. This package builds them, as data the ACE tunes and checks a tool makes, in one place each.

The cause it removes: the merge gate held the lock about 7.7 minutes on every merge, a records-only change included,
because the main suite is 90 percent of the hold (report, section 1); waits of up to 14 minutes were queue time
behind those holds. The limit of IN-ACE-39 moved in meaning three times while its value stayed 2 (a shadow retune);
and the watchdog's lock wait, which the report would have made a limit, is removed at its root by S0/WP22 (the ACE's ruling of 2027-01-01), which takes the watchdog off the lock.

Adoption: OD-31 (`ops/decisions.yaml`) adopts the step-back report, `ops/briefs/S0-step-back-phase-0-report.md` sections 1, 3 and 4, with DIR-38 and DIR-39, and the window: S0's two PMs only until 2027-01-04T01:00Z. What is built is what those sections say, and from section 2 only the rows R13 lists (the ACE ruled that naming the other triggers is their adoption; none is built now).

## The limits the ACE writes (R14)

Values are the report's; the tier map is the ACE's. U2's hunk carries `merge_gate_tiers` with empty `records` and `scheduled` path lists and the `full` tier, so the gate runs every check until U3; U3's branch carries the ACE's second hunk, the `records` and `scheduled` paths and the `full` paths below, with the data file that shows them safe, both supplied under the one call of R14 (each with its `history` entry).

```yaml
testing:
  unit_review: touched            # the unit's tests and ruff on touched paths; run by the builder, rerun by the fresh reviewer
  merge_gate_tiers:               # by the paths a merge touches; highest tier touched wins; a path with no prefix is full; read from <remote>/<base> (R3)
    records:                      # the paths of `records` and `scheduled` arrive in U3's hunk, with the evidence (R4); U2's hunk has them empty, so every merge is full until then
      paths: [ops/logs/, ops/inbox/, ops/briefs/, ops/trades/, ops/records/, ops/work-packages/]
      checks: [ruff-check, ruff-format, records-check]
    scheduled:
      paths: [org/tools/scheduled/]
      checks: [ruff-check, ruff-format, records-check, scheduled-pytest]
    full:
      paths: [ops/work-packages/S0/WP2a-scope-of-work.md, org/tools/scheduled/watchdog.py]   # the known escape (test_workspace.py) and the planned one (R8's gate tests), R4
      checks: [ruff-check, ruff-format, pytest, scheduled-pytest, records-check]
  merge_gate_pytest_workers: 1    # the ACE sets it from U1's measurement (the report suggests trying 4)
  ci_on_dev: full, both architectures, every push   # unchanged; the backstop for the gate's narrowing
  full_suite_schedule: cadence.clean_rebuild        # the 6-hourly full run on dev's head; names the cadence, does not restate it
  pre_release: full, clean rebuild, pin and link checks, acceptance reports
concurrency:
  work_packages_in_flight_per_subsystem: 2                  # unchanged; in execution: started (or restarted after returned) and not yet delivered (R5)
  work_packages_awaiting_acceptance_per_subsystem: 3        # delivered and not accepted, returned or dropped; an estimate, not a fit (the day's peak was 1)
```

The hunk `time_boxes.watchdog_lock_wait_minutes: 25` of the first draft is removed (R6, R7 and U5 dropped, the ACE's ruling
of 2027-01-01): S0/WP22 takes the watchdog off the lock, so the key would bound nothing and is never added. The testing,
concurrency and awaiting hunks above stay.

Only `merge_gate_tiers` and `merge_gate_pytest_workers` are read by code here; `unit_review`, `ci_on_dev` and
`pre_release` state current practice as keys the ACE can see and tune (DIR-38) and are read by no tool; `full_suite_schedule`
is read by the `clean_rebuild` job once S0/WP10 gives it a command. A default below says why they stay.

## Definition of good

A records-only merge through the real gate finishes its checks in under a minute and the run's last line says its
tier; a change to any code, rule, schema, `.claude/**`, `ops/limits.yaml` or unclassified path runs all five checks
as today, with the workers count the ACE set; `records.py check` refuses a start that breaches either cap;
the watchdog takes a merged fix on the same run and reads no
future heartbeat as fresh; a stalled watchdog
is found on the next merge; nothing is built that no one reads.

## Definition of good enough

S0/WP20-R1 to R5, R8 to R10, R13 and R14 met (R6, R7, R11 and R12 are dropped), shown by: the measurement brief (R1) and the per-prefix data file (R4), both before the `records` and
`scheduled` paths merge (U3's hunk; until then every merge is full); one real records-only merge and one real code merge through `merge_gate.py` on throwaway branches of a clean
clone, each with its summary line pasted (the records-only one under a minute of checks, the code one running all
five); each new test red before its change and green after, pasted by its unit's report; the checks by exit
status below green on `dev` at the package's last merge; every unit reviewed by a fresh reviewer who ran the thing; the
code-reviewer (T8's specialist) reruns R1, R3 and R8 at acceptance. Not claimed: that the tier map is right for
window 2 (it is the ACE's, retuned with `merged_unit_sample_rate` and `dev_red_hours` from window 2's data), or that
the value of `merge_gate_pytest_workers` is optimal.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above.

## Trace

| Requirement | Parent | Goal | Verification | Validation |
|---|---|---|---|---|
| R1 to R4 (workers, tiers) | no R-n names the merge gate; it serves D-1 (the records tool and tier 1, `org/missions/1/mission.yaml`) and DIR-38 (the ACE's adopted report, section 1) | MG9 | measurement brief, throwaway-repository tests, per-prefix planted defects | hold falls, no known catch lost |
| R3 (a red check still stops the push) | R-31 (no signal that bypasses the chain is suppressed; the gate's refusal is one) | MG9 | red-check test in the records tier | the gate still decides by exit status |
| R5 (in flight, awaiting) | R-29 (the worklog is complete; throughput and gate waits can be drawn from it); IN-ACE-39; the report, section 3 | MG9 | planted-worklog tests, corpus case | a limit is computed, not read |
| R6, R7 (dropped: the watchdog's wait and its ordering) | R-31; the report, section 4; dropped, the ACE's ruling of 2027-01-01 (S0/WP22 takes the watchdog off the lock) | MG9 | none | none |
| R8 (the gate's heartbeat check) | R-31; the report, section 4; DIR-39 | MG9 | throwaway-repository tests | a stalled watchdog is found at the next merge |
| R9, R10 (hardening; R11 and R12 dropped with the wait) | R-31; the WP1a acceptance (register `2027-01-01T01:53:38Z`) and `ops/briefs/S0-WP1a-fix-unit-review.md` finding 3 for R10 (findings 1 and 2, the second wait and the held-lock test, go with S0/WP22) | MG9 | scheduled-suite tests, red first | the alert path is bounded and current |
| R13 (events, backstops) | DIR-39; the report, section 2 | MG9 | job-file test | which wait is an event |
| R14 (the one logged call) | `org/PROTOCOL.md` §14 | MG9 | the reviewer's reading of the call; `records.py check` | every retune and the new dependency are in the record |

## Team (the T8 template)

- **build-engineer**, 6 units, 14 points: all units (U1 to U4, U6, U7; U5 is dropped). Python tooling through uv only; tests first, each failing before its change and
  passing after, both outputs pasted (`.claude/agents/build-engineer.md`). No addition to the template: the planted
  fixtures for the scheduled tests and the throwaway-repository harness already exist (`org/tools/scheduled/tests/`,
  `org/tools/tests/wp2b/wp2bhelpers.py`), and the unit's author writes the red tests first as a separate commit.
- **reviewer**, 6 units, 3 points: a fresh reviewer for every unit, who reruns the unit's checks. Specialist at approval and acceptance:
  the code-reviewer (`org/work-package-types.yaml`, T8). No trust-reviewer: no boundary B1 to B13 is touched (the gate
  decides what to run, not a status); I did not add the systems architect: no contract is provided or consumed.

Units total 14 build points and 3 of review, 17 in all (it was 17 and 3, 20 in all, with U5 at 2 points and U6 at 3: the ACE's ruling of 2027-01-01
removes U5's 2 points and cuts U6 to 2, 3 points in all). The plan's scale is 1, 2, 3, 5, 8, 13, 21, so the estimate stays 21, the
scale step above 17 (13 is below the total); it is not raised, and the package is 3 points further from the cap than it was. The ACE ruled one package rather than a split (the gate side and the limits and watchdog side share `merge_gate.py` through U7, and one package uses one of S0's two in-flight slots).

### Indicative units *(default; the PM cuts them, each at most 8 points and about 2 hours; titles for the gate are `S0/WP20-U<k>: <summary>`)*

| Unit | Points | Blast zone | Content | Starts after |
|---|---|---|---|---|
| S0/WP20-U1 | 2 | `pyproject.toml` (root dev group), `uv.lock`, `org/tools/tests/toolchain/test_workspace.py` (the dev-group assertion), `org/tools/tests/**` (isolation fixes or pins only), `ops/briefs/S0-WP20-workers-measurement.md` | R1: add `pytest-xdist` and make `uv lock --check` and `test_workspace.py` green with it; the brief's first measure is the reviewer's `-n 4` run (1513 passed, 148 s); then one, two, four and all workers, one run under load and the chosen count three times, on the gate's real command; fix or pin the tests that fail only under workers (more than ten pins: the stop rule in Risks); before and after | nothing |
| S0/WP20-U2 | 3 | `org/tools/merge_gate.py`, `org/tools/tests/wp20/**`, `org/schemas/limits.schema.yaml` (the `testing` section), `ops/limits.yaml` (the ACE's `testing` hunk with empty `records` and `scheduled` paths) | R2, R3, and R4's summary line (and the module docstring's five-checks text): the map validated before the lock from the worktree and read for classification from the base tree, classification by diff, a change to the map running full, the named checks, the workers argument, exit 2 on a bad map, the summary line; the records-tier, full-tier and self-narrowing stub tests | U1's brief is merged |
| S0/WP20-U3 | 2 | `org/tools/tests/wp20/**` (new files, `tier_escapes.yaml` among them), `ops/limits.yaml` (the ACE's hunk with the `records`, `scheduled` and `full` paths), `org/PROTOCOL.md` §7 item 4, §7 Tier 1 and §12 | R4's data file: plant a defect per prefix of the records and scheduled tiers; run the tier's checks and the full suite; report escapes to the ACE for a carve-out to `full`; the planned row for `watchdog.py`; the test over the file and the real map, green because the carve-outs land in this merge; the §7 and §12 sentences | U2 |
| S0/WP20-U4 | 3 | `org/tools/recordslib/worklog_flight.py`, `org/tools/recordslib/rules/inflight.py`, `org/tools/tests/wp20/**` (new file), `org/tools/tests/corpus/worklog/**`, `org/schemas/limits.schema.yaml` (the concurrency key), `ops/limits.yaml` (the ACE's hunk), `org/PROTOCOL.md` §14 | R5: the counting function, the rule, the planted sequences, the corpus case | nothing (its schema merge goes after U2's) |
| S0/WP20-U5 | 0 (was 2) | none: dropped | DROPPED, the ACE's ruling of 2027-01-01 (R6, R7: the key, the watchdog reading it, the ordering rule, the parser-agreement test). S0/WP22 takes the watchdog off the lock; nothing waits, so nothing is tuned or ordered. The id stays so that references in the worklog and the register resolve; it is not reused | none |
| S0/WP20-U6 | 2 (was 3) | `org/tools/scheduled/watchdog.py`, `org/tools/scheduled/tests/**`, the five job files' `note:` lines | R9 (fast-forward first, the re-exec in `__main__`, one shared helper), R10 (future-dated), R13 (the job notes); R11 and R12 are dropped from it | S0/WP22-U2 merged (it edits `watchdog.py` first and removes the lock and publish code; U6 is rebased by its author on it, so R9 and R10 are written against the file as WP22-U2 leaves it) |
| S0/WP20-U7 | 2 | `org/tools/merge_gate.py`, `org/tools/tests/wp20/**` (new file), `org/tools/scheduled/watchdog.py` (`--check-heartbeat` only: the `--report-unreadable` flag and its exit 3) | R8 (and the flip of its row in `tier_escapes.yaml`): the heartbeat check under the lock, the alarm commit and the re-read of the merged head, the never-refuses rules | U2, U3 and U6, and S0/WP22-U2 merged (its drain step is in `merge_gate.py` just before the heartbeat step; U7 is the later merge and is rebased by its author on it) |

U2 is the dense unit (about two hours at 3 points); U6 is now 2 points (R9, R10, R13). `org/PROTOCOL.md` is touched by U3 (§7, §12) and U4 (§14), different sections. U1 and U4 run in parallel, and U3 beside U4; U2 waits for U1's brief. The merges are serial on shared files: `ops/limits.yaml` and
`org/schemas/limits.schema.yaml` (each unit adds a `history` entry at the same end of the list and a block of its own) go in the order U2, U3 (its `ops/limits.yaml` hunk), U4,
each rebased by its author on the one before. `watchdog.py` is touched by S0/WP22-U2 first (a large hunk: the lock and publish code removed, the spool writer and `--drain-spool` added), then WP20's U6, then U7, each later author rebasing on the one before. `merge_gate.py` is touched by U2, by S0/WP22-U2 (the drain step) and by U7 (the heartbeat step), in that order: S0/WP22-U2 merges first, and U7, the later merge, rebases on the drain step. U6 and U7 therefore start only after S0/WP22-U2 has merged; U1 to U4 are not held for S0/WP22. The chain
U1, U2, U4, U6, U7 is serial at the merges (12 points; it was 15 with U5 and U6 at 3), so the package's length is that chain and the wait for S0/WP22-U2, not its 17 points.

## Contracts and boundaries

Provided: none. Consumed: none; the inputs are S0's own data (`ops/limits.yaml`, the worklog, the heartbeat file outside the
repository). Boundaries B1 to B13: none touched. Capabilities: the merge gate, the watchdog and the records tool's rules
are S0's (`docs/design/capability-map.yaml`).

## Risks

- **U1's cost is unknown.** The suite has 1500 tests, many `test_real_*` over the real tree and some on the real merge lock's
  directory; under workers some may collide. The unit has a time box of two hours; if more than ten tests need pinning, the PM stops: the unit would be 3 or 5 points and the package over the cap of 21, which `org/SCOPES.md` §2 rule 4 answers by a split, so the PM splits the package (or returns the scope to the ACE) before the next unit starts.
- **A records-only diff that a `test_real_*` test catches** was the report's one unknown and is now a known case: the main suite reads
  `ops/work-packages/S0/WP2a-scope-of-work.md`, carved out to `full`. R4's data may find more; each is carved out or moved, and the hold saved
  then shrinks, the safety does not. CI is broader than the gate's full tier (the pin check, the `build/ci` tests, the markdown checks), so it
  remains the backstop for more than the suite.
- **The enforcement of R5 stops a PM appending a `started` line.** That is its purpose; a legitimate late entry has no `ts` at
  or after the rule's own start to breach with if it is logged as a correction of an earlier line. The cost of a wrong cap is
  one limit edit by the ACE. Two PMs' worklog lines are union-merged, so a `started` line that is fine on its own branch can breach after
  the merge and turn the gate red on the second PM's merge; the second PM rewrites its own branch (never `dev`) and merges again.
- **The gate runs the merged tree's `watchdog.py`** (R8) under the lock, before that tree is checked, with the gate's own interpreter and a 60-second
  bound; it writes only `ops/inbox/ACE.yaml`. That file is written by `set`, not union-merged, so a PM branch that also edits it conflicts on its next
  merge (exit 4) and is resolved by its author.
- **Known drift.** `.claude/agents/pm.md` line 62 still says the gate runs the five checks after this package; it is a role file changed only by the ACE's logged call, so the drift is accepted and listed for the next library edit.
- **Re-exec (R9)** changes how the launchd job runs: the same command, at most one extra hop in `__main__`; the only way to see it live is a run on the chief
  engineer's machine after he updates the worktree, so the live proof is a request to him, not a step here.
- **Two packages edit `watchdog.py` and `merge_gate.py`.** S0/WP22-U2 removes the watchdog's lock and publish code and adds the spool writer and `--drain-spool` (a large hunk), and adds the drain step to the gate just before R8's heartbeat step. The order is fixed here: S0/WP22-U2 merges first; U6 (cut to R9, R10, R13) and U7 start after it and are rebased by their authors, never the other way round. If WP22-U2 slips, U1 to U4 go ahead and U6 and U7 wait; the alternative of U6 merging first (its R9 and R10 edits are small) would make WP22-U2 rebase over them, which S0/WP22 allows, but is not planned. U5's dropping leaves no hunk in `watchdog.py` or `ops/limits.yaml` for the key, so nothing has to be removed later; had U5 merged, S0/WP22-U2 would have removed the key, its schema line and the ordering rule, but it has not.
- **The estimate stays at 21, the scale step above 17 points**: one package of six units holds one of S0's two in-flight slots
  (`work_packages_in_flight_per_subsystem`), which is the reason not to split.

## Checks by exit status (each run from the repository root of a clean clone; each must exit 0)

- `UV_PYTHON_PREFERENCE=only-managed uv run ruff check org/tools`
- `UV_PYTHON_PREFERENCE=only-managed uv run ruff format --check org/tools`
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q`
- `env -u UV_PYTHON_PREFERENCE uv run --no-project --managed-python --with pytest --with pyyaml --with jsonschema python -m pytest org/tools/scheduled/tests -q`
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`
- the same main suite with the chosen workers: `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q -n <count>` (R1)

## Agent's defaults

- **Tier names and order.** `records` < `scheduled` < `full`; paths are prefixes (a directory ends in `/`, a file is a whole name), matched by the
  longest prefix, so `org/tools/scheduled/` is more specific than `org/tools/` (which has no tier and is full), and a `full` file path beats
  the records directory that holds it.
- **The diff the gate classifies** is the merged head against `origin/<base>` after the fetch, so what is classified is what will be pushed; the
  map that classifies it is the base's, never the branch's (R3).
- **Workers count** applies only to the check named `pytest`; the scheduled suite (about 45 seconds) and the ruff and records checks stay single-process.
- **Keys read by no tool.** `unit_review`, `ci_on_dev`, `pre_release` are carried as the ACE adopted them, with a schema
  that accepts a string, so DIR-38's single place for the testing layers exists; if the ACE prefers the block to hold only what code reads, they drop and nothing else changes.
- **`full_suite_schedule`** names `cadence.clean_rebuild` instead of restating six hours, so the interval has one home
  (`test_no_job_restates_an_interval` stays true).
- **A returned package counts in neither set** from its `returned` line until its next package-level `started` (the lifecycle's
  `in execution` state and the fixture `clean-return-loop.jsonl` restart it by a `started` line).
- **R5's rule applies from a date read from data**: the `ts` of the first `history` entry whose `change` names the awaiting key, not a constant in the code.
- **The future-dated beat** tolerance is five minutes, a constant named and explained in the script (clock skew), not a limit.
- **The gate's alarm commit** uses the committer identity of the gate's worktree, message
  `S0/records: watchdog heartbeat-stale alarm (merge gate)`, and is made only when `ops/inbox/ACE.yaml` is the single changed file.
- **The window-2 data** is the gate's stderr line in each PM's own run log, as window 1's was read from log files; no record type is added.
  The trigger for building the notifying queue stays the report's: window-2 median wait above `gates.latency_target_hours` after tiering.
- **Hand steps** are logged in the worklog with `note: manual`. Constraints that bind every unit: Python only through uv; the
  repository is public (no secret, private path or personal name); no AI attribution in commits or documents; never a push to
  `main`; `dev` never rewritten; product documents name no model vendor; images, containers and volumes `glassbox-` prefixed and removed.

## Open decisions

None. The ACE has ruled on the four questions the first draft asked: (1) CI on every push to `dev` is the backstop until S0/WP10 (non-goal above; reversal trigger: S0/WP10 landing); (2) `check` refuses a breaching `started` line (R5); (3) one package of seven units, est 21 at the cap; (4) naming the other DIR-39 triggers is the adoption, and only the gate's heartbeat check is built (R13).

Revision of 2027-01-01: the ACE ruled, after S0/WP22 was approved (99ddb7e), that nothing waits on the lock any more: U5 (R6, R7) and R11 and R12 are dropped, U6 is cut to R9, R10 and R13 and goes after S0/WP22-U2, and U7 rebases on S0/WP22-U2's drain step. No open decision remains.
