#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U5): `run.sh audit [--reexport]` (R10, route b). Independent kernel replay of ONE export of the seven named
# claim declarations (with their dependencies): leanchecker --from-export, default and paranoid. All or nothing (Decision 2).
#
#   1. Export (when .exports/manifest.json is absent, or --reexport). Each stage is a fresh container launched through the mount
#      policy (hygiene/policy.sh), --network none, the Mathlib volume read-only, whose only writable mount is its own directory in the
#      policy-made scratch; the host copies out named regular files and hashes them:
#        build   the ONLY container that runs the claim file's code: compiles KC/* into its scratch (lean/ read-only)
#        export  leanexport KC.Claims -- <the seven names>; the build output read-only; records the SHA-256
#        stmts   the TRUSTED reference: never sees KC/Claims.lean; compiles the definitions and data, and the harness-written
#                KCStmts.lean (one axiom stmt_<n> per claim whose type is the Expr the harness built); exports those axioms
#   2. Freshness: the export hash, every KC source, the helper scripts and the image id against the manifest. A source edited without
#      a new export is stale: report.json says not established, exit 3, no replay.
#   3. Replays, one fresh container each, the host's copy of the export read-only: leanchecker, leanchecker-paranoid.
#   4. kcaudit.py finish: membership, axioms, structural types, shared declarations, freshness, the verdict -> audit/report.json.
# Exit: 0 only when established; 3 stale; 1 otherwise. Never downloads, never builds Mathlib. If docker or an export or replay tool is
# missing the result is "could not run" and each claim reads "route (a) only".
set -u
. "$(dirname "${BASH_SOURCE[0]}")/audit-common.sh"
reexport=0
[ "${1:-}" = "--reexport" ] && reexport=1
mkdir -p "$X" "$REPORTS_DIR" "$LEAN_DIR"
[ -f "$X/.gitignore" ] || printf '*\n' > "$X/.gitignore"
rm -rf "$X/replay"   # replays of an earlier invocation are never read: a stale or failed run must not show them
NAMES=$(claim_line)
EXTRA="--extra $AUDIT_INSIDE/build.sh --extra $AUDIT_INSIDE/export.sh --extra $AUDIT_INSIDE/stmts.sh --extra $AUDIT_INSIDE/replay.sh --extra $AUDIT_DIR/steps/audit-common.sh --extra $STEPS_DIR/statements.sh"
COULD=""; PINS_OK=1
IMGID=""

finish() { # runs kcaudit finish with what is on disk; its exit code is the step's verdict
  PYAUDIT finish --lean-dir "$LEAN_DIR" --exports "$X" $EXTRA --image-id "$IMGID" --names "$NAMES" --replay "$X/replay" \
    --out "$REPORT" --route-a "$LEAN_DIR/captures/results.json" --pins-ok "$PINS_OK" --could-not-run "$COULD"
}
stage_row() { printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$@" >> "$X/stages.tsv"; }

if ! docker info >/dev/null 2>&1; then
  COULD="docker is not available"; echo "audit: $COULD" >&2
  finish; exit 1
fi
IMGID=$(docker image inspect --format '{{.Id}}' "$IMAGE" 2>/dev/null)
[ -n "$IMGID" ] || { COULD="the image $IMAGE is not present (nothing is pulled)"; echo "audit: $COULD" >&2; finish; exit 1; }

policy_scratch_new lean || { COULD="the mount policy made no scratch"; finish; exit 1; }
SCR=$POLICY_SCRATCH; SCR_ID=$POLICY_SCRATCH_ID
NAMES_FILE=$SCR/container-names
trap cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$SCR/in" "$SCR/build" "$SCR/export" "$SCR/stmts" "$SCR/rin"

do_export() {
  rm -rf "$X/claims.ndjson" "$X/stmts.ndjson" "$X/manifest.json" "$X/stages.tsv" "$X/replay"
  : > "$X/stages.tsv"
  PB=$(pins_bad)
  if [ -n "$PB" ]; then PINS_OK=0; echo "audit: hash pin mismatch before any container: $PB" >&2; return 1; fi
  gen_stmts_lean > "$SCR/in/KCStmts.lean"

  echo "audit: build container (the only one that runs the claim file's code)"
  audit_run build --mount "$LEAN_DIR" /work/lean ro --mount "$SCR/build" /out scratch-rw -- sh /work/inside/build.sh
  brc=$?
  echo "audit: build container exit $brc"
  [ -f "$SCR/build/build.tsv" ] && [ ! -L "$SCR/build/build.tsv" ] || { echo "audit: the build left no build.tsv" >&2; return 1; }
  bad=""
  while IFS="$(printf '\t')" read -r m rc secs; do
    stage_row "build $m" "$rc" "$secs" - - - "lake env lean --root=/work/lean -o build/$m.olean $m.lean"
    [ "$rc" -eq 0 ] || bad=$m
  done < "$SCR/build/build.tsv"
  [ -z "$bad" ] || { echo "audit: module $bad did not compile: no export" >&2; return 1; }
  [ "$(wc -l < "$SCR/build/build.tsv" | tr -d ' ')" -eq 6 ] || { echo "audit: the build did not run all six modules" >&2; return 1; }

  echo "audit: export container (runs no claim code)"
  audit_run export --mount "$SCR/build/build" /build ro --mount "$SCR/export" /out scratch-rw --env MODULE=KC.Claims --env NAMES="$NAMES" -- sh /work/inside/export.sh
  echo "audit: export container exit $?"
  harvest export "$SCR/export" claims.ndjson || return 1

  echo "audit: stmts container (the trusted reference: never sees KC/Claims.lean)"
  audit_run stmts --mount "$LEAN_DIR" /work/lean ro --mount "$SCR/in" /in ro --mount "$SCR/stmts" /out scratch-rw --env NAMES="$(stmt_line)" -- sh /work/inside/stmts.sh
  echo "audit: stmts container exit $?"
  harvest trusted_export "$SCR/stmts" stmts.ndjson || return 1
  PYAUDIT manifest --lean-dir "$LEAN_DIR" --exports "$X" $EXTRA --image-id "$IMGID" --names "$NAMES" || return 1
}

# harvest STAGE DIR DEST: the host copies export.ndjson out of the container's scratch (only if DIR holds plain files) and hashes it
harvest() {
  stage=$1; dir=$2; dest=$3
  plain_dir "$dir" || { echo "audit: $stage: the container's output holds a non-regular entry: nothing is read" >&2; return 1; }
  [ -f "$dir/row.tsv" ] && [ -f "$dir/export.ndjson" ] || { echo "audit: $stage: no export or row (the stage stopped early: see its build log)" >&2
    for f in "$dir"/*.txt; do [ -f "$f" ] && [ -s "$f" ] && { echo "audit: $(basename "$f"):" >&2; head -5 "$f" >&2; }; done; return 1; }
  cp "$dir/export.ndjson" "$X/$dest" || return 1
  IFS="$(printf '\t')" read -r rc secs csha bytes cmd < "$dir/row.tsv"
  hsha=$(shasum -a 256 "$X/$dest" | awk '{print $1}')
  stage_row "$stage" "$rc" "$secs" "$csha" "$hsha" "$bytes" "$cmd"
  [ "$rc" -eq 0 ] || { echo "audit: $stage: leanexport exit $rc" >&2; [ "$rc" -eq 127 ] && COULD="leanexport is not in the image (exit 127)"; return 1; }
  [ "$csha" = "$hsha" ] || { echo "audit: $stage: the host's hash differs from the container's record" >&2; return 1; }
}

if [ "$reexport" -eq 1 ] || [ ! -f "$X/manifest.json" ]; then
  do_export || { echo "audit: export failed" >&2; finish; exit 1; }
fi

PYAUDIT freshness --lean-dir "$LEAN_DIR" --exports "$X" $EXTRA --image-id "$IMGID" --names "$NAMES"; frc=$?
if [ "$frc" -ne 0 ]; then
  echo "audit: stale export: re-export required (an input changed after the export was made; run.sh audit --reexport)"
  finish; exit 3
fi
echo "audit: freshness: the export was made from the current sources and inputs"
[ -z "$(pins_bad)" ] || PINS_OK=0

# the host's record of the export's hash (made when the export was harvested); every replay is preceded by a re-hash
recorded=$(awk -F'\t' '$1 == "export" { print $5 }' "$X/stages.tsv")
rm -rf "$X/replay"; mkdir -p "$X/replay"
for t in leanchecker leanchecker-paranoid; do
  rd=$SCR/rp-$t; mkdir -p "$rd"
  cp "$X/claims.ndjson" "$SCR/rin/export.ndjson"
  before=$(shasum -a 256 "$SCR/rin/export.ndjson" | awk '{print $1}')
  echo "audit: replay container: $t"
  audit_run "replay-$t" --mount "$SCR/rin" /export ro --mount "$rd" /out scratch-rw -- sh /work/inside/replay.sh "$t"
  echo "audit: $t: container exit $?"
  after=$(shasum -a 256 "$SCR/rin/export.ndjson" | awk '{print $1}')
  dest=$X/replay/$t; mkdir -p "$dest"
  if plain_dir "$rd"; then
    for f in rc report.txt version.txt command.txt secs; do [ -f "$rd/$f" ] && [ ! -L "$rd/$f" ] && cp "$rd/$f" "$dest/$f"; done
  else echo "audit: $t: the container's output holds a non-regular entry: nothing is read" >&2; fi
  if [ -n "$recorded" ] && [ "$before" = "$recorded" ] && [ "$after" = "$recorded" ]; then echo 1 > "$dest/hash_ok"; else echo 0 > "$dest/hash_ok"; fi
  [ -f "$dest/report.txt" ] && cp "$dest/report.txt" "$REPORTS_DIR/$t.txt"
done

finish
exit $?
