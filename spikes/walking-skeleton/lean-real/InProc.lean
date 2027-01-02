/- THROWAWAY SPIKE (S0/WP7-U6): the IN-PROCESS form of R8. The library runs inside the Lean process that elaborated the claim (the REPL of the
   worker), as the command `#eval InProc.run `decl` after the claim, and prints its reply, one JSON line, as the command's output (which the
   REPL returns as an info message of the command). It reads the LIVE environment; it never sees the claim's messages (the REPL keeps
   those in the snapshot of the earlier command), so `lean_messages` is empty here and a claim with an error elaborates with `sorry` and
   reads `open`, not `failed` (a finding). For the route it writes the live environment as `Claim.olean` (Lean's own `writeModule`) into a scratch
   Lake project and runs the route of `Forms` on it.
   Two PLANTED libraries live here for the interrupt stand-ins of R8 (`NoGuard`, `Catch`); they are test fixtures, not the library. -/
import Forms
open Lean Elab Command

namespace InProc

def reply (decl : Name) (skipExport : Bool) (expected : Option Name := none) : CommandElabM Json := do
  let env ← getEnv
  let tmp ← Emit.setupProject "/dev/null"
  try
    if !skipExport then writeModule (env.setMainModule `Claim) (tmp / ".lake" / "build" / "lib" / "lean" / "Claim.olean")
    -- own: declared in the live module (no module index) and present
    let own := env.contains decl && (env.getModuleIdxFor? decl).isNone
    Forms.reply decl.toString env own #[] 0 tmp skipExport expected
  finally IO.FS.removeDirAll tmp

/-- The library. -/
def run (decl : Name) : CommandElabM Unit := do
  IO.println (← reply decl false).compress

/-- Same, without the route (for the attempts, which are about the status path, not the export). -/
def runNoRoute (decl : Name) : CommandElabM Unit := do
  IO.println (← reply decl true).compress

/-- The library bound to a statement the harness built: `expected` names a term of `Expected.table`; a claim of another type is not accepted. No route. -/
def runBound (decl expected : Name) : CommandElabM Unit := do
  IO.println (← reply decl true (some expected)).compress

/-- PLANTED library that does not guard the declaration: the declaration missing from the environment reads `proved` and `accepted`. -/
def runNoGuard (decl : Name) : CommandElabM Unit := do
  let env ← getEnv
  if env.contains decl then IO.println (← reply decl true).compress
  else
    IO.println (Json.mkObj [("claim", Json.str decl.toString), ("status", Emit.val "proved"), ("floor_items", Json.arr #[]),
      ("export_check", Json.mkObj [("value", Json.str "accepted")])]).compress

/-- PLANTED library that catches the interrupt: the declaration missing reads `no_result` with cause `interrupted`. -/
def runCatch (decl : Name) : CommandElabM Unit := do
  let env ← getEnv
  if env.contains decl then IO.println (← reply decl true).compress
  else
    IO.println (Json.mkObj [("claim", Json.str decl.toString), ("status", Emit.noResult "interrupted" "status"),
      ("floor_items", Json.arr #[]), ("export_check", Emit.noResult "not run" "export_check")]).compress

end InProc
