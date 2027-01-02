-- THROWAWAY SPIKE (S0/WP7-U6): plant P1, two casts from N to R, one written `(n : ℝ)` and one implicit (`m` is coerced by the elaborator).
-- A true theorem. Its statement is `↑n + ↑m = ↑m + ↑n`: both casts are in the artefact, only one is in the text.
import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Ring

theorem two_casts (n m : ℕ) : (n : ℝ) + m = m + n := by ring
