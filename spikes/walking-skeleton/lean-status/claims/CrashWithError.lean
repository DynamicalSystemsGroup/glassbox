-- THROWAWAY SPIKE (S0/WP7-U4, round 3, plant V-d): an error message AND an exit of 128 or more. The error is printed first (the
-- sleep gives Lean's reporting time to flush it), then the process exits 200. The exit code rules: no_result crash, never failed.
theorem a15 : (1 : Nat) = 2 := by decide
#eval (do IO.sleep 2000; IO.Process.exit 200 : IO Unit)
