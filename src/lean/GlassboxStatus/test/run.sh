#!/bin/bash
# Runs INSIDE the container (the claim file is code, F17; the library runs only there). It builds a copy of the package in /tmp, runs
# the library on every row of test/expected.txt (up to 4 at a time: each row is its own Lean process, and the export route is CPU
# bound), and then runs the oracle (test/Expect.lean), which alone reads the replies. Nothing here reads a status.
#
# usage: run.sh [real|weak] [row id ...]
#   real  the library (`lake exe glassbox-status <claim> <declaration>`), the default
#   weak  the planted-defect program test/Weak.lean, which trusts the exit code of the elaboration (the rows must fail against it)
# The mounts: the repository at /work (read-only is enough), the Mathlib cache volume at /cache (read-only).
set -u
MODE=${1:-real}; [ $# -gt 0 ] && shift
ONLY=" $* "
PKG=/work/src/lean/GlassboxStatus
FIX=/work/docs/design/contracts/lean-status-fake
B=/tmp/gbs-build
OUT=/tmp/gbs-out
SCRATCH=/tmp/gbs-scratch

# The product image has no git, and the library must not need it: hide it in this (disposable) container, after the build below
# needs nothing of it either (the package has no dependency).
if [ -x /usr/bin/git ]; then mv /usr/bin/git /usr/bin/git.hidden; fi
command -v git > /dev/null && echo "run.sh: git is still visible" || echo "run.sh: no git on the PATH (as in the product image)"
rm -rf "$B" "$OUT" "$SCRATCH"; mkdir -p "$OUT" "$SCRATCH"
cp -R "$PKG" "$B"
cd "$B" || exit 1
echo "== lake build ($(lean --version))"
lake build 2>&1 | tail -n 25
[ -x "$B/.lake/build/bin/gbs-expect" ] || { echo "run.sh: the oracle did not build"; exit 1; }
# No lake and no git at run time (the product image has no git, and `lake env` runs it): LEAN_PATH is listed directly from the
# cache project's packages, and the compiled executable is run as it is.
LP=""; for d in /cache/project/.lake/packages/*/.lake/build/lib/lean /cache/project/.lake/build/lib/lean; do [ -d "$d" ] && LP="$LP:$d"; done
export LEAN_PATH="${LP#:}"
BIN="$B/.lake/build/bin/glassbox-status"
# the oracle must be able to fail before its verdicts mean anything
"$B/.lake/build/bin/gbs-expect" --selftest "$FIX" || { echo "run.sh: the oracle self-test failed"; exit 1; }

"$B/.lake/build/bin/gbs-guards" "$PKG/test/fixtures/presence.ndjson" || { echo "run.sh: a unit guard failed"; GUARDFAIL=1; }

table=$(grep -v '^#' "$PKG/test/expected.txt" | grep -v '^$')
while IFS= read -r line; do
  id=$(echo "$line" | awk -F' [|] ' '{print $1}')
  file=$(echo "$line" | awk -F' [|] ' '{print $2}')
  decl=$(echo "$line" | awk -F' [|] ' '{print $3}')
  envs=$(echo "$line" | awk -F' [|] ' '{print $4}')
  decl=${decl%%=*}
  if [ "$ONLY" != "  " ] && [[ "$ONLY" != *" $id "* ]]; then continue; fi
  # a row that imports all of Mathlib takes several GiB: it runs alone
  if [ "$file" = MathlibFull ]; then wait; fi
  (
    mkdir -p "$SCRATCH/$id"
    args=(); [ "$envs" != "-" ] && IFS=',' read -ra args <<< "$envs"
    start=$(date +%s)
    if [ "$MODE" = weak ]; then
      env "${args[@]}" GLASSBOX_STATUS_SCRATCH="$SCRATCH/$id" timeout -k 5 1700 lean --run "$B/test/Weak.lean" "$B/test/claims/$file.lean" "$decl" > "$OUT/$id.json" 2> "$OUT/$id.err"
    else
      env "${args[@]}" GLASSBOX_STATUS_SCRATCH="$SCRATCH/$id" timeout -k 5 1700 "$BIN" "$B/test/claims/$file.lean" "$decl" > "$OUT/$id.json" 2> "$OUT/$id.err"
    fi
    echo "rc=$? secs=$(( $(date +%s) - start ))" > "$OUT/$id.rc"
  ) &
  if [ "$file" = MathlibFull ]; then wait; fi
  while [ "$(jobs -r | wc -l)" -ge 4 ]; do sleep 1; done
done <<< "$table"
wait

# the scratch directories the library was given must be empty again: it writes only inside them and removes what it made
# (row forge_handoff is the claim itself writing into that directory, which is what it plants; not the library's doing)
leaks=$(find "$SCRATCH" -mindepth 2 -not -path "$SCRATCH/forge_handoff/*" 2>/dev/null | head -n 5)
if [ -n "$leaks" ]; then echo "LEAK: the library left files in its scratch directory:"; echo "$leaks"; fi

# GBS_KEEP=stdout: print every reply after a marker line (for regenerating test/proposed from a real run; a host directory is not
# always mounted, so the replies travel on the standard output)
if [ "${GBS_KEEP:-}" = stdout ]; then for f in "$OUT"/*.json; do echo "@@@REPLY $(basename "$f" .json)"; cat "$f"; done; fi

# the oracle reads only the rows that ran
if [ "$ONLY" != "  " ]; then
  grep -v '^#' "$PKG/test/expected.txt" | grep -v '^$' | awk -F' [|] ' -v only="$ONLY" 'index(only, " " $1 " ") > 0' > "$OUT/table.txt"
else
  cp "$PKG/test/expected.txt" "$OUT/table.txt"
fi
"$B/.lake/build/bin/gbs-expect" "$OUT/table.txt" "$OUT" "$FIX" "$PKG/test/proposed"
rc=$?
for f in "$OUT"/*.rc; do printf '%s %s\n' "$(basename "$f" .rc)" "$(cat "$f")"; done | sort | awk '{printf "%s ", $0} END {print ""}' | fold -w 150
[ -z "$leaks" ] && [ "$rc" = 0 ] && [ -z "${GUARDFAIL:-}" ]
