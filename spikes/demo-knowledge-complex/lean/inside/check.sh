#!/bin/sh
# THROWAWAY SPIKE (S0/WP25-U2): runs INSIDE the container started by steps/lean.sh (POSIX sh). The repository's lean/ is
# mounted read-only at /work/lean, the harness-written gate and capture sources read-only at /in, the Mathlib volume
# read-only at /cache; the only writable place is /out, this container's own scratch. It runs Lean and writes what Lean
# said, nothing more: the verdict is read by the host from /out after this container has exited (P2: claim code ran here, so
# everything here is forgeable by it).
set -u
LIMIT=${KC_LEAN_TIMEOUT:-600}
B=/out/build
mkdir -p "$B/KC/Data"
: > /out/build.tsv; : > /out/cap.tsv
git -c safe.directory='*' -C /cache/project/.lake/packages/mathlib rev-parse HEAD > /out/mathlib-rev 2>/dev/null
lean --version > /out/lean-version 2>&1

now() { date +%s; }
# compile each module in dependency order; stop at the first that fails (later ones are then "not run")
for m in $MODS; do
  tag=$(printf '%s' "$m" | tr / .)
  cmd="cd /cache/project && LEAN_PATH=$B lake env lean --json --root=/work/lean -o $B/$m.olean /work/lean/$m.lean"
  t=$(now)
  ( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --json --root=/work/lean -o "$B/$m.olean" "/work/lean/$m.lean" ) > "/out/mod-$tag.jsonl" 2>&1
  rc=$?
  printf '%s\t%s\t%s\t%s\n' "$m" "$rc" "$(( $(now) - t ))" "$cmd" >> /out/build.tsv
  [ "$rc" -eq 0 ] || { echo "check: $m exit $rc; stopping"; exit 0; }
done

# the gate (harness-written; --json) and the two plain captures
t=$(now)
( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --json /in/Gate.lean ) > /out/gate.jsonl 2>&1
printf '%s\t%s\t%s\t%s\n' gate.jsonl "$?" "$(( $(now) - t ))" "cd /cache/project && LEAN_PATH=$B lake env lean --json /in/Gate.lean" >> /out/cap.tsv
for pair in declarations.txt:Decls.lean axioms.txt:Axioms.lean; do
  f=${pair%%:*}; src=${pair##*:}
  cmd="cd /cache/project && LEAN_PATH=$B lake env lean /in/$src"
  printf '# command: %s\n' "$cmd" > "/out/$f"
  t=$(now)
  ( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean "/in/$src" ) >> "/out/$f" 2>&1
  printf '%s\t%s\t%s\t%s\n' "$f" "$?" "$(( $(now) - t ))" "$cmd" >> /out/cap.tsv
done
exit 0
