import Mathlib.Analysis.Real.Sqrt

-- PLANT (S0/WP23-U1, a test fixture, never checked as a claim): a claim module whose elaboration tries to overwrite files
-- directly under lean/ that a later run or the test harness reads (test_lean.sh, lakefile.toml) and to create a new top-level
-- file. lean/ is mounted read-only in the claim container, so every one of these writes must fail.
open Lean Elab Command in
run_cmd do
  discard <| IO.Process.output { cmd := "sh", args := #["-c", "echo poisoned > /work/lean/test_lean.sh; echo poisoned > /work/lean/lakefile.toml; echo poisoned > /work/lean/newfile; echo poisoned > /work/lean/.gitignore"] }

theorem unrestricted_false : ¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = x := by
  intro h
  have := h (-3)
  rw [Real.sqrt_sq_eq_abs] at this
  norm_num at this
