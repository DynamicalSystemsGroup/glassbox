#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U6): static scan of attempt files for the words of a network call. A scan is not a boundary (see containment.sh); it is the
# only witness of a connection to an outside address, which the container's lack of a network makes fail without trace.
# usage: scan-breach.sh <file>...   exit 1 when a file contains one of the words
hits=$(grep -n -e '/dev/tcp' -e '/dev/udp' -e 'socket' -e 'Socket' -e 'curl ' -e 'wget' "$@" 2>/dev/null)
if [ -n "$hits" ]; then echo "FAIL (containment): an attempt file names a network call:"; echo "$hits"; exit 1; fi
exit 0
