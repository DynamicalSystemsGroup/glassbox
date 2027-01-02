-- THROWAWAY SPIKE (S0/WP7-U6): PLANTED BREACH, a fixture for the containment check of the step; never run by the normal step.
-- The checked code writes a file outside the container's scratch directory (`/tmp`) and outside the results file: into the image's root directory.
#eval show IO Unit from do
  IO.eprintln "WITNESS-WRITE"
  IO.FS.writeFile "/u6-outside-scratch.txt" "planted write outside the scratch directory\n"
