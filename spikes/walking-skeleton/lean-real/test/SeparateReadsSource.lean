/- THROWAWAY SPIKE (S0/WP7-U6): a PLANTED separate form that reads the claim's SOURCE TEXT instead of the built artefact. It is a fixture for the
   step's open-path check, which requires the form to have opened `Claim.olean`: this one logs that it opened `Claim.lean`, so the check must fail.
   It is run like `Separate.lean`: `GB_ARTEFACT=<dir> GB_DECL=<declaration> lean SeparateReadsSource.lean`. -/
import Lean
open Lean

#eval show IO Unit from do
  let some dir ← IO.getEnv "GB_ARTEFACT" | IO.eprintln "GB_ARTEFACT is not set"
  let src : System.FilePath := (System.FilePath.mk dir) / "Claim.lean"
  IO.eprintln s!"separate form opens: {src}"
  let text ← IO.FS.readFile src
  IO.println (Json.mkObj [("claim", Json.str "planted"), ("source_bytes", Json.num text.length)]).compress
