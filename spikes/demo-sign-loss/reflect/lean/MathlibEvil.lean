-- A look-alike module name (no dot after Mathlib). Planted to test the origin label.
import Mathlib.Analysis.Real.Sqrt

namespace MathlibEvil
theorem ev (x : ℝ) : Real.sqrt (x ^ 2) = |x| := Real.sqrt_sq_eq_abs x
end MathlibEvil
