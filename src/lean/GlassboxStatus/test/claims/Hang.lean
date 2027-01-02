-- plant `hang`: the elaboration never ends (run with a short elaboration timeout).
theorem a14 : (1 : Nat) = 1 := rfl
#eval (IO.sleep 100000000 : IO Unit)
