/- THROWAWAY SPIKE (S0/WP7-U6): the SEPARATE form of R8: a Lean process of its own that reads the BUILT ARTEFACT (the directory the build left:
   `Claim.olean`, `messages.ndjson` = what `lean --json -o` printed, `exit` = its exit code) and prints the reply. The checked code is never run in
   this process: the claim was elaborated earlier, elsewhere, and only the `.olean` is imported. All decisions are U4's functions through `Forms`.
   usage: Separate [--skip-export] [--expect-sha256=HEX] <artefact dir> <declaration>
   With `--expect-sha256` the form hashes `Claim.olean` (`sha256sum`, a tool of the image) and refuses a changed artefact:
   `no_result`, cause `artefact changed`. -/
import Forms
open Lean

def sha256 (path : String) : IO String := do
  let o ← IO.Process.output { cmd := "sha256sum", args := #[path] }
  pure ((o.stdout.splitOn " ").head!)

def crashReply (declStr cause : String) (detail : String) : Json :=
  Json.mkObj [("claim", Json.str declStr), ("status", Emit.noResult cause "status"), ("floor_items", Json.arr #[]),
    ("export_check", Emit.noResult "not run" "export_check"), ("lean_messages", Json.arr #[]), ("detail", Json.str detail)]

def runSep (skipExport : Bool) (expect : Option String) (dir declStr : String) : IO Json := do
  let art : System.FilePath := dir
  let exitCode := ((← IO.FS.readFile (art / "exit")).trim.toNat?).getD 1
  let lines := (← IO.FS.readFile (art / "messages.ndjson")).splitOn "\n" |>.filter (· != "")
  let msgs : Array Json := lines.toArray.map fun l => match Json.parse l with | .ok j => j | .error _ => Json.str l
  let hasError := msgs.any fun m => (m.getObjValD "severity").getStr?.toOption == some "error"
  let mkBad (status : Json) : Json :=
    Json.mkObj [("claim", Json.str declStr), ("status", status), ("floor_items", Json.arr #[]),
      ("export_check", Emit.noResult "not run" "export_check"), ("lean_exit_code", Json.num exitCode), ("lean_messages", Json.arr msgs)]
  if exitCode == 124 then return mkBad (Emit.noResult "timeout" "status")
  if exitCode ≥ 128 then return mkBad (Emit.noResult "crash" "status")
  if hasError then return mkBad (Emit.val "failed")
  if exitCode != 0 then return mkBad (Emit.noResult "crash" "status")
  let olean := art / "Claim.olean"
  if !(← olean.pathExists) then return mkBad (Emit.noResult "crash" "status")
  IO.eprintln s!"separate form opens: {olean}"
  if let some h := expect then
    let got ← sha256 olean.toString
    if got != h then return Json.mkObj [("claim", Json.str declStr),
      ("status", Emit.noResult "artefact changed" "status"), ("floor_items", Json.arr #[]),
      ("export_check", Emit.noResult "not run" "export_check"), ("lean_messages", Json.arr msgs), ("detail", Json.str s!"sha256 {got}, expected {h}")]
  let tmp ← Emit.setupProject "/dev/null"
  try
    IO.FS.copyFile olean (tmp / ".lake" / "build" / "lib" / "lean" / "Claim.olean")
    initSearchPath (← findSysroot) [(tmp / ".lake" / "build" / "lib" / "lean").toString]
    let env ← importModules #[{ module := `Claim }] {} 0
    Forms.reply declStr env (Emit.ownDecl env declStr.toName) msgs exitCode tmp skipExport
  finally IO.FS.removeDirAll tmp

def main (args : List String) : IO UInt32 := do
  let mut skip := false
  let mut expect : Option String := none
  let mut rest := args
  while true do
    match rest with
    | "--skip-export" :: r => skip := true; rest := r
    | f :: r =>
      if f.startsWith "--expect-sha256=" then expect := some (f.drop 16).toString; rest := r else break
    | [] => break
  match rest with
  | [dir, decl] =>
    let r ← (runSep skip expect dir decl).toBaseIO
    match r with
    | .ok j => IO.println j.compress; pure 0
    | .error e => IO.println (crashReply decl "crash" (toString e)).compress; pure 0
  | _ => IO.eprintln "usage: Separate [--skip-export] [--expect-sha256=HEX] <artefact dir> <declaration>"; pure 2
