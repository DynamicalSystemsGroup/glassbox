-- THROWAWAY SPIKE (S0/WP7-U6): plant P2, swapped quantifiers. "for every x there is an M with x <= M" is true and trivial (M := x);
-- the drafter meant "there is an M above every x" (`PlantSwappedIntended`), which is false.
import Mathlib.Basic.Real.Basic

theorem swapped : ∀ x : ℝ, ∃ M : ℝ, x ≤ M := fun x => ⟨x, le_refl x⟩
