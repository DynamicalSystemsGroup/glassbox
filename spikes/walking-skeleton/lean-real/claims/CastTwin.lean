-- THROWAWAY SPIKE (S0/WP7-U6): plant P5, the explicit-cast twin of an implicit coercion. Two theorems, one written with `(n : ℝ)`, one with `n`
-- alone (the elaborator inserts `↑n`). Their types are one term: `rfl` below needs the two theorems to have definitionally equal types
-- (proof irrelevance then makes the proofs equal), so a reflection derived from the artefact must give the same reflection for both.
import Mathlib.Basic.Real.Basic

theorem cast_explicit (n : ℕ) (x : ℝ) : (n : ℝ) + x = x + (n : ℝ) := add_comm _ _
theorem cast_implicit (n : ℕ) (x : ℝ) : n + x = x + n := add_comm _ _

theorem cast_twin_types_equal : @cast_explicit = @cast_implicit := rfl
