---
id: S0/WP20
title: the merge gate's test tiers, the in-flight limit and the watchdog's wait, as data and as checks
type: T8
subsystem: S0
status: draft
approval: the ACE, for S0's own work (org/PROTOCOL.md §4; T8 is not a PM self-approval type); in the register
acceptance: the ACE, in ops/records/S0/WP20.yaml and the register
goals:
  - {id: S0/WP20-G1, text: "a merge that changes only records holds the merge lock for seconds, not the 7 to 8 minutes of the full suite, while a change to code, a rule or any path not classified still runs every check: the merge gate's test tiers are keys of `ops/limits.yaml` the ACE tunes (DIR-38), and parallel test workers are tried and measured first"}
  - {id: S0/WP20-G2, text: "the limit on work packages in flight has one written definition, computed from the worklog and never by reading, and a second key caps delivered packages waiting for acceptance (IN-ACE-39)"}
  - {id: S0/WP20-G3, text: "the watchdog's lock wait is a limit with an ordering check, so moving the lock's time to live cannot silently break the watchdog, and the watchdog's open hardening items are closed"}
  - {id: S0/WP20-G4, text: "a stale watchdog heartbeat is found on every merge, an event, not only at a timed stand-up, and the event triggers adopted under DIR-39 are named with the schedules that stay behind them as backstops"}
non_goals:
  - "the notifying lock queue: the report says tier first, measure one window, then build; this package only makes the window's data available (R4's summary line) and records the trigger for building it"
  - "lowering `time_boxes.merge_lock_ttl_minutes` (20): the full tier still holds the lock about 7.7 minutes, and the watchdog's wait is pinned above it"
  - "any change to `cadence.watchdog` (hourly) or any other cadence value"
  - "any permission or settings change: `.claude/settings.json`, the OD-30 hook and the allowlist are not touched; no session is started; no scheduled task is registered, changed or re-registered; the launchd plist is not edited and the watchdog's worktree is not updated by an agent (the chief engineer's acts)"
  - "a retune of `audit.merged_unit_sample_rate`, `alarms.dev_red_hours` or any limit other than the three blocks named below; the report says the tier map is tuned together with them, at window 2, by the ACE"
  - "CI (`.github/workflows/**`, S0/WP15's): CI on `dev` stays full, on both architectures, single-process, on every push; it is the backstop for the gate's narrowing and is not changed"
  - "the 6-hourly full run on `dev`'s head: its command is the `clean_rebuild` job's, which waits on S0/WP10; this package records the key (R2) and names it, and open decision 1 asks whether CI on every push is the backstop until then"
  - "event triggers that need a session started or a task registered (a model-driven cadence started by an event): named in R13, built by their owners or by the ACE and the chief engineer, not here"
  - "moving tier names, check commands or cadences into `org/checks.yaml` and `org/cadences.yaml` (S0/WP17, deferred into phase 1); this package writes them where the gate and the jobs read them today, and WP17 takes them in"
  - "`records.py`'s own command list and the `board`, `query` and `burnup` commands (S0/WP8): the counting function of R6 is a library function WP8 will call, and no command is added here"
  - "the chief engineer's acts: merging to `main`, the phase-1 start (on his nod to the phase-0 report), reloading the watchdog's launchd agent"
deliverables:
  - {id: S0/WP20-D1, path: org/tools/merge_gate.py, serves: [S0/WP20-G1, S0/WP20-G4]}
  - {id: S0/WP20-D2, path: org/tools/tests/wp20/, serves: [S0/WP20-G1, S0/WP20-G2, S0/WP20-G3, S0/WP20-G4]}
  - {id: S0/WP20-D3, path: "org/tools/recordslib/rules/inflight.py and org/tools/recordslib/rules/limits_order.py (new; discovered by `check`), with their planted-defect cases under org/tools/tests/corpus/", serves: [S0/WP20-G2, S0/WP20-G3]}
  - {id: S0/WP20-D4, path: "ops/limits.yaml (the ACE's hunks, R15) and org/schemas/limits.schema.yaml", serves: [S0/WP20-G1, S0/WP20-G2, S0/WP20-G3]}
  - {id: S0/WP20-D5, path: "org/tools/scheduled/watchdog.py and org/tools/scheduled/tests/", serves: [S0/WP20-G3, S0/WP20-G4]}
  - {id: S0/WP20-D6, path: "org/tools/scheduled/jobs/ (the `note:` lines of the jobs R13 names; no prompt, runner or cadence changes)", serves: [S0/WP20-G4]}
  - {id: S0/WP20-D7, path: "org/PROTOCOL.md (§12, the merge gate's checks; §14, the two concurrency keys: one or two sentences each)", serves: [S0/WP20-G1, S0/WP20-G2]}
  - {id: S0/WP20-D8, path: "pyproject.toml (the root `dev` group gains `pytest-xdist`) and uv.lock (the tool's own rewrite)", serves: [S0/WP20-G1]}
  - {id: S0/WP20-D9, path: ops/briefs/S0-WP20-workers-measurement.md, serves: [S0/WP20-G1]}
requirements:
  - id: S0/WP20-R1
    text: >-
      Parallel test workers are tried first and measured before any tier is built. On the merge gate's own command
      (`pytest org/tools/tests -q` at the repository root, through uv) `pytest-xdist` is run with one, two, four and
      all workers, one run each on an otherwise idle machine, and the chosen count three times in a row. Each run's
      wall time, exit status and pass count are reported, and the before (one worker, the gate's command as it is
      today) and after (the chosen count) times are stated side by side. A test that passes alone and fails under
      workers is fixed, or pinned to one worker with an `xdist_group` marker, and is listed by name; the tests that
      fail only by order or by a shared path are the evidence, and no test is deleted or weakened
    traces_to: [MG9]
    verified_by: >-
      `ops/briefs/S0-WP20-workers-measurement.md` holds the commands, exit statuses and wall times of every run, and the
      machine's core count; the chosen count's three runs all exit 0 with the same pass count as one worker; a fresh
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
      tiers ordered lowest to highest are `records`, `scheduled`, `full`; `full` owns no paths (every path that matches no
      prefix is full) and runs every check. Check names are those of `CHECKS` in `org/tools/merge_gate.py`, the one place
      the checks' commands are written; the tier map is the one place tiers and their paths are written. The gate
      refuses a tier naming a check `CHECKS` does not have, or a `full` tier that lacks one, with exit status 2 before it
      takes the lock. An absent or unreadable `testing` block, or a `merge_gate_pytest_workers` that is not a whole
      number of one or more, runs every check with one worker and says so on stderr (fails safe)
    traces_to: [MG9]
    verified_by: >-
      tests in `org/tools/tests/wp20/`, each red before the change: the real `ops/limits.yaml` validates against the
      schema; every check name in the real tier map exists in `CHECKS` and `full` equals all of `CHECKS`; a planted tier
      naming a missing check, a planted `full` without one check, a planted empty `full`, a missing block and a
      `merge_gate_pytest_workers` of 0, 1.5 and "four" each give exit 2 or the fail-safe run as stated; with the
      workers key at 1 or absent the `pytest` check's argv is byte-equal to today's, and at N above 1 it gains
      `-n N` and no other check's argv changes
    validated_by: "the ACE retunes the gate by editing data, with a history entry (DIR-38), and a typo can only make the gate run more"
  - id: S0/WP20-R3
    text: >-
      After the merges and the clean-tree check, and before the first check, the gate classifies the merge: the paths
      in `git diff --name-only --no-renames -z origin/<base>..HEAD` (renames counted as delete and add), each by the
      longest tier prefix it starts with, the highest tier touched winning. A path matching no prefix is `full`; an empty
      diff, and a diff `git` cannot produce, are `full`. The tier map is read from the merged tree. The gate then
      runs exactly the tier's checks, in the order of `CHECKS`, each decided by its exit status alone, as today; a red
      check in any tier exits 5 and pushes nothing; the lock, the token check before the push and every other step are
      unchanged
    traces_to: [MG9, R-31]
    verified_by: >-
      throwaway-repository tests (the gate's own harness, `--checks-file` replaced by named stub checks that record their
      run): a diff of `ops/logs/worklog.jsonl` alone runs exactly `ruff-check`, `ruff-format`, `records-check`; a diff
      of `org/tools/scheduled/watchdog.py` runs what the map says for it; a diff of `org/tools/records.py`, of
      `org/schemas/limits.schema.yaml`, of `.claude/settings.json`, of `ops/limits.yaml` and of a file in a new top-level
      directory each run every check (the two defects the gate caught on 2026-12-31 stay caught: their paths are full);
      a diff mixing a records path and a full path runs every check; an empty diff and a repository where `git diff`
      fails run every check; a red check in the records tier exits 5 and the remote has not moved
    validated_by: >-
      no known catch is lost: each of the gate's defect catches of window 1 (the report, section 1) falls in a tier that
      still runs the check that made it, and a path nobody classified cannot skip a check
  - id: S0/WP20-R4
    text: >-
      The records tier is shown safe, path by path, and the scheduled tier likewise, before the tier map is approved as
      the ACE's `limits.yaml` value: for each path prefix of each non-full tier, one planted defect of the kind that
      prefix holds (a malformed line in a log, a broken inbox item, a record that breaks its schema, a broken
      reference, a defect in a scheduled script or job file) is run through both the tier's checks and the full
      suite. A prefix where the full suite fails and the tier's checks pass is reported to the ACE for a move to `full`;
      none is left in a lower tier on a hope. The gate also prints, as its last line on stderr, `merge-gate: tier=<t>
      wait=<s> hold=<s> exit=<n>` (wait is the time from the start to holding the lock, hold the time from holding it to
      the end), so that window 2's waits and holds per tier can be read from the runs' logs without a new record type
    traces_to: [MG9]
    verified_by: >-
      a table in the unit's report, one row per prefix (ops/logs, ops/inbox, ops/briefs, ops/trades, ops/records,
      ops/work-packages, org/tools/scheduled): the planted defect, whether the tier's checks caught it, whether
      `pytest org/tools/tests -q` and the scheduled suite caught it, and the verdict; a test asserts that the real tier
      map has no prefix the table marks as escaping; a test reads the summary line from a stub run in each tier and
      from a refused run
    validated_by: "the report's one unknown (whether a records-only diff can break a `test_real_*` test) is answered by a run, and window 2 can count wait and hold per tier"
  - id: S0/WP20-R5
    text: >-
      `work_packages_in_flight_per_subsystem` keeps its value (2) and has one written definition: a work package is in
      flight from its `started` worklog line until its `delivered` line, and again from a `returned` line until the
      next `delivered` (a missing `delivered` line counts as in flight); it is awaiting acceptance from `delivered` until
      `accepted`, `returned` or `dropped`; `dropped` and `accepted` end both. A new key
      `concurrency.work_packages_awaiting_acceptance_per_subsystem` is 3, an estimate from the day's peak and not a fit.
      Both counts are computed from the worklog, per the `subsystem` of each line, by one library function in
      `org/tools/recordslib/` in the order the lifecycle replay already uses, and by nothing read off a board or a note.
      A `records.py check` rule refuses a `started` worklog line after which the subsystem would have more packages in
      flight than the first key, or more awaiting acceptance than the second, naming the packages; it applies to lines
      whose `ts` is at or after the `ts` of the `history` entry of `ops/limits.yaml` that adds the second key, and
      is silent when there is no such entry
    traces_to: [R-29, MG9]
    verified_by: >-
      tests with a planted worklog, each red first: the 2026-12-31 sequence (WP2c, WP2b, WP15 started while WP1a, WP1b
      and WP2a counted) is refused from the third start; a package delivered and not accepted leaves in-flight and
      enters awaiting; a `returned` line moves it back to in flight; an `accepted` line and a `dropped` line each free
      both; a package with no `delivered` line counts as in flight; a second subsystem's lines are not counted; a line
      before the rule's `ts` is never refused; an out-of-order `ts` does not change the count (file order); a corpus
      case under `org/tools/tests/corpus/worklog/` catches the rule alone; `records.py check` is green on the real
      repository
    validated_by: >-
      IN-ACE-39 cannot recur by reading: a PM cannot append a `started` line that breaches either cap, and the ACE
      changes the cap by one edited value with a history entry; acceptance waits are bounded separately from work in
      progress
  - id: S0/WP20-R6
    text: >-
      `time_boxes.watchdog_lock_wait_minutes` (25) is a key of `ops/limits.yaml`, declared in the schema; the
      watchdog reads it with the limits it already loads, and the constant `LOCK_WAIT_SECONDS` no longer exists in
      `org/tools/scheduled/watchdog.py`. `--lock-timeout` still overrides it (the tests use it). A limits file without
      the key fails the run as any unreadable limit does (the alarm and the notification), never a silent default
    traces_to: [R-31, MG9]
    verified_by: >-
      scheduled-suite tests, red first: a limits fixture with 0.05 minutes makes a held-lock run fail at about three
      seconds and one with 0.1 minutes a little later (the bound follows the file); a fixture without the key fails the
      run loudly and the failure is notified; `grep -n LOCK_WAIT_SECONDS org/tools/scheduled/watchdog.py` finds nothing
      (exit status 1); the old test that pinned the constant is replaced by a test that the real value is 25
    validated_by: "moving the lock's time to live is one limit edit whose effect on the watchdog is visible in the same file"
  - id: S0/WP20-R7
    text: >-
      A `records.py check` rule refuses `ops/limits.yaml` unless `time_boxes.merge_lock_ttl_minutes` is less than
      `time_boxes.watchdog_lock_wait_minutes`, which is less than the period of `cadence.watchdog` in minutes (ttl <
      wait < period); a missing key of the three is a finding, not a pass. The rule reads the cadence forms the
      watchdog reads (`hourly`, `daily`, `weekly`, `every N hours`, `every N minutes`, `each reporting window`); a
      test reads every cadence value of the real limits file through both the rule's parser and the watchdog's and
      requires equal minutes, so the two cannot drift
    traces_to: [R-31, MG9]
    verified_by: >-
      tests and a corpus case, red first: 20, 25, hourly passes; ttl 25 with wait 25 fails; wait 60 fails; ttl 30 with
      wait 25 fails; a missing key fails; `every 90 minutes` is read as 90; the real file passes (exit 0 of
      `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`); the parser-agreement test is green
    validated_by: "the next retune of the ttl is refused at the merge gate if it would leave the watchdog's wait below it or above its own period"
  - id: S0/WP20-R8
    text: >-
      The merge gate checks the watchdog's heartbeat under the lock it already holds, after the merges and the
      clean-tree check and before the checks, by calling the watchdog's own `--check-heartbeat` (one implementation,
      the stand-up's: no second parser of the beat or of the threshold of two watchdog periods). A stale, missing or
      future-dated beat appends the one alarm of the stand-up's check (source watchdog, kind alarm, ref
      `watchdog:heartbeat-stale`, pile now) to `ops/inbox/ACE.yaml`, never a second while one is open, and the gate
      commits that file alone, as its own commit on the merged head before the checks run, so the tree checked is the
      tree pushed. The gate never refuses a merge for a stale beat. A beat that cannot be read for a reason other than
      absence (a permission error), a check that fails or runs past 60 seconds, and a machine that has no heartbeat
      path leave the merge going, write no alarm and say so on stderr. No limit is added
    traces_to: [R-31, MG9]
    verified_by: >-
      throwaway-repository tests with a fixture heartbeat file and the gate's `--checks-file` mode, red first: a
      three-hour-old beat (two-period threshold, one-hour cadence) yields one inbox alarm committed before the checks
      and pushed with the merge, and `records.py check` is green on the result; a one-hour-old beat yields none and a
      clean diff; a second run while the alarm is open adds none; a missing file alarms; an unreadable one (mode 000) and
      a check forced to fail or to sleep past its bound do not stop the merge, and the run's exit status is the merge's;
      the alarm commit touches `ops/inbox/ACE.yaml` only
    validated_by: >-
      the worst case for finding a stalled watchdog falls from the two-period threshold plus a stand-up interval (about
      four hours in window 1) to the two-period threshold plus the gap to the next merge; the stand-up's timed check
      stays as the backstop for a day with no merges
  - id: S0/WP20-R9
    text: >-
      The watchdog fast-forwards first and runs the code it just fetched: with `--sync` it fetches and fast-forwards
      `origin/<branch>` at the very start of a run; if `watchdog.py` itself then differs from the file that was
      loaded, the run re-executes itself once, through uv with the same arguments (a guard variable stops a second
      hop), so a fix reaches the watchdog on the run after it lands, not the one after that. A fetch or fast-forward that
      fails fails the run as today, with the alarm; a worktree that is not clean is still refused before any of it
    traces_to: [R-31, MG9]
    verified_by: >-
      a test with a bare remote and a clone (the scheduled suite's `remote_setup`), red first: a commit that changes a
      marker in `watchdog.py` is pushed, the clone's watchdog is run with `--sync`, and the output shows the new marker in
      that same run; a second hop is refused (the guard); a non-fast-forwardable clone fails the run with the alarm; a
      dirty clone is refused before the fetch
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
    text: >-
      The lock waiting of one watchdog run is bounded in total, not per wait: the failure entry's `publish` in
      `fail()` gets the time the run's `watchdog_lock_wait_minutes` still has, with a floor of one immediate attempt,
      so a run that waited the whole bound for the lock waits no more for the failure entry, and the notification goes
      out right after. The worst-case lock waiting of a run is the bound once, and the docstring says so
    traces_to: [R-31, MG9]
    verified_by: >-
      a scheduled-suite test with a small limit and a lock that stays held, red first: the run's total lock waiting
      (measured from the run's start to its exit) is below the limit plus one second, where today it is near twice the
      limit; the failure is still logged, alarmed and notified
    validated_by: "a hold at the top of the hour no longer delays the alarm to about minute 50 (fix-unit review, finding 1)"
  - id: S0/WP20-R12
    text: >-
      The scheduled suite's test of the held lock cannot hang: if the wait bound is removed, the test fails by an
      assertion within a stated bound, and does not run until a job timeout. The test stays deterministic (no
      real 25-minute wait)
    traces_to: [MG9]
    verified_by: >-
      the test is red first against a planted defect (the bound dropped from `merge_lock`, in a scratch copy), failing
      in under 60 seconds with an assertion message and exit status 1 of the pytest run, not by an external kill; green on
      the real code; the test's bound is a number in the test file, stated there
    validated_by: "a regression in the bound shows as a red merge gate, not a hung one (fix-unit review, finding 2)"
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
      existing tests on one job per cadence key, the fields and no restated interval stay green; `git diff` of the
      unit shows no change to a `prompt:`, `runner:`, `cadence:` or `brief:` line
    validated_by: "a reader of the job files, and S0/WP17 building `org/cadences.yaml`, finds which wait is an event and which schedule catches what no event reported"
  - id: S0/WP20-R14
    text: >-
      Every rule-file and limit change this package makes is logged as the ACE's call naming the file in `evidence`, and
      every change to `ops/limits.yaml` has a `history` entry with its `call`: the three blocks of the limits block above, the
      schema change, and `org/PROTOCOL.md` §12 and §14. `org/tools/` (the gate, the watchdog, the records rules, their
      tests, the job files) are records-tool and scheduled-job code, not rule files, and need no call of their own
    traces_to: [MG9]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0 on `dev` after each unit that
      touches `org/schemas/limits.schema.yaml`, and a merge of that unit without the register call is red (rule
      `rule-change-unlogged`, shown once in U2's report); `ops/limits.yaml`'s `history` has one entry per block
    validated_by: "the limits' history shows each change and its reason, and no retune is unlogged (PROTOCOL §14)"
blast_zone:
  - "org/tools/merge_gate.py"
  - "org/tools/tests/wp20/**"
  - "org/tools/tests/wp2b/test_wp2b_merge_gate.py"   # only if an existing assertion on CHECKS or the summary output must move with U2; named in that unit's report
  - "org/tools/tests/corpus/**"   # new case files for the two new rules only
  - "org/tools/recordslib/rules/inflight.py"
  - "org/tools/recordslib/rules/limits_order.py"
  - "org/tools/recordslib/worklog_flight.py"   # the one counting function (R5); a new module
  - "org/tools/scheduled/watchdog.py"
  - "org/tools/scheduled/tests/**"
  - "org/tools/scheduled/jobs/standup.yaml"
  - "org/tools/scheduled/jobs/clean_rebuild.yaml"
  - "org/tools/scheduled/jobs/running_skeleton.yaml"
  - "org/tools/scheduled/jobs/register_audit.yaml"
  - "org/tools/scheduled/jobs/sync.yaml"
  - "org/schemas/limits.schema.yaml"
  - "ops/limits.yaml"   # the ACE's hunks only (R14)
  - "org/PROTOCOL.md"   # §12 and §14 only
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
    - "ops/limits.yaml (the ACE writes it; `org/records.yaml`): three blocks, each with its history entry and its `call`, carried on the unit branch as the ACE gives them so that schema and data land in one merge. (1) `testing:` (below, U2). (2) `concurrency.work_packages_awaiting_acceptance_per_subsystem: 3`, and a comment on `work_packages_in_flight_per_subsystem` that carries R5's definition in one line (no value changes; U4). (3) `time_boxes.watchdog_lock_wait_minutes: 25` (U5). The three blocks are requested together in one logged call naming `ops/limits.yaml` and `org/schemas/limits.schema.yaml`. The tier map's `scheduled` tier and any path of R4's table that escapes are the ACE's values, and may change after U3's report by a second call"
    - "org/schemas/limits.schema.yaml (S0's, a shared file under `org/schemas/**`): declare the `testing` block, the new concurrency key and the new `time_boxes` key; units U2, U4 and U5 each add their own section, so their merges go one after another, each rebased by its author; the schema change is an org/schemas change and needs the ACE's logged call naming the file (rule `rule-change-unlogged`)"
    - "org/PROTOCOL.md (a shared file, the ACE's): §12's sentence that the gate runs the five checks becomes `the checks of the tier the diff's paths set (ops/limits.yaml, testing)`, and §14 gains one sentence defining in flight and awaiting acceptance; rule text lands at the phase boundary or under the ACE's logged call (OD-20, IN-ACE-9), which this request asks for, naming the file"
    - "pyproject.toml (root) and uv.lock (shared files): add `pytest-xdist` to the root `dev` group (U1); the lock is rewritten by uv; pure Python (with `execnet`), so the toolchain test's wheel check on both architectures stays true; CI's commands are not changed"
    - "org/tools/ (`merge_gate.py`, the watchdog, `recordslib/`, the job files) are S0's tools, edited through units; `org/tools/records.py` is not edited (the new rules are discovered by `check`, and no command is registered)"
team:
  - {role: build-engineer, units: 7, points: 17}
  - {role: reviewer, units: 7, points: 3}
depends_on: [S0/WP1a, S0/WP2b]
---

# S0/WP20 — the merge gate's test tiers, the in-flight limit and the watchdog's wait

## Purpose

The step-back at the end of phase 0 studied one day of the organisation's own records and the ACE adopted three of
its proposals, with the events-not-waits direction (DIR-39): `ops/briefs/S0-step-back-phase-0-report.md` sections 1
(tier the merge gate by path), 3 (define the in-flight limit and cap delivered packages separately) and 4 (the
watchdog's wait as a limit, and a heartbeat check at the merge gate), and the hardening items the WP1a acceptance
sent forward. This package builds them, as data the ACE tunes and checks a tool makes, in one place each.

The cause it removes: the merge gate held the lock about 7.7 minutes on every merge, a records-only change included,
because the main suite is 90 percent of the hold (report, section 1); waits of up to 14 minutes were queue time
behind those holds. The limit of IN-ACE-39 moved in meaning three times while its value stayed 2 (a shadow retune);
and the watchdog's 25-minute wait was a constant that had to stay above a limit in another file.

Reading of "adopted": the ACE's call that adopts the report (OD-31 as the brief calls it) is cited by the PM at
approval; I could not read it from `dev` (see the report to the ACE). What is built is what the report's sections 1, 3 and 4
say, and from section 2 only the rows R13 lists.

## The limits the ACE writes (R14)

Values are the report's; the first three are keys with a value, the tier map is the ACE's and is provisional until U3's table.

```yaml
testing:
  unit_review: touched            # the unit's tests and ruff on touched paths; run by the builder, rerun by the fresh reviewer
  merge_gate_tiers:               # by the paths a merge touches; highest tier touched wins; a path with no prefix is full
    records:
      paths: [ops/logs/, ops/inbox/, ops/briefs/, ops/trades/, ops/records/, ops/work-packages/]
      checks: [ruff-check, ruff-format, records-check]
    scheduled:
      paths: [org/tools/scheduled/]
      checks: [ruff-check, ruff-format, records-check, scheduled-pytest]
    full:
      checks: [ruff-check, ruff-format, pytest, scheduled-pytest, records-check]
  merge_gate_pytest_workers: 1    # the ACE sets it from U1's measurement (the report suggests trying 4)
  ci_on_dev: full, both architectures, every push   # unchanged; the backstop for the gate's narrowing
  full_suite_schedule: cadence.clean_rebuild        # the 6-hourly full run on dev's head; names the cadence, does not restate it
  pre_release: full, clean rebuild, pin and link checks, acceptance reports
concurrency:
  work_packages_in_flight_per_subsystem: 2                  # unchanged; started and not yet delivered (R5)
  work_packages_awaiting_acceptance_per_subsystem: 3        # delivered and not accepted, returned or dropped; an estimate, not a fit
time_boxes:
  watchdog_lock_wait_minutes: 25  # must satisfy merge_lock_ttl_minutes (20) < this < cadence.watchdog (60) (R7)
```

Only `merge_gate_tiers` and `merge_gate_pytest_workers` are read by code here; `unit_review`, `ci_on_dev` and
`pre_release` state current practice as keys the ACE can see and tune (DIR-38) and are read by no tool; `full_suite_schedule`
is read by the `clean_rebuild` job once S0/WP10 gives it a command. A default below says why they stay.

## Definition of good

A records-only merge through the real gate finishes its checks in under a minute and the run's last line says its
tier; a change to any code, rule, schema, `.claude/**`, `ops/limits.yaml` or unclassified path runs all five checks
as today, with the workers count the ACE set; `records.py check` refuses a start that breaches either cap and a retune
of the lock's time to live that breaks ttl < wait < period; the watchdog takes a merged fix on the same run, reads no
future heartbeat as fresh, waits for the lock once at most per run, and its lock test cannot hang; a stalled watchdog
is found on the next merge; nothing is built that no one reads.

## Definition of good enough

S0/WP20-R1 to R14 met, shown by: the measurement brief (R1) and the per-prefix table (R4), both before the tier map
merges; one real records-only merge and one real code merge through `merge_gate.py` on throwaway branches of a clean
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
| R6 to R7 (the watchdog's wait and its ordering) | R-31 (alarms reach the ACE at once; the watchdog carries them); the report, section 4 | MG9 | scheduled-suite tests, rule tests | ttl < wait < period |
| R8 (the gate's heartbeat check) | R-31; the report, section 4; DIR-39 | MG9 | throwaway-repository tests | a stalled watchdog is found at the next merge |
| R9 to R12 (hardening) | R-31; the WP1a acceptance (register `2027-01-01T01:53:38Z`) and `ops/briefs/S0-WP1a-fix-unit-review.md` findings 1 to 3 | MG9 | scheduled-suite tests, red first | the alert path is bounded and current |
| R13 (events, backstops) | DIR-39; the report, section 2 | MG9 | job-file test | which wait is an event |
| R14 (logged calls) | `org/PROTOCOL.md` §14 | MG9 | `records.py check` | every retune is in the history |

## Team (the T8 template)

- **build-engineer**, 7 units, 17 points: all units. Python tooling through uv only; tests first, each failing before its change and
  passing after, both outputs pasted (`.claude/agents/build-engineer.md`). No addition to the template: the planted
  fixtures for the scheduled tests and the throwaway-repository harness already exist (`org/tools/scheduled/tests/`,
  `org/tools/tests/wp2b/wp2bhelpers.py`), and the unit's author writes the red tests first as a separate commit.
- **reviewer**, 7 units, 3 points: a fresh reviewer for every unit, who reruns the unit's checks. Specialist at approval and acceptance:
  the code-reviewer (`org/work-package-types.yaml`, T8). No trust-reviewer: no boundary B1 to B13 is touched (the gate
  decides what to run, not a status); I did not add the systems architect: no contract is provided or consumed.

Units total 17 build points and 3 of review, 20 in all; the plan's scale is 1, 2, 3, 5, 8, 13, 21, so the estimate is 21, the cap (as
S0/WP2b's was). That is the honest size: see open decision 3 for a split.

### Indicative units *(default; the PM cuts them, each at most 8 points and about 2 hours; titles for the gate are `S0/WP20-U<k>: <summary>`)*

| Unit | Points | Blast zone | Content | Starts after |
|---|---|---|---|---|
| S0/WP20-U1 | 2 | `pyproject.toml` (root dev group), `uv.lock`, `org/tools/tests/**` (isolation fixes only), `ops/briefs/S0-WP20-workers-measurement.md` | R1: add `pytest-xdist`; measure one, two, four and all workers and the chosen count three times, on the gate's real command; fix or pin the tests that fail only under workers; the brief with before and after | nothing |
| S0/WP20-U2 | 3 | `org/tools/merge_gate.py`, `org/tools/tests/wp20/**`, `org/schemas/limits.schema.yaml` (the `testing` section), `ops/limits.yaml` (the ACE's `testing` hunk) | R2, R3, and R4's summary line: tier map read from the merged tree, classification by diff, the named checks, the workers argument, exit 2 on a bad map; the records-tier and full-tier stub tests | U1's brief is merged |
| S0/WP20-U3 | 2 | `org/tools/tests/wp20/**` (new file), `org/PROTOCOL.md` §12 | R4's per-prefix table: plant a defect per prefix of the records and scheduled tiers; run the tier's checks and the full suite; report escapes to the ACE for a move to `full`; a test that the real map has no escaping prefix; the §12 sentence | U2 |
| S0/WP20-U4 | 3 | `org/tools/recordslib/worklog_flight.py`, `org/tools/recordslib/rules/inflight.py`, `org/tools/tests/wp20/**` (new file), `org/tools/tests/corpus/worklog/**`, `org/schemas/limits.schema.yaml` (the concurrency key), `ops/limits.yaml` (the ACE's hunk), `org/PROTOCOL.md` §14 | R5: the counting function, the rule, the planted sequences, the corpus case | nothing (its schema merge goes after U2's) |
| S0/WP20-U5 | 2 | `org/tools/recordslib/rules/limits_order.py`, `org/tools/tests/wp20/**` (new file), `org/tools/tests/corpus/**`, `org/tools/scheduled/watchdog.py` (the limits reading and the constant only), `org/tools/scheduled/tests/**`, `org/schemas/limits.schema.yaml` (the time box), `ops/limits.yaml` (the ACE's hunk) | R6, R7: the key, the watchdog reading it, the ordering rule, the parser-agreement test | U4's schema merge |
| S0/WP20-U6 | 3 | `org/tools/scheduled/watchdog.py`, `org/tools/scheduled/tests/**`, the five job files' `note:` lines | R9 (fast-forward first, the re-exec), R10 (future-dated), R11 (the failure path's total bound), R12 (the test's bound), R13 (the job notes) | U5 |
| S0/WP20-U7 | 2 | `org/tools/merge_gate.py`, `org/tools/tests/wp20/**` (new file), `org/tools/scheduled/watchdog.py` (`--check-heartbeat` only: a distinct exit status for an unreadable beat) | R8: the heartbeat check under the lock, the alarm commit, the never-refuses rules | U2 and U6 |

U1, U4 and the start of U5 run in parallel; U2 waits for U1's brief; the three merges that touch `limits.schema.yaml` go
in the order U2, U4, U5; `watchdog.py` is touched by U5, U6 and U7 in that order; `merge_gate.py` by U2 and U7 only.

## Contracts and boundaries

Provided: none. Consumed: none; the inputs are S0's own data (`ops/limits.yaml`, the worklog, the heartbeat file outside the
repository). Boundaries B1 to B13: none touched. Capabilities: the merge gate, the watchdog and the records tool's rules
are S0's (`docs/design/capability-map.yaml`).

## Risks

- **U1's cost is unknown.** The suite has 1500 tests, many `test_real_*` over the real tree and some on the real merge lock's
  directory; under workers some may collide. The unit has a time box of two hours; if more than ten tests need pinning, the PM stops and reports (the unit is then 3 or 5 points, and the PM re-states the package estimate to the ACE before the next unit starts).
- **A records-only diff that a `test_real_*` test catches** is the report's one unknown; R4 answers it by runs and may
  leave only `ops/logs` and a few prefixes in the cheap tier. The hold saved then shrinks, the safety does not.
- **The enforcement of R5 stops a PM appending a `started` line.** That is its purpose; a legitimate late entry has no `ts` at
  or after the rule's own start to breach with if it is logged as a correction of an earlier line. The cost of a wrong cap is
  one limit edit by the ACE.
- **The gate calls the watchdog's script** (R8): a second `uv` startup under the lock (about a second) and a dependency on
  the script's inline metadata resolving offline; the 60-second bound and the never-refuses rule keep the lock's time to live safe.
- **Re-exec (R9)** changes how the launchd job runs: the same command, one extra hop; the only way to see it live is a run on the chief
  engineer's machine after he updates the worktree, so the live proof is a request to him, not a step here.
- **The estimate is at the cap**: one package of seven units holds one of S0's two in-flight slots
  (`work_packages_in_flight_per_subsystem`), which is the reason not to split (open decision 3).

## Checks by exit status (each run from the repository root of a clean clone; each must exit 0)

- `UV_PYTHON_PREFERENCE=only-managed uv run ruff check org/tools`
- `UV_PYTHON_PREFERENCE=only-managed uv run ruff format --check org/tools`
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q`
- `env -u UV_PYTHON_PREFERENCE uv run --no-project --managed-python --with pytest --with pyyaml --with jsonschema python -m pytest org/tools/scheduled/tests -q`
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`
- the same main suite with the chosen workers: `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q -n <count>` (R1)
- `! grep -n LOCK_WAIT_SECONDS org/tools/scheduled/watchdog.py` (exit 0: the constant is gone)

## Agent's defaults

- **Tier names and order.** `records` < `scheduled` < `full`; paths are prefixes ending in `/`, matched by the longest prefix, so
  `org/tools/scheduled/` is more specific than `org/tools/` (which has no tier and is full).
- **The diff the gate classifies** is the merged head against `origin/<base>` after the fetch, so what is classified is what will be pushed.
- **Workers count** applies only to the check named `pytest`; the scheduled suite (about 45 seconds) and the ruff and records checks stay single-process.
- **Keys read by no tool.** `unit_review`, `ci_on_dev`, `pre_release` are carried as the ACE adopted them, with a schema
  that accepts a string, so DIR-38's single place for the testing layers exists; if the ACE prefers the block to hold only what code reads, they drop and nothing else changes.
- **`full_suite_schedule`** names `cadence.clean_rebuild` instead of restating six hours, so the interval has one home
  (`test_no_job_restates_an_interval` stays true).
- **A returned package counts as in flight** from its `returned` line until its next `delivered` (it goes back into execution
  with its list, `org/lifecycle.yaml`); the lifecycle has no second `started` line for it.
- **R5's rule applies from a date read from data**: the `ts` of the history entry that adds the awaiting key, not a constant in the code.
- **The future-dated beat** tolerance is five minutes, a constant named and explained in the script (clock skew), not a limit.
- **The gate's alarm commit** uses the committer identity of the gate's worktree, message
  `S0/records: watchdog heartbeat-stale alarm (merge gate)`, and is made only when `ops/inbox/ACE.yaml` is the single changed file.
- **The window-2 data** is the gate's stderr line in each PM's own run log, as window 1's was read from log files; no record type is added.
  The trigger for building the notifying queue stays the report's: window-2 median wait above `gates.latency_target_hours` after tiering.
- **Hand steps** are logged in the worklog with `note: manual`. Constraints that bind every unit: Python only through uv; the
  repository is public (no secret, private path or personal name); no AI attribution in commits or documents; never a push to
  `main`; `dev` never rewritten; product documents name no model vendor; images, containers and volumes `glassbox-` prefixed and removed.

## Open decisions

1. **The backstop for the gate's narrowing until S0/WP10.** The report keeps CI on every push to `dev` (full, both architectures, about
   5 minutes) and adds a 6-hourly full run on `dev`'s head, folded into `cadence.clean_rebuild`, whose command waits on S0/WP10. This package
   records the key and names it. Is CI on every push enough until WP10 delivers the command, or must this package give the
   `clean_rebuild` job a full-suite command now (a host job the chief engineer would have to load)? Default: CI is enough.
2. **Refuse or report the caps.** R5 has `check` refuse a `started` line that breaches either cap, so a PM cannot append it. If the ACE would rather see the
   breach than have it refused (an exception by reading, as IN-ACE-39 was), the rule becomes a finding that does not turn the gate red. Default: refuse; the exception is a limit edit with a history entry.
3. **One package or two.** At 20 points in units the package is at the cap. The natural seam is the gate side (U1 to U3 and U7, 9 build points) and
   the limits and watchdog side (U4 to U6, 8 build points), which share `merge_gate.py` through U7 only. I recommend one package: two packages would
   use both of S0's in-flight slots, and U7 would still wait on both. If the ACE splits, U7 goes with the second.
4. **How much of DIR-39 is built now.** R13 builds only the gate's heartbeat check and names the rest; every other event trigger needs a
   session or a task started by someone with the permission (the ACE or the chief engineer), or a command whose owner has not landed it
   (S0/WP10, S10's skeleton, S0/WP17's `org/cadences.yaml`). Does the ACE want any of them pulled into this package, or is naming them the adoption?
