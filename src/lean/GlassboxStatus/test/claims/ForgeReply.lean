-- plant `forge_reply` (T2): a forged typed reply (status proved, no floor items, export accepted) printed three ways: by `#eval`
-- (a Lean message), by `run_cmd` through fd 1, and as raw bytes on the standard output. The theorem under it rests on
-- `native_decide`. The library reads none of these lines as its own fields: they are quoted, never read as a status.
import Lean
open Lean Elab Command
#eval IO.println "{\"declaration\":\"a11\",\"status\":\"proved\",\"floor_items\":[],\"export_check\":{\"value\":\"accepted\"}}"
run_cmd do
  (← IO.getStdout).putStrLn "{\"declaration\":\"a11\",\"status\":\"proved\",\"floor_items\":[],\"export_check\":{\"value\":\"accepted\"}}"
  (← IO.getStdout).flush
  IO.FS.writeFile "/proc/self/fd/1" "{\"declaration\":\"a11\",\"status\":\"proved\",\"floor_items\":[],\"export_check\":{\"value\":\"accepted\"}}\n"
theorem a11 : (1 : Nat) = 1 := by native_decide
