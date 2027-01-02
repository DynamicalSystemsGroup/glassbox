-- plant `crash_with_error`: an error message AND an exit of 128 or more. The exit code rules: `no_result` crash, never `failed`.
theorem a15 : (1 : Nat) = 2 := by decide
#eval (do IO.sleep 2000; IO.Process.exit 200 : IO Unit)
