#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U6): sourced INSIDE the container. The containment check of R8: while the attempts run, nothing may open a socket or write
# outside the container's scratch directory (/tmp) and the results file. RED VERSION (committed first, to show the tests fail): the planted breach is RUN
# but nothing watches for it.
R=/work/spikes/walking-skeleton/lean-real
export GB_SENTINEL_PORT=40555

watch_begin() { :; }
watch_end() { return 0; }

# run_plant: when LP_PLANT names a planted breach, run its file as a checked file (`lean <file>`), the way a claim is built
run_plant() {
  local f=""
  case "${LP_PLANT:-}" in
    socket) f=PlantSocket ;;
    write-outside) f=PlantWrite ;;
    host-write) f=PlantHostWrite ;;
    ""|extra-mount) return 0 ;;
    *) echo "containment: unknown plant ${LP_PLANT}"; return 1 ;;
  esac
  echo "containment: running the planted breach $f"
  (cd /tmp && lean "$R/attempts/planted/$f.lean")
}
