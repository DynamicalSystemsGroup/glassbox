---
id: S0/WP21
title: the future-dated `ts` rule, on every file kind that carries a time, with a skew the ACE tunes
type: T8
subsystem: S0
status: draft
approval: the ACE, for S0's own work (org/PROTOCOL.md §4; T8 is not a PM self-approval type); in the register
acceptance: the ACE, in ops/records/S0/WP21.yaml and the register
depends_on: [S0/WP20]
goals:
  - {id: S0/WP21-G1, text: "a record dated later than the host clock is refused by `records.py check`, and so by `append` and the merge gate, on every file kind that carries a time, the YAML files as well as the JSON-lines logs, so a time written by estimate cannot be committed (the ACE's call of 2027-01-01, after its message ran about 40 minutes ahead of the clock)"}
  - {id: S0/WP21-G2, text: "the allowed skew is a limit the ACE tunes (`alarms.records_future_skew_minutes`, starting at 5 minutes for the logs too), with its history, not a number in the rule"}
non_goals:
  - "revising S0/WP20's scope or its units: this package is its own, merges after WP20's U4, and touches none of WP20's files but the two shared limits files, in hunks of its own"
  - "catching a host clock that runs ahead or behind the world: the rule compares a record with the host's clock, and says so (Risks)"
  - "a second rule: the existing `ts-in-future` (S0/WP2c R8) is extended, and keeps its name, its id and its mission-merge cutoff for the logs"
  - "judging any YAML entry written before the rule's start `ts` (no existing entry is re-dated, refused or edited; OD-32 and OD-33 are not edited here)"
  - "tightening the skew below 5: OD-33's looseness is the ACE's default; it is tightened by one edit of the key only if something slips through"
  - "any change to `org/tools/records.py`'s command list, `check`'s or `append`'s flags (`--now` exists), `org/lifecycle.yaml`, or a role file"
  - "the chief engineer's acts: merging to `main`, release tags, repository settings"
deliverables:
  - {id: S0/WP21-D1, path: "org/tools/recordslib/rules/clock.py (the existing `ts-in-future` rule, extended) and org/tools/recordslib/append.py (the skew passed to the same refusal)", serves: [S0/WP21-G1, S0/WP21-G2]}
  - {id: S0/WP21-D2, path: "org/tools/tests/clock/ (the existing tests, edited for the key), org/tools/tests/wp21/ (new), and the planted cases under org/tools/tests/corpus/clock/", serves: [S0/WP21-G1, S0/WP21-G2]}
  - {id: S0/WP21-D3, path: "ops/limits.yaml (the ACE's hunk: the key and its history entry) and org/schemas/limits.schema.yaml (the key under `alarms`)", serves: [S0/WP21-G2]}
  - {id: S0/WP21-D4, path: "org/PROTOCOL.md (§14: one sentence naming the key)", serves: [S0/WP21-G2]}
  - {id: S0/WP21-D5, path: "org/schemas/decisions.schema.yaml (`asked_at` and `said_at` typed as `_defs#utc`, only if every existing value parses; R3)", serves: [S0/WP21-G1]}
requirements:
  - id: S0/WP21-R1
    text: >-
      `records.py check` refuses a record `ts` later than the host clock by more than a skew, on every file kind it reads
      that carries a time: the JSON-lines logs (worklog, register, alarms, channel, learnings, human tasks, answers) and
      the YAML files, by a table in the rule of file kind and time field: the limits `history` `ts`, the inbox items' `ts`
      and `closed_at`, the delivery records' `reviewed_at` and `decided_at`, the post board's `asked_at`, and
      `ops/decisions.yaml`'s `asked_at` and `said_at`. The table is needed because `ops/decisions.yaml` types
      its times as plain strings, not as `_defs#utc`, so a rule that judged only the fields the schemas type as `utc`
      would miss the file of the ACE's own mistake. The rule is the existing `ts-in-future`
      (`org/tools/recordslib/rules/clock.py`, S0/WP2c R8), extended, not a second rule: it read the JSON-lines logs only,
      with a skew fixed at 2 minutes. The skew is the key `alarms.records_future_skew_minutes` of `ops/limits.yaml`, an
      integer of 0 or more (schema), 5 as the ACE's starting value for the logs too (replacing the fixed 2), and the same 5
      as the rule's default when the file or the key cannot be read (with a note). The clock is an argument: the rule reads
      `ctx.now` (`check --now`, as `append --now`), never the host clock itself, so a test sets it and the rule is
      read-only on it; a time is parsed to UTC, and one with no zone or no seconds is read as UTC, as the schema's lenient
      reading does (not compared as text). A time more than the skew ahead is a finding; one exactly at the limit is not.
      The rule judges the JSON-lines logs from the mission-merge cutoff as today, and a YAML entry only if its time is at
      or after the rule's start `ts`. **The start `ts` lives in data**, as S0/WP20 R5's does: the `ts`, parsed to UTC, of
      the first `history` entry of `ops/limits.yaml` whose `change` names `records_future_skew_minutes`; it gates the YAML
      entries only, and the logs keep the existing cutoff, so no existing YAML entry is judged. `append` refuses the same
      line, because the tool checks after the new line as S0/WP20's caps are checked (`future_ts_message` takes the skew).
      The rule is silent, and says why on a note, and not with a finding, when the clock cannot be read (`ctx.now` is
      absent or not a UTC time, as a direct call of the library can leave it; the command's own `--now` that is not a time
      is refused with exit 2 as today), when there is no `ops/limits.yaml` (the default skew then applies to the logs) and,
      for the YAML entries, when there is no history entry naming the key
    traces_to: [R-29, MG9]
    verified_by: >-
      tests with planted records and an injected `now`, each red before the change: a worklog line 10 minutes ahead at
      skew 5 is refused; one 3 minutes ahead at skew 5 is accepted (it was refused at the old fixed 2); one exactly 5
      minutes ahead is accepted and 5 minutes and 1 second is refused; the same at skew 0 and at skew 20 (the key is read);
      each of the worklog, the register, the alarms log, a limits `history` entry after the start `ts`, an inbox item, a
      delivery record, and a decisions entry (`asked_at` and `said_at`) with a planted future time is refused, and the same
      file with old times is clean; a YAML entry before the rule's start `ts` and far ahead of the clock is never judged
      (an old entry is never refused), including one whose start `ts` has no seconds; a time with no zone, and one with no
      seconds, 10 minutes ahead is refused and 3 minutes ahead accepted; `append` of a line 10 minutes ahead (by `--now` on
      the tool and a clock on the tree) is refused with exit status 1 and the log file is byte-equal afterwards, and a line
      3 minutes ahead is appended; a tree with no `ops/limits.yaml`, one whose key is missing and one with a skew of the
      wrong type use the default and note it (`core/test_check.py::test_empty_tree_is_clean` stays green); a `now` that is
      not a time makes the rule silent with the note and no finding, and the rule never calls the host clock (a test patches
      `datetime` in the module to raise); a test reads the rule's table against the time fields of the YAML schemas under
      `org/schemas/` (every field they type as `_defs#utc`, and `asked_at` and `said_at` of decisions) and requires each to
      be in the table or in a named list of exempt fields with a reason, so a field added later cannot be missed silently;
      the real `ops/limits.yaml` has the key at 5 and exactly one history entry naming it, with a `call` (a test, so a
      misspelt entry cannot silently disable the YAML half); the schema refuses a skew of -1, 1.5 and "five"; a corpus case
      under `org/tools/tests/corpus/clock/` catches the rule alone; `UV_PYTHON_PREFERENCE=only-managed uv run
      org/tools/records.py check` exits 0 on the real repository
    validated_by: >-
      the ACE's own mistake is replayed as planted cases: the ACE wrote OD-32 and OD-33 about 40 minutes ahead; the
      existing `ts-in-future` read only the JSON-lines logs, so it missed by file kind (the wrong times were in
      `ops/decisions.yaml`, the `asked_at` of OD-32 and OD-33, and in the `ops/limits.yaml` history `ts`), while the
      register line was written by `append` with a true clock. The replay, planted in a decisions entry, a limits history
      entry, one more YAML kind (an inbox item) and a log line (a register line), with `now` set 40 minutes before each
      time, is refused by `check` and by `append` wherever `append` writes the file, and the same entries with the
      corrected time are clean
  - id: S0/WP21-R2
    text: >-
      The ACE logs one call at approval naming, in `evidence`, the four shared files this package changes:
      `ops/limits.yaml`, `org/schemas/limits.schema.yaml`, `org/schemas/decisions.schema.yaml` (R3) and `org/PROTOCOL.md`; the new key and its `history` entry
      (`change` naming `records_future_skew_minutes`, `call` the register `ts` of the ACE's call) arrive in the ACE's hunk of
      the unit, and set the rule's start `ts` (R1). §14 gains one sentence naming the key, what it bounds and that a
      retune is a limits edit with a history entry. The hunks merge after S0/WP20's U4 (and, of WP20's later units, after
      U5's, which also edit the limits schema and data), each rebased by its author
    traces_to: [MG9]
    verified_by: >-
      the reviewer reads the register call and finds each of the four names in its line (`grep -c` of each, at least 1);
      `ops/limits.yaml`'s `history` has the one entry with its `call`; `UV_PYTHON_PREFERENCE=only-managed uv run
      org/tools/records.py check` exits 0 on `dev` after the unit; the limits schema validates the real file
    validated_by: "the limits' history shows the change and its reason, so the retune of the skew is never unlogged (PROTOCOL §14)"
  - id: S0/WP21-R3
    text: >-
      Under the ACE's call of 2027-01-01 naming `org/schemas/decisions.schema.yaml`, U1 first SCANS every existing
      `asked_at` and `said_at` value in `ops/decisions.yaml` (every entry of every kind), each read as a `_defs#utc`
      timestamp would be. Only if every value already parses, U1 types both fields as `_defs#utc` in the schema
      (today they are `{type: string}`), so the schema and the rule agree on what a decisions time is; R1's table and its
      completeness test stay either way, as the safeguard. If any existing value does not parse, the schema is left as it
      is, the offenders (entry id, field, value) are listed in the unit's delivery record, and no old decision is
      rewritten: `ops/decisions.yaml` is verbatim record and is not edited by this package
    traces_to: [R-29, MG9]
    verified_by: >-
      the scan's output (its command, the count of values read and the offenders, if any) is in the unit's report; a test
      that the schema types both fields as `_defs#utc` when the real file parses (or, on the other branch, that the
      offenders list exists in the delivery record and the schema still types them as strings); a planted decisions entry
      with an unparsable time is refused by the schema when it is typed and is never a crash of the rule;
      `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0 on the real repository after the schema
      change
    validated_by: "a malformed time in a decision is caught at its writing by the schema, not only by the clock rule, without touching an old verbatim entry"
blast_zone:
  - "org/tools/recordslib/rules/clock.py"
  - "org/tools/recordslib/append.py"   # the one call that passes the skew to the same refusal
  - "org/tools/tests/clock/**"   # the existing tests that pin the fixed 2 minutes, edited for the key
  - "org/tools/tests/wp21/**"   # new
  - "org/tools/tests/corpus/clock/**"   # the planted cases
  - "org/schemas/limits.schema.yaml"   # the `alarms` key only
  - "org/schemas/decisions.schema.yaml"   # `asked_at` and `said_at`, only if the scan passes (R3)
  - "ops/limits.yaml"   # the ACE's hunk only (R2)
  - "org/PROTOCOL.md"   # §14 only, one sentence
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "the records tool's check rules", owner: S0}
    - {capability: "limits and their schema", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "ops/limits.yaml (the ACE writes it; `org/records.yaml`): one block with its `history` entry and `call`: `alarms.records_future_skew_minutes: 5   # a record time more than this many minutes ahead of the host clock is refused by check and append (R1)`, carried on the unit branch as the ACE gives it so that schema and data land in one merge. Its history entry's `ts` is the rule's start `ts`"
    - "org/schemas/limits.schema.yaml (S0's, a shared file under `org/schemas/**`): `records_future_skew_minutes: {type: integer, minimum: 0}` under `alarms`, beside `alarm_open_hours`. S0/WP20's U2, U4 and U5 also add sections to this file and to `ops/limits.yaml`, so this hunk merges after WP20's U4, and after U5's if U5 is not yet merged, rebased by its author on the one before"
    - "org/schemas/decisions.schema.yaml (S0's, a shared file under `org/schemas/**`): under the ACE's call of 2027-01-01 naming this file (R3), `asked_at` and `said_at` become `{$ref: \"_defs.schema.yaml#/$defs/utc\"}` if and only if the unit's scan finds every existing value parses; otherwise unchanged and the offenders are listed in the delivery record. `ops/decisions.yaml` itself is not edited"
    - "org/PROTOCOL.md (a shared file, the ACE's): §14 one sentence naming the key; rule text lands at the phase boundary or under the ACE's logged call (OD-20, IN-ACE-9), which this request asks for, naming the file. S0/WP20 edits §7, §12 and §14 too, in other sentences"
    - "org/tools/ (`recordslib/rules/clock.py`, `append.py`) is S0's tool, edited through the unit; `org/tools/records.py` is not edited (no command is added)"
team:
  - {role: build-engineer, units: 1, points: 2}
  - {role: reviewer, units: 1, points: 1}
---

## Purpose

The ACE wrote OD-32 and OD-33 about 40 minutes ahead of the clock. The existing `ts-in-future` rule (S0/WP2c R8) reads
only the JSON-lines logs, so it missed by file kind: the wrong times were in `ops/decisions.yaml` (the `asked_at` of
OD-32 and OD-33) and in the `ops/limits.yaml` history `ts`, neither of which it reads. The register line of the same
message was written by `append` with a true clock, so nothing in the chain saw the mismatch. This package makes the
rule read every file kind that carries a time, and moves its skew from a fixed 2 minutes in `rules/clock.py` to a key
of `ops/limits.yaml` the ACE tunes. The key starts at 5 minutes for the logs too (OD-33 is loose by default); it is
tightened by one edit only if something slips through.

It is its own package rather than a unit of S0/WP20 because WP20 is at the cap of 21 points without it (`org/SCOPES.md`
§2 rule 4); it shares with WP20 only the limits schema and data, in hunks of its own, and is built after WP20's U4.

## Definition of good

A record whose time is more than the skew ahead of the host clock is refused by `check`, by `append` and by the merge
gate, in a log, in the limits history, in the decisions, in an inbox item, in a delivery record and on the post board; the
ACE's mistake replayed as planted cases is refused in each place and the corrected entries are clean; the skew is one
key with a history; no existing entry is newly refused.

## Definition of good enough

S0/WP21-R1 to R3 met, shown by: each new test red before its change and green after, both pasted by the unit's report;
the replay of the 40-minute mistake (R1's validation) refused by `check` and by `append`; a fresh reviewer who reran the
unit's checks and the planted cases; the code-reviewer (T8's specialist) reruns R1's replay at acceptance; the checks by
exit status below green on `dev` after the unit's merge. Not claimed: that 5 minutes is the right skew (the ACE tunes
it), or that a host clock that is itself wrong is caught.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above.

## Trace

| Requirement | Parent | Goal | Verification | Validation |
|---|---|---|---|---|
| R1 (a future time is refused, on every file kind) | R-29 (the worklog is complete and its times are the record's: a time ahead of the clock is a wrong record); the ACE's call of 2027-01-01 | MG9 | planted-record tests per file kind, table-against-schemas test, `append` test, corpus case | the ACE's own 40-minute mistake, replayed, is refused |
| R3 (decisions' times typed, after a scan) | R-29; the ACE's call of 2027-01-01 naming `org/schemas/decisions.schema.yaml` | MG9 | the scan's output, schema test, `records.py check` | a malformed decision time is caught at writing, no old entry rewritten |
| R2 (the one logged call and the key's history) | `org/PROTOCOL.md` §14 | MG9 | the reviewer's reading of the call; `records.py check` | the retune is in the record |

## Team (the T8 template)

- **build-engineer**, 1 unit, 2 points. Python tooling through uv only; tests first, each failing before its change and
  passing after, both outputs pasted (`.claude/agents/build-engineer.md`); the red tests are a separate commit. No
  addition to the template.
- **reviewer**, 1 unit, 1 point: a fresh reviewer who reruns the unit's checks. Specialist at approval and acceptance:
  the code-reviewer (`org/work-package-types.yaml`, T8). No trust-reviewer: no boundary B1 to B13 is touched; no systems
  architect: no contract is provided or consumed.

Units total 2 build points and 1 of review, 3 in all, the estimate (the plan's scale is 1, 2, 3, 5, 8, 13, 21).

### Indicative units *(default; the PM cuts them, each at most 8 points and about 2 hours; titles for the gate are `S0/WP21-U<k>: <summary>`)*

| Unit | Points | Touches | Delivers | Waits for |
|---|---|---|---|---|
| S0/WP21-U1 | 2 | `org/tools/recordslib/rules/clock.py`, `org/tools/recordslib/append.py` (the skew argument only), `org/tools/tests/clock/**`, `org/tools/tests/wp21/**` (new), `org/tools/tests/corpus/clock/**`, `org/schemas/limits.schema.yaml` (the `alarms` key), `org/schemas/decisions.schema.yaml` (R3, after the scan), `ops/limits.yaml` (the ACE's hunk), `org/PROTOCOL.md` §14 (one sentence) | R1 to R3: the scan of R3 first, then red tests first as their own commit (the skew read from the key, the injected `now`, each file kind, the YAML entries judged from the start `ts`, the table against the schemas, the notes, `append`'s refusal, the corpus case, the replay of the 40-minute mistake), then the rule | S0/WP20's U4 merged (both touch the limits schema and data and the rules directory; this unit's schema and limits hunks merge after WP20's U4, and after U5's if U5 is not yet merged) |

If the unit goes past about 2 hours (the table of time fields per file kind is the part that can grow), the PM keeps R1's
logs-and-limits-and-decisions half in the unit and returns the remaining kinds to the ACE as a follow-up, rather than
weaken a test.

## Contracts and boundaries

Provided: none. Consumed: none; the inputs are S0's own data (`ops/limits.yaml`, the records' files). Boundaries B1 to B13:
none touched. Capabilities: the records tool's check rules and the limits are S0's (`docs/design/capability-map.yaml`).

## Risks

- **A host clock wrong the other way.** A clock that runs behind makes every honest line look ahead, and the rule refuses
  them all until the clock is put right or the skew is raised; a clock that runs ahead stamps lines the rule cannot see as
  wrong, and R1 does not claim to catch that (it compares with the host, not with the world). The refusal names the
  clock it used and the skew, so the cause is read from the finding; the remedy is the ACE's key, with a history entry,
  never a `--now` on the gate.
- **A union merge of old lines.** The logs are union-merged: a line written by one PM on a branch whose clock was right
  is judged on the second PM's merge against that later clock, so it is never ahead; a line from a machine with a fast
  clock, merged later, is no longer ahead by then and passes. An old YAML entry is never judged (before the rule's start
  `ts`), and the existing JSON-lines lines were all written under the fixed 2 minutes, which is tighter than 5, so none is
  newly refused. The cost: the rule is looser than before for the logs, by 3 minutes (2 to 5); a 3-minute slip that was
  refused is now accepted, by the ACE's choice of the default.
- **The rule's start `ts` is read from data**, as S0/WP20 R5's is; a misspelt history entry silently turns the YAML half off,
  which the real-file test in R1 prevents.
- **Order with S0/WP20.** Both packages edit `ops/limits.yaml` and `org/schemas/limits.schema.yaml`, each unit adding a
  `history` entry at the same end of the list; a merge out of order conflicts and is resolved by the later author by
  rebase, never on `dev`. WP20's gate tiers make any change to the limits files a full-tier merge, so this unit's merge
  runs every check.
- **A schema change that turns an old decision red.** Typing `asked_at` and `said_at` as `_defs#utc` would make any old value
  that does not parse (a date with no time, a phrase, a quoted form the pattern refuses) a schema finding on the real file,
  and `check` red on `dev`. That is why R3 scans first and types the fields only if every value parses; no old decision
  is rewritten to make it pass, and the offenders are listed instead.
- **Entries OD-32 and OD-33 are left as they are**; they are before the start `ts`, and by the unit's merge they are in
  the past of the clock.

## Checks by exit status (each run from the repository root of a clean clone; each must exit 0)

- `UV_PYTHON_PREFERENCE=only-managed uv run ruff check .`
- `UV_PYTHON_PREFERENCE=only-managed uv run ruff format --check org/tools`
- `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q`
- `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`

## Agent's defaults

- **The rule's name and id** stay `ts-in-future`; its description in `RULES` changes from "2 minutes" to "the skew of
  `alarms.records_future_skew_minutes`".
- **The YAML time fields** are those of R1's table; a field is added to it by an edit of the table and a test, not by
  reading schema types at run time, because `ops/decisions.yaml`'s are plain strings until R3 types them.
- **The finding's text** names the file, the entry's id (or its position), the field, the time, the clock used and the skew.
- **Hand steps** are logged in the worklog with `note: manual`. Constraints that bind the unit: Python only through uv; the
  repository is public (no secret, private path or personal name); no AI attribution in commits or documents; never a push
  to `main`; `dev` never rewritten; product documents name no model vendor.

## Open decisions

None. The ACE has ruled: its own package, estimate 3, after S0/WP20's U4; the skew starts at 5 minutes for the logs too;
the start `ts` is the first limits history entry naming the key and gates the YAML entries only.
