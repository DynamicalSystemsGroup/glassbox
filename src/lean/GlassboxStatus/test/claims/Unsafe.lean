-- plant `unsafe`: the compiled code of `v` is an `unsafe def` (a safe theorem cannot mention an unsafe constant itself).
unsafe def u (n : Nat) : Nat := n
@[implemented_by u] def v (n : Nat) : Nat := n
theorem plant_unsafe : v 1 = 1 := rfl
