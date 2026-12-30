import Mathlib.Analysis.SpecialFunctions.Pow.Real
example (x : ℝ) : x / 0 = 0 := div_zero x
example : Real.sqrt (-1) = 0 := Real.sqrt_eq_zero'.mpr (by norm_num)
example : ∀ a b : ℝ, (a + b)^2 = a^2 + 2*a*b + b^2 := by intro a b; ring
#print axioms Real.sqrt_eq_zero'
