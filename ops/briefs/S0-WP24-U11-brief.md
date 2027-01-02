# S0/WP24-U11 brief: the watchdog's read helpers survive a malformed line, and say so

Package WP24, tier T8, builder role python-developer, branch `S0-WP24-U11` (worktree
`/Users/z/Documents/GitHub/glassbox-wt/S0-WP24-U11`, from dev `a0657fa`). Approved by the ACE (message of 2027-01-01, after U6's
review): "Guard `open_alarms`, the alarms and channel loops of `missing_from_ace`, and `moving()` over the worklog the same
way: skip a non-dict or no-ts line. A check that could not run becomes a visible finding, not a silent drop. Tests plant the
reviewer's 18 combinations; red first. Narrow fresh review with the mutation tool. Blast zone: `watchdog.py`'s read helpers
and a new test file."

## The defect (from U6's round-4 review, planted on a throwaway fixture)

In `org/tools/scheduled/watchdog.py` (a) `open_alarms` (`r.get`, `r["ts"]`), (b) the alarms loop and the channel loop of
`missing_from_ace`, and (c) `moving()` over the worklog (`r["ts"]`; it catches only KeyError and ValueError, and a string
subscript raises TypeError) stay unguarded against a bare-string line or a line with no, unparseable or non-string `ts`. The
run exits 0 (U6's wrap and `run_checks`), but coverage drops silently: `alarm-stale`, `ci-red`, `audit-missed` and
`gate-pm-silent` fall back to "could not run" or are lost for that run, and the valid exception copy is lost. The reviewer
planted 3 files (alarms, channel, worklog) times 6 lines (a bare string, a line with no `ts`, a bad `ts`, a no-ts blocker post,
a no-ts open alarm, and a valid control) = 18 combinations, each beside a valid missing auditor exception and an over-full
queue.

## Requirement

1. A line that is not a dict, or whose `ts` is missing, unparseable or not a string, is skipped by `open_alarms`, by the
   alarms and channel loops of `missing_from_ace`, and by `moving()`; the rest of each check still runs on the valid lines.
   Use the existing `_when` helper (U6) where it fits; do not widen `parse_ts`.
2. A check that cannot run stays a VISIBLE finding (U6's `run_checks` fixed phrase already does this): keep it, and make sure
   no read helper swallows an error silently. Where a helper now skips a malformed line, the run prints nothing new; where a
   check still raises for another reason, it is the fixed-phrase finding.
3. The fixed phrase carries no register or channel content, and no exception text.

## Tests (a new file in the scheduled tests directory, named test_wp24_u11_reads; test first)

Plant the 18 combinations (3 files by 6 lines) through the scheduled fixtures (throwaway repo, stub gh, throwaway HOME and
spool). For each: the run exits 0; the valid missing auditor exception is still copied into the ACE's inbox; the checks that
read that file still fire on the valid lines (`alarm-stale`, `ci-red`, `audit-missed`, `gate-pm-silent` as each applies); no
check falls back to "could not run" because of the planted line; stderr carries no planted marker. Show the new tests RED
before the change (paste the counts), green after. Do not edit U4, U5 or U6's tests (say if one must change).

## Rules (every unit)

Kill only by a pid you started; delete only files you created by exact path, never a glob in a shared directory; Edit and Write
tools, not `sed -i`, `cat >>`, heredocs or shell splices (the shell-write guard refuses them); Python only through
`UV_PYTHON_PREFERENCE=only-managed uv run ...`, never bare python; `PYTHONDONTWRITEBYTECODE` unset for tests; `-n 2` for
pytest; tests run on throwaway repos and never touch the real lock, queue, spool, `ops/logs` or `~/.glassbox`; never run the
real gate, watchdog, audit or scheduled tasks; no network; scratch names prefixed `u11-` and checked absent before writing,
only in the scratchpad `/private/tmp/claude-501/s/803360708716/scratchpad/`. The smallest change that meets the requirement.
The repository is public: no secrets, no private paths, no personal names, no AI attribution. Commit messages start
`S0/WP24-U11:`. Commit only when `records.py check; echo rc=$?` (no pipe) shows 0 findings. End with a COMPLETE report message
(the turn end is not a report channel): shas, the red and green outputs, the sentence each test certifies, the counts for
`org/tools/tests` (`-n 2`), the scheduled suite (`env -u UV_PYTHON_PREFERENCE uv run --no-project --managed-python --with pytest
--with pyyaml --with jsonschema python -m pytest org/tools/scheduled/tests -q`), ruff check and format check on `org/tools`,
and the exact environment of each run. Any further round goes to a narrow fresh reviewer (T8): do not self-approve.
