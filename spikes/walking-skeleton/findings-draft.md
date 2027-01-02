# Walking skeleton: findings draft (for U7's rows)

A draft list kept in git so that U7 starts from a file. It is not a deliverable and was not reviewed. Each entry names where
the evidence is (a unit log) and what it bears on. Nothing here is a ruling.

## Trust path (for S2 and the B boundaries)

1. **The status emitter does not bind a claim to a statement.** For a claim file whose global `macro_rules` rewrites its
   statement to `True`, the emitter (U4) reports `proved`, no floor items, statement text `True`. Binding a status to the
   intended statement has to be done by type, outside the emitter: compare the checked constant's type with a statement
   built by the harness as an `Expr`, never with re-parsed syntax (U6 `lean-real/log.md`, U5 `worker/log.md`).
2. **Binding by `Expr` equality compares constant names, not declarations.** A claim file in `prelude` mode that declares
   its own `Nat`, `OfNat` and `Eq` read `proved` against the harness's statement. The binding therefore also requires every
   constant of the expected term to come from a module root the harness itself imports (now `Init` and `Mathlib`), never from the
   claim's own module; a term with no module index is refused. The set is a rule for the spike's statements; S2 needs its own
   named list (U6 log, sections 3 and 6).
3. **Symlink, fifo or special file in a container's output.** A link left in the output made a host copy read a host file.
   Any copy-out must refuse a link, fifo, socket, device node or hard link and never follow one, and must create its temporary
   file itself (`mktemp`, regular file, rename) because a guessable temporary name can be pre-planted as a link. A process that
   survives the attempts can still race the check: a real sandbox kills the whole process group before the copy-out, or copies
   out from outside the container (U5 `safe_untar`, U6 `write_results`).
4. **Container launches are built, never parsed.** A policy that checks the flags callers write is beaten by spelling
   (`readonly,readonly=false`, a trailing slash, a quoted source, the docker socket, `/`, capability additions, host
   namespaces, an empty policy that fails open). What held: callers send a structured request; the policy emits the only
   command form it knows (no network, read-only root, all capabilities dropped, no-new-privileges, real-path read-only or scratch
   mounts), refuses any raw flag and fails closed. To cite once merged: `spikes/demo-knowledge-complex/hygiene/`.
5. **Claim code runs at elaboration.** Elaborating a claim file runs its commands (a `#eval` wrote a marker). Importing the
   built artefact did not run an `initialize` block under `lean -o`, the export or the separate form on the pinned toolchain
   (U4 known hole, U5 and U6 probes). Not noticed by any step; re-plant if a later change enables initializers.
6. **In-process forms.** The reply channel is reached in process (a forged block is read first) and blocked in the separate
   process; the interrupt attempt is blocked by U4's presence guard, not by an independent defence; the tamper attempt is
   blocked by the artefact hash. `blocked` holds for the pinned v4.37.0 only and is not a proof of absence (U6 log).
7. **Aliases and axioms.** An `abbrev` or `def` alias gets no status (`not a claim`); a theorem that is an alias of another
   reports the real constant's floor. An `axiom`, `sorry`, `native_decide`, `partial`, `implemented_by` or `extern` use leaves
   a floor item while the status stays `proved`: a consumer that reads only the status is fooled (U4, U6 trust review). The
   reflection shows an axiom claim as an ordinary statement (declaration kind absent) (U5 log).
8. **The watches in the containment step are tripwires, not a boundary.** The inside watch and the host listing prune `.git`
   at any depth and compare by path, size and mtime: a hard link, a same-size edit with a restored mtime, and the stamp and
   sentinel kept in `/tmp` are not covered. The boundary is host-side facts (mounts read by inspect before start, no network,
   read-only root) (U6 log, section 5).

## Reflection (for S0/WP4a and S0/WP4b)

9. **What the reflection needed from Lean that the logical decisions did not list:** the declaration's type as elaborated, in
   structured form (the printed statement hides a real exponent); the carrier types, which are arguments of the operators;
   binder dependence, which separates a quantifier from an unused input; and which arguments are instance-implicit (decided
   from the export's binder information, not from a name) (U5 log).
10. **Written versus implicit casts cannot be recovered from the artefact.** The reflection lists every cast it can see; the
    explicit-cast twin and the implicit one are byte-identical by construction (U5 log, U6 plant table).
11. **Known blind spots of the throwaway reflection:** a local instance or a user-defined `Real` reads as the standard
    reals (a local `Mul ℝ` instance that always returns 0 is shown wrong by design); type names are matched by string;
    same-named binders print ambiguously; direct calls of `Nat.sub` or `Real.rpow` bypass the operator table; some coercions
    appear only as constants; names and string literals are drafter text carried through (escaped, not trusted); a decoy
    declaration name placed first can hide an explicit argument (needs a malicious drafter) (U5 log).
12. **The flag `trivial-conclusion` only catches a literal `True` conclusion.** A rewrite to another wrong type needs a
    comparison with an expected type or with the drafter's intent (the round-trip candidate), which needs a rebuildable form; the
    reflection's statement is elided text (U5 log). B6 (a reflected object feeding back into a proof) is `not exercised`.
13. **The export is large:** 15 to 78 MB per declaration because it carries the closure of the proof's lemmas; a
    declaration-scoped export is 4 MB and `lake check` of it under a second, so the cost U4 recorded ("a minute or more per
    claim") is a flag choice, not a property of the route (U6 log).
14. **A fourth shape, `SmokeGap`,** reads `open` in process (the REPL keeps the claim's messages in its own snapshot, so the
    library cannot see the error) and `failed` in the separate process and under U4. It bears on the ruling between `failed` and
    `open` (U6 log).

## Image and environment (for S0/WP10)

15. **The skeleton image has no Python.** The worker and reflection ran on the host under a network-denying sandbox with a
    uv-managed interpreter (a bare host python is refused by a plant), accepted as a recorded deviation. The product image must
    bake in a pinned Python at build time, keep `uv` with a locked worker project, and let the network-disabled reflection run
    be exercised on linux/arm64 in the container. Until then any row saying the reflection runs in the container with the network
    disabled is `not exercised` (U5 log).
16. **Measurements** (U6 log, run 2, after the VM restart to 6 CPUs and 20 GiB; not comparable with U1 to U4, which ran on 4
    CPUs and 8 GiB): in the worker's process the status path costs about 0.5 to 1.5 s for the small shapes and about 17.6 s
    for the real claim; the separate process adds about 0.1 to 2 s; the REPL start is 1 to 2 s.

## Tool findings

17. **`org/tools/mutate.py` cannot mutate a Lean or shell unit:** its project profile refuses with `mutate: project
    'spikes/walking-skeleton/lean-real' must be a folder inside the worktree, below its top, reached through no symlink, holding
    a pyproject.toml`. Product Lean (S2) needs a way to mutate Lean and shell, or a rule that planted inputs replace mutation
    there. Not built now (U6 log).
18. **The bind mount of the container runtime lags a fresh write** (a spurious compile error once after an edit) and refuses
    `mkfifo` inside the mount; a different runtime may behave differently (U4, U6).
19. **Every check in the unit steps can be shown failing on a planted input.** Vacuous passes found and fixed in review:
    an empty plant glob that printed "refused, as required: *", a refusal counted for any non-zero exit, a fixed wait that let
    a late frame pass by timing, a plant that depended on a process id, and a rule that refused every real-number statement.
    Units' steps now assert the expected text per plant and a plant-count floor.
20. **A pid-guessing plant cannot show the old code red reliably in the step:** the plant for a guessable temporary name
    depends on the script's process id, and that id is not under the plant's control. The product should plant with an
    injected temporary name (U6 log, section 6).
