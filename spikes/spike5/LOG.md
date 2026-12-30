# Spike 5: Lean's opacity mechanisms vs glassbox's components

**Question (owner, 2026-12-30).** Lean has several mechanisms that hide what is inside
a declaration. Do they conflict with glassbox's **component** / **package** /
**black box** (opaque: built by someone, packaged so you need not look inside, openable
on demand), or are they the Lean-level properties that bound the recursion from below?

**Setup.** Lean 4.37.0 in `glassbox-spike` (core Lean only, no Mathlib).
`Single.lean`: one file. `Pkg/`: a Lake library using Lean's module system
(`module`, `public`, `@[expose]`, `import all`). Run:
`docker run --rm -v "$PWD":/w -w /w glassbox-spike sh -c 'lean Single.lean; lake build Pkg.A; lake env lean Pkg/B.lean'`.

## Two senses of "open"

Every result separates into two questions:
- **open to the reader:** can a person see what is inside? (`#print`, the source)
- **open to the reasoner:** will Lean unfold it while checking a proof?

glassbox's black box is about the reader. Every Lean mechanism tested is about the
reasoner.

## Results

| Mechanism | Open to the reader? | Open to the reasoner? | Verdict |
|---|---|---|---|
| `theorem` (own or library) | yes: `#print two_add`, `#print Nat.add_comm` show the proof term | never needed: proof irrelevance (`example (p q : P) : p = q := rfl` checks) | **Lean's native component.** Using a theorem by name loses nothing logically; opening it is for understanding only |
| `@[irreducible] def` | yes: `#print f` shows the body | sealed by default (`rfl` and `decide` fail); opened on request by `unfold`, `unseal f in`, `with_unfolding_all` | **Lean-level packaging** of a definition, against automation |
| module system: `public def` without `@[expose]` | yes from source, a plain `import`, or `import all`; a `module` importer's `#print` shows `<not imported>` | sealed to `module` importers (`rfl` and `unfold` fail, "definition is not exposed"); open to `import all` and to plain `import` | **Lean-level packaging** at the library boundary. Exporting a theorem forces every definition its proof unfolds to be exposed: Lean makes the packaged claim provable from what is visible |
| `structure … extends` | yes | yes | **Lean-native assembly** of definitions (`Loop extends Plant, Controller`) |
| `opaque h : Nat := 5` | no value shown (`#print h` → `opaque h : Nat`) | never: `rfl`, `unfold`, `with_unfolding_all` all fail | **floor**: sealed by the logic; reasoned about only through its type |
| `axiom` | nothing inside | nothing inside | **floor** (bedrock); listed by `#print axioms` |
| `sorry` | a hole | a hole | **floor** (an unpaved road); listed as `sorryAx` |
| `native_decide` | the decision is compiled code | trusted, not checked by the kernel | **floor** (trusted code); listed as an auxiliary axiom (`big._native.native_decide.ax_1_1`) |
| `implemented_by` (and `extern`) | the logic's body is shown; the compiled body is not | proofs use the logic's body; `#eval` runs the other | **floor for computation only**; `#print axioms slow` reports **no axioms**: invisible to the audit |

## What we learned

1. **These are not conflicts.** Theorems, `@[irreducible]` and unexposed module
   definitions are Lean's own packaging levels. A glassbox component maps onto them;
   glassbox wraps and exposes them, and never changes a declaration's reducibility.
2. **The recursion has a floor.** Unrolling stops at axioms, `sorry`, `opaque`
   constants and trusted code (`native_decide`, `implemented_by`, `extern`), and at
   the kernel itself. These are exactly what a component's label must show.
3. **One floor is invisible to the standard audit.** `implemented_by` and `extern`
   do not appear in `#print axioms`. They do not affect what a proof proves, but they
   do affect `#eval` results that experimentation and scouting rely on. The label
   needs a separate check for them.
4. **The remaining conflict is a word, not a concept.** Lean's keyword `opaque` names
   a floor (sealed for ever); the core's black box opens on request. User-facing text
   says "black box"; `opaque` appears only qualified as Lean's.
5. Round 2 (below) tested what round 1 left open.

## Round 2: the remaining items (`More.lean`, `Pkg/P.lean`, `Pkg/Q.lean`, `Pkg/Hov.lean`, `repl_in.jsonl`)

| Item | Result | Verdict |
|---|---|---|
| `partial def loop` | `#print loop` → `opaque loop : Nat → Nat`; `rfl` and `unfold` fail; `#print axioms` reports none; `#eval loop 3` runs | **floor**: Lean compiles a partial definition to an `opaque` constant |
| `@[reducible]` vs default (semireducible) | `rfl` closes both; `simp` sees through `@[reducible]` but makes no progress on a default `def` until told (`simp [d]`) | packaging degrees for automation, none for the reader |
| `attribute [local irreducible] d in` | `rfl` then fails on `d` | reducibility can be changed locally: a Lean-level choice, which glassbox never makes for the user |
| querying reducibility | `getReducibilityStatus`: `r` reducible, `d` semireducible, `f` irreducible, `Nat.add` instanceReducible | **computable**: a label can read it |
| querying the kind of a constant | the environment returns theorem / def / opaque / axiom (`h`, `loop` → opaque; `A` → axiom) | **computable** |
| detecting trusted code | `implementedByAttr.getParam? env slow` → `some fast`; `isExtern env Nat.add` → `true` | **computable**; note that core arithmetic (`Nat.add`) is `extern`: Lean's own runtime, part of the trusted base, so the label reports project and library `implemented_by` / `extern`, not core's |
| `private def` across files (plain `import`) | `#print uses_hidden` shows `hidden✝ 1 = 2`: the theorem is usable downstream, the private name is shown but inaccessible | packaging by **name**, not by content: the reader can still see it |
| REPL | returns `#print` output as text (`@[irreducible] def f …`, `opaque h : Nat`, `opaque loop …`); runs the metaprogramming queries above and returns their results | carries everything a label needs, through Lean's own API |
| Lean Beam | `hover` shows only the signature (`loop (n : Nat) : Nat`, no "opaque" or "partial"); `document-symbols` gives all declarations the same kind (6); `run-at … rfl` on `f` returns `success: false` with the goal as data | **does not report packaging**; shows its effect (sealed steps fail as data) |
| Beam setup | `serve` refuses a session directory not owned by the current user ("unsafe Beam session directory"); fixed by running on a private copy | a deployment note for the service image |

## Conclusions

1. Lean's hiding mechanisms are **not conflicts** with glassbox's components. Two
   kinds: **Lean's own packaging levels** (theorem, `@[irreducible]`, `@[reducible]`
   and default, unexposed module bodies, `private` names), which glassbox maps
   components onto and never changes; and **the floor**, where unrolling stops:
   axioms, `sorry`, `opaque` (including every `partial def`), trusted code
   (`native_decide`, project and library `implemented_by` / `extern`), and the kernel.
2. **A label is computable from Lean alone**: kind, reducibility, exposure, axioms and
   trusted code can each be read through the REPL with a few lines of Lean's own
   metaprogramming API (sparing metaprogramming, as the owner allowed). Neither the
   REPL nor Beam reports them natively.
3. **Two audit gaps**: `#print axioms` misses `implemented_by` / `extern` and misses
   `partial def` (both report "no axioms"). Neither affects what a proof proves; both
   affect `#eval` results. The label checks them separately.
4. The only true conflict is the **word** "opaque": Lean's keyword names a floor; the
   core's black box opens on request.
