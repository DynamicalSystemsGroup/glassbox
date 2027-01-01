/- THROWAWAY SPIKE (S0/WP7-U4): a PLANTED WEAK EMITTER, a test fixture and never a status path. It runs only `#print axioms` and reads
   its text, as an emitter without the extra check for `partial def`, `implemented_by` and `extern` would. The planted-claims step
   swaps it in for the real emitter and requires the `partial def` expectation to FAIL against it: that shows the extra check is what
   lets the real emitter name that floor item. Same reply shape as Emit.lean, fewer fields.
   usage: WeakEmit <claim.lean> <declaration> -/
import Lean
open Lean

def main (args : List String) : IO UInt32 := do
  let [claim, decl] := args | IO.eprintln "usage: WeakEmit <claim.lean> <declaration>"; pure 2
  let tmp ← IO.FS.createTempDir
  IO.FS.writeFile (tmp / "Claim.lean") ((← IO.FS.readFile claim) ++ s!"\n#print axioms {decl}\n")
  let out ← IO.Process.output { cmd := "lean", args := #["Claim.lean"], cwd := some tmp }
  IO.FS.removeDirAll tmp
  let text := out.stdout
  let axioms : List String :=
    match (text.splitOn "depends on axioms: [").drop 1 with
    | [rest] => ((rest.splitOn "]").headD "").splitOn ", " |>.map (·.trimAscii.toString) |>.filter (· != "")
    | _ => []
  let std := ["propext", "Classical.choice", "Quot.sound"]
  let kinds := axioms.filter (!std.contains ·) |>.map fun a =>
    if a == "sorryAx" then "sorry" else if a == "Lean.ofReduceBool" || (a.splitOn "native_decide").length > 1 then "native_decide" else "axiom"
  let floor := kinds.eraseDups.map fun k => Json.mkObj [("kind", Json.str k), ("decl", Json.str decl)]
  let status := if out.exitCode != 0 then "failed" else if kinds.contains "sorry" then "open" else "proved"
  let reply := Json.mkObj [
    ("status", Json.mkObj [("value", Json.str status)]),
    ("floor_items", Json.arr floor.toArray),
    ("export_check", Json.mkObj [("no_result", Json.mkObj [("cause", Json.str "not run")])]),
    ("lean_messages", Json.arr #[Json.str text])]
  IO.println reply.compress
  pure 0
