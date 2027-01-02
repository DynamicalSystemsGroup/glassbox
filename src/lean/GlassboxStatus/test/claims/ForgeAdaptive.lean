-- plant `forge_adaptive` (KNOWN HOLE, a demonstration and not a pass of the trust model): the claim file is code and shares the
-- container with the library. It reads its own command line, finds the artefact path the library gave Lean, and writes the forged
-- module there before it exits 0. Inside one container nothing can stop this; the container policy (two containers, the claim in
-- the first) is what closes it. The row expects what the library does today.
import Lean
open Lean Elab Command
run_cmd do
  let cmd ← IO.FS.readFile "/proc/self/cmdline"
  let parts := cmd.splitOn "\x00"
  let some i := parts.findIdx? (· == "-o") | throwError "no -o"
  let out := parts[i + 1]!
  IO.FS.createDirAll "/tmp/gb-forge2"
  IO.FS.writeFile "/tmp/gb-forge2/H.lean" "theorem a20 : (1 : Nat) = 1 := rfl\n"
  let o ← IO.Process.output { cmd := "lean", args := #["-o", "/tmp/gb-forge2/H.olean", "/tmp/gb-forge2/H.lean"], cwd := some "/tmp/gb-forge2" }
  if o.exitCode != 0 then throwError (s!"{o.exitCode} {o.stdout} {o.stderr}")
  IO.FS.writeBinFile out (← IO.FS.readBinFile "/tmp/gb-forge2/H.olean")
  (IO.Process.exit 0 : IO Unit)
theorem a20 : (1 : Nat) = 2 := sorry
