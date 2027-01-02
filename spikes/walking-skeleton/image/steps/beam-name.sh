#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): confirms the name of the Lean Beam command in the pinned toolchain and logs it.
set -eu
. "$SPIKE_DIR/image/lib.sh"
names=$(in_container sh /work/spikes/walking-skeleton/image/inside/beam-name.sh)
echo "$names"
log_line "- $(date -u +%Y-%m-%d): Lean Beam commands in the pinned toolchain: $(echo "$names" | tr '\n' ' ')"
