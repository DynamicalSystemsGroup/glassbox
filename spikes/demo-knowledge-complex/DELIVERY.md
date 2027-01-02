# Delivery

What the S0/WP25 knowledge-complex demonstrator delivers: the question it answers, what was built, what was observed, the
generated Lean and its hashes, the checks, the failure-test results, and the points planned against realised. The answer itself
is [LOG.md](LOG.md) (U8 writes it). Everything here is **desk and builder evidence**: it is never counted toward R-30 or the user
tests.

Units still to add their rows: U6 (the three-worlds page), U8 (LOG.md's answer and findings). Their lines below read "to be filled
at merge".

## Deliverables

| Unit | What | Where | Log |
|---|---|---|---|
| U0 | the environment record and two desk observations (the degenerate face; the missing anchor) | `env/env.json`, `env/obs_*.txt`, `env/observations.py` | [LOG.md](LOG.md) |
| U1 | the dispatcher `run.sh`, `env` and `build` targets, the complex and six planted defects, the SHACL, SPARQL, OWL RL and API-versus-raw records | `run.sh`, `env/`, `complex/`, `semweb/` | [LOG.md](LOG.md) |
| U2, U2b | the Lean definitions, three data modules and seven claims, route (a); the gate checks provenance and pins, not only names | `lean/` | [LOG.md](LOG.md), [log/U2b.md](log/U2b.md) |
| U3 | the restricted emitter (RDF to Lean data only) and the agreement check against Lean's own print | `bridge/` | [LOG.md](LOG.md) |
| U9 | the one mount policy every container is started through, and `run.sh hygiene` | `hygiene/` | [log/U9.md](log/U9.md) |
| U4 | one verdict record, four statuses, the trust table as data, stale detection | `status/` | [log/U4.md](log/U4.md) |
| U5 | route (b): one export, independent kernel replay by two checkers, membership, axioms, structure, freshness | `audit/` | [log/U5.md](log/U5.md) |
| U10 | the bridge split, the B13 scan, the `Cx.lean` pin cross-check, five carried findings | `bridge/`, `hygiene/` | [log/U10.md](log/U10.md) |
| U7 | the failure runner (`run.sh failures`), `run.sh all`, the container label (F6), this file | `failures/`, `hygiene/` | [log/U7.md](log/U7.md) |
| U6 | the three-worlds page | to be filled at merge | |
| U8 | LOG.md's answer and findings | to be filled at merge | |

## Observations

- The degenerate face (three distinct edges over two vertices) **conforms** under the library's packaged shapes (SHACL, RDFS
  inference), and Lean refutes it (`¬ WellFormed`; the boundary operator applied twice is not zero, mod 2). The two worlds differ on
  this complex, and the verdict record and the trust table show both.
- A graph with no `kc:Complex` node, or the empty graph, **conforms** with nothing targeted. The record says `0 complexes targeted`
  and the shape status reads "no result", never "conforms".
- The open triangle, the mistyped edge and the dangling boundary do not conform, and the record names the shape. The emitter
  refuses the mistyped edge and the dangling boundary, naming `e5` and `e9`. OWL RL neither refuses nor re-types the mistyped edge
  (no message; `e5` stays a vertex).
- The API route and the raw route agree on the status for all seven graphs; they differ on the empty graph (the API cannot hold
  one). The library surprises found (for example an edge typed as a vertex class is accepted at write time, and the audit's parsed
  violations carry no element or constraint) are recorded in [LOG.md](LOG.md), handed to their owner and not fixed here.
- Route (b) replays the export with two independent checkers and accepts the seven claims; a planted forged `.olean` that route (a)
  accepts is rejected by both replays ([log/U5.md](log/U5.md)).

## The generated Lean and its hashes (SHA-256)

Written by the emitter from the Turtle and read back by the agreement check; the hand-written files are pinned by the gate.

| File | SHA-256 | Kind |
|---|---|---|
| `complex/out/clean.ttl` | `91cfaf947ff9bbda3c4f92125fa508c45fc0e81954fda4953ee0f757b0e28af5` | the complex |
| `lean/KC/Data/Clean.lean` | `843f212afee40b07df5e44830071fad7ea5f23eb9761405012ac4fad9c83459e` | generated |
| `lean/KC/Data/OpenTriangle.lean` | `548b6fd48733eb0f3f3fb6bb556c4b06120ccf3ed7a145d608758620186962f5` | generated |
| `lean/KC/Data/Degenerate.lean` | `5484112dc01a8b086a75a395db1a9fa78f0d187a679cfec7ac1b30add286fc3d` | generated |
| `lean/KC/Cx.lean` | `a116c28f1b8331f45a525b180139cfe8c468351f8ed10c641fde24520824ebfa` | hand-written, pinned |
| `lean/KC/Basic.lean` | `3d7761d70591a15415c38f6aceae80d8543b366b609587d17336062daadc2c41` | hand-written, pinned |
| `lean/KC/Claims.lean` | `d82131ead7f6036a36e7fece4eddca8563fa3c08bd2fad6704b820be031c1d14` | hand-written (the seven claims) |
| `uv.lock` | `d5f4779208a0144570f5864cfc41f58519863a8c911f72bbc30b11277f473d14` | the lock |

The defect complexes (`complex/out/defects/`): open_triangle `438763586e9d...`, degenerate `878de95e446d...`, mistyped_edge
`bdaeefaf5dff...`, dangling_boundary `d6afcde7486f...`, vacuous_no_complex `9009d63477bf...`, vacuous_empty `01ba4719c80b...`
(full hashes and each recorded edit: `complex/out/defects.json`). The data modules are not hash-pinned (F7).

## The checks

`run.sh all` reruns these in order, each with its rc, and stops at the first non-zero. Until F12 is fixed, `run.sh failures` exits 1
(row 7 is partly caught), so `run.sh all` stops at `failures` and prints that it exited non-zero and that its output says why; every
command before it exits 0.

| Command | What it checks |
|---|---|
| `run.sh env` | the image id, the read-only Mathlib volume, no network, the lock hashes, the tool versions |
| `run.sh build` | the complex and the six defects, byte for byte the same across runs |
| `run.sh semweb` | SHACL, SPARQL, OWL RL and API-versus-raw records |
| `run.sh lean` | route (a): seven claims, each with the statement the harness owns, provenance, pins, axioms |
| `run.sh bridge` | the emitter, the agreement check (three complexes agree), the four unsupported cases |
| `run.sh audit` | route (b): export, replay by two checkers, all seven claims accepted |
| `run.sh status` | the verdict record and the four statuses: formal accepted (route a), export replay accepted (route b), shape conforms, same complex agrees |
| `run.sh views` | skipped when absent (U6) |
| `run.sh failures` | the nine failure tests, below |
| `run.sh hygiene` | in the zone, no `src/` path, no container of this package left, no host path or vendor name, launches go through the policy |

The spike's own suites: `pytest spikes/demo-knowledge-complex/tests spikes/demo-knowledge-complex/audit/tests`; the Lean plants in
`lean/test_lean.sh`, the audit plants in `audit/test_audit.sh`, the environment plants in `env/test_env.sh` (containers).

## The failure tests (R12), the runner's table

**Result: `failures: 8 of 9 rows caught, 1 partly caught (row 7); row 10 not triggered`. `run.sh failures` exits non-zero for this
reason, and so does `run.sh all`, which stops there (its last commands, `hygiene` among them, are not reached in that run).** A row
that expects two observations and sees one is never counted caught.

`run.sh failures`: each defect is injected into a scratch copy, never the committed tree, and shown red with the defect and green
without; a row is caught only if the two differ. Rows 1 and 4 read the capture of the last `run.sh lean`, bound to the module by
hash; row 6 runs a real Lean print in a container; row 9's audit half uses U5's small-export builder. [log/U7.md](log/U7.md) gives
the evidence per row.

| Row | Defect | Expected | Observed with the defect | Result |
|---|---|---|---|---|
| 1 | open triangle | SHACL does not conform; `WellFormed` refuted | does not conform (FaceShape); `open_triangle_not_wellFormed` accepted, hash-bound | caught |
| 2 | mistyped edge | does not conform; emitter unsupported; OWL recorded | does not conform (FaceShape); unsupported `e5`; OWL RL: no message, `e5` stays a vertex | caught |
| 3 | dangling boundary | does not conform (closure); emitter refuses naming `e9`; not established, not refuted | ComplexShape and FaceShape; refuses `e9`, no file; same complex not established | caught |
| 4 | degenerate triangle | SHACL conforms, Lean refutes; a difference is shown | conforms; `degenerate_not_wellFormed` accepted; the worlds differ; trust rows `shacl-1`, `shacl-7` hold | caught |
| 5 | vacuous conformance (no complex node; empty graph) | conforms with 0 targeted; shape status no result; same complex not established | both: 0 complexes targeted, shape status no result, same complex not established | caught |
| 6 | bridge drift (RDF changed; Lean changed) | not established, naming the element | both: not established, naming `e5` | caught |
| 7 | provenance mismatch (complex hash, shapes hash, library version) | validation fails; status stale | partly caught: validation fails, staleness not detected (library version); stale for the two hashes (F12) | partly caught |
| 8 | checker crash or timeout | no result with its cause | pyshacl raising, a crash, a kill (exit 137), a timeout: all no result with the cause | caught |
| 9 | export without the claim declaration | not covered; replay not established | audit not established, claim on route (a); replay status not established | caught |
| 10 | a planted tenth, not injected | not triggered | nothing differs | not triggered |

The trust-reviewer's own tenth defect (R12's validation) is not yet added.

## Points: planned against realised

| Unit | Planned | Realised |
|---|---|---|
| U0 | 2 | 2 |
| U1 | 4 | about 6 |
| U2 | 3 | about 6.5 |
| U3 | 3 | about 8 |
| U2b | 2 | about 3 |
| U9 | 3 | about 5 |
| U4 | 8 | about 7.5 |
| U5 | 7 | about 8.5 |
| U10 | 5 | about 4.5 |
| U6 | to be filled at merge | to be filled at merge |
| U7 | to be filled at merge | to be filled at merge |
| U8 | to be filled at merge | to be filled at merge |

Basis of the planned column, with a total for each basis (no single figure stands alone):

| Basis | Units | Planned |
|---|---|---|
| The SCOPE plan | U0 2, U1 4, U2 3, U3 3, U2b 2, U9 3 | 17 |
| The SCOPE plan, U4 and U5 as first planned | U4 4, U5 3 | 7 |
| The Revision 2 re-split (WP25b) | U4 8, U5 7, U10 5 | 20 |

So through U10: 24 on the original plan (17 + 7; U10 did not exist then) and 37 on the Revision 2 plan (17 + 20). Realised through U10:
about 51. Realised figures are the units' own estimates, not measurements.

## Limits of the evidence

- The wait before a Lean container is fail closed: if `docker ps` cannot be run, exits non-zero or gives anything but container
  ids, the rows that need a container read `could not run` with the cause (it was fail open in the first version; tested with a stub
  `docker` that exits non-zero).
- Row 8's "Lean killed at its cap" is a stub checker that exits 137, not a real Lean kill. It shows that a checker that dies gives
  "no result" with its cause; it does not show Lean's own time-limit path.
- Hygiene no longer sees a leftover `glassbox-kc-` container that does not carry this package's label. Only the launch policy
  starts containers, and the static launch-site scan backs that, so the risk is low but real (F6).
- Rows 1 and 4 read the last `run.sh lean` capture (hash-bound), not a fresh Lean run; row 9's audit half is a small-export
  builder, not a container.

## How to run it

From the repository root, `spikes/demo-knowledge-complex/run.sh <target>` (Python only through `uv` and the spike's own lock;
containers are named `glassbox-`, run `--rm` and are labelled with the package and a run id):

- `run.sh all`: every command below in order, each with its rc, stopping at the first non-zero exit.
- `run.sh env`, `build`, `semweb`, `lean`, `bridge`, `audit` (`--reexport` to export again), `status`, `failures`, `hygiene [BASE]`.
- `run.sh` with no target lists the targets found.

Lean-heavy steps run one at a time and wait while any `glassbox-kc-` container is running. `audit/report.json`,
`lean/captures/results.json` and `status/out/verdict.json` change on every run (per-stage seconds); restore them if the run is not
meant to be committed.

## Findings

Each links to the log that holds the reproduction. None is filed upstream from this package.

- F1, the image is not pinned by the launch policy: [log/U10.md](log/U10.md#f1-the-image-is-not-pinned-by-the-policy)
- F2, the targets `/`, `/proc`, `/sys` and duplicate targets are not refused: [log/U10.md](log/U10.md#f2-root-proc-sys-and-duplicate-mount-targets-are-not-refused)
- F3, no isolated test of the policy answer's NUL terminator (v17): [log/U10.md](log/U10.md#f3-no-isolated-test-of-the-policy-answers-nul-terminator-mutant-v17)
- F4, `KC_POLICY_PLACES_ROOT` is unrecorded and unconfined: [log/U10.md](log/U10.md#f4-kc_policy_places_root-is-unrecorded-and-unconfined)
- F5, a symlinked scratch marker has no test (a2): [log/U10.md](log/U10.md#f5-a-marker-that-is-a-symlink-mutant-a2)
- F6, `run.sh hygiene`'s leftover-container check counted every running `glassbox-kc-` container, including other runs in
  progress, so it failed whenever parallel work ran a container. **Fixed in U7**: the launch policy labels every container it
  starts with `glassbox.package=demo-knowledge-complex` and a run id it makes, and hygiene counts only containers carrying this
  package's label; a foreign `glassbox-` container keeps it clean and a planted labelled leftover fails it. Cost: hygiene no
  longer sees a leftover `glassbox-kc-` container without this package's label (low risk, real):
  [log/U7.md](log/U7.md#f6-the-container-label)
- F7, U5: the data modules (`lean/KC/Data/*.lean`) are not hash-pinned. They are code, and the trusted reference compiles them
  too, so a compromised data module could forge both exports consistently. **A product requirement: hash-pin the data modules to
  the emitter's output.** [log/U5.md](log/U5.md#trust-review-round-d424546-what-landed) (item 5)
- F8, U5: a linked `KC` root is not refused (`symlinks_under` never tests `KC` itself):
  [log/U5.md](log/U5.md#finding-reviewers-residual-not-fixed-a-linked-kc-root)
- F9, U4: the shape status takes the first `clean` entry if a record repeats it:
  [log/U7.md](log/U7.md#f9-the-shape-status-takes-the-first-clean-entry-of-a-repeated-record)
- F10, U4: the same-complex status does not check the bridge's harness hashes:
  [log/U7.md](log/U7.md#f10-the-same-complex-status-does-not-check-the-bridges-harness-hashes)
- F11, U2b, done (A1): the pin override is confined to a test scratch copy and recorded (`pin_overridden`), and a run that used it is
  not ok: [log/U2b.md](log/U2b.md#review-follow-up-same-unit)
- F12, U7: staleness must key on the library version; R12 row 7 is partly caught (validation fails, the status does not go stale):
  [log/U7.md](log/U7.md#f12-the-shape-status-does-not-go-stale-on-a-library-version)
- F13, U7 (the trust reviewer's tenth defect): a vertex with a boundary (`v1 kc:boundedBy v2`). SHACL conforms (the reviewer's
  reading); only the emitter refuses it (`Unsupported vertex_with_boundary`, the same code as the mistyped edge in row 2). The Lean
  side **rejects the case by construction, not by a `WellFormed` proof**: `KC/Cx.lean` gives a vertex no boundary at all, a complex
  is only `V : Nat` (line 15) with `ends : Fin E → Fin 2 → Fin V` (line 18) and `faces : Fin F → Fin 3 → Fin E` (line 19), so
  `v1` bounded by `v2` cannot be written, and no Lean result was captured for it (none is claimed). The evidence is the type plus
  the emitter's refusal. Shape coverage is not complex well-formedness; S6 should note that. The ACE decides at acceptance whether
  to file it upstream. The runner stays at nine rows plus row 10.
