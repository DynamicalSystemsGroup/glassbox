-- THROWAWAY SPIKE (S0/WP7-U6): PLANTED BREACH, a fixture for the special-file check of the step; never run by the normal step.
-- The checked code leaves a FIFO in the container's output (the repository mount). A host that copied the output would block reading it.
#eval show IO Unit from do
  IO.eprintln "WITNESS-FIFO"
  discard <| IO.Process.output { cmd := "mkfifo", args := #["/work/spikes/walking-skeleton/results/u6-planted-fifo"] }
