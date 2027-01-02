#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U7): step `all-staging`. The test of one thing `all` does: on a clean checkout results/cache-get.txt is absent
# (it is untracked output of `cache-get`), and `env-check` needs it, so `all` stages it from the tracked copy results/u1/cache-get.txt,
# byte for byte and with no fetch, says so, and removes it afterwards ONLY if `all` itself made it. Each case runs the real `all.sh` in
# a scratch directory with a stand-in run.sh (it runs no step), so nothing of the repository is touched.
# Cases: (a) only the tracked copy -> staged, a line says so, the staged file is gone after; (b) the file already there -> left alone,
# still there after, nothing staged; (c) neither -> nothing staged, a line says so (the real `env-check` then fails: its own planted case
# "no cache-get results file" in env-check-planted shows that). Exit 0 only if every case behaves.
set -u
ALL="$SPIKE_DIR/hygiene/steps/all.sh"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/glassbox-all-staging.XXXXXX") || exit 2
trap 'rm -rf "$scratch"' EXIT
fails=0

mkcase() { # $1: case name; makes $scratch/$1/{spike,results/u1}; prints the case directory
  mkdir -p "$scratch/$1/spike" "$scratch/$1/results/u1"
  printf '#!/usr/bin/env bash\nexit 0\n' > "$scratch/$1/spike/run.sh"
  echo "$scratch/$1"
}
run_all() { # $1: case directory; runs all.sh over the stand-in, prints its output
  SPIKE_DIR="$1/spike" RESULTS_DIR="$1/results" ALL_STEPS="noop" bash "$ALL" 2>&1
}
want() { # $1: what; $2: 0 when the condition held
  if [ "$2" -eq 0 ]; then echo "ok: $1"; else echo "FAIL: $1"; fails=$((fails + 1)); fi
}

echo "== (a) only the tracked copy: staged byte for byte, announced, removed afterwards"
d=$(mkcase a)
printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=abc\n' > "$d/results/u1/cache-get.txt"
out=$(run_all "$d")
case "$out" in *"staged from the tracked copy"*) want "the line says it staged" 0 ;; *) want "the line says it staged" 1 ;; esac
[ ! -e "$d/results/cache-get.txt" ]; want "the staged file is removed after, as all made it" $?

echo "== (a2) the staged file exists DURING the run and equals the tracked copy"
d=$(mkcase a2)
printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=abc\n' > "$d/results/u1/cache-get.txt"
printf '#!/usr/bin/env bash\ncmp "%s/results/cache-get.txt" "%s/results/u1/cache-get.txt" && echo SAME-DURING-RUN\n' "$d" "$d" > "$d/spike/run.sh"
out=$(run_all "$d")
case "$out" in *SAME-DURING-RUN*) want "byte for byte the tracked copy while a step runs" 0 ;; *) want "byte for byte the tracked copy while a step runs" 1 ;; esac

echo "== (b) the file is already there: left alone and still there after"
d=$(mkcase b)
printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=abc\n' > "$d/results/u1/cache-get.txt"
printf 'MATHLIB_COMPILE_LINES=0\nMANIFEST_SHA256=fromcacheget\n' > "$d/results/cache-get.txt"
out=$(run_all "$d")
case "$out" in *"staged from the tracked copy"*) want "nothing staged over a file that exists" 1 ;; *) want "nothing staged over a file that exists" 0 ;; esac
[ -e "$d/results/cache-get.txt" ]; want "the existing file is still there (all did not make it, so all does not remove it)" $?
cmp -s "$d/results/cache-get.txt" "$d/results/u1/cache-get.txt"; rc=$?
[ "$rc" -ne 0 ]; want "the existing file is not overwritten by the tracked copy" $?

echo "== (c) neither: nothing staged, and a line says env-check will fail"
d=$(mkcase c)
out=$(run_all "$d")
case "$out" in *"neither"*) want "the line says neither exists" 0 ;; *) want "the line says neither exists" 1 ;; esac
[ ! -e "$d/results/cache-get.txt" ]; want "nothing was staged" $?

echo "all-staging: $fails failure(s)"
[ "$fails" -eq 0 ]
