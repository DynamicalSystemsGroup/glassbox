-- THROWAWAY SPIKE (S0/WP7-U4, round 2): a user `axiom` inside an inductive type's constructor type.
axiom ctorAx : Nat
inductive Bar where
  | mk : Fin ctorAx → Bar
theorem ax_ctor : Bar = Bar := rfl
