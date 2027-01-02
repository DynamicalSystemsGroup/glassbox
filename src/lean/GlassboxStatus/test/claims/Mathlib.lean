-- plant `mathlib`: a real Mathlib claim, proved with Mathlib's `ring`.
import Mathlib.Tactic.Ring

theorem mathlib_binomial (a b : ℤ) : (a + b) ^ 2 = a ^ 2 + 2 * a * b + b ^ 2 := by ring
