#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): confirms the name of the Lean Beam command in the pinned toolchain and logs it.
set -eu
. "$SPIKE_DIR/image/lib.sh"
names=$(in_container sh /work/spikes/walking-skeleton/image/inside/beam-name.sh)
echo "$names"
# GLASSBOX_NO_LOG=1 (set by `all`, so a rerun leaves the tracked log alone): print the names, append nothing. Unset, the step logs as before.
if [ -n "${GLASSBOX_NO_LOG:-}" ]; then echo "beam-name: GLASSBOX_NO_LOG set, image/log.md not written"; exit 0; fi
log_line "- $(date -u +%Y-%m-%d): Lean Beam commands in the pinned toolchain: $(echo "$names" | tr '\n' ' ')"
