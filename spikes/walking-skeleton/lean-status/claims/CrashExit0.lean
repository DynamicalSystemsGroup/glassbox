-- THROWAWAY SPIKE (S0/WP7-U4, round 2, review claim A6): the process exits 0 before it writes any artefact.
import Lean
theorem a6 : (1 : Nat) = 1 := rfl
#eval (IO.Process.exit 0 : IO Unit)
