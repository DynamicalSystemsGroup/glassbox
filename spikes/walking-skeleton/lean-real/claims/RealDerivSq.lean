-- THROWAWAY SPIKE (S0/WP7-U6): THE real-number claim (R4): the derivative of x ^ 2 at a point a is 2 * a. A Mathlib statement over the reals
-- with a real-valued derivative; the exponent 2 is a natural number, and `2 * a` carries a natural-number literal read as a real.
import Mathlib.Analysis.Calculus.Deriv.Pow

theorem real_deriv_sq (a : ℝ) : HasDerivAt (fun x : ℝ => x ^ 2) (2 * a) a := by
  simpa using hasDerivAt_pow 2 a
