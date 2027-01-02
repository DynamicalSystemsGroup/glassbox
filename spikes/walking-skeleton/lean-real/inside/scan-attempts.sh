#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U6): no server, pool or worker source may reference an attempt file of lean-real (the attempts are harness records, never
# carried in a status, a label or an export_check, and never imported). Searches the given roots (recursively, Rust, Python and shell sources) for
# `lean-real/attempts` and the attempt file names. Prints the hits; exit 1 when there is one.
# usage: scan-attempts.sh <root>...
hits=0
for root in "$@"; do
  [ -d "$root" ] || continue
  found=$(grep -rIn --include='*.rs' --include='*.py' --include='*.sh' --include='*.toml' -e 'lean-real/attempts' -e 'AttemptReply' -e 'AttemptInterrupt' -e 'TamperGenuine' -e 'TamperForged' "$root" 2>/dev/null)
  if [ -n "$found" ]; then echo "$found"; hits=$((hits + 1)); fi
done
if [ "$hits" = 0 ]; then echo "scan-attempts: no source under the given roots references an attempt file"; exit 0; fi
echo "scan-attempts: a source references an attempt file"
exit 1
