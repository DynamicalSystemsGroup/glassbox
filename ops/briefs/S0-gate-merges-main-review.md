# Review: the merge gate brings main into dev by itself (`ace/gate-merges-main`)

Two narrow fresh reviews (T8), the second of the amended delta. Mutation ran through `org/tools/mutate.py` on the org
profile (first use of the tool in a review; the plan was written with the Write tool; nothing was refused).

| Round | Commit reviewed | Outcome |
|---|---|---|
| 1 | 6850844 | PASS; two survivors (the missing-remote-main guard untested against a false message; the base-is-main guard unreachable) |
| 2 | 581814d (delta 6850844..581814d) | PASS; 8 of 8 mutants killed |

## What was certified

- The merge runs under the lock after the fetch, the detach on `origin/dev` and the clean-tree check, before the unit
  branches. It is a two-parent commit (`--no-ff`) titled `S0/records: main into dev (automatic) at <sha12>` with the real
  first 12 characters of `origin/main`; `records.py check` accepts the title.
- A red check pushes neither main nor the unit (test passes). A unit that conflicts with main exits 4 with dev unchanged. A
  main that does not merge cleanly (planted: unrelated history) is aborted, said on stderr, and the units still merge. A
  second run merges nothing (the ancestor check). The early pass never calls `merge_upstream`.
- The m7 assertion (stderr holds neither "main into dev" nor "does not merge into dev") is killed-by by the mutant that drops
  the missing-remote-main guard; it cannot be fooled by the temporary path (it holds `no_main`).
- The dropped `base == main` guard leaves no hole: ten spellings of `--base` driven through the real CLI on a throwaway
  repository (`main`, `=main`, `refs/heads/main`, `origin/main`, `heads/main`, `"main "`, `./main`, `main/`, `Main`,
  `MAIN`): the first eight exit 2 before anything merges; the two case variants pass the parser on a case-insensitive
  filesystem and git refuses the push; dev and main unchanged, no lock left, in every case.

## Mutants (org profile, baseline green)

Killed, 8 of 8 at 581814d: the no-remote-main guard dropped; the ancestor check inverted; no `merge --abort`; the call moved
after the branches; `--ff` instead of `--no-ff`; the success line reworded; the conflict line reworded; the call removed.

## Carried, named and accepted by the ACE

- A unit-versus-main conflict is reported as "merge conflict merging <unit>" though the cause is main's content (wording).
- No `--prune` on the fetch: a deleted remote `main` would leave a stale `refs/remotes/origin/main` that still merges.
- The parser's `--base main` check is case-sensitive (`--base Main` passes it on a case-insensitive filesystem; git refuses
  the push). Suggested: `args.base.lower()`.
- The checks execute the merged tree's code (as they already do for unit branches); `main` is the chief engineer's own ref.
