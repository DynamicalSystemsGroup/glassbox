# S0/WP4a-U4 review (the logical decisions LD1 to LD3)

Four fresh trust reviews in passes (`docs/design/logical-decisions.md`, one file). The reviewers had no write tool; their
replies are summarised here by the delivery PM. Each return went back to the same builder; the last pass is the
verdict, under the ACE's rule that a phrasing gap a fixed-verb regex cannot close at the third pass is recorded as a
known limit and starts no further round.

## Pass 1 (bc2006f): returned, nine blockers P1 to P9 and notes N1 to N11

The worker and the library share a process (a status written by "the worker"); a reader's file selection and hash flag
could change a validation status; choosing among replies; forgery of the typed output by checked code; R-42 had no
requirement or test; "stored as issued" holds at write time only and `verify` re-derives the artefact hash, not the
reflection text; who called `confirm` is not in git history; the quoted-string rule against the tests' loader; the
MCP routing claim was overbroad. Fixed at b8a40a6.

## Pass 2 (02d6e39, after the ACE's audit-floor call, register line 120): returned, seven blockers R2-1 to R2-7

The audit floor never said what a status and the audit positively rest on, who runs the export route, or what "clean"
is; overclaims about the three open Lean issues (what their reporters tested, what they say about the export route);
a guarantee contradicting a non-guarantee; the Rust reader selecting files and setting a hash flag; a record
`no_result` against the Lean status; a fixture that did not exist; no reopen conditions. The ACE ruled the positive
basis as the typed `export_check` (register line 121). Fixed at a5596ce.

## Pass 3 (a5596ce): returned, four blockers B1 to B4 and seven known limits

A false sentence about who says the route is unaffected (17623's reporter did not run it); the caption conditional on
a label value was itself a Rust judgement (ruled: the surface shows `export_check` as emitted and the library emits
the caption); `accepted` had no definition (ruled: the route ended without rejecting and every declaration of the level
is present in the checked export, which is what catches the 17691 case); the fixture list. The ACE confirmed the three
rulings, and the value before the route has run (`no_result`, cause "not run"). Fixed at 28a9bfb.

## Pass 4 (28a9bfb): closing check, two small blockers

The closed `no_result` cause list lacked "not run" and "untrusted channel"; "any stored record requires `accepted`"
contradicted "stored as issued, at write time" (the enforcement is `verify`, later). Fixed at 520bf8d and checked by the
delivery PM against the diff (one file, LD tests 54 passed, records check 0 findings, no other gate change).

## Carried

- Known limits recorded in the document: the verified-by regex tests prove form only; no negative test yet covers the
  caption being library-emitted, a surface never filling in `export_check`, or the interactive "not run" case (a
  follow-up to the U2 tests); 17089's rejection by the route rests on the non-standard-axiom policy or a crash of the
  `nanoda` checker that the record does not count as independent; interactive `proved` rests on the library's read of
  the environment, which issue 17623 shows can hold names of failed declarations.
- 22 open points in the document: the ones that need the ACE (R-42 against `no_result`, "computed" against R-4,
  what `verify` re-derives, a Confirm at another level, MG3's residual risk, where the library runs, several or stale
  Confirms in one slice, the quoted-string rule, whether `export_check` is a required schema field) go to the ACE
  with the unit's merge; points 4, 5, 6, 9 and 10 are the named contracts' own.
- B1, B7, B11, B13 and R-42 answered yes in the last full read, with one quoted line each.
