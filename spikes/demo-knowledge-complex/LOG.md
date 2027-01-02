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
