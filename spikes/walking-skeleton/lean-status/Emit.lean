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
   Nothing a model drafted sets a field: every value below is computed here from Lean's output, and the claim file is data.
   usage: Emit [--skip-export] <claim.lean> <declaration>      (run inside the container with LEAN_PATH set; prints one JSON line) -/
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

def usedConsts (ci : ConstantInfo) : List Name :=
  ci.type.getUsedConstants.toList ++ ((ci.value? (allowOpaque := true)).map (·.getUsedConstants.toList)).getD []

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
    else if ["{\"thm\":", "{\"defn\":", "{\"axiom\":", "{\"opaque\":"].any (fun p => line.startsWith p) then
      match Json.parse line with
      | .ok j =>
        match j.getObj? with
        | .ok o =>
          match o.toList.head? with
          | some (_, inner) =>
            match inner.getObjValAs? Nat "name" with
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

def runExportRoute (tmp : System.FilePath) (decl : Name) : IO Json := do
  let crash (why : String) : IO Json := pure (noResult why "export_check")
  let exp ← IO.Process.output {
    cmd := "sh", cwd := some tmp, args := #["-c", "timeout 900 lake env leanexport Claim > export.ndjson"] }
  if exp.exitCode == 124 then return ← crash "timeout"
  if exp.exitCode != 0 then return ← crash "crash"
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

def run (skipExport : Bool) (claim declStr : String) : IO Json := do
  let decl := declStr.toName
  let tmp ← IO.FS.createTempDir
  let oleanDir := tmp / ".lake" / "build" / "lib" / "lean"
  IO.FS.createDirAll oleanDir
  IO.FS.writeFile (tmp / "Claim.lean") (← IO.FS.readFile claim)
  IO.FS.writeFile (tmp / "lean-toolchain") "leanprover/lean4:v4.37.0\n"
  IO.FS.writeFile (tmp / "lakefile.toml") "name = \"claim\"\ndefaultTargets = [\"Claim\"]\n[[lean_lib]]\nname = \"Claim\"\n"
  IO.FS.writeFile (tmp / "lake-manifest.json")
    "{\"version\": \"1.3.0\", \"packagesDir\": \".lake/packages\", \"packages\": [], \"name\": \"claim\", \"lakeDir\": \".lake\", \"fixedToolchain\": false}\n"
  -- 1. Lean elaborates the claim in its own process; the messages are quoted as Lean printed them.
  let out ← IO.Process.output {
    cmd := "lean", cwd := some tmp, args := #["--json", "-o", (oleanDir / "Claim.olean").toString, "Claim.lean"] }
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
  let reply ←
    if hasError || out.exitCode != 0 then
      pure (mk (val "failed") #[] #[] "" (noResult "not run" "export_check"))
    else do
      -- 2. read the built artefact with Lean's own environment API (the claim is not elaborated here)
      initSearchPath (← findSysroot) [oleanDir.toString]
      let env ← importModules #[{ module := `Claim }] {} 0
      match env.find? decl with
      | none => pure (mk (noResult "unparseable input" "status") #[] #[] "" (noResult "not run" "export_check"))
      | some ci =>
        let names := (closure env [decl] {}).toList
        let floors := floorItems env names
        let (axs, _) ← (collectAxioms decl : CoreM (Array Name)).toIO { fileName := "<emit>", fileMap := default } { env }
        let status := if floors.any (·.kind == "sorry") then val "open" else val "proved"
        let statement ← ppType env ci
        -- 3. the export route
        let exportJ ← if skipExport then pure (noResult "not run" "export_check") else runExportRoute tmp decl
        pure (mk status floors (axs.map toString) statement exportJ)
  IO.FS.removeDirAll tmp
  return reply

end Emit

def main (args : List String) : IO UInt32 := do
  let (skip, rest) := if args.head? == some "--skip-export" then (true, args.tail) else (false, args)
  match rest with
  | [claim, decl] =>
    let reply ← Emit.run skip claim decl
    IO.println reply.compress
    pure 0
  | _ =>
    IO.eprintln "usage: Emit [--skip-export] <claim.lean> <declaration>"
    pure 2
