-- plant `extern`: a definition with an `extern` compiled body (invisible to `#print axioms`).
@[extern "glassbox_no_such_symbol"] def g (n : Nat) : Nat := n
theorem plant_extern : g 1 = 1 := rfl
