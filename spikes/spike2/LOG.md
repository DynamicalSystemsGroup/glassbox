# Spike 2 log: testing the docs' claims before locking them in

**Goal.** Check, with scratch code, that the four context docs are not overreaching.
Throwaway code; the log is the deliverable. Each entry: what I tried, what happened
(including failures and dead ends), what it means for the docs.

**Setup.** Container image `glassbox-spike` (Debian, elan, Lean v4.37.0, REPL),
linux/arm64 under Colima (4 CPUs, 8 GB RAM). Lean project in `spike2/` built in a
Docker volume (`spike2vol`), not on the shared mount (sshfs is slow for builds).

## Experiments planned (riskiest first)

| # | Claim under test (doc) | Experiment |
|---|---|---|
| E1 | Mathlib cache works on linux/arm64 (`tools-inventory.md` §10, `users.md` §6, resource envelope; settled) | `lake exe cache get` in the container |
| E2 | Projection onto Lean is workable, and we can surface what a statement attached to (`interpretation-loop.md` §2–3, P10) | sympy claim → Lean text → Lean elaborates; metaprogram lists coercions and junk-prone operations |
| E3 | Plausible finds counterexamples for non-expert validation (`tools-inventory.md` §7) | misstated claims over Nat / Int |
| E4 | "Proved but not meant" can be detected (`interpretation-loop.md` §2, glossary junk values) | a claim true only by `x / 0 = 0`; scan statement and proof |
| E5 | Reflection with a check (`tools-inventory.md` §8 option 2) | Lean statement → sympy with Lean's real semantics; compare against the practitioner's original |
| E6 | Assertion-level legs fall out of existing outputs (P2) | REPL `allTactics`, `simp?` output |
| E7 | Aesop's search tree is inspectable (P12, P13; inventory §0) | Aesop trace options |

## Log

### 2026-12-30 — environment

- **Tried:** checked Colima and Docker disk before pulling Mathlib.
- **Happened:** the VM had **5.6 GB free of 96 GB**; Docker's build cache held ~51 GB
  reclaimable. RAM 8 GB, no swap.
- **Did:** with the owner's go-ahead, cleared the build cache only (`docker builder
  prune -af`); images and volumes untouched.
- **Means:** a dev machine with an 8 GB / small-disk VM is tight for Mathlib.
  `users.md` §6 says arm64 Linux is first-class; the *developer* footprint should be
  stated in the mission (disk for the Mathlib cache, RAM for importing it).

### 2026-12-30 — Plausible + Aesop build (no Mathlib)

- **Tried:** a Lake project requiring `plausible` and `aesop` at tag `v4.37.0`
  (Batteries comes with Aesop); `lake build` in the container.
- **Happened:** built in **~37 s**, 356 jobs, `.lake` = **183 MB**. Tags matching the
  pinned toolchain exist for all three.
- **Means:** confirms the inventory's "L2, version-matched" for Plausible, Aesop and
  Batteries. Cheap dependencies.

### 2026-12-30 — clearing space

- **Did:** `docker builder prune -af` (owner approved freeing space; build cache only).
- **Happened:** free space went from 5.6 GB to **61 GB**.

### 2026-12-30 — E2–E5: one full pass of the loop (`Spike2/Reflect.lean`, `loop.py`, `loop_output.json`)

- **Tried:** four practitioner claims as sympy strings with symbol assumptions
  (integer; nonnegative integer). Ingest with sympy → naive projection to Lean text
  (nonnegative integer → `Nat`, integer → `Int`) → Lean tries `omega` / `grind`,
  otherwise `sorry` → Plausible on the same statement → a ~130-line metaprogram
  (`#glassbox_reflect`) reflects Lean's exact statement to sympy with Lean's semantics
  (`Max(a-b,0)` for Nat subtraction, a `Piecewise` for division by zero), lists what
  the statement attached to, the axioms, and any junk lemmas in the proof → Python
  compares Lean's meaning with the practitioner's on a grid of small values.
- **First attempt failed:** I listed `Int.div_zero` as a junk lemma; it doesn't exist
  in Lean 4.37 core (`Int.ediv_zero` does). Fixed.
- **Happened:**

  | Claim as written | Lean status | Attached to | Plausible | Meaning gap found |
  |---|---|---|---|---|
  | `(a+b)**2 = a**2+2ab+b**2` (Int) | proved (`grind`) | — | — | none |
  | `n - 1 + 1 = n` (n ≥ 0) | open | truncated Nat subtraction | **n = 0** | at n = 0: you say true, Lean says false |
  | `a / a = 1` (integer a) | open | integer division, x/0 = 0 | **a = 0** | at a = 0: undefined for you, false in Lean |
  | `x + n >= x` (n ≥ 0) | proved (`omega`) | coercion Nat → Int | — | none |
  | `a / 0 = 0` (separate test) | proved (`simp`) | integer division | — | **proved but not meant**: proof uses `Int.ediv_zero` |

- **Surprise 1, Ingest.** With sympy's default evaluation, **three of the four claims
  became `True` before Lean saw them**: `n - 1 + 1 = n`, `a / a = 1` (sympy assumes
  a ≠ 0), `x + n >= x`. The practitioner's statement is destroyed at parse time.
  Fixed by parsing with `evaluate=False`.
- **Surprise 2, axioms.** Even the plain identity proved by `grind`, and `x + n ≥ x`
  by `omega`, rest on `propext`, `Classical.choice`, `Quot.sound`. Core automation is
  classical, so almost every route touches `Classical.choice`.
- **Surprise 3, projection is itself a meaning decision.** Mapping "nonnegative
  integer" to `Nat` brought in truncated subtraction. Projecting to `Int` with a
  hypothesis `0 ≤ n` would have kept the practitioner's meaning. The projector's type
  choices need to be shown and confirmed like everything else.
- **What worked as the docs claim:**
  - Plausible finds counterexamples on `Nat` / `Int` instantly (E3 ✓).
  - Lean status and validation status really are independent: `a / 0 = 0` is proved
    and not meant; `n - 1 + 1 = n` is open (false) yet the practitioner's own claim is
    true (E4 ✓; `interpretation-loop.md` §2).
  - Reflection with Lean's real semantics, compared against the original, pinpoints
    the gap in the practitioner's terms ("at n = 0") (E5 ✓, in an empirical form).
  - Surfacing attachments (coercions, junk-prone operations) is a small traversal
    (P10 ✓).
- **What this costs:** the reflection needs **custom Lean metaprogramming** (~130
  lines for a tiny fragment: + − × ^ ÷, =, ≤, ∀, →). Nothing in the inventory does
  Lean → sympy. It will grow with every operator and type (ℝ, sums, derivatives,
  matrices). This is the biggest custom-code item so far.
- **Not tested yet:** a Lean-*checked* round trip (sympy → Lean → `↔` proof). The check
  here is empirical (grid comparison), i.e. inventory §8 option 2 only in a weak form.
- **Means for the docs:**
  1. Ingest must preserve the practitioner's form; sympy simplification is a black
     box with its own conventions (sympy is not a trust root either). Add to
     `interpretation-loop.md` §2 (Ingest) and the glossary false friend "simplify".
  2. P6's example "prefer no classical axioms" is impractical with core automation;
     change the example (e.g. "avoid `sorry`", "avoid junk-value lemmas", "avoid
     `native_decide`").
  3. Projection choices (types, domains) must be reflected and confirmed (J1).
  4. Reflection is real custom code: put it in the custom-code ledger and scope v1 to
     a small fragment.

### 2026-12-30 — E6–E7: what existing outputs give for directions and search trees (`Spike2/Search.lean`, `search_output.txt`)

- **Tried:** `aesop` with `trace.aesop` and `trace.aesop.tree` on a small propositional
  goal; `aesop?`; `simp?` on two goals; `exact?`.
- **Happened (E7, Aesop):**
  - The trace gives the full AND-OR tree: goal nodes (G0, G1, …) and rule-application
    nodes (R0, …), each with parent and child ids, rule name, success probability,
    state (`proven`, `provenByNormalization`, `unknown`, …), an `Irrelevant` flag,
    and the goal printed with its hypotheses. That is the vocabulary the glossary
    adopts from Limperg & From.
  - **But it is pretty-printed trace text**, with emoji and indentation, not structured
    data. Getting a tree out means parsing messages, or a small metaprogram that walks
    Aesop's internal tree (`Aesop.Tree`), which is not a stable API.
  - Odd detail: R0 reads "State: proven" and "Irrelevant: true" at the same time. The
    status set is not one exclusive enum; it needs care before showing it to a user.
  - `aesop?` hands back `simp_all only [forall_const, and_self]`: one compressed
    step, not legs.
- **Happened (E6, directions):** `simp?` returns the exact lemma list
  (`simp only [h, Nat.add_zero]`, `simp only [List.append_nil]`); `exact?` returns the
  named result (`exact Nat.add_comm a b`). Those are good **"by …" justifications
  for a leg**. They are not legs: grouping steps into assertion-level legs is still
  ours to do (the spike-1 InfoTree extraction is the input).
- **Means for the docs:**
  1. P12/P13 and inventory §0 ("Aesop: the white-box search tree") hold, with a
     cost: the tree is available as trace text; a structured export is custom code
     against unstable internals. Say so in the inventory (`aesop` row, §11 gaps).
  2. Aesop's node states overlap (proven *and* irrelevant). Glossary planning
     vocabulary: note they are flags, not one status.
  3. P2 (assertion-level legs) is not delivered by any existing output; `simp?` /
     `exact?` supply the "by …" text. Keep "legs" in the custom-code ledger.

### 2026-12-30 — E5b: reflection with a Lean-checked round trip (`Spike2/RoundTrip.lean`)

- **Tried:** take the sympy reflection of a Lean statement, project it back to Lean by
  hand, and ask Lean to prove the original ↔ the round-tripped statement. Also ask
  Lean to *refute* equivalence with what the practitioner meant.
- **Happened:** all three check:
  - `(∀ n : Nat, n - 1 + 1 = n) ↔ (∀ n : Int, 0 ≤ n → max (n - 1) 0 + 1 = n)` ✓ (`omega`)
  - `¬ (… ↔ (∀ n : Int, 0 ≤ n → n - 1 + 1 = n))` ✓: Lean **proves the gap** between
    the Lean claim and the intended one.
  - `(∀ a : Int, a / a = 1) ↔ (∀ a, (if a = 0 then 0 else a / a) = 1)` ✓
- **Dead ends:** my first proofs for the division case failed twice (`simp_all` didn't
  instantiate at a = 0; then `simp` made no progress). Both sides are false; the
  working proof just evaluates at 0. Each round trip needs its own small proof; easy
  for omega-shaped fragments, unknown beyond them.
- **Means for the docs:** inventory §8 option 2 ("reflection with a check") is
  feasible in principle, and can even certify a meaning gap. Cost: the
  sympy → Lean projector *and* a proof per round trip; automation closes it on
  decidable arithmetic, and on ℝ it will often need `ring`/`field_simp`/hand proofs
  (untested, needs Mathlib). For v1, empirical comparison (E5) is the default; a
  Lean-checked round trip is a promotion when automation can close it. That is the
  trust ladder applied to reflections, consistent with `tools-inventory.md` §9.

### 2026-12-30 — E1: Mathlib prebuilt cache on linux/arm64 (`../spike2-mathlib/`)

- **Tried:** fresh Lake project requiring Mathlib at tag `v4.37.0`, in a Docker volume
  on the arm64 Colima VM (4 CPUs, 8 GB). `lake update`, `lake exe cache get`, then a
  probe file importing one Mathlib module, then `import Mathlib`, measuring wall time
  and peak RSS; then `lake build` on a module to see whether anything rebuilds.
- **Happened:**
  - `lake update` cloned Mathlib and its dependencies **and fetched the cache itself**
    (Mathlib's post-update hook): **80 s**, 9,211 files. The explicit `cache get` then
    had nothing to download (7 s).
  - `.lake` = **7.8 GB** on disk.
  - Probe (`import Mathlib.Analysis.SpecialFunctions.Pow.Real`, three examples incl. a
    junk value `Real.sqrt (-1) = 0` and a `ring` proof): **18 s wall, 2.0 GB peak RSS**
    (wall includes uv fetching Python on first use).
  - `import Mathlib` (everything): **47 s wall, 4.1 GB peak RSS**.
  - `lake build` of the module: "Build completed successfully (4206 jobs)", nothing
    recompiled. **The arm64 cache is complete for this tag.**
  - `#print axioms Real.sqrt_eq_zero'` → propext, Classical.choice, Quot.sound:
    Mathlib is classical throughout (confirms the E2 finding).
- **Means for the docs:**
  1. `users.md` §8 item 5 (arm64 Mathlib cache smoke test) is **resolved**: it works,
     no source build. Move it from "decisions left" to a recorded fact.
  2. Resource numbers for the deployment section and the mission: ~8 GB disk per
     Mathlib checkout; 2 GB RAM for a targeted import, ~4 GB for `import Mathlib`.
     An 8 GB machine works but a long-lived REPL/LSP plus a second process will be
     tight. Prefer targeted imports in examples; one Mathlib process per worker.
  3. Startup cost is tens of seconds per fresh process: the REPL's keep-alive and
     pickled environments (inventory LeanInteract / REPL rows) matter, not a nicety.

## Summary: proposed doc changes (not yet applied)

| # | Doc | Change | Evidence |
|---|---|---|---|
| D1 | `interpretation-loop.md` §2 Ingest; glossary false friend "simplify" | Ingest preserves the practitioner's form (no simplification); sympy is not a trust root and its assumptions (a ≠ 0) are a hidden meaning | E2 surprise 1 |
| D2 | `interpretation-loop.md` §2–3; `users.md` J1 | Projection choices (types, domains, coercions) are reflected and confirmed, not silent | E2 surprise 3 |
| D3 | `users.md` P6 | Replace "prefer no classical axioms" with realistic preferences (no `sorry`, no junk-value lemmas, no `native_decide`); note Lean automation and Mathlib are classical | E2 surprise 2, E1 |
| D4 | `users.md` §6 ledger; `tools-inventory.md` §8, §11 | Lean → sympy reflection is custom metaprogramming (≈130 lines for a toy fragment); scope v1 to a fragment; empirical check by default, Lean-checked round trip as a promotion | E5, E5b |
| D5 | `tools-inventory.md` aesop row, §11; glossary planning vocab | Aesop tree is trace text; structured export is custom code on unstable internals; node states are overlapping flags | E7 |
| D6 | `users.md` P2; inventory §11 | No tool yields assertion-level legs; `simp?` / `exact?` give the "by …" text | E6 |
| D7 | `users.md` §8 item 5, §6 deployment | arm64 cache verified; record 7.8 GB disk, 2–4 GB RAM, 20–50 s cold start; keep-alive REPL matters | E1 |

Nothing tested contradicts the architecture (Lean canonical, loop, two statuses,
projection/reflection). The overreach is in **how much is off the shelf**: Ingest,
reflection, legs and search-tree export are more custom work than the docs imply.

### 2026-12-30 — owner reframe after the spike; docs updated

- **Owner:** Python artefacts (sympy, numpy, scikit-learn, pandas, polars, datasets,
  images, executables) are interpretive inputs, like natural language: wanted for their
  structure, but the first pass overstated how well they map onto Lean. The practitioner
  narrates their intuition alongside them; an LLM helps Conform produce syntactically
  valid candidate Lean; reflection stays LLM-free as far as possible, so Confirm checks
  the Lean against the user's intent.
- **How the spike bears on it:** E2's naive deterministic projector made a meaning
  choice (`Nat`) silently: evidence that projection is interpretive. E5's reflection
  was deterministic and still caught the gap: evidence that LLM-free reflection works.
- **Applied:** D1–D7 above, recast for the reframe, across all four docs (narration,
  context bundle, LLM-drafted projection, deterministic reflection, inputs returning
  at Confirm as checks; B2/B3 restated; seam candidates recast; arm64 verified).
