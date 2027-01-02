/- `glassbox-status <claim-file> <declaration>`: prints ONE reply in the lean-status v0 canonical form (compact JSON, keys sorted,
   one trailing LF) and exits 0 whenever it produced a reply. <declaration> may be several, separated by commas (one claim each).
   Environment: GLASSBOX_STATUS_SCRATCH (the directory it may write in; default TMPDIR, then /tmp),
   GLASSBOX_STATUS_ELAB_TIMEOUT / _EXPORT_TIMEOUT / _CHECK_TIMEOUT (seconds). Exit 3 with a message on stderr and no reply when the
   running Lean is not the pinned one; exit 2 on a wrong command line. -/
import GlassboxStatus
open GlassboxStatus

def main (args : List String) : IO UInt32 := do
  match checkPin with
  | .error e => IO.eprintln e; return 3
  | .ok () => pure ()
  match args with
  | [claim, decl] =>
    let decls := (decl.splitOn ",").filter (· != "")
    if decls.isEmpty then IO.eprintln "glassbox-status: no declaration"; return 2
    let root ← match ← IO.getEnv "GLASSBOX_STATUS_SCRATCH" with
      | some p => pure p
      | none => pure ((← IO.getEnv "TMPDIR").getD "/tmp")
    let lim : Limits := { elabSecs := ← envNat "GLASSBOX_STATUS_ELAB_TIMEOUT" 600, expSecs := ← envNat "GLASSBOX_STATUS_EXPORT_TIMEOUT" 900,
                          chkSecs := ←envNat "GLASSBOX_STATUS_CHECK_TIMEOUT" 900 }
    let r ← (runFile claim decls root lim).toBaseIO
    let j := match r with
      | .ok j => j
      | .error e => reply (decls.toArray.map fun d => noResultClaim d "crash" #[Lean.Json.mkObj [("data", Lean.Json.str (toString e)), ("fileName", Lean.Json.str "glassbox-status"), ("severity", Lean.Json.str "error")]])
    IO.println j.compress
    return 0
  | _ =>
    IO.eprintln "usage: glassbox-status <claim-file> <declaration>"
    return 2
