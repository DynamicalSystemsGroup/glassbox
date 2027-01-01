#!/bin/sh
# THROWAWAY SPIKE (S0/WP7-U1): runs INSIDE the container. Lists the Lean Beam commands the pinned toolchain ships.
set -eu
bin=$(dirname "$(elan which lean)")
ls "$bin" | grep -i beam
