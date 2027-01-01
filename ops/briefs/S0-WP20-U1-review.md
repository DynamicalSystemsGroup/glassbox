# S0/WP20-U1 review (parallel test workers, measured)

One fresh review of branch `S0-WP20-U1` at a43e53c (the dev group gains `pytest-xdist`; the measurement is in
`ops/briefs/S0-WP20-workers-measurement.md`). The reviewer had no write tool; its reply is summarised here by the delivery PM.

## Pass 1 (a43e53c): PASS, two notes

- Blast zone: exactly the four files of the unit; the merge gate and its command are untouched; no test was pinned or
  changed but the dev-group assertion.
- Lock: only `pytest-xdist` 3.9.0 and `execnet` 2.1.2 added, no other package moved; `uv lock --check` exits 0.
- Test first: the red commit fails on the dev-group assertion (and the clean-copy test that runs it), the later commit is green.
- Rerun by the reviewer: `pytest org/tools/tests -q -n 4` gave 1513 passed in 148 s, exit 0, on a machine carrying a load
  average of about 12 (another suite ran beside it); `--dist loadgroup` gave 1513 passed in 146 s; two further runs showed
  no flake.
- Measurements (10 cores, every run exit 0 with 1513 passed): no workers 470 s; `-n 1` 480 s; `-n 2` 287 s; `-n 4` 166 s
  idle, 151 s under load, 135 to 143 s on three repeats; `-n auto` (10) 122 s. Recommended count: 4 (below half of the cores,
  about 3.3 times faster than today).

## Carried (the ACE's, when it sets `merge_gate_pytest_workers`)

- The load condition is one single-process suite beside the run; the reviewer's own reruns saw heavier load with no failure.
- The numbers are macOS arm64 with 10 cores; CI on Linux stays single-process and is not affected.
- The ACE set the key to 4 without a harsher load run (its message of 2027-01-01); the value goes in with U2's `ops/limits.yaml`
  hunk, citing these figures and limits.
