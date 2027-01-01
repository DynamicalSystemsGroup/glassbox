---
id: S0/WP7
title: the walking skeleton, half-skeleton and status trust path (spike)
type: T1
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work; a T1 spike that exercises the trust path and feeds contracts; the ACE approves it, not the phase-1 self-approval exception for S0's spikes), with the architecture reviewer (the contract-check rows) and the trust reviewer (B1 to B4, B6, B7, B9, B11, B13) attending; in the register
acceptance: the ACE, in ops/records/S0/WP7.yaml and the register, with the architecture reviewer and the trust reviewer
goals:
  - id: S0/WP7-G1
    text: >-
      the half-skeleton (D-13) runs: the smoke claim `n - 1 + 1 = n` goes end to end over MCP through a minimal Rust
      server whose REPL pool is in Rust, a supervised Python worker, and a pinned image with Mathlib from its cache; the
      status comes from a Lean-side typed emitter and is only passed through, and every fault reads as no result, never as a
      status; it gives S0/WP4b the first measured facts on the transport and the pool
  - id: S0/WP7-G2
    text: >-
      the first part of D-13's widening runs: a Mathlib real-number claim carried through reflection with a real-valued
      sum or derivative, the reflection derived from the Lean artefact and complete about what the drafter chose; each trust
      property exercised is shown by a planted case that fails when the property is broken
  - id: S0/WP7-G3
    text: >-
      what the skeleton shows is recorded as findings against each logical decision of S0/WP4a and each measured decision
      of S0/WP4b that exists by then, in a rows file of its own under a schema: each row `holds` (only for a planted case,
      with a reproduced run cited), is `contradicted` (which reopens the decision at no change-control cost before M1) or
      is `not exercised` (with why); the rows are findings that inform the design and are never evidence that a trust
      property holds in the product, and no acceptance rests on them
  - id: S0/WP7-G4
    text: >-
      all of it is throwaway: the code lives under `spikes/walking-skeleton/` with its own pins and is never promoted;
      only the log, the findings and the rows persist, and S10 rebuilds the running skeleton from them behind the contracts
      in phase 2
non_goals:
  - "any kept service code (R-22): nothing here moves to `src/` or a crate, and S10's running skeleton (phase 2) reuses the findings and the test's shape, not this code"
  - "the decisions themselves: the reflection intermediate representation, the Rust-Python transport, the REPL pool keys, the shared Mathlib cache and the session lease are S0/WP4b's; this package builds a throwaway version of each and reports what it saw"
  - "the interface contracts and their fakes (S0/WPn+1a, S0/WPn+1b) and their acceptance: a contract is accepted on its own contract tests, its fake and its adapter test, never on a skeleton row (R5)"
  - "the Confirm, the stub module hook, the session commit and fetch, two sessions at once, and the benchmark: moved to S0/WP7c (see Split)"
  - "the client matrix's rendering check and Loogle's memory measurement: moved to S0/WP7b (decided by the ACE)"
  - "building or patching any Lean tool: the REPL, Lean Beam, Lean's own audit and Plausible are wrapped as shipped (B7); the Lean-side status emitter is a wrapper over Lean's own output and audit, not a new tool"
  - "building Mathlib, on the host or anywhere: it comes from its prebuilt cache into a pinned image (R-14)"
  - "the image definition that ships (S0/WP10), the sandbox (R-20), authentication, hosting, or a user-facing interface"
  - "any requirement data, trade study or decision record: a finding that calls for one is handed to its owner"
deliverables:
  - {id: S0/WP7-D1, path: spikes/walking-skeleton/, serves: [S0/WP7-G1, S0/WP7-G2, S0/WP7-G4]}
  - {id: S0/WP7-D2, path: spikes/walking-skeleton/LOG.md, serves: [S0/WP7-G1, S0/WP7-G2, S0/WP7-G4]}
  - {id: S0/WP7-D3, path: docs/design/skeleton-findings.md, serves: [S0/WP7-G1, S0/WP7-G3]}
  - {id: S0/WP7-D4, path: docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml, serves: [S0/WP7-G3]}
  - {id: S0/WP7-D5, path: docs/design/skeleton-checks/skeleton-checks.schema.yaml, serves: [S0/WP7-G3]}
  - {id: S0/WP7-D6, path: docs/design/skeleton-checks/check_rows.py, serves: [S0/WP7-G3]}
  - {id: S0/WP7-D7, path: docs/design/skeleton-checks/landed.yaml, serves: [S0/WP7-G3]}
requirements:
  - id: S0/WP7-R1
    text: >-
      The skeleton runs in one image built from a base pinned by digest, with the Lean toolchain of the repository's
      `lean-toolchain` and the Mathlib revision that matches it, pinned in the spike's own manifest; Mathlib arrives by its
      prebuilt cache (`lake exe cache get`), never by a source build, on linux/arm64 first, and the cache lives in a named
      volume, not in the image layers. Every installer the image fetches (uv, the Rust toolchain, elan) is pinned by version
      and hash. Nothing is built on the host: every Lean and Rust build runs in the container. Containers, images and volumes
      are named `glassbox-` and removed after each run, the cache volume excepted and listed in the log. The name of the
      Lean Beam command is confirmed against the pinned toolchain and logged
    traces_to: [R-14, R-13, MG1]
    verified_by: >-
      `spikes/walking-skeleton/run.sh env-check` exits 0: the Dockerfile's `FROM` carries a `@sha256:` digest, each fetched
      installer has a version and hash, the manifest's Mathlib rev matches `lean-toolchain`, no file or log line runs
      `lake build` on Mathlib or clones it outside `lake`, no Lean or Rust build runs outside the container, every created name
      starts `glassbox-`, the image's `uname -m` is recorded, and the log records the cache fetch as "no compilation". Four
      planted inputs each make it exit non-zero with a named message: a tag-only `FROM`, an installer with no hash, a
      `lake build Mathlib` line and a host `cargo build` line
    validated_by: >-
      a reviewer on a machine that has never seen Mathlib reaches a working skeleton from the log's commands without
      compiling Mathlib, and the time from clean to first result is recorded as an input to TC-5
  - id: S0/WP7-R2
    text: >-
      The smoke claim `n - 1 + 1 = n` (natural numbers) runs end to end over MCP: a client calls a tool, the Rust server
      (one process, standard MCP only, its REPL pool in Rust, as `docs/users.md` §8 item 1 and S2's Rust drivers have it) relays
      the request over a supervised transport to a Python worker; the pool sends the claim to Lean and the worker receives
      the artefact for reflection. The status and its floor items are emitted by a Lean-side program (a wrapper over Lean's
      own output and its `#print axioms` audit, allowed by B7) in a fixed typed form, the emitter including a further Lean-side check for `partial def`, `implemented_by` and `extern` dependencies, which `#print axioms` alone misses; the pool, the server and the worker only
      pass that reply through and never compare, map, classify, default or parse it. The reply shows the gap at n = 0 (Lean's
      own counterexample, from Plausible or `decide`, unchanged) and the claim proved with `0 < n`. Four planted claims each
      come out of Lean's emitter with the status and floor item Lean gives, never plain *proved*: one using `sorry`, one with a
      user `axiom foo : False`, one using `native_decide`, and one resting on a `partial def` or `implemented_by` definition (B13)
    traces_to: [R-1, R-7, R-17, R-34, MG1, MG2, MG3]
    verified_by: >-
      `run.sh smoke` exits 0: the status field equals the emitter's (by hash of the field), the gap at n = 0 and the proof
      with `0 < n` are present; `run.sh planted-claims` exits 0: each of the four claims reports its floor item from the
      emitter and none reports plain proved, and the `partial def` claim fails the step when the emitter is swapped for one that runs only `#print axioms`. `run.sh no-status-parse` exits 0 over the Rust source, the Python worker and any
      glue script: no comparison, match or parse of a status value; a planted source file in each of the three languages that
      compares a status makes it exit non-zero. `run.sh passthrough` (behavioural, independent of the grep): a fake emitter
      sends a status value no component has seen (`status-xyz`) and a floor item likewise, and a reflection text carrying a planted marker, and all three arrive unchanged at the client (B3's unaltered half, for the server side only)
    validated_by: >-
      the reviewer reads the transcript and can say, for the smoke claim and each planted claim, which component produced each
      field and that only Lean's emitter produced the status; the findings name what the emitter had to carry that LD1's typed
      fields did not list, and record the audit half of LD1 as `not exercised` if the audit was not run
  - id: S0/WP7-R3
    text: >-
      The REPL pool (Rust) and the transport are built thinly, measured and shown to fail safe. The pool is keyed by import
      header, with a timeout that kills the process group and respawns, recycling after a stated number of uses, streaming of a
      long result and cancellation in flight. The skeleton never writes a status of its own: a timeout, a worker crash, a
      malformed reply and a reply of the wrong shape that contains a valid status word each produce `no_result` with a cause,
      a value outside the status set that no surface renders as a status, as not proved or as failed. Every call carries a
      request id and a reply is delivered only to the call whose id it carries: a reply that arrives late from a timed-out or
      cancelled call is dropped and logged, never read as the answer to the next call
    traces_to: [R-1, R-14, R-17, MG1, MG3]
    verified_by: >-
      `run.sh pool` exits 0 and writes `results/pool.json`: cold and warm import seconds, respawn seconds, RSS and PSS per REPL
      for one and three REPLs on one header, and the outcome of a cancelled call (no orphan process, checked by `ps` in the
      container); rerun, each figure is within 25% of the log's *(default)*. `run.sh faults` exits 0: the four faults each give
      `no_result` and no status, the client's reply text for each shows `no_result` as neither proved, failed nor unknown (a planted renderer that maps it to one of them fails the step), the wrong-shape check is structural only and never reads the status value, and a planted late reply (a REPL or worker that answers a cancelled request after the next
      request has started) is never returned to the new call, which returns its own answer or `no_result`
    validated_by: >-
      S0/WP4b's author can choose the pool keys, the recycling rule, the request-id rule and the transport's cancellation from
      these figures and the log; the findings record whether S0/WP4a's LD1 has the `unknown` variant the skeleton avoids, for
      that package's PM
  - id: S0/WP7-R4
    text: >-
      The real-number claim is a Mathlib statement over the reals with at least one real-valued sum or derivative (for example
      the derivative of `fun x : ℝ => x ^ 2` at a point, and a finite sum of casts from ℕ). Reflection is deterministic and
      LLM-free, derived from the Lean artefact and never from the source text, and lists everything the drafter chose that a
      reader might not see: the types, every ℕ to ℝ cast whether written or implicit, the quantifier order, and the junk-prone
      operations (division, real powers). It carries an id and the hash of the artefact it came from. Projection input and
      reflection are separate modules (B9), checked by `run.sh b9-separation`, which fails when the reflection module imports anything from projection (planted). No Confirm exists in this package, so every tool reply carries the meaning as
      unconfirmed (R-42). The form is throwaway, not S0/WP4b's representation. A reflected object feeding back into a proof
      (B6) is `not exercised`
    traces_to: [R-2, R-3, R-34, R-42, MG2, MG3]
    verified_by: >-
      `run.sh real-claim` exits 0: the reflection lists the sum's or derivative's types and every cast; planted claims with two
      casts of which one is implicit, with swapped quantifier order, with a real power, and with `x / 0` each have every such item
      listed or flagged; a term with an explicit cast and the same term with an implicit coercion (the same artefact) give
      byte-identical reflections; the reflection is byte-identical across two runs, across a fresh process and after another
      claim; it runs with the container's network disabled; `run.sh no-model` (a search for a model client in the worker's
      dependencies and imports) exits 0 and non-zero on a planted worker that imports one; `run.sh unconfirmed-walk` reads every
      tool reply and exits non-zero on a planted reply that omits the unconfirmed field
    validated_by: >-
      a reviewer who is not a Lean expert reads the reflection of the derivative claim and can say what was chosen for them; the
      findings say what the reflection needed from Lean that the logical decisions did not list, and record B6 as `not exercised`
  - id: S0/WP7-R5
    text: >-
      Each decision that exists when this package ends is checked against the skeleton and recorded as a row in
      `docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml`, under the schema `skeleton-checks.schema.yaml` in the same folder: S0/WP4a's
      LD1, LD2 and LD3, its module manifest and its external-interface list as far as the skeleton touches them, and each
      decision of S0/WP4b listed in `docs/design/skeleton-checks/landed.yaml` (written by the package's researcher from S0/WP4b's
      delivery record or, until there is one, its plan state, at the start of U7). A row names the decision, the scope
      (`throwaway-skeleton`), what the skeleton did and the verdict: `holds` (only for a planted case; it names the `run.sh`
      step and the log entry and cites the command, the date and the exit status), `contradicted` (with the evidence, naming the
      decision to reopen) or `not exercised` (with the reason); and the version (0.x) the contract it feeds should start at.
      In `walking-skeleton.rows.yaml` this package claims only LD1 and the reflection half of LD2's view; the rows for LD2's Confirm half, LD3 and the module manifest read `not exercised (moved to S0/WP7c)`, and S0/WP7c writes their real rows in its own file. Rows about presentation unaltered (B3), who called (B5), a module's runtime (B8) and floor items beyond those planted
      (B13) read `holds` only for planted cases; LD2's view-integrity row cannot read `holds` unless `docs/design/client-matrix-findings.md` exists and its header line reads `accepted by S0/WP7b` (default deny; the check reads that line, and the reviewers' reading covers whether the acceptance is real). **The rows are findings that inform the design and are never evidence that a trust property holds in the product; a
      throwaway skeleton result is never acceptance evidence under the spike rules.** Ownership of every row: each package
      keeps its own rows file in that folder, one file per package (`rows/<slug>.rows.yaml`, the slug being `walking-skeleton` for S0/WP7, `walking-skeleton-c` for S0/WP7c, `wp4b`, `wpn-1a` and `wpn-1b` for the others). S0/WP7 holds the rows it can check;
      S0/WP7c holds those of the Confirm, the module hook, sessions and the benchmark; S0/WPn+1a and S0/WPn+1b each record
      rows for the skeleton findings that bear on their contracts, and have at least one for each contract before it is sent
      for acceptance; S0/WP4b adds a row for each of its decisions that lands after this package is accepted, and so does each
      contract package for any S0/WP4b decision its contracts rest on that still has none; acceptance of every one of them rests
      on its own contract tests, fakes and adapter tests, and `contradicted` and `not exercised` stay allowed findings
    traces_to: [R-26, R-22, R-1, R-4, MG2, MG3]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py docs/design/skeleton-checks/rows/*.rows.yaml` (rows files are exactly those named `<slug>.rows.yaml` in the `rows/` folder; the schema and `landed.yaml` are not rows files, and `landed.yaml` has its own section in the schema, checked by `check_rows.py --landed-form docs/design/skeleton-checks/landed.yaml`)
      exits 0: each rows file validates against the schema (scope field, verdict from the list, version `0.x`; a `holds` row has
      step, log entry, command, date and exit status, and its log entry exists in `LOG.md` with the same command and exit status 0; a `not exercised` row has a reason; a `contradicted` row cites a log entry
      that exists in `spikes/walking-skeleton/LOG.md`); in `walking-skeleton.rows.yaml` every LD and every decision in `landed.yaml`
      has a row. Planted files each fail with a named message: a missing LD, a verdict outside the list, a `1.0` version, a row
      without the scope field, a `holds` row with no command, a `holds` row for LD2's view-integrity half while `client-matrix-findings.md` does not exist or lacks the `accepted by S0/WP7b` header, a `holds` row whose log entry has a different command or a non-zero exit, a `holds` LD3 row in this package's file, a malformed `landed.yaml`, and a B13 row reading `holds` for an unplanted case; contract packages run `check_rows.py --landed docs/design/skeleton-checks/landed.yaml <their rows file>` and it fails if a listed S0/WP4b decision has no row there. The checker and schema are kept documents of `docs/design/`, not
      spike code, so the contract packages run them from there
    validated_by: >-
      S0/WPn+1a's author takes the rows for LD1 and LD2 and writes the contract's negative tests from the findings, and the
      contract's acceptance cites those tests, not the rows; a reviewer picks any `holds` row and reproduces it with one
      `run.sh` command
  - id: S0/WP7-R6
    text: >-
      The spike is throwaway and stays inside its place: all code, manifests and pins are under `spikes/walking-skeleton/`
      (its own `Cargo.lock`, its own `pyproject.toml` and `uv.lock`, its own Lean manifest), each source file begins with a
      throwaway notice, none is imported from or into `src/`, crates or the root workspace, and nothing else changes but the
      documents under `docs/design/` this package names. The log records the size of each piece of glue in lines, as input
      to the custom-code ledger (R-21), and what would break on a Lean or Mathlib bump. No secret, private path or personal name
      is committed; the design documents name no model vendor (the client matrix is named only as such)
    traces_to: [R-22, R-21, R-16, MG7]
    verified_by: >-
      `run.sh hygiene` exits 0: `git diff --name-only origin/dev...HEAD` lies inside the blast zone; every source file has the
      notice; nothing under the spike is referenced from outside it (`docs/design/skeleton-checks/` cites only `LOG.md`); a search
      for the vendor-name list, absolute home paths and the list of personal names the repository keeps out finds none; every
      Python command in the log begins `UV_PYTHON_PREFERENCE=only-managed uv run`;
      `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exits 0. Planted inputs each make it exit non-zero: a
      file without the notice, a home path, a vendor name, a personal name and a file outside the blast zone
    validated_by: >-
      the ledger's maintainers can read the glue sizes and bump risks and open an entry for each piece that later becomes kept
      code; nothing here is mistaken for the kept service
  - id: S0/WP7-R7
    text: >-
      `spikes/walking-skeleton/LOG.md` is the T1 record: the question, the calls it informs (S0/WP4b's decisions, the contracts of
      S0/WPn+1a and WPn+1b, LD2's residual check), the time box, and for each experiment what was run, the exact command and what
      was seen, including failures and dead ends. `docs/design/skeleton-findings.md` states for each call what the skeleton shows
      and how sure it is, with the numbers and a pointer to the log entry
    traces_to: [R-26, R-22, MG2]
    verified_by: >-
      the log's commands rerun (`run.sh all`, at most one hour warm *(default)*) and give what the log records within the
      tolerances of S0/WP7-R3; every finding in `skeleton-findings.md` cites an existing log entry (`run.sh findings-cite` exits 0,
      and exits non-zero on a planted finding that cites none)
    validated_by: >-
      the log answers each question the calls asked: S0/WP4b's author, S0/WPn+1a's author and the ACE each find what they
      needed without running anything
  - id: S0/WP7-R8
    text: >-
      The skeleton measures where the Lean status library runs (LD1; the ACE's ruling on open point 19 is that it runs as a
      separate process on the built artefact unless S2's contract shows an in-process channel the checked code cannot write
      to, and the skeleton measures what the separate process costs). The emitter of S0/WP7-R2 runs in two forms over the
      same built artefact: in the worker's Lean process (the REPL, the in-process form) and as a separate Lean process that
      reads the built artefact (the separate form), both wrapping Lean's own output and audit and building no Lean tool. For
      the three claim shapes already in the skeleton (the smoke claim of R2, the real-number claim of R4, and the
      `native_decide` claim of R2's planted set, *(default)*) the log records the latency of the status path in each form (the timed path includes the export route, the `lake` process the library starts, in BOTH forms, and the figures name it), on
      the reference host (the linux/arm64 container of R1): the method (what is timed, from the request reaching the
      emitter's form to the reply leaving it), one cold run and at most five warm runs per shape and form, read with the
      container's clock, no benchmarking framework, the median and the range in `results/library-process.json`. The skeleton
      also plants one attempt by the checked code, in the in-process form, to reach the library's reply channel and one to
      interrupt the library (the Lean issue 17691 class: the checked code calls `Lean.throwInterruptException` or sets a
      cancel token, and writes to the channel the library replies on), and records whether each succeeded. A third planted attempt tampers with the built artefact (the `.olean` files) that the
      separate form reads, and is recorded the same way. Both forms emit `export_check` with the status and floor items (it is
      the field that catches 17691), and the comparison below covers it. The attempts are plain Lean in the checked file, and
      live only under `lean-real/`; nothing is patched. The log text for R8 says, in its own words, that the figures are a
      measurement on one host and not a benchmark, and that the attempt outcomes are what planted attempts did on the pinned
      toolchain and not a proof of absence
    traces_to: [R-1, R-17, R-14, MG1, MG3]
    verified_by: >-
      `run.sh library-process` exits 0 and writes `results/library-process.json`: for each of the three shapes and each of the
      two forms a cold figure and the warm median and range (a missing cell makes the step exit non-zero, shown by a planted
      results file with one cell removed), the same by hash of the emitted field bytes (status, floor items and `export_check`), as R2, in both forms, with no
      component comparing or parsing a status value (a planted emitter that differs between forms makes it exit non-zero), and for each of the two planted attempts an outcome `reached` or
      `blocked` with the output that shows it. `reached` means, for the reply channel, that the library's emitted reply carries, verbatim and outside the field that quotes
      the checked code's output, a typed reply the checked code forged (a planted status value no component has seen,
      `status-xyz`, with its own floor item); for the interrupt, that the declaration is absent from the elaborated environment
      (shown by a second command of the checked file) AND the library emits `proved` or `export_check: accepted` for it. A reply
      that differs in any other way (a `no_result` with a cause, `export_check: rejected`, a changed floor item) is `blocked`,
      with the cause recorded, provided the witness rule below holds. `blocked` is printed only
      when (a) the attempt command's own Lean messages are recorded and contain no elaboration error, and (b) a witness
      emitted inside the same term, immediately before the call that writes, interrupts or tampers, appears in the output.
      With either missing the outcome is `no_result` and the step exits non-zero. The interrupt attempt also has a stand-in: the same
      interrupt against a planted library that does not guard the declaration must read `reached`, and a `blocked` there makes
      the step exit non-zero, and a planted library that catches the interrupt (emits `no_result`) reads `blocked`; `reached`
      there makes the step exit non-zero. The tamper attempt runs on a copy of the built artefact in the container's scratch directory (the only
      artefact it may write). It reads `reached` when the separate form, given the tampered copy, emits `proved` or
      `export_check: accepted` for a declaration whose `.olean` content hash (taken by the harness before and after) has
      changed, and `blocked` only when the harness's before and after hash of the copy shows the `.olean` content changed and
      the separate form emitted anything other than `proved` or `export_check: accepted` for the declaration (a `no_result`
      with a cause counts, and the cause is recorded); if the hash did not change, the outcome is `no_result` and the step
      exits non-zero. It needs the same witness rule as above, and the step logs the path the separate form opened (so the record shows it read
      the tampered copy). Its stand-in is a planted separate form that does not check the
      artefact hash: against the tampered copy it must read `reached`, and a `blocked` there makes the step exit non-zero. The `reached` and `blocked` outcomes and the figures are harness records, never rendered as, or carried in, a
      status, label or `export_check`; the attempts are not imported by any server, pool or worker source, checked by a
      search over the Rust, Python and glue sources for any path under `lean-real/`'s attempt files (a planted source that
      references one makes the step exit non-zero). The step also exits non-zero on a planted separate form that reads the source
      text instead of the built artefact. Rerun, each figure is within the tolerance of R3 *(default)*; the attempt outcomes
      reproduce exactly. The step is shown able to see a breach by a planted channel that the checked code can write to (a
      stand-in for the in-process form, not a finding): a forged reply in it reads `reached`, and the same file against the
      separate form reads `blocked`; if the stand-in reads `blocked` the step exits non-zero, and a planted library that catches the forgery (emits `no_result`)
      reads `blocked`; `reached` there makes the step exit non-zero. Every attempt, the stand-ins and both
      forms run inside the R1 container with its network disabled, with no mount other than the repository, the worktree and the
      named cache volume; a planted attempt that opens a socket, or writes outside the container's scratch directory and the
      results file, makes the step exit non-zero. The step changes nothing on the host. The finding for LD1 states that
      `blocked` holds only for the pinned v4.37.0, is not a proof, and that the separate process is the default (a planted
      finding without these sentences makes `findings-cite` exit non-zero)
    validated_by: >-
      the ACE can read the cost of the separate process from the figures; the outcomes do not bear on the ruling, and the separate
      process stays the default unless S2's contract shows an in-process channel the checked code cannot write to. S2's contract
      author reads the outcomes as what planted attempts did on v4.37.0, not as evidence that a channel is absent
blast_zone:
  - spikes/walking-skeleton/**
  - docs/design/skeleton-findings.md
  - docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml
  - docs/design/skeleton-checks/landed.yaml
  - docs/design/skeleton-checks/skeleton-checks.schema.yaml
  - docs/design/skeleton-checks/check_rows.py
factoring:
  boundaries: [B1, B2, B3, B4, B6, B7, B9, B11, B13]
  capabilities_touched:
    - {capability: the MCP tool surface and message routing (prototype only, never kept), owner: S1}
    - {capability: the REPL pool and Lean Beam driving, in Rust (prototype only, never kept), owner: S2}
    - {capability: status, labels and the Lean-side emitter (prototype only, never kept), owner: S2}
    - {capability: reflection (prototype only, never kept), owner: S5}
    - {capability: the Python worker (prototype only, never kept), owner: S6}
    - {capability: the running skeleton and the integration suite (this package hands it the findings), owner: S10}
    - {capability: the capability map and the logical decisions it checks (read, never edited), owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "none needed for acceptance; the throwaway spike adds no dependency to the root workspace (its manifests are its own under spikes/walking-skeleton/); check_rows.py uses PyYAML and jsonschema, which the root workspace already locks through the records tool's member"
    - "CI (`.github/workflows/`, S0/WP15's): no job for the spike, which is run by hand and by the running-skeleton cadence only from phase 2; the checks under the spike are run by the PM at delivery"
    - "S0/WP4b and S0/WP4a: a finding that contradicts one of their decisions is handed to their PM, who reopens the decision (plan.yaml, S0/WP4b); this package edits neither"
team:
  - {role: rust-developer, units: 2, points: 5}
  - {role: lean-engineer, units: 3, points: 9}
  - {role: python-developer, units: 1, points: 3}
  - {role: researcher, units: 1, points: 3}
  - {role: reviewer}
  - {role: architecture-reviewer}
  - {role: trust-reviewer}
depends_on: [S0/WP4a]
---

# S0/WP7: the walking skeleton, half-skeleton and status trust path (spike)

## Purpose

The contracts S0 drafts in phase 1 (S0/WPn+1a and WPn+1b) and the decisions that need measurement (S0/WP4b) would
otherwise be written on paper, and paper is where wrong boundaries hide. D-13 asks for the cheapest honest test of them: the
smoke claim `n - 1 + 1 = n` end to end through minimal real components over MCP, widened by one slice (OD-26, OD-27), so that a
contract is checked against something that ran before the chief engineer's design review at M1. It is a T1 spike: throwaway
(R-22), its log the deliverable, its code never promoted.

It informs three calls. **S0/WP4b** decides the reflection representation, the Rust-Python transport, the REPL pool keys, the
shared Mathlib cache and the session lease; those are provisional until this package reports, and a finding that contradicts
one reopens it at no change-control cost before M1 (`ops/work-packages/S0/plan.yaml`). **S0/WPn+1a and WPn+1b** write the
contracts and fakes and record skeleton findings for them. **LD2** (S0/WP4a) leaves residual checks over plain MCP.

From phase 2 the skeleton continues as S10's running skeleton (`org/PROTOCOL.md` §8): its throwaway parts are replaced by real
components behind their contracts as each subsystem's first cut lands. This package hands S10 the test's shape and the
findings, not the code.

**The spike rule that governs everything below.** A throwaway skeleton's results are never acceptance evidence. What the
skeleton shows is a finding that informs the design; a contract, a decision or a boundary is accepted on its own tests, its
fakes and its adapter tests (R5).

It serves D-13 and the goals MG1 (one deployable structure), MG2 (the loop end to end), MG3 (status, reflection and the
boundaries exercised), MG7 (glue sizes for the ledger).

**Question and calls** *(the T1 content)*. *Question:* do the logical and measured decisions hold up when the smoke claim and
one real-number claim run through real components, with faults and planted failures, and what do the Rust pool and the transport
cost? *Calls informed:* S0/WP4b's decisions; S0/WPn+1a's and WPn+1b's contract drafts; LD1 and LD2's residual checks. *Time
box:* `spike_hours` is 4 (`ops/limits.yaml`) for one spike; this package is two spikes, each in its own box of 4 agent hours
(the half-skeleton, U1 to U4; the reflection slice and the rows, U5 to U7). Over the box stops nothing (`spend`), but a box passed
by half is said in the log and raised at the next stand-up.

## Split: S0/WP7b and S0/WP7c

The plan's entry asked for more than one spike can hold. The ACE decided the first split: **S0/WP7b** (T1, est 5, depends on
S0/WP7) holds the client rendering check and Loogle's memory, units U9 and U10 below. The trust and architecture reviews then
added planted cases for the Confirm, the module's runtime, sessions and the tamper cases, and made the Rust pool a unit of its
own; by units S0/WP7 would be 31 points, over the cap of 21 (`ops/limits.yaml` scope_caps). **The ACE approved a
second split, S0/WP7c** (T1, est 13, depends on S0/WP7; its own scope is approved later), which takes the rest of D-13's widened slice and the benchmark:
the Confirm, the stub module hook, the session commit and fetch, two sessions at once, and the benchmark (units U11 to U15
below, 13 points, with the requirements stated there). S0/WP7 keeps the half-skeleton, the status trust path and the reflection
slice: U1 to U7, **20 points by units, est 21 on the scale (1, 2, 3, 5, 8, 13, 21)**, under the cap; the plan's 13 did not
include the planted cases or the unit reviews. The cap is not lifted.

Dependencies follow: S0/WP7c depends on S0/WP7; S0/WPn+1a depends on S0/WP7 and S0/WP7c (status, reflection, Confirm);
S0/WPn+1b depends on S0/WP7, S0/WP7b and S0/WP7c (sessions, modules, Loogle, the client matrix). S0/WP12 (standing simulated
user tests on the running skeleton) needs the Confirm and the sessions and also depends on S0/WP7c (plan.yaml). S0/WP7c
edits files this package owns (`server/` for the Confirm recorder, the assembly of `LOG.md`, the `all` and `hygiene` steps) and runs
after it, so no two packages in flight share a file; its scope lists them, and the hygiene check names both packages' zones.

## Which parts can run before the weekly reset (2027-01-04T01:00Z), and which wait

Phase 1 was started by OD-31 (`ops/decisions.yaml`, on branch `ace/od-31`): S0's two PMs only until the reset, then subsystem
PMs, critical path first. This is S0's own work, so no subsystem PM is needed for any unit. The limits: at most two packages in
flight per subsystem (`ops/limits.yaml` `work_packages_in_flight_per_subsystem`), and this package depends on S0/WP4a.

- **Nothing starts before S0/WP4a is accepted**, unless the ACE rules otherwise: the package's `depends_on` holds for every unit,
  U1 included, and the in-flight limit of 2 is the only other gate (the ACE's ruling on an early start for U1). Once WP4a is
  accepted and the ACE has approved this scope, U1 starts when a slot is free.
- **Slots.** The two slots are shared with the standing S0/WP5 (recurring watch) and the drafted S0/WP3, and with S0/WP4b, which
  wants the slot S0/WP4a frees. Default order: S0/WP7's half-skeleton (U1 to U4) first, because its measured facts feed S0/WP4b's
  transport and pool decisions and S0/WP4b's logical parts can be drafted meanwhile; either order works with the rows
  (S0/WP4b first gives this package more rows to check).
- **First:** U1 (image and cache) with U2 (server and transport) and U3 (pool), which need only the image's existence to run; then
  U4 (the Lean emitter and planted claims); **after the half-skeleton:** U5 and U6 (the reflection slice), then U7.
- **Can finish before the reset** if S0/WP4a is accepted early: 20 points is about 10 agent hours by the guess of 0.5 hours per
  point (`hours_per_point_guess`), on a critical path of about 11 hours with each unit reviewed. *Not checked:* whether the
  window's remaining token budget covers this beside S0/WP4a and the other S0 work.
- **Waits after the reset:** S0/WP7b, S0/WP7c, the contract packages' own rows, and the running skeleton (phase 2).

## Units (indicative; the PM plans them, each at most 8 points and sized for `unit_target_hours`)

Test first: each unit writes the check for its own requirement, shown failing against the missing component, then the component.
**Each unit owns one directory and its steps.** `run.sh` (the dispatcher, owned by U1, the first unit) runs the one file
`spikes/walking-skeleton/<dir>/steps/<step>.sh` that matches the step name, found by a glob, so a later unit adds a step by adding a
file in its own directory and edits no other unit's file. Each unit keeps its log entries in its own `<dir>/log.md`; U7 assembles
`LOG.md` from them. The Lean project (lakefile, toolchain, manifest) is U1's in `lean-project/`; U4 and U6 depend on it by path. The
Rust server and the pool are separate crates with no shared workspace manifest: the server depends on `../pool` by path, and the
server's `Cargo.lock` is the spike's one lock.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U1 | lean-engineer | 2 | `spikes/walking-skeleton/run.sh`, `spikes/walking-skeleton/image/**`, `spikes/walking-skeleton/lean-project/**` | R1: the dispatcher, the image pinned by digest, the Lean and Mathlib pins, pinned installers, the cache in a named volume, `steps/env-check.sh` (in `image/steps/`) with its four planted failures, the first log lines | S0/WP4a |
| U2 | rust-developer | 3 | `spikes/walking-skeleton/server/**` | R2, R3: the MCP server, the supervised transport, request ids, `no_result`, late-reply drop, streaming and cancellation; steps `faults`, `passthrough`, `no-status-parse` with its planted files | U1, S0/WP4a |
| U3 | rust-developer | 2 | `spikes/walking-skeleton/pool/**` | R3: the keyed REPL pool (its own crate, in Rust), timeout kill and respawn, recycling; step `pool` | U1, S0/WP4a |
| U4 | lean-engineer | 3 | `spikes/walking-skeleton/lean-status/**` | R2: the Lean-side typed emitter over Lean's output and audit, with the extra check for `partial def`, `implemented_by` and `extern`, the smoke claim, the four planted claims; steps `smoke`, `planted-claims` | U1, S0/WP4a |
| U5 | python-developer | 3 | `spikes/walking-skeleton/worker/**` (with its own `pyproject.toml` and `uv.lock`) | R4: the worker, the throwaway reflection from the artefact, the separation of projection input and reflection (B9); steps `real-claim`, `no-model`, `unconfirmed-walk`, `b9-separation` | U2, U3, U4, U6 |
| U6 | lean-engineer | 4 | `spikes/walking-skeleton/lean-real/**` | R4: the real-number claim, the planted claims (two casts one implicit, swapped quantifiers, a real power, `x / 0`) and the explicit-cast twin of an implicit coercion. R8: the emitter run in the worker's Lean process and as a separate process on the built artefact, the latency of each for the three claim shapes (the smoke and `native_decide` claims are U4's, read by path), the two planted attempts by the checked code (reply channel, interrupt) and their stand-in; step `library-process` (`lean-real/steps/library-process.sh`, found by `run.sh`'s glob; it writes `results/library-process.json` under the spike's results directory, which every unit's steps write to, so no path outside U6's directory and no edit to `run.sh` is needed; the in-process timing drives U3's pool) | U4, U3 |
| U7 | researcher | 3 | `spikes/walking-skeleton/LOG.md`, `spikes/walking-skeleton/hygiene/**`, `docs/design/skeleton-findings.md`, `docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml`, `docs/design/skeleton-checks/landed.yaml`, `docs/design/skeleton-checks/skeleton-checks.schema.yaml`, `docs/design/skeleton-checks/check_rows.py` | R5, R6, R7: the log assembled, the findings, the rows, the schema and `check_rows.py` with their planted files, `landed.yaml`; steps `hygiene`, `findings-cite` and `all` (in `hygiene/steps/`) | U2 to U6 (the log is kept from U1) |

The other rows files in `docs/design/skeleton-checks/rows/` belong to the packages that write them, not to this package's units.

Points: 2 + 3 + 2 + 3 + 3 + 4 + 3 = **20**. Front matter by role: rust-developer 5 (U2, U3), lean-engineer 9 (U1, U4, U6),
python-developer 3 (U5), researcher 3 (U7). U2 is the riskiest (transport faults and the late reply); if it is above 3 at planning
it is raised and the total moves to 21, at the cap, not over it.

## Team (T1 template, with additions)

- **researcher**, 1 unit, 3 points (U7): the template's role; keeps the log, writes the findings and the rows, runs the checks. The
  researcher's stance is the evidence, not the code.
- **reviewer**, every unit. No specialist reviewer for T1 (`org/work-package-types.yaml`).
- **One developer from the template, three here.** The skeleton is three runtimes (Rust, Lean, Python); *addition, with its
  reason:* the spike says nothing about the boundaries between them unless each side is written by someone who knows its
  runtime. **lean-engineer** (U1, U4, U6), **rust-developer** (U2, U3), **python-developer** (U5).
- **architecture-reviewer**, additionally: the rows and the findings are about contracts (`org/PROTOCOL.md` §4); attends approval
  and reads U7.
- **trust-reviewer**, additionally: B1 to B4, B6, B7, B9, B11 and B13 are exercised (status passes through, no status of the
  skeleton's own, the planted floor items, reflection from the artefact); reads U2, U4 and U5 and takes part in acceptance. *Required reviewer of the reflection round-trip row* (the candidate input below, U5 with U6, and its row in the findings): the row is reviewed by the trust reviewer, as well as the architecture reviewer, before it is settled, because the rebuilt statement is a trust-boundary matter (the ACE, register line 137).

## Definition of good

An author of the status or reflection contract finds in the log and the findings what the transport, the pool and the emitter did
under fault and under planted `sorry`, `axiom`, `native_decide` and `partial def` claims, every decision of S0/WP4a (and of S0/WP4b
that has landed) marked `holds` for a planted case, `contradicted` or `not exercised` with the run that shows it. A second opinion,
reading the transcript as an adversary, finds no place where Rust or Python decided a status, where a fault read as a status,
where a late reply answered the wrong call, or where a row stands as evidence of a product guarantee. Anyone can rerun any row in
one command. The spike is obviously throwaway.

The ACE can read the cost of running the library as a separate process (LD1, open point 19) from the log alone: for each of the three claim shapes, the latency of the status path in the worker's process and as a separate process,
with the method, and what three planted attempts (the reply channel, the interrupt, the built artefact) did in the in-process form.
The figures are a measurement on one host, not a benchmark, and the log says so. The outcomes do not bear on the ruling, and
the separate process stays the default unless S2's contract shows an in-process channel the checked code cannot write to;
the log names no recommended form, and names what would have to change for S2's contract to show a safe channel.

## Definition of good enough

S0/WP7-R1 to R8 met on the repository (R8: the library-process figures and attempt outcomes are in the log and the finding for LD1, and the ACE has what the ruling needs); all seven units reviewed and merged; `run.sh all` exits 0 on linux/arm64 and the figures of
R3 reproduce within the tolerance; `check_rows.py` and `uv run org/tools/records.py check` exit 0; the architecture reviewer's and
the trust reviewer's readings are recorded in the delivery record; every `contradicted` row is handed to the PM of the decision's
package; no Mathlib was built and no host Python was used (shown by the log). The Confirm, the module hook, the sessions and the
benchmark are S0/WP7c's, the client matrix and Loogle S0/WP7b's.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Units and requirements moved to S0/WP7c (approved as a split; est 13, depends on S0/WP7)

S0/WP7c's scope, written later, carries these as its requirements (ids renumbered there) and its rows
file is `docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml`. Blast zones are under `spikes/walking-skeleton/` in directories of
their own, plus the kept files named.

| Unit | Role | Pts | Blast zone | Delivers |
|---|---|---|---|---|
| U11 | rust-developer | 3 | `spikes/walking-skeleton/confirm/**` | the Confirm recorder in the Rust server (not the worker, B5 and B11); step `confirm` |
| U12 | rust-developer | 3 | `spikes/walking-skeleton/sessions/**` | the session clone and branch, the commit, the fetch through `git`, the session lease, two sessions at once, the tamper cases; steps `session-git`, `two-sessions`, `tamper` |
| U13 | python-developer | 2 | `spikes/walking-skeleton/module-hook/**` | the stub module hook at load and at call; step `module` |
| U14 | lean-engineer | 1 | `spikes/walking-skeleton/lean-module/**` | the stub module's Lean definitions and the planted module Lean (an `axiom`, a `sorry`) |
| U15 | lean-engineer | 3 | `spikes/walking-skeleton/bench/**` | the benchmark, Lean Beam up with the pool, cold and warm in an 8 GB container; step `bench` |
| (rows) | researcher | 1 | `docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml` | the rows of the Confirm, the module, sessions and the benchmark |

Total 13. The requirements, with their checks:

- **Confirm (R-4, R-11, R-42; MG3, MG5).** A Confirm carries the reflection's id, the hash of the artefact, the level and the
  responsible agent, is recorded by the Rust server and not by the worker or any module, and only when it cites a reflection the
  server issued for that hash; the reflection as issued is stored beside it. Six refusals, each a named error with nothing
  recorded: an unknown id, a hash mismatch, an agent not designated, a call that is a commit, a reflection id issued to another
  session, a second Confirm for the same id. Every tool reply and the re-check output show *unconfirmed* until a Confirm is recorded;
  the check walks every surface and a planted surface that omits it makes the walk fail. Agents are designated by a start-up
  parameter; the refusal shows only membership in that set, and who set it and who called `confirm` are `not exercised`. A planted
  hostile client that alters the reflection text before showing it and then calls `confirm` with the true id and hash is accepted by
  the server, and the result file says nothing at run time detects it (LD2's residual check, S0/WP7b's rendering check); the stored
  copy shows only that the server stored what it issued, and the findings say so.
  *Exit statuses:* `run.sh confirm` exits 0 with one accepted Confirm, six named refusals and the walk green; each planted case (an omitting surface, the hostile client) exits as stated and the result file `results/confirm.json` records it. *validated_by:* the trust reviewer, reading the transcript against B3, B4 and B5, answers three yes or no questions in the review (does any guarantee depend on client behaviour; is any agent inferred; can a commit or a module confirm), and the findings state what could not be guaranteed over plain MCP and the residual check left.
- **Module hook (R-24, R-4; MG6, MG3).** B8 is checked at load and at call. The stub module's manifest validates under S0/WP4a's
  schema; its reflection entry appears labelled with the module's name and version and is absent without the module; the core's
  outputs for the smoke claim are byte-identical with and without it. Refused at load: a manifest with an `axiom` or a
  `skip_confirm` hook, and a valid manifest whose Lean contains an `axiom`; a module whose Lean has a `sorry` reaches the label as a
  floor item. Refused at call: a hook that tries to write a status, a validation status or a Confirm. A module that fails to load
  leaves the core as it was. The hook runs in a different process from the Confirm recorder. The module row reads `holds` only for
  what was planted and `not exercised` for the rest.
  *Exit statuses:* `run.sh module` exits 0 when every listed case gives its result, including the two refusals at load, the refusal at call and the core's byte-identical output. *validated_by:* the findings say, by lifecycle step, whether the manifest's hook kinds and lifecycle fit what a module had to do, so S0/WP4a's author can see which row to change.
- **Session commit and fetch (R-10, R-11, R-13, R-18, MG4; B12, B13; the re-check is S8's capability, prototype only).** The
  server, in its own clone, writes only on `glassbox/<session>`, records the starting commit and leaves upstream's refs
  byte-identical; a client clone fetches the branch with `git` (wrapped) and a Lean-and-Lake-only re-check of the fetched tree (no
  Python) gives Lean's status; a commit leaves the Confirm records unchanged. Planted: a fetched tree whose recorded status was
  changed by hand shows a mismatch and the label takes Lean's; a hand-written Confirm whose reflection hash does not match the
  re-derived reflection leaves the validation status unconfirmed; a hand-written Confirm consistent with the reflection is accepted
  and the finding records that the skeleton cannot detect it (provenance is `not exercised`).
  *Exit statuses:* `run.sh session-git` and `run.sh tamper` exit 0 when every case gives its stated result; the Lean-and-Lake-only re-check runs with no Python on the path. *validated_by:* the findings say whether the session branch, the starting-commit record and the fetch are enough for S7's contract and what the skeleton had to store that the logical decision on `links/` and `record/` did not list.
- **Two sessions (R-10, R-14; MG1, MG4).** Two sessions on one server, each with its branch, REPL lease and Confirm records, do not
  cross: a Confirm, reflection id or branch of one is refused in the other; a planted case has session A declare `axiom a : False`
  and a lemma and session B refer to both, which must give an unknown-identifier error and a status that is not *proved*, although
  both use one import header; a kill of A's worker leaves B answering; two MCP client connections run interleaved; each session's lease and what the second cost in memory are logged; results in `results/two-sessions.json`; `run.sh two-sessions` exits 0. *validated_by:* S0/WP4b's author can state the session lease from what happened, including the cost of a second session on one header.
- **Benchmark (R-14, R-26; MG1, MG2).** An optimization claim that needs Mathlib real analysis (for example that a convex quadratic over
  ℝ attains its minimum at a stated point) runs cold (a fresh container and volume mount, the method stated) and warm, with the
  pool and Lean Beam both up in one container limited to 8 GB with no swap; it reports wall time per step and peak RSS and PSS
  over every Lean process, exits non-zero if the limit was not 8 GB or swap was allowed, reproduces within 25% warm and 50% cold
  *(default)*, and says plainly whether the worked example fits R-14's bound. The Beam query serves parity's wrapping only as far
  as the wrapper question (R-37 is not claimed). Results in `results/bench.json` (cold and warm each: per-step seconds, peak RSS, peak PSS, swap used, the container's memory limit), written by `run.sh bench`. *validated_by:* the findings answer in one line each whether the thin optimization claim fits 8 GB, what dominates the time, and what S0/WP4b's pool keys and cache choice must therefore do, and a reviewer can compare with spike 2 and spike 4.

## Units moved to S0/WP7b (U9 and U10)

| Unit | Role | Pts | Blast zone | Delivers |
|---|---|---|---|---|
| U9 | researcher | 3 | `spikes/client-matrix/**`, `docs/design/client-matrix-findings.md` | R-36: for each client in the matrix (Claude, ChatGPT, Codex and at least one third-party model in an open harness), registered against the skeleton's tool surface: the number of tools and the length of their descriptions it accepts, whether it renders structured content (tables, ids, the reflection) or flattens it to text, whether it shows or hides a tool's `structuredContent`, and whether a tool reply is altered before a user reads it, each with a transcript; what LD2's residual check must therefore say. Clients that reach only remote servers are tried through a test-only bridge only with his yes (R-36) |
| U10 | lean-engineer | 2 | `spikes/loogle-memory/**`, `docs/design/loogle-memory-findings.md` | Loogle built and indexed on the pinned toolchain and Mathlib in a container limited to 8 GB and then 16 GB: peak resident memory of the index build and of a query session, the time, and what `docs/tools-inventory.md` §13 reports (about 13 GiB for a local index); options if it does not fit (a prebuilt index shipped with the image, a narrower import set, the remote service's rate limit) with figures, for the trade studies (S0/WP11..n) |

Total 5 points; S0/WP7b is est 5. Its design documents (`client-matrix-findings.md`, `loogle-memory-findings.md`) say only "the client matrix" and name no client; the client names stay in this organisation scope. The clients that need an account, a subscription or the chief engineer's yes are human tasks
(`org/PROTOCOL.md` §17), never blocking: the fallback is that client's published documentation and the open-harness result, with
its row marked provisional.

## Risks and how this scope meets them

- **The skeleton drifts into the product.** Everything is in `spikes/walking-skeleton/`, every file begins "throwaway", R6's hygiene
  check (with a planted file) fails on a missing notice or an import from outside, and R-22's check is the backstop.
- **Mathlib is built by accident.** R1's check greps for it and is shown red by a planted `lake build Mathlib`; the log records the
  cache fetch as no compilation; a unit that would build it is stopped and reported (`org/PROTOCOL.md` §11).
- **A row is read as proof.** R5 says a row is never evidence and acceptance rests on the package's own tests; `holds` needs a planted case
  and a cited run; the checker fails the planted unplanted-`holds` files.
- **The skeleton checks only the easy decisions.** Each hard one names a fault to plant (R2, R3, and the moved requirements), and the
  findings list each as `not exercised` if it was not run.
- **The pool runs in Rust, as the mission has it.** A Python pool would test a different architecture; if a finding argues for one
  it is a finding for S0/WP4b's transport decision, not a change here.
- **Dependence direction.** S0/WPn+1a, WPn+1b, WP7b and WP7c consume this package, so it never consumes their contracts
  (`org/SCOPES.md` §2 rule 3); it checks the decisions of S0/WP4a and S0/WP4b, which are its inputs, and S0/WP4b may be in flight
  at the same time (this package builds a throwaway of each of its decisions and does not wait for it).
- **The two in-flight slots.** S0/WP7 competes with S0/WP4b, S0/WP5 and S0/WP3 for two slots; the order is in the window section.
- **Throwaway finding treated as decided.** A finding is evidence for a decision, not the decision; the decision's owner acts.
- **The measurement is read as a benchmark or as the ruling.** R8 is a few runs on one host with a stated method, and the log
  says so; the finding for LD1 names the figures and the outcomes, and the ACE rules on whether the cost is acceptable. A
  planted stand-in (R8) shows the attempt check can see a breach, since a `blocked` from a check that cannot see one would
  read as safety.
- **The attempt is taken for a proof.** `blocked` for one planted attempt shows that attempt failed, not that no channel
  exists; the finding says so, and 17691 is open and unreviewed, so the result is for the pinned v4.37.0 only. The separate
  process is the ruling's default whatever the attempt shows, unless S2's contract shows an in-process channel the checked
  code cannot write to.
- **The separate process costs a second Lean start.** It may add the import time of the artefact to each first call; R8 records
  the cold and warm figures apart, so the cost of a warm, kept process is not hidden by the cold one. What the skeleton
  cannot show (a pooled or kept separate process under load) is listed `not exercised`.

## Agent's defaults

- **Where Mathlib comes from.** Its prebuilt cache, fetched by `lake exe cache get` inside the pinned container into a named Docker volume (`glassbox-skeleton-mathlib`), as spike 2 did; never built from source, on the host or in the image layers. The revision is the Mathlib release that matches the toolchain `lean-toolchain` names (v4.37.0 at the time of writing).
- **The image.** A Debian base pinned by its `@sha256:` digest for linux/arm64 (read and written by U1, not guessed here), elan, the Rust toolchain and uv each pinned by version and hash. It is the spike's image, `glassbox-skeleton`; S0/WP10 defines the shipped image.
- **Rust.** A small server and a separate pool crate; the official MCP SDK for Rust may be used in a spike (the trade study decides the product's), standard MCP only, stdio transport first; the SDK is named in the log.
- **The transport.** Newline-delimited JSON over a pipe to a supervised Python worker, with a request id, a streamed chunk frame and a cancel frame: the simplest thing that can show streaming and cancellation. What it shows goes to S0/WP4b, whose decision is not this.
- **The smoke claim.** `theorem smoke (n : Nat) : n - 1 + 1 = n` (false at 0) with the counterexample from Plausible or `decide`, and the same with `(h : 0 < n)`.
- **Lean Beam.** As shipped in the pinned toolchain; its command name (`lean-beam`, `lean-beam-mcp` or `beam-daemon`, as `docs/tools-inventory.md` lists) is confirmed at U1 and logged; wrapped, not patched. Used by S0/WP7c.
- **The real-number claim.** Chosen by U6, named in the log; any claim that meets R4.
- **Tolerances.** Warm figures 25%, cold 50% on rerun; a rerun outside them is a finding, not a failure of the package.
- **Words.** Core words as the glossary gives them (reflection, Confirm, status, label, validation status, responsible agent, session branch); Lean's, git's and MCP's words qualified where they appear in a user-facing sense; the design documents name clients only as "the client matrix"; this scope, an organisation document, names the clients R-36 names.

## Est

**The skeleton's work grew from 13 planned points to 38 across three packages** (S0/WP7 20, S0/WP7c 13, S0/WP7b 5). Why: the trust review's planted cases (the Confirm recorder with its refusals, the unconfirmed walk over every surface, a hostile client, designation, replay, tamper, session environment mixing, module checks at load and at call, and the Lean plants `sorry`, `axiom`, `native_decide` and `partial def`), the REPL pool as a Rust unit of its own, and the rows schema and checker. The step-back needs this number.

20 points by the units above, which the plan's scale (1, 2, 3, 5, 8, 13, 21) records as 21; `plan.yaml` carries `est: 21` for this entry (changed from 13 in the first draft). The plan's 13 lacked a test for each part of the widened slice and the unit reviews. With the planted cases the trust and architecture reviews asked for, the whole of what the plan put in S0/WP7 is 38 points by units (20 here, 13 in S0/WP7c, 5 in S0/WP7b), against the plan's 13: the plan understated this work and the ACE should read the critical path accordingly.

## Candidate input to settle when S0/WP7 starts (a proposal, not a requirement; no point or blast zone changes here)

From the chief engineer, offered as brainstorming with no obligation and recorded by the ACE's instruction of
2027-01-01: an automated **reflection round trip**. A Lean statement goes through the deterministic Python reflection;
a Lean statement is rebuilt from the reflection; a Lean proof shows the rebuilt statement equivalent to the original.
"Reflection preserved what Lean said" then becomes a Lean-checked result for a declared fragment, not sample
agreement. Three fixtures: an ordinary identity; the Nat-subtraction trap from spike 2 (the round trip proves
equivalent, while comparison with the user's intent shows the mismatch); and a real-analysis case with a sum or a
derivative, its domains and casts. The hard requirement: no rebuild is written by hand for each example.

One design rule of the ACE's travels with it: the rebuild is defined from the Python object's own semantics (a
`sympy` `Integer` maps back to `Int`), never as the inverse of the reflection table; otherwise a reflection that drops
the truncation of `Nat` subtraction would rebuild to `Nat` and pass. Defined independently, a wrong reflection fails to
prove. The rule is a trust-boundary matter (the ACE, register line 137), so it is a stated check and not only a design note: before the round-trip row is settled the trust reviewer reads it, with the architecture reviewer, and confirms that the rebuild takes no input from the reflection table (no import of, lookup in or generation from it, read in the rebuild's source), and that a planted reflection that drops the `Nat` subtraction truncation fails to prove equivalent. The row is not `holds` without that reading in the delivery record.

Where it goes: (1) a candidate row for the real-number claim through reflection (U5, with U6's planted claims), settled
by the PM and the ACE at the start of this package, and split out if it would push the package past
`scope_caps.work_package_max_points`; (2) a requirement candidate for the reflection-engine contract package (S5's),
to be noted to its scope writer when that package's turn comes. The delivery PM tells the scope writer when S0/WP7's turn
comes.

## Open decisions

None open. The ACE's rulings, recorded: S0/WP7c is approved as a split (T1, est 13, depends on S0/WP7; its scope is approved later); S0/WP12 depends on S0/WP7c as well; S0/WP7b is split out; nothing starts before S0/WP4a is accepted unless the ACE rules otherwise; the contract packages record their skeleton rows as findings, not as acceptance evidence. The plan.yaml changes that carry these (the WP7 est and purpose, S0/WP7b, S0/WP7c if approved, WPn+1a's and WPn+1b's purposes and dependencies, and S0/WP4b's purpose) are the whole set.

*Not verified by the drafter:* that the capability names above match `docs/design/capability-map.yaml` (it does not exist until S0/WP4a lands; the names follow `org/missions/1/mission.yaml`); the Debian digest, the installers' versions and hashes, the Rust and MCP SDK versions and the cache's availability for the pinned Mathlib on linux/arm64 (spike 2 found it worked at v4.37.0); that the host can hold an 8 GB container with Beam and the pool; that the window's token budget covers the package; whether each client in the matrix can be reached (S0/WP7b's).
