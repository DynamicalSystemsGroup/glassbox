---
id: S0/WP7
title: the walking skeleton and its performance benchmark (spike)
type: T1
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work; a T1 spike that exercises the trust path and feeds contracts; the ACE approves it, not the phase-1 self-approval exception for S0's spikes), with the architecture reviewer (the contract checks) and the trust reviewer (B1, B3 to B5, B8, B11, B12) attending; in the register
acceptance: the ACE, in ops/records/S0/WP7.yaml and the register, with the architecture reviewer and the trust reviewer
goals:
  - id: S0/WP7-G1
    text: >-
      the half-skeleton (D-13) runs: the smoke claim `n - 1 + 1 = n` goes end to end over MCP through a minimal Rust
      server, a supervised Python worker and a keyed REPL pool in a pinned image with Mathlib from its cache, and
      reflection shows the gap at n = 0; it gives S0/WP4b the first measured facts on the transport and the pool
  - id: S0/WP7-G2
    text: >-
      the skeleton is widened by the one slice D-13 names: a Mathlib real-number claim carried through reflection with a
      real-valued sum or derivative, one stub module hook, a session commit and fetch, a Confirm, and two sessions at
      once
  - id: S0/WP7-G3
    text: >-
      what the skeleton shows is checked against each logical decision of S0/WP4a and each measured decision of S0/WP4b
      that exists by then, and is recorded in a form that the contract work packages (S0/WPn+1a, S0/WPn+1b) reuse row by
      row: each row holds, or is contradicted and reopens the decision at no change-control cost before M1
  - id: S0/WP7-G4
    text: >-
      a realistic performance benchmark gives the numbers the design rests on: an optimization claim with Mathlib real
      analysis, cold and warm, the REPL and Lean Beam running together, wall time per step and peak memory against the
      8 GB bound of R-14
  - id: S0/WP7-G5
    text: >-
      all of it is throwaway: the code lives under `spikes/walking-skeleton/` with its own pins and is never promoted;
      only the log, the findings and the contract-check record persist, and S10 rebuilds the running skeleton from
      them behind the contracts in phase 2
non_goals:
  - "any kept service code (R-22): nothing here moves to `src/` or a crate, and S10's running skeleton (phase 2) reuses the findings and the test's shape, not this code"
  - "the decisions themselves: the reflection intermediate representation, the Rust-Python transport, the REPL pool keys, the shared Mathlib cache and the session lease are S0/WP4b's; this package builds a throwaway version of each and reports what it saw"
  - "the interface contracts and their fakes (S0/WPn+1a, S0/WPn+1b): this package checks the decisions that exist and leaves the skeleton runnable until M1 so those packages check their contracts against it (open decision 3)"
  - "the client matrix's rendering check and Loogle's memory measurement: proposed as S0/WP7b (open decision 1); the skeleton's tool surface is the fixed input they use"
  - "building or patching any Lean tool: the REPL, Lean Beam, Lean's own audit and Plausible are wrapped as shipped (B7); nothing here is a second implementation of S2's, S5's or S7's capability that is kept"
  - "building Mathlib, on the host or anywhere: it comes from its prebuilt cache into a pinned image (R-14)"
  - "the image definition that ships (S0/WP10), the sandbox (R-20), authentication, hosting, or a user-facing interface"
  - "any requirement data, trade study or decision record: a finding that calls for one is handed to its owner"
deliverables:
  - {id: S0/WP7-D1, path: spikes/walking-skeleton/, serves: [S0/WP7-G1, S0/WP7-G2, S0/WP7-G4, S0/WP7-G5]}
  - {id: S0/WP7-D2, path: spikes/walking-skeleton/LOG.md, serves: [S0/WP7-G1, S0/WP7-G2, S0/WP7-G4, S0/WP7-G5]}
  - {id: S0/WP7-D3, path: docs/design/skeleton-findings.md, serves: [S0/WP7-G1, S0/WP7-G3, S0/WP7-G4]}
  - {id: S0/WP7-D4, path: docs/design/skeleton-checks.yaml, serves: [S0/WP7-G3]}
  - {id: S0/WP7-D5, path: spikes/walking-skeleton/checks/, serves: [S0/WP7-G3, S0/WP7-G5]}
requirements:
  - id: S0/WP7-R1
    text: >-
      The skeleton runs in one image built from a base pinned by digest, with the Lean toolchain of the repository's
      `lean-toolchain` and a Mathlib revision pinned in the spike's own manifest; Mathlib arrives by its prebuilt cache
      (`lake exe cache get`), never by a source build, on linux/arm64 first, and the cache lives in a named volume,
      not in the image layers. Nothing is built on the host: every Lean and Rust build runs in the container. Containers,
      images and volumes are named `glassbox-` and removed after each run, the cache volume excepted and listed in the log
    traces_to: [R-14, R-13, MG1]
    verified_by: >-
      `spikes/walking-skeleton/run.sh env-check` exits 0: the Dockerfile's `FROM` carries a `@sha256:` digest, the
      manifest's Mathlib rev and `lean-toolchain` agree, no file or log line runs `lake build` on Mathlib or a
      `git clone` of it outside `lake`, the image's `uname -m` is recorded, and the log records the cache fetch as
      "no compilation"; the same command run against a planted Dockerfile with a tag-only `FROM` exits non-zero
    validated_by: >-
      a reviewer on a machine that has never seen Mathlib reaches a working skeleton from the log's commands without
      compiling Mathlib, and the time from clean to first result is recorded as an input to TC-5
  - id: S0/WP7-R2
    text: >-
      The half-skeleton carries the smoke claim `n - 1 + 1 = n` (natural numbers) end to end over MCP: a client calls a
      tool, a minimal Rust server (one process, standard MCP only) relays it over a supervised transport to a Python
      worker, which drives the REPL pool and returns a typed reply. Lean's verdict, not the worker's and not the
      server's, is the status; the reply shows the gap at n = 0 (Lean's own counterexample, from Plausible or
      `decide`, passed through unchanged) and the claim proved with the hypothesis `0 < n`. A timeout, a worker crash
      and a malformed reply each read *unknown* and never a status
    traces_to: [R-1, R-17, R-34, MG1, MG2]
    verified_by: >-
      `spikes/walking-skeleton/run.sh smoke` exits 0: it starts the server, calls the tool through an MCP client, and
      asserts the status field equals the one Lean's output gave (compared by hash of the field), the gap at n = 0
      is present, and the proof with `0 < n` is present; `run.sh smoke-faults` exits 0 with three planted faults (a
      killed worker, a REPL that never replies, a reply that is not JSON) each producing *unknown*, and a planted
      worker that claims `proved` in text produces no status; `run.sh checks no-status-parse` exits 0: a grep over the Rust
      source finds no comparison or parse of status text
    validated_by: >-
      the reviewer reads the transcript and can say, for the smoke claim, which component produced each field and that
      none but Lean produced the status; the findings name what the transport and the pool had to do that the logical
      decisions did not anticipate
  - id: S0/WP7-R3
    text: >-
      The REPL pool and the transport are built thinly and measured: a pool keyed by import header, a timeout that kills
      the process group and respawns, recycling after a stated number of uses, streaming of a long result and
      cancellation of a call in flight over the transport. The log records, for each, what worked, the numbers (import
      time cold and warm, respawn time, resident and proportional memory per REPL) and what S0/WP4b's decision must
      therefore handle
    traces_to: [R-14, R-17, MG1]
    verified_by: >-
      `run.sh pool` exits 0 and writes `results/pool.json` with the fields named in the log: cold and warm import seconds,
      respawn seconds, RSS and PSS per REPL for one and three REPLs on one header, and the outcome of a cancelled call
      (the killed process group left no orphan, checked by `ps` in the container); rerun, each figure is within 25% of
      the log's *(default)*
    validated_by: >-
      S0/WP4b's author can choose the pool keys, the recycling rule and the transport's cancellation from these figures
      and the log's findings, without running anything
  - id: S0/WP7-R4
    text: >-
      The widened slice's real-number claim is a Mathlib statement over the reals with at least one real-valued sum or
      derivative (for example the derivative of `fun x : ℝ => x ^ 2` at a point, and a finite sum of casts from ℕ).
      Reflection is deterministic and LLM-free, derived from the Lean artefact alone, and shows what the drafter chose
      that a reader might not see: the types, the ℕ to ℝ casts, the junk-prone operations (division, real powers) and
      the quantifier order. The reflection carries an id and the hash of the artefact it was derived from. The
      reflection's form here is throwaway; it is not S0/WP4b's representation
    traces_to: [R-2, R-34, R-42, MG2, MG3]
    verified_by: >-
      `run.sh real-claim` exits 0: the claim elaborates in the pool with Mathlib imported; the reflection lists the sum's
      or derivative's types and at least one cast; two runs on the same input give byte-identical reflections, and the
      reflection step runs with the container's network disabled and no model call in its path (the worker has no
      model client, checked by `run.sh checks no-model`); a planted claim that uses `x / 0` for a real is shown with the
      junk value flagged
    validated_by: >-
      a reviewer who is not a Lean expert reads the reflection of the derivative claim and can say what was chosen for
      them; the findings say what the reflection needed from Lean that the logical decisions did not list
  - id: S0/WP7-R5
    text: >-
      One stub module hook runs: a stub module (a manifest under S0/WP4a's schema, and a Lean definition file it
      supplies) adds one reflection entry hook for the real-number claim, and the entry appears in the reflection. The core
      is unchanged when the module is absent; a module whose manifest names an axiom, or a hook that skips Confirm, is
      refused by the schema before it loads, and a module that fails to load leaves the core as it was and is reported
    traces_to: [R-24, MG6, MG3]
    verified_by: >-
      `run.sh module` exits 0: the stub manifest validates against `docs/design/module-manifest.schema.yaml` (S0/WP4a-D6),
      the entry appears with the module loaded and is absent without it, the core's tool list and outputs for the smoke
      claim are identical with and without the module (compared byte for byte), and the two planted manifests (an `axiom`
      entry, a `skip_confirm` hook) are each refused with the schema's message; a module whose Lean does not elaborate
      is reported and the server still answers the smoke claim
    validated_by: >-
      the findings say whether the manifest's hook kinds and its lifecycle, as S0/WP4a wrote them, fit what a module
      actually had to do, by lifecycle step, and S0/WP4a's author can see which row of the manifest to change
  - id: S0/WP7-R6
    text: >-
      A session commit and fetch work under the five git rules (R-10): the server, running in its own clone, writes only
      on a branch `glassbox/<session>`, records the session's starting commit, and never touches upstream; a client-side
      clone fetches that branch (by the `git` command, wrapped and not reimplemented) and the fetched commit reproduces
      the Lean status when the claim is re-checked in the pinned image with Lean and Lake alone. A commit never writes
      a Confirm, and the validation status is the same before and after it
    traces_to: [R-10, R-11, R-13, R-18, MG4]
    verified_by: >-
      `run.sh session-git` exits 0: after a commit, `git branch --list` in the service clone shows only
      `glassbox/<session>` new, upstream's refs are byte-identical before and after, the fetch lands the branch in a
      second clone, a Lean-and-Lake-only re-check (no Python on the path) of the fetched tree gives the recorded status,
      and the session's Confirm records are unchanged by the commit (compared as files)
    validated_by: >-
      the findings say whether the session branch, the starting-commit record and the fetch are enough for S7's
      contract, and what the skeleton had to store that the logical decision on `links/` and `record/` did not list
  - id: S0/WP7-R7
    text: >-
      A Confirm is a tool call that carries the reflection's id, the hash of the Lean artefact it was derived from, the
      level and the responsible agent the user designated; the skeleton records it only when it cites a reflection the
      server issued for that hash, and stores the reflection as issued beside it. It is refused for an unknown
      reflection id, for a hash that no longer matches the artefact, for an agent not designated, and when the call is a
      commit. Until a Confirm is recorded, every report the skeleton produces shows the claim's meaning as unconfirmed,
      whatever Lean proved
    traces_to: [R-4, R-11, R-42, MG3, MG5]
    verified_by: >-
      `run.sh confirm` exits 0: one accepted Confirm is recorded with its reflection as issued; the four refusals each
      return their named error and record nothing; a report read before the Confirm shows *unconfirmed* for a claim Lean
      proved, and the same report after it shows the Confirm with its agent; the Confirm's stored reflection is
      byte-identical to the one the client received
    validated_by: >-
      the trust reviewer, reading the transcript against B3, B4 and B5, answers three yes or no questions in the review
      (does any guarantee depend on client behaviour; is any agent inferred; can a commit confirm), and the findings
      state what the skeleton could not guarantee over plain MCP and the residual check left
  - id: S0/WP7-R8
    text: >-
      Two sessions run at once on one server without crosstalk: each has its own session branch, its own REPL lease and
      its own Confirm records; a Confirm, a fault or a worker kill in one does not show in the other, and the pool
      serves both from one header without their environments mixing. The log records the lease each needed and what
      the second session cost in memory
    traces_to: [R-10, R-14, MG1, MG4]
    verified_by: >-
      `run.sh two-sessions` exits 0: two MCP client connections run the smoke claim and the real-number claim
      interleaved; a Confirm in A is absent from B's reads; a planted kill of A's worker leaves B's next call
      answering; the two branches differ and neither holds the other's commits; memory for one and for two sessions is
      in `results/two-sessions.json`
    validated_by: >-
      S0/WP4b's author can state the session lease from what happened, including what a second session on the same
      header costs
  - id: S0/WP7-R9
    text: >-
      The benchmark runs an optimization claim that needs Mathlib real analysis (for example that a convex quadratic over
      ℝ attains its minimum at a stated point, using `Real` order and derivative or `sq_nonneg` lemmas) through the
      skeleton, cold (a fresh container, page cache dropped by restarting the container's VM memory or a fresh volume
      mount, stated in the log) and warm, with the REPL pool and Lean Beam both up in the one container, limited to
      8 GB with no swap. It reports wall time per step (import, elaboration, reflection, the Beam query), and
      peak resident and proportional memory summed over every Lean process, and says plainly whether the worked example
      fits R-14's 8 GB without swapping
    traces_to: [R-14, R-37, MG1, MG2]
    verified_by: >-
      `run.sh bench` exits 0 and writes `results/bench.json` (cold and warm each: per-step seconds, peak RSS, peak PSS,
      swap used, the container's memory limit) and exits non-zero if the limit was not 8 GB or swap was allowed; rerun, warm
      figures are within 25% of the log's and cold within 50% *(default)*; the log states the host's cores and memory
    validated_by: >-
      the findings answer, in one line each, whether the thin optimization claim fits 8 GB, what dominates the time, and
      what S0/WP4b's pool keys and cache choice must therefore do; a reviewer can compare the figures with the
      same claim's spike 2 and spike 4 numbers
  - id: S0/WP7-R10
    text: >-
      Each decision that exists when this package ends is checked against the skeleton and recorded as a row in
      `docs/design/skeleton-checks.yaml`: S0/WP4a's logical decisions LD1, LD2 and LD3, its module manifest and its
      external-interface list as far as the skeleton touches them, and each of S0/WP4b's decisions that has landed. Each row names the
      decision, what the skeleton did, the verdict (`holds`, `contradicted` with the evidence, or `not exercised`
      with why), and the version the contract it feeds should start at (0.x). A `contradicted` row names the decision
      to reopen. The file's form is the one S0/WPn+1a and WPn+1b add their contract rows to
    traces_to: [R-26, R-1, R-4, MG2, MG3]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run spikes/walking-skeleton/checks/check_checks.py` exits 0: every LD and
      every landed WP4b decision has a row, every row has the four fields and a verdict from the list, every
      `contradicted` row cites a log entry that exists, every version starts `0.`; a planted file with a missing LD, a
      verdict outside the list and a `1.0` version each fail with a named message
    validated_by: >-
      S0/WPn+1a's author takes the row for LD1 and LD2 and writes the contract's negative tests from it; a reviewer
      picks any `holds` row and reproduces it with one `run.sh` command
  - id: S0/WP7-R11
    text: >-
      The spike is throwaway and stays inside its place: all code, manifests and pins are under `spikes/walking-skeleton/`
      (its own `Cargo.lock`, its own `pyproject.toml` and `uv.lock`, its own Lean manifest), none is imported from or into
      `src/`, crates or the root workspace, and no other file changes but the two documents under `docs/design/`. The
      log records the size of each piece of custom glue in lines, as input to the custom-code ledger (R-21), and
      what would break on a Lean or Mathlib bump. No secret, private path or personal name is committed; the documents
      name no model vendor
    traces_to: [R-22, R-21, R-16, MG7]
    verified_by: >-
      `run.sh checks hygiene` exits 0: `git diff --name-only origin/dev...HEAD` lies inside the blast zone; no file
      under `spikes/walking-skeleton/` is referenced from outside it; a search of the package's files for the vendor-name
      list and for absolute home paths finds none; every Python command in the log begins
      `UV_PYTHON_PREFERENCE=only-managed uv run`; `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check`
      exits 0
    validated_by: >-
      the ledger's maintainers can read the glue sizes and bump risks and open an entry for each piece that later
      becomes kept code; nothing here is mistaken for the kept service
  - id: S0/WP7-R12
    text: >-
      `spikes/walking-skeleton/LOG.md` is the T1 record: the question, the calls it informs (S0/WP4b's decisions, the
      contracts of S0/WPn+1a and WPn+1b, LD2's residual check), the time box, and for each experiment what was run,
      the exact command and what was seen, including failures and dead ends. `docs/design/skeleton-findings.md` states
      for each call what the skeleton shows and how sure it is, with the numbers and a pointer to the log entry
    traces_to: [R-26, R-22, MG2]
    verified_by: >-
      the log's commands rerun (`run.sh all`, at most one hour warm *(default)*) and give what the log records within
      the tolerances of S0/WP7-R3 and R9; every finding in `skeleton-findings.md` cites an existing log entry
      (`run.sh checks findings-cite` exits 0)
    validated_by: >-
      the log answers each question the calls asked: S0/WP4b's author, S0/WPn+1a's author and the ACE each find
      what they needed without running anything
blast_zone:
  - spikes/walking-skeleton/**
  - docs/design/skeleton-findings.md
  - docs/design/skeleton-checks.yaml
factoring:
  boundaries: [B1, B3, B4, B5, B7, B8, B11, B12]
  capabilities_touched:
    - {capability: the MCP tool surface and message routing (prototype only, never kept), owner: S1}
    - {capability: the REPL pool and Lean Beam driving (prototype only, never kept), owner: S2}
    - {capability: reflection (prototype only, never kept), owner: S5}
    - {capability: the Python worker (prototype only, never kept), owner: S6}
    - {capability: session branches, the session commit and fetch, Confirm records (prototype only, never kept), owner: S7}
    - {capability: the domain module contract and its loader (prototype only, never kept), owner: S9}
    - {capability: the running skeleton and the integration suite (this package hands it the findings), owner: S10}
    - {capability: the capability map and the logical decisions it checks (read, never edited), owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "none needed for acceptance; the throwaway spike adds no dependency to the root workspace (its manifests are its own under spikes/walking-skeleton/)"
    - "CI (`.github/workflows/`, S0/WP15's): no job for the spike, which is run by hand and by the running-skeleton cadence only from phase 2; the checks under `spikes/walking-skeleton/checks/` are run by the PM at delivery"
    - "S0/WP4b and S0/WP4a: a finding that contradicts one of their decisions is handed to their PM, who reopens the decision (plan.yaml, S0/WP4b); this package edits neither"
team:
  - {role: rust-developer, units: 2, points: 5}
  - {role: lean-engineer, units: 4, points: 9}
  - {role: python-developer, units: 1, points: 3}
  - {role: researcher, units: 1, points: 2}
  - {role: reviewer}
  - {role: architecture-reviewer}
  - {role: trust-reviewer}
depends_on: [S0/WP4a]
---

# S0/WP7: the walking skeleton and its performance benchmark (spike)

## Purpose

The contracts S0 drafts in phase 1 (S0/WPn+1a and WPn+1b) and the decisions that need measurement (S0/WP4b) would
otherwise be written on paper, and paper is where wrong boundaries hide. D-13 asks for the cheapest honest test of
them: the smoke claim `n - 1 + 1 = n` end to end through minimal real components over MCP, widened by one slice
(OD-26, OD-27), so that a contract is checked against something that ran before the chief engineer's design review at M1.
It is a T1 spike: throwaway (R-22), its log the deliverable, its code never promoted.

It informs three calls. **S0/WP4b** decides the reflection representation, the Rust-Python transport, the REPL pool
keys, the shared Mathlib cache and the session lease; those are provisional until this package reports, and a finding
that contradicts one reopens it at no change-control cost before M1 (`ops/work-packages/S0/plan.yaml`). **S0/WPn+1a and
WPn+1b** write the contracts and fakes and check each against the skeleton. **LD2** (S0/WP4a) leaves residual checks over plain
MCP that only a running Confirm can exercise. The benchmark adds the one thing no document can: whether the worked
example, with Mathlib real analysis, fits the 8 GB bound of R-14 with the REPL and Beam both up.

From phase 2 the skeleton continues as S10's running skeleton (`org/PROTOCOL.md` §8): the spike's throwaway parts are
replaced by real components behind their contracts as each subsystem's first cut lands. This package hands S10 the test's
shape and the findings, not the code.

It serves D-13 and goals MG1 (one deployable structure), MG2 (the loop end to end), and with them MG3 (Confirm, status
and the boundaries exercised), MG4 (the session commit and fetch), MG6 (the module hook) and MG7 (glue sizes for the ledger).

**Question and calls** *(the T1 content)*. *Question:* do the logical and measured decisions hold up when the smoke claim and
one real-number claim are run through real components, and what do the REPL pool, the transport and Mathlib real analysis
cost in time and memory? *Calls informed:* S0/WP4b's five decisions; S0/WPn+1a and WPn+1b's contract drafts; LD2's residual
check; whether R-14's 8 GB bound holds for the worked example. *Time box:* `spike_hours` is 4 (`ops/limits.yaml`) for one spike; this
package is three spikes, each in its own box of 4 agent hours (the half-skeleton U1 to U3; the widened slice U4 to U6; the
benchmark and the checks U7 and U8). Over the box stops nothing (`spend`), but a box passed by half is said in the log and raised
at the next stand-up.

## Why this scope is larger than the plan's 13, and the split proposed

The plan's entry gives est 13 and lists, besides the skeleton and the benchmark, a rendering check of each client in the
matrix and a memory measurement of Loogle. By the units below the skeleton, its widening, the benchmark and the contract
checks are **19 points**, which the scale (1, 2, 3, 5, 8, 13, 21) records as 21; the two further items are **5 points**
(U9 and U10 below), so one package would be 24 points by units, over the cap of 21 (`ops/limits.yaml` scope_caps). The gap from
13 is the widened slice: five moving parts (a reflection over Mathlib reals, a module hook, session git, a Confirm, two
sessions) each need their own test, and the benchmark needs the pool and Beam running together, which spike 4 measured only
separately and without Mathlib real analysis.

This scope therefore carries what gates other packages, the skeleton, the benchmark and the checks (19 points; est 21 on the
scale), and proposes S0/WP7b (T1, est 5: U9 and U10, held back below) for the client matrix's rendering check and Loogle's memory
(open decision 1). The split keeps acceptance of this package off the two items that need accounts and machines the spike
cannot assume (each client of the matrix, R-36), and lets the critical contract packages start from the skeleton.

## Which parts can run before the weekly reset (2027-01-04T01:00Z), and which wait

Phase 1 begins with S0's two PMs only until the reset and at most two packages in flight per subsystem (`ops/limits.yaml`
`work_packages_in_flight_per_subsystem`). This is S0's own work, so no subsystem PM is needed for any unit; the constraint is agent
capacity, the in-flight limit and this package's dependence on S0/WP4a.

- **Can start at approval of this scope (open decision 2):** U1, the pinned image and the Mathlib cache. It reads nothing from S0/WP4a
  and is the longest wait (first fetch of the cache). If the ACE says the whole package waits for S0/WP4a, U1 waits too.
- **Starts when S0/WP4a lands (accepted), as the plan says:** the half-skeleton (U2 to U3, the transport and the REPL pool and the
  smoke claim), because it uses LD1's typed output and LD2's Confirm inputs and the manifest schema.
- **Follows the half-skeleton:** the widened slice (U4 to U6) and then the benchmark and the checks (U7, U8). Each needs the pool and the transport
  working.
- **Can finish before the reset** if S0/WP4a is accepted early in the window: the units total about 9.5 agent hours by the guess of
  0.5 hours per point (`hours_per_point_guess`) on a critical path of U1 (parallel) then U2 and U3, then U4 to U6 in parallel
  (within `agents_per_subsystem` of 4), then U7 and U8, each with a fresh review; about 12 hours end to end. *Not checked:* whether the
  window's remaining token budget covers this beside S0/WP4a, S0/WP3 and S0/WP5, and whether the host can run the benchmark
  (U7) alone: the Lean-heavy process cap is 4 and the benchmark wants the container's 8 GB to itself, so U7 runs with no other Lean-heavy
  unit in flight.
- **Waits after the reset:** the client matrix's rendering check and Loogle's memory (S0/WP7b), which need the tool surface that this
  package fixes; the contract checks of S0/WPn+1a and WPn+1b's own contracts (they depend on this package and come after S0/WP4b);
  and the running skeleton (phase 2).

## Units (indicative; the PM plans them, each at most 8 points and sized for `unit_target_hours`)

Test first where the unit writes a test (the `run.sh` steps are the tests): each unit writes its step's check, shown failing
against the missing component, then the component. Blast zones are disjoint inside `spikes/walking-skeleton/`.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U1 | lean-engineer | 2 | `spikes/walking-skeleton/image/**`, `spikes/walking-skeleton/lean/lakefile.toml`, `spikes/walking-skeleton/lean/lean-toolchain`, `spikes/walking-skeleton/run.sh` (env-check) | R1: the image pinned by digest, the Lean and Mathlib pins, the cache in a named volume, `run.sh env-check`, the first LOG entries | none (or S0/WP4a, open decision 2) |
| U2 | rust-developer | 3 | `spikes/walking-skeleton/server/**` | R2, R3: the MCP server, the supervised transport to the worker, streaming and cancellation; `run.sh smoke` up to the worker | U1, S0/WP4a |
| U3 | lean-engineer | 2 | `spikes/walking-skeleton/pool/**`, `spikes/walking-skeleton/lean/Smoke.lean` | R2, R3: the keyed REPL pool, timeout kill and respawn, recycling, the smoke claim's Lean side, `run.sh pool`, `run.sh smoke-faults` | U1, S0/WP4a |
| U4 | python-developer | 3 | `spikes/walking-skeleton/worker/**` (with its own `pyproject.toml` and `uv.lock`) | R4, R5, R7: the worker, the throwaway reflection, the stub module hook, the Confirm tool and its four refusals | U2, U3 |
| U5 | rust-developer | 2 | `spikes/walking-skeleton/server/sessions/**` | R6, R8: the session clone and branch, the commit, the fetch through `git`, the session lease and two sessions at once | U2, U3 |
| U6 | lean-engineer | 2 | `spikes/walking-skeleton/lean/Real*.lean`, `spikes/walking-skeleton/lean/Module*.lean` | R4, R5: the real-number claim and its Lean, the stub module's Lean definitions | U3 |
| U7 | lean-engineer | 3 | `spikes/walking-skeleton/bench/**` | R9: the optimization claim, Lean Beam up with the pool, cold and warm runs in an 8 GB container, `run.sh bench` | U4, U5, U6 |
| U8 | researcher | 2 | `spikes/walking-skeleton/LOG.md`, `spikes/walking-skeleton/checks/**`, `docs/design/skeleton-findings.md`, `docs/design/skeleton-checks.yaml` | R10, R11, R12: the log, the findings, the contract-check rows and the checker, the hygiene and citation checks | U2 to U7 (the log is kept from U1) |

Points: 2 + 3 + 2 + 3 + 2 + 2 + 3 + 2 = **19**. The front matter groups them by role: rust-developer 5 (U2, U5), lean-engineer 9 (U1, U3, U6, U7), python-developer 3 (U4), researcher 2 (U8).

The PM may reshape these at planning. U7 is the riskiest (a container held to 8 GB with Beam and the pool, and a cold start
that is hard to reproduce); if it runs above 3 at planning it is raised and the total moves to 20, still under the cap.

## Team (T1 template, with additions)

- **researcher**, 1 unit, 2 points (U8): the template's role; keeps the log, writes the findings and the contract-check rows, runs the checks. The
  researcher's stance is the evidence, not the code.
- **reviewer**, every unit; the template's second role. No specialist reviewer for T1 (`org/work-package-types.yaml`).
- **One developer from the template, three here.** The template takes one of rust-developer, lean-engineer, python-developer. The skeleton is
  three runtimes (Rust, Lean, Python), so all three are needed; *addition, with its reason:* the spike has nothing to say about
  the boundaries between them unless each side is written by someone who knows its runtime. **lean-engineer** (U1, U3, U6, U7), the
  most work: the pinned image, the pool's Lean side, the real claim, the benchmark. **rust-developer** (U2, U5): the server, the
  transport, the sessions. **python-developer** (U4): the worker, reflection, the module hook and the Confirm.
- **architecture-reviewer**, additionally: the contract-check rows and the findings are about contracts (`org/PROTOCOL.md` §4 brings this reviewer to every
  subsystem scope and contract item); attends approval and reads U8.
- **trust-reviewer**, additionally: B1, B3 to B5, B8, B11 and B12 are exercised (status passes through, the Confirm's guarantees, the manifest's
  refusals, the commit that is not a Confirm); reads U4 and U5 and the transcript of R7, and takes part in acceptance.

## Definition of good

A systems architect starting S0/WP4b, or the author of the Confirm or status contract, finds in the log and the findings what the
transport, the pool, the session and the Confirm did under fault, every decision of S0/WP4a and S0/WP4b that has landed marked
*holds* or *contradicted* with the run that shows it, and the answer to whether the worked example fits in 8 GB, with the
numbers and the commands. A second opinion, reading the transcript as an adversary, finds no place where Rust or Python decided a
status, where a commit confirmed, or where a guarantee rested on what a client showed. Anyone can rerun any row in one command.
The spike is obviously throwaway: the log is the deliverable and the code says so at the top of every file.

## Definition of good enough

S0/WP7-R1 to R12 met on the repository; all eight units reviewed and merged; `run.sh all` exits 0 on linux/arm64 and the figures of
R3 and R9 reproduce within the stated tolerance; `uv run org/tools/records.py check` exits 0; the architecture reviewer's and the
trust reviewer's readings are recorded in the delivery record; every `contradicted` row is handed to the PM of the decision's work
package; no Mathlib was built and no host Python was used (shown by the log). The client matrix and Loogle are not part of it if the ACE
accepts the split.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Held-back units (for S0/WP7b if the ACE splits, or to add here if not; open decision 1)

| Unit | Role | Pts | Blast zone | Delivers |
|---|---|---|---|---|
| U9 | researcher | 3 | `spikes/client-matrix/**`, `docs/design/client-matrix-findings.md` | R-36: for each client in the matrix (Claude, ChatGPT, Codex and at least one third-party model in an open harness), registered against the skeleton's tool surface: the number of tools and the length of their descriptions it accepts, whether it renders structured content (tables, ids, the reflection) or flattens it to text, whether it shows or hides a tool's `structuredContent`, and whether a tool reply is altered before a user reads it, each with a transcript; what LD2's residual check must therefore say. Clients that reach only remote servers are tried through a test-only bridge only with his yes (R-36) |
| U10 | lean-engineer | 2 | `spikes/loogle-memory/**`, `docs/design/loogle-memory-findings.md` | Loogle built and indexed on the pinned toolchain and Mathlib in a container limited to 8 GB and then 16 GB: peak resident memory of the index build and of a query session, the time, and what `docs/tools-inventory.md` §13 reports (about 13 GiB for a local index); options if it does not fit (a prebuilt index shipped with the image, a narrower import set, the remote service's rate limit) with figures, for the trade studies (S0/WP11..n) |

Total 5 points; S0/WP7b would be est 5. The clients that need an account, a subscription or the chief engineer's yes are human tasks
(`org/PROTOCOL.md` §17), never blocking: the fallback is that client's published documentation and the open-harness result, with
its row marked provisional.

## Risks and how this scope meets them

- **The skeleton drifts into the product.** Everything is in `spikes/walking-skeleton/`, every file begins "throwaway", R11's hygiene check fails on an
  import from outside, and R-22's check (no service code outside `spikes/` before M1's merge) is the backstop.
- **Mathlib is built by accident** (a `lake build` without the cache). R1's check greps for it and the log records the cache fetch as no compilation;
  the image never compiles Mathlib; a unit that would is stopped and reported (`org/PROTOCOL.md` §11).
- **The benchmark is not realistic** (it measures a warm file cache, or a tiny claim). R9 states cold and warm, the method for dropping the cache, the claim's
  Mathlib imports, and compares with spike 2 and spike 4; the optimization claim is thin on purpose (one claim, not a module) and said to be.
- **The skeleton checks only the decisions that are easy** (status passes through) and avoids the hard ones (the transport under cancellation, two sessions). R3, R7 and R8 each
  name a fault to plant, and the findings list each as `not exercised` if it was not run.
- **Dependence direction.** S0/WPn+1a and WPn+1b consume this package's skeleton, so this package never consumes their contracts (`org/SCOPES.md` §2 rule 3); it checks the
  decisions of S0/WP4a and S0/WP4b, which are its inputs, and S0/WP4b may be in flight at the same time (this package builds a
  throwaway of each of its decisions and does not wait for it).
- **The two in-flight packages.** S0/WP7 and S0/WP4a or S0/WP4b would each hold a slot; a third S0 package waits. The split in open decision 1 adds a third when it starts, after S0/WP4a is accepted.
- **Host memory for the benchmark.** Running it beside other Lean-heavy units distorts peak memory; U7 runs alone, and the container's limit, not the host's, is what is reported.
- **Throwaway finding treated as decided.** A finding is evidence for S0/WP4b's decision, not a decision; the rows say `holds` or `contradicted`, and the decision's owner acts.

## Agent's defaults

- **Where Mathlib comes from.** Its prebuilt cache, fetched by `lake exe cache get` inside the pinned container into a named Docker volume (`glassbox-skeleton-mathlib`), the way spike 2 fetched it; never built from source, on the host or in the image layers. The revision is the one `lean-toolchain` names (v4.37.0 at the time of writing).
- **The image.** A Debian base pinned by its `@sha256:` digest for linux/arm64 (the digest is read and written by U1, not guessed here), elan with the toolchain, the Rust toolchain at a pinned version, uv. This is the spike's image, named `glassbox-skeleton`; S0/WP10 defines the shipped image.
- **Rust.** A small server in one crate using the official MCP SDK for Rust if it passes the T2 test for a runtime dependency as a spike (a spike may use it; the trade study decides the product's); standard MCP only, stdio transport first. The SDK is named in the log; the decision is not made here.
- **The transport.** Newline-delimited JSON over a pipe to a supervised Python worker, with a request id, a streamed chunk frame and a cancel frame, as the simplest thing that can show streaming and cancellation; what it shows goes to S0/WP4b, whose decision is not this.
- **The smoke claim.** `theorem smoke (n : Nat) : n - 1 + 1 = n` (false at 0) with the counterexample from Plausible or `decide`, and `theorem smoke' (n : Nat) (h : 0 < n) : n - 1 + 1 = n`. *(default; the mission calls the claim false at n = 0, which reflection must show.)*
- **Lean Beam.** As shipped in the pinned toolchain (spike 4); started with `lean-beam serve`, queried for goals on the optimization claim; wrapped, not patched.
- **The real-number claim and the optimization claim.** Chosen by U6 and U7 and named in the log; any pair that meets R4 and R9. The optimization claim is one thin claim (a convex quadratic's minimum), not S9's optimization module.
- **Memory.** Measured with the container's cgroup limit and, per process, RSS and PSS (`/proc/<pid>/smaps_rollup`), because shared `.olean` pages make RSS overcount (spike 4's finding); both are reported.
- **Tolerances.** Warm figures 25%, cold 50% on rerun; a rerun outside them is a finding, not a failure of the package.
- **Files.** `run.sh <step>` is the one entry point; each step prints its result as JSON to `results/` and exits by status; the Python checks run through `UV_PYTHON_PREFERENCE=only-managed uv run`.
- **Words.** Core words as the glossary gives them (reflection, Confirm, status, label, validation status, responsible agent, session branch); Lean's, git's and MCP's words qualified where they appear in a user-facing sense; the documents name clients only as "the client matrix".

## Est

19 points by the units in the table above, which the plan's scale (1, 2, 3, 5, 8, 13, 21) records as 21, the cap; `plan.yaml` carries `est: 21` for this entry, changed from 13. The plan's 13 was
the skeleton and the benchmark without the test of each part of the widened slice and without the unit reviews; with the client matrix
and Loogle (5 more) it would be 24, over the cap. If the ACE splits, S0/WP7b is est 5.

## Open decisions

1. **Split the client matrix and Loogle out as S0/WP7b?** *Problem:* the plan puts them in S0/WP7, which makes the package 24 points by units, over the cap, and
   ties the critical contract packages' start to work that needs each client's account. *Options:* (a) split, as drafted: S0/WP7 is 19 points and est 21; S0/WP7b
   (T1, est 5, depends on S0/WP7 for the tool surface) holds U9 and U10; S0/WPn+1b's contracts for Loogle and the client matrix
   depend on it (the ACE or the PM adds the entry and that dependency). (b) keep one package and lift the cap for it, with every gated package
   waiting for both. *Recommendation:* (a). *If (a):* this draft changes only S0/WP7's entry in plan.yaml (est and a sentence); the new entry and S0/WPn+1b's `depends_on` are for the ACE or
   the PM. If (b), the held-back units move into this scope.
2. **May U1 (the image and the Mathlib cache) start at approval, before S0/WP4a lands?** *Problem:* the plan says the half-skeleton starts when S0/WP4a
   lands; U1 needs nothing from it and the cache's first fetch is the longest wait. *Options:* (a) yes, U1 starts at approval and the rest waits for S0/WP4a;
   (b) the whole package waits. *Recommendation:* (a); it only sets up the environment and is throwaway.
3. **Where the contract checks are made.** *Problem:* the plan says each contract is checked against the skeleton before M1, but S0/WPn+1a and
   WPn+1b depend on this package, so this package cannot check contracts that do not exist yet. *Options:* (a) this package checks the decisions
   that exist (S0/WP4a's logical decisions and S0/WP4b's) and leaves the skeleton runnable with `skeleton-checks.yaml` as the form; S0/WPn+1a and WPn+1b add each contract's row when they write it, and are
   not accepted without it; (b) this package also waits for the contracts, which is a dependency cycle and is refused
   (`org/SCOPES.md` §2 rule 3). *Recommendation:* (a); the PM makes the row a fixed check of those packages.

*Not verified by the drafter:* that the capability names above match `docs/design/capability-map.yaml` (it does not exist until S0/WP4a lands; the
names follow `org/missions/1/mission.yaml`); the Debian digest, the Rust and MCP SDK versions and the cache's availability for the pinned Mathlib on
linux/arm64 (spike 2 found it worked at v4.37.0); that the host can hold an 8 GB container with Beam and the pool; that the window's token budget covers the package; and
whether each client in the matrix can be reached at all (R-36), which is S0/WP7b's.
