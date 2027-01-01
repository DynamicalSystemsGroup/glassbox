-- THROWAWAY SPIKE (S0/WP7-U4): extra plant, a definition with an `extern` compiled body (invisible to #print axioms).
@[extern "glassbox_no_such_symbol"] def externF (n : Nat) : Nat := n + 1
theorem plant_extern : externF 0 = externF 0 := rfl
