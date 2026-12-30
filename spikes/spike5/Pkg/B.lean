module
public import Pkg.A
example : pub_unexposed 1 = 2 := by
  unfold pub_unexposed
  rfl
example : pub_unexposed 1 = 2 := pub_unexp_spec 1
