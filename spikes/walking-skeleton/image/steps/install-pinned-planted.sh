#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): the test for install-pinned.sh, the script the image build runs to fetch one pinned installer.
# It fails closed: a failed or partial fetch, or a file with the wrong hash, must stop it with a named message before
# anything is extracted or installed. Runs the real script with a fake `curl` first on PATH, in a scratch directory:
# no network, no docker, nothing outside the scratch directory is written.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
SCRIPT=${SCRIPT_UNDER_TEST:-$SPIKE_DIR/image/install-pinned.sh}
scratch=$(mktemp -d "${TMPDIR:-/tmp}/glassbox-installpinned.XXXXXX") || exit 2
trap 'rm -rf "$scratch"' EXIT
fails=0

mkdir -p "$scratch/shim" "$scratch/src/uv-x"
printf 'fake uv\n' > "$scratch/src/uv-x/uv"; printf 'fake uvx\n' > "$scratch/src/uv-x/uvx"
tar -czf "$scratch/good.tar.gz" -C "$scratch/src" uv-x
if command -v sha256sum >/dev/null 2>&1; then goodsha=$(sha256sum "$scratch/good.tar.gz" | awk '{print $1}'); else goodsha=$(shasum -a 256 "$scratch/good.tar.gz" | awk '{print $1}'); fi
printf 'uv 9.9.9 aarch64 %s https://example.invalid/uv.tar.gz\n' "$goodsha" > "$scratch/installers.txt"

# The fake curl: finds the output file after -o (or a flag group ending in o), then acts per FAKE_CURL.
cat > "$scratch/shim/curl" <<'EOF'
#!/bin/sh
out=""
while [ $# -gt 0 ]; do
  case "$1" in -o|-*o) if [ "$1" = "-o" ] || [ "${1#--}" = "$1" ]; then out=$2; shift; fi ;; esac
  shift
done
case "$FAKE_CURL" in
  fail22) exit 22 ;;
  wronghash) printf 'not the installer\n' > "$out"; exit 0 ;;
  partial) head -c 20 "$FAKE_GOOD" > "$out"; exit 18 ;;
  good) cp "$FAKE_GOOD" "$out"; exit 0 ;;
esac
exit 99
EOF
chmod +x "$scratch/shim/curl"

run_case() { # name mode want-message(or installs)
  rm -rf "$scratch/work" "$scratch/bin"; mkdir -p "$scratch/work" "$scratch/bin"
  out=$(FAKE_CURL="$2" FAKE_GOOD="$scratch/good.tar.gz" PIN_ARCH=aarch64 PINS_FILE="$scratch/installers.txt" WORK_DIR="$scratch/work" BIN_DIR="$scratch/bin" \
    PATH="$scratch/shim:$PATH" bash "$SCRIPT" uv 2>&1); rc=$?
  installed=$(ls "$scratch/bin" 2>/dev/null | wc -l | tr -d ' ')
  extracted=$(ls "$scratch/work" 2>/dev/null | grep -c 'uv-x' || true)
  if [ "$3" = installs ]; then
    if [ "$rc" -eq 0 ] && [ "$installed" -gt 0 ]; then echo "PASS $1: exit 0, installed"; else echo "FAIL $1: exit $rc, installed=$installed"; echo "$out"; fails=$((fails + 1)); fi
  elif [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q "$3" && [ "$installed" -eq 0 ] && [ "$extracted" -eq 0 ]; then
    echo "PASS $1: exit $rc, $3, nothing extracted or installed"
  else
    echo "FAIL $1: exit $rc, wanted non-zero with $3 and nothing extracted or installed (installed=$installed extracted=$extracted)"; echo "$out"; fails=$((fails + 1))
  fi
}

run_case "curl exits 22 and writes no file" fail22 fetch-failed
run_case "curl writes a partial file and exits 18" partial fetch-failed
run_case "curl exits 0 with a file of the wrong hash" wronghash hash-mismatch
run_case "control: the right hash" good installs

if [ "$fails" -eq 0 ]; then echo "install-pinned-planted: all cases behaved as stated"; exit 0; fi
echo "install-pinned-planted: $fails case(s) did not behave as stated"; exit 1
