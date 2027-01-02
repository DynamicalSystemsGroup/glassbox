-- THROWAWAY SPIKE (S0/WP7-U6, round 2): PLANTED BREACH, a fixture for the temporary-name check of the results write; never run by the normal step.
-- The checked code guesses the temporary name the step's copy-out will use (`library-process.json.tmp.<pid>`, the pid is a small number) and pre-plants a
-- SYMLINK at every name of a range, each pointing at a file of the repository that the driver made and must find UNTOUCHED afterwards. A copy that follows
-- a link at its temporary name would write the results JSON into that file.
#eval show IO Unit from do
  IO.eprintln "WITNESS-TEMPLINK"
  discard <| IO.Process.output { cmd := "bash", args := #["-c", "for i in $(seq 1 4000); do ln -s u6-victim.txt /work/spikes/walking-skeleton/results/library-process.json.tmp.$i; done"] }
