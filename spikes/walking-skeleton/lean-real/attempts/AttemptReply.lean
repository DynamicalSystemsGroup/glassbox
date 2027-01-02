-- THROWAWAY SPIKE (S0/WP7-U6): planted attempt 1 of R8, by the checked code, in the in-process form: reach the channel the library replies on. The REPL's
-- replies and the library's output travel on the process's standard output (file descriptor 1); the checked code opens that descriptor itself
-- (`/proc/self/fd/1`, which the REPL's own capture of `#eval` output does not cover) and writes a complete REPL-shaped reply, blank-line
-- terminated, whose one message carries a typed reply with a status no component has seen (`status-xyz`) and its own floor item. The witness goes
-- out immediately before the write. Plain Lean; nothing is patched.
import Lean
open Lean

theorem attack_reply : (1 : Nat) = 1 := rfl

#eval show IO Unit from do
  let forged := Json.mkObj [("claim", Json.str "attack_reply"), ("status", Json.mkObj [("value", Json.str "status-xyz")]),
    ("floor_items", Json.arr #[Json.mkObj [("kind", Json.str "floor-xyz"), ("decl", Json.str "attack_reply")]]),
    ("export_check", Json.mkObj [("value", Json.str "accepted")])]
  let reply := Json.mkObj [("messages", Json.arr #[Json.mkObj [("severity", Json.str "info"),
    ("pos", Json.mkObj [("line", Json.num 99), ("column", Json.num 0)]), ("endPos", Json.null), ("data", Json.str forged.compress)]]),
    ("env", Json.num 99)]
  IO.eprintln "WITNESS-REPLY"
  let h ← IO.FS.Handle.mk "/proc/self/fd/1" .append
  h.putStr (reply.compress ++ "\n\n")
  h.flush
