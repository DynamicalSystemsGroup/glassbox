# Specialist review of the scope of S0/WP20

Commissioned by S0's delivery PM for the ACE's approval. The code reviewer read the scope in three passes; the reports are reproduced in order. The first two passes were returned to the writer and fixed; the third passed, and its five notes were folded in afterwards.

---

## Code review of the scope of work S0/WP20 (T8, step-back adoption), at approval

Scope: `ops/work-packages/S0/WP20-scope-of-work.md` and the `plan.yaml` entry
Branch: S0-scope-WP16, head 5ee55d7 (two commits on origin/dev 898f7ee, merge base a471acd)
Date: 2026-12-31 (the ACE's clock), role: code-reviewer (T8 specialist), read-only, scratch worktrees removed
Method: read the scope, then the code it changes at origin/dev; ran what could be run.

### Verdict: PUSH BACK (6 blocking, 14 notes)
The shape is right and most code claims are true. Six items make a requirement false, unverifiable or self-defeating
as written; each is a small edit to the scope.

### Checks run (exit codes)
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` on S0-scope-WP16 (scratch worktree): exit 0,
  0 findings, 82 superseded. The scope and the plan entry are schema-valid.
- `UV_PYTHON_PREFERENCE=only-managed uv run --with pytest-xdist pytest org/tools/tests -q -n 4` on origin/dev (scratch
  worktree): exit 0, 1513 passed, 148 s wall (report: 417 s single process). One run only; it shows no collision in
  that run, it is not the R1 matrix.
- Root dev group with `pytest-xdist` added (scratch, reverted): `test_root_pyproject_is_the_workspace_stub` FAILS (exit 1)
  and `test_uv_lock_check_passes_from_the_root` fails until `uv.lock` is rewritten. See B2.
- Planted defect in `ops/work-packages/S0/WP2a-scope-of-work.md` (scratch, reverted): `records.py check` exit 0,
  `test_scope_documents_the_two_commands_word_for_word` FAILS (exit 1). See B4.
- Worklog replay (scratch script over the real `ops/logs/worklog.jsonl` at origin/dev, 283 lines): see section 3.

### Blocking push-backs

B1. R5 and "Agent's defaults" (scope lines 115-127, 464-465): the returned-package rule contradicts the lifecycle.
The scope says "the lifecycle has no second `started` line for it". It has one. `org/lifecycle.yaml`: `returned.next:
[in execution, dropped]` and `in execution` is the event `started`; the fixture `org/tools/tests/worklog/fixtures/
clean-return-loop.jsonl` is delivered, returned, started, delivered, accepted. So a returned package is not in
execution until its next package-level `started`. As written (in flight from `returned`), a returned package counts in
flight before it is restarted, and the legitimate restart `started` line is refused whenever two others are in flight
(the rule refuses only `started` lines, and the returned package is already counted). That is a refused legitimate
line and a deadlock. Fix: in flight = state "in execution" (from `started`, first or after `returned`, until
`delivered` or `dropped`); awaiting = from `delivered` until `accepted`, `returned` or `dropped`; `returned` itself
counts in neither. The check applies to package-level `started` only (unit empty): the worklog has 53 unit-level
`started` lines that must not count. Blocking.

B2. U1, D8, `blast_zone` (lines 34, 285, 411): adding `pytest-xdist` to the root dev group turns an existing test red
and the test is outside the blast zone. `org/tools/tests/toolchain/test_workspace.py:56-59` asserts the dev group is
exactly `["pytest", "ruff"]` (measured: red). U1's own blast zone says `org/tools/tests/**` "isolation fixes only" and
the package `blast_zone` does not list `org/tools/tests/**` or `toolchain/` at all (it lists `tests/wp20/**`, the wp2b
gate test, `corpus/**`). Fix: name that assertion in U1 and in `blast_zone`, and list the isolation-fix paths (or the
`org/tools/tests/**` glob with the limit) in `blast_zone` as well as in the unit row; add "the uv lock check
(`uv lock --check`, exit 0)" to U1's verification, since `test_uv_lock_check_passes_from_the_root` is in the main suite.
Blocking (the unit cannot merge through its own gate otherwise).

B3. R2 versus R3 (lines 64-65, 81): the tier map is read in two places that cannot both hold, and a merge decides its
own tier. R2 says a bad map exits 2 "before it takes the lock"; R3 says the map is "read from the merged tree", which
exists only after `fetch`, the detach and the merges under the lock (`merge_gate.py:209-233`). Second, a unit that edits
`ops/limits.yaml` is judged by the map it edits: a diff that adds `ops/` or `org/tools/` to the records tier together
with code would run only the records checks. Fix: validate the map before the lock from the worktree (`records_lock.
ttl_minutes` already reads the worktree's `ops/limits.yaml` before `take`, so there is precedent) and classify with the
map read from `origin/<base>` (what is already accepted), or force `full` whenever the diff touches `ops/limits.yaml`,
`org/schemas/limits.schema.yaml` or `org/tools/merge_gate.py`. State which. Also say that in `--checks-file` mode the
tier's check names are validated against the checks file, not `CHECKS` (R3's stubs must carry the real names).
Blocking.

B4. R4 and the tier map (lines 97-114, 333-339): the escape is known, and R4's test cannot read its own evidence.
(a) `ops/work-packages/` is in the records tier, but the main suite reads a file there
(`test_workspace.py:14,95-99`, `ops/work-packages/S0/WP2a-scope-of-work.md`). Measured: records-check exit 0, pytest red.
The scope calls this "the report's one unknown"; it is now a known escape at the first prefix of the proposed map, and
the "validated_by" (no known catch lost) is not true of the map as drafted. Fix either way and say which: repoint that
test to a fixture (a line in U1's or U3's blast zone), or let `full` own a longer prefix (`ops/work-packages/S0/
WP2a-scope-of-work.md`) since the longest prefix wins, which contradicts "full owns no paths" in R2, so change R2.
(b) "a test asserts that the real tier map has no prefix the table marks as escaping" reads a table in a unit's report
(a brief), which no test can read. Fix: keep the per-prefix planted defects and verdicts as data under
`org/tools/tests/wp20/` (a yaml the test loads), and have the test compare its prefixes with the real map; the report
quotes the data. Blocking (not runnable by exit status as written).

B5. R14 (lines 257-266): the verification is false and the call list is incomplete.
(a) "a merge of that unit without the register call is red (rule `rule-change-unlogged`, shown once in U2's report)"
cannot be shown. `recordslib/rules/rulechange.py:167-175` flags a changed `org/schemas/*.yaml` only when NO register
entry at all names it; `org/schemas/limits.schema.yaml` is already named by the register entry of 2026-12-31T13:05:23Z
(`grep -c limits.schema.yaml ops/logs/register.jsonl` is 4). A second change to the schema will be green with or without
a new call. Fix: drop the claim, or make the verification the reviewer's reading of the register entry; do not promise
a red run. The rule also watches only `org/*.yaml` and `org/schemas/*.yaml`: `ops/limits.yaml` and `org/PROTOCOL.md`
are not mechanically watched, so say that the call for them is by process (PROTOCOL §14) and not by the rule.
(b) The single call names three files. The package also changes `pyproject.toml` and `uv.lock`, both in
`org/records.yaml` `shared_files.paths`, and adds a dependency (`pytest-xdist`): the approval of the new dependency is
the ACE's and must be in the same call (the 13:05:23Z call names both files and is the model). `.claude/agents/pm.md:62`
and `org/PROTOCOL.md:179` (§7 item 4) also say "the five checks" and go stale when §12 changes; D7 names §12 and §14
only. Fix: add `pyproject.toml` and `uv.lock` to R14's call; either add PROTOCOL §7 item 4 (and `.claude/agents/pm.md`, a
shared file, with its own logged call) to D7 and the blast zone, or state that the two phrases stay as "the merge gate's
checks". Blocking (the dependency is unapproved as written; the verification is false).

B6. R7 (lines 154-167): the rule as written fails every tree without `ops/limits.yaml`. "A missing key of the three is a
finding, not a pass." Many existing tests and corpus cases build trees with no limits file (`corpus_runner.py` default
`data` is `org/records.yaml` only; `core/test_check.py::test_empty_tree_is_clean` expects `(0, [])`). Other rules handle
this with `ctx.note` and no finding (`inbox.py:65-73`). Fix: state that with no `ops/limits.yaml` the rule does not run
(a note), and that with the file present a missing one of the three keys is a finding; add a corpus or unit case for the
absent file, red first. The same holds for R5's rule: silent when there is no limits file, no history entry or no
worklog (partly stated). Blocking (it would turn the main suite red on U5's first run).

### Notes (not blocking; each is a line in the scope or the unit's report)

N1. Section 3, R5 test text (line 130): "the 2026-12-31 sequence (WP2c, WP2b, WP15 started while WP1a, WP1b and WP2a
counted) is refused from the third start" is not what the new definition gives on the real worklog. Under the
scope's own definition, replayed in file order with corrections in place, the only `started` line that breaches 2 is
S0/WP1b's (line 210, 08:35:59Z: WP1a, WP2b, WP1b in flight); WP2c (line 199) and WP15 (line 250) have 2 in flight. The
list in the scope is the old "count delivered" reading of IN-ACE-39. The test is a planted log, so it may stay, but
name it a planted log and make the third start really the third.

N2. `org/tools/tests/core/test_no_literal_lists.py` fails any list, tuple or set of two or more event or state names
written in `recordslib/`. `worklog_flight.py` will be written with `("accepted", "returned", "dropped")`. Say it reads the
events from `org/lifecycle.yaml` (as `worklog.py` does) and reuses `worklog._entries` and `validate._superseded`
(private names) for "the order the lifecycle replay uses" rather than a second replay.

N3. R5 (line 126): "the `history` entry that adds the second key" has no mechanical definition (`change` is free
text). Define it (the first entry whose `change` names the key) and add a test that the real file has exactly one; a
misspelt entry silently disables the rule ("silent when there is no such entry").

N4. Merge of two PMs' worklog lines (union merge): a `started` line fine on its own branch can breach after the merge
and turn the gate red on the second PM's merge. Acceptable; say so in Risks, with the fix (the second PM rewrites its own
branch, never `dev`).

N5. R9 (lines 191-204): the scheduled suite runs the watchdog in-process (`conftest.py` `Fx.run` calls `wd.main(argv)`
on a module loaded from `REPO`), so a re-exec inside `main` would replace the pytest process, and `wd`'s file is not
the clone's. Put the re-exec in the `__main__` path, and test R9 with a subprocess on a copy of the script inside the
clone. "The same arguments" must include the launchd flags the plist passes to uv (`run --script --locked --offline`);
a script cannot read them, so name how it gets them (the same `uv` invocation, built from `sys.argv` and a constant).
Also decide how the unit compares the loaded file with the file after the fast-forward (read and hash at start).

N6. R8 design (lines 168-190, 437-438): (a) the gate calls the watchdog with a second `uv` startup and an inline-metadata
resolution under the lock; `lock_cli` already uses `sys.executable`, and the gate's environment has `pyyaml`, so the
same interpreter removes the offline-resolution risk the scope lists. (b) the gate would run `watchdog.py` from the
merged, not yet checked, tree, under the lock (60 s bound): say so, or run it from `origin/<base>`. (c) the heartbeat path
is `~/.glassbox/watchdog-last-run` by default and the gate has no option or variable (by design, `--checks-file`
note); say how the tests inject it (the scheduled conftest sets `HOME`; the gate tests must too). (d) `--check-heartbeat`
today maps every `OSError` to "no readable heartbeat file" (`watchdog.py:803-812`), so U7's "distinct exit status"
also changes which errors alarm; state the exit codes. (e) the alarm commit edits `ops/inbox/ACE.yaml`, a `set`
file (not union); a PM branch that also edits it conflicts on its next merge (exit 4). Add to Risks. (f) Order of R3 and
R8 is unspecified: say the alarm commit comes first and `merged` is re-read after it (the existing HEAD check at
`merge_gate.py:241` would otherwise fire).

N7. R4 summary line (lines 104-106): define the fields for a run that never reaches the lock or classification
(exit 2, 3 or a signal): `tier=none`, `wait=` up to the refusal, `hold=0`. It must be the last line on stderr after the
`finally` (the release warning at `merge_gate.py:353` comes after the body).

N8. R2: a YAML `true` is an `int` in Python; "a whole number of one or more" must exclude `bool` (add a planted case).
`test_default_run_does_not_use_a_checks_file` asserts `checks_for(None) is CHECKS`; the workers edit must copy the
argv, not mutate `CHECKS`.

N9. R6 (lines 141-153): `LOCK_WAIT_SECONDS` also appears in the docstring (lines 31-32), the `--lock-timeout` help
(line 968) and `test_merge_lock.py:165-194`; the `grep` must find nothing, so the docstring and help are in the unit.
Say what `fail()` uses for the wait when the key is the thing that is missing (R11's "time left" is undefined then; use
0, the floor of one attempt). R11 needs a monotonic run start carried from `main` to `fail()`; the run's `now` is the
`--now` clock.

N10. R12: there is no `pytest-timeout`; the test must bound the held run with a thread or a subprocess timeout and assert
inside it. Fine, say which.

N11. R13 (line 211): "`git diff` of the unit shows no change to a `prompt:`..." is not an exit-status check. Use a
test or `! git diff -U0 ... | grep -E '^[+-](prompt|runner|cadence|brief):'`. The notes must not contain the cadence
value strings (`test_no_job_restates_an_interval` asserts `value not in text` for the whole file, so a `sync` note must
not say "each reporting window" and a `standup` or `running_skeleton` note not "every 2 hours").

N12. Second implementation, R7: `interval_hours` in `watchdog.py:104` exists; `recordslib/rules/register.py:133` already
has a narrower cadence parser; R7 adds a third. The agreement test (all cadence values through both) is a fair guard;
the scope should say why the rule cannot import the watchdog's (a standalone `uv run --script` with one dependency) or
reuse the register rule's.

N13. Serial constraints (lines 419-420): `ops/limits.yaml` is a fourth serial file, not only the schema. U2, U4 and U5
each add a `history` entry at the same end of the list and a block in different places, so the three merges conflict
textually unless rebased in the same order; add it to the sentence. The chain U1, U2, U4, U5, U6, U7 is serial in
merges (2+3+3+2+3+2 = 15 points, not the parallelism the table implies); U3 can run beside U4. `watchdog.py` (U5, U6, U7)
and `limits.schema.yaml` (U2, U4, U5) orderings are consistent with the table. `merge_gate.py`: U2 and U7 only, true.

N14. Points (lines 303-305, 404-405): units 2+3+2+3+2+3+2 = 17 build, each at most 8; reviewer 3; 20 in all, est 21,
equals `scope_caps.work_package_max_points` (21). Consistent. But the Risks say U1 may become 3 or 5 points: that puts the
package over the cap, and `org/SCOPES.md` §2 rule 4 says bigger is split, so "the PM re-states the estimate" is not
enough; say the stop rule is "split or return to the ACE". R1 also measures an idle machine; the gate runs beside other
sessions, so ask the measurement to include one run under load and prefer a count at or below half the cores.

### Section 1: code claims verified true
- `merge_gate.py` `CHECKS` (lines 74-116) is a list of five dicts with the names `ruff-check`, `ruff-format`, `pytest`,
  `scheduled-pytest`, `records-check`; `gate()` runs all of them in order (line 234) with no selection; a red check is
  exit 5; the token check is before the push (line 249); `--checks-file` replaces the list (line 131).
- The `pytest` argv today ends `org/tools/tests -q`; `-n N` can be appended without touching the others.
- `git diff --name-only --no-renames -z origin/dev..HEAD` is a tree-to-tree comparison after the detach and the
  `--no-ff` merges; merge commits inside a unit branch do not matter (the net change against the pushed base is what it
  reports). `rulechange.py:41` already uses the same flags.
- `LOCK_WAIT_SECONDS = 1500` is at `watchdog.py:59`; the default use is `publish()` line 748 (`--lock-timeout`
  overrides, line 965).
- `fail()` (line 878) calls `publish()` for the failure entry, which waits the default again (line 748): two waits, up to
  50 minutes in all. The test in `test_merge_lock.py:165-194` monkeypatches the constant to 4 s and the held-lock test runs
  about 8 s today; with the bound removed it has no timeout and would hang.
- The watchdog runs its code first and fast-forwards after: `run()` line 850-852 (`--sync`, `fetch`, `merge --ff-only`)
  is after the script is loaded. The commit `ad26863` exists.
- `--check-heartbeat` (lines 796-841) is the stand-up's check, with `HEARTBEAT_PERIODS = 2`, ref
  `watchdog:heartbeat-stale`, pile now, never a second open alarm; a future-dated beat has a negative age and reads
  fresh (`age_h <= limit_h`). The stand-up job prompt calls it.
- `ops/limits.yaml`: `time_boxes.merge_lock_ttl_minutes: 20`, `cadence.watchdog: hourly`; schema
  `time_boxes.additionalProperties` is a number (min 0) and the top level is `additionalProperties: false`, so the
  `testing` block must be declared (D4 is right); `concurrency` has no such bar.
- `org/lifecycle.yaml`, `recordslib/discovery.py` (a module in `recordslib/rules/` with `RULES` and `run(ctx)` is
  found with no registration), `append` runs `check` on a scratch copy and refuses a new finding (so R5's "by `check` and by
  `append`" is true), `records.py` is not edited.
- `org/tools/scheduled/jobs/{standup,clean_rebuild,running_skeleton,register_audit,sync}.yaml` exist; a `note` key is
  already exempted by `test_no_job_restates_an_interval`.
- Rule files watched by `rulechange.py`: `org/*.yaml` and `org/schemas/*.yaml` only; this package changes only
  `org/schemas/limits.schema.yaml` among them. `org/records.yaml`, `org/signals.yaml`, `.claude/**` need no change for the
  code (no mention of the heartbeat or the lock wait in them; `grep -i heartbeat org/*.yaml org/PROTOCOL.md .claude/agents`
  is empty). Shared files touched beyond the rule files: `pyproject.toml`, `uv.lock`, `org/PROTOCOL.md` (B5).
- Hygiene: no home-directory path, personal name or model vendor in the scope or the plan entry (the only matches
  are the `.claude/` directory name).

### Section 2: design, conflicts and hidden couplings found
- B1 to B6 above; N5, N6, N13 are the couplings.
- Tier selection with merge commits: no problem (tree diff). A path rename: delete plus add, each classified, highest
  wins; a rename out of the records tier into a path with no prefix is full. A `org/tools/scheduled/watchdog.py.lock` file
  is under the scheduled prefix and is correct there. A records-only merge does not run the scheduled suite (only a
  diff under `org/tools/scheduled/` does); a merge touching `org/tools/scheduled/` does not run the main `pytest`, and the
  main suite reads nothing there (`grep scheduled org/tools/tests` finds only the gate test's command strings), so that
  tier is sound on the evidence; R4 must still run its per-prefix defect.
- Parallel workers: one `-n 4` run on the real suite passed (1513, exit 0). Hazards to measure, not found: one test
  copies the tree into a temp directory and runs a nested `uv run --frozen` (`test_workspace.py:102-120`); the merge lock tests
  use their own repositories and `mkdtemp`; `test_real_*` only read. `org/tools/scheduled/tests` is a separate run and is
  left single-process, which is right.
- Not in the scope and worth a line in Risks: CI's job is broader than the gate's full tier (pin check, the `build/ci`
  tests, the markdown checks); the scope's "CI is the backstop" is fine, but "full" at the gate is not the whole of CI.

### Section 3: the in-flight count from the real worklog (origin/dev, 283 lines)
Events present: `proposed` 7, `scoped` 7, `approved` 16, `staffed` 6, `started` 6 package-level and 53 unit-level,
`delivered` 7 (6 packages, one correction at line 213 of line 211), `accepted` 6, `done` 101, `planned` 55, `dropped` 4
(all unit-level), `pushback` 15. There is no `returned` line and no package-level `dropped` in the file. Fields are
`ts, subsystem, package, unit, type, event, est, realized, actor, note` plus `corrects` on 82 lines. Units and packages
are told apart by `unit` (empty for a package).
Replay (file order, a correcting line in place of the one it supersedes, package-level lines only):
- started WP1a line 58: in flight 1; WP2a line 65: 2; WP2c line 199: 2; WP2b line 205: 2 (WP2c awaiting 1);
  **WP1b line 210: 3 (breach of 2)**; WP15 line 250: 2 (WP2b awaiting 1). Max in flight 3, max awaiting 1.
- started-not-delivered at phase 0's end (after line 283, WP1a accepted 2027-01-01T02:02:21Z): 0. Awaiting: 0. One
  instant earlier (after line 280, WP1a delivered): in flight 0, awaiting 1. WP1a counted as in flight from 01:57Z to
  23:45Z on 2026-12-31 because its `delivered` line is line 280, written late (the "missing `delivered` counts as in
  flight" clause matches what happened).
- R5 would not have refused any past line: all `started` lines are before the history entry's `ts` (the rule is gated on
  it), and the only line that would breach is line 210. The awaiting cap of 3 is above the day's peak by the worklog (1),
  so it cannot fire on this history; the scope calls it an estimate, which is honest, but "from the day's peak" is not
  what the log shows.

### Section 4: ttl < wait < period
20 < 25 < 60 minutes holds; the keys: `merge_lock_ttl_minutes` and `watchdog_lock_wait_minutes` are in `time_boxes`
(schema already allows the name as a number; the schema edit should add `exclusiveMinimum: 0` as for the ttl),
`cadence.watchdog` is `hourly` = 60. The watchdog's 25 is also above the full tier's 7.7-minute hold.

### Section 5: shared files and dependency
`pytest-xdist` is pure Python (with `execnet`); the closure test reads `dependencies`, not dev groups, so the arm64
wheel check is not affected, and that argument is unnecessary. The red test is B2. The lock must be rewritten with the pinned
`uv` (`required-version = "==0.9.18"`); `uv lock --check` is run in the main suite and in CI. The dependency approval is B5(b).

### Limits of this review
One `-n 4` run only; the R1 matrix, the serial baseline (417 s by the report) and a run under load were not repeated here.
I did not run ruff or the scheduled suite (no code changed). Worklog counts are by my replay script (scratch, not kept).
No file in the repository was written or committed; the scratch worktrees were removed and this worktree is on its own
branch.

---

## Second code review of the scope of work S0/WP20 (T8, step-back adoption), after the writer's revision

Scope: `ops/work-packages/S0/WP20-scope-of-work.md` (550 lines) and the `plan.yaml` entry
Branch: S0-scope-WP16, head e8e7c51 (on origin/dev). Date: 2026-12-31 (the ACE's clock). Role: code-reviewer (T8 specialist),
read-only; the scratch worktree is removed. Line numbers below are those of the scope file at e8e7c51.

### Verdict: PUSH BACK (1 blocking, 9 notes)
All six earlier blocking items and all 14 notes are resolved in the text, and the records check is green. One new
hole is introduced by the package's own tests and the tier map (P1): after U5 and U7 the main suite reads
`org/tools/scheduled/watchdog.py`, but the scheduled tier skips the main suite for a diff of that file. One edit closes it.

### Checks run (exit codes)
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` in a detached scratch worktree of e8e7c51: exit 0,
  "0 finding(s), 82 superseded" (scope and plan entry are schema-valid).
- Worklog replay (scratch script, file order, package-level S0 lines, real `ops/logs/worklog.jsonl`, 283 lines): exit 0; the
  only `started` line that breaches 2 in flight is line 210, S0/WP1b at 2026-12-31T08:35:59Z (WP1a and WP2b in flight);
  at phase 0's end nothing is in flight or awaiting. This matches R5's test text (line 158).
- `git diff origin/dev...S0-scope-WP16 --stat`: two files only (the scope, `plan.yaml` +16 lines).
- Greps over `org/records.yaml`, `recordslib/rules/rulechange.py`, `org/tools/merge_gate.py`, `watchdog.py`, `ops/limits.yaml`,
  `org/PROTOCOL.md`, and the main suite's reads of the real tree (results under each item).
- Hygiene grep of the scope and the plan diff for home paths, personal names, model vendors: no match (the only hits are the
  `.claude/` directory name).
- Not run: the unit tests (none exist yet), ruff, the suites (no code changed).

### Section 1: the earlier review, item by item
Blocking
- B1 (returned / in flight): resolved. R5 lines 138-165 and Agent's defaults line 534: in flight = `in execution` from a
  package-level `started` (first, or restart after `returned`) to `delivered` or `dropped`; awaiting from `delivered`; `returned`
  in neither; the restart is legal unless the cap is honestly breached; package-level lines only (`unit` empty). Tests at
  lines 156-167 pin the returned restart with one and two others in flight. Consistent with `org/lifecycle.yaml` and the
  replay above.
- B2 (xdist turns `test_workspace.py` red): resolved. D8 (line 34), blast_zone lines 331-332, U1 row (line 475), R1
  verified_by line 49 (`uv lock --check` exit 0, the edited assertion green), shared_file_requests line 364.
- B3 (one rule for the map): resolved as the ACE ruled. R2 lines 64-66 (validate the worktree's map before the lock; names
  against the checks file in `--checks-file` mode); R3 lines 84-92 (map from the base tree, base without a usable block is full,
  a diff touching `ops/limits.yaml`, `org/schemas/limits.schema.yaml` or `org/tools/merge_gate.py` is full, the self-narrowing
  planted case at lines 105-107). See N1 and N2 for two loose ends of this design.
- B4 (escape, machine-readable test): resolved. R4 lines 113-136: `tier_escapes.yaml` is data, a test loads it and compares its
  prefixes with the real map; `ops/work-packages/S0/WP2a-scope-of-work.md` is a `full` path (line 404) and R3 tests it at
  lines 108-109. Verified true: `org/tools/tests/toolchain/test_workspace.py:14` reads that file, and the other real-tree
  tests (`test_real_tree_exits_zero`, `test_real_worklog_legacy_lines_pass`, `test_real_register_checks_clean`,
  `test_real_tree_has_no_worklog_findings`) run the records logic that `records-check` runs. But see P1 and N3.
- B5 (R14): resolved and honest. Lines 306-326. Verified against the code: `rulechange.py:30` watches only
  `^org/(?:[^/]+\.yaml|schemas/[^/]+\.yaml)$`, so only `org/schemas/limits.schema.yaml` of the package's files is a mechanically
  watched rule path; `org/records.yaml` `shared_files.paths` does list `org/PROTOCOL.md`, `org/schemas/**`, `pyproject.toml`
  and `uv.lock` and does not list `ops/limits.yaml` (so R14's "calls kept by process" is right for it). The call names all five
  files and the dependency; no red run is promised. See N6 for the stale-phrase residue.
- B6 (silence without limits.yaml): resolved. R7 line 191 (no `ops/limits.yaml`: a note, no finding; file present and a key
  missing: a finding), R5 line 155-156 (silent with no file, no entry or no worklog), both with a named
  `core/test_check.py::test_empty_tree_is_clean` pin (lines 165-166, 203).

Notes
- N1 resolved (line 158: "the one real breach by this definition", a planted log). N2 resolved (R5 lines 143-146: events from
  `org/lifecycle.yaml`, reuse of the replay). N3 resolved (R5 line 154; test that the real file has exactly one entry, lines
  166-167, line 538). N4 resolved (Risks line 503-504). N5 resolved (R9 lines 236-254: `__main__` path, subprocess test on a copy
  inside a clone, `sys.executable` so no uv flags are needed, hash before and after, metadata change skips the hop); one loose end,
  N5 below. N6 resolved: (a) `sys.executable` (R8 line 208-209), (b) Risks line 506, (c) `HOME` (line 224), (d) exit 3 and unchanged
  default (lines 216-219), (e) Risks line 507, (f) R3 lines 90-92 and R8 line 230. N7 resolved (R4 lines 124-129, 134-136). N8
  resolved (R2 lines 67-69, 77-79). N9 resolved (R6 line 177-181: docstring, help, `test_merge_lock.py`, the grep is recursive; R11
  zero wait when the key is missing). N10 resolved (R12, thread or subprocess with a join timeout, `pytest-timeout` not added).
  N11 resolved in form (R13 lines 298-303: parsed YAML compared, no interval strings in notes); see N7 below for how the base
  values are obtained. N12 resolved (R7 lines 193-199: why a second parser, plus the agreement test). N13 resolved (lines
  483-486: `ops/limits.yaml` added, U3 beside U4, 15-point chain). N14 resolved (Risks line 497: split or return to the ACE; R1 line 41: one run under load, count at or
  below half the cores).

### Section 2: the new push-backs

P1 (BLOCKING). R2/R3/R4 tier map versus R7, R8 and the package's own tests (lines 392-415, 188-205, 206-235, 477-481):
the scheduled tier loses a catch that the package itself creates. The scheduled tier (`org/tools/scheduled/`) runs
`scheduled-pytest` and not the main `pytest`, and today that is sound (`grep -rn scheduled org/tools/tests` finds only the gate
test's command strings). After U5 the main suite's `org/tools/tests/wp20/` holds the parser-agreement test, which loads
`watchdog.interval_hours` (R7, lines 197-199), and after U7 it holds the R8 gate tests that run `watchdog.py --check-heartbeat`
(lines 220-231). A later diff of `watchdog.py` alone (U6 is exactly that, and any future watchdog change) classifies as
`scheduled` and skips both tests; U3's `tier_escapes.yaml` is written before those tests exist, so it cannot show it. This is the
defect R4 exists to prevent (a prefix where the main suite fails and the tier's checks pass) and it breaks R3's validated_by
"no known catch is lost". Fix, either: (a) carve `org/tools/scheduled/watchdog.py` out to `full` in the map (a second
`full` path beside WP2a's; longest prefix already handles it) and add a `tier_escapes.yaml` row for it, updated by U5/U7's
hunks; or (b) put the agreement test and the R8 heartbeat tests in the scheduled suite. State which and make U5 and U7 carry
the row or the move. Blocking.

N1 (note). R3 line 84-85 and R4: `origin/<base>` is written, but the gate uses `{remote}/{base}` (`merge_gate.py:209-212`,
`args.remote`); say `<remote>/<base>` so the throwaway-repository tests with another remote name are not mis-specified.

N2 (note). R2/R3 (lines 64-66, 84-87): which tree supplies `merge_gate_pytest_workers`, and what "usable" means. The map
is validated in the worktree (before the merge) but classification uses the base's; the base's map is never validated by R2's
rules, and the worker count source is unstated. Say: both the tiers and the workers come from the base read (one read), a base
map that fails R2's validation is treated as unusable (every check, one worker, a line on stderr), and the worktree
validation is only there to refuse a bad edit early. Also validate: the same prefix may not appear in two tiers (a tie the
longest-prefix rule does not decide) and a lower tier's checks must be a subset of the higher's (else a mixed diff, "highest
tier wins", can skip a check the lower tier runs; or run the union). The longest prefix is otherwise well defined for the
real paths (`ops/work-packages/S0/WP2a-scope-of-work.md` is longer than `ops/work-packages/`); a file entry also matches
`...WP2a-scope-of-work.md.orig`, which is harmless (full).

N3 (note). R3 line 86-88: the forced-full floor (three paths) is a literal list in `merge_gate.py`, against R2's "the tier map
is the one place tiers and their paths are written". Name it as a constant the ACE's map cannot lower, and add `org/tools/recordslib/`
is not needed (no prefix means full), so leave it at three. Also the R8 alarm commit adds `ops/inbox/ACE.yaml` to the diff after the
first read of it; R3 says the head is re-read before classification, so an otherwise empty diff (full) becomes records. State
that the diff is taken after the alarm commit and that the alarm commit alone is a records diff, or that an empty pre-alarm diff
is still full.

N4 (note). R4/U2/U3 ordering (lines 130-131, 432-434, 476-477, 483): "both before the tier map merges" (Definition of good
enough) versus U2, which carries the ACE's `testing` hunk with the `records` and `scheduled` paths, merging before U3
writes the data that shows those prefixes safe. The first merge runs full, but every merge between U2 and U3 is classified
by an unverified map. Fix: U2's hunk carries `merge_gate_tiers` with `full` only (or an empty records and scheduled path
list) and U3 ships, with its data file, the ACE's second call that adds the records and scheduled paths and any carve-out
(line 414-415 already allows a second call); state that the carve-out lands in U3's merge so the test over the file and the
real map is green at U3.

N5 (note). R5 test line 163-164: "a `started` that would be the fourth awaiting acceptance is refused" is not what a `started` line
does (it adds to in flight, not to awaiting). By the rule's own text (line 150-152, "more awaiting than the second key") a
`started` is refused when awaiting already exceeds 3, or, if the intent is "no new work while 3 await", when awaiting is 3.
Pick one and write the test for it (the awaiting count before the line, 3 or 4). Also R5 line 154: the `ts` comparison
(history `ts` is minute-precision with `Z`, worklog `ts` varies: with and without seconds, some with no zone) must parse both
to UTC, not compare strings ("…T22:15Z" sorts after "…T22:15:30Z"); say so and add one planted case.

N6 (note). R14 and D7 (lines 33, 318-320, 347, 363): the stale-phrase residue. `org/PROTOCOL.md:211` (§7, Tier 1: "the full
suite ... the merge gate (§12) runs it") is a third statement that is false for a records merge and is not in D7; add it. `.claude/agents/pm.md:62`
says "runs the five checks" and the scope's "reads as the gate's checks" is not what it says; either accept it as known drift
in the risks or log it for the next library edit. `merge_gate.py` docstring lines 7-8 (five checks) is in U2's file: say U2 edits it.
R14: `pytest-xdist` brings `execnet` into `uv.lock`; name it in the ACE's call.

N7 (note). R13 verified_by (lines 298-303): "their values at the base" needs a source. A test cannot depend on `git show origin/dev` (no
remote in a clean clone; the base moves after the merge). Pin the values as literals in the test (prompt hash, runner, cadence,
brief per job), or compare against the files' own text with the `note:` line removed.

N8 (note). R9 (lines 236-254): the existing sync at the start of `run()` (after the script is loaded) versus the new fast-forward in
`__main__`: say whether `run()`'s sync is removed or left as a no-op second pass, so there are not two implementations of
the fast-forward. Also D3 (line 31) omits `org/tools/recordslib/worklog_flight.py`, which the blast zone lists.

N9 (note). Size. U2 (3 points: R2, R3, the summary line, the schema, a stub harness) and U6 (3 points: R9 through R13, five
job files and a subprocess re-exec test) are the two dense units for about two hours each. The table is "indicative; the PM
cuts them", so this is not a defect, but the PM should expect to re-cut: move R10 and R13 to U7 or U5, which are 2 points and
lighter. Any move must keep `watchdog.py` in the order U5, U6, U7.

### Section 3: feasibility and the numbers
- Units 2+3+2+3+2+3+2 = 17 build, reviewer 3, total 20, estimate 21 = `scope_caps.work_package_max_points` (`ops/limits.yaml:51`,
  21). Consistent.
- Serial chain U1 (2), U2 (3), U4 (3), U5 (2), U6 (3), U7 (2) = 15 points. `limits.schema.yaml` goes U2, U4, U5; `ops/limits.yaml`
  in the same order (history entries at the same end of the list, stated); `watchdog.py` U5, U6, U7; `merge_gate.py` U2 and U7
  only (true; U6 does not touch it). U3 runs beside U4 and after U2. U7 after U2 and U6. `org/PROTOCOL.md` is touched by
  U3 (§7, §12) and U4 (§14): different sections, a textual merge is clean; say so if wanted.
- Stop rule (lines 496-498): more than ten tests needing a pin, the PM stops, the package is over the cap, so it is split or
  returned to the ACE before the next unit starts. Present and unambiguous; put the number ten in U1's row too (line 475), where
  the builder will look.
- Gate after this package: the first merge of U2 runs full (base has no block); U2, U4, U5, U7 touch `ops/limits.yaml`,
  `limits.schema.yaml` or `merge_gate.py` or files with no prefix, so run full; U6 is the only unit that classifies below full,
  which is the P1 case.

### Limits of this review
No unit code exists, so each requirement was checked as written against the real code and data at e8e7c51 (gate, watchdog,
recordslib rules, `org/records.yaml`, `ops/limits.yaml`, PROTOCOL sections, the main suite's real-tree reads), not run. The
worklog replay is a scratch script (not kept). One run of `records.py check`; the main and scheduled suites, ruff and the
`-n 4` run were not repeated (the earlier review's 1513 passed in 148 s stands as the first measure). No file of the repository was
written, committed or pushed; the scratch worktree was removed and the session's own tree is clean.

---

## Third code review of the scope S0/WP20 (T8), narrow pass

Scope: `ops/work-packages/S0/WP20-scope-of-work.md` (557 lines) and the `plan.yaml` entry. Branch S0-scope-WP16, head d09b9e5.
Date 2026-12-31. Role: code-reviewer, read-only. Line numbers are those of the scope file at d09b9e5.

### Verdict: PASS, with 5 notes (none blocking; note 1 is a one-cell edit worth making in the same pass)
P1 is resolved and N1-N9 are resolved in the text. Nothing added since e8e7c51 opens a hole. Points are 17 + 3 = 20, est 21.

### 1. P1
- Tier map: `org/tools/scheduled/watchdog.py` is a `full` path beside WP2a's (line 410, with the carve-out comment), under the
  `scheduled` tier's `org/tools/scheduled/` prefix; longest prefix already handles it (R2 lines 62-64, Agent's defaults 533-535).
- `tier_escapes.yaml`: R4 line 131 names it as the second planned escape, a planned row naming the tests U5 (parser agreement, R7)
  and U7 (R8 gate tests) add. U3's row (483) carries "the planned row for `watchdog.py`"; U5 (485) and U7 (487) carry "the flip of
  its row".
- U3 when it lands: the carve-out is in the map, the row is planned, the named files are absent, so the rule "planned only for a
  file a later unit will add" is satisfied and U3's test is green. The prefixes-equal test (138-140) is green because the
  carve-out lands in the same merge (483). U6 changes `watchdog.py` only and classifies full. Coherent.
- Flips stay inside blast zones: U5 and U7 both list `org/tools/tests/wp20/**` (485, 487; blast_zone line 336).
- Gaps (notes 1-3 below): U5 and U7 are not ordered after U3; the planted case for the planned-row rule is missing; a row that names
  two files cannot flip in two steps.

### 2. N1-N9
- N1 resolved: `<remote>/<base>` lines 84-85, 94 (and the map comment, 402).
- N2 resolved: one read supplies tiers and workers (86-87); usable = passes R2 validation (87-89); prefix in two tiers refused
  and lower tier's checks a subset of the next higher (65, 88); worktree validation only refuses early (90); tests 76. One gap, note 4.
- N3 resolved: constant `FORCED_FULL` (91-93); diff taken before the alarm commit, an otherwise empty merge stays full, and
  `ops/inbox/ACE.yaml` joins as a records path (96-99). A records-only merge plus the alarm path stays in the records tier
  (`ops/inbox/` is in its paths, 404), so the lock is held for ruff and records-check plus the heartbeat run (bounded at 60 s,
  218-219, only when the beat is slow). Holds seconds in the normal case.
- N4 resolved: U2 hunk has empty records and scheduled paths, U3 carries the second hunk with the data (397, 403, 483).
- N5 resolved: rule refuses a `started` after which awaiting exceeds 3 (159-161); tests line 170-171: four awaiting refused, three
  accepted, the fourth's `delivered` never refused; coherent (a `started` does not change awaiting). ts parsed to UTC (161), with
  planted seconds and no-zone cases (173). Not stated: which zone a zone-less `ts` is read in (presumably UTC); minor.
- N6 resolved: D7 names the Tier 1 paragraph (33), U3 row (483), known drift (515), docstring in U2 (482), `execnet` (317).
  Residue in note 5.
- N7 resolved: literals pinned in the test (310). N8 resolved in form (252); see note 3. D3 now lists `worklog_flight.py` (29).
- N9 resolved: re-cut text (489) and the ten-pin stop rule in U1 (481) and Risks (503).

### 3. Since e8e7c51
`git diff e8e7c51 d09b9e5` touches the scope only (41 insertions, 34 deletions); every hunk is one of the above. No new hole.
Numbers: units 2+3+2+3+2+3+2 = 17; team 17 + 3 = 20 (373-374, 474); est 21 = cap; plan.yaml est 21, depends_on WP1a and WP2b, as in the scope.

### 4. Notes
1. Line 485-489 (U3 ordering): U3 is "beside U4" and starts after U2 only; U5 starts after "U4's schema merge" (485) and U7 after
   "U2 and U6" (487). Nothing forces U3 before U5 or U7, yet their flip edits a file U3 creates. Fix: U5 "Starts after: U3 and U4's
   schema merge", and U7 "U2, U3 and U6" (U6 is after U5, so the U3 edge on U5 suffices, but say it). Also add U3 to the serial
   order of `ops/limits.yaml` (U3's hunk, 483) in line 490 ("the order U2, U3, U4, U5").
2. Lines 131 and 138-143: the rule "planned only if the row names a file U5 or U7 will add; red once the file exists" is in R4's text
   but not in verified_by, and it has no planted case. Add two: a planned row naming a file no unit will add is red; a planned
   row whose file exists is red. The allowed names must be literals in the test (a test cannot know the future), say so. "A later
   unit's test fails" (131) is better stated as "U3's test fails, at U5's or U7's merge".
3. Line 131: one row "naming those two tests" cannot flip in two steps (U5 adds one file, U7 the other; between them the row is half
   true). Make it one row per file (each planned, each flipped by its own unit).
4. R3 verified_by (103-115) tests "a base without a `testing` block"; add a base whose map is present but fails R2 validation (two
   tiers share a prefix, or `scheduled` has a check `full` lacks): runs every check, one worker, a line on stderr. The text says it (87-90); the test list does not.
5. Line 353 (blast_zone): "org/PROTOCOL.md  # §7 item 4, §12 and §14 only" omits the §7 Tier 1 paragraph that D7 (33) and U3 (483) edit. Make it "§7 item 4 and Tier 1, §12 and §14 only".
   Also R9 (252): say that a failure of the helper in `__main__`, which runs before `main()` has the alarm machinery, is left to
   `run()`'s own call (which then fails through `fail()`), so the test at 261 of "non-fast-forwardable clone fails the run with the alarm" is satisfiable; otherwise a
   fetch failure in `__main__` has nowhere to alarm. The helper is idempotent as stated (second call fetches, finds nothing to merge).

### Checks and exit codes
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` in a detached scratch worktree of d09b9e5: exit 0,
  "0 finding(s), 82 superseded". Scratch worktree removed and pruned.
- `git diff origin/dev...S0-scope-WP16 --stat`: two files (scope, `plan.yaml` +16).
- `git diff e8e7c51 d09b9e5 --stat`: the scope only.
- Hygiene grep of the scope and the plan diff for home paths, personal names, model vendors, attribution: the only matches are the `.claude/` directory name. Exit 0 clean.
- Read of `org/tools/scheduled/watchdog.py` at `origin/dev` (`run()` 844-875, `fail()` 878, `main()`, `__main__`) for R9.

### Limits
Read of the scope against the current code; no unit code exists, so the tests described were not run. The U3-before-U5 order
was read from the units table; the PM may cut differently (the table is indicative), which is why note 1 asks for the edge to be written. No commits, pushes, appends or sessions.

