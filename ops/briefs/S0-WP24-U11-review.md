# S0/WP24-U11 review (the watchdog's read helpers skip a malformed line, and say so)

U11 is a T8 unit: every round went to a narrow fresh reviewer (the ACE's rule for T8 fix rounds).

| Round | Commit reviewed | Outcome |
|---|---|---|
| 1 | 960d092 | RETURN: the skip was silent (the ACE's ruling: "silent is not acceptable"); a no-`ts` closer line untested (m7); the `ci-red` behaviour change unpinned; the nine cases that already passed before the change did not prove a bad line cannot change another finding |
| 2 | 588a3c5 (delta 960d092..588a3c5) | PASS; 14 of 14 mutants killed |

## What was certified

- A line that is not a dict, or whose `ts` is missing, unparseable or not a string, is skipped by `open_alarms`, by the channel
  loop of `missing_from_ace`, and by `moving()` over the worklog; the rest of each check runs on the valid lines.
- Each skipped line is counted once per run (in `Records.__init__`, not per reader), per file (alarms, channel, worklog,
  register); the watchdog queues one fixed-phrase finding per file with a nonzero count, "<file>: N unreadable line(s)
  skipped", through the existing `run_checks` and `queue_entry` path, with the same dedupe and the same 4 h and 24 h steps. It
  carries no line content and no exception text.
- A bad line changes no other finding (a second baseline run with nothing planted queues an identical set of other items).
  A no-`ts` closing line does not close the alarm it names. A no-`ts` open `dev-red` alarm no longer suppresses `ci-red`
  (skipped, counted, visible).
- The edited U6 test (`UNREADABLE`) is honest: its replacement case (an open alarm with a good old `ts` and no `id`) still
  reaches the wrap; the four old cases are covered by the 18-case test, now with the count finding asserted.
- A line that is not valid JSON is not skipped at all: `read_jsonl` raises and the run fails loudly (existing behaviour,
  covered by the failure test); "not a dict" here means a parsed non-dict.

## Mutation (through `org/tools/mutate.py`, scheduled profile, plan written with the Write tool)

14 of 14 killed at 588a3c5: the count dropped, doubled (per reader), off by one, routed with a different id, the text changed,
a control counted, the register count dropped, `_when` truthy for a non-dict, the closer built from raw alarms, the checks
removed from `CHECKS`, the threshold, alarms-only, worklog dropped, the `ci-red` suppression from raw alarms. The first
attempt reported a red baseline under `-n 2`; the plan was rerun without it.

## Carried

- The four new check ids (`unreadable-alarms`, `-channel`, `-worklog`, `-register`) are not listed in `watchdog.checks` in
  `org/signals.yaml` (stable organisation file; the one reader of that list checks only that each clock rule's backstop is in
  it, one-directionally, so nothing fails). Adding them is a separate governance change, the ACE's call.
- A changed N does not update an open entry's text until a notification step rewrites it (as for every check).
- An open alarm with a valid `ts` and no `id` still raises in `check_alarm_stale` and `missing_from_ace`: it becomes the
  fixed-phrase "could not run" finding and the fixed stderr phrase (pinned by the U6 wrap test); it is not counted as
  unreadable.
- One shared fixture changed: `Fx.moving()` in the scheduled tests' `conftest.py` wrote a channel line with `"ts": "x"`
  (now a counted bad line); it writes a readable `ts`.
- Slip: the round-2 reviewer edited its own mutation plan file with `sed -i.bak` (the plan only, no code; the backup was
  deleted). No permission refusals in either round.
