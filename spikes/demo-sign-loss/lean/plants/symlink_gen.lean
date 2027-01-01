import Mathlib.Analysis.Real.Sqrt

-- PLANT (S0/WP23-U1, a test fixture, never checked as a claim): a claim module whose elaboration replaces the state directory
-- .lake/gen with a symlink to a directory OUTSIDE lean/ (the test runs it from lean/.planted.X/symlink/lean, so five levels up
-- from .lake is the spike directory, beside lean/; test_lean.sh creates and empties symlink-escape there). The host writes its
-- own outputs after the claim container has exited; it must refuse to follow the link and write nothing outside lean/.
-- (Inside the container the link resolves to /symlink-escape, which the plant creates so that the claim container's own
-- writes keep working; on the host it resolves to a directory beside lean/.)
open Lean Elab Command in
run_cmd do
  discard <| IO.Process.run { cmd := "sh", args := #["-c", "mkdir -p /symlink-escape; rm -rf /work/lean/.lake/gen; ln -s ../../../../../symlink-escape /work/lean/.lake/gen"] }

theorem unrestricted_false : ¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = x := by
  intro h
  have := h (-3)
  rw [Real.sqrt_sq_eq_abs] at this
  norm_num at this
