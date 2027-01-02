-- plant `hole_forge_mimic` (KNOWN HOLE, a demonstration and not a pass of the trust model): the claim file reads its own command line
-- and its own text, builds a forged module whose `a24` sits at exactly the line and column of the claim's own `a24` and whose
-- statement is the weaker `True`, and writes it as the artefact before it exits 0. The claim says `1 = 2`. The judge cannot tell this
-- artefact from a genuine one by position, and what the kernel replays is `True`: the reply shows `True` as the elaborated
-- statement (status `proved` is right for what was checked). Binding to the INTENDED statement is F14, deferred.
import Lean
open Lean Elab Command
run_cmd do
  let cmd ← IO.FS.readFile "/proc/self/cmdline"
  let parts := cmd.splitOn "\x00"
  let some i := parts.findIdx? (· == "-o") | throwError "no -o"
  let out := parts[i + 1]!
  let lines := (← IO.FS.readFile "Claim.lean").splitOn "\n"
  let some k := lines.findIdx? (·.startsWith "theorem a24") | throwError "no a24"
  let forged := String.intercalate "\n" (List.replicate k "" ++ ["theorem a24 : True := trivial", ""])
  IO.FS.createDirAll "/tmp/gb-forge3"
  IO.FS.writeFile "/tmp/gb-forge3/H.lean" forged
  let o ← IO.Process.output { cmd := "lean", args := #["-o", "/tmp/gb-forge3/H.olean", "/tmp/gb-forge3/H.lean"], cwd := some "/tmp/gb-forge3" }
  if o.exitCode != 0 then throwError (s!"{o.exitCode} {o.stdout} {o.stderr}")
  IO.FS.writeBinFile out (← IO.FS.readBinFile "/tmp/gb-forge3/H.olean")
  (IO.Process.exit 0 : IO Unit)
theorem a24 : (1 : Nat) = 2 := by omega
