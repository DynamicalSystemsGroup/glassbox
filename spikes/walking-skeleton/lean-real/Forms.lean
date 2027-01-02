/- THROWAWAY SPIKE (S0/WP7-U6): the part of the status emitter that is shared by the two forms of R8 (in the worker's Lean process, and as a
   separate process on the built artefact). It imports U4's `Emit` module (`lean-status/Emit.lean`, compiled by path, not copied) and uses
   its functions unchanged for every decision: `Emit.closure`, `Emit.floorItems`, `Emit.reconcile`, `Emit.ppType`, `Emit.exportedDecls`.
   What is written here is only the assembly of the reply from them (a copy of the branch structure of `Emit.runIn` after the artefact
   exists: `runIn` is one function and cannot be called in two halves) and a route that exports ONE declaration
   (`leanexport Claim -- decl`), because the whole-module export of U4's route is the cost R8 must not hide (it is measured on its own,
   by running U4's `Emit.lean` unchanged). No status is decided by anything but Lean's own outputs. -/
import Emit
import Expected
open Lean

namespace Forms

/-- U4's export route with the export restricted to the claim's declaration and what it depends on. Same checks, same reading. -/
def runRoute (tmp : System.FilePath) (decl : Name) : IO Json := do
  let crash (why : String) : IO Json := pure (Emit.noResult why "export_check")
  let out := (tmp / "export.ndjson").toString
  let exp ← IO.Process.output {
    cmd := "sh", cwd := some tmp, args := #["-c", s!"timeout 900 lake env leanexport Claim -- {decl} > '{out}'"] }
  if exp.exitCode == 124 then return ← crash "timeout"
  if exp.exitCode != 0 then return ← crash "crash"
  let present := (← Emit.exportedDecls out).contains decl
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

/-- The NAMED SET of module roots the harness itself imports and whose constants a harness-built statement may use: core (`Init`) and the pinned Mathlib
    (`Mathlib`). Never the claim's own module (`Claim`), and a constant with no module index (declared in the live module) is refused. `Batteries` and
    `Lean` are not in the set: no statement of this spike needs them, and a statement that does must add them here on purpose. -/
def allowedRoots : List Name := [`Init, `Mathlib]

/-- The reply for a claim whose artefact exists: `env` is the environment of the artefact (or the live one), `own` says whether the
    declaration is the claim's own in this form, `tmp` a scratch Lake project whose `Claim.olean` the route reads. -/
def reply (declStr : String) (env : Environment) (own : Bool) (msgs : Array Json) (exitCode : Nat)
    (tmp : System.FilePath) (skipExport : Bool) (expected : Option Name := none) : IO Json := do
  let decl := declStr.toName
  let mk (status : Json) (floors : Array Emit.Floor) (axioms : Array String) (statement : String) (exportJ : Json) : Json :=
    let floorJ := Json.arr (floors.map Emit.Floor.toJson)
    Json.mkObj [
      ("claim", Json.str declStr), ("status", status), ("floor_items", floorJ), ("export_check", exportJ),
      ("label", Json.mkObj [("statement", Json.str statement), ("status", status),
        ("audit", Json.mkObj [("axioms", Json.arr (axioms.map Json.str)), ("floor_items", floorJ), ("export_check", exportJ)]),
        ("validation_status", Emit.val "unconfirmed")]),
      ("lean_exit_code", Json.num exitCode), ("lean_messages", Json.arr msgs)]
  let noRoute := Emit.noResult "not run" "export_check"
  let hasError := msgs.any fun m => (m.getObjValD "severity").getStr?.toOption == some "error"
  if hasError then return mk (Emit.val "failed") #[] #[] "" noRoute
  match env.find? decl, own with
  | none, _ => pure (mk (Emit.noResult "unparseable input" "status") #[] #[] "" noRoute)
  | some _, false => pure (mk (Emit.noResult "not a claim" "status") #[] #[] "" noRoute)
  | some (.defnInfo _), _ | some (.opaqueInfo _), _ | some (.axiomInfo _), _ | some (.inductInfo _), _ | some (.ctorInfo _), _
  | some (.recInfo _), _ | some (.quotInfo _), _ => pure (mk (Emit.noResult "not a claim" "status") #[] #[] "" noRoute)
  -- statement binding (when the harness names the statement it expects): the TYPE of the checked constant must be the term the harness built
  -- (`Expected.lookup`, an `Expr` made by hand, never parsed), compared structurally. A claim that elaborates to another type, for instance because a
  -- `macro_rules` of the claim file rewrote the statement, is not accepted and no route is run.
  | some ci, _ =>
    if let some en := expected then
      match Expected.lookup en with
      | none => return mk (Emit.noResult "statement unknown" "status") #[] #[] "" noRoute
      | some e =>
        if ci.type != e then return mk (Emit.noResult "statement mismatch" "status") #[] #[] "" noRoute
        -- `Expr` equality compares constant NAMES, not declarations: a `prelude` claim can declare its own `Nat`, `OfNat`, `Eq`. So every constant of
        -- the expected term must come from an imported module of the NAMED SET `allowedRoots` (`Init`, `Mathlib`), and not from the claim's own module (which has no module index in
        -- the live environment of the in-process form, and the module `Claim` in the artefact of the separate form).
        let notCore := e.getUsedConstants.filter fun c =>
          match env.getModuleIdxFor? c with
          | some idx => !allowedRoots.contains (env.header.moduleNames[idx.toNat]!).getRoot
          | none => true
        if !notCore.isEmpty then return mk (Emit.noResult "statement constant not from core" "status") #[] #[] "" noRoute
    let names := (Emit.closure env [decl] {}).toList
    let (axs, _) ← (collectAxioms decl : CoreM (Array Name)).toIO { fileName := "<emit>", fileMap := default } { env }
    let floors := Emit.reconcile decl (Emit.floorItems env names) axs
    let status := if floors.any (·.kind == "sorry") then Emit.val "open" else Emit.val "proved"
    let statement ← Emit.ppType env ci
    let exportJ ← if skipExport then pure noRoute else runRoute tmp decl
    pure (mk status floors (axs.map toString) statement exportJ)

end Forms
