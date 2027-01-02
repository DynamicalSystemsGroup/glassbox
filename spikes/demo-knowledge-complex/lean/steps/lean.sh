#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U2): the `lean` target (R5). Checks the hand-written definitions, the data modules and the claims
# with `lake env lean` in the image (route a: the claim's own process, to which the P2 hole applies) and writes
# lean/captures/. Exits 0 only if every claim is accepted and the captures were made. Never builds or fetches Mathlib: the
# container has no network and the Mathlib volume is read-only.
#   host:       writes the gate and capture sources (steps/statements.sh) into a per-run scratch, read-only for the container
#   container:  inside/check.sh compiles KC/* in order and runs the gate and the captures; its only writable mount is its
#               own scratch (/out); nothing trusted is writable in it
#   host:       after the container has exited, copies from the scratch, hashes, reads Lean's --json messages (severity and
#               position, never prose) and the AXIOMS lines, and writes captures/results.json
# Each claim's result is one of: accepted | rejected (...) | no result (...). Bash 3.2 compatible.
set -u
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
. "$STEPS_DIR/statements.sh"
MODS="KC/Cx KC/Basic KC/Data/Clean KC/Data/OpenTriangle KC/Data/Degenerate KC/Claims"

# The scratch must be under the checkout: the container runtime shares only the home tree with containers, not /tmp.
# It is gitignored (.scratch.*) and removed on exit.
mkdir -p "$LEAN_DIR"
SCR=$(mktemp -d "$LEAN_DIR/.scratch.XXXXXX")
NAMES_FILE=$SCR/container-names
trap cleanup EXIT
trap 'exit 130' INT TERM
mkdir -p "$SCR/in" "$SCR/out" "$SCR/res"
CAPD=$LEAN_DIR/captures
if [ -L "$CAPD" ]; then echo "lean: $CAPD is a symlink: refusing to write through it" >&2; exit 1; fi
mkdir -p "$CAPD"
rm -f "$CAPD"/results.json "$CAPD"/declarations.txt "$CAPD"/axioms.txt "$CAPD"/gate-output.jsonl "$CAPD"/build-output.jsonl

gen_gate > "$SCR/in/Gate.lean"; gen_decls > "$SCR/in/Decls.lean"; gen_axioms > "$SCR/in/Axioms.lean"
wait_for_load || exit 1
run_container lean check.sh -v "$SCR/in:/in:ro" -v "$SCR/out:/out" -e MODS="$MODS"
crc=$?
echo "lean: container exit $crc"
if [ -n "$(docker ps -a -q --filter "name=^glassbox-kc-lean-$$\$")" ]; then echo "lean: the container is still present" >&2; exit 1; fi
OUT=$SCR/out

# ---- helpers (host side, POSIX awk)
json_str() { # TEXT as a JSON string literal
  printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e "s/$(printf '\t')/\\\\t/g" \
    | awk 'BEGIN { printf "\"" } NR > 1 { printf "\\n" } { printf "%s", $0 } END { printf "\"" }'
}
jerr() { # FILE: "line col" of each error message in a lean --json output
  awk '/^\{/ && /"severity":"error"/ { l = 0; c = 0
         if (match($0, /"pos":\{"column":[0-9]+,"line":[0-9]+\}/)) { p = substr($0, RSTART, RLENGTH); split(p, a, /[^0-9]+/); c = a[2]; l = a[3] }
         print l, c }' "$1"
}
sha() { shasum -a 256 "$1" | awk '{print $1}'; }
in_list() { case " $2 " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

# ---- modules
MODROWS=""; BADMOD=""
for m in $MODS; do
  tag=$(printf '%s' "$m" | tr / .)
  row=$(awk -F'\t' -v m="$m" '$1 == m' "$OUT/build.tsv")
  if [ -z "$row" ]; then res="not run"; rc=null; secs=0; cmd=""
  else
    rc=$(printf '%s' "$row" | cut -f2); secs=$(printf '%s' "$row" | cut -f3); cmd=$(printf '%s' "$row" | cut -f4)
    if [ "$rc" -eq 0 ]; then res=accepted
    elif [ "$rc" -eq 124 ]; then res="no result (timeout)"
    elif [ "$rc" -eq 1 ] && [ -n "$(jerr "$OUT/mod-$tag.jsonl")" ]; then res=rejected
    else res="no result (crash)"; fi
  fi
  [ "$res" = accepted ] || { [ -n "$BADMOD" ] || BADMOD=$m; }
  echo "lean: module $m: $res"
  rec="{\"name\": $(json_str "$m"), \"result\": $(json_str "$res"), \"exit_code\": $rc, \"seconds\": $secs, \"command\": $(json_str "$cmd")}"
  if [ -z "$MODROWS" ]; then MODROWS=$rec; else MODROWS="$MODROWS, $rec"; fi
done
LEANV=$(cat "$OUT/lean-version" 2>/dev/null | head -1); MREV=$(cat "$OUT/mathlib-rev" 2>/dev/null | head -1)
PINOK=1
case "$LEANV" in "$LEAN_PIN"*) ;; *) PINOK=0; echo "lean: Lean version '$LEANV' is not the pin" >&2 ;; esac
[ "$MREV" = "$MATHLIB_PIN" ] || { PINOK=0; echo "lean: Mathlib rev '$MREV' is not the pin $MATHLIB_PIN" >&2; }

# ---- per-claim results
N=0
while IFS='|' read -r n _ _; do
  N=$((N + 1)); echo "no result (module ${BADMOD:-?} not accepted)" > "$SCR/res/$n.result"; : > "$SCR/res/$n.axioms"; echo false > "$SCR/res/$n.reported"
done <<< "$CLAIM_TABLE"

if [ -z "$BADMOD" ]; then
  # the gate: example k is on line 2 + k; an error there is a statement mismatch
  GJ=$OUT/gate.jsonl; jerr "$GJ" > "$SCR/gate.errs"
  k=0
  while IFS='|' read -r n _ _; do
    k=$((k + 1))
    line=$(grep -o "AXIOMS $n [^\"\\\\]*" "$GJ" | tail -1)
    if [ -n "$line" ]; then rep=true; axs=${line#"AXIOMS $n "}; else rep=false; axs=""; fi
    printf '%s\n' "$axs" > "$SCR/res/$n.axioms"; echo $rep > "$SCR/res/$n.reported"
    if awk -v L=$((2 + k)) '$1 == L { f = 1 } END { exit !f }' "$SCR/gate.errs"; then r="rejected (statement mismatch)"
    elif [ $rep = false ]; then r="no result (axiom inventory not reported)"
    else
      bad=""; for a in $axs; do in_list "$a" "$ALLOWED_AXIOMS" || bad="$bad $a"; done
      if [ -n "$bad" ]; then r="rejected (axiom outside the closed list:$bad)"; else r=accepted; fi
    fi
    echo "$r" > "$SCR/res/$n.result"
  done <<< "$CLAIM_TABLE"
elif [ "$BADMOD" = KC/Claims ] && [ -f "$OUT/mod-KC.Claims.jsonl" ]; then
  # attribute each error to the theorem whose text contains its line (theorem start lines are read from the source only to
  # attribute; the verdict is the error itself)
  grep -n -E '^theorem +[A-Za-z0-9_.]+' "$LEAN_DIR/KC/Claims.lean" | sed -E 's/^([0-9]+):theorem +([A-Za-z0-9_.]+).*/\1 \2/' > "$SCR/starts"
  jerr "$OUT/mod-KC.Claims.jsonl" | while read -r l c; do
    awk -v L="$l" '$1 <= L { nm = $2 } END { if (nm != "") print nm }' "$SCR/starts"
  done | sort -u > "$SCR/rejected-decls"
  while IFS='|' read -r n _ _; do
    short=${n#KC.Claims.}
    if grep -qx "$short" "$SCR/rejected-decls"; then echo "rejected (Lean reports an error in its proof)" > "$SCR/res/$n.result"
    else echo "no result (KC/Claims.lean was rejected)" > "$SCR/res/$n.result"; fi
  done <<< "$CLAIM_TABLE"
fi

# ---- captures: copied from the scratch, then hashed on the host (only when every module was accepted)
CAPROWS=""
addcap() { # FILE COMMAND RC
  rec="{\"file\": $(json_str "captures/$1"), \"command\": $(json_str "$2"), \"exit_code\": $3, \"sha256\": $(json_str "$(sha "$CAPD/$1")")}"
  if [ -z "$CAPROWS" ]; then CAPROWS=$rec; else CAPROWS="$CAPROWS, $rec"; fi
}
CAPFAIL=0
if [ -z "$BADMOD" ]; then
  for f in declarations.txt axioms.txt gate.jsonl; do
    row=$(awk -F'\t' -v f="$f" '$1 == f' "$OUT/cap.tsv")
    if [ -z "$row" ]; then CAPFAIL=1; continue; fi
    dest=$f; [ "$f" = gate.jsonl ] && dest=gate-output.jsonl
    cp "$OUT/$f" "$CAPD/$dest"
    crc2=$(printf '%s' "$row" | cut -f2)
    [ "$crc2" -eq 0 ] || CAPFAIL=1
    addcap "$dest" "$(printf '%s' "$row" | cut -f4)" "$crc2"
  done
fi
if [ -f "$OUT/build.tsv" ]; then
  : > "$CAPD/build-output.jsonl"
  for m in $MODS; do tag=$(printf '%s' "$m" | tr / .); [ -f "$OUT/mod-$tag.jsonl" ] && cat "$OUT/mod-$tag.jsonl" >> "$CAPD/build-output.jsonl"; done
  addcap build-output.jsonl "the module commands of modules[] in order, each with --json" 0
fi

# ---- results.json and the exit code
ALLOK=1; CLAIMROWS=""
while IFS='|' read -r n says s; do
  r=$(cat "$SCR/res/$n.result"); axs=$(cat "$SCR/res/$n.axioms"); rep=$(cat "$SCR/res/$n.reported")
  [ "$r" = accepted ] || ALLOK=0
  echo "lean: $n: $r"
  axl=""; for a in $axs; do if [ -z "$axl" ]; then axl=$(json_str "$a"); else axl="$axl, $(json_str "$a")"; fi; done
  rec="{\"name\": $(json_str "$n"), \"says\": $(json_str "$says"), \"statement\": $(json_str "$s"), \"route\": \"a\", \"result\": $(json_str "$r"), \"axioms\": [$axl], \"axioms_reported\": $rep, \"certifies\": $(json_str "$CERTIFIES")}"
  if [ -z "$CLAIMROWS" ]; then CLAIMROWS=$rec; else CLAIMROWS="$CLAIMROWS, $rec"; fi
done <<< "$CLAIM_TABLE"
[ "$PINOK" -eq 1 ] && [ "$CAPFAIL" -eq 0 ] && [ "$crc" -eq 0 ] || ALLOK=0
if [ "$ALLOK" -eq 1 ]; then OKW=true; else OKW=false; fi
{
  printf '{\n  "unit": "S0/WP25-U2",\n  "ok": %s,\n  "route": "a",\n' "$OKW"
  printf '  "lean_version": %s,\n  "mathlib_rev": %s,\n' "$(json_str "$LEANV")" "$(json_str "$MREV")"
  printf '  "modules": [%s],\n  "claims": [%s],\n  "captures": [%s],\n' "$MODROWS" "$CLAIMROWS" "$CAPROWS"
  printf '  "allowed_axioms": [%s],\n  "caveat": %s\n}\n' '"propext", "Classical.choice", "Quot.sound"' "$(json_str "$CAVEAT")"
} > "$CAPD/results.json"
if [ "$ALLOK" -eq 1 ]; then echo "lean: all claims accepted (route a)"; exit 0; fi
echo "lean: NOT all claims accepted (see captures/results.json)" >&2
exit 1
