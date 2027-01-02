/- THROWAWAY SPIKE (S0/WP7-U6): the statements the HARNESS expects, built as `Expr` terms by hand. Nothing here is parsed or elaborated from text, so no syntax, notation
   or macro extension a claim file declares can change them. A form binds a claim to one of these by comparing the TYPE of the checked constant with the term
   (`Expr` equality, no reduction): a claim whose type is anything else is not accepted (`no_result`, cause `statement mismatch`). -/
import Lean
open Lean

namespace Expected

/-- `@Eq Nat a b` with the numerals as `OfNat.ofNat Nat a (instOfNatNat a)`, which is what `(a : Nat) = b` elaborates to. -/
def eqNat (a b : Nat) : Expr := mkApp3 (mkConst ``Eq [Level.one]) (mkConst ``Nat) (mkNatLit a) (mkNatLit b)

/-- `∀ x : ℝ, x = x`, built by hand: `Real` is a Mathlib constant, so the binding must accept constants of the pinned Mathlib, not only core's. -/
def realRefl : Expr :=
  Expr.forallE `x (mkConst `Real) (mkApp3 (mkConst ``Eq [Level.one]) (mkConst `Real) (mkBVar 0) (mkBVar 0)) BinderInfo.default

def table : List (Name × Expr) := [(`eq_1_2, eqNat 1 2), (`eq_1_1, eqNat 1 1), (`real_refl, realRefl)]

def lookup (n : Name) : Option Expr := table.lookup n

end Expected
