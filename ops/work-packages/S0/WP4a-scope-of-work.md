---
id: S0/WP4a
title: the decomposition, the capability map and the logical decisions
type: T3
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work), with the architecture reviewer (a T3 and a subsystem-and-contract item) and the trust reviewer (it touches B1 to B5, B7, B8, B10 to B13) attending; in the register
acceptance: the ACE, in ops/records/S0/WP4a.yaml and the register, with the architecture reviewer and the trust reviewer
goals:
  - id: S0/WP4a-G1
    text: >-
      the subsystem decomposition S1 to S10 is confirmed or revised on stated grounds, each subsystem kept, merged or split
      with its reason, so that the PMs active in phase 2 fit `pm_sessions` and no subsystem is left without a capability
  - id: S0/WP4a-G2
    text: >-
      the capability map exists with one owner per capability and, beside it, one owner per build unit (each Lean, Rust
      and Python package), checked by a test that plants the duplicates
  - id: S0/WP4a-G3
    text: >-
      the logical decisions that need no measurement are recorded, each with what it guarantees, what it cannot
      guarantee and the negative tests the contracts must carry: one Lean library owns status, labels and their
      aggregation and Rust relays its typed output; what B3 and B5 can guarantee over plain MCP; `links/` and `record/`
      as plain YAML
  - id: S0/WP4a-G4
    text: >-
      the domain module manifest has a schema and a loading lifecycle that S9 can build the module contract on, with
      valid examples and planted invalid ones, including the two B8 violations
  - id: S0/WP4a-G5
    text: >-
      the N-squared matrix of contract pairs is complete and sizes S10's integration suite, and each of the eight
      external interfaces has the form of its contract and its adapter test decided, with WebAssembly recorded as deferred
non_goals:
  - "the walk of U1 to U4 through the capability map and the contracts (R-39) and the paper fit of one representative claim per DSG client domain (R-40): split out as S0/WP4c by the ACE (see Split: S0/WP4c)"
  - "the decisions that need measurement: the reflection intermediate representation, the Rust-Python transport, the REPL pool keys, the shared Mathlib cache, the session lease (S0/WP4b); each is left out of the logical decisions and named there as provisional"
  - "the interface contracts, their Hosting sections and their fakes, including the external-interface contracts and the status library's typed contract (S0/WPn+1a and WPn+1b); this package decides their form and list and names the negative tests, it writes no contract"
  - "the eight external interfaces' contracts and adapter tests: this package fixes only the FORM and the LIST (the ACE's answer); the contracts, fakes and adapter tests stay in S0/WPn+1b"
  - "any code that is kept: Lean, Rust, Python beyond the design-record tests and the schema's validation (R-22); the manifest's loader is S9's, and the status library is S2's"
  - "merging or splitting a subsystem in mission.yaml: this package proposes; the merge or split is the ACE's logged call, and mission.yaml is brought in line at the milestone PR (org/missions/1/MISSION.md, Subsystems)"
  - "the PM start order and the subsystems' initial scopes (S0/WPn+2); the trade studies (S0/WP11..n); the verification and validation plan and the hazard analysis (S0/WP19)"
  - "the custom-code ledger's entries: the build-unit column names who owns each package, the ledger records how large and what breaks on a bump (R-21)"
deliverables:
  - {id: S0/WP4a-D1, path: docs/design/decomposition.md, serves: [S0/WP4a-G1]}
  - {id: S0/WP4a-D2, path: docs/design/capability-map.yaml, serves: [S0/WP4a-G1, S0/WP4a-G2]}
  - {id: S0/WP4a-D3, path: org/schemas/capability-map.schema.yaml, serves: [S0/WP4a-G2]}   # the `build_units` property only
  - {id: S0/WP4a-D4, path: docs/design/logical-decisions.md, serves: [S0/WP4a-G3]}
  - {id: S0/WP4a-D5, path: docs/design/module-manifest.md, serves: [S0/WP4a-G4]}
  - {id: S0/WP4a-D6, path: docs/design/module-manifest.schema.yaml, serves: [S0/WP4a-G4]}
  - {id: S0/WP4a-D7, path: docs/design/module-manifest-examples/, serves: [S0/WP4a-G4]}
  - {id: S0/WP4a-D8, path: docs/design/contract-matrix.yaml, serves: [S0/WP4a-G5]}
  - {id: S0/WP4a-D9, path: docs/design/external-interfaces.md, serves: [S0/WP4a-G5]}
  - {id: S0/WP4a-D10, path: tests/design/, serves: [S0/WP4a-G2, S0/WP4a-G3, S0/WP4a-G4, S0/WP4a-G5]}
requirements:
  - id: S0/WP4a-R1
    text: >-
      `docs/design/decomposition.md` has one row for each of S1 to S10 giving its verdict (keep, merge into <S>, split
      into <names>) and the reason from the capability map, and a merge proposal, if any, that brings the PMs active in
      phase 2 within `pm_sessions` (`ops/limits.yaml`, 6 including S0's two). It maps each of the open items of
      `docs/users.md` §8 that MISSION.md's phase 1 lists (items 1, 2, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 18, 19, 20, 22
      and 23) to the one subsystem that settles it
    traces_to: [R-25, R-27, MG1]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run pytest tests/design/test_design_record.py -k decomposition` exits 0: one
      row per subsystem id in org/missions/1/mission.yaml (S1 to S10), a verdict from the fixed list, a merge names
      an existing target, the listed items each name exactly one owner; the planted cases (a subsystem missing, a merge
      into a subsystem that does not exist, an item with two owners) each fail with a named message
    validated_by: >-
      a reviewer takes any three of the listed items and finds the one subsystem whose scope would hold it, and the
      active-PM count after merges is shown against the cap
  - id: S0/WP4a-R2
    text: >-
      `docs/design/capability-map.yaml` lists every capability of the mission's subsystems (`org/missions/1/mission.yaml`,
      `subsystems`) and of the context documents' building blocks (the three runtimes, projection, reflection, labels,
      the repository, the client side), each with exactly one owner S0 to S10, the contract that carries it where another
      subsystem consumes it, and its consumers. No capability is listed twice, and none is owned by a subsystem the
      decomposition merged away
    traces_to: [R-27, R-26, MG7]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0 with the file now present (its
      `xref-capability-owner` rule runs), and `uv run pytest tests/design/test_capability_map.py` exits 0; the planted
      maps under tests/design/fixtures/capability_map/ (two owners, an unknown owner, a merged-away owner, a capability
      listed twice) each fail with a named message
    validated_by: >-
      every subsystem's 'what' in the mission's list (S1 to S10) finds its capabilities in the
      map and none is in two; the ACE's rule-1 check at each later scope approval reads this file
  - id: S0/WP4a-R3
    text: >-
      The capability map carries a build-unit column: each capability names the build units that implement it, each
      build unit being one Lean package, one Rust crate or one Python package with its kind and name, and each build unit
      appears under exactly one owner across the whole map. The schema's new `build_units` property is optional for a
      capability that no code implements yet, and allows no other new property
    traces_to: [R-27, R-21, MG7]
    verified_by: >-
      `uv run pytest tests/design/test_capability_map.py -k build_unit` exits 0: the real map passes; a planted map with
      one package under two owners, one with a kind other than lean, rust or python, and one with a property the schema
      does not name are each refused; `uv run org/tools/records.py check` exits 0 (the schema change keeps every other
      record valid)
    validated_by: >-
      a PM cutting units can name, from the map alone, the package a unit writes into and the one owner who holds it,
      and S2's Lean, Rust and Python packages are listed apart (Rust never restates Lean's status, WP4a-R4)
  - id: S0/WP4a-R4
    text: >-
      Logical decision 1 is recorded: exactly one Lean library, owned by S2 and run by `verify` with Lean and Lake alone
      (R-18), computes each declaration's status, label and their aggregation up the levels, and emits them as typed
      output; the Rust layer may relay, route and store that output and may not compare, classify, aggregate, default or
      parse any of it as text. The library extracts and formats with Lean's own metaprograms and wraps Lean's own audit;
      it builds no checker (B7). The record states the fields of the typed output at the level of names and meanings,
      and the audit part of the label carries `export_check` (`accepted`, `rejected` or `no_result` with a cause). The
      library runs the export route (`lake check --paranoid` or the comparator) in the worker hosting it, or, where another
      component runs it, that component hands the route's raw exit status and output to the library unread and the
      library alone judges the outcome; no Rust actor (rust, transport, worker, surface, relay, reader, the Rust parts of
      `verify`) reads, derives, chooses, defaults, fills in or compares an `export_check` value or the caption, or runs
      the route other than as an opaque relay of the library's typed request. No status or audit result rests on
      `#print axioms` output, `collectAxioms` or the exit status of the checked file, alone or together. Sources: the
      ACE's call on the audit floor, register line 120, which says no status rests on `#print axioms` or the exit
      status alone (its reading here, that `collectAxioms` is covered and that the rule holds alone or together, and
      that it covers audit results, is the ACE's ruling as carried in the design record); the ACE's ruling on
      `export_check`, register line 121, with its definition of `accepted` and the cause "not run" as corrected in the
      design record. `accepted` means the route ended without rejecting and every declaration of the level is present
      in the checked export. Before the route has run the library emits `export_check` as `no_result` with cause "not
      run"; a transport timeout or crash of the export route yields the reply-level `no_result`, never an
      `export_check` value. The surface shows `export_check` exactly as the library emitted it, and the library emits
      the caption "not confirmed by the export route" for any value but `accepted`; every surface (status, label,
      report, `verify` output) shows that caption beside the status, and for a `no_result` it also shows "no result"
      and the cause, the caption never replacing them. On the interactive path `proved` may be emitted while
      `export_check` is not yet `accepted`; `verify`, any stored or exported record and any release claim require
      `accepted`, the library's typed output says whether they may proceed, and Rust relays that and never compares
      `export_check`.
      The typed output has a variant outside the status set, `no_result` with a cause (timeout, crash, malformed reply, unparseable input, and for `export_check` also not run),
      that is emitted by the component that meets the failure and only relayed by the rest: the transport emits it for a timeout
      or crash, the reader that fails to parse a record file (S7's Rust reader, S8's Lean reader; cause unparseable input), or the Lean library for a typed request it cannot parse (ACE ruling on the U3 decomposition, register line 119). The Rust layer may check the library's reply
      against the typed schema and emit `no_result` for a reply that fails it (validating typed output, which is not
      parsing status text). That schema is the library's own, which Rust neither owns nor narrows, so Rust cannot decide
      a status: `no_result` is outside the status set and at worst Rust withholds a valid one. Nothing may render it as a status, as "not proved", as "failed" or as "unconfirmed": the surface shows "no result"
      and the cause. Neither the Rust layer nor the worker ever writes `unknown`, any member of the status
      set, any `export_check` value or the caption. The validation status, including *unconfirmed* (B4, R-42), is computed by the Lean library from the record and
      the Rust layer only reads it: where no Confirm is found the library's own output says unconfirmed, and a record
      that cannot be parsed yields `no_result`, emitted by whichever reader fails to parse the record file (S7's Rust reader or S8's Lean reader; a Rust reader never emits a status, never unconfirmed and never confirmed) and relayed unchanged by whatever carries it (the transport for the Rust layer, the verify output for S8), never unconfirmed and never confirmed. The record states the negative tests the
      contracts must carry: a fake Lean emitter's verdict passes through Rust unchanged; no Rust crate parses status text;
      an LLM's text claiming a proof is never reported as a status; aggregation up the levels never drops a floor item (one
      planted declaration of each kind of floor item in the glossary, at least `sorry`, a user `axiom`, `partial def`,
      `implemented_by`, `extern`, `opaque` and `native_decide`, beneath a component each appears in its label, B13);
      "no_result is never rendered as a status, as not proved or as failed"; "an unparseable record yields no_result,
      never unconfirmed or confirmed"; "a Rust reader's no_result for an unparseable record file is never a status"; "on a schema failure Rust emits only no_result, never a status, a partial status or
      unknown, and never for a reply that passes the schema"; "a planted declaration whose elaboration is interrupted
      (17691's interrupt case), absent from the checked export while `#print axioms` prints no axioms and the exit
      status is 0, gets an `export_check` that is not `accepted` because the declaration is absent, and its audit is not
      shown as confirmed by the export route"; "a planted pair of library modules (17089's two-module case) whose third
      module proves `False` while `#print axioms` prints no axioms gets an `export_check` that is not `accepted`, and
      its audit is not shown as confirmed by the export route" (both run against the real toolchain, a fake cannot stand
      in for them, and a case that does not reproduce on the pinned toolchain is recorded as such and stays as a plant);
      "a fake Lean emitter's `export_check` and caption pass through Rust unchanged, and no Rust crate writes, defaults
      or compares an `export_check` value";
      a fake's verdict is test input and no contract test with a fake is evidence that a status came from Lean
    traces_to: [R-1, R-7, R-17, R-42, MG3]
    verified_by: >-
      `uv run pytest tests/design/test_design_record.py -k LD1` exits 0: the section has its fixed sub-headings (Decision,
      Guarantees, Does not guarantee, Alternatives refused, Negative tests for the contracts, Provisional until) and each
      is non-empty; the typed fields name status, floor items, label parts, validation status and `no_result` with its
      cause; the negative tests above are present by their stated titles. The same command run over the planted documents
      under tests/design/fixtures/record/ is shown red, each with its named message: an LD1 with an empty Does not
      guarantee, an LD1 missing one of the negative-test titles, an LD1 that lets Rust write `unknown` or compute
      unconfirmed, an LD1 with no `no_result` variant, an LD1 that lets `no_result` render as "failed" or as "unconfirmed", an LD1 that names the transport as the emitter for an unparseable record, an LD1 in which a Rust reader yields a status or unconfirmed for an unparseable record file, an LD1 that lets Rust emit a status or `unknown` on a schema failure. Each planted fixture carries the rendering table or rule text that the form test reads for the forbidden mapping (a `no_result` row mapped to "failed", "not proved" or "unconfirmed" fails it; the test keeps the phrase list, as for LD2). These tests prove the form; the trust reviewer's reading against B1,
      B7, B11, B13 and R-42 (yes/no questions in the brief, each answered in the review) proves the content
    validated_by: >-
      S0/WPn+1a can write the status contract and its fake's contract test straight from this section, without asking
      what Rust may do with a status or who says *unknown* or *unconfirmed*
  - id: S0/WP4a-R5
    text: >-
      Logical decision 2 is recorded: what B3 and B5 can guarantee over plain MCP. A Confirm is a tool call that carries
      the reflection's id, the hash of the Lean artefact it was derived from, the level and the responsible agent
      designated by the user; it is refused for an unknown reflection id, for a hash that no longer matches the artefact,
      for a reflection of an earlier revision of the claim, for a second Confirm of the same id (replay), for a
      responsible agent that the user's designation step did not name, and when the call is a commit. B3 is split in
      the record: the server-side half (derivation deterministic and LLM-free, an id, a hash, the issued copy; testable)
      is stated apart from the presentation half (unaltered presentation; not guaranteeable over plain MCP). What the
      server guarantees (it records only a Confirm that cites a reflection it issued for that hash and revision, once,
      and stores the reflection as issued beside the Confirm) is stated apart from what it cannot guarantee over plain
      MCP: that the client displayed the structured content unaltered; that the responsible agent read it; caller
      identity (plain MCP does not authenticate who calls `confirm`, so the drafting model in the same session, which
      receives the id and hash as tool output, can call it; the pin proves only that the caller held the issued id and
      hash, and says nothing about whether the claim means what was intended); designation provenance (the server can
      check the named agent is in the designated set, not who put it there); relay through an assistant (a model between
      glassbox and the human can paraphrase or omit the reflection, and the server cannot see it). Against a client that
      alters a reflection, glassbox detects nothing at run time: the id and hash are intact and the stored copy is the
      issued one. Each gap names its residual check: a test-time check (the client matrix's rendering check, S0/WP7b;
      until it has run, the presentation rows read "not measured") and a later human comparison of the stored copy with
      what the client showed. Any skeleton result cited is a finding that informs the design, never acceptance evidence
    traces_to: [R-2, R-4, R-11, R-36, MG3, MG5]
    verified_by: >-
      `uv run pytest tests/design/test_design_record.py -k LD2` exits 0: the fixed sub-headings are present and non-empty;
      the Confirm's four inputs and the six refusals are each named; the Guarantees and Does not guarantee lists share no
      item; Does not guarantee holds at least the five gaps above by their titles; each item there names its residual
      check; no item under a client-alteration gap claims glassbox "detects" it (the record says it "cannot see" it; a test must not fail on that sentence). The same command run over the planted
      documents under tests/design/fixtures/record/ is shown red, each with its named message: a Guarantees item
      containing a client-behaviour phrase (the test keeps the phrase list: "displayed", "shown", "read by", "rendered"),
      an item in both lists, a Does not guarantee item with no residual check, a Does not guarantee list missing caller
      identity, and an LD2 saying glassbox detects an altered reflection. These tests prove the form; the trust reviewer's
      reading (no item under Guarantees depends on client or caller behaviour) proves the content
    validated_by: >-
      a reviewer shown a client that alters a reflection, or a drafting model that calls `confirm`, can say from the
      record that glassbox cannot see either at run time and what the residual checks are, and S0/WPn+1a can write the
      Confirm contract's negative tests (replay, stale hash, undesignated agent) from it
  - id: S0/WP4a-R6
    text: >-
      Logical decision 3 is recorded: `links/` and `record/` are plain YAML in the user's repository, readable by a human
      and by `verify`, with no database, binary or tool-specific format; the record says what each carries at the level
      of fields and meanings (which Lean declarations project which inputs, which reflection came from which Lean,
      the Confirm and who made it, the level), that a commit never writes a Confirm, and shows one example file of each.
      Because `verify` runs with Lean and Lake alone (R-18) a Lean reader parses these files while the design tests use
      PyYAML, so the record names a restricted YAML subset (block mappings and sequences, plain strings quoted where
      they could read as another type, no anchors, aliases, tags or duplicate keys, no implicit typing such as `no` or
      `1e3`) and requires both readers to refuse anything outside it. It says what provenance the files carry and do not:
      the files are plain text that anyone with write access can edit and carry no signature; `verify` can re-derive the
      reflection and detect a Confirm whose hash does not match (tamper of content), and cannot detect a hand-written
      Confirm whose fields are consistent; the residual is git history and the user's review of the diff. The negative
      tests the contracts must carry include a same-document test in both readers (S7's and S8's contracts) and, in both, that a file the reader cannot parse yields `no_result` from that reader, never a status (S8's Lean reader refuses a file outside the subset with `no_result`)
    traces_to: [R-11, R-13, R-4, R-18, MG4]
    verified_by: >-
      `uv run pytest tests/design/test_design_record.py -k LD3` exits 0: fixed sub-headings present; the two example
      files parse with a strict loader kept in the tests (it refuses duplicate keys, anchors, aliases, tags and implicit typing) and carry
      the fields the record names; the record's Does not guarantee names the forged-but-consistent Confirm. The same
      command over the planted files under tests/design/fixtures/record/ is shown red, each refused with a named
      message: a duplicate key (PyYAML's safe loader alone would keep the last), an anchor and alias, a tag, an
      implicit-typed agent name (`no`), a binary field, and a Confirm file whose reflection hash does not match the
      reflection it cites. The Lean-side reader's refusal is a negative test named in the record, written by S7 and S8
      with their contracts
    validated_by: >-
      S7 can build the repository template, and S8 the re-check, from it with no second format to guess, a reader can
      open either file in an editor and follow it, and no reader is told the files prove who confirmed
  - id: S0/WP4a-R7
    text: >-
      The domain module manifest has a schema (`module-manifest.schema.yaml`) and a loading lifecycle
      (`module-manifest.md`: discover, validate, resolve pins, load, activate, unload, each with its failure mode and what
      the user sees). The manifest declares the module's name, version, the core version range it needs, its pinned
      dependencies, and the hooks it supplies, one entry per hook kind in `docs/interpretation-loop.md` §4 (narration
      vocabulary, Ingest readers, drafter context, Lean definitions, reflection entries, experiment checks). The schema
      is closed at every depth (`unevaluatedProperties: false` throughout, except the pinned-dependencies map, whose keys are package names; the refusal of names such as `axiom` applies to hook and field names only): it has no field by which a module could add an
      axiom, skip Confirm, or claim a status, label, validation status or any effect on one, and a reflection hook cannot
      declare a network or model dependency nor an experiment check a verdict that feeds a status (B1, B8). The record
      says plainly that the schema guarantees the declaration only and does not guarantee that the module's Lean holds
      no `axiom`, `sorry`, `implemented_by`, `extern` or `partial def`: that is caught by LD1's audit over the module's
      declarations, and the negative tests the module contract (S9) carries are a module whose Lean holds an `axiom` (it
      loads and its label shows the floor item, or the load is refused) and a module whose Lean redefines or shadows a
      core or Mathlib name or changes notation the core's reflection relies on (refused at the lifecycle's load step,
      which has a namespace check). The behaviour that a module which fails to load leaves the core unchanged is tested
      by S9's loader contract test, not here; here the lifecycle records it as a required failure mode
    traces_to: [R-24, R-1, MG6, MG3]
    verified_by: >-
      `uv run pytest tests/design/test_module_manifest.py` exits 0: the examples under docs/design/module-manifest-examples/
      (the basic-maths test module, and a second stub with a different hook set) validate against the schema with
      jsonschema; the planted invalid manifests under tests/design/fixtures/manifest/ are each refused with a named
      message: an `axiom` entry, the same entry nested three levels deep, a hook named `skip_confirm`, a field each for
      `status`, `label` and `validation_status`, a reflection hook declaring a network dependency, a reflection hook
      declaring a model dependency, an experiment-check hook declaring a verdict that feeds a status, a Lean-definitions hook
      whose `lean_namespace` field (a schema field with a pattern that refuses the reserved prefixes of Lean, Mathlib and the core) names one (this tests the declaration only; real shadowing is refused at load by S9's namespace check, a negative test titled in the manifest record), an unpinned dependency, an unknown hook kind, and a missing
      core version range; every lifecycle step in module-manifest.md has a failure mode, and the load step has the
      namespace check. These prove the declaration form; the trust reviewer's reading proves that the record does not
      claim more than the schema checks
    validated_by: >-
      S9 can write the module contract's loader and its tests from this, and the paper fits (S0/WP4c) can be written as
      manifests without a change to the schema
  - id: S0/WP4a-R8
    text: >-
      `docs/design/contract-matrix.yaml` is the N-squared matrix: for each ordered pair (provider, consumer) of the N
      subsystems that remain after the merges decomposition.md records, N(N-1) pairs (90 when no subsystem is merged,
      N = 10), either the contract that the capability map names for it, or `none` with the reason. Each contract in it
      appears in the capability map's `contract` fields and the reverse. It counts the pairs with a contract, and sizes
      S10's suite as one integration test per contract pair (R-26) plus the end-to-end runs named in the mission
    traces_to: [R-26, R-27, MG2]
    verified_by: >-
      `uv run pytest tests/design/test_contract_matrix.py` exits 0: N is read from decomposition.md's verdict column (a
      merged subsystem drops out, a split one adds its parts) and the N(N-1) ordered pairs of those subsystems are present
      once, none for a merged-away one (90 only when nothing is merged); the contract names come from the capability map,
      not from mission.yaml; the
      matrix and the map agree on every contract name, in both directions; the counted total equals the number of cells
      holding a contract; a planted matrix with a missing cell, an undocumented contract and a `none` without a reason
      is refused, each with a named message; no two subsystems consume each other's contract within a phase (rule 3 of
      org/SCOPES.md §2): each cell carries a `phase` (the phase its contract is first needed, default 2), and a planted
      matrix with a mutual pair in one phase is flagged, a mutual pair in two different phases is not
    validated_by: >-
      S10's PM can read the size of the integration suite from one number with its derivation, and a reviewer can trace
      any cell to the capability that needs it
  - id: S0/WP4a-R9
    text: >-
      `docs/design/external-interfaces.md` has, for each of the eight external interfaces (MCP, the REPL, Lean Beam, the
      language server, Loogle, git, the container boundary, the client matrix), the providing side outside glassbox,
      the glassbox subsystem that owns the adapter, the adapter capability (the capability-map sentence, word for word,
      that the owner provides for it), the pinned version that its contract names, the form of its contract
      (language-neutral), the fake's kind, and the adapter test, kept apart from the fake: the fake is test input for the
      consumers' contract tests and no test with a fake is evidence that a status came from Lean, while the adapter test
      runs against the real tool in the image and names what drift from the pinned version makes it fail. Each
      status-bearing interface (the REPL, Lean Beam, the language server) has an adapter test that includes a planted
      declaration using `sorry` and one with a user `axiom`, so that a change in the pinned tool's message format that
      turns either into a clean result fails the test. It records WebAssembly as deferred until a trade
      study finds a concrete case, and the contract language question of `docs/users.md` §8 item 15 as open for the
      trade studies (S0/WP11..n), with this package's constraint that the form stays language-neutral
    traces_to: [R-26, R-36, R-21, MG5, MG7]
    verified_by: >-
      `uv run pytest tests/design/test_design_record.py -k external` exits 0: exactly eight entries, each with every field
      named and non-empty, each adapter owner an S1 to S10 subsystem that the capability map also names as owner of that
      adapter's capability; the deferral and its trigger are present; each status-bearing interface names the planted
      `sorry` and `axiom` declarations in its adapter test and a fake and an adapter test are separate fields; a planted
      ninth entry, a missing adapter test, a status-bearing interface without the two planted declarations, and an entry
      where the fake stands in as the adapter test are refused
    validated_by: >-
      S0/WPn+1b can write each external contract, its fake and its adapter test from one row, and a toolchain bump
      (D-14) shows in the adapter tests first
  - id: S0/WP4a-R10
    text: >-
      The design documents this package writes are product documents in glassbox's words: no model vendor is named, and a
      word from another namespace appears qualified (`docs/glossary.md` §0, §15); the words status, label, reflection,
      Confirm, projection, validation status, loop record and floor are used in their core senses
    traces_to: [R-16, R-36, MG5]
    verified_by: >-
      the vocabulary reviewer's reading of the prose documents against the glossary, recorded in the delivery record,
      and a grep, run by the reviewer, of this package's files (design documents and tests) for the vendor names in the
      reviewer's brief finds none; the reviewer also runs it over a scratch copy of a design document with one of those
      names planted in it and shows it red (nothing planted is committed). No list of vendor names is committed: the design documents and the tests say only "the client matrix", so
      the search cannot match itself
    validated_by: >-
      the design record can be shown to a user tester or a client without a rewrite
blast_zone:
  - docs/design/decomposition.md
  - docs/design/capability-map.yaml
  - docs/design/logical-decisions.md
  - docs/design/module-manifest.md
  - docs/design/module-manifest.schema.yaml
  - docs/design/module-manifest-examples/**
  - docs/design/contract-matrix.yaml
  - docs/design/external-interfaces.md
  - org/schemas/capability-map.schema.yaml
  - tests/design/**
  - tests/README.md
  - .github/workflows/ci.yml
factoring:
  boundaries: [B1, B2, B3, B4, B5, B7, B8, B10, B11, B12, B13]
  capabilities_touched:
    - {capability: the capability map and the decomposition, owner: S0}
    - {capability: status, labels and their aggregation, owner: S2}
    - {capability: reflection (its id and content as issued), owner: S5}
    - {capability: Confirm record, links and the loop record, owner: S7}
    - {capability: the re-check of a commit, owner: S8}
    - {capability: the domain module contract and its loader, owner: S9}
    - {capability: message routing and the MCP surface (relays, never classifies), owner: S1}
    - {capability: the integration suite, owner: S10}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "org/schemas/capability-map.schema.yaml: add the optional `build_units` property (U1 of this package); a rule-file change: the ACE logs a call naming the file before that unit's review, so the reviewer's run of `records.py check` is green (rule `rule-change-unlogged`)"
    - "tests/README.md: one line for `design/` (U1); a shared file of S0's keeping"
    - "CI (`.github/workflows/`, S0/WP15's): run `uv run pytest tests/design` in tier 0, once this package is accepted; not needed for acceptance"
    - "after acceptance: a records.py xref rule that every build unit has one owner, so the test's rule runs on every `check` (this package's test covers it until then). No package holds it yet: a gap for the ACE to assign"
team:
  - {role: systems-architect, units: 3, points: 11}
  - {role: test-engineer, units: 2, points: 5}
  - {role: python-developer, units: 1, points: 3}
  - {role: reviewer}
  - {role: architecture-reviewer}
  - {role: trust-reviewer}
depends_on: [gate:phase-0-accepted]
---

# S0/WP4a — the decomposition, the capability map and the logical decisions

## Purpose

Phase 1 cannot start its measured work, its contracts or its subsystem scopes until three things are fixed: which
subsystem owns what (the decomposition and the capability map), the few decisions whose answer is a matter of logic
and not of measurement (who computes status, what B3 and B5 can promise over plain MCP, the repository's plain
formats, the domain module's manifest), and how many contract pairs there are and what each external interface's
contract looks like. Without them the half-skeleton (S0/WP7), the measured decisions (S0/WP4b), the trade
studies (S0/WP11..n), the requirements data (S0/WP18) and the hazard analysis (S0/WP19) each decide them by
accident, and two of them will decide differently.

This is the architecture-and-contract work package (T3) that gates the rest of phase 1: S0/WP4b, S0/WP7's
half-skeleton (the transport and the REPL pool), S0/WP11..n, S0/WP18 and S0/WP19 all depend on it
(`ops/work-packages/S0/plan.yaml`). It writes no code that is kept (R-22) and no interface contract. It decides the
shape the contracts of S0/WPn+1a and WPn+1b take and leaves them the negative tests to write.

It serves D-3 (the design record) and the goals MG1 (one deployable structure), MG3 (the boundaries, each with a test),
MG6 (the module contract), MG7 (one owner, so no duplicated custom code) and MG2 (the integration suite's size).

**Why the plan's text is split.** The plan entry for S0/WP4a also asks for the walk of U1 to U4 through the map and
the contracts (R-39) and one claim per DSG client domain worked through the module contract on paper (R-40). Its estimate
of 8 points is the size of the architect's part of the gating work alone. With those two walks and the tests that
guard the record, the package is over the cap of 21 (`ops/limits.yaml` scope_caps), and the walk
through the contracts cannot finish before the contracts exist (S0/WPn+1a and WPn+1b come after S0/WP4b and WP7). So this
scope carries the part that gates others, 19 points, and the ACE has split the walks out as S0/WP4c (see Split: S0/WP4c).

## Which parts can finish while only S0's two PMs are active (until the weekly reset, 2027-01-04T01:00Z)

Phase 1 is adopted by OD-31 (ops/decisions.yaml). It begins with S0's two PMs only, until the reset; no subsystem PM exists, because none has a scope (they are
approved at M1). Everything here is S0 work by S0's own agents, so **all six units can run in that window**: the
constraint is agent capacity and gate latency, not a missing PM. The critical path is U1 (about 1 agent hour at the guess of 0.5 hours per point) and U2 (1.5) in parallel, then U3
(1.5), then U4 (2.5), U5 and U6 (1.5 each) in parallel within `agents_per_subsystem` of 4, each with a fresh review,
about 9 to 10 hours end to end with review hand-offs. The in-flight limit is 2 work packages per subsystem (`ops/limits.yaml`): with S0/WP5 recurring, WP4a holds one slot, and S0/WP4b and S0/WP7 then share the other. *Not checked:* whether the
window's remaining token budget covers 19 points plus six reviews beside S0/WP3 and S0/WP5; the gate PM reads the
first measured window (`spend.tokens_per_window_guide`, null until S0/WP1b's first window).

What **waits for subsystem PMs** is confirmation, not drafting: each PM, once started, confirms its rows of the
capability map and its cells of the matrix when it negotiates its contracts (the protocol is
`org/missions/1/MISSION.md`, How the work is organised). Until then every row carries `confirmed_by: office`
*(default; a free-text note in the map's comments, not a schema field)* and a later change goes through the register
(`org/PROTOCOL.md` §9). What waits for **measurement** is marked *Provisional until* in each logical decision: LD2's
view-integrity guarantee rests on how clients render structured content, which S0/WP7b measures (until it has run, those rows read "not measured"; a skeleton result is a finding that informs the design and is never acceptance evidence), and the status
library's typed fields may move when S0/WP4b fixes the reflection representation. A WP7 finding that contradicts a
decision reopens it at no change-control cost before M1 (the plan's text for S0/WP4b).

## Units (indicative; the PM plans them, each at most 8 points and sized for `unit_target_hours`)

Test first: U1 and U2 write the tests, shown failing, before U3 to U6 write the documents that make them pass.
Blast zones are disjoint: U1 owns the map schema and the map tests; U2 the record tests; U3 the decomposition and the
map; U4 the logical decisions; U5 the manifest files; U6 the matrix and the external interfaces.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U1 | test-engineer | 2 | org/schemas/capability-map.schema.yaml, tests/design/test_capability_map.py, tests/design/fixtures/capability_map/**, tests/README.md | the `build_units` property; the map's tests (one owner per capability, one owner per build unit, owners in S0 to S10) with planted bad maps, red against the empty map | none |
| U2 | test-engineer | 3 | tests/design/test_design_record.py, tests/design/test_contract_matrix.py, tests/design/test_module_manifest.py, tests/design/fixtures/{record,matrix,manifest}/** | the structure tests of R1 and R4 to R9 (R2 and R3 are U1's; R10 is a reviewer's grep) against the fixed layouts below, with planted bad documents, manifests and YAML files for every trust-relevant requirement (R4 to R7), each shown red, and red against the missing documents | none |
| U3 | systems-architect | 3 | docs/design/decomposition.md, docs/design/capability-map.yaml | R1, R2, R3: the verdicts, the map with its build units, the merge proposal; turns U1's tests green | U1, U2 |
| U4 | systems-architect | 5 | docs/design/logical-decisions.md | R4, R5, R6: LD1, LD2, LD3; reviewed by the trust reviewer | U2, U3 |
| U5 | python-developer | 3 | docs/design/module-manifest.md, docs/design/module-manifest.schema.yaml, docs/design/module-manifest-examples/** | R7: the schema, the lifecycle and two valid examples; turns U2's manifest tests green | U2, U3 |
| U6 | systems-architect | 3 | docs/design/contract-matrix.yaml, docs/design/external-interfaces.md | R8, R9: the matrix, S10's size, the eight external interfaces, the WebAssembly deferral | U2, U3 |

Points: 2 + 3 + 3 + 5 + 3 + 3 = 19. The estimate in the plan was 8; the estimate here is 19 by units, 21 on the plan's scale (see Est below). U2 was raised from 2 to 3 and U4 from 3 to 5 by the trust review (planted documents for LD1 to LD3 and for the manifest; LD2's longer gap list; LD3's subset and provenance); U5 is tight at 3 with the wider closed schema. 
The points rest on the 0.5 hours per point guess; if the PM finds a unit above its points at planning it is raised, and at 19 the package has 2 points of room under the cap of 21.
U4 is the one with the most reading; it is reviewed by the trust reviewer as well as a fresh reviewer.

**The fixed layouts the tests check** *(default; the tests in U2 encode exactly these, and the documents follow them)*:
- `decomposition.md`: a table with one row per subsystem S1 to S10 and the columns subsystem, verdict (keep, merge into, split into), reason; then a table of the listed `docs/users.md` §8 items and their owner; then the active-PM count against `pm_sessions`.
- `capability-map.yaml`: the schema's entries; `build_units` entries are `{kind: lean|rust|python, name: <name>}`.
- `logical-decisions.md`: sections headed `LD1`, `LD2`, `LD3`, each with the sub-headings Decision, Guarantees, Does not guarantee, Alternatives refused, Negative tests for the contracts, Provisional until.
- `module-manifest.md`: the lifecycle as a table, one row per step, with columns step, what happens, failure mode, what the user sees.
- `contract-matrix.yaml`: under the key `pairs`, a list of `{provider, consumer, contract | none, reason, phase}` (`reason` on a `none` cell, `phase` the phase from which the consumer relies on the contract, default 2; no other key, no null value) for all N(N-1) ordered pairs of the subsystems that remain after the decomposition's merges (N read from decomposition.md; 90 when none is merged), and a `size` block with the count and derivation.
- `external-interfaces.md`: eight sections, one per interface, each with the fields in R9.

## Team (T3 template, with additions)

- **systems-architect**, 3 units, 11 points (U3, U4, U6): the template's role; owns the decomposition, the map, the decisions and the matrix.
- **test-engineer**, 2 units, 5 points (U1, U2): the template's role; writes the tests before the documents, so the documents' author is not the only proof they are complete.
- **python-developer**, 1 unit, 3 points (U5): the template's developer, the providing side's: S9's modules read and load through Python, and the manifest's schema is validated with jsonschema. The Lean side of a module is described, not written.
- **reviewer**, every unit; specialist: **architecture-reviewer** attends approval and acceptance (T3, and every subsystem scope and contract, `org/PROTOCOL.md` §4).
- **trust-reviewer**, additionally: B1 to B5, B7, B8, B10 to B13 are touched (the status decision, the Confirm guarantees, the manifest's B8 refusals); reads U4 and U5 and takes part in acceptance. *Addition, with its reason:* `org/PROTOCOL.md` §4 brings the trust reviewer to every scope that touches B1 to B13; the library holds the role.
- No lean-engineer or rust-developer: no Lean or Rust is written. LD1 is a decision about Rust's and Lean's roles, the typed output is described in names and meanings, and the Lean library itself is S2's to write (its contract is S0/WPn+1a's).

## Definition of good

A systems architect starting S0/WP4b, S0/WP7's half-skeleton or S0/WP19's control-structure pass finds the
decomposition confirmed, every capability and every package owned once, the three logical decisions and the manifest recorded with
what they cannot promise, and the contract pairs counted, and has no question that one of these documents should
have answered. Every check is a command. A second opinion reading LD1 and LD2 as an adversary cannot find a place
where Rust decides a status or where a guarantee rests on a client's behaviour. The documents are short enough to read
in an hour.

## Definition of good enough

S0/WP4a-R1 to R10 met on the repository; all six units reviewed and merged; `uv run pytest tests/design` and
`uv run org/tools/records.py check` exit 0 in a clean clone; tier 0 (`uv run ruff check`, `uv run ruff format --check`,
`uv lock --check`) green; the architecture reviewer's and the trust reviewer's readings recorded in the delivery record;
the decomposition's merge proposal, if any, laid before the ACE as a call; every LD has its *Provisional until* line
filled (a name, or "nothing measured affects it"). The planted-document tests prove the form of each record and the reviewers' readings prove the content; neither stands in for the other.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Split: S0/WP4c

The ACE has decided to split the R-39 walk (U1 to U4 through the capability map and the contracts) and the R-40 paper fits (one representative claim per DSG client domain through the module contract) out of this package into S0/WP4c (T3, est 8; depends on S0/WP4a, S0/WPn+1a and S0/WPn+1b; S0/WPn+2 depends on it). Why: with them this package is 27 points, over the cap of 21, and the walk through the contracts cannot finish before the contracts exist. S0/WP4c gets its own scope later; nothing of it is in this package's requirements, units or blast zone. Outline, to be copied into its scope: (1) the R-39 walk: for each of U1 to U4, the capabilities and contracts the journeys it leads (J1 to J8) use, shown to be the same set with only priorities differing, with a row per contract re-walked once that contract exists, and an empty "differs by more than priority" list; (2) the R-40 paper fits: one representative claim for each of control theory, game theory, market design and machine-learning systems with human behaviour in the loop, each with its Lean statement (not proved, written so it can be elaborated later), its Python reader, its reflection target and a manifest that validates against this package's schema, for the builder-user review at M1; plus a test unit.

## Risks and how this scope meets them

- **U3's map is wrong in a way that shows only later** (a capability owned by the wrong subsystem, a merge that breaks a contract). Each row is provisional until its PM confirms it; the test fixes only the form; rule 8 of `org/SCOPES.md` §2 names the signs.
- **The status decision (LD1) hides a Rust classification behind "typed output"** (for example Rust picking the worst of several statuses). LD1 names what Rust may do and lists the operations it may not (compare, classify, aggregate, default, parse text), and the negative tests for S0/WPn+1a are in the record.
- **LD2 overpromises** (a guarantee that depends on the client). R5 separates guarantees from what no server over plain MCP can promise and names the residual check; the trust reviewer reads it adversarially.
- **The manifest schema is too loose or too tight for the later domains.** S0/WP4c tests it against four domains on paper, and the stub second module tests it against one different hook set in this package.
- **Schema change breaks records.** The `build_units` property is optional and the only addition; `records.py check` is run in U1's gate.
- **Unit U2's tests encode a layout the documents then bend.** The layouts are fixed in this scope; a change goes back to the scope, not to the test.
- **A trust record that passes its form tests and is wrong in content.** The planted-document tests prove form only; the trust reviewer reads LD1, LD2, LD3 and the manifest record adversarially (R4 to R7) and the architecture reviewer reads the map and matrix.
- **Capacity.** The in-flight limit is 2 work packages per subsystem; with S0/WP5 recurring, WP4a holds one slot and S0/WP4b and S0/WP7 share the other.

## Agent's defaults

- **Where tests live.** `tests/design/`, run from the repository root with `UV_PYTHON_PREFERENCE=only-managed uv run pytest tests/design`. They read only files in the repository and use PyYAML and jsonschema, which the root workspace already locks through the records tool's member; no new dependency.
- **Names of build units.** Proposed by U3 (for example one Lean package for the status library, one Rust crate per subsystem that has Rust); a name is a default until the owning PM renames it, and a rename is a change to the map.
- **What the map's `contract` field holds.** The contract's id, as the matrix lists it; the contract files themselves arrive with S0/WPn+1a and WPn+1b in `docs/design/contracts/`, so no resolution of `contract:<id>@<v>` is checked here.
- **"A contract with an adapter test" for each external interface** is read (the ACE's answer) as: this package fixes the form and the test's shape and lists the eight; the contract files and the adapter tests are written in S0/WPn+1b (its plan entry lists the external interfaces). If the ACE reads the plan's text as asking for the eight contracts here, that is another 8 to 13 points and a reason to split further.
- **Module manifest format.** YAML, validated by a JSON Schema kept in YAML, like the organisation's schemas; the contract language of `docs/users.md` §8 item 15 is a trade study's and this schema moves with its outcome.
- **The count of pairs.** Ordered pairs (provider, consumer) of the subsystems left after the decomposition's merges, N(N-1), which is 90 with no merge; S0 is not in the matrix: it consumes no product contract and provides none but drafts them.
- **Where a decision is provisional.** Its *Provisional until* line names the work package whose result could move it (S0/WP4b, S0/WP7, S0/WP7b, S0/WP11..n, S0/WP19); a skeleton result is a finding that informs the design, never acceptance evidence, with nothing implied about what the result will be.
- **The manifest schema and the contract names pass on.** S0/WPn+1b's modules contract incorporates `module-manifest.schema.yaml` by reference and does not restate it, and the schema passes to S9 with that contract (org/SCOPES.md §2 rule 5, last sentence). A contract change in S0/WPn+1a or WPn+1b updates the capability map and the matrix in the same package.
- **R-39 and R-40 stay untraced until S0/WP4c is scoped.** `records.py trace` shows them without a scope in the meantime; that is deliberate, and the PM records it as such.
- **Words.** Core words as the glossary gives them; Lean's, git's and MCP's words qualified where they appear in a user-facing sense, and the design documents name clients only as "the client matrix".


## Est

19 points by the units (16 in the first draft, raised by the trust review), which the plan's scale (1, 2, 3, 5, 8, 13, 21) records as 21, the next value up; plan.yaml carries `est: 21` (the ACE: at the cap, the estimate stays 21). The plan had 8. The plan's 8 is a reasonable size for the architect's four documents
alone; it leaves out the schema change and its test, the structure tests that make each document checkable (T3's
verification: "schema checks; every capability has one owner in the map"), the manifest's schema and examples, and the
unit reviews. The walks are S0/WP4c's 8.

## Open decisions

None. The ACE has decided the split, the form-and-list reading of the external interfaces, and the `build_units` rule-file change.
