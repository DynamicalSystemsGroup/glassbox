# Acceptance review of S0/WP15 (T8: CI on both architectures, the pins, the pin checker)

Reviewed on a fresh clone of origin `dev` at f01fc0c. Local commands ran as `UV_PYTHON_PREFERENCE=only-managed uv run ...`.
Nothing was written to the repository; the three trial branches were deleted (`git ls-remote --heads origin 'ci-trial/*'` returns nothing).

## Recommendation

Accept with stated limits, after one wording fix: the delivery record and the worklog must state the twine-upload miss (and the true U2 counts)
before the ACE signs. Nothing in D1 to D5 or R1 to R9 is unmet on evidence I reran. The record's own `validation` item is marked `unmet`
with ten open points; I judge points 3 and 4 and part of 5 below. See "Items to fix".

## Trial runs (rerun by me, on f01fc0c plus one commit each)

| Trial | Branch | Run id | headSha | Result |
|---|---|---|---|---|
| clean | ci-trial/wp15-accept-clean | 53038796984 | cbd408b | success, both legs. `uname -m` prints `x86_64` (amd64) and `aarch64` (arm64). Lock, ruff, pin check, pin tests (143 passed, 0.57 s and 0.68 s), records check ("checked: 0 finding(s), 71 superseded"), records suite 1322 passed on both legs (4:08 amd64, 4:40 arm64), host-job tests 70 passed on both, link check 59 total, 0 errors |
| planted record | ci-trial/wp15-accept-record | 53038800697 | d0e622d | failure, both legs red at `Records check`; later steps skipped. Log: "checked: 9 finding(s)" and `schema ops/logs/register.jsonl:86: /decision: 'agreed' is not one of [...]`, exit 1 |
| planted dead link | ci-trial/wp15-accept-link | 53038804613 | 98bbb31 | failure, both legs red at `Link check`. Log: README.md, the planted link to a missing file under docs (at 70:21), "File not found", exit 2 |

All three were push events; `gh run view --json jobs,headSha,conclusion` read for each. Each branch deleted and confirmed gone.
A dead anchor and a prose file name were not rerun by me (the scope lets these be shown by the local checks or share a run); the unit's anchor
trial 52989528004 is recorded in the record, which I read but did not rerun.

## Local checks (exit codes read)

| Command | Output | Exit |
|---|---|---|
| `uv lock --check` | Resolved 16 packages | 0 |
| `uv run ruff check org/tools` | All checks passed! | 0 |
| `uv run ruff format --check org/tools` | 83 files already formatted | 0 |
| `uv run build/ci/pin_check.py` | no output | 0 |
| `uv run pytest build/ci/tests -q` | 143 passed in 1.84s | 0 |
| `uv run org/tools/records.py check` | checked: 0 finding(s), 71 superseded | 0 |

`grep -n "continue-on-error\|if:" .github/workflows/ci.yml` finds nothing. Triggers, `fetch-depth: 0`, `permissions: contents: read`,
SHA-pinned `uses:` with version comments, and explicit runner labels are as the record says.

## Items

| Item | Status | Evidence | Limit |
|---|---|---|---|
| D1 ci.yml | met | read; both legs ran every step in run 53038796984; matrix has no `if:` and no `continue-on-error` | none |
| D2 build/pins.md | met | read; ten pins with file, what it fixes, bump, phase; Python range cell now reads `>=3.12`, matching the files (the record's stale-cell limit is already fixed on dev) | the checker checks which pin files are listed, not their values |
| D3 pin files | met | lean-toolchain `leanprover/lean4:v4.37.0`, `.python-version` 3.12.12, `requires-python >=3.12`, `required-version ==0.9.18`, one root uv.lock; `uv lock --check` exit 0 and green on both legs | Lean Beam bundling v4.37.0 not verified (scope asked the build engineer to check it; the U1 worklog line says "not verified") |
| D4 build/ci | met | 143 passed locally, exit 0, and on both legs; checker exit 0 on the tree | shell evasions not caught; twine miss (below) |
| D5 .github/README.md | met | present, 27 lines, matches the workflow | none |
| R1 both legs, native | met | run 53038796984: both legs present, aarch64 and x86_64, success; no `continue-on-error`/`if:` | `pull_request` trigger not exercised by any trial (push only) |
| R2 records check | met | run 53038800697 red on both legs at `Records check` with the schema message; the clean run green | CI repeats the merge gate's check |
| R3 link check | met (two of three cases) | run 53038804613 red on both legs naming file and line (70:21); clean run: 59 links, 0 errors | prose file-name case not run as a trial; dead anchor rerun not done by me (unit run 52989528004 read in the record only) |
| R4 pins | met, shown by unit tests | `uv lock --check` green in CI; the checker's R4 rules are red-first in the 143 tests, which I reran | no CI run shows an R4 pin rule red (unit trial pins hit `Lock is current` first; pins2 hit an R5 rule) |
| R5 pinned and hermetic | met, with a known limit | ci.yml read; checker runs as a CI step on both legs; tests pass | see twine limit and shell evasions |
| R6 pins page | met | page read against D-2; checker's R6 rule passes | the reading against D-2 in `org/missions/1/mission.yaml` is mine here: the split is stated as D-2 states it |
| R7 host-job tests | met | clean run 70 passed on both legs; unit trial 52990170339 (planted failure) red at that step, read in the record | planted failing test not rerun by me |
| R8 records suite | met | clean run: "1322 passed" on both legs, equal; same command string as WP2a-R16 | the record cites 1172 (older); count grows, as the scope allowed |
| R9 separate steps | met | two steps, `org/tools/tests` and `org/tools/scheduled/tests`, never one pytest call; counts 1322 and 70 on both legs | none |
| blast radius | met | no file outside the zone changed by the units; the ACE's own calls (member `requires-python`, limits schema) are named in the record | the record is honest about these |
| team | met | build-engineer U1 to U4, 6 points realized against 8 approved; reviewers per unit | reviews taken from the worklog; U2's late fixes had no recorded re-review (below) |
| worklog | met, with corrections pending | planned, started, done lines for U1 to U4, `delivered` realized 6; `records.py check` exit 0 | U2 done line counts are wrong (below) |
| validation | judged below | see "Validation" | |

## Facts the record and worklog state wrongly or not at all

1. **Twine miss: not stated in the record.** `grep -in twine ops/records/S0/WP15.yaml` finds nothing. I confirmed the miss: in a scratch copy
   of the tree, a step `uv run twine upload dist/*` leaves `pin_check.py` at exit 0; the bare `twine upload dist/*` is caught (`R5/publish`, exit 1).
   The U2 done line says "twine upload rule tested", which reads as covered. The record's limit for D4 lists shell evasions only. Unit U2b (held)
   fixes this. Stated as a known limit with U2b pending, I judge it acceptable: the workflow has no publish step, and the check is the only guard.
2. **U2 done line counts.** The worklog says "57 planted defects" and "665 lines"; the file on dev is 680 lines. The record has 680 and 143 tests (correct)
   but never says the worklog's counts are wrong. The ACE's register-audit finding is 66 planted cases with 66 clean twins. The delivery PM's correction is not yet in the log.
3. **Review fixes without recorded re-review.** f1b1dc9 and 1b28e01 (tests 1bf53b1, e4c3f14) landed after the fresh review. The U2 done line says "fresh review pass, then three
   fixes landed" and nothing records a re-review. The record's `reviewers: [reviewer]` and its team item do not say so. I partly cover this: I reran the 143 tests, the checker on the tree and
   the CI run, all green, but that is acceptance evidence, not a unit re-review.
4. **eba1b07** carries the py312 change, U2 and U3 under one title ("requires-python 3.12 and limits schema, pin checker (U2), CI workflow (U3), worklog lines");
   `git show --stat eba1b07` shows only the two build/ci files, so the title and content disagree on dev. The record names the merge 6065828 and its parents but does not flag the bundled title.
5. Record `commits` list ends at the U3b merge 275f8e5; the record says `ci_run` is at 275f8e5, one commit before dev's head at its writing. My clean run is at the current dev head f01fc0c, which closes the record's open point 6 for the tip I tested.

## Validation

The scope's validated_by asks that a defect appears on one architecture only turns the run red and that tier 2 can be read from the run. Both legs are
separate jobs with `fail-fast: false`, so either leg's failure turns the run red. I saw both legs red together in both planted runs and both green in the clean run;
I did not see a single-leg-only failure. The record marks validation `unmet`; I agree it cannot be called fully shown: the open points that remain are the `pull_request` trigger,
the prose file-name case, an R4 rule red in CI, Lean Beam bundling v4.37.0, and the hash-vs-version limits. I consider each acceptable as a stated limit except that none of them blocks tier 2
being live as a check; tier 1's retirement is the ACE's call.

## Limits acceptable as stated

- pins page Python cell: fixed on dev (>=3.12); nothing left.
- R4 shown by unit tests only: acceptable; the checker's tests are red first and I reran them green. Ask that U2b or the next unit adds one CI-visible R4 trial.
- Prose file-name case not run: acceptable (WP2a's behaviour, the scope allows local checks).
- `pull_request` trigger not exercised: acceptable but should be seen on the first real pull request; note it in the record.
- Lean Beam bundling v4.37.0 unverified: acceptable for phase 0, to be checked by the first Lean job (M1).
- Shell evasions not caught, version-not-hash for lychee, uv, managed CPython and runner image: acceptable, stated in the README and pins page.
- Twine miss: acceptable only once stated.

## Items to fix before acceptance (wording, not code)

1. Add to `ops/records/S0/WP15.yaml` (D4 and R5 limits, and the validation text) that `uv run twine upload ...` is not caught by the publish rule, with U2b pending.
2. Correct, by an appended worklog line, the U2 done counts to 66 planted cases with 66 clean twins and 680 lines; and state in the record that f1b1dc9 and 1b28e01 had no recorded re-review.
3. Note in the record that eba1b07's title bundles three changes.

## Draft delivery record (ops/records/S0/WP15.yaml, summary form)

```
package: S0/WP15
reviewers: [reviewer, acceptance-reviewer]
ci_run: "53038796984 (clean, success both legs, cbd408b on dev f01fc0c)"; planted: 53038800697 (record), 53038804613 (link)
items: D1 met; D2 met; D3 met (limit: Lean Beam bundling unverified); D4 met (limits: shell evasions, twine via uv run, U2b pending);
       D5 met; R1 met (pull_request unexercised); R2 met; R3 met (prose case not run); R4 met (unit tests only);
       R5 met (limits as D4); R6 met; R7 met; R8 met (1322 passed, both legs); R9 met;
       blast-radius met; team met; worklog-closed met after corrections; validation met-with-limits, ACE's call
recommendation: accepted, with the limits stated and the three wording fixes above
```
