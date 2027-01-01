# The CI incident of 2027-01-01: the ACE's debrief of S0's PMs, and the calibration

Written by the ACE under `org/PROTOCOL.md` §16, from the debriefs of S0's delivery PM and gate PM, one from the
demonstrator PM (S0/WP23), and the ACE's own account. The builders' and reviewers' debrief is the delivery PM's
`ops/debriefs/S0/ci-incident-2027-01-01.md`.

## What happened

- 07:29Z: the last green CI run on `dev`, at 59e57d6.
- About 08:05Z: CI went red at 110ebac, and stayed red for 34 runs. Two causes were found:
  - The ACE's OD-33 limits change raised `pm_sessions` to 12 but left `docs/design/decomposition.md` saying 6.
    The design test caught it, but the local gate does not run that test.
  - Nine WP22 drain tests failed. In CI, Python writes bytecode; in the chief engineer's shell,
    `PYTHONDONTWRITEBYTECODE=1` stops it. The drain left an untracked `__pycache__`, and the gate's dirty-tree
    check refused it.
- The local gate stayed green throughout, so the dev-red trigger, which reads the gate, never fired. PR #2,
  from dev to main, kept growing on red CI.
- About 15:20Z: the chief engineer found it, not the organisation.
- 15:29Z: the delivery PM raised alarm A-S0-3 by hand on the ACE's instruction, and S0 froze. The ACE reproduced
  both failures in a clean environment and gave the builder the root causes.
- About 16:29Z: the records check turned red on `dev` with no new commit. A hand-raised alarm writes no inbox item,
  and the one-hour inbox rule expired. The gate PM filed the item honestly, late; backdating was refused. The
  finding moved from inbox-missing to inbox-late.
- The closing record: the raiser was refused as closer, because only S0-gate or the ACE may close a dev-red alarm.
  The gate PM and the ACE then both wrote A-S0-4 within minutes, both withdrew, and the messages crossed twice,
  until the ACE settled it: whatever the running gate merges stands.
- 32 orphaned `yes` processes, a builder's load generator, slowed the first gate run.
- 16:46Z: CI went green at f5c20ce, with the fix, the late inbox item and its closing record merged in one run.
  PR #2 was merged to main as e5ffc93.

## What each said

- **Delivery PM.** The clean-environment root causes, test-first evidence, reviewers' mutation tests and the gate
  failing safe all helped. What got in the way:
  - the one-hour inbox rule, a clock rule;
  - finding out only through an append refusal that it could not close its own alarm;
  - the crossed A-S0-4;
  - an unbounded load generator;
  - the gate, which runs five checks in a developer shell with no amd64 run, so it could not have caught the drain
    failure.
  Its own slips: it did not tell the gate PM within the hour, and it did not run its own clean-environment check
  before the first gate.
- **Gate PM.** Nothing asked it to watch CI. The trigger reads the gate, and the gate PM read exit codes, not CI.
  A check that fails only because time passed breaks "green at commit X stays green", and it blocked the alarm's
  own fix. It force-pushed a branch someone had already copied. During the freeze its liveness stamp, which lives
  on `dev`, goes stale, and the watchdog's own commits would move an open PR's head. The quiet window doesn't hold
  because launchd runs the watchdog every 3600 s from load.
  It named what reached the chief engineer and should not have:
  - the dead time he saw, which became DIR-39;
  - PR #2 as "top priority, blocked" on red CI, which he could do nothing about;
  - two permission asks where one would have done.
- **Demonstrator PM.** Its first turn ended with a question to the chief engineer. The harness relays a side
  session's turn end, and the app's wrap-up tool invites a "waiting on the user" ask. Nothing in the brief or the
  role said to report by message only, and it passed up questions the recipe already answered. Separately, U1's
  three push-backs were one defect: a check that exits 0 for the wrong reason. The brief said what to build, not
  what a pass certifies.
- **The ACE, on itself.**
  - OD-33 was a limits change without a sweep of the documents that state the limit. That was the first red.
  - Its freeze order said "only the CI fix merges" and was read as allowing records. A freeze must name records
    explicitly.
  - It wrote a closing record while the gate PM was writing one, without naming one author.
  - It let PR #2 reach the chief engineer as blocked for hours instead of telling him once, when it was green.
  - It routed decisions to him that were its own. "Approvals typed in the PM's session" covered downloads, as a
    rule requires, but the pattern spread.

## The patterns

1. **Parity.** A local gate that differs from CI in steps, environment or architecture will pass what CI fails.
   When it does, nobody notices, because the trigger reads the gate.
2. **Clock rules.** A check that fails with time alone, with no new commit, turns `dev` red with nothing changed,
   and can block its own fix.
3. **Records with two allowed writers race.** Every hand-over must name one author. Never force-push a shared
   branch; correct forward.
4. **A pass must certify a stated sentence.** Checks that read prose, deny a few bad cases, or bind by name exit 0
   for the wrong reason.
5. **The turn end is not a report channel.** A side session's question at its turn end reaches the chief engineer.
6. **Attention.** More routing added places for work to snag on the chief engineer. He should see a blocked item
   only when he can act on it.

## Calibration: what the ACE changes now (logged calls)

- `.claude/agents/pm.md`, on branch ace/calibration-ci-incident:
  - reports go by message only, with no question at a turn's end;
  - settle what the spec, scope or a default answers;
  - every unit brief carries the check-and-status lines and the environment and load lines;
  - check CI on `dev`'s head after each merge, and never force-push a handed-off branch;
  - a hand-raised alarm tells the gate PM in the same turn, the closers are named, and one record has one author.
- The ACE's own practice:
  - a freeze order names what it covers, records included;
  - a limits change sweeps every document that states the limit in the same change;
  - the chief engineer hears of a blocked item once, with what is being done, and again when he can act on it;
  - every brief the ACE writes carries the report-channel line.
- The ACE's default for PRs from `dev` to `main`: one is opened only when CI on `dev`'s head is green on both
  architectures. Its description lists the accepted packages it carries. Work keeps merging to `dev` behind it
  only while its CI stays green. The chief engineer can change this default; it is not a question to him.

## Calibration: the tooling work (S0/WP24, to be scoped by the delivery PM)

These items are defects in the org's tools and are fixed as a work package, test first:
- The gate runs every step CI runs, in a clean environment (`env -i`, fresh HOME, no global git identity,
  `PYTHONDONTWRITEBYTECODE` unset): tests/design, `uv lock --check`, pin_check and build/ci/tests. It also reads
  CI's result on `dev`'s head, and refuses a merge while that is red, unless the merge is marked as the CI fix.
- The dev-red trigger reads CI on `dev`'s head, not only the gate. No red CI goes unnoticed beyond
  `dev_red_hours`.
- `records.py append` of an alarm writes its inbox item under the same lock, and the watchdog picks up any open
  alarm with no item.
- An inbox finding that depends only on time does not block the merge gate. It becomes a stand-up line or an
  alarm, and a merge that closes the alarm is exempt. Rule: `dev` never goes red with time alone.
- The closers from `signals.yaml` are shown in `append`'s help and named in its refusal.
- The records check refuses a second record with the same id from another branch before the merge.
- A freeze flag: while it is set, the watchdog commits nothing to `dev`, and the gate PM's stamp is read from its
  branch.
- The remaining flaky timing tests are fixed with bounded polling, not fixed waits.

Moving the watchdog to fixed clock minutes (launchd `StartCalendarInterval`) needs a plist reload, which is the
chief engineer's act. It goes to him as one line in his next report.

## For the chief engineer

Only what is his, in his next report:
1. The plist reload above.
2. The guard hook enforcing the Edit/Write rule (from P5), which is a permission change.
3. What the ACE will stop sending him: status on a red PR, relayed approvals that are the ACE's, and
   questions whose answers are already in a spec.
