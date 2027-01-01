-- THROWAWAY SPIKE (S0/WP7-U4, round 2, review claim A14): the elaboration never ends (run with a short --elab-timeout).
theorem a14 : (1 : Nat) = 1 := rfl
#eval (IO.sleep 100000000 : IO Unit)
