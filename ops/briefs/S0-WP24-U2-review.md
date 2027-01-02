# S0/WP24-U2 review (the gate runs CI's missing steps; parity with ci.yml; the stale-temp sweep)

Six fresh reviews of branch `S0-WP24-U2`, each a separate reviewer; the delivery PM summarises their replies here. Every
round after the first was a narrow review of the delta, because U2 is a T8 package (the register refuses a PM self-approval
there, and the ACE ruled that a fix round on a T8 package goes to a fresh reviewer even when it only adds tests).

| Round | Commit reviewed | Outcome |
|---|---|---|
| 1 | b46b7d4 | RETURN: the second pass's environment, a vacuous parity reader, a wrong-polarity link-check pipe |
| 2 | fac6ffd | RETURN: the early pass must merge the unit (M8), `wait=` polluted by the early pass (M13) |
| 3 | c704e52 | RETURN: the sweep could crash every gate (non-dict marker, huge pid), a FIFO marker hung it, a symlink marker qualified a directory, `swept N` could be false, stale wording, `git worktree prune` against the real repository; the reviewer's mutation driver was refused twice, so mutation was not run |
| 4 | 832bc04 (delta c704e52..832bc04) | PASS, with hand mutation: every guard mutant killed; six redundant-guard survivors named; no deletion hole |
| 5 | 09b9b6a (delta, after the gate's run 20 refused the unit) | PASS: three fixed waits found by U9's scan became one `wait_for` and two allow-list entries; one equivalent survivor (shortening a test's own input) |

## What the last rounds certified

- The sweep removes a directory only when it has the gate prefix, is not a symlink, carries a regular-file marker of at most
  4 KiB that parses as a dict with the gate's signature, this host and an int pid in range that is dead. Everything else is
  left, including a FIFO, a symlink marker, a 50 MB marker, a live unrelated pid, and a directory holding symlinks to the
  outside (the outside is untouched). A sweep failure warns and never stops a gate. `swept N` counts only directories that are
  gone. The sweep makes no `git worktree` call (the passes are clones; nothing registers a worktree).
- The early and fresh passes are separate clones: the lock path resolved from inside a clone is outside the real repository's
  `.git`; the clone has no remote; a hash snapshot of the real `.git` before and after a red early pass showed no change; the
  fresh clone holds the commit that is pushed.
- The summary line is byte-identical to the form WP20-U2 and WP22 parse; a red early pass prints `wait=0.0 hold=0.0 exit=5`.
- Parity: the workflow directory is exactly `ci.yml`; `on` has a push trigger covering `dev` and a pull_request trigger; each
  job's runner label is compared and an arm64 entry must exist (ubuntu-24.04 and ubuntu-24.04-arm); what is not compared
  (permissions, concurrency, timeout-minutes, fail-fast, step order, job name) is named in the docstring. Known gaps that stay
  green: a `pull_request` trigger filtered to a dead branch, and `push.paths-ignore: ['**']`.

## Carried

- A check process orphaned by a SIGKILL of the gate is not killed (a known limit; the next gate sweeps the directories).
- Mutation-driver refusals: two, both in the round-3 review, by a reviewer type with no Edit tool; later rounds mutated with
  the Edit tool and were not refused.
- Zone widenings: `org/tools/tests/wp22/test_wp22_drain.py` (the `NAMES` list, no assertion changed; the ACE approved);
  `org/tools/tests/wp24/fixed_waits_allowed.json` (two entries for U2's child-body waits; this is U9's file and the scan's own
  mechanism: 'use wait_for, or list with a reason').
- The throwaway-origin rehearsal last ran at round 3 (`wait=617.6 hold=772.9 exit=0` on a loaded machine); rounds 4 and 5
  change only the sweep and test waits.
