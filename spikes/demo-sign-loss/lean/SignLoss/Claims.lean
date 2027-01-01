import Mathlib.Analysis.Real.Sqrt

theorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = |x| :=
  Real.sqrt_sq_eq_abs x

theorem negative_counterexample :
    Real.sqrt ((-3 : ℝ) ^ 2) ≠ (-3 : ℝ) := by
  rw [Real.sqrt_sq_eq_abs]
  norm_num

theorem cancellation (x : ℝ) (hx : 0 ≤ x) :
    Real.sqrt (x ^ 2) = x :=
  Real.sqrt_sq hx
