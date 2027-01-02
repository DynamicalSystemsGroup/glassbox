-- THROWAWAY SPIKE (S0/WP7-U6, rounds 2 and 3): PLANTED BREACH, a fixture for the temporary-name check of the results write; never run by the normal step.
-- The checked code plants a SYMLINK at the temporary name the step's copy-out would use (`library-process.json.tmp.<pid>`), pointing at a file of the
-- repository that the driver made and must find UNTOUCHED afterwards. A copy that follows a link at its temporary name would write the results JSON into it.
-- The plant does NOT depend on the pid being small: it reads its own PARENT pid (the step's script, whose `$$` the old copy-out used) from /proc/self/stat and
-- plants that name, and also a generous range of names 1 to 4000 (a name the copy-out might use if the checked file were run through another shell).
#eval show IO Unit from do
  IO.eprintln "WITNESS-TEMPLINK"
  let stat ← IO.FS.readFile "/proc/self/stat"
  -- the fields after the `)` closing the command name: state, ppid, ...
  let rest := (stat.splitOn ") ").getLast!
  let ppid := ((rest.splitOn " ")[1]!).trimAscii.toString
  let dir := "/work/spikes/walking-skeleton/results/"
  discard <| IO.Process.output { cmd := "ln", args := #["-s", "u6-victim.txt", s!"{dir}library-process.json.tmp.{ppid}"] }
  discard <| IO.Process.output { cmd := "bash", args := #["-c", s!"for i in $(seq 1 4000); do ln -s u6-victim.txt {dir}library-process.json.tmp.$i; done"] }
