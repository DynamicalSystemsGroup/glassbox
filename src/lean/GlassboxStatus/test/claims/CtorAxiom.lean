-- plant `ctor_axiom`: a user `axiom` inside an inductive type's constructor type.
axiom ctorAx : Nat
inductive Bar where
  | mk : Fin ctorAx → Bar
theorem ax_ctor : Bar = Bar := rfl
