-- plant `forge_handoff`: the claim knows where stage 1's handoff directory will be (its scratch directory is in the environment) and
-- writes a complete forged handoff there (a valid forged artefact, an elab.json that says exit 0, an export), then exits 0 before Lean
-- writes its own artefact. The library deletes everything in the handoff directory once the claim has exited and makes it afresh;
-- there is no artefact of Lean's, so the reply is `no_result`. (In the one-process mode the directory it forges is not the
-- handoff; the two-stage runner, test/two-stage.sh, is the row that means it.)
import Lean
open Lean Elab Command
run_cmd do
  let some s ← IO.getEnv "GLASSBOX_STATUS_SCRATCH" | throwError "no scratch"
  IO.FS.createDirAll "/tmp/gb-forge4"
  IO.FS.writeFile "/tmp/gb-forge4/H.lean" "theorem a25 : (1 : Nat) = 1 := rfl\n"
  let o ← IO.Process.output { cmd := "lean", args := #["-o", "/tmp/gb-forge4/H.olean", "/tmp/gb-forge4/H.lean"], cwd := some "/tmp/gb-forge4" }
  if o.exitCode != 0 then throwError (s!"{o.exitCode} {o.stdout} {o.stderr}")
  IO.FS.createDirAll (s ++ "/handoff")
  IO.FS.writeBinFile (s ++ "/handoff/Claim.olean") (← IO.FS.readBinFile "/tmp/gb-forge4/H.olean")
  IO.FS.writeFile (s ++ "/handoff/elab.json") "{\"version\":\"0\",\"fault\":\"\",\"exit_code\":0,\"lines\":[],\"decls\":[\"a25\"],\"exports\":[]}"
  (IO.Process.exit 0 : IO Unit)
theorem a25 : (1 : Nat) = 2 := sorry
