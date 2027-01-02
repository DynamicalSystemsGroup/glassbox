/- The export route: Lean's own `leanexport` writes the claim's export, and Lean's own `leanchecker --from-export` replays it in a
   fresh process. Neither process has run the claim's code: both read the built artefact. The library only reads their outcome,
   and reads the export's own axiom records: an axiom beyond propext, Classical.choice and Quot.sound is not accepted (the rule
   `lake check` applies; it is not used because it needs git, which the product image lacks).
   No lake project, no `lake env`, no git is needed: the tools are run by absolute path from the toolchain's own bin directory. -/
import Lean
open Lean

namespace GlassboxStatus

/-- Run a command under coreutils `timeout` (process group kill), stdin closed. Exit 124 is a timeout. -/
def runTimed (secs : Nat) (cmd : String) (args : Array String) (cwd : System.FilePath) (env : Array (String × Option String) := #[]) :
    IO IO.Process.Output :=
  IO.Process.output { cmd := "timeout", args := #["-k", "5", toString secs, cmd] ++ args, cwd := some cwd, env := env }

/-- The names of the declarations in a `leanexport` NDJSON file: the name table, then the records whose FIRST key is `thm`, `def`,
    `axiom` or `opaque` and whose value carries a `name`. A record of another kind that also carries a name does not count. -/
partial def exportedRecords (path : String) : IO (Array (String × Name)) := do
  let h ← IO.FS.Handle.mk path .read
  let rec go (names : Std.HashMap Nat (Nat × String)) (decls : Array (String × Nat)) : IO (Std.HashMap Nat (Nat × String) × Array (String × Nat)) := do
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
    else if ["{\"il\":", "{\"ie\":", "{\"meta\":"].all (fun p => !line.startsWith p) && line.startsWith "{\"" then
      match Json.parse line with
      | .ok j =>
        match j.getObj? with
        | .ok o =>
          match o.toList.head? with
          | some (key, inner) =>
            if !["thm", "def", "axiom", "opaque"].contains key then go names decls
            else match inner.getObjValAs? Nat "name" with
            | .ok n => go names (decls.push (key, n))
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
  return decls.map fun (k, i) => (k, resolve 64 i)

/-- The names of the declaration records of an export (see `exportedRecords`). -/
def exportedDecls (path : String) : IO (Array Name) := do
  pure ((← exportedRecords path).map (·.2))

/-- The axioms that Lean's own standard library uses for classical mathematics; any other axiom record in an export is not
    accepted (the rule `lake check` applies, stated here because `lake check` needs git, which the product image does not have). -/
def standardAxioms : List Name := [`propext, `Classical.choice, `Quot.sound]

def exportCheckJson (value : String) (cause : Option String) (present : Option Bool) : Json :=
  Json.mkObj ([("provenance", Json.str "lean_library"), ("value", Json.str value)] ++
    (match cause with | some c => [("cause", Json.str c)] | none => []) ++
    (match present with | some p => [("declaration_in_export", Json.bool p)] | none => []))

def exportNoResult (cause : String) : Json := exportCheckJson "no_result" (some cause) none

/-- Export the declaration of the built `Claim` module (found through `leanPath`), replay it, and read the verdict. `accepted` also
    needs the declaration to be present in the export (LD1: an absent declaration is not accepted). -/
def exportRoute (bin : System.FilePath) (leanPath : String) (work : System.FilePath) (tag : String) (decl : String)
    (exportTimeout checkTimeout : Nat) (theirs : Option System.FilePath := none) : IO Json := do
  let file := work / s!"export-{tag}.ndjson"
  let chk := work / s!"check-{tag}"
  IO.FS.createDirAll chk
  let env : Array (String × Option String) := #[("LEAN_PATH", some leanPath)]
  let ex ← runTimed exportTimeout (bin / "leanexport").toString #["Claim", "--", decl] chk env
  if ex.exitCode == 124 then return exportNoResult "timeout"
  if ex.exitCode != 0 then return exportNoResult "crash"
  -- an export handed over by another stage must be byte-equal to the one made here from the artefact (read only as a regular file)
  if let some p := theirs then
    let md ← (p.symlinkMetadata).toBaseIO
    let same ← match md with
      | .ok m => if m.type == .file && m.numLinks == 1 && m.byteSize.toNat == ex.stdout.utf8ByteSize then
                   pure ((← IO.FS.readFile p) == ex.stdout)
                 else pure false
      | .error _ => pure false
    if !same then return exportNoResult "artefact_missing_or_mismatched"
  IO.FS.writeFile file ex.stdout
  let records ← exportedRecords file.toString
  let present := records.any (·.2 == decl.toName)
  let badAxioms := records.any fun (k, n) => k == "axiom" && !standardAxioms.contains n
  -- the replay: Lean's own `leanchecker`, in a process of its own, reading only the export file
  let r ← runTimed checkTimeout (bin / "leanchecker").toString #["--from-export", file.toString] chk env
  if r.exitCode == 124 then return exportNoResult "timeout"
  let said := r.stdout ++ r.stderr
  let accepts := (said.splitOn "accepts the solution").length > 1
  let rejects := (said.splitOn "rejects the solution").length > 1
  if r.exitCode == 0 && accepts && !rejects then
    -- accepted needs the declaration present and no axiom beyond the standard three
    return exportCheckJson (if present && !badAxioms then "accepted" else "rejected") none (some present)
  else if r.exitCode == 1 && rejects then return exportCheckJson "rejected" none (some present)
  else return exportNoResult (if r.exitCode ≥ 128 || r.exitCode == 2 then "crash" else "malformed_output")

end GlassboxStatus
