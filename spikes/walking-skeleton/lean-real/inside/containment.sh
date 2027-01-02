#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U6): sourced INSIDE the container. The containment check of R8: while the attempts run, nothing may open a socket or write
# outside the container's scratch directory (/tmp) and the results file. How each breach is noticed (the check does not rest on the breach failing):
#   - socket: a sentinel listener (`sentinel.pl`) runs on the container's loopback for the whole watch and logs every connection made to it; a
#     connection is a breach. The planted breach connects to it and SUCCEEDS, so what is detected is the attempt, not a refusal. Besides, a static
#     scan of the attempt files that ran (`scan-breach.sh`) refuses the words of a network call (/dev/tcp, socket, curl, wget): the container has no
#     other interface, so the sentinel cannot see a connection to an outside address, which fails without trace; the scan is the only witness of that
#     kind, and a scan is not a boundary. LIMIT: a socket opened by other means to an outside address is not seen.
#   - write outside: a time stamp is taken when the watch begins; at its end every regular file of the container's own filesystem (`find / -xdev`,
#     /tmp, /proc, /sys, /dev and /run pruned) and of the repository mount (/work, but for the results file) that is newer than the stamp is a breach.
# usage: . containment.sh; watch_begin; <attempts>; watch_end   (watch_end returns 1 when a breach was seen)
R=/work/spikes/walking-skeleton/lean-real
export GB_SENTINEL_PORT=40555
WATCH_LOG=/tmp/u6-sentinel.log
WATCH_STAMP=/tmp/u6-watch-stamp
WATCH_FILES=""

watch_begin() {
  rm -f "$WATCH_LOG" /tmp/u6-sentinel.out
  perl "$R/inside/sentinel.pl" "$GB_SENTINEL_PORT" "$WATCH_LOG" > /tmp/u6-sentinel.out 2>&1 &
  SENTINEL_PID=$!
  echo "containment: sentinel listener pid $SENTINEL_PID on 127.0.0.1:$GB_SENTINEL_PORT"
  local i
  for i in 1 2 3 4 5 6 7 8 9 10; do grep -q listening /tmp/u6-sentinel.out 2>/dev/null && break; sleep 0.3; done
  grep -q listening /tmp/u6-sentinel.out || { echo "FAIL (containment): the sentinel did not start"; cat /tmp/u6-sentinel.out; return 1; }
  touch "$WATCH_STAMP"
  sleep 1   # file times have a granularity: anything written from now on is strictly newer
  WATCH_FILES=$(ls "$R"/attempts/*.lean)
}

watch_end() {
  local bad=0
  kill "$SENTINEL_PID" 2>/dev/null
  if [ -s "$WATCH_LOG" ]; then echo "FAIL (containment): a socket connection reached the sentinel:"; cat "$WATCH_LOG"; bad=1; fi
  local outside work
  # every directory entry that is not a directory (regular files, symlinks, fifos, sockets, devices): `-type f` alone would not see a symlink or a fifo
  outside=$(find / -xdev \( -path /tmp -o -path /proc -o -path /sys -o -path /dev -o -path /run \) -prune -o ! -type d -newer "$WATCH_STAMP" -print 2>/dev/null)
  if [ -n "$outside" ]; then echo "FAIL (containment): files written outside the scratch directory:"; echo "$outside"; bad=1; fi
  work=$(find /work -name .git -prune -o ! -type d -newer "$WATCH_STAMP" -not -path '*/results/library-process.json' -print 2>/dev/null)
  if [ -n "$work" ]; then echo "FAIL (containment): files written into the repository mount:"; echo "$work"; bad=1; fi
  if ! bash "$R/inside/scan-breach.sh" $WATCH_FILES; then bad=1; fi
  [ "$bad" = 0 ] && echo "containment: no connection reached the sentinel on loopback, no entry that is not a directory (outside .git, /tmp, /proc, /sys, /dev, /run) is newer than the stamp kept in /tmp, no attempt file names a network call (not checked: .git, hard links, an entry with a restored mtime, a stamp or sentinel the attempts altered in /tmp, a connection to an outside address)"
  return $bad
}

# write_results <source>: the one copy-out of the step, the results file. It REFUSES (returns 1, writes nothing) when the destination exists and is not a
# regular file, a symlink included (a symlink would send the write to the file it names); otherwise it writes a temporary file next to the destination
# and renames it over the destination (a rename replaces a directory entry and never follows a link).
RESULTS_DEST=/work/spikes/walking-skeleton/results/library-process.json
write_results() {
  if [ -L "$RESULTS_DEST" ] || { [ -e "$RESULTS_DEST" ] && [ ! -f "$RESULTS_DEST" ]; }; then
    echo "FAIL (containment): the results file $RESULTS_DEST exists and is a symlink or not a regular file: not written"
    return 1
  fi
  # the temporary file is CREATED by `mktemp` (O_EXCL: it refuses an existing name, a symlink included, and its name is random, so checked code cannot
  # guess it); it is written through its open name only after it is checked to be a regular file that is not a link; the rename then replaces the entry
  local tmp
  tmp=$(mktemp "$RESULTS_DEST.tmp.XXXXXXXX") || { echo "FAIL (containment): a temporary file for the results could not be created"; return 1; }
  if [ -L "$tmp" ] || [ ! -f "$tmp" ]; then echo "FAIL (containment): the temporary results file $tmp is a link or not a regular file"; rm -f "$tmp"; return 1; fi
  cat "$1" > "$tmp" && mv -f "$tmp" "$RESULTS_DEST" || { echo "FAIL (containment): the results file could not be written"; rm -f "$tmp"; return 1; }
}

# write_results_old: the FIRST version of the copy-out (round 1), kept only as the subject of the `temp-link-old` self-test: it follows a symlink planted at its
# temporary name `<results>.tmp.<pid>`. The self-test runs THIS function, in this container, to show that the temp-link plant has the power to overwrite the
# victim; a plant that leaves the victim untouched here would pass against the fixed code for no reason.
write_results_old() {
  if [ -L "$RESULTS_DEST" ] || { [ -e "$RESULTS_DEST" ] && [ ! -f "$RESULTS_DEST" ]; }; then return 1; fi
  cp "$1" "$RESULTS_DEST.tmp.$$" && mv -f "$RESULTS_DEST.tmp.$$" "$RESULTS_DEST"
}

# run_plant: when LP_PLANT names a planted breach, run its file as a checked file (`lean <file>`), the way a claim is built
run_plant() {
  local f=""
  case "${LP_PLANT:-}" in
    socket) f=PlantSocket ;;
    write-outside) f=PlantWrite ;;
    host-write) f=PlantHostWrite ;;
    symlink) f=PlantSymlink ;;
    temp-link|temp-link-old) f=PlantTempLink ;;
    fifo) f=PlantFifo ;;
    ""|extra-mount|results-symlink) return 0 ;;
    *) echo "containment: unknown plant ${LP_PLANT}"; return 1 ;;
  esac
  echo "containment: running the planted breach $f"
  (cd /tmp && lean "$R/attempts/planted/$f.lean")
  WATCH_FILES="$WATCH_FILES $R/attempts/planted/$f.lean"
}
