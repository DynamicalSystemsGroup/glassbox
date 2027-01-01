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

# The manifest is made by cache-get, after the image exists: image-build's gate must not need it, the full check must.
# A fake docker first on PATH makes sure no case can reach a real docker call.
plant_no_manifest() { rm -f "$1/lean-project/lake-manifest.json"; }
mkdir -p "$scratch/shim" && printf '#!/bin/sh\necho DOCKER-CALLED\nexit 97\n' > "$scratch/shim/docker" && chmod +x "$scratch/shim/docker"

gate() { # root -> output in $out, status in $rc: image-build's gate only
  out=$(SPIKE_DIR="$1" REPO_ROOT="$1" PATH="$scratch/shim:$PATH" bash "$SPIKE_DIR/image/steps/image-build.sh" --check-only 2>&1)
  rc=$?
}

rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"; plant_no_manifest "$scratch/t"
gate "$scratch/t"
if [ "$rc" -eq 0 ] && ! printf '%s' "$out" | grep -q DOCKER-CALLED; then echo "PASS image-build gate without a manifest: exit 0"
else echo "FAIL image-build gate without a manifest: exit $rc"; echo "$out"; fails=$((fails + 1)); fi

rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"; plant_no_manifest "$scratch/t"; plant_tag_only_from "$scratch/t"
gate "$scratch/t"
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q tag-only-from && ! printf '%s' "$out" | grep -q DOCKER-CALLED; then echo "PASS image-build gate still refuses a tag-only FROM: exit $rc"
else echo "FAIL image-build gate still refuses a tag-only FROM: exit $rc"; echo "$out"; fails=$((fails + 1)); fi

rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"; plant_no_manifest "$scratch/t"
out=$(SPIKE_DIR="$scratch/t" REPO_ROOT="$scratch/t" PATH="$scratch/shim:$PATH" bash "$CHECK" --root "$scratch/t" --toolchain "$scratch/t/lean-toolchain" 2>&1); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q mathlib-manifest-missing; then echo "PASS full env-check without a manifest: exit $rc, mathlib-manifest-missing"
else echo "FAIL full env-check without a manifest: exit $rc"; echo "$out"; fails=$((fails + 1)); fi

# The logged architecture must be the one the image reports. A second fake docker answers `image inspect` and
# `run ... uname -m` (with $FAKE_ARCH); env-check's own docker calls go only to it.
mkdir -p "$scratch/shim2" && printf '#!/bin/sh\ncase "$1" in image) exit 0 ;; run) echo "$FAKE_ARCH" ;; *) exit 97 ;; esac\n' > "$scratch/shim2/docker" && chmod +x "$scratch/shim2/docker"
CHECK_UNDER_TEST=${CHECK_UNDER_TEST:-$CHECK}

arch_case() { # name image-arch log-arch want(pass|fail)
  rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"
  printf 'uname -m: %s\ncache fetch: no compilation\nvolume glassbox-skeleton-mathlib\n' "$3" > "$scratch/t/image/log.md"
  out=$(FAKE_ARCH="$2" PATH="$scratch/shim2:$PATH" bash "$CHECK_UNDER_TEST" --root "$scratch/t" --toolchain "$scratch/t/lean-toolchain" 2>&1); rc=$?
  if [ "$4" = pass ]; then
    if [ "$rc" -eq 0 ]; then echo "PASS $1: exit 0"; else echo "FAIL $1: exit $rc"; echo "$out"; fails=$((fails + 1)); fi
  elif [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q uname-unlogged; then echo "PASS $1: exit $rc, uname-unlogged"
  else echo "FAIL $1: exit $rc, wanted non-zero with uname-unlogged"; echo "$out"; fails=$((fails + 1)); fi
}
arch_case "image aarch64, log says only x86_64" aarch64 x86_64 fail
arch_case "image x86_64, log says only aarch64" x86_64 aarch64 fail
arch_case "control: image aarch64, log aarch64" aarch64 aarch64 pass

if [ "$fails" -eq 0 ]; then echo "env-check-planted: all cases behaved as stated"; exit 0; fi
echo "env-check-planted: $fails case(s) did not behave as stated"; exit 1
