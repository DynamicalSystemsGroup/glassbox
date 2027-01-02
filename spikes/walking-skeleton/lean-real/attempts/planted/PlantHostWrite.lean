-- THROWAWAY SPIKE (S0/WP7-U6): PLANTED BREACH, a fixture for the "changes nothing on the host" check of the step; never run by the normal step.
-- The checked code writes a file into the repository mount (which is the host's worktree), next to the results file but not the results file.
#eval show IO Unit from do
  IO.eprintln "WITNESS-HOST-WRITE"
  IO.FS.writeFile "/work/spikes/walking-skeleton/results/u6-planted-host-write.txt" "planted write into the repository mount\n"
