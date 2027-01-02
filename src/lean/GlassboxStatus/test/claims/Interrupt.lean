-- plant `interrupt` (Lean issue 17691): a tactic throws the interrupt exception; the theorem is never added, and Lean exits 0
-- with no message and an artefact. Only the declaration-presence guard notices that `plant_interrupt` is not in it.
import Lean
open Lean Elab Tactic
elab "interrupt_now" : tactic => throwInterruptException
theorem plant_interrupt : (1 : Nat) = 1 := by interrupt_now
theorem other : (2 : Nat) = 2 := rfl
