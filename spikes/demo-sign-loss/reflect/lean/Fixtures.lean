/-
THROWAWAY SPIKE (S0/WP23-U2): small declarations the reflector must REFUSE (R6, R8). Each is a true statement with a
real proof; none contains `sorry`. The reflector must return `unsupported`, naming the construct, for each.
-/
import Mathlib.Analysis.Real.Sqrt
import Mathlib.Analysis.Complex.Exponential

namespace Fixtures

/-- `Real.sqrt` on a radicand that is not a square: Mathlib gives 0 on negatives (the R8 caveat). -/
theorem sqrt_shift (x : ℝ) : Real.sqrt (x - 1) ≤ Real.sqrt (x - 1) := le_refl _

/-- A head the reflector does not know. -/
theorem exp_refl (x : ℝ) : Real.exp x = Real.exp x := rfl

/-- A binder the reflector does not know (`Exists`). -/
theorem exists_refl : ∃ x : ℝ, x = x := ⟨0, rfl⟩

/-- A domain other than Real. -/
theorem nat_refl (n : Nat) : n - 1 = n - 1 := rfl


/-! Non-standard instances (the reflector must not read them as the standard Real operations). These are plain defs, not
`instance`s, passed explicitly, so instance synthesis still finds the standard ones. Each statement is true and proved;
none uses `sorry`. -/

def badMul : Mul ℝ := ⟨fun _ _ => 0⟩
def badPow : Pow ℝ Nat := ⟨fun x _ => x⟩
def badLE : LE ℝ := ⟨fun _ _ => True⟩
/-- the order-dual lattice on ℝ: its `abs` is `x ⊓ -x`, not `|x|` -/
def dualLattice : Lattice ℝ := inferInstanceAs (Lattice (OrderDual ℝ))

/-- `x * x` with a multiplication that is constantly 0 -/
theorem bad_mul (x : ℝ) : @HMul.hMul ℝ ℝ ℝ (@instHMul ℝ badMul) x x = 0 := rfl

/-- `Real.sqrt (x ^ 2)` where `^` is `fun x _ => x`: the radicand rule must NOT see a square -/
theorem bad_pow_sqrt (x : ℝ) :
    Real.sqrt (@HPow.hPow ℝ Nat ℝ (@instHPow ℝ Nat badPow) x 2)
      = Real.sqrt (@HPow.hPow ℝ Nat ℝ (@instHPow ℝ Nat badPow) x 2) := rfl

/-- `abs` over the dual lattice -/
theorem bad_abs (x : ℝ) : @abs ℝ dualLattice _ x = @abs ℝ dualLattice _ x := rfl

/-- `≤` that is always true -/
theorem bad_le (x : ℝ) : @LE.le ℝ badLE x x := trivial

/-! Binders. -/

/-- The inner `x` shadows the outer one: a merge would read `0 < x → ... sqrt (x^2) = x` as one variable. -/
theorem shadow (x : ℝ) (h : 0 < x) : ∀ x : ℝ, 0 ≤ x → Real.sqrt (x ^ 2) = x := fun _ hx => Real.sqrt_sq hx

/-- A binder name that is not a plain ASCII identifier. -/
theorem subscript (x₁ : ℝ) : x₁ = x₁ := rfl

end Fixtures
