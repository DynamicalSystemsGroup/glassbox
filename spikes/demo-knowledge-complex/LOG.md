# S0/WP25 LOG: what does the shape check, and what does the proof say?

Append-only from here. U0 (researcher), 2027-01-01.

## U0: environment, lock, two desk observations

### Environment (R1), read in this unit

| Item | Found | Source |
|---|---|---|
| Image | `glassbox-skeleton`, id `sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6`, arm64; equals the pin. RepoDigests is empty (local image), so the id is the pin | `docker image inspect`, exit 0 |
| Container | `uname -m` aarch64; Lean 4.37.0 (commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d); Lake 5.0.0 | one run, `--network none --pull never`, volume `:ro`, exit 0 |
| Volume mount | `/cache` is `ro` in `/proc/mounts`; it holds `project/` (with a `lake-manifest.json`) and `cache-get.out` | same run |
| Mathlib rev | b19a33db3379b26e9dd8e640ee93c4f0548fca0a is the pin. **Not read from the volume in this unit**: the one allowed run did not print the manifest. It is recorded in the repository's walking-skeleton manifest and the WP23 log. U1 or the run.sh `env` target must read it | gap |
| `leanchecker` | present, `/opt/elan/bin/leanchecker` (an elan shim) | same run |
| Export tool | no `lean4export` or `lean4lean` on PATH. Whether `leanexport` is in the toolchain bin (WP23 log says yes) was **not probed** here | gap |

Load at the start of the run: 24.92 (threshold 25). Full record: `env/env.json`.

### Lock

`UV_PYTHON_PREFERENCE=only-managed uv lock`, exit 0, CPython 3.13.11 (uv-managed), uv 0.9.18. `uv.lock` sha256
`b28a0ef0fc40db5918ed1969c7e3da955df4fe1e1e7a2ef1d3d32f68d445418d`; `pyproject.toml` sha256
`795c1e1fd610d02b0fd955cac9f2e0fb8d0a0ca782cc14b697e18b359295e80b`. Versions: knowledgecomplex 0.2.0, rdflib 7.6.0,
pyshacl 0.40.2, owlrl 7.6.2, pandas 3.1.2, pyyaml 6.0.5, numpy 2.6.0 (brought in by pandas; not an optional extra), plus
html5rdf 1.2.1, packaging 26.4, prettytable 3.19.0, pyparsing 3.3.4, python-dateutil 4.0.0, tzdata 2026.6, wcwidth 0.9.7.
The lock names arm64 wheels (macosx arm64, manylinux aarch64). The runs below used `uv run --frozen --offline` after a
`uv sync --frozen` that fetched wheels once. Note `knowledgecomplex` 0.2.0 is newer than the 0.1.0 in the local reference
checkout; the packaged shapes used here are 0.2.0's.

### Observation (a): the degenerate face: REPRODUCED

Built with the library API: vertices `a`, `b`; edges `e1`, `e2`, `e3`, each joining `a` and `b`; one face `f` over
`e1, e2, e3`. Result: `add_face` raised nothing; `verify()` returned; `audit()` said "Verification passed: no
violations"; raw pyshacl conforms on the library's merged shapes and ontology, and on the packaged `kc_core_shapes.ttl` with
`kc_core.ttl` (inference rdfs). SPARQL on the graph: the face has 3 boundary edges and only 2 distinct vertices on them.
Evidence `env/obs_a_degenerate_face.txt`, sha256 `7f35d7c91eac90c22b2789025761d18a528c48c7c4d416be7f382201e682763f`
(identical on a repeat run).

It shows: the shapes accept a face that is not a triangle (its boundary edges close over 2 vertices, not 3). It does not
show the mod 2 claim, which is arithmetic not run here: with each edge's boundary `a+b`, the boundary of the face's
boundary is `3(a+b) = a+b`, not 0. The same file by the library API and by raw pyshacl agree, so this run found no
API-versus-raw difference for this case.

### Observation (b): the missing anchor: REPRODUCED

Graph of the library's own complex (two vertices, one edge) with every triple of the `kc:Complex` node removed: 0
`kc:Complex` nodes, conforms under both shape sets. The empty data graph: conforms under both. Control: with the
`kc:Complex` node present and vertex `a` dropped from `kc:hasElement`, both shape sets report the closure violation
("Complex is not closed under the boundary operator ..."). So the closure constraint fires when the anchor exists and
does not when it is absent. Evidence `env/obs_b_missing_anchor.txt`, sha256
`e561e1990ef64035efeb1c1d359b0948d73a6762b40df6cf99b43c89c7444982`.

It shows: "conforms" on a graph with no `kc:Complex` node means only that nothing was targeted there. It does not show
that the library's own `KnowledgeComplex` ever produces such a graph (it creates the node on construction); only that a
graph handed to the shapes from elsewhere can lack it.

### Consequence for the scope

Both observations reproduce, so the ACE's ruling does not trigger: the differing-verdicts goal stands and no second witness
is needed. Scripts: `env/observations.py` (sha256 `2d489464fc7347127baccfafefbccd2c53f7d6743b1fe2153ba6e126bb1f685c`).

### Open items for the PM

1. Mathlib rev and the export tool were not read from the container (one run allowed). A second short read is needed, or
   `run.sh env` (R1) does it.
2. The worktree write guard blocked this unit from writing in `demo-knowledge-complex` (it ran from another worktree); the
   files were produced elsewhere and are handed over for placement.

## U1: dispatcher, env target, the complex and its defects, the semantic-web records (python-developer, 2027-01-01)

### What was run (every Python call: `UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project spikes/demo-knowledge-complex ...`)

| Command | Exit | Result |
|---|---|---|
| `UV_PYTHON_PREFERENCE=only-managed uv lock --project spikes/demo-knowledge-complex` (the one step with the network) | 0 | pytest added in a `[dependency-groups] dev`; the optional extras are not added |
| `run.sh env` | 0 | "env: all checks passed" (below) |
| `run.sh build` (twice, the second under `PYTHONHASHSEED=12345`) | 0, 0 | the same Turtle hash both times |
| `run.sh semweb` | 0 | four records written under `semweb/out/` |
| `pytest spikes/demo-knowledge-complex/tests` | 0 | 84 passed (about 142 s) |

Lock after the relock: `uv.lock` sha256 `d5f4779208a0144570f5864cfc41f58519863a8c911f72bbc30b11277f473d14` (was
`b28a0ef0...`); `pyproject.toml` sha256 `7d5b631802f1dddb653341dc9e8cb437e61ae5223e3c5439c27db56007735632`. Packages added to the
lock: pytest 9.2.0, pluggy 1.7.0, iniconfig 2.3.1, pygments 2.21.1, colorama 0.4.6 (Windows only). Nothing else changed;
`knowledgecomplex` stays at 0.2.0. `run.sh env` pins the new lock hash.

### U0's two open gaps, closed by `run.sh env`

1. **Mathlib rev read from the volume.** `/cache/project/lake-manifest.json`, parsed as JSON (the package named `mathlib`), gives
   `b19a33db3379b26e9dd8e640ee93c4f0548fca0a`; the git HEAD of the checkout in the volume gives the same. Equal to the pin.
2. **Export tool.** The toolchain bin (`/opt/elan/toolchains/leanprover--lean4---v4.37.0/bin`) holds: beam-daemon, cadical, clang,
   con-leche, con-ron, lake, ld.lld, lean, lean-beam, lean-beam-mcp, lean4lean, leanc, leanchecker, leanchecker-paranoid,
   **leanexport**, leanir, leanmake, leantar, llvm-ar, nanoda_bin. So `leanexport` is present (WP23's log was right); route (b)
   can run without a download. Only its presence was read here, it was not run.

Other `run.sh env` facts: image id `sha256:8fc5b498...82a6`, architecture arm64 (from `docker image inspect`); `uname -m`
aarch64; Lean 4.37.0 (commit 8ace68f...); `/cache` mounted `ro` and a write probe refused; interfaces inside: `lo` only;
CPython 3.13.11; each of the 23 locked package entries printed with its sdist hash and its arm64 or pure wheel hashes, and the installed
version compared with the locked one (numpy is locked at two versions by Python marker; the installed 2.6.0 is one of them).
The container is named `glassbox-wp25-env-<pid>`, `--rm --pull never --network none`, volume `:ro`, time-bounded (120 s), under a
trap that removes exactly that container; it is not started if the image id is not the pin. Planted failures, each exit 1 with
its named message (`env/test_env.sh`): `digest-mismatch`, `mount-writable`, `network-on`, `arch-mismatch`,
`lean-version-mismatch`, `mathlib-rev-mismatch`, `file-too-large`, and `lock-hash-mismatch` for a lockfile with a line appended,
for one with a package hash digit changed, and for a wrong pin. The wrong-digest plant is made by changing the expected digest
(a second image with another id was not used); the lock plants edit a scratch copy of the real lock.

### The complex and the defects (R2)

`complex/build_complex.py` builds with `SchemaBuilder` (vertex types `concept`, `source`; edge types `relates`, `cites`; face type
`cluster`) and `KnowledgeComplex`, every element added with the write-time check on, and writes canonical Turtle (rdflib's
canonical graph, then its Turtle writer). The Turtle holds the schema (OWL, the library's merge of its core and ours) and the
instance: vertices v1..v4, edges e1={v1,v2} e2={v2,v3} e3={v1,v3} e4={v3,v4} e5={v1,v4}, faces f1={e1,e2,e3} f2={e3,e4,e5}.

- `complex/out/clean.ttl` sha256 `91cfaf947ff9bbda3c4f92125fa508c45fc0e81954fda4953ee0f757b0e28af5`, library 0.2.0, rdflib 7.6.0,
  pyshacl 0.40.2 (`complex/out/build.json`). Same hash across two runs and two hash seeds.
- Counts read by SPARQL from the Turtle: 4 vertices, 5 edges, 2 faces, 1 `kc:Complex` node holding 11 elements; V - E + F = 1.

| Defect | Recorded edit | sha256 |
|---|---|---|
| open_triangle | remove `f2 boundedBy e5`, add `f2 boundedBy e1` | `438763586e9d...` |
| degenerate | add e6, e7 (each over v1, v2) and face f3 = {e1, e6, e7} (13 triples) | `878de95e446d...` |
| mistyped_edge | **chosen: an edge typed as a vertex class.** e5: remove `a demo:cites`, add `a demo:concept`; it keeps its two vertices and stays in f2 | `bdaeefaf5dff...` |
| dangling_boundary | remove `f1 boundedBy e3`, add `f1 boundedBy e9` (e9 has no triples, is not in the complex) | `d6afcde7486f...` |
| vacuous_no_complex | remove the `kc:Complex` node and every triple that mentions it (12 triples) | `9009d63477bf...` |
| vacuous_empty | remove every triple | `01ba4719c80b...` |

Full hashes and the edits as N-Triples: `complex/out/defects.json`. Each defect file differs from the clean one by exactly its
recorded edit (a test compares the ground triples both ways and the blank-node part by count).

### The semantic-web records (R3), all on the packaged shapes

Packaged files read from the installed library and hashed, never copied: `kc_core_shapes.ttl` sha256
`3bd77334afca186c465006940a59a49007757b25da1488fd7fed0e9b9822beae`, `kc_core.ttl` sha256
`61b909ed3e44f7eac3641b251a80ce6a6a3a506d4880c5e52b3a7619225c354a`. pyshacl is called as the library calls it
(`inference="rdfs"`, `abort_on_first=False`, data graph, shapes graph, ontology graph), and the verdict is read from the boolean
and the results graph. A property-shape violation is attributed to the named node shape that owns it (the property shape's
blank-node label changes per run).

| Graph | SHACL status | Violations (focus node, shape, component) | `kc:Complex` nodes targeted |
|---|---|---|---|
| clean | conforms | none | 1 |
| open_triangle | does not conform | f2, FaceShape, SPARQLConstraintComponent | 1 |
| degenerate | **conforms** | none | 1 |
| mistyped_edge | does not conform | f2, FaceShape, ClassConstraintComponent | 1 |
| dangling_boundary | does not conform | f1, FaceShape, ClassConstraintComponent; _complex, ComplexShape, SPARQLConstraintComponent | 1 |
| vacuous_no_complex | conforms | none | 0 |
| vacuous_empty | conforms | none | 0 |

**Witness (a), cited as knowledgecomplex issue 16 (filed upstream by the ACE): the degenerate face conforms.** It is a shapes
result: the packaged shapes accept a face over three distinct edges that all join v1 and v2 (our query shows f3 has six boundary-vertex
slots and only 2 distinct vertices, while f1 and f2 have 3). The Lean refutation of that complex is U2's, not claimed here. Status
of the defect: 0.2.0 behaviour; fixed upstream in PR 17 (issue 16), not yet released. The pin stays at 0.2.0; it is not moved to an
unreleased main.

Witness (b) (no `kc:Complex` node conforms with nothing targeted) reproduces on the defect files: "conforms", 0 targeted.

SPARQL tables (`semweb/out/sparql_tables.json`, clean): the library's `vertices`, `skeleton` (sizes 4, 9, 11), `boundary` and
`coboundary` queries, and our own query listing each face's boundary vertex slots (12 rows, 6 per face, 3 distinct vertices each).
The edge e3 has coboundary {f1, f2}. Counts 4, 5, 2 are also asserted by a test from the Turtle with rdflib directly.

OWL RL (`semweb/out/owl_rl.json`, owlrl 7.6.2, `OWLRL_Semantics`, no axiomatic triples): on the clean graph it adds 273 triples
(95 to 368) and reports no message; on the mistyped-edge graph it adds 272 and reports no message. It does not type the mistyped
e5 as an edge: e5 ends as `demo:concept`, `kc:Vertex`, `kc:Element`, `owl:Thing`; the clean e5 ends as `kc:Edge`, `kc:Element`.
Inference added and nothing was refused, as the scope expected.

Record hashes: `shacl_record.json` `5b7a734a2ee3...`, `sparql_tables.json` `505db36bfd20...`, `owl_rl.json` `c142f588d016...`,
`api_vs_raw.json` `f3b261f250cb...` (`semweb/out/`; `run.sh semweb` regenerates all four byte for byte: a test compares).

### API route against raw route (R4)

Raw route: pyshacl on the Turtle with the packaged shapes. API route: the same graph built with `add_vertex/add_edge/add_face`
(write-time check on), then `KnowledgeComplex.audit()`. `deferred_verification()` was used only where the write-time check refused,
and nowhere else:

| Graph | Write-time check | `deferred_verification` | API audit() | Raw | Same graph in both routes |
|---|---|---|---|---|---|
| clean | accepted | no | conforms | conforms | yes (hash equal) |
| open_triangle | refused at f2 | yes (needed: the write-time check refuses f2) | does not conform | does not conform | yes |
| degenerate | accepted (the library's own write-time check lets it in) | no | conforms | conforms | yes |
| mistyped_edge | refused at f2; **e5 itself was accepted** | yes | does not conform | does not conform | yes |
| dangling_boundary | refused at f1 | yes | does not conform | does not conform | yes |
| vacuous_no_complex | not applicable (`remove_element("_complex")` checks nothing) | no | conforms (0 targeted) | conforms (0 targeted) | yes |
| vacuous_empty | not applicable | no | conforms (1 targeted) | conforms (0 targeted) | **no**: an empty `KnowledgeComplex` still holds the schema and a `kc:Complex` node |

Statuses agree in all seven pairs. Differences recorded as findings, not resolved: (1) vacuous_empty: the API route's graph has
1 `kc:Complex` node targeted, the raw route's has 0 (the API cannot hold an empty graph). (2) detail: `audit()`'s parsed violations
have `element_id` None and an empty `constraint` in every defect case (see surprises), and for dangling_boundary it lists 1
violation where the raw results graph has 2.

### Surprises in the library (reported, not fixed; handed to the ACE)

1. `add_edge(type=<a vertex type>)` is accepted: the Python-side guard checks only that the type is registered, so an edge can be
   typed as a vertex class at write time. The write-time check caught the defect only later, at the face that cites it (f2).
2. `KnowledgeComplex.audit()` returns violations with `element_id` None and `constraint` "" for all three defects here (its
   regex parse of the pyshacl text does not match pyshacl 0.40.2's text); for dangling_boundary it lists one of the two
   violations. The `conforms` boolean is right; the parsed list is not reliable. This package reads the results graph instead.
3. `remove_element("_complex")` removes the `kc:Complex` node and all its `hasElement` links with no check, which is how the
   no-complex graph is reachable through the API.
4. `KnowledgeComplex.load` always re-creates the `kc:Complex` node, so a graph without one cannot be round-tripped through the
   library.
5. The library's SHACL result for a property constraint names an anonymous property shape whose blank-node label differs on every
   run; a record that keeps it is not reproducible. This package names the owning node shape instead.

### Notes for the units that follow

- U3 reads `complex/out/clean.ttl` and `complex/out/defects/*.ttl`, and may re-run `run.sh build` (deterministic).
- U2's matching data: the complex above; mistyped_edge is the Lean-side `unsupported` case for the emitter (e5 has a vertex type).
- `run.sh env` pins the lock hash in `env/steps/env.sh` (`EXPECT_LOCK_SHA256`); a later relock must update it.

### U1 review fix

A reviewer's mutation run found two gaps in the tests; no production code changed.

- m7 (`agree = True` in `semweb/api_vs_raw.py` `compare()`) survived, because all seven real pairs agree. New test in
  `tests/test_api_vs_raw.py` plants a disagreement through the `auditor=` hook (conforms=True on open_triangle) and asserts
  `agree is False`, a finding naming both statuses, and that neither route's status or violations were overwritten.
- m12 (a defect edit applied to the wrong element in `complex/make_defects.py`) could be judged only by reading, since the
  tests that exercise it start run.sh and uv. Two new tests in `tests/test_complex.py` check the recorded edits and the defect
  Turtle against the fixed defect definitions written in the test (open_triangle, degenerate, mistyped_edge,
  dangling_boundary): one on the committed `complex/out`, one on a fresh in-process `make_defects.make()` into a temporary
  directory. The second is the one that sees a wrong-element edit in `make_defects.py`.

## U2: the Lean definitions, data and claims (R5), lean-engineer

### What was built (all under `lean/`)

- Hand-written once, the same for every complex: `KC/Cx.lean` (structure `KC.Cx`: counts `V E F`, `ends : Fin E → Fin 2 → Fin V`,
  `faces : Fin F → Fin 3 → Fin E`; not called `Complex`, which Mathlib owns), `KC/Basic.lean` (`d1`, `d2`, `d12`, `BoundaryClosed`,
  `Distinct`, `BoundarySqZero`, `WellFormed := Distinct c ∧ BoundarySqZero c`, `Counts`, `euler`, with `Decidable` instances).
  Import set: `Mathlib.Data.Fin.VecNotation`, `Mathlib.Data.ZMod.Basic`, `Mathlib.Algebra.BigOperators.Fin` and nothing else.
- Data, one module per complex, each only `def cx : KC.Cx := ...` in literals: `KC/Data/{Clean,OpenTriangle,Degenerate}.lean`, each
  headed PLACEHOLDER until the emitter (U3) writes it.
- `KC/Claims.lean` imports only the definitions and these three data modules. Claims: `clean_boundaryClosed`, `clean_wellFormed`,
  `clean_counts`, `clean_euler` (V - E + F = 1 over ℤ), `open_triangle_not_wellFormed`, `degenerate_not_wellFormed`, and
  `degenerate_shape_ok_but_boundary_sq_ne_zero`. All by `decide` (boundary closure by `Fin.isLt`). No `sorry`. The defects are
  refuted by proving the negation; a failed proof attempt is never the refutation.
- Why the degenerate face fails: its three edges e1, e6, e7 are distinct and each has boundary v1 + v2, so together they sum to
  3 (v1 + v2) = v1 + v2 mod 2, which is not zero: (∂₁ ∘ ∂₂) f3 v1 = 1. Distinctness holds, so the face conforms to the library's
  shapes' shape; only the boundary operator applied twice catches it. The open triangle fails the same way: f2 = {e1, e3, e4} sums
  to v2 + v4.

### The degenerate face, and the route

The degenerate face conforms to the library's shapes (knowledgecomplex issue 16, U0's observation (a); 0.2.0 behaviour; fixed
upstream in PR 17 (issue 16), not yet released; the spike stays pinned to 0.2.0) and is refuted here, by `decide`, in the claim
`degenerate_not_wellFormed`. That refutation is by route (a): `lake env lean` in the container, the claim's own process, to which
the P2 hole applies (a claim file is code). Route (b), independent replay of an export, comes later, in U5.

### The step: `lean/steps/lean.sh` (run directly until the dispatcher lands)

- One container `glassbox-kc-lean-<pid>`: `--rm --pull never --network none`, the Mathlib volume read-only, `lean/` read-only,
  the harness-written gate/capture sources read-only (`/in`), and one writable mount: its own scratch (`/out`), under
  `lean/.scratch.*` (gitignored, removed on exit; the container runtime shares only the home tree, `/tmp` is not shared). Nothing
  trusted is mounted writably. The host copies from the scratch after the container has exited and hashes.
- The gate file is written by the host from `steps/statements.sh`: one `example : <statement> := <claim name>` per claim, so each
  name is bound by type to a statement the harness owns; a theorem under the right name with another statement is rejected.
- Axioms: Lean's `collectAxioms`, read from `lean --json` messages (a line `AXIOMS <name> ...`), against a closed list
  {propext, Classical.choice, Quot.sound}; `sorryAx` or any other axiom is rejected. `#print axioms` is captured too, for a reader.
- Verdicts read exit codes and `--json` severity and position, never prose.
- A watchdog removes the container after its hard limit; a trap removes exactly the containers this run named. One Lean process
  at a time; a load-average wait as WP23's.
- Defect found and fixed in my own first draft: the watchdog's `sleep` outlived the script and held its output pipe, hanging a
  caller that captured output with `$(...)`. `run_container` now stops the watchdog's child.

### What each claim's pass certifies (the sentence, also in results.json)

"Route (a): in one container (no network, the Mathlib volume read-only) Lean compiled the modules in order, KC/Claims.lean last,
each with exit 0 and no error message; a gate file written by the harness, `example : <statement> := <name>`, then elaborated, so
the declaration has the statement the harness owns; Lean's own axiom collection for it lists only axioms from {propext,
Classical.choice, Quot.sound}. Not certified: the emitter, the library, SHACL, or that the complex means what its domain meant."
The P2 caveat is in results.json too.

### Runs

| Command | Exit | Note |
|---|---|---|
| `bash spikes/demo-knowledge-complex/lean/steps/lean.sh` | 0 | all six modules accepted, all seven claims accepted, route a |
| `bash spikes/demo-knowledge-complex/lean/test_lean.sh` | 0 | 32 checks pass, 0 fail: the clean run and six plants (repeated edge, `WellFormed := True`, `sorry`, extra axiom, true-but-different statement, a well-formed complex in the degenerate module), each in a scratch copy |

Lean 4.37.0 (commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d), Mathlib b19a33db3379b26e9dd8e640ee93c4f0548fca0a read from the
volume's checkout (this closes U0's open item 1 for Mathlib; the export tool was not probed here).

### Capture hashes (sha256)

| File | sha256 |
|---|---|
| `captures/axioms.txt` | `6e0013296a5655edb27abb7fe1d5edad9d4e53f0a867270440cd79b98908c955` |
| `captures/declarations.txt` | `7a2c2be18454bd5514b5718e4c7b6e0ae1f9a6072726e6a2638dcc8db39020ad` |
| `captures/gate-output.jsonl` | `2fc7f5fcd0e3113d8efe348b3f75829fa6f609ee1e5a68d14ec4631b80442e46` |
| `captures/build-output.jsonl` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty: a clean build prints no message) |
| `captures/results.json` | `0ea32363689e339ea338b6f204ffcfe56f9f70746a70e4f2b080f26fbbb64fa1` (changes each run: it holds seconds) |

### Axiom inventory

| Claim | Axioms |
|---|---|
| `clean_boundaryClosed`, `clean_counts`, `clean_euler` | propext |
| `clean_wellFormed`, `open_triangle_not_wellFormed`, `degenerate_not_wellFormed`, `degenerate_shape_ok_but_boundary_sq_ne_zero` | propext, Classical.choice, Quot.sound |

No `sorryAx`. Every axiom is inside the closed list.

### Open items

1. Data-module format for the emitter: see the U2 report to the PM (module path, namespace, constant, literal syntax, index order).
2. `captures/*.txt` name `/in/Decls.lean` and `/in/Axioms.lean` (harness-written, generated by `steps/statements.sh`, not kept).
3. No lakefile or manifest: the step uses `lake env lean` in the volume's project, not a build of this one; nothing here builds Mathlib.
4. On a Linux host the scratch written by a root container may need removing with the same privilege; not met on this host.

### U2 review push-back: fixes (appended; the text above is unchanged)

`BoundaryClosed` is trivially true for every `KC.Cx`, because it is `Fin.isLt` and the index types carry it.

1. **The host followed what the container left in `/out`.** Found: a claim file's `#eval` (root in the container, `/out` writable) could
   replace `/out/mod-KC.Claims.jsonl` with a symlink to a host file; every module was accepted, rc=0, and the host file's text landed in
   `captures/build-output.jsonl`. A dangling symlink at `/out/declarations.txt` also had a host file copied into the captures. Fix: after
   the container exits and before any read, `steps/lib.sh` `out_bad_entries` runs `find "$OUT" ! -type f ! -type d`, the same on
   `$OUT/build`, and lists any directory outside `build/`; any output (symlink, fifo, socket, device, stray directory, no `build/`) makes
   the step write results.json with "no result" for every claim, read nothing else from `/out`, and exit 1. `find` does not follow links.
   A module is also no longer accepted when its message file is missing, and a capture file must be a regular file.
2. **A fifo was not refused.** Found: removing `/out/mod-KC.Claims.jsonl` and putting a fifo there gave "all claims accepted", the compile
   messages silently dropped. On this host's bind mounts the container's `mkfifo` is refused (Operation not permitted), so what the plant
   could do here was remove the file: that is now "no result (the module's message file is missing)"; where a fifo can be made, item 1's
   check refuses it. Item 1's check is tested directly against host-made fifo, symlink, dangling symlink, stray directory and a symlinked
   `build/`.
3. **A claim file could change how the gate's statement elaborated.** Found: a global `macro_rules | `($a = $b) => `(True)` in Claims.lean,
   with `theorem clean_euler : euler Data.Clean.cx = 1 := trivial`, persisted into the gate's `import KC.Claims`; the gate's statement
   elaborated as `True` and clean_euler was accepted (declared type `True`, axioms []). A global `notation "KC.euler" => (fun _ => 1)` with
   `theorem clean_euler : (1 : Int) = 1 := rfl` did the same through the token. Fix: the gate (`steps/statements.sh`, `gen_gate`) no
   longer has `example : <statement> := <name>`. It is a file that imports only `Lean`, so no macro, notation, syntax or instance of a claim
   file is in force when it is parsed; it builds each expected type as an `Expr` with `mkConst` and `mkApp` (the last field of each row of
   `CLAIM_TABLE`), loads the compiled `KC.Claims` at run time with `importModules` (extension states and initializers are not loaded, so
   none of the claim file's code runs), and compares `(env.find? name).type` with the `Expr` by structural equality; the file's verdict is
   a printed `GATE <name> match|mismatch|missing` line read from `--json`. The axiom list is Lean's `collectAxioms` in that same process.
   Structural equality is the safe default; nothing is compared up to unfolding. The numeral `1 : Int` is the elaborated
   `@OfNat.ofNat Int 1 (@instOfNat 1)`, which the gate matched on the first run. The gate's own statement list in results.json is
   unchanged (source text, for a reader); the certifying sentence now says "structurally, with an Expr the harness built".
   `declarations.txt` and `axioms.txt` still come from files that import `KC.Claims`; they are captures for a reader, not verdicts, and
   the caveat now says so. P2 is not closed: a claim file can still forge an `.olean` or this container's output.
   Tests (`test_lean.sh`, each a planted scratch copy, each failing on 5b33dc2 and passing now): a symlink, a dangling symlink and a fifo
   in `/out` are each refused with "no result" for all seven claims, non-zero exit, and no host text in the captures; the global
   `macro_rules` and the global `notation` are each "rejected (statement mismatch)"; `out_bad_entries` is tested on host-made entries.
   Capture hashes changed only for `captures/gate-output.jsonl` (new gate); `axioms.txt`, `declarations.txt` and the empty
   `build-output.jsonl` are byte-identical to the earlier hashes.

## U3: the emitter and the agreement check (R6, R7), python-developer

### What was built (all under `bridge/`, plus the three generated data modules)

- `emit.py`: reads the Turtle with rdflib and SPARQL only (the graph is loaded with `parse` and asked with `query`, nothing else;
  never `KnowledgeComplex.load`, which re-creates a `kc:Complex` node), resolves names to 0-based indices, writes
  `lean/KC/Data/<Name>.lean` in U2's format. Order: natural (text prefix, then the integer suffix, then the name), so e10 follows
  e9; an edge's endpoints and a face's edges are in ascending index. `check_module_text` is the closed grammar an emitted file
  must match before it is written (header comment, `import KC.Cx`, `namespace`, `def cx`, `end`; counts equal to the list
  lengths, indices in range): nothing else can be written, so no proposition, theorem, `sorry`, macro or option.
- `leanprint.py` with `harness/Print.lean.tmpl` and `harness/print_inside.sh`: compile `KC/Cx` and the data module, then `#eval`
  the fields of the elaborated `cx` (counts, `ends`, `faces`) and print them. The harness imports only `KC.Data.<Name>` (the one
  data module; that module imports only `KC.Cx`). Container: `--rm --pull never --network none`, Mathlib volume, `lean/` and
  the host-written `/in` read-only, one writable mount (its own scratch under `bridge/.scratch.print.*`, gitignored, removed),
  name `glassbox-kc-print-<pid>-<n>`, host-side time bound, `finally` removes exactly that container. It is self-contained (U2's
  `lib.sh` is not called, so U2's fix does not touch it). Before anything is read, every entry of the output is `lstat`ed: a
  symlink, fifo, socket or device rejects the whole output (`unsafe_output`). Only `status.tsv` (step exit codes) and
  `print.jsonl` (Lean's `--json` messages, severity and data) are read; the print is in a closed format with a sentinel.
- `agreement.py`: the check. The sentence a result "agrees" certifies: the counts, edge endpoints and face edges printed from
  the elaborated Lean constant equal the lists SPARQL returns for this Turtle, and the Turtle's SHA-256 equals the recorded one
  (build.json for clean, defects.json for a defect). Not certified: that either is right, a Lean proof, SHACL conformance.
  "not established" (every cause listed, each differing element named) when a list differs, the hash differs, the print is
  missing, crashed, timed out, unsafe or malformed, a side has nothing to compare (empty lists never default to agrees), the
  RDF side is unsupported, or the data module is not exactly the emitter's grammar (a macro or notation in an imported module
  could change what the harness prints; the grammar admits none).
- `steps/bridge.sh` (`run.sh bridge`) and `run_bridge.py`: emit, agree on the three, then the four unsupported cases.

### Commands and results (every Python call through `uv run --frozen --offline --project spikes/demo-knowledge-complex`)

| Command | Exit | Result |
|---|---|---|
| `bash spikes/demo-knowledge-complex/run.sh bridge` (twice) | 0, 0 | identical output and identical hashes both times |
| `pytest tests/test_bridge_emit.py tests/test_agreement.py` | 0 | 80 passed (134 s; includes `run.sh bridge` twice and the real-Lean plants) |
| `bash lean/steps/lean.sh` on the generated data | 0 | all six modules and all seven claims accepted (route a) |
| `bash lean/test_lean.sh` on the generated data | 0 | failures: 0 |

U2's `captures/` were rewritten by its step and restored to the committed files (outside this unit's zone).

### Hashes (sha256)

| File | sha256 |
|---|---|
| `lean/KC/Data/Clean.lean` | `843f212afee40b07df5e44830071fad7ea5f23eb9761405012ac4fad9c83459e` (from clean.ttl `91cfaf94...0af5`) |
| `lean/KC/Data/OpenTriangle.lean` | `548b6fd48733eb0f3f3fb6bb556c4b06120ccf3ed7a145d608758620186962f5` (from open_triangle.ttl `43876358...4db9`) |
| `lean/KC/Data/Degenerate.lean` | `5484112dc01a8b086a75a395db1a9fa78f0d187a679cfec7ac1b30add286fc3d` (from degenerate.ttl `878de95e...6ac0`) |
| `bridge/out/bridge.json` | `490b1bf3f408cab433865bb54551a8a68c82d08aa333f6e3a6f2c42b2cbd23dc` |

The three files carry the same data as U2's placeholders (same `ends` and `faces` lists), so U2's tests, which pin names and
results and not the data text, still pass.

### Agreement results

Clean, OpenTriangle, Degenerate: **agrees** (Lean print "ok", hash equal to the recorded one, no differing element).
Planted (real Lean, in tests): a stale data file (change on the RDF side only: e5's endpoints) gives "not established" naming e5;
a change only in the data file gives "not established" naming e5; a data file with the right lists in a comment and the wrong
constant gives "not established" naming e5 (the list comes from the elaborated constant, not the text); a data module that does
not elaborate and a real timeout (3 s, container removed) give "not established" with the cause.

### `unsupported` results (no file written in any of them)

| Case | Result |
|---|---|
| dangling_boundary | `unsupported: e9: cited in a boundary but not an element of the complex: the name cannot be resolved` |
| mistyped_edge | `unsupported: e5: typed as a vertex class but has a boundary: its type is not an edge type` |
| uncited edge typed as a vertex class (built in a test's scratch from clean.ttl: e8 over v2, v4, typed `demo:concept`, in no face; SHACL conforms on such a graph, per the PM's note) | `unsupported` naming e8 |
| vacuous_no_complex, vacuous_empty | `unsupported: no kc:Complex node in the graph: there is no complex to emit` (code `no_complex`, no element) |
| a face without three edges; an edge without two endpoints; an element of an unknown type; a name outside `[A-Za-z][A-Za-z0-9_]*`; two complex nodes | `unsupported` naming the face, edge or element (tests) |

### Same complex for the vacuous graphs (witness (b))

Decision: the emitter says `unsupported` (no `kc:Complex` node, no element to name), writes nothing, and the emitter's own count
of `kc:Complex` nodes is read by SPARQL on the Turtle, not through the library's `load`: **0 for both vacuous_no_complex and
vacuous_empty** (a test asserts it). The same-complex result is **"not established"** for both, with the cause "the RDF side is
not a complex the emitter supports: unsupported: no kc:Complex node ...", and it stays "not established" whatever Lean prints
(tests feed it a Lean print of the clean lists and of empty lists). So our side does back witness (b): where SHACL says
"conforms" with 0 complexes targeted, the bridge says it cannot say the two worlds looked at the same complex, because there is
no complex to look at; "conforms" is never turned into agreement.

### Findings and open items

1. The agreement check's protection against a macro or notation in the imported data module is the closed grammar of the
   data module (a text rule). The harness itself cannot be made immune to an imported macro from inside a .lean file, so the
   gate is: anything but the emitter's exact grammar is "not established", even if the print looks right.
2. Root `uv run pytest` (the repository's own environment, without rdflib) collects the spike's tests and fails at import; this is
   so for U1's tests already (`test_complex.py`, `test_semweb.py`), not introduced here. The spike's tests run in the spike's
   locked project. Ruff excludes `spikes`.
3. The Lean-backed tests skip when the `glassbox-skeleton` image is not available to docker; they ran here.

### U3 review fixes (appended; the text above is unchanged). U2's fix is merged first (`git merge --no-ff S0-WP25-U2`, tip 824b587)

1. **Blocker: "agrees" could be forged through `lean/KC/Cx.lean`.** Found by the trust review: a `Cx.lean` ending in
   `instance : ToString Nat := ⟨fun n => Nat.repr (if n == 9 then 4 else n)⟩`, with a grammar-valid data module (`V := 9`, nine
   names), checked against the clean Turtle and its true hash, gave `agrees` (reproduced here on 8ab2a48 by the new test
   `test_docker_the_reviewers_plant_forged_cx_...`: `assert 'agrees' == 'not established'`). Fix: every Lean input behind the print is
   read once, hashed, and the very bytes hashed are staged into the run's scratch and mounted (a later edit of `lean/` cannot change
   what runs). `KC/Cx.lean`, `harness/Print.lean.tmpl` and `harness/print_inside.sh` are compared with hashes pinned in
   `bridge/leanprint.py` (`PINS`; Cx.lean at the file as it stands after U2's fix, which did not change it:
   `a116c28f1b8331f45a525b180139cfe8c468351f8ed10c641fde24520824ebfa`; template `af242da29cbb72d82f34b9aa44031bc4a0b3aed0c83d24af7a68397dca32f4b8`;
   script `29561a871d13250a25206528dd4976c4d6c20bacf177b72805d51739f953434b`). A mismatch is `input_mismatch` naming the file, and no
   container is started. The hash of each of the four inputs (the three above and the data module) is recorded in the result
   (`inputs`), and the data module's hash must equal the hash of the bytes the grammar check read. The harness now prints numerals with
   `Nat.repr` applied explicitly and writes through `IO.FS.Stream.putStrLn` on `String.append`/`String.intercalate`: no `ToString` or string
   interpolation is involved. What is still trusted as written (said in `CERTIFIES` too): the pinned `Cx.lean` and harness, the Lean
   and Mathlib in the image, and the container's output channel (guarded by the regular-file rule only); a change to `Cx.lean` means
   re-reviewing it and changing the pin.
2. **`$` accepted a trailing newline** in the element-name and module-name patterns (`emit.py`, `leanprint.py`): an IRI `...#v2\u000A`
   was only stopped later with element None, and `emit.emit(ttl, "Bad\n", dir)` wrote `Bad\n.lean`. All are now `fullmatch`; the
   bad name is the named element (`code bad_name`); `check_module_text` also refuses a module name outside the alphabet.
3. **Numerals and newlines.** The grammar used `\d` (Unicode digits, leading zeros) and the module was read with universal newlines.
   Numerals are now `(?:0|[1-9][0-9]*)` with ASCII digits (also in the Lean print parser and the step-status reader); the module
   is read as bytes and decoded strictly (non-UTF-8 is not agreement), so the text checked is the text Lean elaborates (CRLF is refused).
4. **Flaky timeout test.** It used a 3 s bound that an idle host can meet; it uses 0.2 s now (cannot be met).
5. **`rc != 0` in `print_cx`** survived by reading; a test now has a fake container that writes a complete good print and status and
   exits 1: `crashed`. `natural_key` is a convention shared by the emitter and by `agreement.rdf_lists`, so the check cannot catch a
   wrong order shared by both: only the direct order tests (e10 after e9) do. A single-vertex complex with no edges agrees (a test):
   only `V == 0` (on either side) is treated as vacuous; zero edges or zero faces are legitimate.
6. **Why every mutation plan said "the baseline is red".** `org/tools/mutate.py` runs the tests in a copy under `sandbox-exec` with no
   write outside its own tmp directory and no docker. The trust tests wrote their scratch under the checkout
   (`bridge/.scratch.test.*`, a `PermissionError` at the first `mkdir`), and the Lean tests ran `docker` (and `print_cx` made its
   scratch in `bridge/`). It was our tests, not the tool. Now: the pure-Python tests use pytest's `tmp_path`; `print_cx` takes a
   `scratch_root`; docker is started only by tests named `test_docker_*`, whose fixture (`home_scratch`, under the checkout) and image
   check are evaluated only when they run (nothing starts docker at import). The tool is run with `-k "not docker and not run_sh"`.
   Result of `org/tools/mutate.py` (profile `project`, 12 mutants, at f0028a4b7b7a): 12 of 12 killed: agreement defaults to agrees;
   hash check dropped; unsafe_output check dropped; grammar gate bypassed; empty guard dropped; `rc != 0` dropped; Cx.lean hash check
   dropped; harness hash check dropped; data-module binding dropped; natural order made plain; name alphabet matched with `match`;
   numerals allowing a leading zero.

## Units logged in their own files

From U2b on, each unit writes its own log under `log/`; this file only gains one line per unit here.

- U2b, the gate checks where each constant comes from, the claim and data modules' exact imports, and pins `KC/Cx.lean` and
  `KC/Basic.lean` (lean-engineer): [log/U2b.md](log/U2b.md)
- U9 (planned as U3c; its first two commits carry that name), `run.sh hygiene` and one mount policy that builds every container
  launch and makes its scratch (test-engineer): [log/U9.md](log/U9.md)
- U10, no back-flow between the emitter and the Lean-print reader, the B13 word scan and the bridge-import scan as hints, the
  `KC/Cx.lean` pin agreement, and U9's five carry-overs as findings (python-developer): [log/U10.md](log/U10.md)
- U5, route (b): one export replayed by leanchecker default and paranoid, with membership, axioms, structural types and freshness, which closes the forged-output hole for the named claims; A1, C and the capture's sources (lean-engineer): [log/U5.md](log/U5.md)
- U4, one verdict record, four statuses computed from it, stale detection, and the trust table as structured records read from the run's own files (python-developer): [log/U4.md](log/U4.md)
- U6, the three-worlds page: one self-contained views/index.html from the records, with cross-selection, escaped record text and qualified words (python-developer): [log/U6.md](log/U6.md)
- U7, the failure runner (9 rows, row 7 partly caught), run.sh all, the container label (F6) and the completed DELIVERY.md (test-engineer): [log/U7.md](log/U7.md)
- U11, cleanup after a host timeout: kill the client, remove the container by its name, and fail loudly if it stays (python-developer): [log/U11.md](log/U11.md)
- U8, the answer to the question (R14): what each world establishes, where they differ, and what S6 and the trust model must do (researcher): [the U8 section of this log](#u8-the-answer-r14-researcher-2027-01-02)

## U8: the answer (R14), researcher, 2027-01-02

**Label.** Desk and builder evidence. It is not counted toward R-30 or the user tests. Every result below was read from a
record in this folder or from a run named here; what was not seen is said so.

### The question and the short answer

When a knowledge complex is held as relational content (RDF, OWL, SHACL, SPARQL) and its structure is claimed in Lean, what does
each world establish, where do they differ, and what must the interpretive runtime show so that "conforms" is never read as
"proved"?

- **The semantic-web world establishes** that the graph, as given, satisfies each SHACL constraint at each node the shapes
  target, under a named shapes file and a named inference setting. SPARQL tables say what the graph says. OWL RL adds triples and
  refuses nothing. It does not establish structure beyond what the constraints approximate, nor anything at a node the shapes do
  not target.
- **The formal world establishes** that Lean's kernel accepted a claim about the data module generated from the RDF (route (a),
  with the P2 hole), and that two independent kernels replayed an export of the claims (route (b)). It does not establish that the
  emitter, the library, or the user's meaning is right.
- **They differ** on the degenerate face (SHACL conforms, Lean refutes), on the vacuous graphs (SHACL conforms, nothing targeted,
  so there is no complex for Lean to speak of), and on F13 (SHACL conforms in the reviewer's reading, and Lean's `Cx` type cannot
  express the case at all).
- **The runtime must show** the route and the caveat beside every status, the count of nodes a shape targeted beside every
  "conforms", the hash each status speaks about, and never the words valid, verified, confirmed or proved for a shape result.

### 1. What was run

All from the repository root, through `spikes/demo-knowledge-complex/run.sh`, on branch S0-WP25-U8 at 946f258 (dev), 2027-01-02. The unit's own commits (946f258 to 9ccd560) change only `LOG.md`
(`git diff --name-only 946f258 9ccd560 -- spikes/demo-knowledge-complex`). The later merge of dev (7e35192) brought in U7's and
U11's files: `DELIVERY.md`, `log/U7.md`, `log/U11.md`, `bridge/leanprint.py`, `failures/runner.py`, `failures/steps/all.sh`,
`failures/steps/failures.sh`, `hygiene/mountpolicy.py`, `hygiene/policy.sh`, `hygiene/scan.py` and eight files under `tests/`. So the
runs below hold for 946f258 and for this unit's own changes; they were **not repeated** on 7e35192, and `bridge/leanprint.py` and
`hygiene/` (which `run.sh bridge` uses) differ between the two. The same code, differing only in LOG.md, was run in full on dev
plus U11 (15ec7bb) in the PM's pre-gate check: spike suite 719 passed, `run.sh failures` 8 of 9 rows caught with row 7 partly
caught (rc 1, as designed), `run.sh views` and `run.sh hygiene` rc 0, no leftover containers. That run is not kept as a record
and was not rerun by this unit.

Python only through uv (`uv.lock` sha256 `d5f4779208a0144570f5864cfc41f58519863a8c911f72bbc30b11277f473d14`). The image is
`glassbox-skeleton`, id `sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6`, read by `run.sh env`.

| Command | rc | Result | Record (sha256) |
|---|---|---|---|
| `run.sh status` | 0 | formal claim checked: accepted (route a) with the P2 text; export replay: accepted (route b); shape conformance: conforms; same complex: agrees ("a comparison of lists, not a proof") | `status/out/verdict.json` `8277f8f2803b7cffc1834d0ab22f1d14175086a8c8b7985b8e7ce950132a0eb2` (unchanged) |
| `run.sh views` | 0 | wrote `views/index.html`, 179801 bytes | `d54f0a49d6db1b342d456c419445be60e9ce13eeefa3a10b294fd5cc03edf3a4` (unchanged) |
| `run.sh env` | 0 | "env: all checks passed"; image id equals the pin; `leanexport` present in the toolchain bin | `env/env.json` (not hashed here) |
| `run.sh semweb` | 0 | four records regenerated, byte for byte as committed | `semweb/out/shacl_record.json` `5b7a734a2ee358a996477480357b386c5bddfb71a09ca836deecde4e51d5e01f`; `sparql_tables.json` `505db36bfd20114b1dc5d4dbd0dc11447995c7f18466946e5dd71ce9fb31670c`; `owl_rl.json` `c142f588d0162c4bdf2c8244ac5257b9b30a4f067fe95c9fb884c67c2c42821d`; `api_vs_raw.json` `f3b261f250cbc9191cd1f75357ceb8943a1f8dfffcbb480917d9ec0def9081a3` |
| `run.sh bridge` | 0 | "bridge: all checks passed"; the two vacuous graphs: "unsupported ... same complex: not established" | `bridge/out/bridge.json` `fb5259401d242b43f9d783931ae0f1e3dc298968cc5c2921e133b35c1acd32c2` (unchanged) |
| `run.sh audit` | 0 | route (b): all seven claims "route b, accepted"; the report's status "established", both replays accepted with exit 0 | rerun report `c49107b28342257348c5e241f4891c713f9561705cc5adc2bdb66dca4581901a` (from the rerun, not kept: the committed report was restored); it differs from the committed one only in its seconds, so it was restored to `audit/report.json` `357d84ebf1bb8d7fae13f2a0e216984eb205b72374f8c4ac77d5cba0ba68d336` |

Each rc was read from the command's own exit, not from its text. `git status` after the runs showed `audit/report.json` as the
only change, and it was restored; no other capture changed.

**Cited, not rerun.**

- `run.sh lean` (route (a), seven claims accepted): record `lean/captures/results.json` `107915d5536e167541392030ca765b5597ad4b6c168c4d63722a30594b0de236`,
  written by [U2](#u2-the-lean-definitions-data-and-claims-r5-lean-engineer) and read by `run.sh status` above. Not rerun, to keep one heavy container at a time.
- `run.sh build`: `complex/out/clean.ttl` `91cfaf947ff9bbda3c4f92125fa508c45fc0e81954fda4953ee0f757b0e28af5` (U1 ran it twice and under a second hash seed with the same hash).
- `run.sh failures`, `run.sh all`, `run.sh hygiene`: they are U7's. Their results are cited below from
  U7's own log ([log/U7.md](log/U7.md)) and [DELIVERY.md](DELIVERY.md), and were not rerun here.
- The test suites: U1's 84 passed, U3's 80 passed, U5's `audit/tests` 53 passed and `audit/test_audit.sh` 37 PASS, U2's `lean/test_lean.sh` 32 checks; each as its unit logged it.
- Mutation runs: U3's 12 of 12 killed, U10's 19 of 21 killed (the two survivors are findings F3 and F5), U5's 18 mutants; each as logged.

**Order and waits.** `run.sh env`, `semweb`, `bridge`, `audit` were run one at a time. `bridge` was first held back because
another session's `glassbox-` container was running; I waited until `docker ps` showed none, then ran it.

### 2. What was seen, in each world

#### The clean complex: four statuses

4 vertices, 5 edges, 2 faces (`complex/out/clean.ttl`, hash above). Read by `run.sh status` from
`status/out/verdict.json` (U4: [log/U4.md](log/U4.md)):

| Status | Reads | What stands behind it, and what it is exposed to |
|---|---|---|
| formal claim | accepted, route (a) | Lean compiled the modules and the gate matched each claim's statement structurally (`lean/captures/results.json`). Exposed to P2: a claim file is code, and can forge its own process's output |
| export replay | accepted, route (b) | two checkers that did not build the export replayed it, each with exit 0; membership, axioms and statements checked (`audit/report.json`, [log/U5.md](log/U5.md)). It closes P2 for the seven named claims. It does not cover the library, the emitter, SHACL or the user's meaning |
| shape conformance | conforms | pyshacl, packaged shapes, RDFS inference; 1 complex node targeted (`semweb/out/shacl_record.json`) |
| same complex | agrees | the counts, endpoints and face edges printed from the elaborated Lean constant equal the SPARQL lists, and the Turtle hash is the recorded one (`bridge/out/bridge.json`). A comparison, not a proof |

Only the clean complex is bound to the four statuses (U4). Lean's claims include the Euler characteristic V - E + F = 1 and
`WellFormed`, the mod 2 boundary operator (Lean's `WellFormed`) applied twice being zero over the integers mod 2. "Conforms" and "accepted" are different
words on purpose: the first says a query-based approximation held, the second says a kernel accepted a statement.

#### The degenerate case: SHACL conforms, Lean refutes

Three distinct edges e1, e6, e7, each joining v1 and v2, bounded by a face f3 (`complex/out/defects.json`, degenerate
`878de95e446d...`). SHACL: conforms, 1 complex targeted (`semweb/out/shacl_record.json`), through the library's API and through
raw pyshacl alike ([U1's table](#the-semantic-web-records-r3-all-on-the-packaged-shapes)). Lean: `degenerate_not_wellFormed`
accepted on route (a) and route (b), with the axioms `propext`, `Classical.choice`, `Quot.sound`.

Why the two differ. The closed-triangle shape is a SPARQL approximation: it asks for three distinct edges and three boundary
vertices and the degenerate face satisfies what it asks. The mod 2 boundary operator (Lean's `WellFormed`) applied twice on f3 gives 3(v1 + v2) = v1 + v2
mod 2, not zero, so Lean refutes `WellFormed`. The shapes cannot see it because they do not compute the mod 2 boundary operator (Lean's `WellFormed`). The
library's own write-time check accepted the face too (U1's API table). Cited upstream as knowledgecomplex issue 16 (filed by the
ACE), fixed in PR 17 on upstream main and not released; the spike stays on 0.2.0. Lean backs this one.

#### The vacuous case: "no result" and "not established"

A graph with no `kc:Complex` node, and the empty graph, both conform with 0 complexes targeted (`semweb/out/shacl_record.json`,
`vacuous_no_complex` `9009d63477bf...`, `vacuous_empty` `01ba4719c80b...`). The closure constraint is never fired. The shape
status reads "no result" for them (U4: a "conforms" with no positive count of targeted complexes), never "conforms". The emitter
says `unsupported` and writes no file; the bridge reads "same complex: not established" (rerun: `run.sh bridge`, rc 0).
"Conforms" here means only that nothing was checked. There is no Lean claim, because there is no complex to claim about.

#### The mistyped and dangling cases

- **Mistyped edge** (e5 typed as a vertex class, keeping its two vertices): SHACL does not conform (FaceShape, class
  constraint). The emitter says `unsupported`, naming e5. OWL RL adds 272 triples, reports no message, and leaves e5 typed as
  `demo:concept`, `kc:Vertex`: inference added, nothing refused (`semweb/out/owl_rl.json`). No Lean claim exists for it.
- **Dangling boundary** (f1 bounded by e9, which has no triples): SHACL does not conform (FaceShape and ComplexShape); the
  emitter refuses, naming e9; same complex: not established. No Lean claim.
- **Open triangle**: SHACL does not conform; Lean refutes `WellFormed` (`open_triangle_not_wellFormed`, both routes). The two
  worlds agree.

Each case was read from the records above and from U7's failure table (rows 1 to 6, all "caught"; a runner not rerun here, see
section 3).

#### Row 7, partly caught

R12 row 7 (provenance mismatch) expects two observations: SHACL validation fails, and the status goes stale. The runner tries three
citations in a scratch copy. For another complex hash and another shapes hash both happen. For another library version
(pyshacl or rdflib) SHACL validation fails (`semweb/shacl_record.py` `check_provenance`) but `status/verdict.py` compares only
the complex and shapes hashes, so the shape status still reads "conforms". Result: `partly caught: validation fails, staleness
not detected (library version)`; the runner exits non-zero. Source: U7's [failures/runner.py](failures/runner.py), and finding F12 in U7's
[log/U7.md](log/U7.md#f12-the-shape-status-does-not-go-stale-on-a-library-version) and [DELIVERY.md](DELIVERY.md).

#### F13: a vertex with a boundary

The reviewer's tenth defect: `v1 kc:boundedBy v2`. Read from U7's [DELIVERY.md](DELIVERY.md) (F13): SHACL conforms (the reviewer's reading, not
a run I made), the emitter refuses it with `Unsupported vertex_with_boundary`, and Lean's `Cx` excludes it by construction:
`lean/KC/Cx.lean` (lines 14 to 19) has `V : Nat`, `ends : Fin E → Fin 2 → Fin V` and `faces : Fin F → Fin 3 → Fin E`, so a vertex
has no boundary to write. **No Lean proof is claimed and no Lean result was captured for it.** The evidence is the type and the
emitter's refusal. What it shows: shape coverage is not complex well-formedness. It is not a Lean-backed result; the ACE decides
at acceptance whether to file it upstream.

### 3. Each failed or could-not-run outcome

| Outcome | What the records say | Where |
|---|---|---|
| Container contention, exit 125 twice, an empty manifest | Source: the PM's pre-gate run of merged U6 (2b2bdaa), not kept as a record. The spike suite gave `3 failed, 631 passed`, with the host load average at 40 to 50 and other sessions' containers running. (1) `tests/test_bridge_emit.py::test_run_sh_bridge_twice_writes_each_data_file_with_the_same_sha256`: `same complex, OpenTriangle: not established (lean print crashed: the container exited 125)`, and the same for Degenerate. (2) `tests/test_env.py::test_docker_env_script_and_its_plants`: `ENV-FAIL mathlib-rev-mismatch: the volume's lake-manifest.json has '', expected b19a33db3379b26e9dd8e640ee93c4f0548fca0a` (an empty manifest read). (3) `tests/test_agreement.py::test_docker_a_real_timeout_is_not_established_and_leaves_no_container`: two containers left behind. On a rerun with no `glassbox-` container up, the first two passed and the timeout test failed again, leaving one container in the Created state; that became U11. Not seen by this unit and not rerun. Also seen here: another session's container was running, so I waited before `run.sh bridge` (above), and `docker ps -a` showed a leftover in state Created, `glassbox-kc-print-85363-1`, created at 11:11 before this unit started (the name, state and time are what I read in `docker ps -a`). It carried this package's label (`glassbox.run=run.2c6wp8mw`), so a run of U7's branch code made it; that code still has the pre-U11 cleanup, so it is the U11 defect seen once more under load. The label, the cause and the removal were observed by the PM, not kept as a record | the PM's report (no repository record); this unit's own `docker ps -a` |
| Timeout leftover (U11) | On a loaded host (load 40 to 50, later about 100) the bridge's timeout test left `glassbox-kc-` containers: `docker rm -f` ran once, its result was ignored, and the runner said "removed". U11 fixes this in `bridge/leanprint.py` (kill the client, wait, remove, poll `docker ps -a` until clear for three polls, and report `container not removed: <name>` otherwise). Its limit: a container appearing more than about 3 s after the settle is not seen, and the real-docker test was not rerun by U11. The leftover I saw is of this kind. Now on dev | [log/U11.md](log/U11.md) |
| Row 7 | as above; `run.sh failures` exits 1, so `run.sh all` stops there, and `run.sh hygiene` is then run on its own | [log/U7.md](log/U7.md), [DELIVERY.md](DELIVERY.md) |
| Row 8's kill case | a stub that exits 137, not a real Lean kill; Lean's own time-limit path is not shown | [DELIVERY.md](DELIVERY.md#limits-of-the-evidence) |
| Rows 1 and 4 | read the last `run.sh lean` capture (hash-bound), not a fresh Lean run | same |
| The wait before a Lean container failed open in U7's first version | fixed: it fails closed and the rows read `could not run` | same |
| Process slip, U10 | it ran `run.sh bridge` while U5's replay container ran. It passed; `run.sh hygiene` would fail with `container-running` in that window | [log/U10.md](log/U10.md) |
| U0's two gaps (Mathlib rev, export tool) | not read in U0's single container run; closed by `run.sh env` in U1 (rerun here, rc 0) | U0 and U1 above |
| Root `uv run pytest` | fails at import (no rdflib in the repository's own environment); the spike's tests run in its locked project | U3 above |
| Mutation baseline in the sandbox | the whole `tests/` directory was red under the mutation tool (no write, no uv); `test_complex.py` and `test_semweb.py` were excluded, not fixed | [log/U10.md](log/U10.md) |
| Route (b) "could not run" | a defined outcome if docker, the image or `leanexport` is missing; only unit tests cover it, no plant removes a tool | [log/U5.md](log/U5.md) |

### 4. Library defects and surprises found, each handed to its owner

None is fixed here. Lean backs only L1; none other is filed by this package (Revision 2 of SCOPE.md).

| # | Finding | Owner | Lean-backed | Source |
|---|---|---|---|---|
| L1 | the degenerate face conforms under the packaged shapes and the write-time check | `knowledgecomplex`, issue 16 (ACE filed), fixed in PR 17, unreleased | yes: `degenerate_not_wellFormed`, both routes | U0, U1, U2 above |
| L2 | `add_edge(type=<a vertex type>)` is accepted; the write-time check catches it only later at the face | `knowledgecomplex` | no | U1 surprise 1 |
| L3 | `audit()` returns `element_id` None and `constraint` "" for all three defects, and lists 1 of the 2 dangling violations | `knowledgecomplex` | no | U1 surprise 2 |
| L4 | `remove_element("_complex")` removes the complex node and its links unchecked | `knowledgecomplex` | no | U1 surprise 3 |
| L5 | `KnowledgeComplex.load` always re-creates the complex node, so a no-complex graph cannot round-trip | `knowledgecomplex` | no | U1 surprise 4 |
| L6 | a property-shape violation names an anonymous shape whose blank-node label differs per run | `knowledgecomplex` (its shapes and result reading) | no | U1 surprise 5 |
| L7 | no `kc:Complex` node, or an empty graph: SHACL conforms with nothing targeted | shapes design (`knowledgecomplex`) | no | U0 (b), U1 |
| L8 | a vertex with a boundary: SHACL conforms (reviewer's reading); only the emitter refuses | `knowledgecomplex` | no proof claimed; the type excludes it | F13, [DELIVERY.md](DELIVERY.md) |

The spike's own findings, for the product and not the library, are F1 to F12 in U7's [DELIVERY.md](DELIVERY.md): F1 to F5 in
[log/U10.md](log/U10.md), F6 fixed in U7, F7 and F8 in [log/U5.md](log/U5.md), F9, F10 and F12 in U7's [log/U7.md](log/U7.md), F11 done in
[log/U2b.md](log/U2b.md). None is Lean-backed.

### 5. What S6 and the trust model must do as a result

Each item cites what earns it.

1. **Labels that never read "conforms" as "proved".** A shape result is only "conforms", "does not conform" or "no result", and
   carries the count of nodes the shapes targeted, the shapes hash and the inference setting. "Conforms" with no positive count
   is "no result" (U4). Valid, verified, confirmed and proved appear in no status or page text the spike writes (tested in U4
   and U6). Earned by: the degenerate case (conforms, refuted) and the vacuous case (conforms, nothing targeted).
2. **Every Lean word carries its route.** "Checked" is route (a) with the P2 caveat shown every time; "replayed" is route (b).
   Where a claim is named and matters, route (b) is the one to rely on. Earned by: U5's forged-`.olean` plant, which route (a)
   accepts and both replays reject ([log/U5.md](log/U5.md)).
3. **Staleness keyed on every provenance input,** the library version included: complex hash, shapes hash, pyshacl and rdflib
   versions, every Lean source, and every hash a record cites (the bridge's harness hashes too, F10). A repeated label in a
   record is "not established", not first-wins (F9). Earned by: row 7 (F12), F9, F10.
4. **Shape coverage is not well-formedness.** The runtime shows what the shapes target and what they cannot see: the degenerate
   face, a graph with no complex node, a vertex with a boundary (F13). "Conforms" is a statement about a named shapes file at
   named nodes. Earned by: the degenerate, vacuous and F13 cases.
5. **Data modules hash-pinned to the emitter's output.** The data modules are code that runs in the build and in the trusted
   reference, so a compromised one can forge both exports consistently (F7). The pin is a product requirement; the spike pins
   only `KC/Cx.lean` and `KC/Basic.lean`. Earned by: [log/U5.md](log/U5.md), trust review item 5.
6. **Container labelling and cleanup that survive load.** Label every container with its package and run (F6, fixed in U7);
   treat a leftover as a failed run; remove a container only when `docker ps -a` shows it gone, after the client is dead (U11).
   Hygiene that counts by label does not see an unlabelled leftover. Earned by: the U11 timeout leftover and the Created
   leftover seen here.
7. **Route (b) for named claims.** A claim a user is shown as established should be one route (b) replayed, with the trusted
   statement built by the harness and not read from the claim file (U2b, U5). Earned by: U5's plants.
8. **The bridge.** "Same complex" is a comparison of lists read from the elaborated Lean constant, never a proof; a graph the
   emitter cannot read is "not established" whatever Lean prints (U3). The emitter and the Lean-print reader stay separate
   modules (U10, B6), with process separation as the product's guarantee, not a scan. Earned by: U3's bridge cases in
   `bridge/out/bridge.json` (the two vacuous graphs and the mistyped and dangling cases are "unsupported", same complex "not
   established"), U7's drift row 6 (RDF drift and Lean drift each "not established", naming e5; [DELIVERY.md](DELIVERY.md)),
   and the F13 emitter refusal (`Unsupported vertex_with_boundary`, same file).
9. **Text scans are hints.** The B13 word scan, the bridge-import scan and the launch scan are hints, each with a listed set of
   misses ([log/U9.md](log/U9.md), [log/U10.md](log/U10.md)); the guarantees are the gate, the lock's hashes and the network
   being off. Earned by: the misses those units found. U9's launch scan misses `$DOCKER`, `docker --host x run`, a launch in
   `bash -c` or `eval`, and untracked files, and accepts a Python file by the mere presence of `build_argv(`. U10's B13 scan
   misses a `"--"` inside a string that hides code, an unterminated `/-`, and the words `axiom`, `run_cmd`, `#eval` and `sorry`;
   its claim-import test misses `public import` and an import inside a block comment.
10. **Not in the model:** orientation (claims are mod 2), and whether the complex means what its domain meant, which is the
    user's to confirm (B4). Earned by: nothing in these runs beyond the fact that the claims are over the integers mod 2
    (`lean/KC/Basic.lean`). The rest is a design judgment from SCOPE.md's Trust section, not evidence from this spike.

Which items are which. Product requirements, each earned by a case above: 1, 2, 3, 4, 5, 6 and 7. Spike habits, which
the product may keep or replace: 8 (its guarantee is process separation, not the scan) and 9 (hints, never guarantees). Item 10
is a design judgment.

### 6. Dependencies: candidate for the custom-code ledger and trade-study rule (R13's last clause)

Recorded from `run.sh env` (rerun, rc 0) and `uv.lock` `d5f4779208a0144570f5864cfc41f58519863a8c911f72bbc30b11277f473d14`.
No earlier record of the list as a ledger candidate was found in this folder (U0 and U1 list the versions in this file).
CPython 3.13.11 (uv-managed), uv 0.9.18.

- Runtime, the semantic-web world: `knowledgecomplex` 0.2.0 (the library under test), `rdflib` 7.6.0, `pyshacl` 0.40.2, `owlrl` 7.6.2,
  with `html5rdf` 1.2.1, `packaging` 26.4, `prettytable` 3.19.0, `pyparsing` 3.3.4, `pandas` 3.1.2, `pyyaml` 6.0.5,
  `numpy` 2.6.0 (and 2.4.6 for an older Python marker), `python-dateutil` 4.0.0, `tzdata` 2026.6, `wcwidth` 0.9.7.
- Locked for a marker and not installed on this CPython: `importlib-metadata` 10.2.0, `lazy-importer` 0.1.0, `zipp` 4.1.2, `colorama` 0.4.6.
- Development group: `pytest` 9.2.0, `pluggy` 1.7.0, `iniconfig` 2.3.1, `pygments` 2.21.1.
- 23 lock entries in all. The Python packages are code that runs at import and at validation, trusted by the lock's hashes and the
  network being off (R-20). Each entry's sdist and arm64-or-pure wheel hashes are printed by `run.sh env`.
- Not Python: the image `glassbox-skeleton` (Lean 4.37.0, Lake 5.0.0, `leanexport`, `leanchecker`) and the Mathlib volume at
  b19a33db3379b26e9dd8e640ee93c4f0548fca0a, read-only. Lean, Lake and the checkers are the Lean FRO's own tools, wrapped and not built here.
- One metaprogramming use is proposed for the ledger by U5: a single `run_cmd` in the generated `KCStmts.lean`, which adds the
  harness's statements to an environment with Lean's own `addDecl` ([log/U5.md](log/U5.md)).
- The spike adopts none of this for the product. If S6 adopts `knowledgecomplex` and the three semantic-web packages, they go
  through the trade-study rule, and 0.2.0 carries L1.
