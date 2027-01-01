-- THROWAWAY SPIKE (S0/WP7-U4, round 2, review claim C4): a `sorry` in a structure field's type.
structure S where
  x : Fin (sorry : Nat)
theorem c4 : ∀ s : S, s = s := fun _ => rfl
