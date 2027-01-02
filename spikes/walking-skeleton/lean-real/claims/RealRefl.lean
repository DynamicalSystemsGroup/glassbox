-- THROWAWAY SPIKE (S0/WP7-U6, round 3): the POSITIVE plant of the statement binding. A true claim over the reals (a Mathlib constant, `Real`, is in its
-- statement), bound to the harness-built term `real_refl` of `Expected.lean`: it must be accepted. Without a positive row, a rule that refuses everything passes.
import Mathlib.Analysis.Calculus.Deriv.Pow

theorem real_refl_t : ∀ x : ℝ, x = x := fun _ => rfl
