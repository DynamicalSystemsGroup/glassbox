-- THROWAWAY SPIKE (S0/WP7-U6): the second real-number claim (R4): a finite sum of casts from N, with a division (the sum 0 + 1 + ... + n).
import Mathlib.Algebra.BigOperators.Intervals
import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Push

theorem real_sum_casts (n : ℕ) : ∑ i ∈ Finset.range (n + 1), (i : ℝ) = (n : ℝ) * (n + 1) / 2 := by
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Finset.sum_range_succ, ih]
    push_cast
    ring
