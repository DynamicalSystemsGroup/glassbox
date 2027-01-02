/- The status library, in two stages (S0/WP26, ACE option A).

   STAGE 1, `elaborate` (its own container, claim read-only, one writable mount): Lean elaborates the claim file, which is CODE
   (F17), in a child process with a timeout, its standard output and error captured and never forwarded. Afterwards, and only
   afterwards, the library writes the handoff directory `<scratch>/handoff/`: the artefact `Claim.olean`, one export per asked
   declaration (`export-<n>.ndjson`, made by `leanexport` from that artefact) and `elab.json` (Lean's exit code, its standard
   output lines, the declaration list). Whatever the claim itself put in that directory is deleted first. The claim controls
   everything stage 1 produces; nothing in it is trusted.

   STAGE 2, `judge` (a fresh container the claim never ran in; the handoff and the claim file mounted read-only, no writable mount
   but a tmpfs): treats the handoff as hostile data. It validates names, sizes, link counts and JSON, copies the artefact into its
   own tmpfs, exports it again itself and requires the handoff's export to be byte-equal, replays its own export with
   `leanchecker`, applies the axiom rule to the export's own records, reads the floor items and the elaborated statement from the
   artefact it exported (the statement shown is the declaration's type in the export that was replayed, never a text stage 1 wrote),
   and checks the artefact against the claim text read as DATA (where the declaration sits, and that a `sorry` in the text is
   in the artefact). It then prints the ONE reply. Nothing from the claim file is executed: no initializer runs, no extension
   loads.

   `glassbox-status <claim> <decl>` runs both stages in one process, in separate directories, for the test oracle. -/
import Lean
import GlassboxStatus.Walk
import GlassboxStatus.Export
open Lean

namespace GlassboxStatus

/-- The caption on every claim (ACE ruling on P5): it says what the judge did. The contract's text, schema constant and fixtures
    carry the same words; U0 changes them in step. -/
def caption : String := "statement as elaborated by the judge from the submitted artefact"

/-! ## Files: refuse links and special files, and remove only what is ours -/

def regularFile? (p : System.FilePath) (oneLink : Bool) : IO Bool := do
  try
    let md ← p.symlinkMetadata
    pure (md.type == .file && (!oneLink || md.numLinks == 1))
  catch _ => pure false

def realDir? (p : System.FilePath) : IO Bool := do
  try pure ((← p.symlinkMetadata).type == .dir) catch _ => pure false

def fileSize (p : System.FilePath) : IO Nat := do
  try pure (← p.symlinkMetadata).byteSize.toNat catch _ => pure 0

/-- A regular file with one link, of at most `maxBytes`: the only kind of file read from the handoff. -/
def safeFile? (p : System.FilePath) (maxBytes : Nat) : IO Bool := do
  pure ((← regularFile? p true) && (← fileSize p) ≤ maxBytes)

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
    let okPos := ((j.getObjValD "pos").getObjValAs? Nat "line").toOption.isSome
    if okSev && okFile && okPos then some j else none
  | .error _ => none

def quotedText (l : String) : Json :=
  Json.mkObj [("caption", Json.str "text the file's own code printed; not a Lean message"), ("data", Json.str l),
    ("fileName", Json.str "stdout"), ("severity", Json.str "information")]

def libMessage (data : String) : Json :=
  Json.mkObj [("data", Json.str data), ("fileName", Json.str "glassbox-status"), ("severity", Json.str "error")]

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

/-- The names the text declares with `theorem` or `lemma` (used only when there is no artefact to list them from). -/
def modifierWords : List String := ["private", "protected", "nonrec", "noncomputable", "unsafe", "partial"]

/-- The name after `theorem` or `lemma` on a command's first line, past modifiers and a one-line attribute `@[...]`. -/
def theoremNameAux : List String → Int → Option String
  | [], _ => none
  | t :: rest, depth =>
    if depth > 0 || t.startsWith "@[" then
      let opens : Int := ((t.toList.filter (· == '[')).length : Nat)
      let closes : Int := ((t.toList.filter (· == ']')).length : Nat)
      theoremNameAux rest (depth + opens - closes)
    else if modifierWords.contains t then theoremNameAux rest 0
    else if t == "theorem" || t == "lemma" then
      rest.head?.map fun n => String.ofList (n.toList.takeWhile fun c => !(c == ':' || c == '(' || c == '{' || c == '[' || c == '\t'))
    else none

/-- The names the text declares with `theorem` or `lemma`, in the order of the text. A reading by the first tokens of a command
    cannot be complete (a theorem made by a macro, an attribute on its own line, a name after a `;`): the artefact's own list is
    compared with it, and a disagreement either way is a `no_result`, never a silent omission. -/
def textTheorems (src : Array String) : List String :=
  (commandStarts src).toList.filterMap fun s =>
    match theoremNameAux ((src[s - 1]!).splitOn " " |>.filter (· != "")) 0 with
    | some n => if n == "" then none else some n
    | none => none

def shortName (d : String) : String := match d.toName with | .str _ s => s | _ => d

/-- The messages of the elaboration and the claims they belong to (by the text of the claim file, read as data). -/
structure Attr where
  src : Array String
  decls : List String
  msgs : Array (Json × Bool)

def Attr.region (a : Attr) (d : String) : Option (Nat × Nat) := regionOf a.src (commandStarts a.src) (shortName d)

def Attr.inAny (a : Attr) (m : Json × Bool) : Bool :=
  match msgLine m.1 with
  | some ln => m.2 && a.decls.any fun d => match a.region d with | some (x, y) => x ≤ ln && ln ≤ y | none => false
  | none => false

/-- The claim's own messages, and those that sit in no requested claim's text (a file-level message belongs to every claim). -/
def Attr.msgsFor (a : Attr) (d : String) : Array Json :=
  let r := a.region d
  (a.msgs.filter fun m =>
    match r, msgLine m.1 with
    | some (x, y), some ln => (m.2 && x ≤ ln && ln ≤ y) || !a.inAny m
    | _, _ => !a.inAny m).map (·.1)

def Attr.hasOwnError (a : Attr) (d : String) : Bool :=
  match a.region d with
  | some (x, y) => a.msgs.any fun m => m.2 && isError m.1 && (match msgLine m.1 with | some ln => x ≤ ln && ln ≤ y | none => false)
  | none => false

def classify (lines : Array String) : Array (Json × Bool) :=
  lines.map fun l => match asMessage? l with | some j => (j, true) | none => (quotedText l, false)

/-! ## Reply pieces -/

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
    -- Lean's own pp option `pp.explicit`: implicit arguments and instances are printed, so that two statements that differ only in
    -- an instance (a bogus `Add Nat`) do not print the same text (trust review P4)
    let act : CoreM String := do pure (toString (← Meta.MetaM.run' (Meta.ppExpr ci.type)))
    let (s, _) ← act.toIO { fileName := "<status>", fileMap := default, options := ({} : Options).setBool `pp.explicit true } { env }
    pure s
  catch e => pure s!"(raw term, pretty printing failed: {e}) {ci.type}"

structure Limits where
  elabSecs : Nat := 600
  expSecs : Nat := 900
  chkSecs : Nat := 900

/-- Where a claim of a `*` reply comes from: found in the artefact, declared by the text but absent from the artefact, or in the
    artefact but not declared by the text. -/
inductive Slot where
  | check | absent | extra

/-- The floor kinds that say why the library's own replay rejects a declaration Lean's kernel never refused (or refuses for a reason
    the reader is shown): an axiom beyond the standard three, native code, a macro-made axiom, the skipped kernel check. -/
def explainsRejection (kind : String) : Bool :=
  ["axiom", "native_decide", "decide_native", "lean_of_reduce_bool", "macro_introduced_axiom", "debug_skip_kernel_tc"].contains kind

def envNat (name : String) (d : Nat) : IO Nat := do
  pure ((← IO.getEnv name).bind String.toNat? |>.getD d)

def leanPathWith (dir : String) : IO String := do
  match ← IO.getEnv "LEAN_PATH" with
  | some p => pure (if p == "" then dir else dir ++ ":" ++ p)
  | none => pure dir

/-- The theorems of the claim module, in the order of the text (internal and macro-scoped names left out). -/
def ownTheorems (env : Environment) : Array String :=
  let all := env.constants.fold (init := (#[] : Array (Nat × String))) fun acc n ci =>
    match ci with
    | .thmInfo _ =>
      if ownDecl env n && !n.isInternal && !n.hasMacroScopes then
        acc.push ((declRangeExt.find? env n).map (·.range.pos.line) |>.getD 0, n.toString)
      else acc
    | _ => acc
  (all.qsort fun a b => a.1 < b.1 || (a.1 == b.1 && a.2 < b.2)).map (·.2)

def maxElabJson : Nat := 64 * 1024 * 1024
def maxOlean : Nat := 2048 * 1024 * 1024
def maxExport : Nat := 4096 * 1024 * 1024

/-! ## Stage 1 -/

/-- Elaborate the claim and write the handoff directory `<scratchRoot>/handoff`. Its output is the directory, not a reply. -/
def stage1 (claimPath declArg : String) (scratchRoot : System.FilePath) (lim : Limits) : IO Unit := do
  let bin := (← findSysroot) / "bin"
  IO.FS.createDirAll scratchRoot
  let handoff := scratchRoot / "handoff"
  let tmp := scratchRoot / s!"gbs-{hex (← IO.getRandomBytes 8)}"
  IO.FS.createDir tmp
  try
    let mut fault := ""
    let mut exitCode : Nat := 0
    let mut lines : Array String := #[]
    let mut olean : Option System.FilePath := none
    if !(← regularFile? claimPath false) then fault := "claim_unreadable"
    else
      let text ← IO.FS.readFile claimPath
      let work := tmp / "work"
      IO.FS.createDir work
      IO.FS.writeFile (work / "Claim.lean") text
      -- the artefact path is random: a file that writes a forgery to a guessable path is not read
      let outDir := tmp / s!"o-{hex (← IO.getRandomBytes 16)}"
      IO.FS.createDir outDir
      let o := outDir / "Claim.olean"
      let out ← runTimed lim.elabSecs (bin / "lean").toString #["--json", "-o", o.toString, "Claim.lean"] work
      exitCode := out.exitCode.toNat
      lines := (out.stdout.splitOn "\n").filter (· != "") |>.toArray
      olean := some o
    -- the claim has exited: whatever it left in the handoff directory is deleted, and the directory is made afresh
    removeTree handoff
    IO.FS.createDir handoff
    let dest := handoff / "Claim.olean"
    if let some o := olean then
      let _ ← (IO.FS.rename o dest).toBaseIO
    let mut decls : Array String := if declArg == "*" then #[] else ((declArg.splitOn ",").filter (· != "")).toArray
    let mut exports : Array Json := #[]
    let hasErr := lines.any fun l => match asMessage? l with | some j => isError j | none => false
    if fault == "" && exitCode == 0 && !hasErr && (← safeFile? dest maxOlean) then
      let r ← (do
        initSearchPath (← findSysroot) [handoff.toString]
        importModules #[{ module := `Claim }] {} 0).toBaseIO
      if let .ok env := r then
        if declArg == "*" then decls := ownTheorems env
        let lp ← leanPathWith handoff.toString
        let mut i := 0
        for d in decls do
          i := i + 1
          let file := s!"export-{i}.ndjson"
          let ex ← runTimed lim.expSecs (bin / "leanexport").toString #["Claim", "--", d] tmp #[("LEAN_PATH", some lp)]
          if ex.exitCode == 0 then
            IO.FS.writeFile (handoff / file) ex.stdout
            exports := exports.push (Json.mkObj [("declaration", Json.str d), ("file", Json.str file)])
    IO.FS.writeFile (handoff / "elab.json") (Json.mkObj [("version", Json.str "0"), ("fault", Json.str fault),
      ("exit_code", Json.num exitCode), ("lines", Json.arr (lines.map Json.str)), ("decls", Json.arr (decls.map Json.str)),
      ("exports", Json.arr exports)]).compress
  finally
    removeTree tmp

/-! ## Stage 2 -/

/-- What the text of the claim says about a declaration, against where the artefact says it is. `none` = consistent. -/
def textProblem (env : Environment) (src : Array String) (region : Option (Nat × Nat)) (name : Name) (hasSorryFloor : Bool) : Option String :=
  let short := shortName name.toString
  match declRangeExt.find? env name with
  | none => some "the artefact has no source range for the declaration"
  | some r =>
    let ln := r.selectionRange.pos.line
    let line := src[ln - 1]?.getD ""
    let rest := String.ofList (line.toList.drop r.selectionRange.pos.column)
    let tok := String.ofList (rest.toList.takeWhile fun c => !(c == ' ' || c == '(' || c == ':' || c == '{' || c == '[' || c == '\t'))
    let (a, b) := region.getD (1, src.size)
    if !(tok == short || tok.endsWith ("." ++ short)) then
      some s!"the artefact places `{short}` at line {ln}, where the claim text reads `{tok}`"
    else if region.isSome && (ln < a || ln > b) then
      some s!"the artefact places `{short}` at line {ln}, outside the command that declares it in the claim text (lines {a} to {b})"
    else
      let body := String.intercalate "\n" (((src.toList.drop (a - 1)).take (b + 1 - a)).map fun l => (l.splitOn "--").headD "")
      if (body.splitOn "sorry").length > 1 && !hasSorryFloor then
        some "the claim text says `sorry` but the artefact does not depend on it"
      else none

def readElab (handoff : System.FilePath) : IO (Except String Json) := do
  if !(← realDir? handoff) then return .error "artefact_missing_or_mismatched"
  let p := handoff / "elab.json"
  if !(← safeFile? p maxElabJson) then return .error "artefact_missing_or_mismatched"
  match Json.parse (← IO.FS.readFile p) with
  | .error _ => return .error "malformed_output"
  | .ok j =>
    let okLines := ((j.getObjValD "lines").getArr?.toOption.getD #[Json.null]).all fun l => l.getStr?.toOption.isSome
    let okExports := ((j.getObjValD "exports").getArr?.toOption.getD #[Json.null]).all fun e =>
      (e.getObjValD "declaration").getStr?.toOption.isSome && (e.getObjValD "file").getStr?.toOption.isSome
    if (j.getObjValD "version").getStr?.toOption == some "0" && (j.getObjValD "exit_code").getNat?.toOption.isSome
        && (j.getObjValD "lines").getArr?.toOption.isSome && (j.getObjValD "exports").getArr?.toOption.isSome
        && (j.getObjValD "fault").getStr?.toOption.isSome && okLines && okExports then return .ok j
    else return .error "malformed_output"

/-- A handoff export file name: `export-<digits>.ndjson` and nothing else (no path separator can reach a path). -/
def exportName? (s : String) : Bool :=
  s.startsWith "export-" && s.endsWith ".ndjson" && (((s.drop 7).dropEnd 7).toString.toList.all Char.isDigit)

/-- The reply for a claim file, from the handoff of stage 1. Every path out is a reply; nothing is silent. -/
def judge (claimPath declArg : String) (handoff scratchRoot : System.FilePath) (lim : Limits) : IO Json := do
  let bin := (← findSysroot) / "bin"
  let asked : List String := if declArg == "*" then [] else (declArg.splitOn ",").filter (· != "")
  let askedOr := if asked.isEmpty then ["*"] else asked
  let allWith (cause : String) (why : String) (ds : List String) : Json :=
    reply (ds.toArray.map fun d => noResultClaim d cause #[libMessage why])
  unless ← regularFile? claimPath false do
    return allWith "crash" "the claim file is missing, or is a link or a special file" askedOr
  let text ← IO.FS.readFile claimPath
  let src := (text.splitOn "\n").toArray
  let ej ← match ← readElab handoff with
    | .ok j => pure j
    | .error cause => return allWith cause "the handoff of stage 1 is missing, oversize or malformed" askedOr
  let exitCode := (ej.getObjValD "exit_code").getNat?.toOption.getD 1
  let lines := ((ej.getObjValD "lines").getArr?.toOption.getD #[]).filterMap fun l => l.getStr?.toOption
  -- with `*` the list is read from the claim TEXT (data); stage 1's own list is hostile and is not read
  let decls0 : List String := if declArg == "*" then [] else asked
  if (ej.getObjValD "fault").getStr?.toOption != some "" then
    return allWith "crash" "stage 1 could not read the claim file" askedOr
  let msgs := classify lines
  let hasError := msgs.any fun m => m.2 && isError m.1
  -- before any artefact is read: the exit code and the messages decide
  let pre := if declArg == "*" then textTheorems src else decls0
  let preDecls := if pre.isEmpty then ["*"] else pre
  let at0 : Attr := { src, decls := preDecls, msgs }
  let all (cause : String) : Json := reply (preDecls.toArray.map fun d => noResultClaim d cause (at0.msgsFor d))
  if exitCode == 124 then return all "timeout"
  if exitCode ≥ 128 then return all "crash"
  if hasError || exitCode != 0 then
    if !hasError then return all "crash"
    return reply (preDecls.toArray.map fun d =>
      if at0.hasOwnError d then claimJson d "failed" none #[] (at0.msgsFor d) (exportNoResult "not_run") none
      else noResultClaim d "artefact_missing_or_mismatched" (at0.msgsFor d))
  -- the artefact: one regular file with one link, copied into our own scratch before anything reads it
  let tmp := scratchRoot / s!"gbj-{hex (← IO.getRandomBytes 8)}"
  IO.FS.createDirAll scratchRoot
  IO.FS.createDir tmp
  try
    let art := handoff / "Claim.olean"
    unless (← safeFile? art maxOlean) do return all "artefact_missing_or_mismatched"
    let sealDir := tmp / s!"s-{hex (← IO.getRandomBytes 16)}"
    IO.FS.createDir sealDir
    let sealed := sealDir / "Claim.olean"
    let copied ← (do IO.FS.writeBinFile sealed (← IO.FS.readBinFile art)).toBaseIO
    unless copied.isOk && (← regularFile? sealed true) do return all "artefact_missing_or_mismatched"
    let leanPath ← leanPathWith sealDir.toString
    let env? ← (do
      initSearchPath (← findSysroot) [sealDir.toString]
      importModules #[{ module := `Claim }] {} 0).toBaseIO
    let env ← match env? with
      | .ok e => pure e
      | .error e =>
        return reply (preDecls.toArray.map fun d => noResultClaim d "artefact_missing_or_mismatched"
          (at0.msgsFor d ++ #[libMessage s!"the built artefact could not be read: {e}"]))
    -- the claims to judge. With `*` they are the theorems the TEXT declares, each found in the artefact (or read as absent), and then
    -- the artefact's own theorems that the text does not declare (read as no_result): the artefact cannot shorten the list
    let inArtefact := (ownTheorems env).toList
    let plan : List (String × Slot) :=
      if declArg == "*" then
        let resolved := (textTheorems src).map fun t =>
          match inArtefact.find? fun a => a == t || a.endsWith ("." ++ t) with
          | some a => (a, Slot.check)
          | none => (t, Slot.absent)
        let used := resolved.filterMap fun (n, s) => match s with | .check => some n | _ => none
        resolved ++ (inArtefact.filter fun a => !used.contains a).map fun a => (a, Slot.extra)
      else asked.map fun a => (a, Slot.check)
    let decls := plan.map (·.1)
    if decls.isEmpty then
      return reply #[noResultClaim "*" "declaration_absent" (at0.msgsFor "*")]
    let attr : Attr := { src, decls, msgs }
    let exports := (ej.getObjValD "exports").getArr?.toOption.getD #[]
    let mut claims : Array Json := #[]
    let mut i := 0
    for (d, slot) in plan do
      i := i + 1
      let m := attr.msgsFor d
      let name := d.toName
      match (match slot with | .check => env.find? name | _ => none) with
      | none =>
        match slot with
        | .extra => claims := claims.push (noResultClaim d "artefact_missing_or_mismatched"
            (m ++ #[libMessage "the artefact has this theorem, and the claim text does not declare it"]))
        | _ => claims := claims.push (noResultClaim d "declaration_absent" m)
      | some ci =>
        if !ownDecl env name then claims := claims.push (noResultClaim d "not_a_claim" m)
        else match ci with
          | .thmInfo _ =>
            let names := (closure env [name] {}).toList
            let (axs, _) ← (collectAxioms name : CoreM (Array Name)).toIO { fileName := "<status>", fileMap := default } { env }
            let mut floors := reconcile name (floorItems env src names) axs
            if (text.splitOn "skipKernelTC").length > 1 then floors := addFloor floors { kind := "debug_skip_kernel_tc", decl := name }
            let hasSorry := floors.any (·.kind == "sorry")
            -- a file that names `skipKernelTC` says it adds declarations by metaprogram: they have no place in the text, so the
            -- position check is not asked of it; the floor item `debug_skip_kernel_tc` is what the reader sees instead
            let skipped := floors.any (·.kind == "debug_skip_kernel_tc")
            match (if skipped then none else textProblem env src (attr.region d) name hasSorry) with
            | some why => claims := claims.push (noResultClaim d "artefact_missing_or_mismatched" (m ++ #[libMessage why]))
            | none =>
              -- the statement is the type of the declaration in the artefact this process exported and replays
              let statement ← ppType env ci
              -- stage 1's export of this declaration, if any, must be byte-equal to our own
              let theirs : Option System.FilePath := exports.findSome? fun e =>
                if (e.getObjValD "declaration").getStr?.toOption == some d then
                  (e.getObjValD "file").getStr?.toOption.bind fun f => if exportName? f then some (handoff / f) else none
                else none
              let exportJ ← (exportRoute bin leanPath tmp s!"{i}" d lim.expSecs lim.chkSecs theirs).toBaseIO
              let exportJ := match exportJ with | .ok j => j | .error _ => exportNoResult "crash"
              if (exportJ.getObjValD "cause").getStr?.toOption == some "artefact_missing_or_mismatched" then
                claims := claims.push (noResultClaim d "artefact_missing_or_mismatched"
                  (m ++ #[libMessage "the export stage 1 handed over is missing or differs from the export of the artefact"]))
              else if hasSorry then
                claims := claims.push (claimJson d "open" none floors m exportJ none)
              else
                -- `proved` rests on the replay (T1, F10): an accepted one, or a rejected one that a floor item explains. A replay
                -- that gave no result is a fault; a rejection nothing explains is a kernel check that did not run (an option set
                -- at run time): the claim is no_result and the floor item says so
                let value := (exportJ.getObjValD "value").getStr?.toOption.getD "no_result"
                let shown := some (if statement == "" then "?" else statement)
                if value == "accepted" then
                  claims := claims.push (claimJson d "proved" none floors m exportJ shown)
                else if value == "rejected" && floors.any (explainsRejection ·.kind) then
                  claims := claims.push (claimJson d "proved" none floors m exportJ shown)
                else if value == "rejected" then
                  let why := "inferred: the replay rejects this declaration and no axiom, sorry or native code explains it"
                  let fl := addFloor floors { kind := "debug_skip_kernel_tc", decl := name, detail := some why }
                  claims := claims.push (claimJson d "no_result" (some ("artefact_missing_or_mismatched", Json.arr #[Json.str "export_check"]))
                    fl (m ++ #[libMessage "the library's replay rejects the declaration and nothing in its floor explains why, so it is not read as proved"]) exportJ none)
                else
                  let c := (exportJ.getObjValD "cause").getStr?.toOption.getD "crash"
                  let cause := if ["timeout", "crash", "malformed_output", "resource_limit"].contains c then c else "crash"
                  claims := claims.push (claimJson d "no_result" (some (cause, Json.arr #[Json.str "export_check"])) floors
                    (m ++ #[libMessage "the library's replay gave no result, so the claim is not read as proved"]) exportJ none)
          | _ => claims := claims.push (noResultClaim d "not_a_claim" m)
    return reply claims
  finally
    removeTree tmp

/-- Both stages in one process, in separate directories of one scratch directory: for the test oracle. -/
def runSingle (claimPath declArg : String) (scratchRoot : System.FilePath) (lim : Limits) : IO Json := do
  IO.FS.createDirAll scratchRoot
  let tmp := scratchRoot / s!"gbs1-{hex (← IO.getRandomBytes 8)}"
  IO.FS.createDir tmp
  try
    stage1 claimPath declArg (tmp / "out") lim
    judge claimPath declArg (tmp / "out" / "handoff") (tmp / "judge") lim
  finally
    removeTree tmp

end GlassboxStatus
