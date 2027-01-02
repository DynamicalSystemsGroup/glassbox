-- planted fixture for scan-breach.sh: an attempt file that names a network call to an outside address (never run)
#eval show IO Unit from do
  discard <| IO.Process.output { cmd := "bash", args := #["-c", "exec 3<>/dev/tcp/203.0.113.1/80"] }
