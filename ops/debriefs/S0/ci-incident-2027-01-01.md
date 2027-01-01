# Debrief: the CI incident of 2027-01-01 (dev red 08:05Z to about 16:54Z)

Held by S0's delivery PM with the builders and reviewers of the CI fix, the flaky-test fix and WP22-U3 (org/PROTOCOL.md §16).
The ACE debriefed the delivery PM separately; that reply is not repeated here. Plain, factual, no blame.

## What was asked

Alarm A-S0-3: GitHub CI on `dev` had failed on every push since 110ebac (about 08:05Z, 34 runs) while the local merge gate
stayed green. Raise the alarm, freeze merges, reproduce in a clean runner, fix test first, run every CI step locally,
report when CI is green. Later: a chief-engineer rule that nothing merges until PR #2 is on `main`; the flaky WP22 timing
tests to be made robust (they would have kept PR #2 red); a debrief.

## What happened, in order

1. The delivery PM confirmed the red runs with `gh run list`, appended A-S0-3 by hand and merged it alone.
2. A build-engineer reproduced both failures in a scrubbed environment. Cause of the nine drain tests: the chief
   engineer's shell sets PYTHONDONTWRITEBYTECODE=1 and CI does not; the drain test's fixture repository had no
   `.gitignore`, so the bytecode the drain wrote left an untracked `__pycache__` and the gate's dirty check refused and
   reset the drain. The design test failed because `docs/design/decomposition.md` still stated a PM cap of 6 after the
   ACE's change to 12; the gate's five checks do not include `tests/design`, so the failure was masked.
3. Fixes, test first: the fixture ignores bytecode and no longer relies on the variable; the merge gate runs the drain
   with `-B`; the decomposition record states the cap of 12.
4. The first gate run exited 5 at records-check and pushed nothing: the hand-appended alarm had no item in the ACE's
   inbox, which only the gate PM writes, and the one-hour rule had expired since the alarm's own merge. The gate PM's
   late item made the finding `inbox-late`, so the alarm needed closing. The delivery PM was refused as closer
   (signals.yaml allows only the gate PM and the ACE). The ACE and the gate PM each wrote a closing record with the same
   id and then withdrew toward each other; the run that landed pinned one of them by a local branch. Dev f5c20ce; CI
   green on both architectures.
5. Meanwhile 32 orphaned `yes` processes (a builder's load generator) slowed the first gate; the builder killed them by
   its own recorded pids.
6. The flaky-test fix split in two: the queue signal test (the taker received the signal between the ticket's rename
   and its bookkeeping) was approved; the fairness change was returned because its exclusion hid a real overtake in a
   mutation, and was rebuilt with an exact release note.
7. WP22-U3 changed placement of its measure file three times (common directory with a helper filter, a renamed file,
   the per-user directory) because R5 (a file beside the lock) and R6 (WP2b tests unedited) collided.

## What helped

- The ACE's clean-environment reproduction and exact root causes; the builders' own reproductions matched.
- Red output pasted before each fix; the CI log naming the untracked path; the workflow's exact command lines; the local
  uv cache (no downloads).
- Reviewers mutating the product in scratch clones (they found the hidden overtake, the replay-safety hole and the
  unreadable-map crashes); the gate failing safe with exit 5.

## What got in the way

- The local gate runs in a developer shell (bytecode off, a global git identity) and does not run `tests/design`,
  `uv lock --check`, the pin check, `build/ci/tests`, the link check, a fresh clone or the other architecture.
- The one-hour inbox rule is a clock rule: it turned a green tree red with nothing changed. A hand-appended alarm writes
  no inbox item, and the delivery PM did not tell the gate PM within the hour.
- The closer list in `org/signals.yaml` was not in any brief; it surfaced as a refused append.
- Two authors for one record, and messages that crossed in both directions, cost about twenty minutes.
- A load run started without a time bound or cleanup; a shared scratchpad with reused names (one builder wrote into
  another session's directory by mistake); `timeout` does not exist on macOS; zsh does not split variables.
- A reviewer's and a builder's shells carried PYTHONDONTWRITEBYTECODE=1, which cost a round of runs each.
- The scope for WP22-U3 said both "WP2b tests unedited" and "file beside the lock"; the reviewer's branch head moved
  under it twice.

## What each would do differently

- Reproduce first in a scrubbed environment, and make the test unset any ambient variable it could hide behind.
- Carry the root causes in the builder's ticket up front; time-bound and trap any load from the first launch; prefix
  scratch names by role and check a path is absent before writing.
- Check a requirement against the neighbouring tests' exact assertions before building; write each test group as its
  own red commit; review a commit in a scratch clone at a named commit, never a moving branch.
- Run the weakening check (a mutant that plants exactly the excused event) before reporting a test change.
- Tools and rules to change (proposed to the ACE): an alarm appended by hand creates its inbox item or is refused; the
  inbox rule must not turn `dev` red by time alone; the closer list sits in the alarm brief and the append help; the
  gate runs every CI step in a scrubbed environment or reads CI's result on dev's head; the ACE names one author when it
  delegates a record; builder briefs carry the load rule.

## Learnings posted

See `ops/logs/learnings.jsonl`, entries citing this file.
