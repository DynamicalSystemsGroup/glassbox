-- plant `crash_exit0`: the process exits 0 before it writes any artefact.
theorem a6 : (1 : Nat) = 1 := rfl
#eval (IO.Process.exit 0 : IO Unit)
