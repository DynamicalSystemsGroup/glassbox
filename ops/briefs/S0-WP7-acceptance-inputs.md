# S0/WP7 acceptance inputs

Companion to the draft delivery record in ops/records/S0/WP7.yaml, for the ACE. Facts from the files, marked READ (a file or
log says it) or RUN (this unit ran it, 2027-01-02, on the tree of origin/dev at d569b7a). No verdict. Where the files do not
say, this note says "not recorded".

## a. Realised against the estimate

**The scope's points.** U1 2, U2 3, U3 2, U4 3, U5 3, U6 4, U7 3. The units table sums to 20 (RUN: 2+3+2+3+3+4+3), and so do
the team lines of the front matter (5 + 9 + 3 + 3). The scale step is 21 (the plan's `est` and the cap). The 18 that still
appears is the first approved figure: the approval (register line 116) says "18 points by units, estimate 21" and 36 across
the three packages, and the plan's purpose text for S0/WP7 still says 18 and 36. R8 raised U6 from 2 to 4 (register line 143;
the audit at line 159 checks 18 to 20), so the scope now says 20, and 38 across the three packages. The scope file, read as it
stands, is consistent at 20; plan.yaml and the approval line are at 18.

**The points realised.** Not recorded as effort. The worklog had no line for S0/WP7 or any of its units while they ran; the
delivery PM appended the package's lifecycle lines, a planned, started and done line per unit, and a `delivered` line late
(27 lines, marked as appended late), carrying the scope points: `realized` is null on every unit and 20 on `delivered`. The
worklog's estimate scale has no 4, so U6 is recorded at 5 with the scope's 4 in its note. The unit logs record no agent hours (LOG.md says so). What the files do give is timing,
from commits (READ from `git log`, committer times in UTC; effort is not recorded): approved 2027-01-01T03:08Z (line 116);
first unit commit 08:09Z; merges U1 14:00Z, U3 14:33Z, U2 20:09Z (two merges), U4 20:30Z, U6 07:46Z and U5 07:59Z on
2027-01-02, U7 10:38Z; about 26.5 hours of wall clock from the first commit to the last merge. The scope's own guess was
about 10 agent hours (0.5 hours a point), on a critical path of about 11.

| unit | points (scope) | realised (worklog) | non-merge commits with its subject | review rounds on record |
|---|---|---|---|---|
| U1 image and cache | 2 | not recorded | 19 | not recorded; no brief; the log says four phrasing gaps were "found by review" |
| U2 server, transport | 3 | not recorded | 12 | not recorded; one trust and code review, then a hardening round (commits 41d891d to d634604); two merges; no brief |
| U3 REPL pool | 2 | not recorded | 3 | one review, passed at 026ccd9 with no blocker (pool log); no brief |
| U4 Lean emitter | 3 | not recorded | 7 | at least three rounds: the trust review of e332a74, round 2, a second trust pass, round 3; the ACE's call on P2 (line 162); no brief |
| U5 worker, reflection | 3 | not recorded | 8 | 4 rounds (brief): three returns (the third on one blocker), then pass; a reviewer and a trust reviewer |
| U6 real claim, R8 | 4 | not recorded | 18 | 3 rounds (brief): sent back by the delivery PM, then two fix rounds; the last accepted by the ACE without re-review |
| U7 log, findings, rows | 3 | not recorded | 10 | 4 rounds (brief): a not-clean first report, a fix round, a trust return on one blocker, a documentation return |

**The cause of each overrun, as the files give it.** There is no recorded estimate-versus-actual per unit to overrun, so
"overrun" here means the rounds and events the files name.

- **U1, the image and the Mathlib cache.** The files name: the binary downloads needed the ACE's approval (OD-34 approved
  them on 2027-01-01, standup 19), so the fetch steps waited; elan v4.1.2 publishes no checksum file and moved to v4.5.0 by
  the ACE's ruling; the steps could not run in the order the scripts gave (the image-build gate needed the manifest that only
  cache-get makes; fixed in ba10ea9); the image is 4.94 GB and the cache volume 7.787 GB; the image build took 2 min 49 s and
  the cache fetch about 2 minutes (105 s, then 44 s, unexplained). How much of U1's span was waiting for the approval:
  not recorded.
- **U4, the emitter.** From the unit log: two trust rounds found holes (a `sorry` dropped inside a
  constructor, a crash read as `failed`, the claim file as code, P2), and the host load of 16 to 30 slowed one planted-claims
  run to about 16 minutes against 5 min 21 s.
- **U5, four rounds (review report).** Round 1: vacuous passes on an empty plant glob in three steps, the B9 scan not reading
  `__init__.py`, the no-model scan dropping exec and eval, a name-prefix rule in the reflection, a walk that passed with one
  reply of 14, no pytest suite so the mutation tool refused. Round 2: a walk that read only 0.3 s after the last answer,
  subpackage directories missed, aliased imports, instance elision by name prefix; 22 of 29 mutants killed. Round 3: a 2 s
  quiet period still let a late frame after EOF pass by timing. Round 4 passed. The cause the report gives in each round is
  a check that could pass without doing its job; a cap by the ACE stopped further coding after round 4.
- **U6, three rounds and R8.** The step's R8 text needed a breach self-test and the mount and host-unchanged checks that the
  first build lacked (round 1, sent back); a prelude claim could bypass the statement binding, the results write followed a
  symlink, the "changes nothing on the host" lines overstated (round 2); the Init-only rule refused every real-number
  statement, so a passing bound step meant nothing for reals (round 3). R8 itself took the unit from 2 to 4 points by the
  scope revision (line 143). Two plants were added by the ACE (symlink and special-file escape, statement rewrite).
- **U7, four rounds and a widened blast zone.** Round 1: three of the skeleton's own steps exited non-zero on a clean
  checkout (`no-status-parse`, `real-claim`, `env-check`); cause as the report states it: the merge gate does not run a
  spike's own steps, and nobody had run `run.sh all` on the merged tree when U5 and U6 landed. The delivery PM widened U7's
  blast zone to exactly the files involved. One hit was code (a reply field compared with a word) and went to the ACE, who
  ruled (c), an allow-list. Round 3 a trust blocker on two unpinned refusals; round 4 documentation only.
- **The VM resize.** On 2027-01-01 at 22:43 on the host clock the ACE restarted the container runtime with 6 CPUs and
  20,928,319,488 bytes (from 4 CPUs and 8 GiB); U6's container, started 17 seconds earlier, was killed (exit 143) and
  recreated and its last container step rerun. Images and volumes survived. Cost in hours: not recorded. Effect on the
  data: the figures of U1 to U4 and those of U5 to U7 are not comparable (LOG.md, F36).

## b. The rows by verdict

RUN: `run.sh rows` rc 0; the file is docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml, 28 rows.

**holds (13, every one a planted case):** LD1-passthrough, LD1-no-status-parse, LD1-faults, LD1-floor-items,
LD1-export-check, LD1-library-location, LD2-reflection-derivation, LD2-reflection-no-model, LD2-reflection-separation,
LD2-reflection-unconfirmed, B3-server-passthrough, EXT-REPL, EXT-CONTAINER.

**contradicted (1):** LD1-failed-vs-open (E27; reopens LD1's wording for a falsified claim).

**not exercised (14),** with the package the row's own reason text names:

| row | carried by |
|---|---|
| LD2-confirm | S0/WP7c |
| B5-caller | S0/WP7c |
| LD3 | S0/WP7c |
| MODULE-MANIFEST | S0/WP7c |
| B8-module-runtime | S0/WP7c |
| EXT-BEAM | S0/WP7c (its benchmark drives Lean Beam) |
| EXT-GIT | S0/WP7c (sessions and the fetch) |
| LD2-view-integrity | S0/WP7b (by the ACE's ruling, whatever that package's file says) |
| EXT-LOOGLE | S0/WP7b |
| EXT-CLIENT-MATRIX | S0/WP7b |
| B13-beyond-planted | none (only the six planted kinds were run) |
| B6-reflected-object-into-proof | none (the round trip candidate was not built) |
| EXT-MCP | none (the official Rust SDK, the pinned revision and a second connection were not used) |
| EXT-LANGUAGE-SERVER | none (no unit used it) |

Counts by carrier: S0/WP7c 7, S0/WP7b 3, S0/WP4b 0, none 4. No decision of S0/WP4b has landed (landed.yaml is empty), so no
row is owed for one and none is carried to it.

## c. The open findings that reopen a decision, or bear on one

Read: docs/design/skeleton-findings.md (F01 to F37) and LOG.md. "Reopening" means the finding or its row says so; everything
else is an input. Only F12 is a reopening. S0/WP4a's module manifest and LD3 are touched by no finding (F26: not exercised).

| finding | decision it bears on | what it says | kind |
|---|---|---|---|
| F12 (row LD1-failed-vs-open, E27) | LD1: the status for a falsified claim, and a Lean error read as open or failed; S0/WP4b's pool (can the in-process form be a status source) | the same claim reads `failed` in the separate process and under the emitter and `open` with a sorry floor item in the worker's own process, because the REPL snapshot keeps the recovered error | REOPENING (the finding says "reopens LD1 through change control after acceptance, the ACE routes it") |
| F13 | LD1 open point 19 (where the library runs) | the separate process costs about 0.5 s more on the small shapes and 2.2 s on the real claim; the reply channel was `reached` in the worker's process and `blocked` in the separate one, on v4.37.0 only, not a proof | input (the ACE's ruling keeps the separate process the default) |
| F10 | LD1's typed fields | the emitter had to carry Lean's messages whole, the presence of the declaration in the export, a detail on a floor item and a concerns on `no_result`, none listed in LD1 | input (LD1's list is incomplete; the text does not say reopen) |
| F11 | LD1's status set and wording | a claim on an axiom, `native_decide` or a `partial def` reads `proved` with the floor item beside it, and the set has no conditional member; proposes a status member or always showing floor items | input (a proposed change to LD1's presentation) |
| F08 | LD1 (no `unknown`, relay only) | no status was computed or mapped by Rust or Python and no fault read as a status, for planted cases; LD1 has no `unknown` variant and none was rendered | input (supports LD1) |
| F09 | LD1 and S0/WPn+1a's tool reply | the reply carries no provenance between Lean's part and the worker's part, so "Lean alone computes status" rests on the client | input |
| F20 | LD1's validation status, R-42 | every worker reply carries `unconfirmed`; the server's envelope was not walked | input |
| F14 | S2's trust core, LD1 | the emitter does not bind a status to the statement the drafter meant; binding needs a harness-built `Expr` and a named module list | input |
| F17 and register line 162 (P2) | S2's trust core and sandbox | claim code runs at elaboration: a forged .olean reads `proved`; three known trust holes stand; the ACE's call says the guarantee cannot rest on the claim's own process | input (already an ACE call, and it blocks any shipped path that runs the emitter) |
| F15, F16 | LD1's export route, S2, S0/WP10 | the route is the dominant cost of a status path (45 s to 8 min, flags matter); `lake check` needs `bwrap` and the image has none, so the route ran unsandboxed | input |
| F18, F19 | LD1's floor items, S2 | `native_decide` is detected by a generated name, brittle across versions; floor items are bounded by module roots (`Init`, `Std`, `Lean` never reported) | input |
| F28 | S2's sandbox, S0/WP10 | copy-out must refuse special files and create its own temporary name | input |
| F01, F02 | S0/WP4b's transport and request-id rule | framed JSON over pipes with request ids drops late and duplicate replies; the REPL's wire has no id, so the rule holds by kill-and-replace for the REPL half | input |
| F03 | S0/WP4b's pool keys and recycling | one REPL on a Mathlib header is about 3 GB (PSS 2.7 GB); three on one header about 3 GB together; start times did not reproduce within 25 percent | input |
| F04 | S0/WP4b's cancellation; external-interface list (MCP, REPL) | the REPL has no cancel, so a cancel is a kill and costs the import (2 to 3.5 s); a cancelled call is answered where MCP says not to | input |
| F05, F24 | S0/WP4b's reflection representation | the reflection needed the elaborated type, carriers, binder dependence and instance-implicit flags from Lean; the export is 15 to 78 MB and no statement-only export flag was found; the form is not rebuildable | input |
| F06, F07 | S0/WP4b's shared cache and session lease | cache fetched not built (9,211 files, 7.787 GB, image 4.94 GB); lease and a mismatched toolchain not exercised | input |
| F21, F22, F23 | LD2's reflection half, S5's reflection contract | written and implicit casts cannot be told apart from the artefact; the blind spots (local instance, user `Real`, alias carriers); `trivial-conclusion` catches only a literal `True` | input |
| F25 | B9, LD2 | B9 and no-model are scans of what is written, not boundaries | input |
| F27 | S0/WP10 (the image has no Python) | the product image must carry a pinned Python at build time, with `uv` and a locked worker project; the reflection ran on the host | input (an image requirement) |
| F35 | S10's running skeleton, S0/WPn+1a | the chain was never run as one; the server was not wired to the emitter or the worker | input |

## d. Known limits to read first

- **The time box was not checked.** The unit logs record no agent hours; no worklog line exists for any unit; so whether
  either 4-hour spike box was passed by half is not known. (The scope was written against `spike_hours` 4; ops/limits.yaml now
  reads 8.)
- **Mutation of Lean and shell units was not done.** The org mutation tool needs a pytest project; it refused lean-real
  and cannot guard check_rows.py (F30, F37). Planted inputs stand in, by the ACE's ruling; for the Python reply checker the
  tool killed 7 of 7 of the builder's mutants after the fix round (10 of 14 of the trust reviewer's before it).
- **The image has no Python.** The reflection ran on the host, under a network-denying sandbox with a uv-managed
  interpreter; "in the container with the network disabled" is not exercised (F27; an S0/WP10 requirement).
- **B6 is not exercised** (no reflected object feeds a proof; the reflection round trip was not built), and the trust
  reviewer's required reading of that row was therefore not needed and not made.
- **The MCP chain never ran end to end** (F35): the smoke claim went through the emitter, the server ran over stand-ins, the
  worker over exports. The byte-for-byte passthrough is shown for stand-ins only.
- **The claim file is code** (P2, register line 162): three known trust holes stand (HoleForge, HoleSkipKernel,
  HoleForgeReply); a forged .olean reads `proved`. The spike records it; it blocks any shipped path that runs the emitter.
- **The attempts' `blocked` holds only for v4.37.0** and is not a proof; the planted library that catches the reply-channel
  forgery was not built.
- **The worklog was empty for S0/WP7 until the delivery PM appended lines late** (effort hours were never recorded), and no
  reviewer has made the acceptance-time readings; the trust reviewer's R8 scope reads are recorded in the register only (audit
  line 159).
- **CI on the tip** (run 53286396325) was pending when read, and CI runs none of the spike's steps; U1's and U3's merges were
  red in the window of alarm A-S0-3 (read from the standup, not confirmed in the job logs).
