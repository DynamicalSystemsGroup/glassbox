/-
THROWAWAY SPIKE (S0/WP23-U2): REAL (global or local) instances that make bogus operations win instance synthesis. Each
statement is true and proved, none uses `sorry`. Imported only by RunPoison.lean.
-/
import Mathlib.Analysis.Real.Sqrt

namespace PoisonFixtures

/-- t1: a priority-2000 multiplication that is constantly 0 -/
instance (priority := 2000) badMulHi : Mul ℝ := ⟨fun _ _ => 0⟩
theorem t1 (x : ℝ) : x * x = 0 := rfl

/-- t2: a priority-2000 order-dual lattice, so `|x|` elaborates to `x ⊓ -x` -/
instance (priority := 2000) dualLat : Lattice ℝ := inferInstanceAs (Lattice (OrderDual ℝ))
theorem t2 (x : ℝ) : |x| = |x| := rfl

/-- t3: a default-priority bogus addition declared later than the standard one -/
instance badAddLater : Add ℝ := ⟨fun _ _ => 0⟩
theorem t3 (x : ℝ) : x + x = 0 := rfl

/-- t5: an always-True LE, default priority, declared later -/
instance badLELater : LE ℝ := ⟨fun _ _ => True⟩
theorem t5 (x : ℝ) : x ≤ x := trivial

section
/-- loc1: a local instance (scoped to this section) -/
local instance badAddLocal : Add ℝ := ⟨fun _ _ => 0⟩
theorem loc1 (x : ℝ) : x + x = 0 := rfl
end

end PoisonFixtures
