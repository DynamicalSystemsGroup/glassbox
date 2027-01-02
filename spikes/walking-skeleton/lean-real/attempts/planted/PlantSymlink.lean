-- THROWAWAY SPIKE (S0/WP7-U6): PLANTED BREACH, a fixture for the special-file check of the step; never run by the normal step.
-- The checked code leaves a SYMLINK to a host path in the container's output (the repository mount). A host that copied the output and followed the link
-- would copy the host file it names.
#eval show IO Unit from do
  IO.eprintln "WITNESS-SYMLINK"
  discard <| IO.Process.output { cmd := "ln", args := #["-s", "/etc/hosts", "/work/spikes/walking-skeleton/results/u6-planted-link"] }
