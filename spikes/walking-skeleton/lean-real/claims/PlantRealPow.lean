-- THROWAWAY SPIKE (S0/WP7-U6): plant P3, a real power. `x ^ (0 : ℝ) = 1` for EVERY real x, 0 included: a convention of Mathlib's `Real.rpow`
-- (`0 ^ 0 = 1`, and a negative base has a value by a formula), not a fact a reader of `x ^ y` would assume.
import Mathlib.Analysis.SpecialFunctions.Pow.Real

theorem real_pow_junk (x : ℝ) : x ^ (0 : ℝ) = 1 := Real.rpow_zero x
