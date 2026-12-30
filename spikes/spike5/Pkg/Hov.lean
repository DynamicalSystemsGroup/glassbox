@[irreducible] def f (n : Nat) : Nat := n + 1
opaque h : Nat := 5
partial def loop (n : Nat) : Nat := if n = 0 then 0 else loop (n - 1)
theorem t : f 1 = 2 := by unfold f; rfl
example : f 1 + h + loop 0 = f 1 + h + loop 0 := rfl
