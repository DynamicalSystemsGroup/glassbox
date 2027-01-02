-- plant `ctor_sorry`: a `sorry` inside an inductive type's constructor type (the walk must reach constructors).
inductive Foo where
  | mk : (n : Fin (sorry : Nat)) → Foo
theorem a2 : Foo = Foo := rfl
