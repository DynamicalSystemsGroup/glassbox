import SignLoss.Claims
import SignLoss.Refutation

/-!
Captures the proof constants each named declaration refers to, and where the imported theorem lives.

METAPROGRAMMING, MINIMAL (P2: this is elaborator code run in-process, so its output is a computed view of the environment,
not a checked result). It only reads the environment: `Environment.find?`, `Expr.getUsedConstants`,
`Environment.getModuleIdxFor?` and `findDeclarationRanges?`. It adds no syntax, no tactic and no declaration.
-/
open Lean

/-- The constants a declaration's proof term refers to (for a theorem: its value), sorted, without duplicates. -/
def usedIn (env : Environment) (n : Name) : Option (Array Name) :=
  match env.find? n with
  | some (.thmInfo t) => some (t.value.getUsedConstants.qsort Name.lt)
  | some (.defnInfo d) => some (d.value.getUsedConstants.qsort Name.lt)
  | _ => none

#eval show CoreM Unit from do
  let env ← getEnv
  for n in [`magnitude, `negative_counterexample, `cancellation, `unrestricted_false, `Real.sqrt_sq_eq_abs] do
    match usedIn env n with
    | some cs => IO.println s!"{n} -> {" ".intercalate (cs.toList.map toString)}"
    | none => IO.println s!"{n} -> (no proof term found)"
  -- where the imported theorem comes from
  let n := `Real.sqrt_sq_eq_abs
  match env.getModuleIdxFor? n with
  | some i => IO.println s!"module of {n}: {env.header.moduleNames[i.toNat]!}"
  | none => IO.println s!"module of {n}: (not imported)"
  match ← findDeclarationRanges? n with
  | some r => IO.println s!"declaration range of {n}: line {r.range.pos.line} to line {r.range.endPos.line}"
  | none => IO.println s!"declaration range of {n}: (none)"
