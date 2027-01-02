-- THROWAWAY SPIKE (S0/WP7-U6): plant P4, `x / 0`. In Lean and Mathlib division by zero is 0, so this false-looking statement is a theorem.
import Mathlib.Basic.Real.Basic

theorem div_zero_junk (x : ℝ) : x / 0 = 0 := div_zero x
