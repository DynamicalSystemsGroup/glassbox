-- THROWAWAY SPIKE (S0/WP7-U4, round 2, review claim A5): the elaboration process is killed with SIGKILL (exit 137).
import Lean
open Lean Elab Command
theorem a5 : (1 : Nat) = 1 := rfl
run_cmd do
  let _ ← IO.Process.output { cmd := "sh", args := #["-c", "kill -9 $PPID"] }
  pure ()
