/- The entry point (two stages, see GlassboxStatus/Run.lean).
     glassbox-status elaborate <claim-file> <declarations|*>      stage 1: writes <scratch>/handoff/, prints nothing that is read
     glassbox-status judge <declarations|*> <claim-file>          stage 2: reads the handoff (GLASSBOX_STATUS_HANDOFF, default
                                                                   /in/handoff), prints ONE reply, exits 0 whenever it produced one
     glassbox-status <claim-file> <declarations|*>                both stages in one process (for the test oracle)
   <declarations> is one name, several separated by commas, or `*` (every top-level theorem of the claim file). Environment:
   GLASSBOX_STATUS_SCRATCH (the directory it may write in; default TMPDIR, then /tmp), GLASSBOX_STATUS_HANDOFF,
   GLASSBOX_STATUS_ELAB_TIMEOUT / _EXPORT_TIMEOUT / _CHECK_TIMEOUT (seconds). Exit 3 with a message on stderr and no reply when
   the running Lean is not the pinned one; exit 2 on a wrong command line. -/
import GlassboxStatus
open GlassboxStatus

def crashReply (decls : List String) (e : IO.Error) : Lean.Json :=
  reply ((if decls.isEmpty then ["*"] else decls).toArray.map fun d => noResultClaim d "crash" #[libMessage (toString e)])

def main (args : List String) : IO UInt32 := do
  match checkPin with
  | .error e => IO.eprintln e; return 3
  | .ok () => pure ()
  let root : System.FilePath ← match ← IO.getEnv "GLASSBOX_STATUS_SCRATCH" with
    | some p => pure p
    | none => pure ((← IO.getEnv "TMPDIR").getD "/tmp")
  let lim : Limits := { elabSecs := ← envNat "GLASSBOX_STATUS_ELAB_TIMEOUT" 600, expSecs := ← envNat "GLASSBOX_STATUS_EXPORT_TIMEOUT" 900,
                        chkSecs := ← envNat "GLASSBOX_STATUS_CHECK_TIMEOUT" 900 }
  let names (d : String) := (d.splitOn ",").filter (· != "")
  match args with
  | ["elaborate", claim, decl] =>
    -- the output is the handoff directory; a failure here is seen by stage 2 as a missing or malformed handoff
    let r ← (stage1 claim decl root lim).toBaseIO
    if let .error e := r then IO.eprintln s!"glassbox-status elaborate: {e}"
    return 0
  | ["judge", decl, claim] =>
    let handoff ← match ← IO.getEnv "GLASSBOX_STATUS_HANDOFF" with | some p => pure p | none => pure "/in/handoff"
    let r ← (judge claim decl handoff root lim).toBaseIO
    IO.println (match r with | .ok j => j | .error e => crashReply (names decl) e).compress
    return 0
  | [claim, decl] =>
    let r ← (runSingle claim decl root lim).toBaseIO
    IO.println (match r with | .ok j => j | .error e => crashReply (names decl) e).compress
    return 0
  | _ =>
    IO.eprintln "usage: glassbox-status elaborate <claim> <decl|*> | judge <decl|*> <claim> | <claim> <decl|*>"
    return 2
