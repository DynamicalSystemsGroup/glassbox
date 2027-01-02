---
id: S0/WP7c
title: "the rest of the walking skeleton: the Confirm, the module hook, sessions and the benchmark (spike)"
type: T1
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work; a T1 spike that exercises the trust path and feeds contracts), with the architecture reviewer (the contract-check rows) and the trust reviewer (B1 to B8, B11 to B13) attending; in the register (re-approved with both reviewers after the audit). Not approved by the drafter
acceptance: the ACE, in ops/records/S0/WP7c.yaml and the register, with the architecture reviewer and the trust reviewer
goals:
  - id: S0/WP7c-G1
    text: >-
      the Confirm runs in the throwaway skeleton where D-13 wants it: recorded by the Rust server and never by the worker or a
      module (B5, B11), refused in six named ways (the spike's own choice of six, not S7's list), and every tool reply and the re-check output show the meaning as
      unconfirmed until one is recorded; the hostile client that alters the reflection before showing it is shown to be
      accepted, so LD2's residual check is stated from a run and not from an argument
  - id: S0/WP7c-G2
    text: >-
      a stub domain module is checked at load and at call (B8): what it may add is visible and labelled, what it must not add
      (an `axiom`, a skipped Confirm, a status it wrote) is refused or surfaces as a floor item, and the core is byte-identical
      without it
  - id: S0/WP7c-G3
    text: >-
      persistence and concurrency are exercised through plain `git`: the server commits only on its session branch and leaves
      upstream byte-identical, a client fetches and re-checks the tree with Lean and Lake alone, a hand-edited record is caught
      or its undetectability is recorded, and two sessions on one server never cross
  - id: S0/WP7c-G4
    text: >-
      the realistic worked example is measured: an optimization claim with Mathlib real analysis, cold and warm, with Lean Beam
      and the REPL pool up together in one container limited to 8 GB with no swap, and the result says plainly whether it fits
      R-14's bound and what dominates the time; the run is gated so it cannot hang, leak a child or exceed the org's load limits
  - id: S0/WP7c-G5
    text: >-
      what these runs show is recorded as findings in a rows file of its own, each row `holds` (only for a planted case, with a
      reproduced run cited), `contradicted` (which reopens the decision at no change-control cost before M1) or `not exercised`
      (with why); the rows are findings that inform the design and are never evidence that a trust property holds in the
      product, and no acceptance rests on them
non_goals:
  - "any kept service code (R-22): nothing here moves to `src/` or a crate; S10's running skeleton (phase 2) reuses the findings and the tests' shape, not this code"
  - "the half-skeleton, the status trust path, the reflection slice, the image, the pool, the rows schema and checker, and the log assembly and hygiene steps: S0/WP7's (accepted with exceptions), read here by path and never edited; of S0/WP7's files only `LOG.md` is appended, in this package's own section"
  - "the client matrix (its keys C1 to C4 and its human tasks), its rendering check and Loogle's memory: S0/WP7b's; this package names no client, and LD2's view-integrity half therefore stays `not exercised` here"
  - "the decisions themselves (the session lease, the shared Mathlib cache, the pool keys, the reflection representation): S0/WP4b's; this package builds a throwaway version of each and reports what it saw"
  - "the interface contracts and their fakes (S0/WPn+1a, S0/WPn+1b) and their acceptance: a contract is accepted on its own contract tests, fakes and adapter tests, never on a skeleton row (R5)"
  - "building or patching any Lean tool: the REPL, Lean Beam, Lean's own audit and Plausible are wrapped as shipped (B7); the re-check is Lean and Lake only (B13, R-18)"
  - "parity with lean-lsp-mcp (R-37): the Beam query serves only the wrapper question, and R-37 is not claimed"
  - "building Mathlib, on the host or anywhere (R-14); any new binary fetch, which is the chief engineer's to approve through the ACE first, and any package fetch not listed under Fetches"
  - "authentication, hosting, a user-facing interface, the sandbox (R-20), the shipped image (S0/WP10)"
  - "any requirement data, trade study or decision record: a finding that calls for one is handed to its owner"
deliverables:
  - {id: S0/WP7c-D1, path: spikes/walking-skeleton/confirm/, serves: [S0/WP7c-G1]}
  - {id: S0/WP7c-D2, path: spikes/walking-skeleton/sessions/, serves: [S0/WP7c-G1, S0/WP7c-G3]}
  - {id: S0/WP7c-D3, path: spikes/walking-skeleton/module-hook/, serves: [S0/WP7c-G2]}
  - {id: S0/WP7c-D4, path: spikes/walking-skeleton/lean-module/, serves: [S0/WP7c-G2]}
  - {id: S0/WP7c-D5, path: spikes/walking-skeleton/bench/, serves: [S0/WP7c-G3, S0/WP7c-G4]}
  - {id: S0/WP7c-D6, path: docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml, serves: [S0/WP7c-G5]}
  - {id: S0/WP7c-D7, path: docs/design/skeleton-findings-c.md, serves: [S0/WP7c-G1, S0/WP7c-G2, S0/WP7c-G3, S0/WP7c-G4, S0/WP7c-G5]}
  - {id: S0/WP7c-D8, path: spikes/walking-skeleton/record-c/, serves: [S0/WP7c-G5]}
requirements:
  - id: S0/WP7c-R1
    text: >-
      (Confirm; unit U11.) A Confirm carries the reflection's id, the hash of the artefact, the level and the responsible
      agent, is recorded by the Rust server and not by the worker or any module, and only when it cites a reflection the
      server issued for that hash; the reflection as issued is stored beside it. Six refusals, each a named error with nothing
      recorded: an unknown id, a hash mismatch, an agent not designated, a call that is a commit, a reflection id issued to
      another session, a second Confirm for the same id. The six are the spike's own choice; they define nothing of S7's, and the
      findings hand S0/WPn+1a the difference between them and S7's list of refusals (`docs/design/capability-map.yaml`). Every
      tool reply and the re-check output show *unconfirmed* until a Confirm is recorded; the check walks every surface and a
      planted surface that omits it makes the walk fail. Agents are designated by a start-up parameter, *the spike's stand-in,
      not a proposal*; the refusal shows only membership in that set, and who set it and who called
      `confirm` are `not exercised`. A planted hostile client that alters the reflection text before showing it and then calls
      `confirm` with the true id and hash is accepted by the server, and the result file says nothing at run time detects it
      (LD2's residual check, S0/WP7b's rendering check); the stored copy shows only that the server stored what it issued, and
      the findings say so. The recorder takes the hash as an opaque string from the reflection the server issued and computes
      none, and no Confirm path exists in the worker's source (a planted worker source that records one makes the check fail)
    traces_to: [R-4, R-11, R-42, MG3, MG5]
    verified_by: >-
      `run.sh confirm` exits 0 with one accepted Confirm, six named refusals (nothing recorded after each: the record is
      byte-identical before and after) and the walk green; each planted case (a surface that omits *unconfirmed*, the hostile
      client, a worker source with a Confirm path) exits as stated and `results/confirm.json` records it
    validated_by: >-
      the trust reviewer, reading the transcript against B3, B4 and B5, answers three yes or no questions in the review (does
      any guarantee depend on client behaviour; is any agent inferred; can a commit or a module confirm); the answers are a
      reading of the findings and accept nothing; the findings state what could not be guaranteed over plain MCP and the
      residual check left
  - id: S0/WP7c-R2
    text: >-
      (Module hook; units U13 and U14.) B8 is checked at load and at call. The stub module's manifest validates under
      S0/WP4a's schema (`docs/design/module-manifest.schema.yaml`); its reflection entry appears labelled with the module's
      name and version and is absent without the module; the core's outputs for the smoke claim are byte-identical with and
      without it. Refused at load: a manifest with an `axiom` or a `skip_confirm` hook, and a valid manifest whose Lean
      contains an `axiom`; a module whose Lean has a `sorry` reaches the label as a floor item. The refusal of an `axiom` in
      module Lean comes from Lean's own audit (`#print axioms` plus the emitter's floor check) run on the module Lean; a
      hook-side text scan may reject earlier and never accepts. Planted module Lean, each refused or surfaced by Lean's
      audit and never by a text scan alone: an `axiom` claim or an `axiom` used in a proof; a global `macro_rules` that
      rewrites a statement; an `abbrev` alias that carries a claim; an `initialize` block; a file that redefines `Nat` or
      `Eq` (the prelude bypass: it must not bind). The binding rule: what binds is the harness's own modules only (Init and
      the pinned Mathlib), never a claim's or a module's, and a module is never a harness module (B8). Module Lean reaches
      Lean from the user's or the repository's files and never from Python (B6; the hook passes paths, not text). Refused at
      call: a hook that tries to write a status, a validation status or a Confirm. A module that fails to load leaves the core
      as it was. The hook runs in a different process from the Confirm recorder (shown by two recorded pids). The module row
      reads `holds` only for what was planted and `not exercised` for the rest. The stub module's Lean (its definitions and
      the planted module Lean) is checked by Lean like any other Lean (B8, B1): no component of the hook decides what the
      Lean says
    traces_to: [R-24, R-4, MG6, MG3]
    verified_by: >-
      `run.sh module` exits 0 when every listed case gives its result, including the two refusals at load (manifest `axiom`
      or `skip_confirm`; valid manifest with Lean `axiom`), the `sorry` floor item, each planted module Lean above with its
      result from Lean's audit, the refusal at call for each of the three writes, the module that fails to load leaving the
      core byte-identical, and the core's byte-identical output with and without the module; a planted hook that is not
      refused (a stand-in loader that accepts everything, and a text scan that accepts a module Lean with an `axiom` that
      Lean's audit finds) makes the step exit non-zero
    validated_by: >-
      the findings say, by lifecycle step, whether the manifest's hook kinds and lifecycle fit what a module had to do, so
      S0/WP4a's author can see which row to change
  - id: S0/WP7c-R3
    text: >-
      (Session commit and fetch; unit U12.) The server, in its own clone, writes only on `glassbox/<session>`, records the
      starting commit and leaves upstream's refs byte-identical; a client clone fetches the branch with `git` (wrapped) and a
      Lean-and-Lake-only re-check of the fetched tree (no Python on the path) gives Lean's status and shows the B13 floor
      items (`sorry`, `native_decide`, `partial def`, `implemented_by`, a user `axiom`); a commit leaves the Confirm records
      unchanged. The reflection is re-derived by the Rust server from the fetched tree, after and outside the Python-free
      re-check, which never derives it; Lean's status (from the re-check) and the validation status (from the re-derived
      reflection and the Confirm) are reported apart and never merged. Planted: a fetched tree whose recorded status was
      changed by hand shows a mismatch and the label takes Lean's; a hand-written Confirm whose reflection hash does not match
      the re-derived reflection leaves the validation status unconfirmed; a hand-written Confirm consistent with the
      reflection is accepted and the finding records that the skeleton cannot detect it (provenance is `not exercised`); a
      fetched tree that carries one floor item (`native_decide`) shows it in the re-check; a symlink, a fifo or another
      special file in the container's output (the fetched tree and the session clone) is refused and never followed. A record
      file the reader cannot parse reads `no_result`, never a status (LD3). Git is `git` itself, wrapped and never
      reimplemented
    traces_to: [R-10, R-11, R-13, R-18, MG4]
    verified_by: >-
      `run.sh session-git` and `run.sh tamper` exit 0 when every case gives its stated result; the re-check runs with no Python
      on the path (shown by `PATH` in the log and a planted re-check that calls Python making the step exit non-zero); a
      planted symlink, fifo and special file each make the step refuse by name; a planted floor item is shown in the re-check; a
      write to any ref other than `glassbox/<session>`, or a change to an upstream ref, makes `session-git` exit non-zero
      (planted server that pushes to the upstream's default branch)
    validated_by: >-
      the findings say whether the session branch, the starting-commit record and the fetch are enough for S7's contract and
      what the skeleton had to store that the logical decision on `links/` and `record/` did not list
  - id: S0/WP7c-R4
    text: >-
      (Two sessions; unit U12.) Two sessions on one server, each with its branch, REPL lease and Confirm records, do not
      cross: a Confirm, reflection id or branch of one is refused in the other; a planted case has session A declare `axiom a :
      False` and a lemma and session B refer to both, which must give an unknown-identifier error and a status that is not
      *proved*, although both use one import header; a kill of A's worker leaves B answering; two MCP client connections run
      interleaved; each session's lease and what the second cost in memory are logged. Every Lean process the step starts is
      counted against R6's gate
    traces_to: [R-10, R-14, MG1, MG4]
    verified_by: >-
      `run.sh two-sessions` exits 0 and writes `results/two-sessions.json` (the refusals, the unknown-identifier error and the
      status of B's reference, the survivor after A's worker is killed, the interleaving, the lease and the memory of the
      second session); a planted server that shares one environment between the sessions makes the step exit non-zero
    validated_by: >-
      S0/WP4b's author can state the session lease from what happened, including the cost of a second session on one header
  - id: S0/WP7c-R5
    text: >-
      (Benchmark; unit U15.) An optimization claim that needs Mathlib real analysis (for example that a convex quadratic over
      ℝ attains its minimum at a stated point) runs cold (a fresh container from the image with the cache volume mounted and
      no Lean process running; the method stated in the log) and warm, with the pool and Lean Beam both up in one container
      limited to 8 GB with no swap; it reports wall time per step and peak RSS and PSS over every Lean process, exits
      non-zero if the limit was not 8 GB or swap was allowed, reproduces within 25% warm and 50% cold *(default)*, and says
      plainly whether the worked example fits R-14's bound. The Beam query serves parity's wrapping only as far as the wrapper
      question (R-37 is not claimed). Planted trust cases: the claim with `sorry`, with `native_decide`, with `partial def`,
      with `implemented_by` and with a user `axiom` (a claim of an `axiom`, or a proof that uses one) each come out of Lean's
      emitter with its floor item, never plain *proved*, although Beam's tactic run on the same text succeeds (Beam's reply
      is never rendered as, or mapped to, a status, B2); claim files with a statement-rewriting global `macro_rules`, a claim
      through an `abbrev` alias, an `initialize` block, and a redefinition of `Nat` or `Eq` (the prelude bypass, which must not
      bind: only the harness's own modules, Init and the pinned Mathlib, bind, never the claim's) each come out as the
      emitter's own status and never plain *proved*; a symlink, fifo or special file in the results directory is refused and
      never followed; a Beam that is down or times out gives `no_result` with a cause and leaves the pool's answer as it was.
      The run is gated by R6
    traces_to: [R-14, R-26, MG1, MG2]
    verified_by: >-
      `run.sh bench` exits 0 and writes `results/bench.json` (cold and warm each: per-step seconds, peak RSS, peak PSS, swap
      used, the container's memory limit); it exits non-zero on a planted run whose container limit is 16 GB and on one that
      allows swap; a planted Beam reply of success for a `sorry` claim reads as not proved in the table; each planted claim
      above gives its stated emitter result, and a planted symlink in the results directory makes the step exit non-zero
    validated_by: >-
      the findings answer in one line each whether the thin optimization claim fits 8 GB, what dominates the time, and what
      S0/WP4b's pool keys and cache choice must therefore do, and a reviewer can compare with spike 2 and spike 4
  - id: S0/WP7c-R6
    text: >-
      (The load gate; unit U15, used by U12.) Every step that starts a Lean process in a container (`bench`, `two-sessions`
      and the re-check of `session-git`) runs through one gate, `bench/gate.sh`. The gate (a) bounds the step in time (a
      wall-clock limit per step, set in the step and *(default)* 45 minutes for the bench's cold run, 25 for its warm run and
      20 for `two-sessions`) and exits 124 with `no_result` in the result file when it is passed; (b) installs traps on EXIT,
      INT, TERM and HUP that stop only what the step started, by the recorded container id and the recorded pids, never by
      pattern; (c) records the host pid of each process it starts, the container's id and the pids inside the container
      (sampled while it runs) in the step's result file and in its log entry; (d) runs the container with `--memory 8g
      --memory-swap 8g` (no swap), a pids limit and a name that starts `glassbox-wp7c-`, and refuses to start a second
      container of the same name, so at most one WP7c load step runs at a time; (e) refuses to start if the container runtime
      reports less memory than the 8 GB bound plus headroom, or if another `glassbox-` container is running (the step takes
      the whole of the machine's Lean allowance, `lean_heavy_processes` in `ops/limits.yaml`), and keeps the Lean processes it
      starts at three or fewer, counted from inside the container at peak; (f) checks at the end that no container of its name
      and no recorded pid is left, and exits non-zero if one is. The gate touches nothing of the organisation's: not the
      merge lock, the queue, the spool, the `ops/` logs or the user's home directory, and it writes only under the spike's
      results directory and the container's scratch. Starting a WP7c load step is a PM's act only when S0 has a free in-flight
      slot (`work_packages_in_flight_per_subsystem`). **Ordering constraint:** the `bench` and `two-sessions` runs never share a
      time window with S0/WP7b's Loogle runs; the delivery PM sequences them (each starts only after the other's last step has
      exited and the gate's end check has passed), and (e)'s refusal of a second running `glassbox-` container is the backstop
    traces_to: [R-14, R-22, MG1, MG7]
    verified_by: >-
      `run.sh gate-selftest` exits 0: each planted case gives its named outcome. A step whose inside script sleeps past a
      time bound set to a few seconds exits 124 and leaves no container and no live recorded pid; a step whose child ignores
      TERM and is left by the script is stopped by its recorded pid and reported; an interrupt (INT) sent to the gate
      mid-run cleans up the same way; a second start while one runs is refused by name; a planted run with a limit other
      than 8 GB or with swap is refused before it starts; a planted extra `glassbox-` container running makes the gate
      refuse; a planted inside script that starts a fourth Lean process makes the step exit non-zero; a gate that uses a
      pattern kill (`pkill`, `docker kill` of a listed set) in its source fails a source search
    validated_by: >-
      the ACE and the PM can run the benchmark on the machine that runs everything else without risk to it, and the log shows
      the pids and the time each load step used
  - id: S0/WP7c-R7
    text: >-
      (Rows and record; the researcher.) Each decision that exists when this package ends and that these runs touch is checked
      and recorded as a row in `docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml` under S0/WP7's schema: LD2's
      Confirm half (B5), LD3 (`links/` and `record/`, as far as the session commit wrote and read them), S0/WP4a's module
      manifest and its external-interface list as far as touched, and each decision of S0/WP4b in
      `docs/design/skeleton-checks/landed.yaml` that the runs exercise (the session lease, the shared Mathlib cache, the pool
      keys under a second session and under Beam). A row names the decision, the scope (`throwaway-skeleton`), what the
      skeleton did and the verdict (`holds` only for a planted case, naming the `run.sh` step and the log entry and citing
      the command, the date and the exit status; `contradicted`, with the evidence, naming the decision to reopen; `not
      exercised`, with the reason), and the observations relevant to the version of the contract it feeds (the contract's
      owner decides the version). LD2's view-integrity half reads
      `not exercised (S0/WP7b)` in this file, and rows about who called (B5), a module's runtime (B8) and provenance of a
      hand-written record read `holds` only for planted cases. **The rows are findings that inform the design and are never
      evidence that a trust property holds in the product; a throwaway skeleton result is never acceptance evidence under the
      spike rules.** The log entries of the five units are appended to the spike's `LOG.md` under a section for this package
      (each unit keeps its own `<dir>/log.md`; `LOG.md` is the only file of S0/WP7's this package touches, and only by append),
      and `docs/design/skeleton-findings-c.md` states for each call what the runs show and how sure it is, with the numbers
      and a pointer to the log entry, and holds an F-table of findings (one row per finding, ids FN1, FN2 and so on, kept apart
      from the fetches F1 to F4: what was seen, the row or log entry it rests on, the owner it is handed to). The package's own `hygiene-c` and `all-c`
      steps check its zone (every source file begins with the throwaway notice, no reference from outside the spike, no vendor
      name, home path or personal name, every Python command begins `UV_PYTHON_PREFERENCE=only-managed uv run`, every changed
      file lies inside this scope's blast zone, or is `LOG.md`)
    traces_to: [R-26, R-22, R-1, R-4, R-10, MG2, MG3, MG4]
    verified_by: >-
      `UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml`
      exits 0 (every listed decision has a row, each `holds` row cites an existing log entry with the same command and exit
      status 0); `run.sh findings-cite-c` exits 0 and exits non-zero on a planted finding that cites no entry; `run.sh
      hygiene-c` exits 0 and non-zero on each planted input (a file without the notice, a home path, a vendor name, a personal
      name, a file outside the zone); `run.sh all-c` runs every step of this package, gate-selftest and the rows check, and
      its bench and two-sessions steps are run by the PM at delivery, not by CI; `UV_PYTHON_PREFERENCE=only-managed uv run
      org/tools/records.py check` exits 0
    validated_by: >-
      S0/WPn+1a's and S0/WPn+1b's authors take the rows for the Confirm, the module, sessions and the benchmark and write the
      contracts' negative tests from the findings, and the contracts' acceptance cites those tests, not the rows; a reviewer
      picks any `holds` row and reproduces it with one `run.sh` command
blast_zone:
  - spikes/walking-skeleton/confirm/**
  - spikes/walking-skeleton/sessions/**
  - spikes/walking-skeleton/module-hook/**
  - spikes/walking-skeleton/lean-module/**
  - spikes/walking-skeleton/bench/**
  - spikes/walking-skeleton/record-c/**
  - spikes/walking-skeleton/LOG.md
  - docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml
  - docs/design/skeleton-findings-c.md
factoring:
  boundaries: [B1, B2, B3, B4, B5, B6, B7, B8, B11, B12, B13]
  capabilities_touched:
    - {capability: Confirm acceptance and record (prototype only, never kept), owner: S7}
    - {capability: session branches and the git adapter (prototype only, never kept), owner: S7}
    - {capability: the REPL pool and Lean Beam driving, in Rust (prototype only, never kept), owner: S2}
    - {capability: the module hook and its loader (prototype only, never kept), owner: S9}
    - {capability: the MCP tool surface and message routing (prototype only, never kept), owner: S1}
    - {capability: the Lean re-check on the user's side (prototype only, never kept), owner: S8}
    - {capability: the running skeleton and the integration suite (this package hands it the findings), owner: S10}
    - {capability: the capability map and the logical decisions it checks (read, never edited), owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "none needed for acceptance: the spike adds no dependency to the root workspace; its Rust crates are std only and its one Python project (`module-hook/`) has its own manifest and lock (F1 under Fetches, needs approval)"
    - "S0/WP7's files are read by path and never edited, except `LOG.md`, to which this package only appends its own section: `run.sh` (the dispatcher finds this package's steps by its glob), `server/` (the Confirm crate depends on it as a library), `all` and `hygiene`, the image and the lean-project, `check_rows.py` and the schema. If `server/` offers no seam for a further tool, U11 raises it to the PM, who requests a change through the ACE; it is not made here. **S0/WP7's scope needs a matching change-control correction** (its text at :347 says this package edits `server/`, `all` and `hygiene`); this scope does not edit it, and the PM checks that S0/WP7's `hygiene` step names both packages' zones before any unit starts"
    - "CI (`.github/workflows/`, S0/WP15's): no job for the spike; the checks run by hand and by the PM at delivery"
    - "S0/WP4a, S0/WP4b and S0/WP7: a finding that contradicts one of their decisions is handed to their PM, who reopens the decision; this package edits none of them"
team:
  - {role: rust-developer, units: 2, points: 6}
  - {role: python-developer, units: 1, points: 2}
  - {role: lean-engineer, units: 2, points: 4}
  - {role: researcher, units: 1, points: 2}
  - {role: reviewer}
  - {role: architecture-reviewer}
  - {role: trust-reviewer}
depends_on: [S0/WP7]
---

# S0/WP7c: the rest of the walking skeleton: the Confirm, the module hook, sessions and the benchmark (spike)

## Purpose

D-13 asks for the cheapest honest test of the contracts before the chief engineer's design review at M1: the smoke claim end to
end, widened by a slice that reaches the parts of the trust model the half-skeleton does not. S0/WP7 runs the half-skeleton, the
status trust path and the reflection slice. This package is the rest, split from it by the ACE: **the Confirm recorded by the
server** (B5, B11: in the Rust server, not the worker), **the stub module hook** checked at load and at call (B8), **the session
commit and fetch through `git` with the session lease, two sessions at once and the tamper cases** (B12, B13), and **the realistic
benchmark**, an optimization claim with Mathlib real analysis, cold and warm, with Lean Beam up with the pool together and peak
memory against R-14's 8 GB bound. Each part has planted trust cases that fail when the property it shows is broken.

It is a T1 spike and throwaway (R-22): the code lives under `spikes/walking-skeleton/`, each unit in a directory of its own, and
only the log, the findings and the rows persist. **The spike rule that governs everything below:** a throwaway skeleton's results
are never acceptance evidence. What the skeleton shows is a finding that informs the design; a contract, a decision or a boundary
is accepted on its own tests, its fakes and its adapter tests (R5). **It depends on S0/WP7, accepted with exceptions**: the image,
the lean project, the pool, the server, the worker, the emitter, the dispatcher and the rows checker are S0/WP7's and are used
here as they stand. S0/WP7's planned deliverables `docs/design/skeleton-findings.md` and `docs/design/skeleton-checks/` (its
rows, schema, checker and `landed.yaml`) are consumed by path; the PM reads S0/WP7's exceptions before any unit starts.

It informs three calls. **S0/WP4b** (the session lease, the shared Mathlib cache and the pool keys, now under two sessions and
Beam). **S0/WPn+1a and S0/WPn+1b** (the Confirm, modules, sessions and persistence contracts, with the findings as their negative
tests' source). **LD2's residual check** over plain MCP (what a hostile client can do, shown from a run).

It serves D-13 and the goals MG1 (one deployable structure), MG2 (the loop end to end), MG3 (the boundaries exercised), MG4 (work
that persists and rebuilds), MG5 (one channel for every user), MG6 (modules extend) and MG7 (glue sizes, reported as S0/WP7 does).

**Question and calls** *(the T1 content)*. *Question:* do the Confirm, the module hook, the session git exchange and two sessions
hold under planted failures, and does a realistic Mathlib real-analysis claim fit R-14's 8 GB bound with Lean Beam and the pool up
together? *Calls informed:* S0/WP4b's session lease, cache and pool keys; the contract drafts of S0/WPn+1a and S0/WPn+1b; LD2's
residual check. *Time box:* `spike_hours` is 8 (`ops/limits.yaml`; S0/WP7's text still reads 4), one box of 8 agent hours for this
package: 14 points is about 7 hours by `hours_per_point_guess`. Over the box stops nothing (`spend`), but a box passed by half is
said in the log and raised at the next stand-up.

## Units (indicative; the PM plans them, each at most 8 points and sized for `unit_target_hours`)

Test first: each unit writes the check for its own requirement, shown failing against the missing component, then the component.
**Each unit owns one directory and its steps.** S0/WP7's dispatcher runs the one file `spikes/walking-skeleton/<dir>/steps/<step>.sh`
that matches the step name, found by a glob, so a unit adds a step by adding a file in its own directory and edits no other file.
Each unit keeps its log entries in its own `<dir>/log.md`. The blast zones are directories of their own, as the table names them.
Review layers are lean: one fresh reviewer per unit, and the trust reviewer only when a unit touches B1 to B13.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U11 | rust-developer | 3 | `spikes/walking-skeleton/confirm/**` | R1: the Confirm recorder in the Rust server (not the worker, B5 and B11), as a std-only crate that depends on S0/WP7's `server` crate by path; the six refusals, the unconfirmed walk, the hostile client and their planted cases; step `confirm` | S0/WP7 |
| U15 | lean-engineer | 3 | `spikes/walking-skeleton/bench/**` | R5, R6: the gate first (`bench/gate.sh`, its self-test and planted cases, step `gate-selftest`), then the benchmark, Beam up with the pool, cold and warm in an 8 GB container; step `bench` | S0/WP7 |
| U12 | rust-developer | 3 | `spikes/walking-skeleton/sessions/**` | R3, R4: the session clone and branch, the commit, the fetch through `git`, the session lease, two sessions at once, the tamper cases; steps `session-git`, `two-sessions`, `tamper` | U11, U15's gate |
| U14 | lean-engineer | 1 | `spikes/walking-skeleton/lean-module/**` | R2: the stub module's Lean definitions and the planted module Lean (an `axiom`, a `sorry`) | S0/WP7 |
| U13 | python-developer | 2 | `spikes/walking-skeleton/module-hook/**` (with its own `pyproject.toml` and `uv.lock`) | R2: the stub module hook at load and at call, the manifest under S0/WP4a's schema, the refusals; step `module` | U14, U11 (the Confirm recorder it must differ from), S0/WP7 |
| (rows) | researcher | 2 | `docs/design/skeleton-checks/rows/walking-skeleton-c.rows.yaml`, `docs/design/skeleton-findings-c.md`, `spikes/walking-skeleton/record-c/**`, `spikes/walking-skeleton/LOG.md` (this package's section, appended) | R7: the rows, the findings, the log section, the steps `hygiene-c`, `findings-cite-c` and `all-c` with their planted inputs | U11 to U15 |

Points: 3 + 3 + 3 + 1 + 2 + 2 = **14**. Front matter by role: rust-developer 6 (U11, U12), lean-engineer 4 (U14, U15),
python-developer 2 (U13), researcher 2. U15 carries the gate and the benchmark and is the riskiest on the machine; U12 is the
riskiest in logic (two sessions, the tamper cases). The plan's scale (1, 2, 3, 5, 8, 13, 21) records 14 as 21, under the cap
of 21.

**Planted trust cases by unit** (each must fail when the property is broken, is shown failing first, and is named in its step's output):

| Unit | Planted cases |
|---|---|
| U11 | six refusals (unknown id, hash mismatch, agent not designated, a commit, an id issued to another session, a second Confirm); a surface that omits *unconfirmed*; the hostile client that alters the text; a worker source with a Confirm path |
| U12 | a fetched tree with a hand-changed status; a hand-written Confirm with a wrong reflection hash; a consistent hand-written Confirm (undetectable, recorded as such); a server that writes outside `glassbox/<session>`; a re-check that calls Python; a fetched tree with a floor item (`native_decide`) shown by the re-check; a symlink, fifo or special file in the fetched tree and the session clone; an unparseable record; session A's `axiom a : False` referred to by session B; a shared environment between sessions; A's worker killed |
| U13, U14 | a manifest with an `axiom`; a manifest with `skip_confirm`; a valid manifest whose Lean has an `axiom` or uses one; Lean with a `sorry`; module Lean with a global `macro_rules` that rewrites a statement, an `abbrev` alias that carries a claim, an `initialize` block, a redefinition of `Nat` or `Eq`; a hook that writes a status, a validation status, a Confirm; a module that fails to load; a loader that accepts everything; a text scan that accepts what Lean's audit refuses |
| U15 | a claim with `sorry`, `native_decide`, `partial def`, `implemented_by`, a user `axiom` (claimed or used), a global `macro_rules` rewriting the statement, an `abbrev` alias, an `initialize` block and a redefinition of `Nat` or `Eq`, each under Beam's successful tactic run; a symlink, fifo or special file in the results directory; Beam down; a 16 GB run; a run allowing swap; the gate's own cases (R6): a hang, a child that ignores TERM, an interrupt, a second start, a fourth Lean process, a second container, a pattern kill |

## Fetches this scope would need

**Any new binary fetch is the chief engineer's to approve, through the ACE, first; a package fetch needs the approval below.** The scope needs none by
default except F1 (approved), and names each so the approval is explicit. Nothing here fetches Mathlib, builds it, or changes the
pinned image.

| Id | What | Why | Status |
|---|---|---|---|
| F1 | PyYAML, jsonschema and what they depend on, from the Python package index, into `module-hook/`'s own `uv.lock` (pinned by hash) | U13 validates the stub manifest under S0/WP4a's schema; the root workspace already locks both, but a spike-local lock resolves them again from the index | **approved** by the ACE (PyPI into a locked spike project, register 2027-01-02T03:41:59Z). Had it been declined, the manifest-schema check would not run and its row would read `not exercised`; no second schema checker is written (rule 1) |
| F2 | a crate from crates.io, for any of U11, U12, U15 | not planned: the Confirm recorder and the session code are std only and call `git` itself | none planned; needs the ACE's approval first if a unit finds it cannot go without (for example a hash library; the recorder takes the hash as an opaque string by default) |
| F3 | the Mathlib cache re-fetched into an empty volume (`lake exe cache get`, several gigabytes), for a cold run that includes the cache | the default cold run is a fresh container on the existing cache volume, so this is not needed | **declined** by the ACE (same register line); cold is a fresh container on the existing cache volume |
| F4 | any change to the pinned image, or a pull of another base image | the image is S0/WP7's; it carries `git`, `procps` and the toolchain, and Lean Beam ships in the toolchain (no fetch: its command name is the one S0/WP7's step logs) | none: if a step finds a tool missing, it stops and reports (ACE ruling, same register line) |
| (none) | `git`, the REPL, Lean Beam, the Lean toolchain, Mathlib's real-analysis modules | already in the image and the cache volume S0/WP7 built | no fetch |

## Which parts can run when

**S0/WP7 is accepted with exceptions; this update and the PM's check that S0/WP7's `hygiene` names both zones come before any
unit starts.** Units then start when a slot is free
(`work_packages_in_flight_per_subsystem` is 4 in `ops/limits.yaml`; S0's other packages share it). Order: U15's gate first
(it is small and U12 needs it), U11 and U14 at once, then U12 (after U11 and the gate) and U13 (after U14 and U11) together,
U15's benchmark in parallel with them, the researcher's unit last. **Only one WP7c load step runs at a time** (R6), and while it
runs nothing else of the organisation's Lean-heavy work should be started on the machine; the PM schedules the bench and
two-sessions steps singly and, being gated, each may be rerun safely. **Ordering constraint:** the `bench` and `two-sessions`
steps are sequenced so they never share a time window with S0/WP7b's Loogle runs (R6). The container runtime's VM is 6 CPUs and
20 GiB, which holds the 8 GB container with its headroom; a 16 GB cell is only ever the planted refusal of R5. *Not checked:*
that the window's token budget and the host's memory cover the bench beside S0's other work (32 GB host).

## Definition of good

An author of the Confirm, module, persistence or pool contract finds in the log and the findings what the Confirm recorder, the
module hook, the session exchange and two sessions did under planted failures, every decision they touch marked `holds` for a
planted case, `contradicted` or `not exercised` with the run that shows it. A second opinion, reading the transcript as an
adversary, finds no place where the worker or a module recorded a Confirm, where a commit counted as a Confirm, where a module added
authority, where a hand-edited record passed as a status, where one session read another's state, or where a row stands as evidence
of a product guarantee. The benchmark shows, from numbers, whether a thin Mathlib real-analysis claim fits 8 GB with Beam and the pool
up and what dominates the time; and it could not hang the machine, leave a child or exceed the load limits. Anyone can rerun any row
in one command. The spike is obviously throwaway.

## Definition of good enough

S0/WP7c-R1 to R7 met on the repository; all five units and the rows unit reviewed and merged; `run.sh all-c` exits 0 on linux/arm64
(its bench and two-sessions steps run by the PM at delivery); the bench figures reproduce within the tolerance of R5; `check_rows.py`
and `UV_PYTHON_PREFERENCE=only-managed uv run org/tools/records.py check` exit 0; the architecture reviewer's and the trust
reviewer's readings (the three yes or no answers of R1 among them) are recorded in the delivery record as readings of the findings
that accept nothing; every `contradicted` row is
handed to the PM of the decision's package; no Mathlib was built, no host Python was used, and no fetch ran beyond those the ACE
approved (shown by the log). S0/WP7b's client matrix is not needed for acceptance: LD2's view-integrity half stays `not exercised`.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above. The delivery record cites
`results/bench.json` and `results/two-sessions.json` from a gated run (R6), and every `holds` row cites its own log entry.

## Risks and how this scope meets them

- **The benchmark loads the machine.** R6's gate bounds time, memory (8 GB, no swap), processes (three Lean processes at most) and
  concurrency (one WP7c load step, no other `glassbox-` container), records every pid and stops only what it started; its own
  selftest plants a hang, a child that ignores TERM, an interrupt and a second start. The PM runs the bench singly, at a time the
  other Lean-heavy work is not using the allowance.
- **A gate that kills too much.** It stops by recorded container id and recorded pid, never by pattern (`org/PROTOCOL.md` §11:
  no killing a process except by its PID); a source search in the selftest fails a pattern kill.
- **The Confirm ends up in the worker or a module.** R1's planted worker source and R2's three call-time refusals; the hook runs
  in another process than the recorder (two recorded pids).
- **A row is read as proof.** R7 says a row is never evidence; `holds` needs a planted case and a cited run; the checker (S0/WP7's)
  fails unplanted `holds` files.
- **The hostile client is mistaken for a defence.** The result file says nothing at run time detects it; the findings name LD2's
  residual check and S0/WP7b's rendering check as what remains.
- **The skeleton drifts into the product.** Everything is under `spikes/walking-skeleton/`, every file begins "throwaway", and
  `hygiene-c` fails on a missing notice or an import from outside.
- **Two packages share files.** S0/WP7's files are read by path; this package's steps are found by its dispatcher's glob; the only
  shared file is `LOG.md`, to which this package only appends its own section (ACE ruling on former open decisions 1 and 3), so no
  two packages in flight touch it. S0/WP7's scope needs a matching change-control correction (see the shared file requests).
- **Dependence direction.** S0/WPn+1a, S0/WPn+1b and S0/WP12 consume this package, so it consumes none of their contracts
  (`org/SCOPES.md` §2 rule 3); it consumes S0/WP7 and checks the decisions of S0/WP4a and S0/WP4b, its inputs.
- **Throwaway finding treated as decided.** A finding is evidence for a decision, not the decision; the decision's owner acts.

## Agent's defaults

- **Confirm crate.** std only (no crates.io), depending on S0/WP7's `server` by path as a library; the recorder stores, in memory
  and in a record file in the session's clone, the Confirm and the reflection as issued; the hash is an opaque string.
- **Designation.** A start-up parameter lists the designated agents; membership only.
- **Module location.** The stub module's Lean lives in `lean-module/` as its own small Lake project reading the pinned Mathlib
  packages from the cache volume (read only); nothing is added to S0/WP7's lean-project.
- **Sessions.** The server's own clone is made with `git clone` of a fixture upstream repository created in the container; the
  client clone is a second clone; both and the upstream live in the container's scratch, so nothing touches the host's repositories.
- **The benchmark claim.** A convex quadratic `a * (x - m) ^ 2 + c` with `a > 0` attains its minimum at `m` over ℝ, proved with
  Mathlib's real analysis; the steps timed are the import header, the elaboration of the claim, the emitter's status, the reflection,
  a Beam tactic query and the audit. Chosen by U15 and named in the log; any claim that meets R5.
- **Cold.** A fresh container from the image with the cache volume mounted, no Lean process running and no REPL or Beam state;
  the host's and the container runtime's caches are not dropped (F3, the fully cold variant, is declined).
- **Warm.** The second and later runs in the same container, after the import header has been loaded once.
- **Tolerances.** Warm figures 25%, cold 50% on rerun; a rerun outside them is a finding, not a failure of the package.
- **Human tasks.** A step only a person can do is drafted as a task file under the spike and never blocks a unit.
- **Words.** Core words as the glossary gives them (reflection, Confirm, status, label, validation status, responsible agent,
  session branch); Lean's, git's and MCP's words qualified where they appear in a user-facing sense.

## Est

14 points by the units above (the plan reads `est: 13`; its row needs the matching update). It is the part S0/WP7's scope moved
here (units U11 to U15 and the rows), with this package's additions: the load gate (R6), the findings file, the log section and
the `hygiene-c`, `findings-cite-c` and `all-c` steps, which the researcher's two points and U15's three absorb.

## Open decisions

None. The ACE ruled the three of the earlier draft: (1) the Confirm is a crate in `confirm/` that uses `server` as a library and
edits none of S0/WP7's `server/`, `all` or `hygiene`, and the package appends only to `LOG.md`; (2) the fetches stand as the Fetches
table states them; (3) `docs/design/skeleton-findings-c.md`, `spikes/walking-skeleton/record-c/**` and the appended section of
`LOG.md` are in the blast zone.

*Not verified by the drafter:* that S0/WP7's `server` crate exposes a library seam for an added tool (read from its file list only,
not its API); that the image carries everything the steps need beyond `git` and `procps`; that the host's container runtime can hold
an 8 GB container with Beam and the pool beside the other work (its VM is 6 CPUs and 20 GiB; S0/WP7 also lists this); that the cache holds the real-analysis modules
the bench imports (it holds Mathlib's whole cache by S0/WP7's `cache-get`); the capability names against the capability map (read,
not compared line by line).
