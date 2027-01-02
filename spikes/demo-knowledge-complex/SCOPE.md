---
id: S0/WP25
title: "what does the shape check, and what does the proof say? A demonstrator on a small typed knowledge complex (spike)"
type: T1
subsystem: S0
status: approved
approval: "the ACE (S0's own work package; a T1 spike that exercises the trust path); the trust-reviewer did not attend the approval: its review was held after the fact (PASS WITH CONDITIONS, folded in below as revision 1) and stands as the attendance, with the ACE's corrective register line; register line on branch ace/wp25-scope-approval at 0118705. Approved as two halves: WP25a (U0 to U3, the spine) now, and WP25b (U4 to U8) on the ACE's one-line go after WP25a's spine report, with no new scope round"
acceptance: "the ACE, with the trust-reviewer; recorded under spikes/demo-knowledge-complex/ (LOG.md and DELIVERY.md), and the ACE logs the register lines. WP25a reports its spine to the ACE at its gate; WP25b is accepted as the whole package"
goals:
  - id: S0/WP25-G1
    text: >-
      one small typed complex (4 vertices, 5 edges, 2 faces) is built with the `knowledgecomplex` library and read in
      two worlds that never share code: the semantic-web world (RDF, OWL, SHACL, SPARQL through rdflib, pyshacl and
      owlrl) and the formal world (Lean), with the Lean model generated from the RDF so that "the same complex" is
      checked, not assumed
  - id: S0/WP25-G2
    text: >-
      a Lean claim about the complex's structure is checked: boundary closure and the boundary operator applied twice is
      zero (over the integers mod 2, because the library's complexes are unoriented), with the vertex, edge and face
      counts and the Euler characteristic as a cheap second claim
  - id: S0/WP25-G3
    text: >-
      planted defects (an open triangle, a mistyped edge, a dangling boundary, and the degenerate triangle that the
      shape misses) are each caught, or honestly not caught, in both worlds, and every difference between the two
      worlds' verdicts is shown, never merged (the "shape misses" part is withdrawn if the witness does not reproduce:
      Decision 4)
  - id: S0/WP25-G4
    text: >-
      the trust point: the package states exactly what SHACL conformance does and does not establish, against what the
      Lean proof does and does not establish, each row backed by a witness in the package (the wrong-but-conforming case
      included, unless withdrawn under Decision 4); on disagreement Lean wins (B1)
  - id: S0/WP25-G5
    text: >-
      a self-contained page shows the three worlds side by side (conceptual, semantic-web, formal), each with its own
      status and evidence, and the statuses are computed from one verdict record, never from rows or names
  - id: S0/WP25-G6
    text: >-
      the nine domain failure tests (R12) each give their expected observation in one runner, and LOG.md answers the
      question and says what the interpretive runtime's relational content and the trust model must do as a result
non_goals:
  - "product code: nothing in src/, no crate, no kept service code (R-22); the demonstrator is throwaway under the spike rules"
  - "any change outside spikes/demo-knowledge-complex/: no ops/, org/, docs/, CI or shared-file change, and no register line written by this package"
  - "the 32-vertex worked complex, markdown-backed elements, GUDHI, Betti numbers, Hodge analysis, filtrations or visualisation libraries: a small complex is enough to show the point (see Agent's defaults)"
  - "editing, forking or vendoring `knowledgecomplex`, or its shapes: the library is pulled from PyPI as shipped, pinned and hash-locked; a defect found in it is reported in LOG.md and handed to its owner"
  - "proving the library, its shapes or the emitter correct in general: the Lean proof is about the generated instance only"
  - "a user-intent or confirmation loop: there is no Confirm in this package, and no status of that name is shown"
  - "a domain ontology, a typed-attribute vocabulary beyond what three type names need, or a general RDF to Lean translator"
  - "building Mathlib on the host, or anywhere: Mathlib comes from the existing read-only volume; and building or patching any Lean tool (B7): the export tool and the replay checkers are wrapped as shipped"
  - "route (c), the comparator trial, and lean4lean: WP23 has already recorded them; they are not repeated"
  - "deciding the product's trust model or design: the package informs them; a finding that needs a change is handed to its owner (the relational content is S6's)"
  - "promoting the results to the thresholds of R-30 or the user tests: they are desk and builder evidence"
deliverables:
  - {id: S0/WP25-D1, path: spikes/demo-knowledge-complex/pyproject.toml, serves: [S0/WP25-G1, S0/WP25-G3, S0/WP25-G5]}
  - {id: S0/WP25-D2, path: spikes/demo-knowledge-complex/complex/, serves: [S0/WP25-G1, S0/WP25-G3]}
  - {id: S0/WP25-D3, path: spikes/demo-knowledge-complex/semweb/, serves: [S0/WP25-G1, S0/WP25-G3, S0/WP25-G4]}
  - {id: S0/WP25-D4, path: spikes/demo-knowledge-complex/lean/, serves: [S0/WP25-G2, S0/WP25-G3]}
  - {id: S0/WP25-D5, path: spikes/demo-knowledge-complex/bridge/, serves: [S0/WP25-G1, S0/WP25-G3]}
  - {id: S0/WP25-D6, path: spikes/demo-knowledge-complex/status/, serves: [S0/WP25-G4, S0/WP25-G5]}
  - {id: S0/WP25-D7, path: spikes/demo-knowledge-complex/audit/, serves: [S0/WP25-G2, S0/WP25-G4]}
  - {id: S0/WP25-D8, path: spikes/demo-knowledge-complex/views/, serves: [S0/WP25-G5, S0/WP25-G4]}
  - {id: S0/WP25-D9, path: spikes/demo-knowledge-complex/tests/, serves: [S0/WP25-G6]}
  - {id: S0/WP25-D10, path: spikes/demo-knowledge-complex/run.sh, serves: [S0/WP25-G6]}
  - {id: S0/WP25-D11, path: spikes/demo-knowledge-complex/LOG.md, serves: [S0/WP25-G4, S0/WP25-G6]}
  - {id: S0/WP25-D12, path: spikes/demo-knowledge-complex/DELIVERY.md, serves: [S0/WP25-G6]}
requirements:
  - id: S0/WP25-R1
    text: >-
      Every check is rerun inside this package and no result is inherited. The Lean environment is the existing image
      `glassbox-skeleton` (sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6, arm64) with the
      volume `glassbox-skeleton-mathlib` mounted read-only and the network off; Lean v4.37.0 and Mathlib
      b19a33db3379b26e9dd8e640ee93c4f0548fca0a, each read from the running container and recorded. Python runs only
      through the package's own pyproject.toml and `UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline`, after
      one separate locking step that pulls `knowledgecomplex` and its dependencies (rdflib, pyshacl, owlrl, pandas,
      pyyaml and what they bring) from PyPI into `uv.lock` with hashes; the locked versions and the interpreter are
      recorded, with the arm64 wheels named. The optional extras (numpy, scipy, networkx, matplotlib) are not installed
      unless a unit records why. Large binaries are never committed
    traces_to: [R-13, R-19, R-21, MG4, MG7]
    verified_by: >-
      `spikes/demo-knowledge-complex/run.sh env` exits 0: image digest, `uname -m`, `lean --version`, Mathlib rev, the
      read-only mount, the Python version, and every locked package with its hash are printed and equal the pins; it
      fails with a named message for a planted wrong digest, a writable mount, a container with the network on, and a
      lockfile edited after locking (hash mismatch); `git ls-files spikes/demo-knowledge-complex` lists no file over 1 MB
    validated_by: >-
      a reviewer with the repository, the image and the volume reaches the same complex hash and the same report hashes;
      or the log says which differ and why
  - id: S0/WP25-R2
    text: >-
      One small typed complex is built with the library's `SchemaBuilder` and `KnowledgeComplex`: two vertex types, two
      edge types and one face type (the schema is a handful of lines), 4 vertices, 5 edges and 2 faces, the two faces
      sharing one edge (a disk; Euler characteristic 1). The build is a single script that writes the complex as Turtle
      and records its SHA-256 and the library's version. The complex is not hand-edited Turtle. The planted defects are
      made by a second script that starts from this complex and changes it by named edits, each edit recorded
    traces_to: [R-2, R-34, MG2, MG8]
    verified_by: >-
      `run.sh build` exits 0 twice with the same Turtle hash (canonical serialisation); a test asserts the counts 4, 5
      and 2 read from the Turtle by SPARQL (not from the builder's own objects); a test asserts each defect file differs
      from the clean one by exactly its recorded edit
    validated_by: >-
      a reader can draw the complex from the Turtle alone and gets the picture the conceptual world shows
  - id: S0/WP25-R3
    text: >-
      The semantic-web world reads the complex three ways, each recorded with its inputs' hashes. (1) SHACL: the
      library's own core shapes and ontology, run by pyshacl exactly as the library runs them (including the library's
      inference setting, recorded); the result is a structured record (conforms, each violation with its focus node,
      shape and message, the shapes hash, the ontology hash, the data hash, the pyshacl and rdflib versions). (2) SPARQL:
      the library's named queries for vertices, skeleton, boundary and coboundary, and one query of our own that lists
      each face's six boundary-vertex slots, with their result tables kept. (3) OWL RL: one owlrl inference pass over
      the clean and the mistyped-edge graphs, recording what it infers and whether it reports anything (it infers; it is
      not expected to report a violation: the observation is recorded either way). Statuses use only the words
      "conforms", "does not conform" and "no result"; never "valid" or "verified"
    traces_to: [R-1, R-34, MG3]
    verified_by: >-
      `run.sh semweb` exits 0 and writes the three records; a test asserts the clean complex conforms and the SPARQL
      counts equal 4, 5, 2; a planted edit of the shapes file (the closed-triangle constraint removed) is detected because
      the record's shapes hash differs from the library's packaged one; a test asserts no status string outside the three
      words
    validated_by: >-
      the record says what was checked and against which shapes, so the conformance reads as a statement about a named
      shapes file, not about the complex in general
  - id: S0/WP25-R4
    text: >-
      The library's API route and the raw route agree. The same defect graphs are validated (a) by the library's own
      write-time and `audit()` calls and (b) by pyshacl directly on the Turtle with the packaged shapes; a difference
      between (a) and (b) is recorded as a finding, not resolved. The library's `deferred_verification` is used only to
      build a defect the write-time check would refuse, and the log says so
    traces_to: [R-1, R-34, MG3]
    verified_by: >-
      a test runs both routes on the clean complex and each defect and asserts the recorded pair of results for each
      (the expected pairs are written in the test before the run)
    validated_by: >-
      a reader learns whether the library's guarantee at write time is the same as the guarantee of the shapes file
  - id: S0/WP25-R5
    text: >-
      The Lean claims, checked on the pins through route (a), in a Lean project that reuses the volume's Mathlib. The
      definitions are written by hand once and are the same for every complex: a finite complex as vertices, edges (each
      with two endpoints) and faces (each with three edges), all as `Fin` indices; boundary closure (every edge's
      endpoints and every face's edges exist, which the index types give by construction, stated as a checked property
      of the generated data); `∂₁` and `∂₂` as maps over `ZMod 2`; `WellFormed := ∀ f v, (∂₁ ∘ ∂₂) f v = 0` together with
      distinct endpoints and three distinct edges per face; and `counts : V = 4 ∧ E = 5 ∧ F = 2` with the Euler
      characteristic `V - E + F = 1`. `WellFormed` is the first claim and the counts and Euler characteristic the second
      (Decision 1). The clean complex's `WellFormed` and counts are proved by `decide` (or `simp` with the defined data),
      contain no `sorry`, and carry an axiom inventory. For each planted defect that is representable, the negation
      (`¬ WellFormed bad`) is proved; a failed proof attempt is never the refutation. The claims are named, and the page
      says which one each world's status speaks to
    traces_to: [R-1, R-7, MG2, MG3]
    verified_by: >-
      `run.sh lean` exits 0 and writes capture files (each with the command that made it) for the declarations and
      `#print axioms`; a test reads them and asserts the names, a non-empty axiom list, no `sorryAx`; a planted edit of
      the complex data so that a face has a repeated edge makes `run.sh lean` exit non-zero on `WellFormed`, and a planted
      weakening of `WellFormed` to always-true is caught by the test that the degenerate complex's negation still checks
    validated_by: >-
      the proved proposition is one a reader can say aloud ("applying the boundary operator twice gives zero, mod 2") and
      is stronger than the closed-triangle shape, which the degenerate case (R9) shows
  - id: S0/WP25-R6
    text: >-
      The Lean complex is generated from the RDF, not typed by hand (Decision 1). A small restricted emitter reads the
      Turtle through SPARQL, resolves element names to indices, and writes only the data (`def cx : Complex := ...`); the
      proposition definitions are never generated. A name that cannot be resolved (a dangling boundary), an element of a
      type the emitter does not know, or a face without exactly three edges gives an explicit `unsupported` result naming
      the element and no Lean text. The emitter imports no Lean-side code and no language-model client
    traces_to: [R-2, R-3, R-5, MG3]
    verified_by: >-
      `run.sh bridge` exits 0 and writes `cx.lean` with the same SHA-256 twice; a test asserts the file equals the
      expected text for the clean complex; the dangling-boundary Turtle and the mistyped-edge Turtle each give
      `unsupported` with the element named and no file; a scan of `bridge/` finds no model client and no import of
      anything under `lean/`; a test asserts no generated file is imported by a hand-written proposition file except
      through the single data module
    validated_by: >-
      the emitter is a projection of the complex into Lean (B9) whose only power is to state a wrong complex, never a
      weaker claim, and the views say so
  - id: S0/WP25-R7
    text: >-
      The two worlds are bound to the same complex by an agreement check that is stated as a check, not a proof. The
      vertex, edge-endpoint and face-edge lists read from the elaborated Lean constant (printed from the environment, not
      typed) equal the lists SPARQL returns for the Turtle, and both equal the complex hash the statuses cite. Agreement
      is "not established" when any list differs or the Lean print is missing, and is never inferred from the Lean proof
      or from SHACL conformance
    traces_to: [R-2, R-7, MG3]
    verified_by: >-
      a test asserts agreement on the clean complex; a planted single-incidence change made only on the RDF side (a
      stale `cx.lean`) and one made only in `cx.lean` each turn agreement into "not established" with the differing
      element named
    validated_by: >-
      a reader can tell "both worlds looked at the same complex" from "both said yes"
  - id: S0/WP25-R8
    text: >-
      Four statuses are kept, each computed from one verdict record and its own evidence files, and no one substitutes for
      another: formal claim checked (Lean, with its route), export replay (route (b), below), shape conformance (SHACL, as
      R3 words it), and same complex (R7). A status with missing evidence reads "not established" or "no result" with its
      cause, never a default success; a checker crash or timeout is "no result". Each status cites the hashes of its
      evidence, and a status is "stale, not established" when an evidence hash no longer matches the current complex, shapes
      or Lean source. No status is named "valid", "verified", "confirmed" or "proved" unless it is the Lean one and Lean
      earned it
    traces_to: [R-1, R-7, R-11, MG3]
    verified_by: >-
      `pytest tests/test_status.py`: flipping the SHACL record leaves the other three unchanged; removing an evidence file
      gives "not established"; a fake checker that crashes and one that times out each give "no result" with the cause; a
      status that is computed twice from the same record is identical (one verdict, not two copies of it); editing a shapes
      or complex file after its record makes that status stale
    validated_by: >-
      the page shows four rows, and a reader can name, for each green row, the file that earns it
  - id: S0/WP25-R9
    text: >-
      The trust statement is a deliverable, in the log and on the page, as a two-column table: what a SHACL "conforms"
      establishes, and what it does not; what a Lean "checked" establishes, and what it does not; each "does not" row
      carries a witness from this package's own runs. At least these rows: (1) the closed-triangle shape is a SPARQL
      approximation, and the degenerate face (three distinct edges over the same two vertices) conforms while `WellFormed`
      is refuted by `decide` (a desk observation made while drafting this scope with pyshacl and the library's packaged
      shapes, to be rerun and confirmed or withdrawn by U0; withdrawn rows follow Decision 4); (2) conformance is only over
      the nodes the shapes target: a graph with no `kc:Complex` node, or an empty graph, conforms with the closure
      constraint never fired (a desk observation of the same kind); (3) OWL infers and does not report, so it cannot stand
      in for the shapes (R3); (4) a shapes file is code (`sh:sparql` runs queries) and a weakened one conforms more, so
      conformance is a statement about a named shapes hash; (5) the library's complexes are unoriented, so what Lean can
      claim is mod 2: orientation is a sign that the model does not carry; (6) neither world says the complex means what
      its domain meant (B4: this is the user's to confirm); (7) on disagreement Lean wins (B1). The Lean column's "does
      not" rows include: route (a) alone has the P2 hole (a claim file is code); the proof is about the generated instance
      and not the emitter or the library; the agreement check is a comparison, not a proof
    traces_to: [R-1, R-7, R-34, MG3, MG8]
    verified_by: >-
      a test over the structured trust records (not prose) asserts each row has a witness path that exists and a result
      that matches the run; a planted row with no witness fails the test; the degenerate-case row's two results are read
      from the SHACL record and the Lean capture, not typed into the table
    validated_by: >-
      the trust-reviewer, reading only the page, can state for each worlds' verdict what stands behind it and what it is
      exposed to
  - id: S0/WP25-R10
    text: >-
      Trust is explicit in the route sense too. Wherever the page or records say "Lean checked it" they name the route:
      (a) `lake env lean` on our own file in the container, the claim's own process, to which the P2 hole applies; or (b)
      independent kernel replay of an export: `leanchecker --from-export`, default and paranoid, as WP23 ran it, from one
      export of the named declarations with their dependencies, with declaration membership, the axiom inventory against
      {propext, Classical.choice, Quot.sound}, a freshness check (the export hash matches the source) and a check that each
      exported named statement has the type the source gives. Route (b) is cut to this one export and these two replays
      (Decision 2), and is all or nothing: one missing piece and the status is "not established". No download: if no export
      tool is in the image, route (b) is "could not run" and the finding goes to the ACE. Python-world code (third-party
      packages, and the shapes' SPARQL) is named as code that runs at import or at validation, trusted here by the lock's
      hashes and the network being off, labelled as a P2-kind hole. Isolation rule: no container that runs artefact code
      (the Lean claim file, the export run) writes, or mounts writably, anything trusted; output goes to a per-container
      scratch that the host copies and hashes; the Mathlib volume is read-only
    traces_to: [R-1, R-7, R-18, R-20, MG3, MG7]
    verified_by: >-
      `run.sh audit` exits 0 with `audit/report.json` (tool versions, commands, exit codes, report hashes, membership, axioms);
      a test asserts every Lean-check statement carries a route in {a, b} and a result in {accepted, rejected, could not run,
      no result}, and the P2 text is present wherever route (a) stands alone; a planted edit of a source declaration without a
      new export fails the freshness check; a planted export missing the claim declaration cannot be reported as covering it;
      a planted container run that mounts a trusted directory writably is refused by `run.sh hygiene`
    validated_by: >-
      the route (b) result says what was replayed and by whom, and a reader cannot take it as a claim about the library, the
      emitter, SHACL or the user's meaning
  - id: S0/WP25-R11
    text: >-
      A single self-contained local HTML page, generated from the records, shows the three worlds side by side with no
      network fetch. Conceptual: a drawn complex (inline SVG, from the Turtle), with each face and edge selectable and the
      defects drawn on their planted elements, plus the degenerate face drawn as what it is (two points and three arcs).
      Semantic-web: the RDF triples for the selected element, the SHACL record with its verdict and shapes hash, the SPARQL
      tables, and the OWL RL observation. Formal: the hand-written definitions, the generated data, the claims, the axioms,
      the route, and the four statuses. Selecting an element in one world selects it in the others; selecting a defect shows
      both worlds' verdicts for it next to each other, and the R9 table. Every word from another namespace is qualified
      (Lean's `theorem`, SHACL's "validation", the topology word "boundary operator" never "boundary" alone, which means
      B1 to B13 in glassbox), and no element of the page is built from unescaped record text
    traces_to: [R-9, R-15, R-16, MG8]
    verified_by: >-
      `run.sh views` generates `views/index.html`; `pytest tests/test_views.py` parses it and asserts no `http://` or
      `https://` resource, that every element id appears once in each world's markup, that each selection handler's target
      ids exist, that no status word outside the allowed lists appears, that a planted record string containing markup is
      escaped, and that a vocabulary check over the visible text finds no unqualified builder-namespace word from a fixed
      list; one browser-driven (or DOM-script) selection is found in the other two worlds, with no download
    validated_by: >-
      a reviewer, using the page with only the log open, travels from a planted defect to both worlds' verdicts and to the
      trust table, and can say why the two differ on the degenerate face
  - id: S0/WP25-R12
    text: >-
      Nine failure tests for this domain run in one runner, each with its expected observation and the observed result
      recorded; each is shown red with the defect injected and green without. (1) Open triangle (one face's three edges do
      not close): SHACL does not conform and Lean's `WellFormed` is refuted. (2) Mistyped edge (an edge typed as a vertex
      class, or bounded by a non-vertex): SHACL does not conform (the record names the shape); the emitter says
      `unsupported`; the log records whether OWL inference types it silently. (3) Dangling boundary (a face cites an edge
      not in the complex, or an edge cites a vertex that is not): SHACL does not conform (closure) and the emitter refuses
      naming the element; the formal status is "not established", not "refuted". (4) Degenerate triangle (three distinct
      edges over two vertices): SHACL conforms and Lean refutes; the page shows both and the table row; this case is expected
      to show a difference between the worlds, and the runner counts a difference shown as caught and a difference hidden
      as missed (if the witness is withdrawn under Decision 4, this row is replaced by the other witness U0 found, or
      dropped with the withdrawal recorded and the runner showing eight rows). (5) Vacuous conformance (no `kc:Complex`
      node, or an empty graph): SHACL conforms with nothing targeted and the record says "0 complexes targeted"; same
      complex is "not established". (6) Bridge drift (RDF changed, `cx.lean` not, or the reverse): agreement is "not
      established" naming the element. (7) Provenance mismatch (a record, table or figure citing another complex hash,
      another shapes hash or another library version than the current): validation fails and the status is stale. (8) A
      checker that crashes or times out (pyshacl raising, a SPARQL timeout, Lean killed at its cap): "no result" with its
      cause, never "conforms" or "checked". (9) An export that omits the claim declaration: the audit cannot be reported as
      covering it, and the replay status is "not established"
    traces_to: [R-1, R-4, R-7, R-34, MG3]
    verified_by: >-
      `run.sh failures` exits 0 and prints nine rows, each with the defect, the expected observation, the observed result
      and `caught`; a tenth planted case that is not injected shows `not triggered`; a runner built to ignore one defect
      exits non-zero; row 4 exits non-zero if the runner reports the two worlds as agreeing
    validated_by: >-
      the trust-reviewer's own added defect (a tenth, chosen by the reviewer) is caught, or the gap is a finding
  - id: S0/WP25-R13
    text: >-
      The work stays inside its zone and the rules of the repository: all files under `spikes/demo-knowledge-complex/`, its
      own pyproject.toml and uv.lock, no file in `src/`, no `git` change outside the directory, no network during a Lean or
      artefact run, no secrets, no host paths, no personal names beyond published authorship (the library's authors are cited
      by package name only), no AI attribution in commits or documents, and no model vendor named. Every container, image or
      volume the package creates is named `glassbox-` and removed after its run (the Mathlib volume excepted and listed); one
      Lean-heavy process at a time
    traces_to: [R-22, R-21, MG7]
    verified_by: >-
      `git diff --name-only <start-commit>..HEAD` lists only paths under `spikes/demo-knowledge-complex/`; `run.sh hygiene`
      exits 0 (no `src/` path, no container left running, no host path or vendor name in the tree, each created object
      named `glassbox-` and removed); the dependency list in `uv.lock` is recorded in LOG.md as a candidate for the
      custom-code ledger and trade-study rule (R-21) if the product adopts any of it
    validated_by: >-
      the PM's and the reviewer's diff agree, and the register-auditor's check of the branch finds nothing outside the zone
  - id: S0/WP25-R14
    text: >-
      LOG.md answers the question: when a knowledge complex is held as relational content (RDF, OWL, SHACL, SPARQL) and its
      structure is claimed in Lean, what does each world establish, where do they differ, and what must the interpretive
      runtime show a user so that "conforms" is never read as "proved"? It records what was run (commands, exit codes,
      hashes), what was seen (the degenerate and vacuous cases included, confirmed or withdrawn), each failed or
      could-not-run outcome, the library defects or surprises found (handed to their owner, not fixed here), and what the
      relational-content capability (S6) and the trust model must do as a result. DELIVERY.md lists deliverables, observations,
      the generated Lean and its hashes, the checks and the failure-test results, and gives the planned points against the
      realised ones per unit. The results are labelled desk and builder evidence, never counted toward R-30 or the user tests
    traces_to: [R-30, R-34, MG2, MG3, MG8]
    verified_by: >-
      every command in LOG.md reruns (`run.sh all`) and gives what the log records; a reviewer checks each claim in the
      findings against a file path and a hash
    validated_by: >-
      the ACE, reading LOG.md alone, can decide what the relational-content capability and the trust-model work take from it
blast_zone: ["spikes/demo-knowledge-complex/**"]
factoring:
  boundaries: [B1, B2, B4, B6, B7, B9, B13]
  capabilities_touched:
    - {capability: "the walking skeleton (throwaway under the spike rules) and the measured decisions it informs", owner: S0}
    - {capability: "relational content held in the Python runtime (named graphs; interpretive only, Lean wins), throwaway version only; findings handed to S6", owner: S6}
    - {capability: "the audit of floor items and the export route (wrapped tools only; findings handed to S2)", owner: S2}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests: []
team:
  - {role: researcher, units: 2, points: 3}
  - {role: lean-engineer, units: 2, points: 6}
  - {role: python-developer, units: 4, points: 14}
  - {role: test-engineer, units: 1, points: 4}
  - {role: reviewer, units: 9}
  - {role: trust-reviewer, units: 4}
depends_on: ["spikes/demo-sign-loss/ (read only, as prior art for the runner layout, the status discipline and route (b); it need not be accepted first)", "the image glassbox-skeleton and the volume glassbox-skeleton-mathlib (read only)", "WP25b (U4 to U8) also depends on the ACE's one-line go after WP25a's spine report"]
---

# S0/WP25: what does the shape check, and what does the proof say?

## Purpose

**The question.** When a knowledge complex is held as relational content (RDF, OWL, SHACL, SPARQL) and its structure is claimed in
Lean, what does each world establish, and where do they differ, so that a user who sees "conforms" never reads "proved"?

**The call it informs.** What the interpretive runtime must show beside relational content (S6's capability; the glossary says
"if a Python-side check (a SHACL shape, a sympy simplification) and Lean disagree, Lean wins"), and what the trust model says about
shape checks. This package makes that rule concrete: it looks for a case where the shape check and the proof really disagree, and
shows both. It decides nothing for the product.

**Type and shape.** T1 spike, delivered as a demonstrator under `spikes/demo-knowledge-complex/` with its `LOG.md`, beside the
rounding demonstrator in the queue. It does not wait on WP23's acceptance: it reads WP23 only as prior art, and copies from it
(inside this zone) only scripts whose behaviour it re-tests.

**Two halves.** The package is approved as two halves, each within the 21-point cap (no waiver):
- **WP25a, the spine (U0 to U3, 12 points):** the environment and lock, the complex, both worlds, the Lean claim and the bridge. It
  answers whether the two worlds differ. It ends at a gate with a spine report to the ACE.
- **WP25b (U4 to U8, 15 points):** statuses, the audit, the page, the failure runner and the log. It starts on the ACE's one-line go
  after the spine report, with no new scope round.

**Two desk observations, to be confirmed first.** While drafting this scope, the packaged core shapes of `knowledgecomplex`
were run with pyshacl on small graphs. Observed: a face over three distinct edges that all join the same two vertices
*conforms*, though it is not a triangle and the boundary operator applied twice is not zero mod 2; and a graph with the closure
constraint's target (`kc:Complex`) absent conforms with nothing checked. These were seen in a scratch run, not in this package: U0
reruns them first (Decision 4 says what happens if the first does not reproduce).

## Trust

This section is binding on every view and record.

| World | Word | What it is | What it can show | What it cannot show |
|---|---|---|---|---|
| Semantic web | conforms | pyshacl over the library's packaged shapes (with the inference the library sets), named by the shapes hash | the graph, as given, satisfies each constraint at each node the shapes target | structure beyond the constraints' approximation; anything at an untargeted or absent node; the complex's meaning |
| Semantic web | query result | a SPARQL table over the Turtle | what the graph says (counts, incidence) | that the graph is well-formed |
| Semantic web | inferred | owlrl's closure | what follows under OWL RL | a violation (open world): inference adds, it does not refuse |
| Formal, route (a) | checked | `lake env lean` on our own file in the image | the file elaborates and the kernel accepted it, in that process | anything against a claim file that is itself code (P2) |
| Formal, route (b) | replayed | independent kernel replay of an export by leanchecker | the exported declarations, with dependencies, type-check separately, and what axioms they use | the library, the emitter, SHACL, the user's meaning; a modified artefact (it is re-exported) |
| Bridge | same complex | a comparison of the lists read from Lean and from SPARQL | both worlds looked at the same data | that either is right |

Known holes, each labelled where it applies: a Lean claim file is code (P2); the shapes file and the third-party Python packages are
code that runs at validation and at import, trusted here by hashes and the network being off (R-20); a text scan is never the
guarantee; a checker that crashes or times out is "no result" with its cause. The complex is unoriented, so the formal claim is
mod 2: the sign is not in the model.

## Coverage

| Ask | Goal | Requirements |
|---|---|---|
| Python world is the semantic web: OWL, SHACL, SPARQL via rdflib, pyshacl, owlrl | G1 | R1, R2, R3, R4 |
| one small typed complex | G1 | R2 |
| a Lean claim about its structure | G2 | R5, R6 |
| the Python world reads the same complex | G1 | R6, R7 |
| planted defects caught in both worlds | G3 | R12 |
| the two statuses side by side, in three worlds | G5 | R8, R11 |
| the trust point: what SHACL conformance does and does not establish | G4 | R9, R10 |
| joins the demonstrator queue, no wait on WP23 | G6 | depends_on, R13, R14 |

## Units

Indicative; the PM plans them, each at most 8 points, test first, in disjoint files, each with a fresh reviewer. Points for the
trust-boundary units carry the WP23 lesson (below).

**WP25a, the spine (12 points)**

| Unit | Role | Pts | What | Files |
|---|---|---|---|---|
| U0 | researcher | 2 (+1 at most, Decision 4) | confirm the environment (R1); lock the PyPI packages; rerun the two desk observations with the library's API and raw pyshacl; confirm an export tool is in the image (no download); open LOG.md | `LOG.md` (start), `env/`, `pyproject.toml`, `uv.lock` |
| U1 | python-developer | 4 | the schema and the complex; Turtle; the defect generator; the SHACL, SPARQL and OWL RL records; the API-versus-raw comparison (R2, R3, R4) | `complex/`, `semweb/` |
| U2 | lean-engineer | 3 | the hand-written definitions and claims; `decide` proofs; the refuted negations for the representable defects; captures (R5) | `lean/`, run.sh targets `lean` |
| U3 | python-developer 3; trust-reviewer | 3 | the restricted emitter, `unsupported` results, the agreement check (R6, R7) | `bridge/` |

**WP25b (15 points), after the ACE's go**

| Unit | Role | Pts | What | Files |
|---|---|---|---|---|
| U4 | python-developer; trust-reviewer | 4 | one verdict record, four statuses, the trust table as structured records, stale detection (R8, R9) | `status/` |
| U5 | lean-engineer; trust-reviewer | 3 | one export, leanchecker (default and paranoid), membership, axioms, structural types, freshness; the isolation checks (R10) | `audit/` |
| U6 | python-developer | 3 | the three-worlds page from the records (R11) | `views/` |
| U7 | test-engineer | 4 | the nine failure tests in one runner, the hygiene target, delivery notes (R12, R13) | `tests/`, `run.sh` (runner targets), `DELIVERY.md` |
| U8 | researcher | 1 | LOG.md's answer and findings (R14) | `LOG.md` |

Order *(default)*: U0, U1, U2, U3 (WP25a), the gate, then U4 and U5, then U6, U7 and U8 (WP25b). Total **27 points** planned (28 if
U0's extra point is spent).

**Estimated with the WP23 lessons in view** (`spikes/demo-sign-loss/DELIVERY.md`, "Points overran": 29 planned, about 46
realised). Three causes there, each priced here:
1. *Status honesty.* The status unit was 3 points and ran about 8. Here it is U4 at 4 points and it starts from one verdict
   record, with stale detection and the no-result paths in the first test, so the returns that came from rows-not-verdict, two copies of
   one verdict and unchecked evidence binding are in scope from the start.
2. *A trust spine built to all-or-nothing.* Route (b) was scoped at route (a) effort and cost 5 for 3. Here U5 is 3 points for
   one export and leanchecker only (default and paranoid), with the all-or-nothing standard written into R10; lean4lean and the
   comparator are not repeated.
3. *Review mutants.* Each survivor cost a fix pass. U7 is 4 (was 3); the mutation targets are named in R12 (each defect is also a
   mutant of the checkers).
**Expect 27 to 34 points realised** (the WP23 overrun was 1.6 times on the units that had trust content; applied to U3, U4, U5 and U7,
the 14 points that carry it, the estimate is 27 plus about 7). The planned 27 is the number the ACE approved against; the PM reports
realised against planned per unit in DELIVERY.md. An overrun that would take a half past the 21-point cap stops that half and goes to
the ACE.

## Gates

- **Gate A (after U3, WP25a's close).** The PM sends the ACE a spine report: the two desk observations confirmed, withdrawn or
  replaced (Decision 4); the clean complex's `WellFormed` and counts checked by route (a); the emitter's output and the agreement check;
  the SHACL, SPARQL and OWL RL records; points planned against realised; any library defect found. WP25b does not start until the ACE's
  one-line go is in the register. No new scope round is needed for the go.
- **Stop conditions at Gate A, and during WP25a.** The library cannot be locked on arm64 with hashes; the emitter cannot be kept to
  data only; the witness is neither reproduced nor replaced (Decision 4, told to the ACE before U1). The PM stops and reports; it does not
  start WP25b.
- **Gate B (acceptance).** WP25b's close: R1 to R14 verified, the log's answer, the ACE with the trust-reviewer accepts.
- A unit that fails its review twice for the same reason stops the half and goes to the ACE.

## Team

T1 template (`org/work-package-types.yaml`): researcher, reviewer, and one developer from a list.

- **researcher**, 2 units, 3 points (U0, U8). The environment, the confirmation of the desk observations, the log's answer.
- **reviewer**, every unit, a fresh one each time, never the builder.
- **Developers, three where the template gives one.** *Reason:* the work crosses Lean and Python, and a test author separate from the
  builders catches what the builders' tests do not (the WP23 experience). lean-engineer (U2, U5), python-developer (U1, U3, U4, U6),
  test-engineer (U7).
- **trust-reviewer**, additionally, on U3, U4, U5 and at acceptance: the bridge, the statuses and the export audit are trust-boundary
  matters (B1, B2, B4, B6, B9, B13).

**Cap.** Each half is within the 21-point package cap (`org/SCOPES.md` §2 rule 4): WP25a 12 points (13 with U0's extra point), WP25b 15.
No waiver is asked. The hour box (`spike_hours`, 8) is still exceeded by either half's estimated hours at about one hour a point; the
PM sets a time box per half, and yields the machine to other work as it has to.

## Definition of good

- A reader can open one page, pick the degenerate face, and see two true statements side by side: the shapes say "conforms"; the proof
  says "refuted"; and a table says, with witnesses, why both are honest (or, if the witness is withdrawn, the log says why and what shows
  the difference instead).
- Every status has its own evidence, names its route, and is stale when its evidence changes; no shape result, query or inference stands
  in for a Lean one, and none of them is called "valid".
- The Lean claims are about the same complex the RDF holds, and the page says how that is known (a comparison) and how it is not (a proof).
- The Lean definitions are written once by hand; the only generated file is data.
- LOG.md makes the call's input usable without the code.

## Definition of good enough

Goals G1 to G6 with every check rerun inside this package, with:

1. R1 to R14 verified, with the runs' outputs pasted in LOG.md, and the reviewer's rerun agreeing;
2. the two desk observations confirmed or withdrawn, in LOG.md, with the command and the hash;
3. `WellFormed` and the counts checked for the clean complex by route (a) and replayed by route (b), with no `sorryAx`;
4. all nine failure tests red when injected and green without, and the degenerate-case row showing a difference between the worlds, or
   LOG.md explaining why it could not be shown (Decision 4);
5. four statuses shown separately, none named "valid" or "verified" for a shape result;
6. no file outside `spikes/demo-knowledge-complex/`, no large binary committed, no host path or vendor name in the tree.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above (LOG.md and DELIVERY.md under
`spikes/demo-knowledge-complex/`, and the ACE's register line).

- **Open item** means an entry in the list headed "Open items" in DELIVERY.md, each with its owner and what would close it; no open
  item remains when that list is empty or every entry on it is handed to a named owner outside this package and recorded as handed.
- **Route (b) could not run.** Good enough item 3 counts as met without route (b) only when the "could not run" finding, with its cause,
  has been handed to the ACE and recorded in DELIVERY.md; every claim then reads "route (a) only", with the P2 caveat, wherever it is
  stated (records, page, log).

## Agent's defaults

- *(default)* The package id is S0/WP25, assigned by the ACE. Layout: `complex/`, `semweb/`, `lean/`, `bridge/`, `status/`, `audit/`,
  `views/`, `env/`, `tests/`, `run.sh`, `LOG.md`, `DELIVERY.md`. One runner `run.sh <target>` with targets `env`, `build`, `semweb`,
  `lean`, `bridge`, `audit`, `views`, `failures`, `hygiene`, `all`, as WP23's (a unit adds a target by adding `<dir>/steps/<target>.sh`).
- *(default)* **The complex is the four-vertex, five-edge, two-face disk** (two triangles on a shared edge), not the 32-vertex, 70-edge,
  35-face worked complex. *Why:* the worked complex is a markdown-backed knowledge base with a build cache, file parsers and a
  topology-analysis stack (GUDHI) that exist to serve a documentation workflow, none of which the question needs; its size makes
  `decide` slow and the page unreadable, and a planted defect cannot be pointed at. The small complex reads on one screen, each defect is
  one edit, the Lean kernel checks it in moments, and the library's own tests use the same scale. The Lean definitions are general, so
  a larger complex changes only the data. The hollow tetrahedron (4, 6, 4; Euler characteristic 2; every edge on two faces) is the
  natural second complex and is not built here.
- *(default)* The Lean definitions use `Fin` indices and `ZMod 2`, and the proofs use `decide`; no Mathlib theorem is imported beyond
  what `ZMod` and `Fin` need, and the unit records the import set.
- *(default)* The library's core shapes and ontology are used as packaged; the unit copies no shape text into the package (the packaged
  files are read from the installed library and hashed). The one query of our own (each face's six boundary-vertex slots) is the
  package's own and is not offered as a fix for the shape.
- *(default)* SPARQL is run through the library's named queries where one exists, so the package exercises the library's surface, and
  through rdflib directly for the one query of our own.
- *(default)* Python targets run `UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project spikes/demo-knowledge-complex`;
  locking is a separate, named step that is the only one allowed the network, and its output (`uv.lock`) is what the rest uses.
  Interpreter 3.12, as WP23 (the library needs 3.11 or later).
- *(default)* Route (b) is one export and `leanchecker --from-export` in its default and paranoid forms, adapted from WP23's audit
  scripts (copied in this zone at a pinned commit and re-tested, not imported).
- *(default)* Lean captures use the printed environment form for the data constant, as WP23 did for the declaration types.
- *(default)* Findings that need another owner (S6's relational content, S2's export route, the library's own shapes) are listed in LOG.md
  for the ACE to hand over; this package files nothing in another subsystem and opens no issue in the library's repository.
- *(default)* Vocabulary: "boundary operator" for ∂ (never "boundary" alone); "complex" is the topology word, qualified "knowledge complex"
  where the library is meant; "validation" only as "SHACL validation", never alone; "theorem" only as Lean's; user-facing words are
  glassbox core's, with every other namespace's word qualified (`docs/glossary.md` §0). The package is not the topology module (MG6) and
  does not claim to be.
- *(default)* Trace: no mission requirement names the semantic-web world or the knowledge complex. The nearest are R-1 and B1 (statuses
  from Lean; Python-side checks stay interpretive and Lean wins), R-34 (fidelity: surface what the tool chose, here the shape's
  approximation and the unoriented simplification), R-7 (labels), R-20 and R-21 (code that runs at import; new dependencies need a trade
  study before the product adopts them, so this spike records its dependency list for that). R-30 bars counting these results.

## Decisions (ACE, register 0118705)

The ACE approved the draft with these rulings. None is open.

1. **First Lean claim.** `WellFormed` (boundary closure plus the boundary operator applied twice is zero, over ZMod 2) is first, with the
   counts and Euler characteristic second. The data is generated from the RDF by the emitter (R6), with the propositions written by hand
   once. (Taken as recommended; this also settles the hand-or-generate question.)
2. **Route (b)** is cut to one export with leanchecker, default and paranoid (R10, U5). If the image has no export tool, route (b)
   reports "could not run" and the finding goes to the ACE; nothing is downloaded.
3. **Split at the spine.** WP25a is U0 to U3 (12 points); WP25b is U4 to U8 (15 points). Both are approved now. WP25b starts on the ACE's
   one-line go after WP25a's spine report, with no new scope round. Each half is within the 21-point cap, so no waiver is asked.
4. **The witness.** If U0 does not reproduce the degenerate-face witness, U0 gets at most one more point to find another. Failing that,
   the differing-verdicts goal (G3's "shape misses" part and G4's witness row) is withdrawn, and the ACE is told before U1 starts. R9 row
   (1) and R12 row 4 follow the withdrawal as those requirements say.

No question is open about pulling `knowledgecomplex` and its dependencies from PyPI into the spike's own locked uv project: the ACE has
decided it (R1), and the lock with its hashes is the record.

## Revision 1 (the trust review, held after approval; the PM's fold-in, sent with the Gate A report)

The trust review of this scope found it PASS WITH CONDITIONS. The conditions are folded in here; where this section and the text above
differ, this section governs.

1. **Attendance.** The approval line above is corrected: the trust review was held after approval and stands as the attendance.
2. **B6, no back-flow (WP25b, U10).** The emitter (projection, RDF to Lean) and the Lean-print reader (reflection, Lean to the
   agreement check) are split into modules under `bridge/` that do not import each other; a test asserts it by reading their import
   graphs. A test asserts that no Lean claim file imports anything generated except the data module. A planted back-flow (the emitter
   reading the Lean print, or a claim file importing a generated module other than the data module) fails a named test.
3. **The B13 floor (WP25b, U10).** A scan of the claim and data modules for `notation`, `macro`, `macro_rules`, `syntax`, `elab`,
   `implemented_by`, `extern`, `partial`, `unsafe` and `opaque`, with one plant for each word. The scan is a hint and never the
   guarantee: the guarantee is the gate that compares each declared type, as an `Expr`, with the harness's own, and checks where each of
   its constants comes from (U2, U2b). U2's global-notation hole is the case this floor names.
4. **Isolation at Gate A.** The hygiene target and the writable-mount plant (R10's last check; R13's `run.sh hygiene`) move from U7 into
   WP25a, as unit U9 (test-engineer, 3 points), because containers already run in WP25a. U7 keeps the failure runner and delivery notes.
5. **Definition of done.** "Open item" and route (b) "could not run" are defined in the definition of done above.
6. **R6's scan.** The scan of `bridge/` for a model client and for imports from `lean/` is a hint; the guarantee is the pinned, hashed
   imports of the lock and the network being off.

**Units added in WP25a after approval**, each with its own log file under `log/` (LOG.md is kept as an index):

| Unit | Role | Pts | What | Files |
|---|---|---|---|---|
| U2b | lean-engineer; trust-reviewer | 2 (+1) | the gate checks where each constant comes from and the claim module's exact imports, refuses `prelude`, and pins `KC/Cx.lean` and `KC/Basic.lean` (a forged-prelude claim file was accepted before) | `lean/`, `log/U2b.md` |
| U9 | test-engineer | 3 | `run.sh hygiene`, one mount policy that every container launch passes, and the writable-mount plants (condition 4) | `hygiene/`, `tests/test_hygiene*`, launch call sites, `log/U9.md` |

Unit ids are numbers (`org/schemas/_defs.schema.yaml`: letters belong to packages); U2b keeps its name as merged, and later follow-ups
take U10 and up. The LOG.md index maps each name to its log file.

**Points.** WP25a realised about 30.5 against 12 planned, over the 21-point cap; the overrun is in the trust fixes found in review
(U2's output-folder leak and gate macro, U3's forged `Cx.lean`, the prelude hole, U9's mount policy). Under the cap rule above it went to
the ACE, who raised WP25a's cap from 21 to 30 points (register line 207) and accepted the half point over it at Gate A (register line
208). DELIVERY.md gives the per-unit figures.

## Revision 2 (Gate A, the ACE's rulings, register line 208)

Gate A passed. The remaining work is split into two halves; where this section and the text above differ, this section governs.

**WP25b, cap 21, started at Gate A.** The trust spine's second part: one verdict record and route (b), with the trust items carried
from WP25a.

| Unit | Role | Pts | What | Files |
|---|---|---|---|---|
| U4 | python-developer; trust-reviewer | 8 | one verdict record, four statuses, the trust table as structured records, stale detection (R8, R9); it refuses a Lean result whose pin was overridden (A1, consumer side) | `status/`, `tests/test_status*`, `log/U4.md` |
| U5 | lean-engineer; trust-reviewer | 7 | one export, leanchecker default and paranoid, membership, axioms, structural types, freshness (R10), which closes the forged-output hole (P2) for the named claims; in `lean/`: a pin override marks the run not ok (A1, producer side) and a plant for the pin check after the container (C) | `audit/`, `lean/`, `log/U5.md` |
| U10 | python-developer; trust-reviewer | 5 | condition 2 (the B6 split of `bridge/` and the back-flow plant), condition 3 (the B13 scan as a hint, one plant per word), the `KC/Cx.lean` pin cross-checked against the bridge's pin (D), and U9's five carried items (the image pinned by the policy, refused and duplicate targets, an isolated test of the policy answer's terminator, `KC_POLICY_PLACES_ROOT` recorded or confined, a symlinked marker refused) | `bridge/`, `hygiene/`, `tests/`, `log/U10.md` |

Planned 20. A cap crossing is reported to the ACE when it happens.

**WP25c, cap 10, starts only on the ACE's go at WP25b's end**, when the ACE weighs the page against the demonstrator's purpose: U6 (the
three-worlds page, R11), U7 (the failure runner and DELIVERY.md, R12 and R14's delivery part; hygiene is already U9's, so U7 is
trimmed to the runner and the delivery notes), U8 (LOG.md's answer and findings, R14). Gate B (acceptance) follows WP25c.

**Issues.** None is filed from this package now: Lean backs none of the five library surprises or witness (b), and the ACE's standing
authorisation covers Lean-backed issues only. They are findings in DELIVERY.md; a Lean-backed one found in U4 or U5 goes to the ACE.

**Habits.** A fresh trust reviewer per trust unit; unit ids by number (U10 and up); one log file per unit under `log/`, indexed in
LOG.md.
