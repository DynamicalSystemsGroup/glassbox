#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U7): `run.sh audit [--reexport]` (R13, route b). The export audit of the named demo declarations.
#
#   0. Lock: an flock on .exports/lock for the whole run (two runs may not share .exports).
#   1. Export, when .exports/manifest.json is absent or --reexport is given. Each stage is a fresh container (--rm, --network none, the
#      volume read-only, the scripts read-only) whose only writable path is its own empty scratch directory; the host copies out only
#      named regular files (harvest: no symlinks, O_NOFOLLOW). The stages, and what each mounts:
#        build       the ONLY container that runs the artefact's Lean code: stage/ (Claims, Refutation, Roundtrip, Audit), read-only
#        export      leanexport on module Audit with the explicit declaration list; the build output read-only. Records the SHA-256
#        statements  TRUSTED reference: stage-stmt/ (Statements.lean ALONE, read-only) and nothing else. Compiles and exports Statements
#        mathlibref  TRUSTED reference: mounts no stage at all; exports Real.sqrt_sq_eq_abs from the pinned volume
#        source      Roundtrip.lean alone (read-only), recompiled and exported in its OWN container and output directory. It runs the
#                    artefact's code, so it is NOT a trusted reference: it shows the export matches the source, not that the source is right
#   2. Freshness: every input is hashed (the three sources, lean/inside/statements.sh, the generated Audit.lean and Statements.lean, the
#      image digest, the names list). A mismatch prints "stale export: re-export required", writes report.json and exits 3 (no replay).
#   3. Each replay re-hashes the export immediately before it runs (a mismatch: that replay does not run, no result).
#   4. Replays, one fresh container each, the export mounted read-only: leanchecker --from-export, leanchecker-paranoid --from-export,
#      lean4lean --import (each bounded by AUDIT_REPLAY_TIMEOUT, default 45 minutes).
#   5. inventory.py finish: membership and axioms from the export, the structural type check, the verdict; writes report.json.
# Exit: 0 only on "pass"; 3 stale; 6 another run holds the lock; 1 otherwise. Never downloads, never builds Mathlib, never runs
# `lake build` against the volume.
set -u
. "$(dirname "$0")/audit-common.sh"

reexport=0
[ "${1:-}" = "--reexport" ] && reexport=1
mkdir -p "$AUDIT_WORK" "$X"
take_lock || exit 6
trap 'scrub_run' EXIT      # scratch directories are emptied by a container, never through the host
scrub_run                  # and so are those of an earlier run that was killed

do_export() {
  # everything removed or made here is host-made and host-written: no container mounts it writable (containers write scratch only)
  rm -rf "$X/stage" "$X/stage-stmt" "$X/stage-src" "$X/audit" "$X/trusted" "$X/source" "$X/mathlib" "$X/replay" "$X/manifest.json"
  mkdir -p "$X/stage/SignLoss" "$X/stage-stmt" "$X/stage-src" "$X/audit" "$X/trusted" "$X/source" "$X/mathlib"
  for f in Claims.lean Refutation.lean; do
    [ -f "$AUDIT_CLAIMS_SRC/$f" ] || { echo "audit: $AUDIT_CLAIMS_SRC/$f is missing" >&2; return 1; }
    cp "$AUDIT_CLAIMS_SRC/$f" "$X/stage/SignLoss/$f"
  done
  [ -f "$AUDIT_ROUNDTRIP_SRC" ] || { echo "audit: the generated Roundtrip.lean is missing (run.sh roundtrip first)" >&2; return 1; }
  cp "$AUDIT_ROUNDTRIP_SRC" "$X/stage/Roundtrip.lean"
  cp "$AUDIT_ROUNDTRIP_SRC" "$X/stage-src/Roundtrip.lean"
  printf '%s' "$AUDIT_LEAN_TEXT" > "$X/stage/Audit.lean"
  . "$SPIKE_DIR/lean/inside/statements.sh"    # U1's recipe statements (names_of, stmt_of, gen_trusted): read, not edited
  gen_trusted "$X/stage-stmt/Statements.lean"   # Statements.lean lives in its OWN stage directory: no artefact container ever mounts it
  current_inputs "$X/regen/inputs.json"
  [ "$(sha256_of "$X/stage-stmt/Statements.lean")" = "$(sha256_of "$X/regen/Statements.lean")" ] && [ "$(sha256_of "$X/stage/Audit.lean")" = "$(sha256_of "$X/regen/Audit.lean")" ] \
    || { echo "audit: the generated inputs differ from their regeneration" >&2; return 1; }

  echo "audit: build container (the only one that runs the artefact's Lean code)"
  sb=$(new_scratch build)
  acontainer build -v "$X/stage:/work/stage:ro" -v "$sb:/work/build" -v "$AUDIT_INSIDE:/work/inside:ro" -w /work "$IMAGE" sh /work/inside/build.sh || { echo "audit: the build container failed" >&2; return 1; }
  assert_gone build || return 1

  # the compiled modules stay in the build scratch directory, which the export container mounts READ-ONLY; the host never reads it
  echo "audit: export container"
  se=$(new_scratch export)
  acontainer export -v "$sb:/work/build:ro" -v "$se:/work/out" -v "$AUDIT_INSIDE:/work/inside:ro" -e NAMES="$AUDIT_NAMES" -w /work "$IMAGE" sh /work/inside/export.sh || echo "audit: the export container failed" >&2
  assert_gone export || return 1
  harvest "$se" "$X/audit" "audit.ndjson row.tsv" 300000000

  # the reference exports: each in its own container with its own empty output directory, started after the build container has exited
  echo "audit: statements container (trusted reference: mounts Statements.lean alone)"
  stm=""; for n in $ALL_NAMES; do stm="$stm stmt_$n"; done
  ss=$(new_scratch statements)
  acontainer statements -v "$X/stage-stmt:/work/stage:ro" -v "$ss:/work/out" -v "$AUDIT_INSIDE:/work/inside:ro" -e LABEL=trusted -e MODULE=Statements -e SRCDIR=/work/stage -e NAMES="$stm" -w /work "$IMAGE" sh /work/inside/refexport.sh || echo "audit: the statements container failed" >&2
  assert_gone statements || return 1
  harvest "$ss" "$X/trusted" "trusted.ndjson row.tsv" 300000000

  echo "audit: mathlib reference container (mounts no stage: the pinned volume only)"
  sm=$(new_scratch mathlibref)
  acontainer mathlibref -v "$sm:/work/out" -v "$AUDIT_INSIDE:/work/inside:ro" -e LABEL=mathlib -e MODULE=Mathlib.Analysis.Real.Sqrt -e NAMES="Real.sqrt_sq_eq_abs" -w /work "$IMAGE" sh /work/inside/refexport.sh || echo "audit: the mathlib reference container failed" >&2
  assert_gone mathlibref || return 1
  harvest "$sm" "$X/mathlib" "mathlib.ndjson row.tsv" 300000000

  echo "audit: source container (Roundtrip.lean recompiled; runs the artefact's code, so not a trusted reference)"
  so=$(new_scratch source)
  acontainer source -v "$X/stage-src:/work/stage:ro" -v "$so:/work/out" -v "$AUDIT_INSIDE:/work/inside:ro" -e LABEL=source -e MODULE=Roundtrip -e SRCDIR=/work/stage -e NAMES="roundtrip abs_semantics broken_mapping_refuted broken_mapping_not_general imported_resolves reconstructed imported" -w /work "$IMAGE" sh /work/inside/refexport.sh || echo "audit: the source container failed" >&2
  assert_gone source || return 1
  harvest "$so" "$X/source" "source.ndjson row.tsv" 300000000
  pyaudit manifest --work "$AUDIT_WORK" --claims-src "$AUDIT_CLAIMS_SRC" --roundtrip-src "$AUDIT_ROUNDTRIP_SRC" --inputs "$X/regen/inputs.json" || return 1
}

if [ "$reexport" -eq 1 ] || [ ! -f "$X/manifest.json" ]; then
  do_export || { echo "audit: export failed" >&2; exit 1; }
fi

# 2. freshness over every input
current_inputs "$X/regen/inputs.json"
FR="--work $AUDIT_WORK --claims-src $AUDIT_CLAIMS_SRC --roundtrip-src $AUDIT_ROUNDTRIP_SRC --inputs $X/regen/inputs.json"
fr=$(pyaudit freshness $FR); frc=$?
if [ "$frc" -eq 3 ]; then
  echo "audit: stale export: re-export required (an input changed after the export was made; run.sh audit --reexport)"
  pyaudit stale $FR
  exit 3
elif [ "$frc" -ne 0 ]; then
  echo "audit: no usable export ($fr)" >&2; exit 1
fi
echo "audit: freshness: the export was made from the current sources and inputs"

# 3. hash check on the host (recorded in replay/hashcheck.json); each replay below re-checks for itself
mkdir -p "$X/replay"
pyaudit hashcheck --work "$AUDIT_WORK" > "$X/replay/hashcheck.json"
audit_export=$(pyaudit exportpath --work "$AUDIT_WORK")
recorded=$(pyaudit exportsha --work "$AUDIT_WORK")

# 4. the three replays, each preceded by its own hash check
for t in leanchecker leanchecker-paranoid lean4lean; do
  replay_checked "$t" "$audit_export" "$recorded" "$X/replay/$t"
done

# 5. the verdict
pyaudit finish $FR
exit $?
