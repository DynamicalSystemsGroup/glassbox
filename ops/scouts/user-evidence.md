# Beat: user and market evidence

Kept by the standing scout on this beat (`.claude/agents/scout.md`, `org/PROTOCOL.md` §10, OD-26). Brought up to date at
the `watch` cadence in `ops/limits.yaml`. Starts from `docs/users.md` and `docs/design/user-evidence.md` as of the
mission merge. It watches competing and adjacent tools, scientists' and engineers' needs as they show in public, and
the issue forms once they exist; findings feed the test cards' inputs, never their results.

## Where things stand

Not yet surveyed: the first pass runs in S0/WP5, after S0/WP1a.

## Coverage

What each pass looked at and what it did not, so a beat that found nothing differs from one that did not look
(OD-27).

## Events that start a pass

The watch runs on the `watch` cadence in `ops/limits.yaml` and on events as well (DIR-39; S0/WP5-R9). The route:
whoever sees or needs an event posts a line to the office's inbox or to the channel (`ops/logs/channel.jsonl`) naming
the beat and the event, and S0's delivery PM dispatches the scout of that beat at once, not at the next interval. The
cadence is the backstop. Events:

1. A new upstream release of a tool the beat names, seen by anyone. Upstream releases cannot be detected without
   polling, so the cadence is their detection and this event is the shortcut when someone else notices first.
2. A scope, contract, requirement or trade study is about to rest on an untried assumption about a tool, and its PM or
   the office asks a scout to try it (`.claude/agents/scout.md`). The standing scout of the beat it concerns runs the
   try under the `LOG.md` rule, so it never needs a third place; that scout's cadence pass yields to it and is taken
   after it, and the coverage row says so.
3. A trade study records a new reversal trigger (a change to a file under the design-trades folder or `ops/trades/`,
   which the delivery PM sees in the merge and dispatches on); it is checked against the beat file at once.
4. A finding in a pass touches a trigger, which starts a narrower try of what the reading could not settle.
5. A new competing or adjacent tool, a public incident or an issue form appears (the user and market evidence beat).
6. Named by the ACE's logged call on the toolchain pin (register line 120): Lean v4.38 stable ships. It starts a pass
   on the Lean beat at once, a new-release event (1) with the pin decision attached (the pin stays on v4.37.0 until
   the bundled independent checkers are back and a bump is decided).
7. Named by the same call and the reviewer's read of the shipped archive: a fixed nanoda build is pinned. Check the
   archive and the binary then (an event on the Lean beat, a fired trigger for rung 4 of the trust ladder).

Order the scout takes them in: a fired trigger first (events 3 and 4), then an asked try (event 2), then a new release
or, on the user-evidence beat, a new tool, incident or issue form (events 1 and 5), then the cadence pass. A PM or the
office may name another event by a line in the beat file.

## What changed

| Date | What | Matters to | Tried? | Read by |
|---|---|---|---|---|

## Next to look at
