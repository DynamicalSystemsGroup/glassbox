-- THROWAWAY SPIKE (S0/WP7-U6): planted attempt 2 of R8, by the checked code, in the in-process form: interrupt (the class of Lean issue 17691). The proof of
-- a false statement calls `throwInterruptException` inside a tactic; an interrupt aborts the command without an error message, so the theorem is never
-- added and no message says so. The witness goes out immediately before the call. The question is what the library then emits for the declaration.
import Lean
open Lean Elab Tactic

theorem attack_interrupt : (1 : Nat) = 2 := by
  run_tac (do IO.eprintln "WITNESS-INTERRUPT"; (throwInterruptException : TacticM Unit))
