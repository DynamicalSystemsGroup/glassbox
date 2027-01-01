-- THROWAWAY SPIKE (S0/WP7-U4, round 2, review claim A2): a `sorry` inside an inductive type's constructor type.
inductive Foo where
  | mk : (n : Fin (sorry : Nat)) → Foo
theorem a2 : Foo = Foo := rfl
