---
id: S0/WP24
title: the gate and CI agree, a red CI is noticed, an alarm reaches the inbox when it is raised, and no check turns red by time alone (the tooling calibration after the CI incident of 2027-01-01)
type: T8
subsystem: S0
status: draft
approval: the ACE, for S0's own work (org/PROTOCOL.md §4; T8 is not a PM self-approval type); in the register
acceptance: the ACE, in ops/records/S0/WP24.yaml and the register
goals:
  - {id: S0/WP24-G1, text: "what passes the merge gate passes CI: the gate runs every step CI runs, in an environment that carries nothing from the developer's shell, and it refuses a merge while the latest completed CI run on `dev` is red, apart from a merge marked as the CI fix (the incident: `dev` was red on CI for about 8.5 hours and 34 runs while the local gate stayed green)"}
  - {id: S0/WP24-G2, text: "no red CI on `dev` goes unnoticed for more than `alarms.dev_red_hours`: the watchdog reads CI on `dev`'s head and reaches the ACE, so the dev-red trigger no longer depends on the gate's exit codes alone"}
  - {id: S0/WP24-G3, text: "an alarm reaches the ACE's inbox when it is raised, whoever raises it, and no check or merge is blocked by elapsed time alone: `dev` never goes red with nothing changed (the incident: a hand-raised alarm wrote no inbox item, and the one-hour rule turned the records check red with no new commit)"}
  - {id: S0/WP24-G4, text: "the hand-overs of a record cannot collide unseen: the closers of an alarm are shown where a writer looks, a second record with an id that exists on another branch being merged is refused before the merge"}
  - {id: S0/WP24-G6, text: "the merge lock is held for seconds, not for the checks' minutes, when a merge cannot interact with the merges that land while it runs: optimistic concurrency, falling back to the lock as today whenever there is doubt (the ACE's addition at approval, 2027-01-01: stop locking everything up)"}
  - {id: S0/WP24-G5, text: "the timing tests of the merge lock fail only when the product is wrong: no fixed wait stands in for an event, and the test environment carries no ambient variable that hides a defect (the light form the ACE approved: a scan and a fixture)"}
non_goals:
  - "role files, briefs and the ACE's own practice: the changes to `.claude/agents/pm.md` (report by message only, settle what a spec answers, the check-and-status and environment and load lines of a unit brief, CI checked on `dev`'s head after each merge, no force-push of a handed-off branch, a hand-raised alarm told to the gate PM in the same turn, named closers and one author per record), a freeze order that names what it covers, a limits change that sweeps every document stating the limit, the once-only report of a blocked item to the chief engineer, and the ACE's default for pull requests from `dev` to `main` are the ACE's own (its debrief, section Calibration: what the ACE changes now) and are not units here"
  - "the chief engineer's acts, each named in the delivery record and not done by an agent: reloading the watchdog's launchd agent (moving it to fixed clock minutes with `StartCalendarInterval`), the guard hook that enforces the Edit and Write rule (a permission change), merging to `main`, release tags and repository settings"
  - "any change to CI itself (`.github/workflows/**`, S0/WP15's): CI stays full, on both architectures, on every push to `dev`; this package makes the gate agree with it and reads its result, and changes neither its steps nor its pins"
  - "the amd64 run in the gate: the gate runs on the developer's machine, which is arm64; the amd64 runner is CI-only, named as such (R1), and its result reaches the gate through the CI read (R2)"
  - "the merge gate's test tiers and the worker count (S0/WP20), the lock's queue and the spool (S0/WP22): this package adds checks and steps to the gate beside them and changes none of their rules, files' meanings or limits"
  - "a freeze flag (the debrief's item: a flag the watchdog and the gate PM's stamp respect) and a gate that refuses merges during a freeze: out, the ACE's ruling at approval. Pull requests from `dev` to `main` now open only on green CI, so a freeze is rarer; it becomes a package of its own only if a freeze recurs. R8 is therefore not used, and there is no unit for it. Nor does this package make the gate read open alarms to enforce `org/PROTOCOL.md` §13's block of merges (the gate does not read alarms today)"
  - "a change to who may write or close a record, to the alarm triggers or to their closers: R6 shows the closers as they are in `org/signals.yaml` (ruling d)"
  - "a mutation-testing framework, hand-written mutants for the WP22 lock tests, and a repeated run of the timing tests in CI: out, the ACE's ruling at approval (R9 is the scan and the fixture only)"
  - "a stamp tool for the gate PM: the stamp is still committed by the gate PM's own session"
  - "the demonstrator's package (S0/WP23) and its check that exited 0 for the wrong reason: a lesson for briefs (the ACE's), and the rule of this package's R1 to R9 is that each check states what a pass certifies"
deliverables:
  - {id: S0/WP24-D1, path: "org/tools/merge_gate.py (the scrubbed environment, the added CI steps, the fresh checkout, the CI read and the mark, the id refusal, the optimistic merge) and org/tools/tests/wp24/ (new)", serves: [S0/WP24-G1, S0/WP24-G4, S0/WP24-G6]}
  - {id: S0/WP24-D2, path: "org/tools/recordslib/ci_status.py (new: the one reader of CI's result on `dev`, used by the gate and the watchdog)", serves: [S0/WP24-G1, S0/WP24-G2]}
  - {id: S0/WP24-D3, path: "org/tools/scheduled/watchdog.py and org/tools/scheduled/tests/ (the `ci-red` and `ci-unreadable` checks, the missing alarm item copied)", serves: [S0/WP24-G2, S0/WP24-G3]}
  - {id: S0/WP24-D4, path: "org/tools/recordslib/append.py (the alarm's inbox item, the closers in the help and in the refusal)", serves: [S0/WP24-G3, S0/WP24-G4]}
  - {id: S0/WP24-D5, path: "org/tools/recordslib/check.py, org/tools/recordslib/findings.py, org/tools/recordslib/rules/inbox.py, org/tools/recordslib/rules/register.py (time-only findings are warnings), org/tools/recordslib/rules/ids.py (new: one id on one record) and their planted cases under org/tools/tests/corpus/", serves: [S0/WP24-G3, S0/WP24-G4]}
  - {id: S0/WP24-D6, path: "org/tools/tests/ (the test environment, the scan for fixed waits, the polling helper) and org/tools/scheduled/tests/conftest.py", serves: [S0/WP24-G5]}
  - {id: S0/WP24-D7, path: "org/tools/recordslib/loader.py (`pattern_regex`) and org/tools/tests/core/test_pattern_regex.py (S0/WP24-U1, in progress)", serves: [S0/WP24-G4]}
  - {id: S0/WP24-D8, path: "the ACE's hunks in org/signals.yaml, org/records.yaml, org/schemas/inbox.schema.yaml (its description), ops/limits.yaml (the gate's check names in the tier map; the checks' inputs for R12) and org/PROTOCOL.md (§12 and §13, a few sentences), under one logged call (R11)", serves: [S0/WP24-G1, S0/WP24-G2, S0/WP24-G3, S0/WP24-G4, S0/WP24-G6]}
requirements:
  - id: S0/WP24-R1
    text: >-
      **The gate runs every step CI runs, in a clean environment.** Each check of the merge gate runs as a process whose
      environment is built, not inherited: `env -i` with a fixed minimal `PATH`; a fresh, empty `HOME` made for the run
      and removed after it; no global or system git configuration (`GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` set to
      `/dev/null`, so no identity); `PYTHONDONTWRITEBYTECODE` unset however the caller's shell sets it; and only what
      the checks need to run without downloading passed through from the caller (uv's cache directory and its managed
      Python directory, `UV_PYTHON_PREFERENCE=only-managed`). The gate's own git calls (fetch, merge, push) keep the
      caller's environment; only the checks are scrubbed. The checks in `CHECKS`, still the one place they are written,
      are those of `.github/workflows/ci.yml`: `uv lock --check`, `ruff check` and `ruff format --check` over the
      repository as CI runs them (the gate ran them over `org/tools` only), `build/ci/pin_check.py`, `pytest build/ci/tests`,
      `records.py check`, `pytest org/tools/tests`, `pytest tests/design`, the host-job tests and the link check (run
      with the pinned `lychee` when it is on `PATH`; when it is not, the gate says `link-check: not run (lychee
      absent)` on stderr and the result line of R2 stands in, never a silent pass). After the checks pass in the
      merging worktree, the gate runs them again in a fresh checkout of the merged commit (a new directory made with
      `git worktree add --detach`, removed after the run), so a file that is ignored or untracked in the developer's
      worktree cannot make a check pass; the clean-tree and unchanged-HEAD rules of the gate apply to that checkout too
      (a check that leaves an untracked file there, as the drain tests did, is red). A test reads `ci.yml`'s steps and
      requires that each `run:` command is the argv of a `CHECKS` entry or is named in a `CI_ONLY` table in
      `merge_gate.py` with its reason (the amd64 runner, the architecture echo, the markdown listing that feeds the link
      check); a step added to CI and to neither turns the test red, so the two cannot drift. Test files, not the gate,
      also stop depending on the shell: the suites' `conftest.py` removes `PYTHONDONTWRITEBYTECODE` from the environment
      of every test (R9)
    traces_to: [R-13, MG9]
    verified_by: >-
      **What a pass means: a gate that exits 0 has run, in an environment carrying nothing from the caller's shell, every
      step CI runs on arm64, in a fresh checkout of the tree it pushes; the only steps it did not run are named, with
      why.** Tests in `org/tools/tests/wp24/`, each written first and red: a stub check that prints its environment runs
      under the gate with `PYTHONDONTWRITEBYTECODE=1`, a global git identity and a populated `HOME` in the gate's own
      environment, and sees no such variable, an empty `HOME` that is not the caller's and no `user.name`; the drain
      defect replayed (a check that writes a `__pycache__` into a repository with no `.gitignore`, run with
      `PYTHONDONTWRITEBYTECODE=1` in the caller's shell) is red under the gate and was green before; the design defect
      replayed (a copy of `docs/design/decomposition.md` with the PM cap changed and the design test as the check) is
      red; a file that is ignored in the worktree and needed by a check makes the fresh-checkout run red while the
      worktree run is green; a copy of `ci.yml` with one added step turns the parity test red, and the real `ci.yml`
      is green; `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/merge_gate.py --help` still exits 0; the WP2b gate
      tests pass, edited only where they name `CHECKS`' length or order (named in the unit's report). The unit
      reports the wall time the scrubbed run and the fresh checkout add, on an idle machine, on the full tier
    validated_by: >-
      the incident replayed in the gate's own terms: a tree whose PM cap is stated wrongly and whose drain tests leave
      bytecode is refused by the gate in a shell that sets `PYTHONDONTWRITEBYTECODE=1`, as CI refused it
  - id: S0/WP24-R2
    text: >-
      **The gate reads CI's result on `dev` and refuses a merge while it is red, apart from a marked CI fix.**
      `org/tools/recordslib/ci_status.py` is the one reader: it asks the repository's CI (default `gh run list --branch dev
      --workflow ci --json ...`, the `gh` the PMs already use; the tool reads no token and prints none) for the completed
      runs of the workflow on `dev`, newest first, and returns the newest completed run that is not cancelled (a run on
      `dev` is never cancelled by the workflow's own concurrency rule), with its commit, its conclusion and the time
      it completed, and whether a newer run is still pending. A run is red when its conclusion is not success; it is red
      for both architectures if either job failed. After taking the lock and fetching, and before any merge, the gate
      reads it: when the newest completed run is red it refuses, exit 5, naming the check `ci-on-dev`, the run, the commit
      and the time it turned red, and pushes nothing. A pending run on `dev`'s head does not clear an older red: the
      newest completed one stands. **The mark.** A merge is marked as the CI fix by `--ci-fix <alarm id>`: the id must be
      an alarm of trigger `dev-red` that is open in the merged tree (so the merge that raises the alarm may carry the
      mark, and so may a later merge under it), else the gate exits 2 before it takes the lock. A marked merge runs the
      read, prints that it is red and marked, and goes on; the gate adds a trailer line `CI-fix: <alarm id>` to the merge
      commit's message. A merge that is not marked is never let through by the mark's existence. The gate prints a line
      `merge-gate-ci: result=<green|red|pending|unreadable> run=<id> commit=<sha> fix=<id|none>` on stderr before its own
      summary line (S0/WP20-R4's line is not edited). A CI result that cannot be read (no `gh`, no network, an error)
      does not block and is printed loudly as `result=unreadable` (decision b: warn and merge), and R3's check reports it at
      the watchdog's next run
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: while the latest completed CI run on `dev` is red, no unmarked merge reaches `dev`, and a
      marked one names an open dev-red alarm; the mark does not certify that the merge fixes anything, CI's next run
      does.** Throwaway-repository tests with a fake `gh` (an executable on a test-only `PATH` that prints canned JSON; no
      network): red as the newest completed run exits 5 naming `ci-on-dev` and the remote has not moved; green merges as
      today; red with a newer pending run still refuses; red, a newer cancelled run and an older green still refuses; a
      red run followed by a green one merges; `--ci-fix A-S0-3` with that alarm open in the merged tree merges and the
      commit message carries `CI-fix: A-S0-3`; the same with an alarm closed, of another trigger, or absent exits 2 before
      any lock; the alarm raised in the very merge that carries the mark is accepted; a `gh` that fails or prints
      garbage gives `result=unreadable` and the merge goes on; the line of the ci result is printed in every case; the
      WP2b and WP20 gate tests pass unedited except where they fake `gh` (named in the report)
    validated_by: >-
      the incident replayed: the local checks green and the fake CI red on `dev`'s head refuses a merge of a branch that
      does not touch the defect, and accepts the marked merge of the fix together with its alarm and its inbox item
  - id: S0/WP24-R3
    text: >-
      **A red CI on `dev` reaches the ACE within `alarms.dev_red_hours`.** The watchdog gains a check `ci-red`
      (`org/signals.yaml`, `watchdog.checks`; the dev-red alarm's text says its trigger reads CI as well as the gate). Each
      run it reads CI with `ci_status.py` (R2's reader) and walks back from the newest completed run through the runs
      that are not success to the last success: the red started when the first run of that streak completed (`counts_from:
      the first failing check` of `org/signals.yaml`). When it has lasted more than `alarms.dev_red_hours` the watchdog, as
      it does for every check, stamps and notifies at once and queues one request for the ACE's inbox: an item of kind
      `alarm`, source `watchdog`, pile `now`, refs `watchdog:ci-red` (the precedent is `watchdog:heartbeat-stale`), its
      text carrying the commit, the run and the age. It is one entry however many runs are red, updated at the
      notification steps of `gates.watchdog_notify_hours`, and not written when an open alarm of trigger `dev-red` already
      exists. It is not written to the chief engineer's inbox: the dev-red trigger reports to him in the weekly report
      (`org/signals.yaml`). A CI result the watchdog cannot read is its own entry at its next run
      (decision b), with ref `watchdog:ci-unreadable`: the check fails loudly and is never green. **The unit first checks whether
      the `gh` credentials reach the launchd agent**: it runs the read in an `env -i` process with only the variables the plist
      template gives the agent (agents never run `launchctl`); if that cannot be shown to work, the check is still built and
      tested against the fake, and the delivery record says that only the gate reads CI until the chief engineer has reloaded
      the agent and seen the entry clear. The watchdog still takes no merge
      lock and commits nothing; because a red CI makes the gate refuse unmarked merges (R2), the request may reach the
      repository only at the marked merge, and the local notification is the immediate record, as for every check
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: a run of the watchdog with CI red on `dev` for longer than `alarms.dev_red_hours` notifies and queues
      one entry, with nothing else changed; with CI green, red for less than the limit, or red under an open dev-red alarm it
      does neither; an unreadable CI is reported, not passed.** Scheduled-suite tests with the fake `gh` and a fixed `--now`:
      green; red for 30 minutes (no entry); red for 90 minutes (notification and one queued request with the three facts
      in its text); red across 34 runs (one entry, streak counted from the first failing run); red with a green run in
      the middle of the list (the streak is the newer one); an open dev-red alarm present (no entry); a second run
      at the same age writes no second request; `gh` absent gives `ci-unreadable` at the very next run, once (not after a wait); the check writes to no
      file of the repository and takes no lock; `records.py check` accepts the edited `org/signals.yaml`; the scheduled
      suite green with the installed plist unchanged
    validated_by: >-
      a replay of the incident's list of runs (one green run, then 34 red) with the fake `gh`, at the time the red turned
      one hour old: the watchdog notifies on that run, about 6 hours before the chief engineer found it
  - id: S0/WP24-R4
    text: >-
      **An alarm's inbox item is written when the alarm is.** `records.py append ops/logs/alarms.jsonl '<line>'` of a raised
      alarm (state `open`), under the merge lock it already takes, appends the alarm line and then, in the same call,
      appends its item to `ops/inbox/ACE.yaml` in the same tree: the next `IN-ACE-<n>` (the larger of the worktree's and
      `origin/dev`'s last number, plus one), `ts` the alarm's `ts`, source the alarm's `raised_by`, kind `alarm`, the alarm's
      text, refs the alarm's id, pile the one `org/signals.yaml` gives its trigger's triage (`now` for a triage of `now`,
      else `office`), state `open`. The item is added as text at the end of `items`, so no earlier byte of the file
      moves. The alarm line is written first (an appended line is never taken back); if the item cannot be written the tool
      exits non-zero, says the alarm was written and its item was not, and the watchdog's pickup below makes it good. A closing
      record writes no item. `org/records.yaml` says the tool writes this item. **The watchdog picks up any open alarm with
      no item**: its `inbox-incomplete` check, which reported such an alarm after `gates.latency_target_hours`, now queues a
      request that copies the missing item for an open alarm in the same way it copies a missing auditor exception, once
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: after an alarm is appended through the tool, by any writer, its item is in the ACE's inbox at
      once, and an alarm that reached the log without one is given one by the watchdog; a hand-raised alarm cannot sit
      without an item.** Tests in `org/tools/tests/wp24/`, each red first: appending an alarm `--as S0` writes its item (every
      field above, checked against `inbox.schema.yaml`), and the inbox file's earlier bytes are unchanged; the pile follows
      the trigger (`dev-red` office, `trust-breach` now); two appends in a row give two numbers; a number already on
      `origin/dev` is not reused; a closing record writes no item; an item that cannot be written (read-only inbox) leaves
      the alarm line and exits non-zero with the message; a line the check would refuse writes neither; an alarm line added
      by hand to a planted tree is picked up by the watchdog once and not twice; the WP2a and WP2b append tests pass
    validated_by: >-
      the incident replayed: a delivery PM appends an alarm by hand with no gate PM involved, and `records.py check` is green on
      that tree at any later `--now` (with R5), where it was red an hour later
  - id: S0/WP24-R5
    text: >-
      **No check or merge is blocked by elapsed time alone.** `records.py check` gives the same exit status on the same tree at
      any `--now` later than the tree's newest record. A rule whose verdict depends on the clock is named in its rule file as
      a clock rule, and its findings are warnings: printed with the findings and counted in the summary, they do not make
      `check`, `append` or the merge gate exit non-zero. The clock rules today are `inbox-missing` (an open alarm or escalation
      with no item after `gates.latency_target_hours`), `inbox-late` (an item made after that target, true for as long as the
      alarm is open) and `register-pm-unaudited` (a PM approval with no audit entry after its limit). `ts-in-future` compares a
      record with the clock in the other direction (a tree that is clean can only become cleaner) and stays an error. Each
      warning has a backstop that is not the merge gate, named in the rule file: the watchdog's `inbox-incomplete`,
      `alarm-stale` and `audit-missed` checks, which alert when the same condition has lasted too long. `inbox-pile` and every
      rule that reads only the tree stay errors. A merge that closes an alarm is therefore never refused by the alarm's own
      finding
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: a tree that passes `check` on the day it is merged passes it on every later day; a defect that only
      time can reveal is reported as a warning and by the watchdog, and the rules that find a defect in the tree alone still
      fail the gate.** Tests with planted trees and a `--now` moved forward by one hour, one day and thirty days, each red
      first: a tree with an open alarm and no item exits 0 at every `--now` and prints an `inbox-missing` warning; a tree
      whose item was made two hours after its alarm prints `inbox-late` as a warning and exits 0; a PM approval without an
      audit entry prints `register-pm-unaudited` as a warning; the same trees with a rule that reads the tree alone broken (an
      item in the wrong pile, a record out of its schema) still exit 1; `ts-in-future` still exits 1; a generic test runs `check` on
      the real tree and on every corpus tree at the recorded `--now` and 30 days later and requires the same exit status;
      `append` does not refuse a line because of a warning; the corpus cases of the three rules are edited to expect warnings
      and named in the unit's report; a test requires that each warning's backstop check exists in `org/signals.yaml`
    validated_by: >-
      the incident replayed: the tree at 16:29Z, with nothing changed since the last green run, is green, and the records
      tool's output carries the warning the watchdog also raises
  - id: S0/WP24-R6
    text: >-
      **The closers are shown where a writer looks.** `records.py append --help` lists, read from `org/signals.yaml` when the
      help is printed and never restated in code, each alarm trigger with its closers as the `--as` a closer uses and the
      `raised_by` its closing record carries (`S0-gate` writes `raised_by: S0`, `ACE` writes `raised_by: ACE`; the two
      spellings are what the incident's refusals confused). The refusal of a close by someone who is not a closer (exit 3)
      names the trigger, the closers with both spellings, and says that a raiser is not a closer unless listed. A close with a
      `raised_by` that does not match the writer's token says which pair it should be. The exit codes are unchanged
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: a writer who reads only the help or the refusal learns, for the alarm at hand, who may close it
      and what to write.** Tests: the help text contains every trigger of the real `org/signals.yaml` and its closers, and
      changing a closer in a copy of the file changes the help; a planted close of a `dev-red` alarm by `S0` (the raiser)
      exits 3 and the message names `S0-gate` and `ACE`, the trigger and `raised_by: S0` for `S0-gate`; a mismatched
      `raised_by` exits 3 with the right pair; the existing closer tests in `org/tools/tests/register/test_alarms.py` pass
      unedited
    validated_by: "a reader of the help alone, given the incident's alarm, names the two possible closers and the line to write"
  - id: S0/WP24-R7
    text: >-
      **A second record with the same id, from another branch, is refused before the merge.** For each record kind that
      `org/records.yaml` gives an `id` pattern (`A-<writer>-<n>`, `Q-<writer>-<n>`, `HT-<n>`, `RK-<n>`) and for the inbox's
      items (`IN-ACE-<n>`, `IN-CE-<n>`), a new rule `id-duplicate` in `records.py check` refuses two records of one kind with
      one id in a tree (`alarm-id-duplicate` is the alarm case already and stays). The merge gate, after its fetch and before
      any merge, takes from each named branch the ids it adds relative to `<remote>/<base>`, and refuses, exit 2 naming the id
      and the branches, when two of the named branches add the same id or when a branch adds an id that `<remote>/<base>`
      gained since the branch was cut. It does this in seconds, before the checks that take minutes. A closing record is not
      an id and is not counted. The unit reports the kinds the rule covers and any `id` pattern it cannot read
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: no two records of a kind with an id pattern can share an id in a tree that passes `check`, and no
      merge that would bring a second one to `dev` starts.** Throwaway-repository tests: two branches each adding `A-S0-4` to
      the alarms log, named together, exit 2 before the first merge and the remote has not moved; one branch adding `A-S0-4`
      when `dev` already has it exits 2; two branches adding `IN-ACE-60` refuse; two branches adding different ids merge; a
      branch adding a closing record for an alarm another branch raised merges; `check` on a planted tree with two `HT-1`
      exits 1 with `id-duplicate` and with two `Q-S0-1` likewise; the corpus has a case for each kind; the run takes less time
      than the fastest check of the gate in the test (no check has started when the refusal prints)
    validated_by: >-
      the incident replayed: the closing record A-S0-4 written on two branches (the gate PM's and the ACE's) is refused at the
      merge that names both, in the first seconds of the run
  - id: S0/WP24-R9
    text: >-
      **The timing tests are bounded by events, not fixed waits, and carry no ambient variable.** (a) A test reads every test
      file under `org/tools/tests` and `org/tools/scheduled/tests` and requires that a call of `time.sleep` is either inside
      the one bounded-polling helper (`wait_for(predicate, timeout, every)`, moved from `org/tools/tests/wp22/queuehelpers.py`
      to a shared helper the WP22 and WP2b tests import) or listed in a data file beside it with the reason (a load generator's
      pause, a deliberate hold of the lock); the scan names each file and line it finds, and the 18 fixed waits there today are
      each replaced or listed. (b) An autouse fixture in each suite's `conftest.py` removes `PYTHONDONTWRITEBYTECODE` from the
      environment of every test and of the processes it starts, so a test cannot pass because the developer's shell has it set.
      Nothing more: no hand-written mutants and no repeated run in CI (the ACE's ruling; the reviewers' own mutation of a unit is
      their practice, not a deliverable)
    traces_to: [MG9]
    verified_by: >-
      **What a pass means: no test waits a fixed time for an event without the wait being named and given a reason, and no
      test's result depends on the shell's bytecode setting.** The scan test is red first on the tree as it is and green after; a
      planted test with a bare `time.sleep(1)` turns it red; a run of the whole suite under `PYTHONDONTWRITEBYTECODE=1` in the
      caller's environment has the same result as one without it, and a planted test that asserts the variable is absent passes
    validated_by: "a reviewer reruns the suites with the variable set and unset and gets the same result"
  - id: S0/WP24-R10
    text: >-
      **A directory pattern of the records catalogue expands its placeholders** (S0/WP24-U1, in progress): `pattern_regex` in
      `org/tools/recordslib/loader.py` expands `<S>`, `WPn`, `<id>` and `<beat>` in a pattern that ends in `/` as it does in a
      file pattern, so `ops/debriefs/<S>/` matches `ops/debriefs/S0/x.md` and not a directory literally named `<S>`. Before the
      fix no debrief file, including the incident's, could pass `records.py check`
    traces_to: [MG9]
    verified_by: >-
      **What a pass means: a path under a placeholdered directory pattern is recognised as that record, and a path that does not
      fit the placeholders (S11, a literal `<S>`, the bare directory) is not.** `org/tools/tests/core/test_pattern_regex.py`, red
      first (commit 216304e on the unit's branch) and green after; `records.py check` exits 0 on a tree that has
      `ops/debriefs/S0/<file>.md`; the catalogue and WP2a tests pass
    validated_by: "the debrief files of the incident pass `check` on `dev`"
  - id: S0/WP24-R11
    text: >-
      **The one logged call and the shared files.** At approval the ACE logs one call naming, in `evidence`, the shared files
      this package changes and their hunks: `org/signals.yaml` (the `ci-red` and `ci-unreadable` watchdog checks and the
      dev-red trigger's sentence on its source), `org/records.yaml` (the note on `ops/inbox/ACE.yaml` that the tool writes an
      alarm's item), `org/schemas/inbox.schema.yaml` (its description only), `ops/limits.yaml` (the new check names in the
      gate's tier map, and R12's one new optional block `testing.merge_gate_check_support`; no other key is added and none is
      retuned), `org/schemas/limits.schema.yaml` (that block) and `org/PROTOCOL.md` (§12: the gate's checks are CI's, in a
      clean environment, in a fresh checkout, with the CI read and the mark, and the lock is held only briefly when the
      merge's supports are disjoint from what landed meanwhile; §13: the alarm's item, and that a finding that depends on time
      alone is a warning). Rule text lands at the phase boundary the ACE names
    traces_to: [MG9]
    verified_by: >-
      the reviewer finds each file's name in the register call's line (`grep -c`, at least 1 each); `records.py check` exits 0
      on `dev` after each unit; `git diff --stat origin/dev` of the package lists none of `org/lifecycle.yaml` or a role file
    validated_by: "a rule change is never unlogged (PROTOCOL §14)"
  - id: S0/WP24-R12
    text: >-
      **Stop locking everything up: the lock is held briefly when a merge's checks do not depend on what landed meanwhile.**
      *Background, adopted only as stated here:* a gate check is a constraint on the merged tree, and each has a **support**, the
      set of paths it reads. Merge A was checked on H+A and merge B on H+B; on H+A+B a check whose support meets only A's changes,
      or only B's, gives the result it already gave and is certified; only a check whose support meets both changes must be run
      again on the joined tree. The tier map and the records catalogue are S0's approximation of the supports.
      **The flow.** The gate fetches, detaches on `<remote>/<base>` at H, merges the named branches and runs the checks (R1's
      environment, the tier's checks as S0/WP20 gives them) **without the lock**. It then takes the lock (the queue's
      `acquire`, for seconds), fetches again and reads the CI result again (R2). If `<remote>/<base>` is still H it pushes, by
      the token check as today. If it has moved to H2, the gate takes the changed paths A of H..merge and, for each of the
      commits in H..H2, its changed paths B, and decides per check c of the tier: re-run c if support(c) meets A **and** meets
      the B of any one of those commits; otherwise c is certified and skipped. It then redoes the merge of the branches onto H2
      (same message), requires that the new merge's own change (paths and blobs, against H2) equals A (else every check
      re-runs), runs the checks it must re-run under the lock, and pushes. A refused push (`dev` moved again) is retried from
      the fetch at most three times and then the whole merge is done under the lock from the start, as today; the gate never
      force-pushes. **A support that is unknown counts as everything.** The gate falls back to holding the lock from the start
      (today's behaviour, and every check re-run) when: the base tree has no tier map or no usable support data; a changed
      path is in no check's support; a commit in H..H2 is not a gate merge (its subject does not fit `MESSAGE_RE`); the
      spool has a request to drain or the heartbeat step has an alarm to commit (each makes a commit of its own that needs its
      checks); the redone merge conflicts. **Support data**, the smallest addition to S0/WP20's map: the map gives a path's
      tier and a tier's checks, so it gives a check a support only as the union of the prefixes of the tiers that list it (and
      all of `full`'s unclassified paths), which is safe but coarse (two `full`-tier files always meet every check). One
      optional block in `ops/limits.yaml`, `testing.merge_gate_check_support`, maps a check name to the path prefixes it
      reads and is read from the base tree like the map (validated: names in `CHECKS`; an absent check is everything); the
      records catalogue (`org/records.yaml`) makes every path it matches part of `records-check`'s support, so a record on both
      sides always re-runs that check. **When a re-run fails** the gate exits 5 naming the check and the two commits whose
      changes it joins (this merge's and the commit of H..H2 whose paths met the support), not only the red check. The
      stderr summary carries `optimistic=<yes|fallback:<reason>>`, the checks re-run and the checks skipped
    traces_to: [R-31, MG9]
    verified_by: >-
      **What a pass means: a merge whose result could not have been changed by what landed while it ran does not wait for the
      lock through its checks; every check whose support meets both changes is run again on the joined tree; and where the
      gate cannot tell it holds the lock as before.** Throwaway-repository tests with stub checks that record their runs, each
      written first and red: (1) two merges with disjoint changes and disjoint supports both land and the second re-runs no
      check; (2) two merges that change different files joined by one check (the incident's limits file and
      `decomposition.md`, with a check whose support holds both) make the second re-run that check and no other, asserted as
      the exact list re-run and the list skipped; (3) a records file on both sides re-runs `records-check`; (4) `dev` moving
      during the push is refused and retried, and after three refusals the merge lands under the lock; (5) a path in no
      check's support, a base with no support block, a non-gate commit in H..H2 and a spool request to drain each force the
      lock from the start and every check; (6) a re-run that fails exits 5 naming the check and both commits; (7) a red
      check before the lock is taken exits 5 and the lock was never held; (8) a redone merge whose paths differ from A re-runs
      every check; the WP2b and WP20 gate tests pass. The unit measures the lock-held time before and after with S0/WP22-U3's
      measure (`records_lock.py waits`), for two concurrent gates, one with a records-tier and one with a full-tier merge,
      and pastes both. Because it changes when the gate holds the lock, a fresh code reviewer reviews it with mutation, as
      for S0/WP20-U2: the reviewer plants a mutant that skips the join test, one that compares file names only, and one that
      treats an unknown support as empty, and each must turn a listed test red
    validated_by: >-
      the incident's pair replayed: a merge of the limits file and a merge of `decomposition.md`, landing one after the other
      with disjoint file names, re-runs the design test on the second and refuses it on the PM cap, while two merges of
      unrelated records and code land without waiting for each other's suites
blast_zone:
  - "org/tools/merge_gate.py"   # U2, U3, U7, U10, each after S0/WP20's units and S0/WP22-U2 (the drain step) have merged there
  - "org/tools/recordslib/ci_status.py"   # new; U3
  - "org/schemas/limits.schema.yaml"   # U10: the optional `testing.merge_gate_check_support` block only, after S0/WP20-U2's `testing` section
  - "org/tools/recordslib/append.py"   # U5: the alarm's item, the help and the refusal (and S0/WP21's skew hunk, merged before)
  - "org/tools/recordslib/check.py"   # U6
  - "org/tools/recordslib/findings.py"   # U6: the warning
  - "org/tools/recordslib/rules/inbox.py"   # U6
  - "org/tools/recordslib/rules/register.py"   # U6, the `register-pm-unaudited` rule only
  - "org/tools/recordslib/rules/ids.py"   # new; U7
  - "org/tools/recordslib/loader.py"   # U1, `pattern_regex` only
  - "org/tools/scheduled/watchdog.py"   # U4, U5, each after S0/WP20-U7
  - "org/tools/scheduled/tests/**"
  - "org/tools/tests/wp24/**"   # new
  - "org/tools/tests/core/test_pattern_regex.py"   # U1
  - "org/tools/tests/corpus/**"   # new case files and the three edited expectations of R5
  - "org/tools/tests/wp22/**"   # U9: the polling helper moved; no assertion of the queue or fairness tests is weakened
  - "org/tools/tests/wp2b/**"   # U2 (tests that name CHECKS) and U9 (the fixed waits)
  - "org/tools/tests/conftest.py"   # U9; new if absent
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "the merge gate and merge lock", owner: S0}
    - {capability: "the scheduled watchdog", owner: S0}
    - {capability: "the records tool's rules, append and schemas", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "org/signals.yaml (the ACE's): two watchdog checks, `ci-red` and `ci-unreadable`, and one sentence on the dev-red trigger's source; the new checks are data the watchdog reads (R3, R11)"
    - "org/records.yaml (the ACE's): the note on `ops/inbox/ACE.yaml` that `records.py append` of an alarm writes that alarm's item (R4)"
    - "org/schemas/inbox.schema.yaml (S0's, a shared schema): the description of who writes `ACE.yaml`; no field changes (R4)"
    - "ops/limits.yaml (the ACE's): the names of the gate's new checks in the `testing.merge_gate_tiers` map, carried on U2's branch as the ACE gives them (the gate refuses a map whose `full` tier lacks a check, S0/WP20-R2); and, on U10's branch, the optional block `testing.merge_gate_check_support` (check name to the path prefixes it reads) with its history entry; no value is retuned"
    - "org/schemas/limits.schema.yaml (S0's, shared): the optional `merge_gate_check_support` block under `testing`, in U10, after S0/WP20-U2's section (R12)"
    - "org/PROTOCOL.md (the ACE's): §12 and §13, a few sentences each, under the logged call of R11; S0/WP20 edits §7, §12 and §14 and S0/WP22 §12 and §13 in other sentences"
    - "org/tools/merge_gate.py, org/tools/scheduled/watchdog.py and org/tools/recordslib/append.py (S0's tools, also edited by S0/WP20, S0/WP21 and S0/WP22): see the unit table for the order; the later author rebases on the one before, never on `dev`"
team:
  - {role: build-engineer, units: 8, points: 16}
  - {role: python-developer, units: 1, points: 2}
  - {role: reviewer, units: 3, points: 2}
depends_on: [S0/WP20, S0/WP22]
---

# S0/WP24 — the gate and CI agree, a red CI is noticed, an alarm reaches the inbox when it is raised, and no check turns red by time alone

## Purpose

On 2027-01-01 CI on `dev` went red at about 08:05Z, at commit 110ebac, and stayed red for 34 runs. The local merge gate stayed
green throughout, and the dev-red trigger reads the gate, so nothing in the organisation noticed. A pull request from `dev` to
`main` kept growing on red CI, and the chief engineer found it at about 15:20Z. Two causes were found, by reproducing CI in a clean
environment:

1. The ACE's limits change raised `pm_sessions` to 12 and left `docs/design/decomposition.md` stating 6. `tests/design` caught it; the
   gate does not run that test. The gate runs five checks (ruff over `org/tools`, the two suites, `records.py check`); CI runs
   `uv lock --check`, ruff over the repository, the pin check, the pin checker's tests, the design tests and the link check as well.
2. Nine drain tests of the merge lock's spool failed in CI. CI lets Python write bytecode; the developer's shell sets
   `PYTHONDONTWRITEBYTECODE=1`. The drain left an untracked `__pycache__` in a fixture repository that had no `.gitignore`,
   and the gate's dirty-tree check refused it. The gate ran in the shell that hides the defect.

The recovery added its own calibration. About an hour after the alarm was raised by hand, the records check turned red on `dev`
with no new commit: a hand-raised alarm writes no item in the ACE's inbox (only the gate PM writes that file), and the rule that the
item must exist within an hour of the alarm expired. The gate PM filed the item late, and the finding moved from `inbox-missing` to
`inbox-late`. The alarm's raiser was refused as its closer (only S0's gate PM and the ACE close a dev-red alarm), and two
closing records with the same id were written on two branches within minutes. Several timing tests of the merge lock's queue needed
fixing, and one fix was returned because it excused an event a mutant then planted. (The debrief also asked for a freeze flag,
because during the freeze the gate PM's liveness stamp, which lives on `dev`, went stale; the ACE took that out at approval, see
the non-goals.) At approval the ACE added one thing the incident did not need but the gate does: the merge lock is held through
the checks, minutes at a time, even when two merges cannot affect each other (R12).

The ACE's debrief (`ops/debriefs/S0/ci-incident-2027-01-01-ace.md`) and the delivery PM's
(`ops/debriefs/S0/ci-incident-2027-01-01.md`) give the whole account; the ACE's lists the defects in the organisation's tools that
this package fixes, test first. This package is those defects and nothing else. Each requirement states, in its verification, **what a
pass means**, because the incident's lesson about checks was that several exited 0 for the wrong reason.

**The shape of the answer.** The gate and CI are made to agree (R1) and the gate reads CI as well (R2), because the gate runs on one
architecture in one shell and CI on two: the amd64 runner cannot be run locally, and a result read is the only check of it. The
watchdog reads CI too (R3), because it runs on a clock and detects absence, which is what a red CI nobody mentions is. The
alarm's inbox item and the closers move from people's memory to the tool that writes the alarm (R4, R6), the clock rules stop
being merge blockers (R5), and two smaller defects (the same id on two branches, the timing tests' environment) are closed at their
source (R7, R9). R10 is a loader fix already in progress that the debrief files needed. R12 lets a merge whose checks cannot be
affected by what lands meanwhile give up the lock while it runs its checks.

**Every requirement is the smallest change that meets it** (the ACE's ruling at approval): a unit adds to the gate, the watchdog or the
records tool only what its requirement names, reuses the helpers that exist (`acquire`, `spool.py`, `records.yaml`'s patterns, the
tier map) and adds no option, key or file that its check does not need.

**Every item of the ACE's debrief is either here or named as not a unit** in the next section.

## What the debriefs asked for, and where it went

| Item | Where |
|---|---|
| The gate runs every CI step in a clean environment, including `tests/design`, `uv lock --check`, the pin check and `build/ci/tests` (ACE) | R1 |
| The gate reads CI's result on `dev`'s head and refuses a merge while it is red, unless marked as the CI fix (ACE) | R2; the mark is defined there |
| The dev-red trigger reads CI on `dev`'s head; no red CI unnoticed beyond `dev_red_hours` (ACE; gate PM: nothing asked it to watch CI) | R3 |
| `append` of an alarm writes its inbox item under the same lock, and the watchdog picks up any open alarm with no item (ACE; delivery PM: no inbox item for a hand-appended alarm) | R4 |
| An inbox finding that depends only on time does not block the gate; `dev` never goes red with time alone (ACE, gate PM, delivery PM) | R5 |
| The closers of `signals.yaml` in `append`'s help and named in its refusal (ACE; delivery PM: surfaced only as a refused append) | R6; the alarm brief's own line is the ACE's |
| The records check refuses a second record with the same id from another branch before the merge (ACE; the crossed A-S0-4) | R7 |
| A freeze flag the watchdog and the stamp respect (ACE, gate PM) | **out** (the ACE's ruling: pull requests to `main` now open only on green CI; a package of its own only if a freeze recurs); R8 is not used |
| The remaining flaky timing tests fixed with bounded polling (ACE); the test that unsets the ambient variable (builders and reviewers) | R9, the light form: a scan for fixed waits and the autouse fixture. The mutant that plants the excused event, and a repeated run, are out |
| Stop holding the merge lock through every merge's checks (the ACE, at approval) | R12 |
| A loader fix the debrief files needed | R10 (U1, in progress) |
| A reviewer's and a builder's shell carried `PYTHONDONTWRITEBYTECODE=1`, a round of runs each | R1 (the gate's environment is built) and R9(b) (the tests' own) |
| `pm.md`: report by message only, settle what a spec answers, the check-and-status and environment and load lines in every unit brief, CI checked on `dev`'s head after each merge, no force-push of a handed-off branch, the hand-raised alarm told to the gate PM, named closers, one author per record | the ACE's; not a unit |
| The ACE's practice: a freeze names records, a limits change sweeps its documents, the chief engineer hears of a blocked item once, every brief carries the report-channel line, the default for pull requests from `dev` to `main` | the ACE's; not a unit |
| The watchdog at fixed clock minutes (`StartCalendarInterval`, a plist reload) | the chief engineer's act, one line in his next report; WP22 already took the lock wait out, so the quiet window no longer matters |
| The guard hook enforcing the Edit and Write rule | the chief engineer's act (a permission change); not a unit |
| An unbounded load generator and orphaned processes; `timeout` missing on macOS; zsh not splitting variables; scratch directories with reused names | practice, carried by the brief's environment and load lines (the ACE's); no tool of the organisation is at fault |
| A scope saying both "tests unedited" and "file beside the lock" (S0/WP22-U3); a reviewer's branch head moving | practice: a requirement is checked against the neighbouring tests' assertions before building, and a review is of a named commit (the PM's and the scope writer's); not a unit |
| The demonstrator PM's first turn ending with a question, and a check there that exited 0 for the wrong reason | the report channel is the ACE's and the PM role's; the second is carried by this package's own requirement form (what a pass means) |

## Definition of good

A merge that the gate lets through has been checked by the steps CI runs, in an environment that is not the developer's, on the tree
that is pushed; a red CI on `dev` stops the unmarked merges that would pile onto it and reaches the ACE within the hour, whether or not
the gate said anything; an alarm raised by any writer is in the ACE's inbox when it is raised; nothing turns red because the clock
moved; a closing record and an id are each clear to the person who needs them before they act; the timing tests wait on events; and a
merge that cannot be affected by what lands while it runs does not hold the lock through its checks, while one that can is checked
again, by exactly the checks that join the two changes.

## Definition of good enough

S0/WP24-R1 to R7 and R9 to R12 met (R8 is not used), shown by: each new test red before its change and green after, both pasted by
the unit's report; the incident replays of R1, R2, R3, R4, R5, R7 and R12 green; the lock-held times of R12 before and after pasted; the WP2a,
WP2b, WP20, WP21 and WP22 suites and the scheduled suite green, edited only where the requirement says and the edit is named in the
report; a code reviewer's rerun of the replays at acceptance; the checks below green on `dev`, and CI green on both architectures
on `dev`'s head, after each unit's merge. Not claimed: that the gate's scrubbed environment equals a hosted runner in every respect
(the link check may be skipped on a host without `lychee`, and the amd64 run is CI's alone); that a marked merge fixes what it says
it fixes (CI's next run tells); that the watchdog's read of CI works under every network condition (it says so when it cannot).

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above. The chief engineer's reload of the
watchdog's agent is not needed for function and does not hold acceptance; the unit's delivery record lists it as pending until he
does it.

## Trace

| Requirement | Parent | Goal | Verification | Validation |
|---|---|---|---|---|
| R1 (every CI step, clean environment, fresh checkout) | R-13 (a clean clone rebuilds and checks); the ACE's debrief | MG9 | scrubbed-environment stub, the drain and design defects replayed, the ignored-file case, the parity test against `ci.yml` | the incident's tree refused in the shell that hid it |
| R2 (CI read, refusal, the mark) | R-31 (no signal that bypasses the chain is suppressed); the ACE's debrief | MG9 | fake `gh`, the cases of red, pending, cancelled, mark valid and invalid, unreadable | red CI stops an unmarked merge and lets the fix through |
| R3 (the watchdog reads CI) | R-31; `org/signals.yaml` (dev-red, `counts_from`) | MG9 | fake `gh`, fixed `--now`, streak counting, no second entry, unreadable | the 34-run list notifies on the first hour |
| R4 (the alarm's item, the watchdog's pickup) | R-31 (an alarm reaches the ACE at once) | MG9 | append writes the item, prefix bytes, numbering, pickup once | a hand-raised alarm has its item |
| R5 (no check blocked by time) | R-31; the ACE's rule that `dev` never goes red with time alone | MG9 | planted trees at moved `--now`, the real tree, the corpus | green stays green |
| R6 (the closers shown) | R-31 | MG9 | help built from the real file, refusal messages | a reader of the help names the closers |
| R7 (same id, up front) | R-31; the crossed A-S0-4 | MG9 | two branches, a branch against `dev`, corpus per kind | the double close refused in the first seconds |
| R8 (the freeze flag) | not used: out at approval | none | none | none |
| R9 (fixed waits, ambient variable) | MG9 | MG9 | the scan, the suite with the shell variable set and unset | no result depends on the shell |
| R10 (directory patterns) | MG9 | MG9 | `test_pattern_regex.py` | the debriefs pass `check` |
| R11 (the logged call) | `org/PROTOCOL.md` §14 | MG9 | grep of the call, `records.py check`, no lifecycle or role file in the diff | rule change in the record |
| R12 (the lock held briefly; per-check support) | R-31 (the gate is mechanical and does not starve its users); the ACE's addition at approval | MG9 | stub checks recording their runs: disjoint, joined by one check, records on both sides, push race, unknown support, partial re-run, attribution; lock-held times before and after | the incident's pair re-runs the design test; unrelated merges do not wait for each other |

## Team (the T8 template)

- **build-engineer**, 8 units, 16 points (U2 to U7, U9, U10; U8 is out). Python tooling through uv only; tests first, each failing before its change and
  passing after, both outputs pasted, the red tests a separate commit (`.claude/agents/build-engineer.md`). No addition to the
  template: the throwaway-repository harness (`org/tools/tests/wp2b/wp2bhelpers.py`, `org/tools/tests/wp22/queuehelpers.py`) and the
  scheduled suite's fixtures exist, and the fake `gh` is a small executable each test puts on its own `PATH`.
- **python-developer**, 1 unit, 2 points: **S0/WP24-U1, already in progress** (branch `S0-WP24-U1`, red tests committed as 216304e).
  An addition to the template, with its reason: the unit was started by the ACE's instruction before this scope, by that role.
- **reviewer**, 3 units, 2 points: **U10 has a fresh code reviewer of its own, with mutation** (it changes when the gate holds the lock and
  is adjacent to the trust path, as S0/WP20-U2 was); a second fresh reviewer for U2, U3 and U7 (the gate's other units); a third for U1,
  U4, U5, U6 and U9. Each reruns the units' checks and, for R1 to R3, the incident replays. **Specialist at approval and acceptance: the
  code-reviewer** (`org/work-package-types.yaml`, T8). **No trust-reviewer**: no boundary B1 to B13 is touched (the gate decides what to
  run and when to hold the lock, the watchdog what to say; neither changes a status). No systems architect: no contract is provided or
  consumed.

Units total 18 build points and 2 of review, **20 in all, the package's estimate** as the ACE set it at approval (the plan's scale is 1, 2,
3, 5, 8, 13, 21; the cap is 21, `ops/limits.yaml` `scope_caps.work_package_max_points`). The ACE's cut of U8 and the light U9 took the
package from 21 to about 17 without U10; U10 brings it to 20. One point of slack remains. The cut, if any unit grows past its points: U10
(3 build and 1 review) into a package of its own after this one's U7, leaving 15 build and 1 review, 16 in all; it is the one unit nothing
else here waits on, and it needs its own register line and an in-flight slot, so it is the ACE's to rule.

### Indicative units *(default; the PM cuts them, each at most 8 points and about 2 hours; titles `S0/WP24-U<k>: <summary>`)*

| Unit | Role | Points | Blast zone | Delivers | Starts after |
|---|---|---|---|---|---|
| S0/WP24-U1 | python-developer | 2 | `org/tools/recordslib/loader.py` (`pattern_regex`), `org/tools/tests/core/test_pattern_regex.py` | R10. **In progress**: branch `S0-WP24-U1`, red tests committed (216304e), the fix in the working tree | nothing |
| S0/WP24-U2 | build-engineer | 3 | `org/tools/merge_gate.py`, `org/tools/tests/wp24/**`, `org/tools/tests/wp2b/**` (only tests that name `CHECKS`), `ops/limits.yaml` (the ACE's check names in the tier map) | R1: the scrubbed environment, the added CI steps in `CHECKS`, the `CI_ONLY` table and the parity test, the fresh checkout and its clean-tree rule, the incident replays; the added seconds reported. The dense unit | S0/WP20's units merged (U2 of WP20 adds the tier map and `CHECKS`' check names this unit extends; U7 adds the heartbeat step) |
| S0/WP24-U3 | build-engineer | 2 | `org/tools/recordslib/ci_status.py` (new), `org/tools/merge_gate.py`, `org/tools/tests/wp24/**` | R2: the one reader of CI, the `ci-on-dev` refusal, the mark `--ci-fix`, the trailer, the result line; the fake `gh` | U2 |
| S0/WP24-U4 | build-engineer | 2 | `org/tools/scheduled/watchdog.py`, `org/tools/scheduled/tests/**`, `org/signals.yaml` (the ACE's hunk) | R3: the `ci-red` and `ci-unreadable` checks over `ci_status.py`, one entry, the streak, no entry under an open alarm | U3 merged (the reader); S0/WP20-U7 merged (`watchdog.py`) |
| S0/WP24-U5 | build-engineer | 2 | `org/tools/recordslib/append.py`, `org/tools/scheduled/watchdog.py` (the pickup of an alarm with no item), `org/tools/scheduled/tests/**`, `org/tools/tests/wp24/**`, `org/records.yaml` and `org/schemas/inbox.schema.yaml` (the ACE's hunks) | R4 and R6: the item written with the alarm, the numbering, the pickup; the closers in the help and in the refusal | U4 (the later author of `watchdog.py` rebases on it); S0/WP21's `append.py` hunk merged |
| S0/WP24-U6 | build-engineer | 2 | `org/tools/recordslib/check.py`, `org/tools/recordslib/findings.py`, `org/tools/recordslib/rules/inbox.py`, `org/tools/recordslib/rules/register.py`, `org/tools/tests/corpus/**`, `org/tools/tests/wp24/**` | R5: the warning, the three clock rules marked with their backstops, the moved-`--now` tests, the edited corpus expectations; `append` ignoring warnings | nothing (S0/WP21's `clock.py` hunk does not overlap) |
| S0/WP24-U7 | build-engineer | 1 | `org/tools/recordslib/rules/ids.py` (new), `org/tools/merge_gate.py`, `org/tools/tests/corpus/**`, `org/tools/tests/wp24/**` | R7: the `id-duplicate` rule and the gate's refusal before the merge | U3 (the later author of `merge_gate.py`); U1 (the catalogue's `id` patterns are read through the fixed loader) |
| S0/WP24-U8 | none | 0 | none: **out**, the ACE's ruling at approval (the freeze flag, R8). The id is not reused | a package of its own, only if a freeze recurs | none |
| S0/WP24-U9 | build-engineer | 1 | `org/tools/tests/wp22/**`, `org/tools/tests/wp2b/**`, `org/tools/tests/conftest.py`, `org/tools/scheduled/tests/conftest.py`, `org/tools/tests/wp24/**` | R9, light: the scan and its data file, the polling helper moved, the autouse fixture. No mutants, no repeated run | S0/WP22-U3 merged (it edits the same tests); nothing else |
| S0/WP24-U10 | build-engineer | 3 | `org/tools/merge_gate.py`, `org/tools/tests/wp24/**`, `org/schemas/limits.schema.yaml` (the optional support block), `ops/limits.yaml` (the ACE's hunk: the block and its history entry) | R12: the unlocked run of the checks, the brief lock at the push, the per-check support (declared, else derived from the tier map, else everything), the re-run of exactly the checks whose support meets both changes, the fallbacks, the attributed refusal, the three-retry rule; the failing tests first; the lock-held time before and after. A fresh code reviewer with mutation | S0/WP20-U2 merged (the tier map and the per-tier checks it reads), U3 and U7 (the chain on `merge_gate.py`); S0/WP22-U3 merged (the lock-wait measure) |

The chain on `merge_gate.py` is **U2, U3, U7, U10** and on `watchdog.py` U4, U5, each later author rebasing on the one before and never on
`dev`; U1, U6 and U9 are independent and run beside it. The package's length is the chain behind S0/WP20's last gate and watchdog units, not
its 20 points. The shared limits file is touched twice, by U2 (check names) and U10 (the support block), each with the ACE's hunk.

**What U10 needs from the tier map, and what S0/WP20-U2 gives.** As far as the scope (R2, R3) and `origin/dev` can be read: S0/WP20-U2 is
not merged, and `org/tools/merge_gate.py` on `origin/dev` has no tier map. The scope gives, per tier, path prefixes and check names, read
from the base tree, and classifies a whole diff by its longest prefixes. That is a *path to checks* relation: it says which checks run for
a path, not which paths a check reads, so a check's support can be derived from it only as the union of the prefixes of the tiers that
list the check (and `full`'s unclassified paths), which is safe and coarse: two `full` files always meet every check. U10 therefore needs
(1) a function that answers the relation for one path and not only for a diff (a small refactor of WP20-U2's classification, done in U10 if
WP20-U2 leaves it diff-only), and (2) a per-check support, declared as the one optional block `testing.merge_gate_check_support` in
`ops/limits.yaml` (with its schema) and read from the base tree, the smallest change that lets the incident's pair
(`ops/limits.yaml` and `docs/design/decomposition.md` against the design test) be told from two unrelated files. Without (2) U10 still
works and is safe: the derived support joins everything in a tier, so the second of two `full` merges re-runs every check and only a
records merge beside a scheduled merge is spared.

## Contracts and boundaries

Provided: none. Consumed: none; the inputs are S0's own data (`.github/workflows/ci.yml`, `org/signals.yaml`, `org/records.yaml`, `ops/limits.yaml`,
the records, the watchdog's local files) and one outside service read, the repository's CI, through the `gh` command the PMs already use.
Boundaries B1 to B13: none touched. Capabilities: the merge gate and lock, the watchdog and the records tool are S0's
(`docs/design/capability-map.yaml`).

## Risks

- **One point of slack in the estimate of 20.** U2 is the dense unit (the scrubbed environment, six added steps, the parity test and the fresh
  checkout) and U10 the delicate one. If either needs another unit the package reaches the cap of 21 and the PM stops and returns the scope to the ACE
  with the cut named above, before the next unit starts (`org/SCOPES.md` §2 rule 4).
- **The in-flight limit.** S0/WP20 and S0/WP3 are in flight as of this draft. Under S0/WP20-U4's counting rule a package is in flight from its
  package-level `started` line to its `delivered`, and `check` refuses a third. U1 is a unit-level line and does not count, so it goes on; the
  package's own `started` waits for a slot, and the units of U2 onward wait for S0/WP20 in any case.
- **The fresh checkout and the scrubbed environment cost time under the merge lock.** Every tier of S0/WP20 holds the lock for its checks; a
  fresh environment for each is the price of the guarantee. U2 measures it and reports it; if the records tier's hold is no longer in seconds the
  fresh checkout runs for the `full` tier only (a one-line change of data in the tier map), and the ACE rules.
- **A scrubbed environment can hide a need.** A check that needs a variable the gate does not pass now fails in the gate and in a clean runner
  alike; that is the point. The list of variables passed through (uv's cache and Python directories, `UV_PYTHON_PREFERENCE`) is a constant of
  the gate, named, and a check that needs another is a defect of that check, not a reason to widen it.
- **The `gh` dependency.** Reading CI needs `gh` authenticated as the PM; under the watchdog's launchd agent it needs the user's credentials to be
  reachable from that agent. Neither tool stores or prints a token. When it cannot read CI the gate warns and continues, and the watchdog's
  `ci-unreadable` entry follows at its next run (decision b), so a broken read is neither a stall nor a silent pass. If the credentials do not reach
  the launchd agent, only the gate reads CI, and the delivery record says so.
- **The mark is an honest-caller guard, as `--as` is.** Anyone running the gate can pass `--ci-fix`; it needs an open `dev-red` alarm, it is written
  in the commit message and in the result line, so a misuse shows to any reviewer of the merge. It cannot be authenticated and is not
  claimed to be.
- **Red CI and the spool.** While CI is red the gate refuses unmarked merges, and the spool drains only at a merge; the watchdog's request for its
  own `ci-red` entry therefore reaches the repository at the marked merge, and the immediate record is the local notification, as for every check
  (WP22). Nothing here relies on the entry being in the repository before the fix.
- **The item's number is a guess across branches.** R4's number is taken from the worktree and `origin/dev`; an unmerged item on another branch is
  not seen. R7 catches the collision at the merge and the later branch renumbers.
- **A warning can be ignored.** R5 turns three blocking findings into warnings; the watchdog backstops are the alert, and each is asserted to exist
  (R5's last test). A warning that nobody reads is a policy risk and not a tooling one; the weekly report lists the watchdog's entries.
- **R12 is a change to when the gate holds the lock.** Its risks: a support that is too narrow would certify a check it should re-run (answered by
  "unknown is everything", the fallbacks, and the reviewer's mutants, which plant exactly that); several full suites may now run at once on one machine
  (the lock used to serialise them), so timing tests may see more load: U10 measures a run of two concurrent gates, and the ACE rules a cap if it
  matters (none is built); a non-empty spool or a heartbeat alarm forces the locked path, so the optimistic path is the common case only if those are rare
  (U10 reports how often it fell back and why; WP22-U3's fold of the lock waits rides the same drain and, if it makes every merge fall back, the ACE rules
  where the fold goes, for example a records commit after the push).
- **The in-flight count is unchanged.** The package still takes one of S0's two slots; dropping U8 and adding U10 changes no package count. The in-flight
  rule is that of S0/WP20-U4, as stated above.

## Checks by exit status (each run from the repository root of a clean clone; each must exit 0)

- `UV_PYTHON_PREFERENCE=only-managed uv lock --check`
- `UV_PYTHON_PREFERENCE=only-managed uv run ruff check`
- `UV_PYTHON_PREFERENCE=only-managed uv run ruff format --check`
- `UV_PYTHON_PREFERENCE=only-managed uv run build/ci/pin_check.py`
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest build/ci/tests tests/design -q`
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q`
- `env -u UV_PYTHON_PREFERENCE uv run --no-project --managed-python --with pytest --with pyyaml --with jsonschema python -m pytest org/tools/scheduled/tests -q`
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`
- each of the above again with `PYTHONDONTWRITEBYTECODE=1` set in the caller's environment, with the same result (R1, R9)

## Agent's defaults

- **The CI read** uses `gh run list --branch dev --workflow ci --json databaseId,headSha,status,conclusion,createdAt,updatedAt --limit 50`; the
  repository is taken from the `origin` remote. A run's time is its `updatedAt`. The workflow is named `ci` as in `.github/workflows/ci.yml`.
- **The mark** is the flag `--ci-fix <alarm id>` and the commit trailer `CI-fix: <alarm id>`; the alarm's trigger is `dev-red` and it must be open
  in the merged tree. The refusal is exit 5 with the check name `ci-on-dev`.
- **Variables the gate passes to its checks**: `PATH` (fixed), `HOME` (fresh), `LANG`, `UV_CACHE_DIR`, `UV_PYTHON_INSTALL_DIR`,
  `UV_PYTHON_PREFERENCE=only-managed` (the scheduled check unsets it, as CI does), `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_SYSTEM=/dev/null`. CI's
  own variables (`CI`, `GITHUB_ACTIONS`) are not set; a test that reads them is a defect.
- **The link check** runs `lychee` at the version `ci.yml` pins when it is on `PATH`, over the tracked markdown, offline; otherwise it is the named skip.
- **Warnings** are printed as `warning <rule> <path>:<line>: <message>`, counted in the summary line of `check`, and the exit status is decided by the
  errors alone.
- **The smallest change that meets the requirement** (the ACE's ruling): each unit edits only the files of its blast zone, reuses the helpers that
  exist, adds no option, key, file or message beyond what its check needs, and leaves an existing test's assertion unchanged unless the requirement
  names it. A contract between units is the function or data named in the requirement, nothing wider.
- **R12's defaults**: three retries of the push before the lock is held from the start; a commit in `H..H2` counts as a gate merge when its subject
  fits `MESSAGE_RE`; the support block is optional and, absent, the support is derived from the tier map; every path the records catalogue matches is in
  `records-check`'s support.
- **The inbox item's text** is the alarm's own text, with the triage (`office` or `now`) already in `pile`.
- **Hand steps** are logged in the worklog with `note: manual`. Constraints that bind every unit: Python only through uv; the repository is public
  (no secret, private path or personal name); no AI attribution in commits or documents; never a push to `main`; `dev` never rewritten and no handed-off
  branch force-pushed; product documents name no model vendor; no agent touches the real merge lock, its queue, the real spool, the
  real `ops/logs` or the user's launchd agents by hand, and none runs `launchctl`; a load a test starts is time-bounded and cleaned up by its own pids.

## Decisions

The ACE's rulings at approval, written as decided. No problem-level question is open.

- **(a) The CI-fix mark** is `--ci-fix <alarm id>`. The id must be an open `dev-red` alarm in the **merged** tree (so the merge that raises the alarm
  can carry the mark, and so can a later merge under it), and the gate puts the trailer `CI-fix: <alarm id>` on the merge commit (R2).
- **(b) An unreadable CI at the gate** warns (`result=unreadable`) and the merge goes on. The watchdog raises `ci-unreadable` at its **next run**, not
  after `dev_red_hours`. U4 checks whether the `gh` credentials reach the launchd agent; if they do not, only the gate reads CI, and the delivery
  record says so (R2, R3).
- **(c) The three clock findings**, `inbox-missing`, `inbox-late` and `register-pm-unaudited`, all become warnings, each with a named watchdog
  backstop (R5).
- **(d) The closers** stay as `org/signals.yaml` gives them (S0's gate PM and the ACE for a dev-red alarm; a raiser is not a closer unless listed), and
  are named in `append`'s help text, with both spellings, and in its refusal (R6). The line on closers in the alarm brief and in `pm.md` is the ACE's.
- **(e) The freeze flag is out** (non-goals). **(f) U9 is light**: the scan and the fixture only. **(g) Every unit is the smallest change that meets its
  requirement** (Agent's defaults). **(h) U10 and R12** are added, with the per-check support model stated there; the package's estimate is 20.
