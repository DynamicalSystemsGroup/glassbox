# Review: the py312 records unit (requires-python >=3.12)

- Unit: S0/records py312 (ACE call 124a158: requires-python >=3.12 and the limits schema keys in one records unit)
- Commits reviewed: ce75355 (requires-python >=3.12, uv.lock regenerated), 44ec510 (limits.schema.yaml keys)
- Merge commit: 4bc8fda "Merge origin/dev into S0-records-py312" (ancestor of origin/dev, checked). Tip of origin/dev at review: bc158aa.
- Date: 2026-12-31. Role: reviewer (fresh; did not build it). Read-only; scratch copy made with git archive of 4bc8fda.

## Verdict: PASS WITH PUSH-BACKS (the change itself is correct and gates are green; three stale-version claims and one missing test remain)

1. build/pins.md:20 (at 4bc8fda) says the Python range is `>=3.11`; the files say `>=3.12`. The unit moved the floor but missed the pins page. Already corrected at dev tip (origin/dev build/pins.md no longer says 3.11; WP15 record notes the fix). Closed at tip; open only at the merge commit.
2. org/tools/scheduled/watchdog.py:3 (`# requires-python = ">=3.11"`) and org/tools/scheduled/watchdog.py.lock:3 (`requires-python = ">=3.11"`) still say 3.11, at the merge commit AND at the current tip of origin/dev. Unit scope ("scheduled-job scripts") should have covered them. OPEN at tip. Effect: the script is run under its own PEP 723 environment, so it can still be resolved for 3.11 while the rest of the repo requires 3.12. Fix: set `>=3.12` in the header and regenerate the .lock (uv lock --script).
3. spikes/spike2/loop.py:2 (`>=3.11`) still says 3.11 at tip. Outside the records unit's zone (spikes have their own pins and locks, and build/pins.md says so); not a defect of this unit, but it is a remaining 3.11 claim; PM to decide whether spikes follow the floor.
4. No test pins the floor, and no failing test preceded the change: ce75355 touches only two pyproject.toml files and uv.lock, 44ec510 only the schema; no test commit exists for either. Mutation (below) shows only `uv lock --check` bites, and only when both pyprojects are changed. Mitigated at dev tip by build/ci/pin_check.py and its tests (test_pin_check.py mutates member requires-python >=3.12 to >=3.11 as a red fixture), but that came from WP15, not from this unit. For this unit the red-first item was not met.

## 1. Blast zone
Commit ce75355: org/tools/pyproject.toml (1 line), pyproject.toml (1 line), uv.lock (162 lines, 161 deletions, the 3.11-only resolution forks removed). Commit 44ec510: org/schemas/limits.schema.yaml (adds ace_call_sample_rate 0..1 and time_boxes.merge_lock_ttl_minutes exclusiveMinimum 0). All consistent with a records unit moving the floor, except:
- org/schemas/limits.schema.yaml is not a Python-floor path. Explained: the ACE's call 124a158 bundled the schema keys into this unit ("in one records unit"; deferred from an earlier merge by 008c260). It tightens validation (new bounds), does not loosen any. I did not find a test added for the two new bounds in the unit (not run as a planted failure; see limits).
The merge commit itself also carries a large amount of unrelated dev content (ops/ records, briefs, logs), which is merge-of-dev, not the unit.

## 2. Consistency (grep of 4bc8fda, excluding uv.lock and ops logs)
Agrees on 3.12: pyproject.toml:5, org/tools/pyproject.toml:5, uv.lock:3 (`>=3.12`), .python-version (3.12.12), org/missions/1/MISSION.md:294 ("3.12 or later"), agent role files (3.12+), spike1 and spike3 pins.
Disagrees (3.11): build/pins.md:20 (fixed at tip), watchdog.py:3, watchdog.py.lock:3, spikes/spike2/loop.py:2.
org/tools/*.py (merge_gate.py, records.py, records_lock.py, records_sample.py): no PEP 723 requires-python header (they run under the workspace), nothing to disagree.
.github/workflows/ci.yml and build/ci/ do not exist at 4bc8fda (they arrive with WP15). At the tip, ci.yml takes Python from .python-version via uv (no python-version key), and there is no image definition; no 3.11 there. No README/docs line states a 3.11 floor.
Tip check: `git grep '3\.11' origin/dev` (excluding logs) leaves: watchdog.py:3, watchdog.py.lock:3, spike2/loop.py:2, test fixtures in build/ci/tests (deliberate red planted values), and WP15 record/brief prose describing the old stale cell.

## 3. Tests and mutation (scratch copy of 4bc8fda)
- Root pyproject.toml to `>=3.11` only: `uv lock --check` exit 0 (uv intersects with the member's 3.12; not caught).
- Root and org/tools/pyproject.toml both to `>=3.11`: `uv lock --check` exit 1 ("The lockfile at uv.lock needs to be updated"). Red.
- No pytest test in org/tools/tests references requires-python (the only "3.12" hits are unrelated guard strings in test_host_python_guard.py). So the only biting check at the merge commit is the lock check.

## 4. Gates at 4bc8fda (scratch copy)
| Check | Exit | Last line |
|---|---|---|
| UV_PYTHON_PREFERENCE=only-managed uv run ruff check org/tools | 0 | All checks passed! |
| ... ruff format --check org/tools | 0 | 82 files already formatted |
| ... uv run org/tools/records.py check | 0 | checked: 0 finding(s), 61 superseded (warning: history-unavailable, the copy is not a git repo) |
| uv lock --check | 0 | Resolved 16 packages |
| scheduled suite (env -u form) | 0 | 70 passed in 37.15s |
| main suite org/tools/tests -q | 1 | 1 failed, 1152 passed in 450.27s; the one failure is org/tools/tests/history/test_rulechange.py::test_this_test_module_never_touches_the_real_history: `git -C <scratch> rev-parse HEAD` returned 128. This is a scratch-copy artifact (git archive has no .git), not the unit. Not rerun in a real checkout. |

## 5. Hygiene
The two commits' added/removed lines contain no private paths, vendor names or email addresses. Commit author is the published authorship name. Changed files are not product documents. The report names no private paths.

## 6. Tip of origin/dev (bc158aa)
Stale claims: watchdog.py:3, watchdog.py.lock:3 (push-back 2), spike2/loop.py:2 (push-back 3). pins.md is fixed. A pin checker now exists (build/ci/pin_check.py) but does not look at the watchdog PEP 723 header.

## Limits
Not checked: the main suite in a real git checkout (so the 1 failure is unconfirmed as purely an artifact); the CI workflow at the merge commit (absent there), no CI run read; the limits.schema.yaml bounds were not exercised with planted values; uv.lock contents not audited beyond `uv lock --check` and the diff stats; no other hosts or architectures (linux/arm64); the image definition (none exists); docs outside the grep patterns.

## Addendum: the one main-suite failure, rerun in a real checkout (delivery PM, 2026-12-31)

The failure in the scratch copy, test_this_test_module_never_touches_the_real_history, is a scratch artifact: `git archive` leaves no `.git`, so `git rev-parse` returned 128. Rerun in a real detached checkout of the merge commit 4bc8fda: `UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests/history/test_rulechange.py -q` gave 28 passed (58 s), which includes that test. The floor in watchdog.py's header and lock, and a test that pins `requires-python` in both pyprojects, are on the pin-check hardening list, due before any release tag (the ACE's call); spikes/spike2 keeps its own pins.
