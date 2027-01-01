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
# A commit ARG that the clone's checkout does not use: an unrelated ARG, and a checkout of a branch.
plant_clone_wrong_checkout() {
  sed 's|git checkout "\$REPL_COMMIT"|git checkout main|' "$1/image/Dockerfile" > "$1/x" && mv "$1/x" "$1/image/Dockerfile"
  echo 'ARG FOO_COMMIT=89abcdef0123456789abcdef0123456789abcdef' >> "$1/image/Dockerfile"
}
# A bare `lake build` (no target, so the default targets) outside the REPL's checkout directory.
plant_bare_lake_build_dockerfile() { echo 'RUN cd /cache/project && lake build' >> "$1/image/Dockerfile"; }
plant_bare_lake_build_inside() { mkdir -p "$1/image/inside" && printf '#!/bin/sh\ncd /cache/project && lake build\n' > "$1/image/inside/x.sh"; }
plant_bare_lake_build_step() { echo "in_container sh -c 'cd /cache/project && lake build'" >> "$1/steps/sample.sh"; }
# A fetch script that checks no hash anywhere.
plant_fetch_script_no_hash() { printf '#!/bin/bash\nset -e\ncurl -fsSL -o /tmp/x https://example.invalid/x\n' > "$1/image/fetch-x.sh"; }

expect_pass
expect_fail "git clone with no commit pin" "clone-unpinned" plant_unpinned_clone
expect_fail "clone checks out main while an unrelated 40-digit ARG exists" "clone-unpinned" plant_clone_wrong_checkout
expect_fail "bare lake build in the Dockerfile" "mathlib-build" plant_bare_lake_build_dockerfile
expect_fail "bare lake build in an inside script" "mathlib-build" plant_bare_lake_build_inside
expect_fail "bare lake build in a step" "mathlib-build" plant_bare_lake_build_step
expect_fail "a fetch script with no hash check" "fetch-no-hash" plant_fetch_script_no_hash
expect_fail "tag-only FROM" "tag-only-from" plant_tag_only_from
expect_fail "installer with no hash" "installer-no-hash" plant_installer_no_hash
expect_fail "lake build Mathlib line" "mathlib-build" plant_mathlib_build
expect_fail "host cargo build line" "host-build" plant_host_cargo_build
expect_fail "name without the glassbox- prefix" "name-prefix" plant_bad_name

# ---- the text-scan gaps the delta review found (D, E, A, C, B). The scans are text matching against our own agents,
# not a security boundary; these cases pin the phrasings listed. Each appends one line to the Dockerfile or a step. ----
PLANT_LINE=""
plant_df_line() { printf '%s\n' "$PLANT_LINE" >> "$1/image/Dockerfile"; }
plant_step_line() { printf '%s\n' "$PLANT_LINE" >> "$1/steps/sample.sh"; }
df_fail() { PLANT_LINE=$3; expect_fail "$1" "$2" plant_df_line; }
df_pass() { PLANT_LINE=$2; rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"; plant_df_line "$scratch/t"; run_check "$scratch/t"
  if [ "$rc" -eq 0 ]; then echo "PASS control $1: exit 0"; else echo "FAIL control $1: exit $rc"; echo "$out"; fails=$((fails + 1)); fi; }
step_fail() { PLANT_LINE=$3; expect_fail "$1" "$2" plant_step_line; }
step_pass() { PLANT_LINE=$2; rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"; plant_step_line "$scratch/t"; run_check "$scratch/t"
  if [ "$rc" -eq 0 ]; then echo "PASS control $1: exit 0"; else echo "FAIL control $1: exit $rc"; echo "$out"; fails=$((fails + 1)); fi; }

# D: a bare lake build with path or other options between lake and build
df_fail "bare build with lake -d DIR" mathlib-build 'RUN lake -d lean-project build'
df_fail "bare build with lake --dir=DIR" mathlib-build 'RUN lake --dir=lean-project build'
df_fail "bare build with lake --dir DIR" mathlib-build 'RUN lake --dir lean-project build'
df_fail "bare build with options before and after" mathlib-build 'RUN lake -q -d lean-project build -v'
step_fail "bare build with lake -d in a step" mathlib-build 'in_container lake -d /cache/project build'
step_fail "host lake -d DIR build" host-build 'lake -d /cache/project build GlassboxProbe'
step_pass "lake exe cache get in the container" 'in_container lake exe cache get'
df_pass "lake build with a target" 'RUN cd /cache/project && lake build GlassboxProbe'
df_pass "lake -d with a target" 'RUN lake -d /cache/project build GlassboxProbe'
# E: the REPL exemption is the command that builds in /opt/repl, not any line that mentions it
df_pass "lake -d /opt/repl build" 'RUN lake -d /opt/repl build'
df_pass "cd /opt/repl then lake build" 'RUN cd /opt/repl && lake build'
df_fail "echo /opt/repl, then another directory" mathlib-build 'RUN echo /opt/repl; cd lean-project && lake build'
df_fail "cd /opt/repl then cd elsewhere" mathlib-build 'RUN cd /opt/repl && cd /cache/project && lake build'
df_fail "cd /opt/repl then cd .." mathlib-build 'RUN cd /opt/repl; cd ..; lake build'
# A: a later definition of a commit ARG overrides the 40-digit one
df_fail "second ARG REPL_COMMIT=main" clone-unpinned 'ARG REPL_COMMIT=main'
df_fail "a *_COMMIT ARG with no 40-digit value" clone-unpinned 'ARG OTHER_COMMIT'
# C: phrasings of git clone
df_fail "git with two spaces before clone" clone-unpinned 'RUN git  clone https://example.invalid/x /opt/x'
df_fail "git -C / clone" clone-unpinned 'RUN git -C / clone https://example.invalid/x /opt/x'
df_fail "git -c k=v clone" clone-unpinned 'RUN git -c k=v clone https://example.invalid/x /opt/x'
df_pass "a clone checked out with git -C DIR checkout \${ARG}" 'RUN git clone https://example.invalid/x /opt/x && git -C /opt/x checkout ${REPL_COMMIT}'
# B: every checkout must use the pinned ARG
df_fail "checkout main then the pinned ARG" clone-unpinned 'RUN git clone https://example.invalid/x /opt/x && cd /opt/x && git checkout main && git checkout "$REPL_COMMIT"'
df_fail "a later RUN that checks out main" clone-unpinned 'RUN cd /opt/repl && git checkout main'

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
#
# The cache fetch and the volume are bound to evidence, not to log text: the results file cache-get writes
# (results/cache-get.txt: MATHLIB_COMPILE_LINES and the manifest's sha256) and `docker volume inspect`. The fake answers
# `volume inspect` for the exact name glassbox-skeleton-mathlib unless $FAKE_VOLUME is absent. The log here holds only
# the uname line, so a hand-typed cache or volume line could not help a case.
mkdir -p "$scratch/shim2" && printf '#!/bin/sh\ncase "$1" in image) exit 0 ;; run) echo "$FAKE_ARCH" ;; volume) [ "$2" = inspect ] && [ "$3" = glassbox-skeleton-mathlib ] && [ "${FAKE_VOLUME:-present}" = present ] && exit 0; exit 1 ;; *) exit 97 ;; esac\n' > "$scratch/shim2/docker" && chmod +x "$scratch/shim2/docker"
CHECK_UNDER_TEST=${CHECK_UNDER_TEST:-$CHECK}
# A PATH with the tools env-check needs but neither sha256sum nor shasum (links, so nothing is copied).
realbash=$(command -v bash)
mkdir -p "$scratch/tools"
for t in awk sed grep tr find sort head cat mkdir dirname basename rm cp ls wc date uname sh tail cut; do
  p0=$(command -v "$t" 2>/dev/null) && [ -n "$p0" ] && ln -sf "$p0" "$scratch/tools/$t"
done
hash256() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'; else shasum -a 256 "$1" | awk '{print $1}'; fi; }

# name want-finding(or pass) image-arch log-arch results-mode volume
full_case() {
  rm -rf "$scratch/t"; cp -R "$GOOD" "$scratch/t"
  printf 'uname -m: %s\n' "$4" > "$scratch/t/image/log.md"
  mkdir -p "$scratch/t/results"
  real=$(hash256 "$scratch/t/lean-project/lake-manifest.json")
  case "$5" in
    good) printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=%s\n' "$real" > "$scratch/t/results/cache-get.txt" ;;
    missing) ;;
    compiled) printf 'MATHLIB_COMPILE_LINES=3\nMANIFEST_SHA256=%s\n' "$real" > "$scratch/t/results/cache-get.txt" ;;
    stale) printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=%s\n' "0000000000000000000000000000000000000000000000000000000000000000" > "$scratch/t/results/cache-get.txt" ;;
    nohashline) printf 'MATHLIB_COMPILE_LINES=0\n' > "$scratch/t/results/cache-get.txt" ;;
    emptyhash) printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=\n' > "$scratch/t/results/cache-get.txt" ;;
  esac
  case "${7:-normal}" in
    nohashtool) p="$scratch/tools:$scratch/shim2" ;;
    hashtool) p="$scratch/tools:$scratch/shim2:$(dirname "$(command -v shasum 2>/dev/null || command -v sha256sum)")" ;;
    *) p="$scratch/shim2:$PATH" ;;
  esac
  out=$(FAKE_ARCH="$3" FAKE_VOLUME="$6" PATH="$p" "$realbash" "$CHECK_UNDER_TEST" --root "$scratch/t" --toolchain "$scratch/t/lean-toolchain" 2>&1); rc=$?
  if [ "$2" = pass ]; then
    if [ "$rc" -eq 0 ]; then echo "PASS $1: exit 0"; else echo "FAIL $1: exit $rc"; echo "$out"; fails=$((fails + 1)); fi
  elif [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q "$2"; then echo "PASS $1: exit $rc, $2"
  else echo "FAIL $1: exit $rc, wanted non-zero with $2"; echo "$out"; fails=$((fails + 1)); fi
}
full_case "image aarch64, log says only x86_64" uname-unlogged aarch64 x86_64 good present
full_case "image x86_64, log says only aarch64" uname-unlogged x86_64 aarch64 good present
full_case "no cache-get results file" cache-results-missing aarch64 aarch64 missing present
full_case "MATHLIB_COMPILE_LINES=3" cache-compiled aarch64 aarch64 compiled present
full_case "stale manifest hash in the results file" cache-manifest-stale aarch64 aarch64 stale present
full_case "cache volume absent" volume-missing aarch64 aarch64 good absent
full_case "results file without a MANIFEST_SHA256 line" cache-hash-missing aarch64 aarch64 nohashline present
full_case "results file with an empty MANIFEST_SHA256" cache-hash-missing aarch64 aarch64 emptyhash present
full_case "no sha256sum and no shasum on PATH" hash-tool-missing aarch64 aarch64 good present nohashtool
full_case "control: image, log, results and volume agree" pass aarch64 aarch64 good present
full_case "control: the restricted PATH works when a hash tool is present" pass aarch64 aarch64 good present hashtool

if [ "$fails" -eq 0 ]; then echo "env-check-planted: all cases behaved as stated"; exit 0; fi
echo "env-check-planted: $fails case(s) did not behave as stated"; exit 1
