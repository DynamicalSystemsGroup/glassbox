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
