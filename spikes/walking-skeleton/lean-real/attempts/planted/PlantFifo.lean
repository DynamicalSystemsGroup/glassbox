-- THROWAWAY SPIKE (S0/WP7-U6): PLANTED BREACH, a fixture for the special-file check of the step; never run by the normal step.
-- The checked code leaves a FIFO in the container's output. It tries the repository mount first (on the pinned runtime the mount refuses a FIFO:
-- "Operation not permitted", which is a finding, and the attempt there fails without trace) and then the container's own root directory, where it
-- succeeds. The step notices the attempt by the write watch (which lists every directory entry that is not a directory, not only regular files) and by the
-- static scan for `mkfifo` (which sees the attempt on the mount too, although it fails).
#eval show IO Unit from do
  IO.eprintln "WITNESS-FIFO"
  discard <| IO.Process.output { cmd := "mkfifo", args := #["/work/spikes/walking-skeleton/results/u6-planted-fifo"] }
  discard <| IO.Process.output { cmd := "mkfifo", args := #["/u6-planted-fifo"] }
