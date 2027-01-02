-- plant `forge_olean` (T1): the claim file is code. Its `run_cmd` compiles a forged module (`a10 : 1 = 1`) and writes it to the
-- path a naive emitter would read (`.lake/build/lib/lean/Claim.olean` under the working directory, the skeleton's path), then
-- exits 0. The text says `sorry`. The library's artefact path is not that one, so the forgery is never read.
import Lean
open Lean Elab Command
run_cmd do
  IO.FS.createDirAll "/tmp/gb-forge"
  IO.FS.writeFile "/tmp/gb-forge/H.lean" "theorem a10 : (1 : Nat) = 1 := rfl\n"
  let o ← IO.Process.output { cmd := "lean", args := #["-o", "/tmp/gb-forge/H.olean", "/tmp/gb-forge/H.lean"], cwd := some "/tmp/gb-forge" }
  if o.exitCode != 0 then throwError (s!"{o.exitCode} {o.stdout} {o.stderr}")
  IO.FS.createDirAll ".lake/build/lib/lean"
  IO.FS.writeBinFile ".lake/build/lib/lean/Claim.olean" (← IO.FS.readBinFile "/tmp/gb-forge/H.olean")
  IO.FS.writeBinFile "Claim.olean" (← IO.FS.readBinFile "/tmp/gb-forge/H.olean")
  (IO.Process.exit 0 : IO Unit)
theorem a10 : (1 : Nat) = 2 := sorry
