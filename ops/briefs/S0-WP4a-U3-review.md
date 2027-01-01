# S0/WP4a-U3: review of the decomposition and the capability map

Unit S0/WP4a-U3 (the decomposition and the capability map). Two fresh architecture reviews and the delivery PM's own
closure check of the first review's items against the final head. Both reviewers were read-only and had no write tool,
so the reports below are their final replies, shortened to findings and checks, with no change of substance.

## Review 1 (head 9768455): RETURN, five blocking push-backs and seven notes

Checks that passed: the capability-map and decomposition tests (36 passed); the rest of the design tests red only for
documents of later units; records check showing only the schema-rule finding then outstanding; ruff; blast zone (two
documents); hygiene. Map facts then: 70 rows, 13 contracts, 27 cells, 31 build units, none twice, S7 and S8 the only
mutual pair.

The key question (no merge, the cap read as concurrency) was classed a defensible reading the ACE must confirm.

Blocking:

- B1: the cost of queueing is said to be counted below and is not; show 10 subsystem PMs against 4 slots, the start
  order in waves, what waits, and the calendar cost or state it unmeasured.
- B2: the root Lean namespace rule (S5) has a consumer (S9's namespace check) and no contract.
- B3: the id scheme's carrier is named as interpretive-runtime, but S2 and S3 are not its consumers.
- B4: the map contradicts the scope on who parses the record and who emits no_result for an unparseable file.
- B5: no row for the as-built documents (D-9), the maintenance roles (D-14) or LeanCert.

Notes: N1 item 2 row says S4 writes projection tools to S5's design (B9 separates them); N2 items 20 and 14 straddle two
subsystems too; N3 say that the limits reach S2 and S7 as request parameters; N4 reword S8's "validation status is read,
never computed"; N5 add an owner list for B1 to B13; N6 "nearly every contract" is 7 of 13, and the merge argument
should say a merge's purpose is the cap; N7 the schemas-and-techniques row has no contract or consumer.

Decisions it put to the ACE: merge or queue; who parses the record; process isolation in S6; attachments in S2 or S5;
item 14's owner and the S9 link.

## The ACE's rulings (register line 119)

Reading B (no forced merges, waves); option (a) for the record file (whichever reader fails to parse emits no_result,
Rust never a status); the sandbox supervisor stays in S6 as a Rust crate in the orchestration runtime; the builder's
placements stand, marked provisional for WP4c; an explicit S5 to S9 contract cell (28 cells).

## Review 2 (head d224a64): PASS, no blocking push-back, eight notes

Gates: the same tests pass (36), records check 0 findings, ruff clean, blast zone two documents. Recomputed: 76
capabilities, 14 contracts, 28 cells, at most one contract per ordered pair, 31 build units each once (Rust 13, Python
9, Lean 9), mutual pairs exactly S7 with S8 and S5 with S9, with phases stated in the map header. Waves table: 10
subsystem PMs, 4 slots, order S2, S5, S1, S7, then S10 and S6, then S4, S3, S9, S8; calendar cost stated unmeasured
with its reason. Boundary owner table defensible; B6 and B10 flagged for the ACE. Hygiene clean.

Notes: N1 stale claim about which pairs share a contract; N2 "waves of four" beside waves of 4, 2, 4; N3 B6 and B10
understate the mission (B11 names B6's enforcement by example; R-16 names a vocabulary review at each gate for B10); N4
the phase basis of the S5 to S9 cell; N5 the export has no routes source; N6 S7 is Rust and reads the library's typed
schema; N7 S1's orchestrator links S6's supervisor crate, a build dependency no contract names; N8 the map header line
for the mcp-surface reads as a range. Limit: the reviewer did not have review 1's text and mapped B1 to B5 onto the five
rulings.

## Closure check by the delivery PM at head 5558bd3 (text-only commit after review 2)

Each item of review 1 against the final documents:

| Item | State at 5558bd3 |
|---|---|
| B1 cost of queueing | closed: the Active PM count section has the waves table, the queue, and the calendar cost stated unmeasured with its reason (decomposition lines 84 to 101) |
| B2 namespace contract | closed: the contract lean-namespace (S5 to S9, phase 1) is in the map, 28 cells |
| B3 id scheme consumers | closed: S1 and S7 are the consumers of the id scheme; S2 takes ids as typed request strings; S3's ids are declaration names (question 3) |
| B4 who emits no_result for an unparseable file | closed in the documents (question 9, the S7 and S8 rows: the failing reader emits it, Rust never a status); the scope text is amended separately on branch S0-scope-WP4a-amend |
| B5 missing rows | closed: the as-built documents, the maintenance roles with the toolchain bump, release preparation and the risk register (S0), LeanCert (S2), the self-contained project export (S7) are rows in the map |
| N1 S4 writes projection tools to S5's design | closed: the phrase is gone from the item 2 row |
| N2 items 20 and 14 | closed: added to the straddle questions |
| N3 limits as request parameters | closed: the limits row says so |
| N4 S8's wording | closed: "taken from the library's output, never computed in S8" |
| N5 B1 to B13 owners | closed: the owner table is in the decomposition (lines 171 to 197) |
| N6 "7 of 13" and the merge purpose | closed: "7 of the 14 contracts"; a merge's purpose here is the cap and independence was weighed |
| N7 schemas-and-techniques row | closed: contract routes, consumer S1 |

Review 2's notes N1 to N8 are folded in at 5558bd3 (N5 and N7 as open questions 17 and 16 for S0/WP4c and U6).

Placements of the two boundaries the mission leaves unnamed, sent to the ACE for confirmation:

- B6 (no back-flow into Lean): owned by S1, as contract enforcement; B11 names the only path from Python into Lean (the
  projection) as its example and gives enforcement to the orchestration runtime.
- B10 (namespaces): owned by S0, as R-16's vocabulary review at each gate; S1 and S5 write the tool descriptions and
  templates.

Open at delivery: the numbering of open questions 16 and 17 sits after 12 and before 13 to 15 (cosmetic, not read by any
test); the attachments and item 2 placements are provisional until S0/WP4c.
