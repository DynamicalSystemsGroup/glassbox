/- The status library: one claim file and the declarations asked about in, one reply out (the lean-status v0 contract).
   Nothing a model drafted sets a field: every value is computed here from what Lean's own processes produced.

   THE CLAIM FILE IS CODE (F17). Lean elaborates it in a process of its own, with a timeout. This library reads only (1) the messages
   that process printed, quoted as Lean printed them, (2) its exit code, and (3) the artefact it built, at a path this library chose
   at random inside the scratch directory it was given, after refusing a link, a special file or a file with more than one link.
   It imports that artefact to read the environment (it loads no initializer and runs none of the claim's code), and the export
   route (Export.lean) runs in processes that never ran the claim. A file that prints a forged reply, or forges an artefact at a
   path it could not know, changes nothing. What it can do from inside the container when it reads its own command line is the
   KNOWN HOLE of the README. -/
import Lean
import GlassboxStatus.Walk
import GlassboxStatus.Export
open Lean

namespace GlassboxStatus

def caption : String := "the status is of the file's declaration as written"

/-! ## Files: refuse links and special files, and remove only what is ours -/

def regularFile? (p : System.FilePath) (oneLink : Bool) : IO Bool := do
  try
    let md ← p.symlinkMetadata
    pure (md.type == .file && (!oneLink || md.numLinks == 1))
  catch _ => pure false

def realDir? (p : System.FilePath) : IO Bool := do
  try pure ((← p.symlinkMetadata).type == .dir) catch _ => pure false

/-- Remove a tree without following any link: a symlink is unlinked, never entered. -/
partial def removeTree (p : System.FilePath) : IO Unit := do
  try
    let md ← p.symlinkMetadata
    if md.type == .dir then
      for e in ← p.readDir do removeTree e.path
      IO.FS.removeDir p
    else IO.FS.removeFile p
  catch _ => pure ()

def hex (b : ByteArray) : String :=
  String.join (b.toList.map fun x => let s := (Nat.toDigits 16 x.toNat); String.ofList (if s.length < 2 then '0' :: s else s))

/-! ## Messages and where they belong -/

/-- A line of the elaboration's standard output that is a Lean message: an object with a severity, a position and the claim's file
    name. Anything else (text the file printed itself, a forged reply) is quoted as text and never read as a message or a status. -/
def asMessage? (l : String) : Option Json :=
  match Json.parse l with
  | .ok j =>
    let sev := (j.getObjValD "severity").getStr?.toOption
    let okSev := sev == some "error" || sev == some "warning" || sev == some "information"
    let okFile := (j.getObjValD "fileName").getStr?.toOption == some "Claim.lean"
    let okPos := (j.getObjValAs? Nat "pos" |>.toOption).isSome || ((j.getObjValD "pos").getObjValAs? Nat "line").toOption.isSome
    if okSev && okFile && okPos then some j else none
  | .error _ => none

def quotedText (l : String) : Json :=
  Json.mkObj [("caption", Json.str "text the file's own code printed; not a Lean message"), ("data", Json.str l),
    ("fileName", Json.str "stdout"), ("severity", Json.str "information")]

def msgLine (j : Json) : Option Nat := ((j.getObjValD "pos").getObjValAs? Nat "line").toOption
def isError (j : Json) : Bool := (j.getObjValD "severity").getStr?.toOption == some "error"

/-- Start lines (1-based) of the commands of the source: a non-blank line that starts in column 0 outside a block comment. -/
def commandStarts (src : Array String) : Array Nat := Id.run do
  let mut out := #[]
  let mut inBlock := false
  for i in [0:src.size] do
    let l := src[i]!
    if inBlock then
      if (l.splitOn "-/").length > 1 then inBlock := false
      continue
    if l.startsWith "/-" then
      if ((l.drop 2).toString.splitOn "-/").length < 2 then inBlock := true
      continue
    if l == "" || l.startsWith "--" || l.startsWith " " || l.startsWith "\t" || l.startsWith "|" then continue
    out := out.push (i + 1)
  return out

/-- The lines (first, last) of the command that declares `short`: the command start whose first tokens name it. -/
def regionOf (src : Array String) (starts : Array Nat) (short : String) : Option (Nat × Nat) := Id.run do
  for k in [0:starts.size] do
    let s := starts[k]!
    let toks := (src[s - 1]!).splitOn " " |>.take 6
    if toks.drop 1 |>.contains short then
      let e := (starts[k + 1]?.getD (src.size + 2)) - 1
      return some (s, e)
  return none

/-! ## Reply pieces -/

structure Floors where
  items : Array Floor

def claimJson (decl : String) (status : String) (noResult : Option (String × Json)) (floors : Array Floor) (msgs : Array Json)
    (exportJ : Json) (statement : Option String) : Json :=
  Json.mkObj ([("caption", Json.str caption), ("declaration", Json.str decl), ("export_check", exportJ),
      ("floor_items", Json.arr (floors.map Floor.toJson)), ("messages", Json.arr msgs), ("status", Json.str status)] ++
    (match noResult with
     | some (cause, concerns) => [("no_result", Json.mkObj [("cause", Json.str cause), ("concerns", concerns)])]
     | none => []) ++
    (match statement with
     | some s => [("binding", Json.str "as_written"), ("elaborated_statement", Json.str s)]
     | none => []))

def noResultClaim (decl cause : String) (msgs : Array Json) : Json :=
  claimJson decl "no_result" (some (cause, Json.arr #[Json.str "status"])) #[] msgs (exportNoResult "not_run") none

/-- The file-level disposition, worst claim first: no_result, failed, open, proved_with_floor_items, all_proved. -/
def disposition (claims : Array Json) : String :=
  let st := claims.map fun c => (c.getObjValD "status").getStr?.toOption.getD "no_result"
  if st.any (· == "no_result") then "no_result"
  else if st.any (· == "failed") then "failed"
  else if st.any (· == "open") then "open"
  else if claims.any (fun c => ((c.getObjValD "floor_items").getArr?.toOption.getD #[]).size > 0) then "proved_with_floor_items"
  else "all_proved"

def reply (claims : Array Json) : Json :=
  Json.mkObj [("version", Json.str "0"), ("disposition", Json.str (disposition claims)), ("claims", Json.arr claims)]

def ppType (env : Environment) (ci : ConstantInfo) : IO String := do
  try
    let act : CoreM String := do pure (toString (← Meta.MetaM.run' (Meta.ppExpr ci.type)))
    let (s, _) ← act.toIO { fileName := "<status>", fileMap := default } { env }
    pure s
  catch e => pure s!"(raw term, pretty printing failed: {e}) {ci.type}"

/-! ## One file -/

structure Limits where
  elabSecs : Nat := 600
  expSecs : Nat := 900
  chkSecs : Nat := 900

def envNat (name : String) (d : Nat) : IO Nat := do
  pure ((← IO.getEnv name).bind String.toNat? |>.getD d)

def leanPathWith (dir : String) : IO String := do
  match ← IO.getEnv "LEAN_PATH" with
  | some p => pure (if p == "" then dir else dir ++ ":" ++ p)
  | none => pure dir

/-- The reply for a file. `decls` are the declarations asked about. Every path out is a reply; nothing is silent. -/
def runFile (claimPath : String) (decls : List String) (scratchRoot : System.FilePath) (lim : Limits) : IO Json := do
  let bin := (← findSysroot) / "bin"
  let crashAll (why : String) : Json :=
    reply (decls.toArray.map fun d => noResultClaim d "crash" #[Json.mkObj [("data", Json.str why), ("fileName", Json.str "glassbox-status"), ("severity", Json.str "error")]])
  -- the claim text: a regular file only
  unless ← regularFile? claimPath false do
    return crashAll "the claim file is missing, or is a link or a special file"
  let text ← IO.FS.readFile claimPath
  let src := (text.splitOn "\n").toArray
  -- the scratch directory: one fresh directory inside the one we were given, removed on every path out
  let tmp := scratchRoot / s!"gbs-{hex (← IO.getRandomBytes 8)}"
  IO.FS.createDirAll scratchRoot
  IO.FS.createDir tmp
  try
    let work := tmp / "work"
    IO.FS.createDir work
    IO.FS.writeFile (work / "Claim.lean") text
    -- the artefact path is random and outside the working directory: a file that writes a forgery to a guessable path is not read
    let outDir := tmp / s!"o-{hex (← IO.getRandomBytes 16)}"
    IO.FS.createDir outDir
    let olean := outDir / "Claim.olean"
    let out ← runTimed lim.elabSecs (bin / "lean").toString #["--json", "-o", olean.toString, "Claim.lean"] work
    let lines := out.stdout.splitOn "\n" |>.filter (· != "")
    let msgs : Array (Json × Bool) := lines.toArray.map fun l => match asMessage? l with | some j => (j, true) | none => (quotedText l, false)
    let starts := commandStarts src
    let regionFor (d : String) : Option (Nat × Nat) :=
      let short := match d.toName with | .str _ s => s | _ => d
      regionOf src starts short
    let regions := decls.map regionFor
    let inAny (m : Json × Bool) : Bool :=
      match msgLine m.1 with
      | some ln => m.2 && regions.any fun r => match r with | some (a, b) => a ≤ ln && ln ≤ b | none => false
      | none => false
    let msgsFor (d : String) : Array Json :=
      let r := regionFor d
      (msgs.filter fun m =>
        match r, msgLine m.1 with
        | some (a, b), some ln => m.2 && a ≤ ln && ln ≤ b || !inAny m
        | _, _ => !inAny m).map (·.1)
    let hasOwnError (d : String) : Bool :=
      match regionFor d with
      | some (a, b) => msgs.any fun m => m.2 && isError m.1 && (match msgLine m.1 with | some ln => a ≤ ln && ln ≤ b | none => false)
      | none => false
    let hasError := msgs.any fun m => m.2 && isError m.1
    let all (cause : String) : Json := reply (decls.toArray.map fun d => noResultClaim d cause (msgsFor d))
    if out.exitCode == 124 then return all "timeout"
    if out.exitCode ≥ 128 then return all "crash"
    if hasError || out.exitCode != 0 then
      if !hasError then return all "crash"
      return reply (decls.toArray.map fun d =>
        if hasOwnError d then claimJson d "failed" none #[] (msgsFor d) (exportNoResult "not_run") none
        else noResultClaim d "artefact_missing_or_mismatched" (msgsFor d))
    -- Lean has exited. First move whatever is at the artefact path (a rename opens nothing, so a FIFO cannot block it) to a path
    -- nobody knew before now, then look at the file's type: a real directory, one regular file with one link.
    let sealDir := tmp / s!"s-{hex (← IO.getRandomBytes 16)}"
    IO.FS.createDir sealDir
    let sealed := sealDir / "Claim.olean"
    let moved ← (IO.FS.rename olean sealed).toBaseIO
    unless (← realDir? outDir) && moved.isOk && (← regularFile? sealed true) do return all "artefact_missing_or_mismatched"
    let leanPath ← leanPathWith sealDir.toString
    let env? ← (do
      initSearchPath (← findSysroot) [sealDir.toString]
      pure (some (← importModules #[{ module := `Claim }] {} 0))).toBaseIO
    let env ← match env? with
      | .ok (some e) => pure e
      | r =>
        let why := match r with | .error e => toString e | _ => "no environment"
        return reply (decls.toArray.map fun d => noResultClaim d "artefact_missing_or_mismatched"
          (msgsFor d ++ #[Json.mkObj [("data", Json.str s!"the built artefact could not be read: {why}"), ("fileName", Json.str "glassbox-status"), ("severity", Json.str "error")]]))
    let skipKernel := (text.splitOn "skipKernelTC").length > 1
    let mut claims : Array Json := #[]
    let mut i := 0
    for d in decls do
      i := i + 1
      let msgs := msgsFor d
      let name := d.toName
      match env.find? name with
      | none => claims := claims.push (noResultClaim d "declaration_absent" msgs)
      | some ci =>
        if !ownDecl env name then claims := claims.push (noResultClaim d "not_a_claim" msgs)
        else match ci with
          | .thmInfo _ =>
            let names := (closure env [name] {}).toList
            let (axs, _) ← (collectAxioms name : CoreM (Array Name)).toIO { fileName := "<status>", fileMap := default } { env }
            let mut floors := reconcile name (floorItems env src names) axs
            if skipKernel then floors := addFloor floors { kind := "debug_skip_kernel_tc", decl := name }
            let status := if floors.any (·.kind == "sorry") then "open" else "proved"
            let statement ← ppType env ci
            let exportJ ← (exportRoute bin leanPath work s!"{i}" d lim.expSecs lim.chkSecs).toBaseIO
            let exportJ := match exportJ with | .ok j => j | .error _ => exportNoResult "crash"
            claims := claims.push (claimJson d status none floors msgs exportJ (if status == "proved" then some (if statement == "" then "?" else statement) else none))
          | _ => claims := claims.push (noResultClaim d "not_a_claim" msgs)
    return reply claims
  finally
    removeTree tmp

end GlassboxStatus
