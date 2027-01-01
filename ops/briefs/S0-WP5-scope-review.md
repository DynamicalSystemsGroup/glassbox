# Review of S0/WP5 scope of work (T2 specialist, architecture reviewer), at approval

Draft: `ops/work-packages/S0/WP5-scope-of-work.md`
`UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`: exit code 0 (0 findings, 82 superseded).

**Verdict: push back.** The shape is right. The scope serves the plan entry, carries DIR-37 in full and keeps its
blast zone small. Three findings (F1 to F3) make requirements unverifiable or false as written. Each is a small edit.

## What passes
- **Plan entry.** Every item in the `plan.yaml` purpose is covered. R1 lists the Lean beat's tools. R3 covers
  user evidence. R4 and R5 cover coverage and readers (OD-27). R6 and R7 cover the trigger check and the register.
  The scope depends on S0/WP1a only.
- **DIR-37.** R2 names the first brief (line 44) and all five points: (1) states and proves, (2) maturity,
  (3) licence, (4) relation to glassbox's claims and modules, (5) dependency, reference or collaborator. The
  finding goes to the beat file and into a paragraph of at most 300 words in the chief engineer's report. It is a
  proposal, with no contact. The personal name appears only inside the repository URL (lines 45 and 227). Elsewhere
  the scope says "the repository's published author".
- **Estimate.** 13 scout points plus 4 reviewer points is 17 points. Units are 5, 3, 3 and 2, each at most 8, and
  17 is under the 21 cap in `ops/limits.yaml`.
- **Blast zone.** `ops/scouts/**` and `spikes/scouts/**` match the `records.yaml` writer for beat files (scout) and
  PROTOCOL §11.
- **Lean tools.** None are built (non-goal 1, and R10). No other subsystem's capability is built.
- **Records it does not own.** `ops/risks.yaml` and `docs/tools-inventory.md` are handed off, not written (R7, and
  the non-goals at lines 18 and 19).
- **Factoring.** There are no contracts and no boundaries. `capabilities_touched` names S0 as owner of both the
  watch and the register.
- **DIR-39 in substance.** R9 lists events, gives an order (a fired trigger, then an asked try, then a release,
  then the cadence) and keeps the cadence as the backstop.

## Findings, ranked

### F1 (high): the claimed backstop for a missed pass does not exist
Lines 296 to 298 say "no new scheduled host job; ... with the watchdog's existing checks as the backstop for a
missed pass". Line 20 repeats that the package adds no scheduled job. `org/signals.yaml` `watchdog.checks` has no
check on a watch pass or a beat file. The checks are inbox-stale, alarm-stale, gate-pm-silent, inbox-incomplete,
audit-missed and chief-engineer-waiting. `inbox-incomplete` covers only a finding that has already been written.
So the cadence runs only when the delivery PM remembers to commission a scout. The scout's own "missed" row (R8)
cannot record a pass that no one started, and "never skipped silently" fails. This also breaks DIR-39's rule that
schedules are the backstop for what no event reported.
Change, either of:
- (a) Add to `shared_file_requests` (line 197) a request to S0 for a watchdog check `watch-missed`: "the
  `cadence.watch` interval passed with no dated coverage row in either beat file while work is moving". Name
  `org/signals.yaml` and the ACE's logged change, and add it to R8's `verified_by`.
- (b) Drop the watchdog sentence at lines 297 and 298, and state the real backstop: the delivery PM's standup
  checks for a dated coverage row per interval, and R8's `verified_by` checks the same.
Either way, fix the inconsistency between non-goal line 20 and R8.

### F2 (high): R2's thin try conflicts with the host rules and is not bounded
Lines 229 to 232 and R2 point (2) have the scout run a Lake build of a third-party repository "on the toolchain
glassbox pins". Four problems:
1. Lake runs repository-supplied Lean code (`lakefile`), and R10 (line 165) says reference repositories are "read
   without running anything inside them". The scope has no rule on which governs. The try must run in a container
   pinned by digest and named `glassbox-`, with no secrets and no network beyond fetching dependencies. Add this to
   R2 and R10.
2. A build that pulls Mathlib could build it from source. PROTOCOL §11 forbids that on the chief engineer's
   machine, and `lean_heavy_processes` and `scout_hours` (1 hour) bound it. Add: the scout uses the shared Mathlib
   cache only. If the repository's Lean or Mathlib version does not match `lean-toolchain`, it stops and records
   "not built: version mismatch, with versions". This outcome counts as meeting point (2).
3. Where the clone lives is not stated. Third-party source must not land in the public tree. Add: clone outside the
   repository (the scout's scratch area) and commit only `LOG.md`. Line 63 says the `LOG.md` "shows the build
   attempt".
4. "Related public Lean work" of the author is unbounded. Add a bound, for example the repositories under the same
   owner that contain Lean, read at the README and statement level, and list what was not read (R4).

### F3 (medium): R5's "read by" entry cannot be written by the reader, and its refusal rule has no home
Lines 92 to 94 have the entry made by "the PM of the consuming package, the trade analyst, a reviewer". But
`org/records.yaml` line 49 gives `ops/scouts/<beat>.md` the writer `scout` only. Also, "a card or study that cites a
finding without the entry is refused at its approval" is an approval rule, so it belongs in `org/` (the gates or
PROTOCOL §4), and no shared-file request asks for it.
Change: (a) say that the reader tells the scout, or records a line in its own record, and the scout writes the
`Read by` cell on the next pass or on the event, citing the reader; (b) in `shared_file_requests`, request the
approval-check line from S0 (or mark it an open decision for the ACE), or reduce the refusal to "the approver
checks, as a *(default)*".

### F4 (medium): the events in R9 have no source, and the order in R8 collides with R9
1. DIR-39 asks for waits on the event itself. R9 says events start a pass "when seen by anyone" but names no
   route: who notifies a scout, and through what? Name the route (a worklog or postboard line, or the delivery PM
   commissioning on an `ask`), and who watches docs/design/trades (not yet created) and `ops/trades/` for event 3. A new
   reversal trigger is a file change, so it can be detected mechanically.
2. Event 1 (an upstream release) cannot be detected without polling. Say so: the cadence is the detection and
   the event is a shortcut when someone else notices.
3. R8 holds the watch at `scouts_in_flight` (2) with "one per beat", which leaves no free place for a third
   scout commissioned for an untried assumption (R9 event 2). Yet R9's verification expects an out-of-cycle run
   before the next interval. Say whether an idle standing scout counts as in flight, and who yields when an asked
   try arrives (for example a standing scout's cadence pass yields, or the asked try runs under the same scout
   and the same `LOG.md` rule).

### F5 (medium): two requirement checks are not runnable as written
- **R2 line 64, and R11 lines 183 and 184.** A grep for "the author's personal name finding nothing" will find the
  repository URL in the scope itself, the beat file and the `LOG.md` commands. State the command, excluding the
  URL form, for example `grep -rni "<name>" ops/scouts spikes/scouts | grep -v "github.com/"`, and say that the
  URL is the only allowed occurrence.
- **R2 line 63.** "The gate PM's report draft under `ops/` or the inbox item" is not a path. Name the record
  (for example the report draft named in PROTOCOL §11, or an `ops/inbox/` item id). Add a check of the word count
  (at most 300).
- **Report author.** R2 sends the paragraph "through S0's gate PM" (line 55), but the defaults (lines 301 to 303)
  have the delivery PM draft the report. Use one route, and name who adds the paragraph.

### F6 (medium): G3 and R7 disagree, and R1 names a matrix it does not list
- G3 (line 12) says "every finding ... lands in the risk register". R7 says only findings that matter to a
  decision do, and the rest stay in the beat file. Change G3 to "every finding that matters to a decision lands in
  the risk register".
- R1 (line 35) says "the MCP support of each client in the matrix (R-36)". Name the clients (R-36 names Claude,
  ChatGPT, Codex and an open-harness third-party model), so the reviewer can check it row by row.

### F7 (low to medium): the team uses a role outside the T2 template, with no stated reason
`org/work-package-types.yaml` T2 lists researcher, trade-analyst and reviewer. The scope's team is scout and
reviewer (lines 198 to 200). `org/SCOPES.md` §4 requires the template roles and, for additions, their reason. The
choice is right: the watch kind is a scout's work (`scout.md`), and there is no choice to analyse. Add one sentence
to the front matter or the Purpose saying so. Also note that the T2 specialist (the architecture reviewer) reads
the trigger check at acceptance (line 264); keep that line.

### F8 (low)
- **U4 (line 283).** It carries the second passes, the event-started pass, the hand-off and the register checks for
  2 points, and the second daily pass cannot finish before a day has passed. Say so (for example "spans a
  reporting window; points are for the scout's work, not the wait"), or move the second pass out of the unit and
  into the standing watch. Keep the 17 points.
- **R6 line 113 and R1.** docs/design/trades (not yet created) does not exist yet, and the only study is
  `ops/trades/limits-2026-12-31-window-1.md`. The planted check is sound. Keep the fallback at lines 267 to 269.
- **R3 (lines 70 to 75).** It has no `traces_to` anchor in `docs/design/user-evidence.md` beyond R-30, R-33 and
  MG8. Acceptable, but name TC-1 to TC-10 as the inputs' destinations in the verification.
- **R10 verified_by (line 171).** "grep for `python`, `pip`" will match prose. Limit it to command lines in the
  LOGs.

## Defaults and open decisions
Reasonable. Defaults on the `Read by` column, the weekly digest, the trade-study list and public-safe wording are
fine. "Open decisions: none that block approval" is fair if F1 and F3 are resolved in the scope. If option (a) of F1 or
the F3 approval-check request is kept, the ACE's logged change to `org/` should be listed as an open decision.

## Exact changes requested (summary)
1. F1: fix lines 20 and 296 to 298, and add the `watch-missed` request to line 197, or state the PM-standup backstop.
2. F2: add container, Mathlib-cache and clone-location rules and a bound on "related work" to R2 (lines 44 to 58),
   and reconcile R10.
3. F3: rewrite R5's writer and refusal rule, and add the shared-file request.
4. F4: add an event route and detection source to R9, and resolve the R8 and R9 cap collision.
5. F5: make the greps and the report path runnable, and use one report route.
6. F6: correct G3, and list the clients in R1.
7. F7: add the reason for the scout role on a T2 package.
8. F8: the low items.

---

# Second pass: revised scope at c4c4dfe (F1 to F8 re-checked)

`records.py check` on c4c4dfe: exit code 0. Team is now 12 scout points plus 4 reviewer points, 16 in all; units 5, 2, 3
and 2 sum to 12 (lines 235 and 317 onward), under the cap of 21.

| Finding | Status | Where |
|---|---|---|
| F1 watchdog backstop | Closed (by the ACE's ruling) | Non-goal (line ~20) says no watchdog check is claimed. Defaults (line ~338 to 342) drop the claim and name the real backstops. R8 (lines 145 to 163) names the delivery PM's stand-up last-pass report and the weekly report's watch line. Open decisions (line 359) hands the missed-pass check to the watchdog hardening package. |
| F2 third-party build | Closed (by the ACE's ruling) | R2 bounds (a) to (c) and its `git ls-files` check, a new non-goal, R10 and the first-brief section (line 262) are consistent: reads only, a build is a separate ACE-approved step. The scope no longer claims the build in G4, R2 or U2 (2 points). The bound on "related public Lean work" is in R2 (b). |
| F3 Read by writer | Closed | R5 (lines 104 to 119): the reader records the read in its own log line and the scout copies it into the cell. The approval check is downgraded to a *(default)*, so no `org/` change is needed. |
| F4 event route, cap collision | Closed | R9 (line 164 on) names the route (inbox or `ops/logs/channel.jsonl`, then the delivery PM dispatches), says release detection is by polling, and ties event 3 to a file change. R8 says an idle scout is not in flight and an asked try runs under the beat's scout. |
| F5 greps, report route | Closed | R2's name grep excludes `github.com/` and includes the scope file. The `wc -w` at most 300 check is present. One route: scout, delivery PM, report (R2, defaults). R11's verification is consistent with it. |
| F6 G3, R1 clients | Partly open, see N1 | R1 now names the clients (Claude, ChatGPT, Codex, an open harness). G3 was edited but the sentence is broken. |
| F7 scout role reason | Closed | Purpose states why the scout replaces researcher and trade analyst (lines 242 to 261). |
| F8 low items | Closed | U4 spans a window. R3 names TC-1 to TC-10. R10's grep is restricted to command lines. |

The ACE's R11 edit is acceptable: the vendor-name exemption is limited to the R1 client-matrix rows, the clients are
those R-36 itself names, and the verification grep has a matching carve-out for that one table.

## New findings

**N1 (medium, must fix): G3 is ungrammatical and changes meaning.** Line 12 now reads "every finding is checked against
every trade study's recorded reversal triggers is recorded in its beat file; ...". A word is missing. Change it to:
"every finding is checked against every trade study's recorded reversal triggers, and the check is recorded in its beat
file; every finding that matters to a decision lands in the risk register, so a fired trigger reopens its study and a
change that matters to a decision reaches the ACE's inbox".

**N2 (low): D3 and G4 still mention tries tied to DIR-37.** Line 27 (D3) `serves` still lists `S0/WP5-G4`, but the
DIR-37 work no longer produces a `spikes/scouts/` try. Remove `S0/WP5-G4` from D3's `serves`. G4 is still served by D1.

**N3 (low): wording in the DIR-37 check and R10.** R10 forbids a "try on a third-party repository" but the first-brief
and pass-procedure text says tries run "on glassbox's own tools". Make sure the two agree in a final read (they do
on the text I checked; no change asked beyond N1 and N2).

## Verdict: pass, conditional on N1

All eight earlier findings are closed or resolved by the ACE's rulings. DIR-37 is carried in R2 with all five
points, no personal name appears outside the repository URL, and the estimate (16 points, units at most 8, cap 21) is
right for T2. The one remaining defect is the broken sentence in G3 (N1), plus the trivial N2. I recommend
acceptance of the approval once N1 is corrected; N2 may be fixed in the same edit.
