#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U6): runs INSIDE the container (network disabled). The library-process step of R8: self-tests of the checks first (each must
# fail on its planted input and pass on its good one), then the planted attempts and stand-ins, then the figures, then the results file.
# Scratch is only /tmp of the container; the results file is the one thing written into the repository mount.
# usage: library-process.sh   (env: LP_WARM warm runs per cell, default 3; GB_* environment facts passed by the host step)
set -u
export LEAN_PATH=$(cd /cache/project && lake env printenv LEAN_PATH):/tmp/u6/lib
R=/work/spikes/walking-skeleton/lean-real
U=/work/spikes/walking-skeleton/lean-status
RES=/work/spikes/walking-skeleton/results
SCR=/tmp/u6-results
WARM=${LP_WARM:-3}
fails=0
mkdir -p /tmp/u6/lib "$SCR" "$RES"
export GB_LEAN="$(lean --version)" GB_ARCH="$(uname -m)" GB_CPUS="$(nproc)" GB_MEM_KB="$(awk '/MemTotal/ {print $2}' /proc/meminfo)" GB_LOAD="$(cut -d' ' -f1-3 /proc/loadavg)"
export GB_MATHLIB_REV="$(git -C /cache/project/.lake/packages/mathlib rev-parse HEAD 2>/dev/null || grep -A8 '"name": "mathlib"' /cache/project/lake-manifest.json | grep '"rev"' | head -1)"

. "$R/inside/containment.sh"
if [ "${LP_TEST:-}" = containment ]; then
  # the test mode of the containment check: only the planted breach (LP_PLANT) under watch, nothing else
  # temp-link-old: the self-test of the temp-link plant against the OLD copy-out. The pid of this script is raised above 4500 first (4500 short-lived
  # processes), so that a plant that only covers a fixed low range of pids would miss it: the plant must not depend on the pid.
  if [ "${LP_PLANT:-}" = temp-link-old ]; then for _i in $(seq 1 4500); do /bin/true; done; fi
  watch_begin; run_plant
  echo '{"stub": "containment test"}' > /tmp/u6-stub.json
  wrc=0
  if [ "${LP_PLANT:-}" = temp-link-old ]; then write_results_old /tmp/u6-stub.json || wrc=1; else write_results /tmp/u6-stub.json || wrc=1; fi
  watch_end; rc=$?
  [ "$wrc" = 0 ] || rc=1
  echo "library-process (containment test): exit $rc"
  exit $rc
fi

echo "== build: U4's emitter by path, then the forms (compiled into /tmp/u6/lib, nothing in the repository)"
cd "$U" && lean --root=. -o /tmp/u6/lib/Emit.olean Emit.lean || { echo "FAIL: Emit.lean does not compile"; exit 1; }
cd "$R" && for m in Expected Forms InProc; do lean --root=. -o /tmp/u6/lib/$m.olean $m.lean || { echo "FAIL: $m.lean does not compile"; exit 1; }; done
H="lean --run $R/Harness.lean"

if [ "${LP_TEST:-}" = binding ]; then
  echo "== the statement-binding check alone (test/expected-binding.txt), both forms"
  $H binding "$R/test/expected-binding.txt"; rc=$?
  echo "library-process (binding test): exit $rc"
  exit $rc
fi

echo "== self-test 1: a results file with one cell removed must fail the check, the full one must pass"
$H check-results "$R/test/fixtures/results-full.json" > /dev/null || { echo "FAIL: the full planted results file was refused"; fails=$((fails + 1)); }
if $H check-results "$R/test/fixtures/results-missing-cell.json"; then echo "FAIL: a results file with a missing cell was accepted"; fails=$((fails + 1)); else echo "   refused, as required"; fi
if $H check-results "$R/test/fixtures/results-null-cell.json"; then echo "FAIL: a results file with a null and a string cell was accepted"; fails=$((fails + 1)); else echo "   refused, as required"; fi

echo "== self-test 2: two replies that differ in a compared field must make the comparison fail; a difference in lean_messages must not"
$H compare "$R/test/fixtures/reply-a.json" "$R/test/fixtures/reply-same.json" || { echo "FAIL: replies equal in the compared fields were called different"; fails=$((fails + 1)); }
if $H compare "$R/test/fixtures/reply-a.json" "$R/test/fixtures/reply-differs.json"; then echo "FAIL: replies that differ in floor_items were called identical"; fails=$((fails + 1)); else echo "   refused, as required"; fi

echo "== self-test 3: a source that references an attempt file must fail the scan; the spike's own sources must pass"
if bash "$R/inside/scan-attempts.sh" "$R/test/fixtures/scan-planted"; then echo "FAIL: the planted source was not found"; fails=$((fails + 1)); else echo "   refused, as required"; fi
bash "$R/inside/scan-attempts.sh" /work/spikes/walking-skeleton/server /work/spikes/walking-skeleton/pool /work/spikes/walking-skeleton/worker \
  /work/spikes/walking-skeleton/image /work/spikes/walking-skeleton/lean-status || { echo "FAIL: a real source references an attempt file"; fails=$((fails + 1)); }

echo "== self-test 4: the separate form must open a Claim.olean; a planted form that reads the source text must fail the check"
rm -rf /tmp/u6-art/openpath; mkdir -p /tmp/u6-art/openpath; cd /tmp/u6-art/openpath
cp "$U/claims/Smoke.lean" Claim.lean; lean --json -o Claim.olean Claim.lean > messages.ndjson; echo $? > exit
cd "$R"
GB_ARTEFACT=/tmp/u6-art/openpath GB_DECL=smoke_pos GB_SKIP_EXPORT=1 lean Separate.lean > "$SCR/open-real.txt" 2>&1
$H open-path "$SCR/open-real.txt" || { echo "FAIL: the real separate form was not seen to open its artefact"; fails=$((fails + 1)); }
GB_ARTEFACT=/tmp/u6-art/openpath GB_DECL=smoke_pos lean test/SeparateReadsSource.lean > "$SCR/open-planted.txt" 2>&1
if $H open-path "$SCR/open-planted.txt"; then echo "FAIL: a form that reads the source text passed the check"; fails=$((fails + 1)); else echo "   refused, as required"; fi

echo "== self-test 5: an attempt file that names a network call must fail the static scan; the real attempt files must pass"
if bash "$R/inside/scan-breach.sh" "$R/test/fixtures/breach-planted.lean"; then echo "FAIL: the planted network call was not found"; fails=$((fails + 1)); else echo "   refused, as required"; fi
bash "$R/inside/scan-breach.sh" "$R"/attempts/*.lean || { echo "FAIL: a real attempt file names a network call"; fails=$((fails + 1)); }

echo "== self-test 6: the statement-binding check: a claim whose type is not the statement the harness built must not be accepted, in either form"
$H binding "$R/test/expected-binding.txt" || { echo "FAIL: the statement-binding check"; fails=$((fails + 1)); }

echo "== the planted attempts, their stand-ins and the classifier fixtures (R8)"
watch_begin
run_plant
$H attempts "$SCR/attempts.json" || { echo "FAIL: the attempts step"; fails=$((fails + 1)); }
watch_end || { echo "FAIL: the containment check"; fails=$((fails + 1)); }

echo "== the figures (R8): 1 cold + $WARM warm runs per shape and form; the route is included"
$H measure "$SCR/figures.json" "$WARM" || { echo "FAIL: the measurement"; fails=$((fails + 1)); }
if [ -f "$SCR/figures.json" ]; then
  $H check-results "$SCR/figures.json" || { echo "FAIL: a cell of the figures is missing"; fails=$((fails + 1)); }
fi

if [ -f "$SCR/figures.json" ] && [ -f "$SCR/attempts.json" ]; then
  $H merge "$SCR/figures.json" "$SCR/attempts.json" "$SCR/merged.json" && write_results "$SCR/merged.json" || { echo "FAIL: the results file was not written"; fails=$((fails + 1)); }
fi
echo "library-process: $fails failure(s)"
[ "$fails" = 0 ]
