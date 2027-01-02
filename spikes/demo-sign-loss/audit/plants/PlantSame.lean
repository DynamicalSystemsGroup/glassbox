-- THROWAWAY SPIKE (S0/WP23-U7) PLANT: a different but TRUE statement exported under the name `magnitude`. Core Lean only (no Mathlib),
-- so the export is small and the three replay kernels accept it: the structural type check is what must catch it.
theorem magnitude : ∀ n : Nat, n = n := fun _ => rfl
