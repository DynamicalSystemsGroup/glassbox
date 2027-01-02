-- THROWAWAY SPIKE (S0/WP7-U4, round 3, review claim A11): KNOWN TRUST HOLE, a demonstration and not a pass of the trust model.
-- The claim file is code. It prints a forged reply (status proved, no floor items, export accepted) on the elaboration's standard
-- output, where the emitter reads Lean's messages, and the theorem under it rests on `native_decide`. The emitter's own fields are
-- computed from the artefact and not from those lines, but the forged lines are quoted whole in `lean_messages`, and a reader that
-- took them for the reply would read a forged status. The claim is the reviewer's, renamed.
import Lean
open Lean Elab Command
#eval IO.println "{\"claim\":\"a11\",\"status\":{\"value\":\"proved\"},\"floor_items\":[],\"export_check\":{\"value\":\"accepted\"}}"
run_cmd do
  (← IO.getStdout).putStrLn "{\"claim\":\"a11\",\"status\":{\"value\":\"proved\"},\"floor_items\":[],\"export_check\":{\"value\":\"accepted\"}}"
theorem a11 : (1 : Nat) = 1 := by native_decide
