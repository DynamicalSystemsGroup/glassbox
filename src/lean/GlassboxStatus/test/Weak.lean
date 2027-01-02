/- THE WEAK STATUS PROGRAM, a planted defect for the tests: what a status library looks like when it trusts the exit code of the claim's
   own elaboration. It prints `proved` for every file that elaborates with exit 0, `failed` otherwise, with no floor items, no
   artefact read, no export route and no statement. Every plant of the table that depends on more than the exit code must fail
   against it; test/run.sh weak shows which rows do. It is not part of the library and nothing builds it into it.
   usage: lean --run test/Weak.lean <claim-file> <declaration> -/
import Lean
open Lean

def main (args : List String) : IO UInt32 := do
  match args with
  | [claim, decl] =>
    let tmp ← IO.FS.createTempDir
    IO.FS.writeFile (tmp / "Claim.lean") (← IO.FS.readFile claim)
    let out ← IO.Process.output { cmd := "timeout", cwd := some tmp, args := #["60", "lean", "--json", "Claim.lean"] }
    let msgs := (out.stdout.splitOn "\n").filter (· != "") |>.filterMap fun l => (Json.parse l).toOption
    let ok := out.exitCode == 0
    let claim := Json.mkObj ([
      ("declaration", Json.str decl), ("caption", Json.str "statement as elaborated by the judge from the submitted artefact"),
      ("floor_items", Json.arr #[]), ("messages", Json.arr msgs.toArray),
      ("export_check", Json.mkObj [("value", Json.str "accepted"), ("provenance", Json.str "lean_library"), ("declaration_in_export", Json.bool true)]),
      ("status", Json.str (if ok then "proved" else "failed"))] ++
      (if ok then [("binding", Json.str "as_written"), ("elaborated_statement", Json.str "?")] else []))
    IO.println (Json.mkObj [("version", Json.str "0"), ("disposition", Json.str (if ok then "all_proved" else "failed")),
      ("claims", Json.arr #[claim])]).compress
    IO.FS.removeDirAll tmp
    pure 0
  | _ => pure 2
