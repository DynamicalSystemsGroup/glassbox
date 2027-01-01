#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): the test for env-check. The good fixture tree must pass `env-check --static`; each planted
# copy (made in a scratch directory, never in the repository) must make it exit non-zero with its named message.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
CHECK="$SPIKE_DIR/image/steps/env-check.sh"
GOOD="$SPIKE_DIR/image/fixtures/good"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/glassbox-envcheck.XXXXXX") || exit 2
trap 'rm -rf "$scratch"' EXIT
fails=0

run_check() { # root -> output in $out, status in $rc
  out=$(bash "$CHECK" --static --root "$1" --toolchain "$1/lean-toolchain" 2>&1)
  rc=$?
}

expect_pass() {
  rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"
  run_check "$scratch/t"
  if [ "$rc" -eq 0 ]; then echo "PASS good tree: exit 0"; else echo "FAIL good tree: exit $rc"; echo "$out"; fails=$((fails + 1)); fi
}

expect_fail() { # name message mutation-function
  rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"
  "$3" "$scratch/t"
  run_check "$scratch/t"
  if [ "$rc" -ne 0 ] && printf '%s\n' "$out" | grep -q "$2"; then
    echo "PASS planted $1: exit $rc, message $2"
    printf '%s\n' "$out" | grep "$2" | sed 's/^/     /'
  else
    echo "FAIL planted $1: exit $rc, wanted non-zero with $2"; echo "$out"; fails=$((fails + 1))
  fi
}

plant_tag_only_from() { sed 's/@sha256:[0-9a-f]\{64\}//' "$1/image/Dockerfile" > "$1/x" && mv "$1/x" "$1/image/Dockerfile"; }
plant_installer_no_hash() { awk 'NR==2{print $1, $2, $3, $5; next} {print}' "$1/image/installers.txt" > "$1/x" && mv "$1/x" "$1/image/installers.txt"; }
plant_mathlib_build() { echo 'in_container sh -c "cd /cache/project && lake build Mathlib"' >> "$1/steps/sample.sh"; }
plant_host_cargo_build() { echo 'cargo build --release' >> "$1/steps/sample.sh"; }
plant_bad_name() { echo 'docker run --rm --name skeleton-sample -v glassbox-skeleton-mathlib:/cache "$IMAGE" true' >> "$1/steps/sample.sh"; }

plant_unpinned_clone() { echo 'RUN git clone https://example.invalid/repl /opt/repl && cd /opt/repl && lake build' >> "$1/image/Dockerfile"; }

expect_pass
expect_fail "git clone with no commit pin" "clone-unpinned" plant_unpinned_clone
expect_fail "tag-only FROM" "tag-only-from" plant_tag_only_from
expect_fail "installer with no hash" "installer-no-hash" plant_installer_no_hash
expect_fail "lake build Mathlib line" "mathlib-build" plant_mathlib_build
expect_fail "host cargo build line" "host-build" plant_host_cargo_build
expect_fail "name without the glassbox- prefix" "name-prefix" plant_bad_name

if [ "$fails" -eq 0 ]; then echo "env-check-planted: all cases behaved as stated"; exit 0; fi
echo "env-check-planted: $fails case(s) did not behave as stated"; exit 1
