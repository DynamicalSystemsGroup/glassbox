# Phase-0 rule changes under IN-ACE-9 (list for the chief engineer's report)

Compiled by S0's gate PM at the ACE's direction (register line 84, IN-ACE-36), from the delivery PM's draft and
`ops/logs/register.jsonl` on `origin/dev` at `1fb0650`, plus the ACE's correcting calls on `ace/audit2-calls`
(`8fe36da`). IN-ACE-9 (register line 7, 2026-12-31T01:52Z): in phase 0, a change to `org/*.yaml` or `org/schemas/` may
land mid-phase when it sits inside an approved S0 scope, passes the schema and diff checks, and is listed here.

"Register" is the line number in `ops/logs/register.jsonl`. "Review" names the fresh review that passed the change,
cited by its worklog line (`ops/logs/worklog.jsonl`). Where none is recorded, the entry says so. Commits are as on
`dev`.

## Changes to `org/*.yaml` and `org/schemas/`

| # | Change | Files | Register | Commit | Review |
|---|---|---|---|---|---|
| 1 | Register schema: an optional `gate` field; a return at the approval gate needs no record (IN-ACE-10) | `org/schemas/register.schema.yaml` | 12, 14 | `ffeb1ee` (WP1a-U5) | fresh reviewer, pass (worklog 69) |
| 2 | Lettered work package ids in the unit, scope-id, delivery and record patterns (IN-ACE-1) | `org/schemas/_defs.schema.yaml`, `delivery.schema.yaml`, `register.schema.yaml` | 29, corrected by 83 | `9848499`, merged as `a04a87a` (WP1a-U1) | fresh reviewer, pass (worklog 60) |
| 3 | Inbox `watchdog_last_run` replaced by `gate_pm_stamp`; the watchdog's heartbeat wording | `org/schemas/inbox.schema.yaml`, `org/signals.yaml` | 30 | `d23b12e` (WP1a-U3) | two reviews, pass at `f62749d` (worklog 80) |
| 4 | `exempt_before`: the pre-merge cutoff at `d973863`'s time, as data | `org/records.yaml`, `org/schemas/records.schema.yaml` | 31 | `58aa412` (WP2a-U2) | two reviews, pass at `d23f086` (worklog 79) |
| 5 | A `decisions` list on each gate that records in the register | `org/gates.yaml`, `org/schemas/gates.schema.yaml` | 32 | `34e2e60` (WP2a-U4) | reviewer, pass at `34e2e60` (worklog 89) |
| 6 | S0/WP2c added to `gate:phase-0-accepted` (U10 split out of WP2a) | `org/gates.yaml` | 33 (review cited by 84) | `4eececd` | fresh reviewer, after the merge: pass, `ops/briefs/S0-phase0-rule-changes-review.md` |
| 7 | WP1a's live kill test moved to `gate:phase-0-accepted` (R10) | `org/gates.yaml` | 36, 37 | `47a1187` | fresh reviewer, after the merge: pass, `ops/briefs/S0-phase0-rule-changes-review.md` (the gate wording was later rewritten on purpose) |
| 8 | Id patterns on `goals[].id` and `deliverables[].id` (WP2c R7) | `org/schemas/work-package-scope.schema.yaml` | 39 | `c1a1af7` (WP2c-U3) | reviewer, pass at `c1a1af7`, tests first at `613bf81` (worklog 187) |
| 9 | Row for `ops/probes/<id>.md` (WP1b's shared-file request) | `org/records.yaml` | 51 | `8296f4f` | fresh reviewer, after the merge: pass, `ops/briefs/S0-phase0-rule-changes-review.md`; it reached dev after two merges that needed it (IN-ACE-27, 41) |
| 10 | Limits `audit.ace_call_sample_rate` 0.2 and `time_boxes.merge_lock_ttl_minutes` 10 (WP2b's scope) | `ops/limits.yaml` | 56 | `f2fc8fd` | fresh reviewer, after the merge: pass, `ops/briefs/S0-phase0-rule-changes-review.md` (ttl later 10 to 20 by #11) |
| 11 | Merge lock TTL 10 to 20; PROTOCOL §12, §7 step 4, line 26 and `pm.md` moved onto `merge_gate.py` | `ops/limits.yaml`, `org/PROTOCOL.md`, `.claude/agents/pm.md` | 58 | `6767846`, `5500d90`, `2ba1869` (switch merge `41b0d54`) | the text approved by the ACE; the gate itself reviewed in WP2b-U7 (worklog 243) |
| 12 | `requires-python >=3.12` (root and `org/tools`), `uv.lock` regenerated; the limits schema gains the two keys of #10 | `pyproject.toml`, `org/tools/pyproject.toml`, `uv.lock`, `org/schemas/limits.schema.yaml` | 61, 62 | `124a158`; landed in the gate run that merged `eba1b07` | fresh reviewer, after the merge: pass with push-backs, `ops/briefs/S0-py312-unit-review.md` (register 110) |
| 13 | Register auditors write `audit-exception` and the new `audit-held` (IN-ACE-34, option a) | `org/schemas/register.schema.yaml`, `org/tools/recordslib` | 63 | `cff72b9`, aligned by `d83a20e` | fresh reviewer, pass at `d83a20e` (IN-ACE-34 outcome) |
| 13a | WP1a R4 follow-up: one line at the top of every role file pointing at the rules (ACE call, register line 86) | `.claude/agents/*.md` (24 files), a rolefiles test under `org/tools/tests` | 86 | `c3ac0dc` | fresh reviewer, after the merge: pass, `ops/briefs/S0-s6-units-review.md` (register 108, IN-ACE-48) |
| 13b | WP1a R4 follow-up: the rules of PROTOCOL section 6 move into AGENTS.md (ACE call, register line 88) | `AGENTS.md`, `org/PROTOCOL.md`, a rules test under `org/tools/tests` | 88 | `47edfc0` | fresh reviewer, after the merge: pass with push-backs, `ops/briefs/S0-s6-units-review.md` (register 108); the stale references it found are corrected at `dacbcaa` |

## Rule behaviour in `org/tools` (from the delivery PM's draft)

These changes are in the records tools rather than in `org/*.yaml`, so IN-ACE-9 does not strictly need them. They are
listed because they change what `check`, `append` or a merge refuses.

| # | Change | Register | Commit | Review |
|---|---|---|---|---|
| 14 | New rule `correction-dated-before`, a backdated correction outside the worklog (WP2c R3) | 48 | `fd87844` (WP2c-U1) | reviewer, pass after a push-back (worklog 192) |
| 15 | New rule `ts-in-future`, with the same refusal in `append` (WP2c R8); the 36 estimated timestamps it exposed were corrected by `0589aff` | scope `2200ef8` | `d1abe35` (WP2c-U4) | reviewer, pass at `219ec04` (worklog 194) |
| 16 | `append` refuses a line `check` would flag (WP2c R12) | 45 | `50ce9b4` (WP2c-U7) | reviewer, pass (worklog 197) |
| 17 | `append` under the merge lock: the holder passes the token, other appends wait 30 s and then exit 2 (WP2b R10) | ACE calls `f9568cd`, `030729b` | `c9097a2`, `2173d6d` (WP2b-U6) | review push-back, then pass (worklog 242) |
| 18 | `merge_gate.py` runs the five checks by exit code and pushes only while holding the token (WP2b R11) | 55, 58 | `0307a98` (WP2b-U7) | review push-back, then pass (worklog 243) |
| 19 | The watchdog releases only its own lock, by token (WP2b R12) | 57 | `b8f8ffd` (WP2b-U8) | review push-back, then pass (worklog 241) |
| 20 | `records.py merge-lock` and `sample` registered (WP2b R9) | — | `152a00a` (WP2b-U5) | fresh reviewer, pass (worklog 245) |

## What the chief engineer should see

- Every change in the table now has a recorded fresh review. Seven of them (#6, #7, #9, #10, #12, #13a, #13b) were
  reviewed after the merge, not before: #6, #7, #9 and #10 in `ops/briefs/S0-phase0-rule-changes-review.md` (all pass),
  #12 in `ops/briefs/S0-py312-unit-review.md` (register 110) and #13a, #13b in `ops/briefs/S0-s6-units-review.md`
  (register 108); the push-backs on #12 and #13b were corrected or listed for later. #6, #7 and #10 were small
  edits made at the ACE's direction on approved scopes. #9's late landing caused two red merges (IN-ACE-27, IN-ACE-41).
- The limit breach in IN-ACE-39 (register line 85) is a reading of `ops/limits.yaml`, not a rule change. It is listed
  for the step-back, not here.
