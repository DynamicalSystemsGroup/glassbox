module
public def pub_unexposed (n : Nat) : Nat := n + 1
@[expose] public def pub_exposed (n : Nat) : Nat := n + 1
public theorem pub_thm : pub_exposed 1 = 2 := rfl
public theorem pub_unexp_spec (n : Nat) : pub_unexposed n = n + 1 := by
  unfold pub_unexposed; rfl
private def priv (n : Nat) : Nat := n
