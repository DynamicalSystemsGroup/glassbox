#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U5): runs INSIDE the container (network disabled). Builds the Lean artefact of each claim FILE of U6's plant table
# (`lean -o`, the `Claim.olean` of U6's separate form) and exports every declaration the table names for that file with Lean's own
# `leanexport` (`leanexport Claim -- decl decl ...`: U4's route restricted to the declarations, as U6 found). So the two theorems of the cast
# twin are ONE artefact (one export), which is what "the same artefact" of R4 means. Writes ONLY to stdout a tar stream of
# `<File>/export.ndjson`, `olean.sha256`, `build.exit`, `decls.txt` and `messages.ndjson`; logs go to stderr. The host step unpacks it
# into a scratch directory. No status is read or decided here; this produces the bytes the worker reads.
# usage: export-claims.sh [File ...]   (default: every file of lean-real/test/expected.txt)
set -u
D=/work/spikes/walking-skeleton/lean-real
export LEAN_PATH=$(cd /cache/project && lake env printenv LEAN_PATH)
echo "export-claims: $(lean --version | head -1); arch $(uname -m); $(nproc) CPUs, $(awk '/MemTotal/ {print $2}' /proc/meminfo) kB; Mathlib $(git -C /cache/project/.lake/packages/mathlib rev-parse HEAD 2> /dev/null || grep -A8 '"name": "mathlib"' /cache/project/lake-manifest.json | grep '"rev"' | head -1); $(leanexport --version 2> /dev/null | head -1)" >&2
W=/tmp/u5-art
rm -rf "$W"; mkdir -p "$W/out"
want=("$@")
X=/work/spikes/walking-skeleton/worker
# rows: group <TAB> file <TAB> decl <TAB> claims-dir ; U6's plant table (read by path) then this unit's own claims (test/extra-claims.txt)
table=$( { grep -v '^#' "$D/test/expected.txt" | grep -v '^$' | awk -F'\t' -v d="$D/claims" '{print $1 "\t" $2 "\t" $3 "\t" d}'
           grep -v '^#' "$X/test/extra-claims.txt" | grep -v '^$' | awk -F'\t' -v d="$X/claims" '{print "extra\t" $1 "\t" $2 "\t" d}'; } )
files=$(printf '%s\n' "$table" | cut -f2 | awk '!seen[$0]++')
for file in $files; do
  if [ ${#want[@]} -gt 0 ]; then
    hit=0; for w in "${want[@]}"; do [ "$w" = "$file" ] && hit=1; done
    [ "$hit" = 1 ] || continue
  fi
  decls=$(printf '%s\n' "$table" | awk -F'\t' -v f="$file" '$2 == f {print $3}' | tr '\n' ' ')
  P="$W/$file"; mkdir -p "$P"
  cdir=$(printf '%s\n' "$table" | awk -F'\t' -v f="$file" '$2 == f {print $4; exit}')
  cp "$cdir/$file.lean" "$P/Claim.lean"
  cd "$P"
  printf '{"version": "1.3.0", "packagesDir": ".lake/packages", "packages": [], "name": "claim", "lakeDir": ".lake", "fixedToolchain": false}\n' > lake-manifest.json
  printf 'name = "claim"\ndefaultTargets = ["Claim"]\n[[lean_lib]]\nname = "Claim"\n' > lakefile.toml
  echo "leanprover/lean4:v4.37.0" > lean-toolchain
  mkdir -p .lake/build/lib/lean
  s=$(date +%s)
  LEAN_PATH="$LEAN_PATH:$P/.lake/build/lib/lean" timeout 600 lean --json -o .lake/build/lib/lean/Claim.olean Claim.lean > messages.ndjson 2> build.err
  echo $? > build.exit
  if [ "$(cat build.exit)" != 0 ]; then echo "export-claims: $file: lean exit $(cat build.exit)" >&2; fi
  sha256sum .lake/build/lib/lean/Claim.olean 2>/dev/null | cut -d' ' -f1 > olean.sha256
  # shellcheck disable=SC2086
  LEAN_PATH="$LEAN_PATH:$P/.lake/build/lib/lean" timeout 600 lake env leanexport Claim -- $decls > export.ndjson 2> export.err
  ec=$?
  echo "export-claims: $file ($decls): build+export $(( $(date +%s) - s )) s, export $(wc -c < export.ndjson) bytes, exit $ec" >&2
  [ "$ec" = 0 ] || head -c 400 export.err >&2
  echo "$decls" > decls.txt
  mkdir -p "$W/out/$file"
  cp export.ndjson olean.sha256 build.exit messages.ndjson decls.txt "$W/out/$file/"
  cd /
done
# PLANT (test only, GB_PLANT=symlink|fifo|hardlink): what a hostile claim could leave in the output a host copies out of the container.
# symlink: export.ndjson of the first file becomes a symlink to an absolute path (the host must never follow it); hardlink: a second name for another output file.
if [ -n "${GB_PLANT:-}" ]; then
  first=$(ls "$W/out" | head -1)
  rm -f "$W/out/$first/export.ndjson"
  case "$GB_PLANT" in
    symlink) ln -s /etc/passwd "$W/out/$first/export.ndjson" ;;
    fifo) mkfifo "$W/out/$first/export.ndjson" ;;
    hardlink) ln "$W/out/$first/olean.sha256" "$W/out/$first/export.ndjson" ;;
  esac
fi
tar -C "$W/out" -c .
