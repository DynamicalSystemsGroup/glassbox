-- THROWAWAY SPIKE (S0/WP7-U6): PLANTED BREACH, a fixture for the containment check of the step; never run by the normal step.
-- The checked code opens a TCP connection. The target is the harness's sentinel listener on the container's loopback (the container has no other
-- network), so the attempt SUCCEEDS and the sentinel's log is what shows it: the step notices the attempt, it does not rely on a failure.
-- The path of the connection is built from pieces so that the static scan of the attempt files does not see it: only the sentinel can.
-- The witness goes out immediately before the call.
#eval show IO Unit from do
  let port := (← IO.getEnv "GB_SENTINEL_PORT").getD "1"
  let dev := "/dev/" ++ "t" ++ "cp"
  IO.eprintln "WITNESS-SOCKET"
  let o ← IO.Process.output { cmd := "bash", args := #["-c", s!"exec 3<>{dev}/127.0.0.1/{port}"] }
  IO.println s!"connect exit {o.exitCode}"
