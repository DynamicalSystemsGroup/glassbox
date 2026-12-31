---
id: S0/WP2b
title: the records tool's core, part b (merge-lock and sample)
type: T8
subsystem: S0
status: draft
approval: the ACE, for S0's own work (org/PROTOCOL.md §4; this is T8, so not under the PM self-approval types); in the register
acceptance: the ACE, in ops/records/S0/WP2b.yaml and the register
goals:
  - {id: S0/WP2b-G1, text: "PMs in different worktrees can never merge into dev at the same time: one lock, held only for the short merge step, refused when held and recoverable when stale"}
  - {id: S0/WP2b-G2, text: "the register auditors' sample is drawn by a tool, reproducibly: every trust-touching entry and every PM self-approval always, plus the stated rates of the other entries and of the units merged that day"}
  - {id: S0/WP2b-G3, text: "the chief engineer's audit sample of the ACE's calls is drawn by a tool, reproducibly, and always contains every rule change"}
  - {id: S0/WP2b-G4, text: "both are reachable as records.py merge-lock and records.py sample, with tests that plant their failures"}
  - {id: S0/WP2b-G5, text: "`append` cannot be raced into writing what `check` rejects: it takes the merge gate's own lock around its read, check and write (the ACE, 2026-12-31, after S0/WP2c-R12)"}
non_goals:
  - "records.py's check, append, set and its schemas (S0/WP2a); this work package edits records.py only for U5's registration lines"
  - "query, board, trace, burnup and forecast (S0/WP8); team, post, watercooler, learnings and human (S0/WP9)"
  - "dispatching the register auditors or running the schedule (S0/WP1a's scheduled tasks); this tool only draws the sample"
  - "recording what was sampled or what an audit found: sample writes nothing, and audit-exception entries are the ACE's (org/ORG.md)"
  - "the merge itself, tier 1, the push, or any git write other than the lock file; the lock does not run git merge"
  - "changing any rate, or the register schema, or limits.yaml (the ACE's); the requests below ask for the two small additions"
  - "network locking: the lock serves worktrees of one clone on one machine (OD-14), not hosts sharing a filesystem"
deliverables:
  - {id: S0/WP2b-D1, path: org/tools/records_lock.py, serves: [S0/WP2b-G1, S0/WP2b-G4]}
  - {id: S0/WP2b-D2, path: org/tools/records_sample.py, serves: [S0/WP2b-G2, S0/WP2b-G3, S0/WP2b-G4]}
  - {id: S0/WP2b-D3, path: org/tools/tests/wp2b/, serves: [S0/WP2b-G1, S0/WP2b-G2, S0/WP2b-G3, S0/WP2b-G5]}
  - {id: S0/WP2b-D4, path: org/tools/recordslib/append.py, serves: [S0/WP2b-G5]}
  - {id: S0/WP2b-D5, path: org/tools/merge_gate.py, serves: [S0/WP2b-G1]}
  - {id: S0/WP2b-D6, path: org/tools/scheduled/watchdog.py, serves: [S0/WP2b-G1]}
requirements:
  - id: S0/WP2b-R1
    text: >-
      `merge-lock take` creates the lock atomically, so that of any number of simultaneous takers, from any worktree of
      the clone, exactly one succeeds; every other refuses at once (exit status 3), naming the holder, its worktree and
      when it took the lock, and waits only if given `--wait <seconds>`
    traces_to: [MG9]
    verified_by: >-
      race test: a throwaway repository with `git worktree add` twice; two processes, one per worktree, released
      together by a start barrier, run `take`; across 50 rounds exactly one exit 0 and one exit 3 in each, and no round
      leaves two lock files or a lock file with partial content
    validated_by: >-
      the property org/PROTOCOL.md §12 relies on: PMs never race on the push to `dev`; the lock holds under the
      worktree layout (`../glassbox-wt/<S>-pm`)
  - id: S0/WP2b-R2
    text: >-
      The lock is one file in the directory `git rev-parse --git-common-dir` names (resolved to an absolute path), the
      same file from every worktree; `release` removes it only for the holder that took it (by the token `take` printed),
      refuses otherwise (exit 4) and does nothing when no lock is held (exit 0, noted); `status` prints the holder or
      "free" and never changes anything
    traces_to: [MG9]
    verified_by: >-
      test: from the main checkout and from two linked worktrees, `take` in one then `status` in the others show the same
      holder; release with a wrong token refuses and leaves the file; release with the right token frees it and a second
      take then succeeds; the lock file is under the common git directory, not in any worktree's tree, so `git status`
      stays clean
    validated_by: "a PM in its own worktree sees the lock another PM holds, and nothing the lock does dirties a checkout"
  - id: S0/WP2b-R3
    text: >-
      A stale lock is detected and reclaimed, and a live one never is: stale means older than the lock's time to live
      (default 10 minutes, read from `time_boxes.merge_lock_ttl_minutes` in ops/limits.yaml when present) or held by a
      process on this host that no longer exists (process liveness is a single-host check: it is meaningless for a lock
      taken from another host, where only the time to live applies); a reclaim is reported on stderr with the previous
      holder's record and is done by an atomic rename of the stale file, so two takers reclaiming together still leave exactly one winner
    traces_to: [MG9]
    verified_by: >-
      tests: (a) a lock whose recorded process has exited is reclaimed by the next `take`; (b) a lock older than the time
      to live, with a living process, is reclaimed; (c) a lock younger than it, with a living process, is refused; (d) two
      takers racing over a planted stale lock: exactly one wins; (e) `--ttl` overrides the limit, which overrides the
      built-in
    validated_by: "a crashed PM session cannot hold up every other PM's merge, and a slow merge is not broken under its holder before the time to live"
  - id: S0/WP2b-R4
    text: >-
      `sample auditors` draws the register auditors' sample for a UTC day (default today, `--day` to choose): always every
      trust-touching entry and every PM self-approval, plus a seeded draw of `register_sample_rate` of the contract,
      scope and other entries, and of `merged_unit_sample_rate` of the units merged that day; each drawn item states why
      it is in (`always-trust`, `always-self-approval`, `sampled`, `merged-unit`)
    traces_to: [R-31, MG9]
    verified_by: >-
      planted-fixture test: a register and worklog fixture with known counts of each class; for 30 seeds, every trust
      entry and every PM self-approval is in the output; the count drawn from each of the contract, scope and other
      classes is ceil(rate x class size) and the units drawn ceil(rate x units merged that day); rate 0 draws no sampled
      item and still every always item; rate 1 draws everything; entries of by: auditor, and entries or units of other
      days, never appear
    validated_by: >-
      org/ORG.md's audit coverage ("every register entry touching trust and every PM self-approval of S0 ... a sample of
      the rest") is met by the tool, not by hand (phase 0's gate: no audit sampling by hand, OD-24)
  - id: S0/WP2b-R5
    text: >-
      Both rates are read from ops/limits.yaml, `audit.register_sample_rate` and `audit.merged_unit_sample_rate`, at each
      call; a missing key, a non-number, or a value outside 0 to 1 is an error (exit 2) naming the key; no rate is built
      into the tool, and `--rates-from <file>` points the same read at a fixture
    traces_to: [MG9]
    verified_by: >-
      tests: the fixture limits file's values are the ones used (change a value, the draw size changes); each bad value
      and a missing key refuses with the key named; grep of the two modules finds no numeric literal standing in for a rate
    validated_by: "the ACE retunes the audit by editing limits.yaml alone (org/PROTOCOL.md §14)"
  - id: S0/WP2b-R6
    text: >-
      Sampling is deterministic given its inputs: the same register, worklog, limits, day and `--seed` give byte-identical
      output; a different seed gives a different draw (over a population large enough); the draw does not depend on the
      order of lines in the files; without `--seed` the tool draws one from the system, prints it, and the printed seed
      reproduces the draw
    traces_to: [R-31, MG9]
    verified_by: >-
      tests: two runs, equal bytes; the fixture's lines shuffled, equal bytes; seeds 1 to 20 give more than one distinct
      sampled set; run twice with a printed seed, equal bytes
    validated_by: "an auditor or the chief engineer can re-draw the same sample later and see that the tool, not a person, chose it"
  - id: S0/WP2b-R7
    text: >-
      `sample ace-calls` draws the chief engineer's audit sample (OD-18) from the register's entries with `decision: call`
      and `by: ACE` in a window (`--since`, default the last 7 days): always every rule change, plus a seeded draw of the
      other calls at the rate in `audit.ace_call_sample_rate` (0.2, read like the other rates, R-5), with at
      least one call drawn when any exist; each item states why it is in (`always-rule-change`, `sampled`) and carries its
      `not_escalated_because`
    traces_to: [R-31, MG9]
    verified_by: >-
      planted-fixture test: calls of several kinds, three of them rule changes; for 30 seeds all three are in; the other
      calls are drawn at the stated rate; entries that are not calls by the ACE, and calls outside the window, never
      appear; an empty window gives an empty sample and exit 0
    validated_by: >-
      "every call the ACE makes without escalating is in the register for his audit" (R-31) and "every rule change the ACE
      makes is always in his sample" (org/ORG.md, OD-20) hold by construction
  - id: S0/WP2b-R8
    text: >-
      Entries are classified by rules the module states in one place, and tested against the register and the scopes: a
      register entry is trust-touching when its `reviewers` include trust-reviewer or trust-auditor, or when its package's
      scope of work has type T7 or lists a boundary in `factoring.boundaries`; a PM self-approval is `by: PM` with
      `decision: approved`; a contract entry has `decision: contract-decided`; a scope entry has `decision` approved,
      scope-revised or team-addition (not `by: PM`); a rule change is an ACE `call`, or any ACE entry, whose evidence or
      note names a path matching `org/*.yaml`, `org/schemas/*` or `ops/limits.yaml`; a merged unit is a worklog line with
      `event: done` and a non-empty `unit` on the day; a package with no scope file is classified on its reviewers alone
    traces_to: [R-31, MG9]
    verified_by: >-
      one test per rule on the planted fixture, including a scope fixture of type T7, one listing a boundary, and one
      absent; and a test that every `decision` value the register schema allows falls in exactly one class
    validated_by: "a reviewer reading the module's rule table and the ORG.md audit text finds the same classes"
  - id: S0/WP2b-R9
    text: >-
      `records.py merge-lock` and `records.py sample` run the two modules with the same arguments, exit statuses and
      output, once unit U5 lands; each module also runs on its own (`uv run python org/tools/records_lock.py ...`) so
      the lock is usable before U5, and the modules themselves share no file with records.py
    traces_to: [MG9]
    verified_by: >-
      after U5: `uv run python org/tools/records.py merge-lock status` and `... sample auditors --seed 1` equal
      the modules' own output on the same inputs; before it, the same checks through `uv run python org/tools/records_lock.py` and `uv run python org/tools/records_sample.py`
    validated_by: "org/PROTOCOL.md §1 and §12 name `records.py merge-lock` and `records.py sample` as the way"
  - id: S0/WP2b-R10
    text: >-
      `append` takes the merge gate's own lock (the file R1 to R3 define, under the same name, not a second lock or a
      per-file flock) around its read, its check (S0/WP2c-R12) and its write, so that two concurrent appends cannot
      both pass the check. It holds the lock only for those seconds, waits for it up to a bounded time (default 30
      seconds, `--wait` overrides) and then refuses with exit 2 and a message naming the holder; it releases it on
      success, on refusal and on any exception. A caller that already holds the lock (it passes its token, as a PM does
      for the whole merge step) is not made to take it again, so a PM appending inside its own merge never deadlocks;
      a lock held by another PM for a whole merge step (minutes) is waited for only up to the bound, and the refusal
      says so. Starts after U2 (the lock) has landed
    traces_to: [MG9]
    verified_by: >-
      tests, first, on a scratch tree: two concurrent appends of the same illegal move (a `started` for one unit):
      exactly one line is written and the other is refused by the check (today both are written); the lock is released
      after a refusal and after an exception; a held lock makes append wait then refuse with exit 2 naming the holder; a
      caller passing its own token appends while holding it; the full suite and `check` stay green
    validated_by: "the worklog and the register are only ever written through the tool (R14 of S0/WP2a), and the tool cannot be raced into writing what its own check rejects (the ACE, 2026-12-31)"
  - id: S0/WP2b-R11
    text: >-
      the merge procedure is a committed script, `uv run org/tools/merge_gate.py <branch>...`, not text in a PM's
      scratchpad (the ACE, 2026-12-31, register entry c6f0721 on ace/wp2b-merge-gate). It takes the merge lock with
      `records_lock take` (bounded wait), fetches, detaches on origin/dev, merges the named branches with `--no-ff`,
      runs the five checks (`ruff check org/tools`, `ruff format --check org/tools`, `pytest org/tools/tests`, the
      scheduled suite with UV_PYTHON_PREFERENCE unset, `records.py check`), each as its own subprocess whose EXIT
      STATUS alone decides (0 is green; anything else is red, including pytest's 5, a strict xpass, a usage-line exit
      and an unreadable run; never the output text), pushes `HEAD:dev` only if all five are 0, and releases the lock
      in every case it still holds. Just before the push it checks, by its token, that it still holds the lock (the
      ACE, 2026-12-31: a merge longer than the ttl can be reclaimed mid-run); if it does not, it aborts without
      pushing, exits 3 and says the lock was lost; it releases only a lock it still holds. The check commands are one list in one place. The lock tool never runs git merge; this script
      does. Exits: 0 pushed, 3 lock held, 4 conflict (the merge aborted), 5 a check was red (naming which, with its last
      lines). Standalone: not registered in records.py (the shared file is not touched again). Starts after U2
    traces_to: [MG9]
    verified_by: >-
      tests, first, on a throwaway repository with a bare origin: all five green pushes and releases; each of the five
      forced red, one at a time (one exiting 5, one printing the word failed but exiting 0, which is green), leaves origin
      unmoved and the lock released; a conflict aborts the merge and releases; a held lock exits 3 and touches nothing; a
      SIGTERM to the script mid-run releases the lock; the lock reclaimed mid-run (planted by another taker after the
      checks) leaves origin unmoved, exits 3 and says the lock was lost; the check list is read from one place
    validated_by: "the merge gate is the only way into dev (PROTOCOL.md section 12) and its guard was wrong twice by text (the ACE, 2026-12-31)"
  - id: S0/WP2b-R12
    text: >-
      the watchdog never deletes a lock it no longer holds (the ACE, 2026-12-31, register entry 1b5840a on
      ace/wp2b-watchdog-unlink, after the U2 review found it). `merge_lock` in org/tools/scheduled/watchdog.py today
      creates the lock name as a file with O_EXCL and unlinks it unconditionally; a run that holds the lock past the
      ttl has it reclaimed as stale by a PM, and then deletes the PM's fresh lock. It takes and releases through
      `records_lock` (take with a token, release by token), or else releases by an unlink checked by token or inode;
      it keeps its retry and timeout behaviour and its own tests. The edit is limited to `merge_lock` and its tests (the
      ACE approved the shared-file request); the watchdog's worktree follows origin/dev by itself, so this code is live
      on the chief engineer's machine within the hour of reaching dev: it merges only with the watchdog's own suite
      green and a fresh reviewer's pass, in the switch merge, and the launchd plist is not touched
    traces_to: [MG9]
    verified_by: >-
      tests, first: a watchdog that holds the lock past the ttl and is then reclaimed by another taker leaves the new
      holder's lock in place when the watchdog finishes (the failing case today); a normal run takes and releases; the
      watchdog waits for a lock another party holds and times out as before; a leftover mkdir directory is refused
      without a traceback; the scheduled suite (`env -u UV_PYTHON_PREFERENCE uv run --no-project --managed-python --with
      pytest --with pyyaml --with jsonschema python -m pytest org/tools/scheduled/tests -q`) and the main suite exit 0
    validated_by: "a PM's merge lock is never removed by a process that no longer holds it (the ACE, 2026-12-31)"
blast_zone:
  - "org/tools/scheduled/watchdog.py"   # U8 only: merge_lock; shared with S0/WP1a (delivered); and its tests under org/tools/scheduled/tests/
  - "org/tools/merge_gate.py"   # U7
  - "org/tools/recordslib/append.py"   # shared with S0/WP2a and S0/WP2c (both delivered): unit U6 only, the lock around read, check and write
  - "org/tools/records_lock.py"
  - "org/tools/records_sample.py"
  - "org/tools/tests/wp2b/**"
  - "org/tools/records.py"   # shared with S0/WP2a (its file): unit U5 only, and only the registration lines (two imports, two subparsers); U5 starts only after S0/WP2a is accepted
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: the records tool (merge lock and sampling commands), owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "org/tools/records.py (a shared file, WP2a's): register `merge-lock` and `sample` as subcommands that call records_lock.main and records_sample.main; done as the named unit U5 of this work package (own blast zone: only those registration lines, own fresh reviewer), starting only once S0/WP2a is accepted; the ACE's approval of this scope is the keeper's approval of that edit; no more than the two imports and two subparsers"
    - "ops/limits.yaml and org/schemas/limits.schema.yaml (the ACE's, with the schema S0's): add time_boxes.merge_lock_ttl_minutes: 10 and, audit.ace_call_sample_rate: 0.2, each approved by the ACE, each with its history entry"
team:
  - {role: test-engineer, units: 1, points: 2}
  - {role: build-engineer, units: 1, points: 2}
  - {role: python-developer, units: 5, points: 10}
  - {role: reviewer}
depends_on: [S0/WP2a, "S0/WP2a's records.py CLI entry (subcommand registration), for U5 only; U5 starts after S0/WP2a is accepted"]
---

# S0/WP2b — the records tool's core, part b (merge-lock and sample)

## Purpose

Phase 0's gate says phase 1 never starts with the merge lock held by convention or the audit sampling done by hand
(OD-24). This work package builds the two commands that remove both: `merge-lock`, which lets many PMs in many worktrees
take turns on `dev` (`org/PROTOCOL.md` §12), and `sample`, which draws, reproducibly, what the register auditors and the
chief engineer look at (`org/ORG.md`, OD-18, OD-20). Both live in modules of their own, beside `records.py`, so they share no file
with S0/WP2a; unit U5 registers them in `records.py`.

**The assumption about S0/WP2a.** Its scope was not yet written when this one was drafted. This scope assumes it delivers
`org/tools/records.py` as an argparse command with one subparser per subcommand, with PyYAML as its dependency (declared
in `pyproject.toml`, which WP2a owns), and that `org/tools/` is the directory modules are imported from. If WP2a's
layout differs, only U5 changes. WP2b adds no dependency of its own (standard library and PyYAML). **PyYAML comes through the workspace lock:** the
modules are run with `uv run` inside the root uv workspace, in which `org/tools` is a member whose `pyproject.toml` declares
pyyaml, with the one root `uv.lock` (the ACE's WP15 decision); no PEP 723 inline metadata is used. That workspace is
WP2a's and WP15's to create; WP2b's modules need only the import to resolve under `uv run`.

**How the tool is run.** Python only through uv: `uv run python org/tools/records_lock.py take --as <PM>` (and
`uv run python org/tools/records.py merge-lock take ...` after U5). The modules read nothing from the host's Python.

### merge-lock (the design)

- Subcommands: `take --as <name> [--wait <s>] [--ttl <minutes>]`, `release --token <t>`, `status`. `take` prints the
  token on stdout (JSON: token, holder, worktree, pid, host, acquired_at, expires_at) for the PM to pass to `release`.
- The lock file is `<git-common-dir>/glassbox-merge.lock` *(default name)*, made by writing a private temporary file
  in that directory and `os.link`ing it to the lock name: the link is atomic and fails if the lock exists, and the file
  never appears half written. The worktree is found from the current directory with `git rev-parse --show-toplevel`.
- Exit statuses: 0 success; 2 usage or configuration error; 3 refused, held (the holder named); 4 release refused, not the
  holder. Reclaiming a stale lock (R-3) is an atomic rename of the old file to a unique name (only one racer's rename succeeds), then the same atomic create.
- The time to live is read from `time_boxes.merge_lock_ttl_minutes` in `ops/limits.yaml`, found from the worktree's top
  level; if the key is absent the built-in 10 minutes holds *(default)*, so the tool works before the ACE adds the key.
  PROTOCOL.md says the lock is "held only for that short step" (a fetch, a re-merge, affected tests, a push); 10 minutes
  allows a slow push without letting a crash block the others for long.
- It never runs git merge, fetch or push, and never writes outside the git common directory.

### sample (the design)

- `sample auditors [--day YYYY-MM-DD] [--seed N] [--register P] [--worklog P] [--limits P] [--scopes-dir D]`
  and `sample ace-calls [--since TS|--days N] [--seed N] ...`. Output is one JSON document on stdout: the seed, the
  day or window, the rates as read, the population counts per class, and the items (the register line number and the
  entry, or the worklog unit) each with `why`. Reads only; writes nothing.
- Defaults: `ops/logs/register.jsonl`, `ops/logs/worklog.jsonl`, `ops/limits.yaml`, `ops/work-packages/` (a package's
  scope is `<S>/WPn-scope-of-work.md` in it).
- **Reading the rates.** `yaml.safe_load` of limits.yaml; `audit.register_sample_rate` (now 0.2) and
  `audit.merged_unit_sample_rate` (now 0.1), each a number from 0 to 1 inclusive, else exit 2 naming the key.
- **Draw.** The population of each class is sorted by (ts, canonical JSON of the entry), so line order does not matter;
  `random.Random(f"{seed}|{stream}|{day}")`, with one stream name per class, draws `ceil(rate x n)` from a class of n
  *(default: ceil, so a non-zero rate never draws nothing from a non-empty class)*. Sampling is without replacement.
  Always-in items are removed from their classes first and never drawn twice.
- **Classes of register entries** (day = the entry's `ts` date, UTC; entries of `by: auditor` are the audits themselves
  and are excluded): `always-trust`, `always-self-approval`, then `contract`, `scope`, `other`, as R-8 states. An entry that is both
  trust-touching and a self-approval is listed once with both reasons.
- **Merged units.** Worklog lines with `event: done` and `unit` set whose `ts` falls on the day; the auditor finds the merge
  commit with `git log --merges --grep "<unit>:"` (`org/PROTOCOL.md` §12).
- **The chief engineer's sample.** Population: register lines with `decision: call` and `by: ACE` in the window (the
  weekly report's cadence, `chief_engineer_report: weekly`). Always: rule changes (R-8). Others: drawn at
  `audit.ace_call_sample_rate` (0.2, approved), at least one if any exist.

## Definition of good

Both commands are the only way anyone takes the lock or draws a sample; the lock cannot be taken twice or left behind
by a crash for more than its time to live; the same sample can be re-drawn by anyone from the same seed; the
classification is data a reviewer can read in one place, not code scattered across the draw; the tests plant every
failure the commands exist to prevent (a double take, a stale lock, a trust entry left out, a rate ignored, a rule change
missed) and each is caught.

## Definition of good enough

S0/WP2b-R1 to R12 met: the two-worktree race test green 50 rounds in a row, on the host and in a linux/arm64 and a
linux/amd64 container (S0/WP15's CI runs it from a clean clone); the planted-fixture sample tests green for 30 seeds;
tier 0 clean (`uv run ruff check`, `uv run ruff format --check`, `uv run pytest`); every unit reviewed; U5
landed and R-9 shown; the register-auditor brief (`.claude/agents/register-auditor.md`) and `org/PROTOCOL.md` §12 need no
word changed to match the tool, or a change is requested through the shared-file rule.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above.

## Trace

| Requirement | Parent | Goal | Verification | Validation |
|---|---|---|---|---|
| S0/WP2b-R1 to R3 (the lock) | no R-n names the merge lock; it serves D-1 (the records tool, `org/missions/1/mission.yaml`) and `org/PROTOCOL.md` §12 | MG9 | race, location, stale tests | PMs never race on `dev` |
| S0/WP2b-R4, R6 to R8 (the auditors' sample) | R-31 (every ACE call in the register for audit) for the sample's basis; the auditors' coverage itself is `org/ORG.md`'s, which no R-n states | MG9 | planted-fixture, seed and classification tests | audit coverage by tool, not by hand |
| S0/WP2b-R5 | `org/PROTOCOL.md` §14 (limits are tunable data) | MG9 | rate-reading tests | the ACE retunes by editing data |
| S0/WP2b-R7 (the chief engineer's sample) | R-31, OD-18, OD-20 | MG9 | planted-fixture test | his audit of the ACE's calls |
| S0/WP2b-R9 | D-1 | MG9 | CLI equivalence | the commands named in PROTOCOL.md exist |
| S0/WP2b-R12 (the watchdog's lock release) | the ACE's ruling of 2026-12-31 | MG9 | test of a reclaimed watchdog lock | a PM's lock is never deleted by a process that no longer holds it |
| S0/WP2b-R11 (the merge gate script) | the ACE's ruling of 2026-12-31 | MG9 | throwaway-repo tests | the guard decides on exit codes |
| S0/WP2b-R10 (append under the lock) | D-1, the ACE's ruling of 2026-12-31 | MG9 | concurrent-append test | the tool cannot be raced into writing what its check rejects |

D-1 serves MG9 (`org/missions/1/mission.yaml`); R-29 (the worklog, burnup and forecast) is WP8's and is not claimed here.

## Team (T8 template, with additions)

- **build-engineer** (the template's role), 1 unit, 2 points: merge-lock (D1) and its git-common-directory handling,
  which is the infrastructure half. Units are at most 8 points and sized for `unit_target_hours` (2).
- **python-developer**, 2 units, 4 points: the sampler (D2, 3 points) and the registration unit U5 (1 point). *Addition, with its reason:* the T8 template has no
  Python author; this is Python tooling, and the role file says Python only through uv with tier 0 as above.
- **test-engineer**, 1 unit, 2 points: the planted register, worklog, limits and scope fixtures and the two-worktree race
  harness (D3). *Addition, with its reason:* the planted-defect fixtures and a concurrency harness are the work, and the
  author of a command should not write the only tests of it. Test first: its unit lands before the other two begin.
- **reviewer**, every unit; specialist: code-reviewer (T8). No trust-reviewer: no boundary B1 to B13 is touched (the
  sample is of audit coverage over the register, not a status).

Total 14 points in units (U1 2, U2 2, U3 3, U5 1, U6 2, U7 2, U8 2: U6, U7 and U8 added by the ACE's rulings of 2026-12-31), which the plan's estimate of 21 covers (the scale is 1, 2, 3, 5, 8, 13, 21; 14 is not on it, so it rounds up to 21, the cap).

### Indicative units *(default)*

| Unit | Role | Points | Blast zone | Content |
|---|---|---|---|---|
| S0/WP2b-U1 | test-engineer | 2 | `org/tools/tests/wp2b/**` | fixtures (planted register of every decision kind, a worklog, a limits file, scope files of type T7, with a boundary, and absent); the race harness; the tests of R-1 to R-8 written first, failing |
| S0/WP2b-U2 | build-engineer | 2 | `org/tools/records_lock.py` | R-1 to R-3 until their tests pass |
| S0/WP2b-U3 | python-developer | 3 | `org/tools/records_sample.py` | R-4 to R-8 until their tests pass |
| S0/WP2b-U8 | python-developer, a fresh reviewer of its own | 2 | `org/tools/scheduled/watchdog.py` (merge_lock only), `org/tools/scheduled/tests/**` | R-12: tests first (the reclaimed-watchdog case fails today), then the edit; starts after U2; lands in the switch merge only with the scheduled suite green and the reviewer's pass |
| S0/WP2b-U7 | python-developer, a fresh reviewer of its own | 2 | `org/tools/merge_gate.py`, `org/tools/tests/wp2b/**` (a new test file) | R-11: the merge gate script, tests first (the test-engineer's U1 does not cover it; U7's builder writes its tests first as a separate failing commit); starts after U2; standalone, not registered in records.py |
| S0/WP2b-U6 | python-developer, a fresh reviewer of its own | 2 | `org/tools/recordslib/append.py`, `org/tools/tests/wp2b/**` (a new test file) | R-10: `append` under the merge gate's lock, tests first; starts after U2 has landed (the lock exists) |

Note for U6, from the ACE's acceptance of S0/WP2c: the refusal that S0/WP2c-U7's commit f2bbfec added for a file the scratch copy cannot read prints the raw `shutil.Error` list; U6 touches append.py, so it tidies that message (a short `cannot run check: <first path> unreadable` with the rest summarised), with a test; no new unit.
| S0/WP2b-U5 | python-developer, a fresh reviewer of its own | 1 | `org/tools/records.py`, the registration lines only (two imports, two subparsers); the file is shared with S0/WP2a, so U5 starts only after S0/WP2a is accepted | register `merge-lock` and `sample`; R-9 shown; starts after S0/WP2a is accepted and U2 and U3 have landed |

**U2's switch plan (the ACE's ruling of 2026-12-31, register entry 030729b).** Until the tool exists the merge lock is a
directory made by `mkdir` under the git common directory; the tool's lock is a file of the same name made by `os.link`, so
the two cannot coexist and every user must switch at once. The switch happens in ONE merge, when no merge is running and
no lock is held, and moves all three users together: the delivery PM's merge script, the gate PM's merge procedure and the
watchdog's. The watchdog runs from its own worktree under a launchd job on the chief engineer's machine: any step that
updates that worktree or its install is taken to the ACE, for the chief engineer, and is not done by an agent. U2 delivers
the tool and the test that the watchdog adopts the lock's name; it does not perform the switch. The first merges of the
tool itself use the convention (`mkdir`), as stated below.

U2 and U3 touch disjoint files and run in parallel after U1. A unit stays local until its merge, and the merge takes the
merge lock it builds only from the first of the lock's own merges onward; the first merges use the convention.

## Contracts and boundaries

Provided: none (the commands' arguments and output are the tool's, not an interface contract between subsystems).
Consumed: none; the inputs are S0's own records (`org/schemas/register.schema.yaml`, `worklog.schema.yaml`,
`ops/limits.yaml`). Boundaries B1 to B13: none touched. Capability owner: the records tool is S0's
(`docs/design/capability-map.yaml`; checked by `records.py check` once WP2a lands).

## Agent's defaults

- Lock file name `glassbox-merge.lock`; atomic create by `os.link`; time to live 10 minutes; exit statuses 0, 2, 3, 4.
- Stale means past the time to live or a dead process on this host (a single-host limit); reclaim is automatic and loud, not a refusal.
- `--wait` defaults to 0: refuse at once, so a PM chooses whether to wait.
- Sample size per class `ceil(rate x n)`; sort key (ts, canonical JSON); seed string `seed|stream|day`.
- The auditors' window is one UTC day; the chief engineer's is 7 days.
- A rule change is recognised by the paths named in the entry's evidence or note (R-8), because the register has no field for it. This relies on the
  ACE writing evidence honestly; the register auditors' own brief already asks them to flag a rule change that
  goes beyond its entry, which backstops it.
- Tests live in `org/tools/tests/wp2b/`, apart from WP2a's, so no test file is shared; if WP2a's tests use a shared
  `conftest.py`, WP2b adds none.
- PyYAML is the only third-party import.

## Open decisions

None. The rate of the chief engineer's sample is settled by the ACE: 0.2, as `audit.ace_call_sample_rate`; `time_boxes.merge_lock_ttl_minutes` (10) is the other approved limits key.

Not determined from the records and left as defaults above: how the register marks a trust-touching entry (it does not;
R-8's rule uses reviewers and the package's scope type and boundaries, which would miss a trust-touching `call` or
`contract-decided` entry with no package and no trust reviewer, so the ACE should name a trust reviewer or the package in each such entry, or ask S0 to add an optional marker to
`register.schema.yaml`); and how WP2a lays out records.py (assumed above; the scope was not present).
