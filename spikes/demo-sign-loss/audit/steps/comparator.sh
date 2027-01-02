#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U7): `run.sh comparator` (R14). The comparator trial, evidence only. Exits 0 in every outcome and writes
# audit/comparator.json. Two attempts, each run exactly once, each in its own fresh container (--rm, --network none):
#   lake       route (c): `lake comparator` with the recipe statement as the challenge export and the audit export as the solution
#              export. No sandbox-disabling option. When `bwrap` is missing Lake stops before judging: "could not run", with its exit
#              code and the SHA-256 of its stderr.
#   con-leche  a separately labelled direct trial (never route (c)): `con-leche --compare CHALLENGE SOLUTION`, time-boxed to 30 minutes.
# CHALLENGE holds `magnitude` with the recipe statement and a `sorry` proof, compiled and exported in a container that never saw the
# artefact's Lean code; SOLUTION is the audit export (its SHA-256 re-checked first). Nothing here is read by `run.sh audit`.
set -u
. "$(dirname "$0")/audit-common.sh"
C=$X/comparator
mkdir -p "$AUDIT_WORK" "$X"
if ! take_lock; then   # another run owns .exports: touch nothing of it; record could not run in a directory of this refused run's own
  RF=$X/comparator-refused; rm -rf "$RF"; mkdir -p "$RF/out"
  for tag in lake con-leche; do echo "not started" > "$RF/out/$tag.cmd"; echo "another run holds the lock on .exports/lock" > "$RF/out/$tag.note"; done
  pyaudit comparator --work "$AUDIT_WORK" --cdir "$RF/out"
  exit 0
fi
trap 'scrub_run' EXIT
scrub_run
rm -rf "$C"; mkdir -p "$C/out" "$C/challenge" "$C/stage"    # host-made, host-written; containers write scratch directories only
export AUDIT_COMPARATOR_TIMEOUT=${AUDIT_COMPARATOR_TIMEOUT:-1800}

finish() { pyaudit comparator --work "$AUDIT_WORK"; exit 0; }
unavailable() { # unavailable WHY: neither attempt could start
  for tag in lake con-leche; do echo "not started" > "$C/out/$tag.cmd"; echo "$1" > "$C/out/$tag.note"; done
  echo "comparator: could not run: $1"; finish
}

[ -f "$X/manifest.json" ] || unavailable "no export: run.sh audit has not made one"
if ! pyaudit hashcheck --work "$AUDIT_WORK" > "$C/hashcheck.json"; then unavailable "the audit export is missing or its SHA-256 differs from the recorded one"; fi
sol=$(pyaudit exportpath --work "$AUDIT_WORK")

. "$SPIKE_DIR/lean/inside/statements.sh"
printf 'import Mathlib.Analysis.Real.Sqrt\n\ntheorem magnitude : %s := sorry\n' "$(stmt_of magnitude)" > "$C/stage/Challenge.lean"
sc=$(new_scratch challenge)
acontainer comp-challenge -v "$C/stage:/work/stage:ro" -v "$sc:/work/out" -v "$AUDIT_INSIDE:/work/inside:ro" -w /work "$IMAGE" sh /work/inside/challenge.sh \
  || unavailable "the challenge container failed"
assert_gone comp-challenge || unavailable "the challenge container is still present"
harvest "$sc" "$C/challenge" "challenge.ndjson row.tsv" 300000000
row=$(cat "$C/challenge/row.tsv" 2>/dev/null)
crc=$(printf '%s' "$row" | cut -f3); csha=$(printf '%s' "$row" | cut -f5)
[ "$crc" = 0 ] && [ -n "$csha" ] && [ "$(sha256_of "$C/challenge/challenge.ndjson")" = "$csha" ] || unavailable "the challenge export failed or its SHA-256 differs from the recorded one"

for tag in lake con-leche; do
  echo "comparator: $tag (once)"
  # a fresh project directory and a fresh output directory per attempt, both scratch: the only writable paths of that container
  sp=$(new_scratch "project-$tag"); so=$(new_scratch "out-$tag")
  cp "$SPIKE_DIR/lean/lakefile.toml" "$SPIKE_DIR/lean/lake-manifest.json" "$SPIKE_DIR/lean/lean-toolchain" "$sp/"
  cp "$AUDIT_DIR/comparator.config.json" "$sp/comparator.json"
  acontainer "comp-$tag" -v "$sp:/work/project" -v "$C/challenge:/work/c:ro" -v "$(dirname "$sol"):/work/s:ro" -v "$so:/work/out" \
    -v "$AUDIT_INSIDE:/work/inside:ro" -e AUDIT_COMPARATOR_TIMEOUT="$AUDIT_COMPARATOR_TIMEOUT" -w /work "$IMAGE" sh /work/inside/comparator-run.sh "$tag" \
    || echo "comparator: the $tag container failed to run" >&2
  assert_gone "comp-$tag" || true
  harvest "$so" "$C/out" "$tag.cmd $tag.out $tag.err $tag.rc $tag.secs $tag.note" 5000000
done
finish
