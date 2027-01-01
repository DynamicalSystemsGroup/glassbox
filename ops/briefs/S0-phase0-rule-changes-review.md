# Review of four phase-0 rule changes (#6, #7, #9, #10)

- Changes: #6 `4eececd` (register line 33, cited by 84), #7 `47a1187` (lines 36, 37), #9 `8296f4f` (line 51), #10 `f2fc8fd` (line 56). Row numbers are from `ops/briefs/phase-0-rule-changes.md` on `origin/dev`.
- Date of review: 2026-12-31. `origin/dev` tip reviewed: `2544921`.
- **This review comes AFTER the merge.** All four commits are ancestors of `origin/dev` (checked with `git merge-base --is-ancestor`). None is a merge commit; each has one parent.
- Reviewer role: fresh reviewer, read-only, did not make the changes.

## Verdicts

| # | Verdict |
|---|---|
| 6 | PASS with two notes (N6a: the commit carried more than the register line names; N6b: the commit was red) |
| 7 | PASS with one note (N7: the gate wording at the commit was later rewritten, on purpose) |
| 9 | PASS with one note (N9: the commit message cites the wrong register line) |
| 10 | PASS with one note (N10: the commit carried the schema-less keys, and the schema followed) |

There are no blocking push-backs. The notes are recorded for the chief engineer's list.

## #6: `4eececd`, S0/WP2c added to `gate:phase-0-accepted`

1. Register line 33 is the 2026-12-31T02:38Z ACE call naming `org/gates.yaml` and `4eececd`. Line 84 (IN-ACE-36) is the correction that says the review is cited by pass lines. It matches the list.
2. The diff of `org/gates.yaml` is one line: "S0/WP1a, WP1b, WP2a, WP2b and WP15" became "... WP2b, WP2c and WP15". No other gate changed.
3. **N6a: the commit is not only the gate edit.** `git show --stat` lists four files: `org/gates.yaml`, `ops/work-packages/S0/plan.yaml` (a new S0/WP2c entry, 12 lines), `ops/work-packages/S0/WP2a-scope-of-work.md` (U10 row and its point total removed), `ops/logs/worklog.jsonl` (two lines). These are the move of U10 out of WP2a, as the commit subject says. Register line 33 names only `org/gates.yaml` in its evidence and calls it a one-line edit. The brief's "one-line records edit" describes the gate file only.
4. **N6b: the commit is red under the repo's own check.** At `4eececd`, `records.py check` gives: `checked: 1 finding(s)` and `schema ops/logs/worklog.jsonl:82: /unit: None is not valid`. The worklog line the commit added (82) has `"unit": null`. The worklog schema at that commit allows a unit id or `""`, not null. The finding is in the worklog, not in `org/gates.yaml`. The tip is green, so it was corrected later. I did not trace which commit did it.
5. Schema: `org/gates.yaml` is accepted by `gates.schema.yaml` at the commit. Nothing in the check names it. The `phase-0-accepted` gate parses with 7 string conditions in `all_of`.
6. Tip: `org/gates.yaml:146` still lists "S0/WP1a, WP1b, WP2a, WP2b, WP2c and WP15". The WP2c scope (`ops/work-packages/S0/WP2c-scope-of-work.md:8`) says its acceptance is "a condition of gate:phase-0-accepted". The gate wording matches the scope.

## #7: `47a1187`, the live kill test moved to `gate:phase-0-accepted`

1. Register lines 36 (02:57Z) and 37 (02:58Z, corrects 36) both name `47a1187`, `org/gates.yaml` and the WP1a scope. Line 36's phrase "accepted on the fixture" reads wrongly, and line 37 corrects it. Confirmed.
2. The commit has two files: `org/gates.yaml` (one line) and `ops/work-packages/S0/WP1a-scope-of-work.md` (R10 text and its `validated_by`). The register evidence names both. Nothing else changed. No other gate changed: the gates diff is one line.
3. The commit's wording was "the watchdog's kill test passed on the fixture (S0/WP1a, accepted) and once live at the real thresholds, its wall-clock time recorded (...)". Register line 37 says the words "(S0/WP1a, accepted)" name a condition, not a fact. That is true to the scope: WP1a R10 (`WP1a-scope-of-work.md:118-133`) says the live run is a condition of the gate and not of the package's acceptance.
4. **N7: the wording changed after the commit.** Commit `7539386` ("the kill-test line had a colon that turned it into a mapping") replaced a later colon form. The tip, at `org/gates.yaml:148`, reads "the watchdog's kill test, which needs S0/WP1a accepted with its kill test judged on the fixture, and the test run once live at the real thresholds, its wall-clock time recorded". That is clearer than the commit's text and keeps its meaning. The `47a1187` text itself parses (no colon; `all_of` has 7 strings) and the check at the commit is green.
5. Tip: the live-run condition is still in `phase-0-accepted` and matches R10.

## #9: `8296f4f`, the `ops/probes/<id>.md` row

1. Register line 51 (04:44:27Z) is the ACE call: the row `{path: ops/probes/<id>.md, kind: md, writers: [S0-delivery], via: edit}`. It matches the list.
2. The diff is one line added to `org/records.yaml`: `{path: "ops/probes/<id>.md", kind: md, writers: [S0-delivery], via: edit, note: "S0/WP1b probe records and their README"}`. Nothing else changed. Differences from the register text: the path is quoted (as the neighbouring `ops/scouts/<beat>.md` row is) and a `note` was added. The WP1b scope's request (`WP1b-scope-of-work.md:142`) ends with "note: ...", so the note was expected. Fields match the other `kind: md` rows (`writers`, `via: edit`, `note`).
3. **N9: the commit message cites "register line 45".** At the commit the register had 41 lines. On `origin/dev` today, line 45 is an unrelated WP2c entry. The entry for this call is line 51 and was written after the commit (commit 04:47Z Dec 31 UTC; register entry 04:44Z, on another branch, recorded later on dev). The message is misleading; the register line itself is right.
4. Catalogue behaviour, tested at the tip in a scratch worktree: with `ops/probes/P9.md` added, `records.py check` reports no finding for it. With a file of the same name in a directory the catalogue does not list added, it reports `record-unknown ops/zzz/P9.md: no record in org/records.yaml has this path` and exits 1. The row accepts the path and the catalogue refuses a path outside it.
5. Tip: the row is at `org/records.yaml:46`, unchanged.

## #10: `f2fc8fd`, two limits keys

1. Register line 56 (09:22:09Z) names `ops/limits.yaml`, `ops/state.md` and the WP2b scope. Matches the list. In the commit's own history the entry was line 55 of the register (the file gained one line); on `origin/dev` it is 56 because of a merge order. Not a defect.
2. `git show --stat` lists three files: `ops/limits.yaml` (10 lines), `ops/state.md` (5 lines), `ops/logs/register.jsonl` (1 line). The register line says the same three things: the two keys, a comment on `extra_usage_windows` (WP1b request 3), a history entry, and the state lines (spend alarm live, watercooler off). The list's "(WP2b's scope)" row does not mention the comment or the state lines, but the register line does.
3. Values at the commit: `audit.ace_call_sample_rate: 0.2` and `time_boxes.merge_lock_ttl_minutes: 10`. A history entry was added with `no value changed` for existing keys.
4. **Schema at that time.** `limits.schema.yaml` at `f2fc8fd` had `audit` with `required: [register_sample_rate, merged_unit_sample_rate]` and no `additionalProperties: false` on it, and `time_boxes` as `additionalProperties: {type: number, minimum: 0}`. So both keys were accepted by the schema at that commit, without naming them. `records.py check` at the commit: exit 0, 0 findings. The commit was not red. The keys were put into the schema later (`44ec510`, for #12) with bounds: rate 0 to 1, ttl greater than 0.
5. Tip: `ops/limits.yaml:25` holds `ace_call_sample_rate: 0.2`. `ops/limits.yaml:56` holds `merge_lock_ttl_minutes: 20` (10 to 20 by #11, register 58, on purpose; a history entry at `ops/limits.yaml:161` records it). The 0.2 value is unchanged.
6. N10: a history entry in a limits file records a call by a register timestamp, and the entry is the ACE's. The commit message ("Add the approved WP2b limits keys...") does not name IN-ACE-9. The register line does not claim IN-ACE-9 either. It is a limits change, not a rule change, and the list carries it by choice.

## Checks and exit codes

`records.py check` is `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`. It ran in an archive of each commit (`git archive <sha>`) in a scratch directory, and at the `origin/dev` tip in a detached worktree I created and removed.

| Where | Exit | Output |
|---|---|---|
| `4eececd` archive | 1 | 1 finding: `ops/logs/worklog.jsonl:82 /unit: None is not valid` |
| `47a1187` archive | 0 | 0 findings |
| `8296f4f` archive | 0 | 0 findings; `warning: history-unavailable` |
| `f2fc8fd` archive | 0 | 0 findings; `warning: history-unavailable` |
| `origin/dev` tip (`2544921`), worktree | 0 | `checked: 0 finding(s), 82 superseded` |
| tip plus `ops/probes/P9.md` | (no finding for it) | accepted |
| tip plus a file of the same name in a directory the catalogue does not list | 1 | the finding `record-unknown` for that file |

The two probe-path runs were on a scratch worktree, not the repository. The archive runs skip the history rules (`rule-change-unlogged` and the related rule-change checks), because an archive has no `.git`; the tool said so in the two warnings above and I did not run them at the commits.

## Limits of this review

- I did not run the history rules (rule-change diff checks, `rule-change-unlogged`) at the four commits, as an archive has no git history. The tip run in a real worktree did run them and passed.
- I checked `gates.yaml` structure by parsing (7 strings in `all_of`) and by `records.py check`. I did not run the `gates.schema.yaml` validator directly on each commit apart from what `check` does.
- I did not trace which later commit corrected worklog line 82 (N6b).
- I did not check the WP2c, WP1a and WP1b scopes beyond the lines cited, and I did not judge whether the ACE should have made these calls.
- I did not check the worklog or the register for a review of these changes made after the list was compiled.
