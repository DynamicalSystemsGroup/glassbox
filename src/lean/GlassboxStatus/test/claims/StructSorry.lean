-- plant `struct_sorry`: a `sorry` in a structure field's type.
structure S where
  x : Fin (sorry : Nat)
theorem c4 : ∀ s : S, s = s := fun _ => rfl
