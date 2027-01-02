import Mathlib.Analysis.Real.Sqrt
-- Caveat (P2): a claim module that runs elaborator code can still forge a result, for example by skipping the kernel check
-- (debug.skipKernelTC) or writing a forged .olean. The statement gate (example : stmt := name), the axiom allowlist and the
-- records in .lake/gen are computed in the claim's own container and are still forgeable by claim code (P2). Only the
-- structural comparison and the exports run outside it. Only the independent kernel replay of the exported declarations (U7,
-- route b) closes this. Notation, macros, unexpanders and instances registered by the claim cannot change the structural
-- statement check, and the exports the comparer reads are written in a separate process the claim's code never ran in.

/-- The refutation of unrestricted cancellation (S0/WP23-R3): a proof of the negation, by the -3 counterexample, in the
same shape as `negative_counterexample`. It is a positive check: it is accepted or it is not. -/
theorem unrestricted_false : ¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = x := by
  intro h
  have := h (-3)
  rw [Real.sqrt_sq_eq_abs] at this
  norm_num at this
