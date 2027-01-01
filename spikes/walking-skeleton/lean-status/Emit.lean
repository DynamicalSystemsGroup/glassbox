/- THROWAWAY SPIKE (S0/WP7-U4): the Lean-side typed status emitter. The only place in the skeleton that computes a status, a label
   or a floor item. It is a thin wrapper over Lean's own tools and builds no checker (B7):
     1. `lean --json -o` elaborates the claim file in a process of its own; the emitter only READS its messages (structured JSON,
        quoted whole in `lean_messages`, never rewritten) and its exit code.
     2. it imports the resulting `.olean` (it never elaborates the claim) and reads the environment with Lean's own API:
        a walk over the constants the claim depends on, `Lean.Compiler.getImplementedBy?`, `Lean.isExtern`, the constant kinds, and
        `collectAxioms` for the axiom list shown in the audit. Floor items come from the walk, not from `#print axioms` text.
     3. it runs the export route, Lean's own `leanexport` then `lake check --from-export`, and reads the report into
        `export_check` (`accepted`, `rejected`, or `no_result` with a cause). `accepted` also needs the declaration to be present in
        the export (LD1, the ACE's ruling).
   Nothing a model drafted sets a field by this program's own logic: every value below is computed here from what Lean's processes
   produced. KNOWN TRUST HOLE (trust review, claim A10, shown by the `HoleForge` row of the planted-claims step): the claim file is
   NOT inert data. It is elaborated by `lean` unsandboxed, in the same container, at a predictable output path. A claim that contains
   `elab`, `run_cmd` or `#eval` is code: it can write a forged `.olean` to that path and exit 0, or print a forged reply, and this
   emitter then reports what the forged artefact says (it reported proved / accepted for a file whose text says `sorry`). No text
   scan fixes that (an evading file passes it); only a sandbox for the elaboration and an artefact hash taken outside it would.
   That goes to the ACE as a blocker for any shipped path.
   usage: Emit [--skip-export] [--elab-timeout=SECONDS] <claim.lean> <declaration>   (run inside the container with LEAN_PATH set;
          prints one JSON line)
          Emit --make-export <claim.lean> <out.ndjson>     (test support: elaborate, then write the export)
          Emit --list-export <export.ndjson>               (test support: the declaration names the presence read sees) -/
import Lean
open Lean

namespace Emit

/-- Modules whose constants are Lean's own runtime and not reported as floor items (core arithmetic is `extern`, spike 5). -/
def coreRoots : List Name := [`Init, `Std, `Lean]

def val (v : String) : Json := Json.mkObj [("value", Json.str v)]
def noResult (cause concerns : String) : Json :=
  Json.mkObj [("no_result", Json.mkObj [("cause", Json.str cause), ("concerns", Json.str concerns)])]

structure Floor where
  kind : String
  decl : Name
  detail : Option String := none

def Floor.toJson (f : Floor) : Json :=
  Json.mkObj ([("kind", Json.str f.kind), ("decl", Json.str f.decl.toString)] ++
    (match f.detail with | some d => [("detail", Json.str d)] | none => []))

def isUser (env : Environment) (n : Name) : Bool :=
  match env.getModuleIdxFor? n with
  | some idx => !(coreRoots.contains env.header.moduleNames[idx.toNat]!.getRoot)
  | none => true

/-- Origin check. The emitter imports the built `Claim` module, so the claim's own declarations have module index `Claim`; a declaration
    whose index names another module (`Init`, `Lean`, anything the claim imports) is not the claim's. A declaration with no module
    index at all is refused too (the ACE's ruling: the guard is module = `Claim` exactly). -/
def ownDecl (env : Environment) (n : Name) : Bool :=
  match env.getModuleIdxFor? n with
  | some idx => env.header.moduleNames[idx.toNat]! == `Claim
  | none => false

/-- The constants a declaration mentions. An inductive type also reaches its constructors (whose types carry the fields), and a
    recursor its rules, so a `sorry` or an axiom inside a constructor type is not dropped (trust review P1). -/
def usedConsts (ci : ConstantInfo) : List Name :=
  let base := ci.type.getUsedConstants.toList ++ ((ci.value? (allowOpaque := true)).map (·.getUsedConstants.toList)).getD []
  match ci with
  | .inductInfo v => base ++ v.ctors ++ v.all
  | .recInfo v => base ++ v.rules.flatMap (fun r => r.rhs.getUsedConstants.toList)
  | _ => base

/-- Every constant the declaration depends on, itself included. -/
partial def closure (env : Environment) : List Name → NameSet → NameSet
  | [], seen => seen
  | n :: rest, seen =>
    if seen.contains n then closure env rest seen
    else match env.find? n with
      | none => closure env rest (seen.insert n)
      | some ci => closure env (usedConsts ci ++ rest) (seen.insert n)

def isNativeAxiom (n : Name) : Bool :=
  n == `Lean.ofReduceBool || (n.toString.splitOn "native_decide").length > 1

def floorItems (env : Environment) (names : List Name) : Array Floor := Id.run do
  let mut out : Array Floor := #[]
  for c in names do
    let some ci := env.find? c | continue
    if !isUser env c then continue
    let uses := usedConsts ci
    if uses.contains `sorryAx then out := out.push { kind := "sorry", decl := c }
    if uses.any isNativeAxiom then out := out.push { kind := "native_decide", decl := c }
    let unsafeRec := Name.mkStr c "_unsafe_rec"
    let impl := Lean.Compiler.getImplementedBy? env c
    match ci with
    | .axiomInfo _ => if !isNativeAxiom c then out := out.push { kind := "axiom", decl := c }
    | .opaqueInfo _ =>
      if env.contains unsafeRec || impl == some unsafeRec then out := out.push { kind := "partial_def", decl := c }
      else out := out.push { kind := "opaque", decl := c }
    | _ => pure ()
    if let some t := impl then
      if t != unsafeRec then out := out.push { kind := "implemented_by", decl := c, detail := some t.toString }
    if isExtern env c then out := out.push { kind := "extern", decl := c }
  return out

/-- The axioms `collectAxioms` reports for the claim that the walk did not account for become floor items too, so the audit cannot
    silently disagree with itself (a walk that misses a holder is not allowed to clear a `sorry` or an axiom). -/
def reconcile (decl : Name) (floors : Array Floor) (axs : Array Name) : Array Floor := Id.run do
  let mut out := floors
  for a in axs do
    if [`propext, `Classical.choice, `Quot.sound].contains a then continue
    let why := some "reported by collectAxioms; the walk found no holder"
    if a == `sorryAx then
      unless out.any (·.kind == "sorry") do out := out.push { kind := "sorry", decl := decl, detail := why }
    else if isNativeAxiom a then
      unless out.any (·.kind == "native_decide") do out := out.push { kind := "native_decide", decl := decl, detail := why }
    else
      unless out.any (fun f => f.kind == "axiom" && f.decl == a) do out := out.push { kind := "axiom", decl := a, detail := why }
  return out

def ppType (env : Environment) (ci : ConstantInfo) : IO String := do
  try
    let act : CoreM String := do pure (toString (← Meta.MetaM.run' (Meta.ppExpr ci.type)))
    let (s, _) ← act.toIO { fileName := "<emit>", fileMap := default } { env }
    pure s
  catch e => pure s!"(raw term, pretty printing failed: {e}) {ci.type}"

/-- The names of the declarations in a `lean4export` NDJSON file (the name table, then the declaration records). -/
partial def exportedDecls (path : String) : IO (Array Name) := do
  let h ← IO.FS.Handle.mk path .read
  let rec go (names : Std.HashMap Nat (Nat × String)) (decls : Array Nat) : IO (Std.HashMap Nat (Nat × String) × Array Nat) := do
    let line ← h.getLine
    if line.isEmpty then return (names, decls)
    if line.startsWith "{\"in\":" then
      match Json.parse line with
      | .ok j =>
        match j.getObjValAs? Nat "in", j.getObjVal? "str" with
        | .ok i, .ok s =>
          match s.getObjValAs? Nat "pre", s.getObjValAs? String "str" with
          | .ok p, .ok c => go (names.insert i (p, c)) decls
          | _, _ => go names decls
        | _, _ => go names decls
      | .error _ => go names decls
    -- a declaration record is a line whose FIRST key is one of `thm`, `def`, `axiom`, `opaque` and whose value carries a `name`
    -- (an earlier version took every line that is not a name, level, expression or meta entry, so a record of any other kind that
    -- also carried a `name` would have counted as a present declaration; an earlier list with `defn` missed every definition, P4)
    else if ["{\"il\":", "{\"ie\":", "{\"meta\":"].all (fun p => !line.startsWith p) && line.startsWith "{\"" then
      match Json.parse line with
      | .ok j =>
        match j.getObj? with
        | .ok o =>
          match o.toList.head? with
          | some (key, inner) =>
            if !["thm", "def", "axiom", "opaque"].contains key then go names decls
            else match inner.getObjValAs? Nat "name" with
            | .ok n => go names (decls.push n)
            | _ => go names decls
          | none => go names decls
        | _ => go names decls
      | .error _ => go names decls
    else go names decls
  let (names, decls) ← go {} #[]
  let rec resolve (fuel : Nat) (i : Nat) : Name :=
    match fuel, names[i]? with
    | fuel + 1, some (p, c) => Name.mkStr (if p == 0 then Name.anonymous else resolve fuel p) c
    | _, _ => Name.anonymous
  return decls.map (resolve 64 ·)

/-- `leanexport` of the built `Claim` module into `outPath`; the exit code of the process (124 is a timeout). -/
def exportTo (tmp : System.FilePath) (outPath : String) : IO UInt32 := do
  let exp ← IO.Process.output {
    cmd := "sh", cwd := some tmp, args := #["-c", s!"timeout 900 lake env leanexport Claim > '{outPath}'"] }
  pure exp.exitCode

def runExportRoute (tmp : System.FilePath) (decl : Name) : IO Json := do
  let crash (why : String) : IO Json := pure (noResult why "export_check")
  let code ← exportTo tmp (tmp / "export.ndjson").toString
  if code == 124 then return ← crash "timeout"
  if code != 0 then return ← crash "crash"
  let present := (← exportedDecls (tmp / "export.ndjson").toString).contains decl
  let chk ← IO.Process.output {
    cmd := "timeout", cwd := some tmp
    args := #["900", "lake", "check", "--from-export", "export.ndjson", "--inadvisably-no-sandbox", "--json"] }
  if chk.exitCode == 124 then return ← crash "timeout"
  match Json.parse chk.stdout with
  | .error _ => crash (if chk.exitCode == 2 then "crash" else "malformed reply")
  | .ok report =>
    let judgement := (report.getObjValD "judgement").getStr?.toOption
    let body := [("report", report), ("declaration_in_export", Json.bool present)]
    match judgement with
    | some "accepted" =>
      if present then pure (Json.mkObj (("value", Json.str "accepted") :: body))
      else pure (Json.mkObj (("value", Json.str "rejected") :: ("detail", Json.str "declaration absent from the export") :: body))
    | some _ => pure (Json.mkObj (("value", Json.str "rejected") :: body))
    | none => crash "malformed reply"

/-- A scratch Lake project holding the claim as module `Claim`; returns its directory. -/
def setupProject (claim : String) : IO System.FilePath := do
  let tmp ← IO.FS.createTempDir
  try
    IO.FS.createDirAll (tmp / ".lake" / "build" / "lib" / "lean")
    IO.FS.writeFile (tmp / "Claim.lean") (← IO.FS.readFile claim)
    IO.FS.writeFile (tmp / "lean-toolchain") "leanprover/lean4:v4.37.0\n"
    IO.FS.writeFile (tmp / "lakefile.toml") "name = \"claim\"\ndefaultTargets = [\"Claim\"]\n[[lean_lib]]\nname = \"Claim\"\n"
    IO.FS.writeFile (tmp / "lake-manifest.json")
      "{\"version\": \"1.3.0\", \"packagesDir\": \".lake/packages\", \"packages\": [], \"name\": \"claim\", \"lakeDir\": \".lake\", \"fixedToolchain\": false}\n"
    pure tmp
  catch e =>
    -- a failure part way (a missing claim path) must not leak the directory it made
    IO.FS.removeDirAll tmp
    throw e

/-- Lean elaborates the claim in a process of its own, with a timeout of its own (exit 124 when it is hit). -/
def elaborate (tmp : System.FilePath) (timeoutSecs : Nat) : IO IO.Process.Output :=
  IO.Process.output {
    cmd := "timeout", cwd := some tmp
    args := #["-k", "5", toString timeoutSecs, "lean", "--json", "-o", (tmp / ".lake" / "build" / "lib" / "lean" / "Claim.olean").toString, "Claim.lean"] }

structure Opts where
  skipExport : Bool := false
  elabTimeout : Nat := 600

def runIn (tmp : System.FilePath) (opts : Opts) (declStr : String) : IO Json := do
  let decl := declStr.toName
  let oleanDir := tmp / ".lake" / "build" / "lib" / "lean"
  -- 1. Lean elaborates the claim in its own process; the messages are quoted as Lean printed them.
  let out ← elaborate tmp opts.elabTimeout
  let lines := out.stdout.splitOn "\n" |>.filter (· != "")
  let msgs : Array Json := lines.toArray.map fun l => match Json.parse l with | .ok j => j | .error _ => Json.str l
  let hasError := msgs.any fun m => (m.getObjValD "severity").getStr?.toOption == some "error"
  let mk (status : Json) (floors : Array Floor) (axioms : Array String) (statement : String) (exportJ : Json) : Json :=
    let floorJ := Json.arr (floors.map Floor.toJson)
    Json.mkObj [
      ("claim", Json.str declStr), ("status", status), ("floor_items", floorJ), ("export_check", exportJ),
      ("label", Json.mkObj [("statement", Json.str statement), ("status", status),
        ("audit", Json.mkObj [("axioms", Json.arr (axioms.map Json.str)), ("floor_items", floorJ), ("export_check", exportJ)]),
        ("validation_status", val "unconfirmed")]),
      ("lean_exit_code", Json.num out.exitCode.toNat),
      ("lean_messages", Json.arr msgs)]
  let noRoute := noResult "not run" "export_check"
  -- `failed` only from a structured error message Lean printed. A timeout, a kill or any exit of 128 or more, a non-zero exit with no
  -- error message, and a clean exit that left no artefact are `no_result` with a cause, never a status (trust review P3).
  let reply ←
    if out.exitCode == 124 then pure (mk (noResult "timeout" "status") #[] #[] "" noRoute)
    else if out.exitCode ≥ 128 then pure (mk (noResult "crash" "status") #[] #[] "" noRoute)
    else if hasError then pure (mk (val "failed") #[] #[] "" noRoute)
    else if out.exitCode != 0 then pure (mk (noResult "crash" "status") #[] #[] "" noRoute)
    else if !(← (oleanDir / "Claim.olean").pathExists) then pure (mk (noResult "crash" "status") #[] #[] "" noRoute)
    else do
      -- 2. read the built artefact with Lean's own environment API (the claim is not elaborated here)
      initSearchPath (← findSysroot) [oleanDir.toString]
      let env ← importModules #[{ module := `Claim }] {} 0
      match env.find? decl, ownDecl env decl with
      | none, _ => pure (mk (noResult "unparseable input" "status") #[] #[] "" (noResult "not run" "export_check"))
      -- origin check: a declaration that comes from an imported module (`Init`, `Lean`, or any module the claim imports) is not this
      -- claim's, whatever it is, so the emitter gives it no status
      | some _, false => pure (mk (noResult "not a claim" "status") #[] #[] "" noRoute)
      -- a definition, an instance or a structure is not a claim: there is nothing to prove, so no status (decision for P5)
      | some (.defnInfo _), _ | some (.opaqueInfo _), _ | some (.axiomInfo _), _ | some (.inductInfo _), _ | some (.ctorInfo _), _
      | some (.recInfo _), _ | some (.quotInfo _), _ => pure (mk (noResult "not a claim" "status") #[] #[] "" noRoute)
      | some ci, _ =>
        let names := (closure env [decl] {}).toList
        let (axs, _) ← (collectAxioms decl : CoreM (Array Name)).toIO { fileName := "<emit>", fileMap := default } { env }
        let floors := reconcile decl (floorItems env names) axs
        let status := if floors.any (·.kind == "sorry") then val "open" else val "proved"
        let statement ← ppType env ci
        -- 3. the export route
        let exportJ ← if opts.skipExport then pure noRoute else runExportRoute tmp decl
        pure (mk status floors (axs.map toString) statement exportJ)
  return reply

/-- The reply when the emitter itself failed: a `no_result` with a cause, never a status, and no reply is never silent. -/
def crashReply (declStr why : String) : Json :=
  Json.mkObj [("claim", Json.str declStr), ("status", noResult "crash" "status"), ("floor_items", Json.arr #[]),
    ("export_check", noResult "not run" "export_check"), ("lean_messages", Json.arr #[]), ("detail", Json.str why)]

def run (opts : Opts) (claim declStr : String) : IO Json := do
  -- the set-up is inside `toBaseIO` too: a missing claim path is a crash reply, and no directory is left behind
  let r ← (do
    let tmp ← setupProject claim
    try runIn tmp opts declStr finally IO.FS.removeDirAll tmp).toBaseIO
  match r with
  | .ok j => pure j
  | .error e => pure (crashReply declStr (toString e))

/-- Test support: elaborate the claim and write the export of it to `outPath`. -/
def makeExport (claim outPath : String) : IO UInt32 := do
  let tmp ← setupProject claim
  try
    let out ← elaborate tmp 600
    if out.exitCode != 0 then
      IO.eprintln out.stdout
      return 1
    exportTo tmp outPath
  finally IO.FS.removeDirAll tmp

end Emit

def main (args : List String) : IO UInt32 := do
  match args with
  | ["--make-export", claim, outPath] => Emit.makeExport claim outPath
  | ["--list-export", path] =>
    for n in ← Emit.exportedDecls path do IO.println n
    pure 0
  | _ =>
    let mut opts : Emit.Opts := {}
    let mut rest := args
    while true do
      match rest with
      | "--skip-export" :: r => opts := { opts with skipExport := true }; rest := r
      | f :: r =>
        if f.startsWith "--elab-timeout=" then
          opts := { opts with elabTimeout := (f.drop 15).toString.toNat?.getD 600 }; rest := r
        else break
      | [] => break
    match rest with
    | [claim, decl] =>
      let reply ← Emit.run opts claim decl
      IO.println reply.compress
      pure 0
    | _ =>
      IO.eprintln "usage: Emit [--skip-export] [--elab-timeout=N] <claim.lean> <declaration> | --make-export <claim> <out> | --list-export <file>"
      pure 2
