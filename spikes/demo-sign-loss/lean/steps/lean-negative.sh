#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U1): `run.sh lean-negative` (R3). Exits 0 only if Lean rejects the unrestricted cancellation
# claim (non-zero exit with an elaboration error, neither a timeout nor a crash). Records Lean's error text and the
# classification (rejected, no result (timeout), no result (crash)). There is no "proved" outcome.
set -u
. "$(dirname "$0")/lib.sh"
wait_for_load || exit 1
in_container lean-negative negative.sh
