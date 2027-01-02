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
