# S0/WP20-U1: parallel test workers, measured (R1)

The merge gate's own command, from the repository root, through uv:
`UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q`, with `pytest-xdist` 3.9.0 (and `execnet` 2.1.2) in the
root `dev` group. The machine has 10 cores (half is 5). Each row is one run; "wall" is the shell's wall time including
uv's start, "pytest" the time pytest prints.

| # | run | command's extra flag | exit | passed | wall | pytest |
|---|-----|----------------------|------|--------|------|--------|
| 0 | code reviewer's run of the scope's review, `origin/dev` | `-n 4` | 0 | 1513 | n/a | 148 s |
| 1 | before: one process, as the gate runs it today | `-p no:xdist` | 0 | 1513 | 470 s | 469 s |
| 2 | one worker | `-n 1` | 0 | 1513 | 480 s | 479 s |
| 3 | two workers | `-n 2` | 0 | 1513 | 287 s | 287 s |
| 4 | four workers | `-n 4` | 0 | 1513 | 166 s | 165 s |
| 5 | all cores | `-n auto` (10) | 0 | 1513 | 122 s | 121 s |
| 6 | four workers, under load: beside one single-process suite run in a second worktree | `-n 4` | 0 | 1513 | 151 s | 151 s |
| 7 | four workers, repeat 1 | `-n 4` | 0 | 1513 | 143 s | 142 s |
| 8 | four workers, repeat 2 | `-n 4` | 0 | 1513 | 135 s | 134 s |
| 9 | four workers, repeat 3 | `-n 4` | 0 | 1513 | 136 s | 136 s |

The second suite run beside run 6 (single process, 1513 passed, exit 0) took 473 s, the same as alone, and was running
for the whole of run 6.

## Before and after

One process 470 s; four workers 135 to 166 s (three repeats 143, 135, 136 s; the first idle run 166 s). The four-worker
runs are about 3.3 times faster. Every run exits 0 with the same pass count as one process (1513).

## Recommended count: 4

`merge_gate_pytest_workers: 4`. It is below half of the 10 cores (the scope's preference, because the gate runs beside
other sessions), it took the suite from 470 s to about 140 s, it held up under load (151 s with a second full suite
running), and five further runs in the same configuration all exited 0 with 1513 passed. `-n auto` (all 10 cores) is
faster idle (122 s) but leaves nothing for the sessions beside the gate and gains only about 20 s on four.

## Tests that pass alone and fail under workers

None. Every worker count (1, 2, 4, auto) passed all 1513 tests, as did the loaded and the repeated runs. No test is
fixed, pinned or deleted: no `xdist_group` marker was added and `org/tools/tests/**` is unchanged except for
`toolchain/test_workspace.py`'s dev-group assertion (`pytest-xdist` added to the list).

## Lock

`UV_PYTHON_PREFERENCE=only-managed uv lock --check` exits 0. `git diff --stat uv.lock`: 25 insertions, no deletions; only
`pytest-xdist` and `execnet` are added, no other package moved.
