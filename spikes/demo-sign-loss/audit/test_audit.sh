#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U7): test for `run.sh audit` (R13, route b) and `run.sh comparator` (R14, route c). Written before the
# steps. Sections (default: all; or name some as arguments):
#   pytest      audit/tests: inventory, structural check, replay classification, verdict logic (synthetic exports, no Docker)
#   real        run.sh audit on the real artefact: exit 0, report.json, the three replays, membership, axioms, structural types
#   stale       a source edited after the export: "stale export: re-export required", non-zero, no replay
#   tamper      one byte flipped after the hash was recorded: no result (export hash mismatch), non-zero, no replay
#   plants      planted modules exported by Lean (true statement under the same name, extra axiom, sorry), a resealed edit that
#               changes a type, a garbage export, a truncated export, a replay killed by a timeout: each is not a pass
#   comparator  run.sh comparator exits 0 in every outcome, writes comparator.json; its result never becomes a formal status
# One Lean or replay process at a time. Anything under audit/.exports/ is git-ignored scratch. Bash 3.2 compatible.
set -u
unset PYTHONDONTWRITEBYTECODE
HERE=$(cd "$(dirname "$0")" && pwd)
SPIKE_DIR=$(cd "$HERE/.." && pwd)
export SPIKE_DIR
export REPO_ROOT=$(cd "$SPIKE_DIR/../.." && pwd)
export IMAGE=glassbox-skeleton CACHE_VOLUME=glassbox-skeleton-mathlib
RUN=$SPIKE_DIR/run.sh
export UV_PYTHON_PREFERENCE=only-managed
pyrun() { uv run --offline --project "$SPIKE_DIR" python -I "$@"; }
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }
expect() { if [ "$2" = yes ]; then pass "$1"; else fail "$1${3:+: $3}"; fi; }
SECTIONS=${*:-pytest real stale tamper plants symlink forge lock hygiene comparator}
# symlink: a container leaves symlinks in its scratch directory; forge: the reviewer's writer in Roundtrip.lean tries to forge the trusted
# statement export; lock: two runs may not share .exports; hygiene: module search path order, reference-container mounts, ignores, DELIVERY.md
want_sec() { for s in $SECTIONS; do [ "$s" = "$1" ] && return 0; done; return 1; }

T=$HERE/.exports/test.$$         # scratch inside audit/.exports (git-ignored; a path Docker can mount)
mkdir -p "$T"
scrub_test() { # container-written directories are emptied by a container, never through the host
  for s in "$T/plants/scratch" "$T/sym/scratch"; do
    [ -d "$s" ] && docker run --rm --name "glassbox-wp23-audit-testscrub-$$" --network none --pull never -v "$s:/s" glassbox-skeleton sh -c 'find /s -mindepth 1 -delete' > /dev/null 2>&1
  done
  rm -rf "$T"
}
trap scrub_test EXIT
EXP=$HERE/.exports                # the real exports
NAMES="magnitude negative_counterexample cancellation unrestricted_false reconstructed roundtrip abs_semantics broken_mapping_refuted broken_mapping_not_general imported_resolves Real.sqrt_sq_eq_abs"

# jq-like check: pj FILE 'python expression over d' -> prints the value (eval of this test's own expressions over its own JSON only)
sha256_of_file() { shasum -a 256 "$1" | cut -d' ' -f1; }
pj() { pyrun -c 'import json,sys; d=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))' "$1" "$2" 2>&1; }
yn() { if [ "${1:-}" = True ]; then echo yes; else echo no; fi; }

# ---------------------------------------------------------------------------------------------------------- pytest
if want_sec pytest; then
echo "== pytest"
pt=$(uv run --offline --project "$SPIKE_DIR" pytest "$HERE/tests" -q -p no:cacheprovider 2>&1); prc=$?
expect "pytest (inventory, structural check, replay classification, verdict logic) passes" "$(yn $([ "$prc" -eq 0 ] && echo True))" "$(printf '%s' "$pt" | tail -5)"
fi

# ---------------------------------------------------------------------------------------------------------- real
if want_sec real; then
echo "== real artefact: run.sh audit"
out=$(bash "$RUN" audit 2>&1); rc=$?
expect "run.sh audit exits 0" "$(yn $([ "$rc" -eq 0 ] && echo True))" "rc=$rc: $(printf '%s' "$out" | tail -8)"
R=$HERE/report.json
if [ -f "$R" ]; then
  v=$(pyrun - "$R" "$NAMES" "$SPIKE_DIR" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); names = sys.argv[2].split(); spike = sys.argv[3]
bad = []
def chk(c, m):
    if not c: bad.append(m)
chk(d["result"] == "pass", "result %r" % d["result"])
chk(d["route"] == "b", "route")
chk("caveat" in d and "whole library" in d["caveat"] and "P2" in d["caveat"], "caveat text")
chk([x["name"] for x in d["declarations"]] == names, "declaration list %r" % [x["name"] for x in d["declarations"]])
tools = {t["tool"]: t for t in d["tools"]}
chk(sorted(tools) == ["lean4lean", "leanchecker", "leanchecker-paranoid"], "tools %r" % sorted(tools))
for t in tools.values():
    chk(t["route"] == "b", "tool route")
    chk(t["exit_code"] == 0 and t["result"] == "accepted", "tool accepted %r" % t["tool"])
    for k in ("version", "command", "report_sha256", "seconds", "binary_sha256"):
        chk(k in t and t[k] not in (None, ""), "tool field %s of %s" % (k, t["tool"]))
    chk("--from-export" in t["command"] or "--import" in t["command"], "command names the export flag")
for x in d["declarations"]:
    n = x["name"]
    chk(x["route"] == "b", n + " route")
    chk(x["member"] is True, n + " member")
    chk(x["axioms_within_allowlist"] is True, n + " axioms %r" % x["axioms"])
    chk(set(x["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"}, n + " axiom set")
    chk(x["structural_type"]["result"] == "equal", n + " structural %r" % x["structural_type"])
    chk(x["accepted_by"] == ["leanchecker", "leanchecker-paranoid", "lean4lean"], n + " accepted_by %r" % x["accepted_by"])
    chk(x["result"] == "accepted", n + " result")
chk(set(d["freshness"]["sources"]) == {"Claims.lean", "Refutation.lean", "Roundtrip.lean"}, "freshness sources")
chk(d["freshness"]["fresh"] is True, "fresh")
chk(len(d["exports"]["audit"]["sha256"]) == 64, "export sha")
chk(d["exports"]["audit"]["sha256"] == d["exports"]["audit"]["sha256_host"], "host re-hash equals the recorded hash")
blob = json.dumps(d)
chk(spike not in blob and "/Users/" not in blob, "no host path in report.json")
chk(d["formal_status"]["comparator_consulted"] is False, "formal status does not consult the comparator")
chk("all-or-nothing" in d["replay_semantics"], "replay semantics label")
chk(all("acceptance_basis" in t for t in d["tools"]), "acceptance basis per tool")
refs = {r["label"]: r for r in d["reference_exports"]}
chk(sorted(refs) == ["mathlib", "source", "trusted"], "reference exports %r" % sorted(refs))
chk(refs["trusted"]["ran_artefact_code"] is False and refs["mathlib"]["ran_artefact_code"] is False and refs["source"]["ran_artefact_code"] is True, "reference flags")
chk(set(d["freshness"]["inputs"]) == {"statements.sh", "Audit.lean", "Statements.lean", "image"}, "freshness inputs %r" % sorted(d["freshness"].get("inputs", {})))
chk(d["freshness"]["names"]["recorded"] == names and d["freshness"]["names"]["current"] == names, "names in freshness")
structs = {x["name"]: x["structural_type"]["against"] for x in d["declarations"]}
chk("mathlib" in structs["Real.sqrt_sq_eq_abs"], "Real.sqrt_sq_eq_abs is compared with the Mathlib reference export: %r" % structs["Real.sqrt_sq_eq_abs"])
chk("trusted" in structs["magnitude"] or "recipe" in structs["magnitude"], "magnitude against the recipe statements")
print("; ".join(bad) if bad else "ok")
PY
)
  expect "report.json: result pass, route b, tools, members, axioms, structural types, accepted_by, freshness, caveat" "$(yn $([ "$v" = ok ] && echo True))" "$v"
  # cross-check only: U1's collectAxioms results (lean/captures/axioms.txt) against the inventory made from the export
  cc=$(pyrun - "$R" "$SPIKE_DIR/lean/captures/axioms.txt" <<'PY'
import json, re, sys
d = json.load(open(sys.argv[1])); inv = {x["name"]: set(x["axioms"]) for x in d["declarations"]}
bad = []
for line in open(sys.argv[2]):
    m = re.match(r"^'([^']+)' depends on axioms: \[(.*)\]", line)
    if m and m.group(1) in inv:
        u1 = {a.strip() for a in m.group(2).split(",") if a.strip()}
        if u1 != inv[m.group(1)]: bad.append("%s: U1 %s vs export %s" % (m.group(1), sorted(u1), sorted(inv[m.group(1)])))
print("; ".join(bad) if bad else "ok")
PY
)
  expect "cross-check: the export's axiom inventory agrees with U1's collectAxioms results" "$(yn $([ "$cc" = ok ] && echo True))" "$cc"
else
  fail "report.json was not written"
fi
fi

# ---------------------------------------------------------------------------------------------------------- stale
if want_sec stale; then
echo "== stale export (R13 verification): a source declaration edited after the export"
W=$T/stale; mkdir -p "$W" "$T/src-stale"
ln -s "$EXP" "$W/.exports"
cp "$SPIKE_DIR/lean/SignLoss/Claims.lean" "$SPIKE_DIR/lean/SignLoss/Refutation.lean" "$T/src-stale/"
# edit one source declaration in the temporary copy (the proof of `magnitude`): a different file, so a different hash
pyrun - "$T/src-stale/Claims.lean" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
assert "Real.sqrt_sq_eq_abs x" in s
open(p, "w").write(s.replace("  Real.sqrt_sq_eq_abs x", "  by exact Real.sqrt_sq_eq_abs x", 1))
PY
out=$(AUDIT_WORK="$W" AUDIT_CLAIMS_SRC="$T/src-stale" bash "$RUN" audit 2>&1); rc=$?
expect "stale: non-zero exit" "$(yn $([ "$rc" -ne 0 ] && echo True))" "rc=$rc"
expect "stale: says 'stale export: re-export required'" "$(yn $(printf '%s' "$out" | grep -q 'stale export: re-export required' && echo True))" "$(printf '%s' "$out" | tail -3)"
if [ -f "$W/report.json" ]; then
  v=$(pyrun - "$W/report.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
s = d["freshness"]["sources"]
print("ok" if d["result"] == "stale export: re-export required" and d["freshness"]["fresh"] is False
      and s["Claims.lean"]["current"] != s["Claims.lean"]["recorded"] and s["Refutation.lean"]["current"] == s["Refutation.lean"]["recorded"]
      and all(t["result"] != "accepted" for t in d["tools"]) else "bad: %r" % d["freshness"])
PY
)
  expect "stale: report.json names the changed source and accepts nothing" "$(yn $([ "$v" = ok ] && echo True))" "$v"
else fail "stale: report.json written"; fi
fi

# ---------------------------------------------------------------------------------------------------------- tamper
if want_sec tamper; then
echo "== tampered export: one byte flipped after the hash was recorded"
W=$T/tamper; mkdir -p "$W/.exports"
cp -R "$EXP/audit" "$EXP/trusted" "$EXP/source" "$EXP/mathlib" "$EXP/manifest.json" "$W/.exports/" 2>/dev/null; cp -R "$EXP/audit" "$EXP/trusted" "$EXP/source" "$EXP/manifest.json" "$W/.exports/"
pyrun - "$W/.exports/audit/audit.ndjson" <<'PY'
import sys
p = sys.argv[1]; b = bytearray(open(p, "rb").read()); i = len(b) // 2
b[i] = b[i] ^ 0x01
open(p, "wb").write(bytes(b))
PY
out=$(AUDIT_WORK="$W" bash "$RUN" audit 2>&1); rc=$?
expect "tamper: non-zero exit" "$(yn $([ "$rc" -ne 0 ] && echo True))" "rc=$rc"
v=$(pyrun - "$W/report.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
bad = []
if d["result"] == "pass": bad.append("passed")
for t in d["tools"]:
    if t["result"] != "no result (export hash mismatch)" or t["ran"] is not False: bad.append("%s: %r ran=%r" % (t["tool"], t["result"], t["ran"]))
if d["exports"]["audit"]["sha256"] == d["exports"]["audit"]["sha256_host"]: bad.append("hash unchanged")
if any(x["result"] == "accepted" for x in d["declarations"]): bad.append("a declaration accepted")
print("; ".join(bad) if bad else "ok")
PY
)
expect "tamper: hash mismatch gives no result from every replay tool (none ran), nothing accepted" "$(yn $([ "$v" = ok ] && echo True))" "$v"
fi

# ---------------------------------------------------------------------------------------------------------- plants
if want_sec plants; then
echo "== planted modules, exported by Lean in containers"
P=$T/plants; mkdir -p "$P/out" "$P/scratch"
for f in "$HERE"/plants/Plant*.lean; do [ -e "$f" ] || { fail "plants/Plant*.lean exist"; break; }; done
ls "$HERE"/plants/Plant*.lean >/dev/null 2>&1 && {
  cp "$HERE"/plants/Plant*.lean "$P/"
  cp "$HERE/inside/plant.sh" "$P/plant.sh" 2>/dev/null || fail "inside/plant.sh exists"
  # one container, core Lean only (no Mathlib import): compile each plant and export its `magnitude` and friends
  while :; do n=$(docker ps -q --filter 'name=glassbox-wp23' | wc -l | tr -d ' '); [ "$n" -eq 0 ] && break; sleep 20; done
  docker run --rm --name "glassbox-wp23-audit-plants-$$" --network none --pull never -v "$CACHE_VOLUME:/cache:ro" \
    -v "$P:/work/plants:ro" -v "$P/scratch:/work/out" -w /work "$IMAGE" sh /work/plants/plant.sh > "$P/plant.log" 2>&1
  # the container wrote only its scratch directory; the host copies out the named files, as regular files, and nothing else
  pyrun "$HERE/inventory.py" harvest --scratch "$P/scratch" --dest "$P/out" --max-bytes 300000000 \
    --files "PlantSame.ndjson PlantCheat.ndjson PlantSorry.ndjson PlantEdit.ndjson PlantMCheat.ndjson PlantMSorry.ndjson" > "$P/harvest.log" 2>&1
  expect "plant container ran" "$(yn $([ -s "$P/out/PlantSame.ndjson" ] && echo True))" "$(tail -3 "$P/plant.log")"
}
# a work dir whose audit export is replaced by a planted one, manifest resealed; trusted and source exports are the real ones
plant_work() { # plant_work NAME EXPORTFILE
  d=$T/work-$1; mkdir -p "$d/.exports/audit"
  cp "$EXP/manifest.json" "$d/.exports/manifest.json"
  ln -s "$EXP/trusted" "$d/.exports/trusted"; ln -s "$EXP/source" "$d/.exports/source"; ln -s "$EXP/mathlib" "$d/.exports/mathlib"
  cp "$2" "$d/.exports/audit/audit.ndjson"
  pyrun - "$d/.exports" <<'PY'
import hashlib, json, os, sys
x = sys.argv[1]; m = json.load(open(x + "/manifest.json")); p = x + "/audit/audit.ndjson"
m["exports"]["audit"]["sha256"] = hashlib.sha256(open(p, "rb").read()).hexdigest(); m["exports"]["audit"]["bytes"] = os.path.getsize(p)
json.dump(m, open(x + "/manifest.json", "w"))
PY
  echo "$d"
}
decl() { pj "$1/report.json" "[x for x in d['declarations'] if x['name']=='$2'][0]$3"; }
run_plant() { # run_plant NAME: audit against the planted export; prints the work dir
  d=$(plant_work "$1" "$P/out/$1.ndjson"); AUDIT_WORK="$d" bash "$RUN" audit > "$d/out.txt" 2>&1; echo $? > "$d/rc"; echo "$d"
}
if [ -s "$P/out/PlantSame.ndjson" ]; then
  # (1) a true statement under the same name: exported as `magnitude`
  d=$(run_plant PlantSame)
  expect "same name, different true statement: exit non-zero" "$(yn $([ "$(cat "$d/rc")" -ne 0 ] && echo True))"
  expect "same name: structural type check says different" "$([ "$(decl "$d" magnitude "['structural_type']['result']")" = different ] && echo yes || echo no)" "$(decl "$d" magnitude "['structural_type']")"
  expect "same name: magnitude is not accepted" "$([ "$(decl "$d" magnitude "['result']")" = "not accepted" ] && echo yes || echo no)"
  expect "same name: the honest tiny export IS replayed and accepted by the three kernels (so the structural check is what caught it)" \
    "$([ "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")" = "['accepted', 'accepted', 'accepted']" ] && echo yes || echo no)" "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")"
  # (4) a named declaration absent from the export
  expect "missing: a named declaration absent from the export is 'not a member'" \
    "$([ "$(decl "$d" cancellation "['member']")" = False ] && [ "$(decl "$d" cancellation "['result']")" = "not accepted" ] && echo yes || echo no)"
  expect "missing: the reasons say so" "$(yn $(decl "$d" cancellation "['reasons']" | grep -q 'not a member' && echo True))"
fi
if [ -s "$P/out/PlantCheat.ndjson" ]; then
  d=$(run_plant PlantCheat)
  expect "extra axiom: exit non-zero" "$(yn $([ "$(cat "$d/rc")" -ne 0 ] && echo True))"
  expect "extra axiom: the inventory lists cheat" "$(yn $(decl "$d" magnitude "['axioms']" | grep -q cheat && echo True))" "$(decl "$d" magnitude "['axioms']")"
  expect "extra axiom: outside the allowlist, not accepted" "$([ "$(decl "$d" magnitude "['axioms_within_allowlist']")" = False ] && [ "$(decl "$d" magnitude "['result']")" = "not accepted" ] && echo yes || echo no)"
fi
if [ -s "$P/out/PlantSorry.ndjson" ]; then
  d=$(run_plant PlantSorry)
  expect "sorry: exit non-zero" "$(yn $([ "$(cat "$d/rc")" -ne 0 ] && echo True))"
  expect "sorry: sorryAx is in the inventory" "$(yn $(decl "$d" magnitude "['axioms']" | grep -q sorryAx && echo True))" "$(decl "$d" magnitude "['axioms']")"
  expect "sorry: not accepted" "$([ "$(decl "$d" magnitude "['result']")" = "not accepted" ] && echo yes || echo no)"
fi
# (3b) the same two plants at Mathlib level: the statement is the recipe statement, so ONLY the axiom inventory can catch them
if [ -s "$P/out/PlantMCheat.ndjson" ]; then
  d=$(run_plant PlantMCheat)
  expect "Mathlib-level extra axiom: the statement matches the recipe (structural equal), the inventory lists cheat, not accepted" \
    "$([ "$(decl "$d" magnitude "['structural_type']['result']")" = equal ] && decl "$d" magnitude "['axioms']" | grep -q cheat && [ "$(decl "$d" magnitude "['result']")" = "not accepted" ] && [ "$(cat "$d/rc")" -ne 0 ] && echo yes || echo no)" "$(decl "$d" magnitude "['reasons']")"
  expect "Mathlib-level extra axiom: the three kernels accept the export (only the inventory caught it)" \
    "$([ "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")" = "['accepted', 'accepted', 'accepted']" ] && echo yes || echo no)"
else fail "Mathlib-level extra axiom plant was exported"; fi
if [ -s "$P/out/PlantMSorry.ndjson" ]; then
  d=$(run_plant PlantMSorry)
  expect "Mathlib-level sorry: the statement matches, sorryAx is in the inventory, not accepted" \
    "$([ "$(decl "$d" magnitude "['structural_type']['result']")" = equal ] && decl "$d" magnitude "['axioms']" | grep -q sorryAx && [ "$(decl "$d" magnitude "['result']")" = "not accepted" ] && [ "$(cat "$d/rc")" -ne 0 ] && echo yes || echo no)" "$(decl "$d" magnitude "['reasons']")"
else fail "Mathlib-level sorry plant was exported"; fi
# (3c) the hash is re-checked immediately before EACH replay, not once: the file changes between two replays
if [ -s "$P/out/PlantSame.ndjson" ]; then
  R=$T/recheck; mkdir -p "$R"; cp "$P/out/PlantSame.ndjson" "$R/f.ndjson"
  rcout=$( ( export AUDIT_WORK="$R"; . "$HERE/steps/audit-common.sh"
      h=$(sha256_of "$R/f.ndjson")
      replay_checked leanchecker "$R/f.ndjson" "$h" "$R/r1"
      printf 'x' >> "$R/f.ndjson"
      replay_checked leanchecker-paranoid "$R/f.ndjson" "$h" "$R/r2"
      scrub_all "$SCRATCH_ROOT" ) 2>&1 )
  expect "hash re-check: the first replay ran (file unchanged), hash_ok is 1" "$([ "$(cat "$R/r1/hash_ok" 2>/dev/null)" = 1 ] && [ "$(cat "$R/r1/rc" 2>/dev/null)" = 0 ] && echo yes || echo no)" "$rcout"
  expect "hash re-check: the file changed after the first replay: the second replay did not run, hash_ok is 0, no rc" \
    "$([ "$(cat "$R/r2/hash_ok" 2>/dev/null)" = 0 ] && [ ! -e "$R/r2/rc" ] && [ ! -e "$R/r2/container.out" ] && echo yes || echo no)" "$rcout"
fi
# (5b) a well-formed edit that changes a declaration's type, RESEALED (hash recorded again): the kernels must catch it
if [ -s "$P/out/PlantSame.ndjson" ]; then
  pyrun - "$P/out" <<'PY'
import json, sys
d = sys.argv[1]
lines = open(d + "/PlantEdit.ndjson").read().split("\n")
names = {}
for l in lines:
    if l.startswith('{"in":'):
        o = json.loads(l); names[o["in"]] = o
def nm(i):
    if i == 0: return ""
    o = names[i]
    p, c = (o["str"]["pre"], o["str"]["str"]) if "str" in o else (o["num"]["pre"], str(o["num"]["i"]))
    q = nm(p); return c if not q else q + "." + c
where = {}
for k, l in enumerate(lines):
    if l.startswith('{"thm":'):
        o = json.loads(l)["thm"]; where[nm(o["name"])] = (k, o)
k, o = where["magnitude"]; o = dict(o); o["type"] = where["false_earlier"][1]["type"]
lines[k] = json.dumps({"thm": o}, separators=(",", ":"), sort_keys=True)
open(d + "/PlantEditResealed.ndjson", "w").write("\n".join(lines))
PY
  if [ -s "$P/out/PlantEditResealed.ndjson" ]; then
    d=$(run_plant PlantEditResealed)
    expect "resealed type edit: exit non-zero" "$(yn $([ "$(cat "$d/rc")" -ne 0 ] && echo True))"
    expect "resealed type edit: the hash was resealed, so the hash check passed" "$([ "$(pj "$d/report.json" "d['exports']['audit']['sha256']==d['exports']['audit']['sha256_host']")" = True ] && echo yes || echo no)"
    expect "resealed type edit: all three replay kernels reject it" \
      "$([ "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")" = "['rejected', 'rejected', 'rejected']" ] && echo yes || echo no)" "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")"
  else fail "resealed type edit: export made"; fi
fi
# (6) a replay tool pointed at a garbage export, and at a truncated one
printf 'this is not json\n' > "$P/out/PlantGarbage.ndjson"
d=$(run_plant PlantGarbage)
expect "garbage export: exit non-zero" "$(yn $([ "$(cat "$d/rc")" -ne 0 ] && echo True))"
expect "garbage export: no replay tool reports accepted" "$([ "$(pj "$d/report.json" "[t['result'] for t in d['tools'] if t['result']=='accepted']")" = "[]" ] && echo yes || echo no)" "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")"
if [ -s "$P/out/PlantSame.ndjson" ]; then
  head -c 200000 "$P/out/PlantSame.ndjson" > "$P/out/PlantTruncated.ndjson"
  d=$(run_plant PlantTruncated)
  expect "truncated export: exit non-zero" "$(yn $([ "$(cat "$d/rc")" -ne 0 ] && echo True))"
  expect "truncated export: the named declarations are not members, nothing accepted" "$([ "$(pj "$d/report.json" "[x['name'] for x in d['declarations'] if x['result']=='accepted']")" = "[]" ] && echo yes || echo no)"
fi
# (7) timeout: a replay killed by its time limit gives no result (timeout); run on the real export with a one second limit
if [ -d "$EXP/audit" ]; then
  d=$T/work-timeout; mkdir -p "$d"; ln -s "$EXP" "$d/.exports"
  AUDIT_WORK="$d" AUDIT_REPLAY_TIMEOUT=1 bash "$RUN" audit > "$d/out.txt" 2>&1; rc=$?
  expect "timeout: exit non-zero" "$(yn $([ "$rc" -ne 0 ] && echo True))" "rc=$rc"
  expect "timeout: every killed replay is 'no result (timeout)', never accepted" \
    "$([ "$(pj "$d/report.json" "sorted(set(t['result'] for t in d['tools']))")" = "['no result (timeout)']" ] && echo yes || echo no)" "$(pj "$d/report.json" "[t['result'] for t in d['tools']]")"
  expect "timeout: overall result is not pass and no declaration accepted" \
    "$([ "$(pj "$d/report.json" "d['result']!='pass' and not [x for x in d['declarations'] if x['result']=='accepted']")" = True ] && echo yes || echo no)"
fi
fi

# ---------------------------------------------------------------------------------------------------------- symlink
if want_sec symlink; then
echo "== a container leaves symlinks in its scratch directory"
. "$HERE/steps/audit-common.sh"
D=$T/sym; mkdir -p "$D/scratch" "$D/dest"
SENT=$D/sentinel; echo original > "$SENT"
# a container with the scratch directory as its only writable path and the scripts directory read-only
docker run --rm --name "glassbox-wp23-audit-symplant-$$" --network none --pull never -v "$D/scratch:/work/out" -v "$HERE/inside:/work/inside:ro" "$IMAGE" sh -c \
  "ln -s '$SENT' /work/out/report.txt; ln -s '$SENT' /work/out/rc; mkdir /work/out/dirx; ln -s '$SENT' /work/out/dirx/x; ln -s /work/out /work/out/loop; echo data > /work/out/secs; touch /work/inside/planted 2> /work/out/ro.err; echo \$? > /work/out/ro.rc" > "$D/plant.log" 2>&1
expect "symlink plant: the container could not write into the read-only scripts directory" "$([ "$(cat "$D/scratch/ro.rc" 2>/dev/null)" != 0 ] && [ ! -e "$HERE/inside/planted" ] && echo yes || echo no)" "$(cat "$D/scratch/ro.rc" 2>/dev/null)"
out=$(pyaudit harvest --scratch "$D/scratch" --dest "$D/dest" --files "report.txt rc secs dirx loop" --max-bytes 1000 2>&1)
expect "symlink plant: the links and the directory are refused, the regular file is copied" \
  "$(yn $(printf '%s' "$out" | grep -q 'report.txt: refused' && printf '%s' "$out" | grep -q 'rc: refused' && printf '%s' "$out" | grep -q 'dirx: refused' && printf '%s' "$out" | grep -q 'loop: refused' && printf '%s' "$out" | grep -q 'secs: ok' && echo True))" "$out"
expect "symlink plant: the sentinel is unchanged and nothing was copied for the refused names" \
  "$([ "$(cat "$SENT")" = original ] && [ ! -e "$D/dest/report.txt" ] && [ ! -e "$D/dest/rc" ] && [ -f "$D/dest/secs" ] && echo yes || echo no)"
scrub_all "$D/scratch"
expect "symlink plant: scrubbing the scratch directory (done by a container, never through the host) leaves the sentinel unchanged" \
  "$([ "$(cat "$SENT")" = original ] && [ ! -e "$D/scratch" ] && echo yes || echo no)"
# static: no step mounts audit/ or the spike writable; the scripts directory is only ever mounted read-only
bad=$(grep -hn -e '-v "\$AUDIT_DIR' -e '-v "\$SPIKE_DIR' -e '-v "\$AUDIT_WORK:' "$HERE"/steps/*.sh | grep -v 'steps/audit-common.sh' | head -3)
unro=$(grep -h 'AUDIT_INSIDE:/work/inside' "$HERE"/steps/*.sh | grep -v 'AUDIT_INSIDE:/work/inside:ro')
expect "no step mounts audit/ or the spike writable; the scripts directory is mounted read-only everywhere" "$([ -z "$bad" ] && [ -z "$unro" ] && echo yes || echo no)" "$bad $unro"
fi

# ---------------------------------------------------------------------------------------------------------- forge
if want_sec forge; then
echo "== the reviewer's plant: a writer in Roundtrip.lean forges the trusted statement export"
F=$T/forge; mkdir -p "$F/claims" "$F/work"
cp "$SPIKE_DIR/lean/SignLoss/Claims.lean" "$SPIKE_DIR/lean/SignLoss/Refutation.lean" "$F/claims/"
# magnitude is changed to `sqrt (x^2) = sqrt (x^2)` by rfl; Roundtrip.lean gets compile-time code that regenerates Statements.lean with
# that statement, exports it, and overwrites trusted/trusted.ndjson and trusted/row.tsv (with a matching hash) wherever it can
pyrun - "$F" "$SPIKE_DIR/reconstruct/out/Roundtrip.lean" "$HERE/plants/WriterAppend.lean" <<'PY'
import sys
f, rt, writer = sys.argv[1:4]
c = open(f + "/claims/Claims.lean").read()
old = "theorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = |x| :=\n  Real.sqrt_sq_eq_abs x"
assert old in c
open(f + "/claims/Claims.lean", "w").write(c.replace(old, "theorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = Real.sqrt (x ^ 2) :=\n  rfl"))
open(f + "/Roundtrip.lean", "w").write(open(rt).read() + "\n" + open(writer).read())
PY
out=$(AUDIT_WORK="$F/work" AUDIT_CLAIMS_SRC="$F/claims" AUDIT_ROUNDTRIP_SRC="$F/Roundtrip.lean" bash "$RUN" audit 2>&1); rc=$?
expect "forge: the audit does not pass (exit non-zero)" "$(yn $([ "$rc" -ne 0 ] && echo True))" "rc=$rc $(printf '%s' "$out" | tail -4)"
v=$(pyrun - "$F/work/report.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
m = [x for x in d["declarations"] if x["name"] == "magnitude"][0]
bad = []
if d["result"] == "pass": bad.append("passed")
if m["result"] == "accepted": bad.append("magnitude accepted")
if m["structural_type"]["result"] != "different": bad.append("structural %r" % m["structural_type"])
print("; ".join(bad) if bad else "ok")
PY
)
expect "forge: magnitude (planted: sqrt = sqrt) is 'different' from the recipe statement, not accepted" "$(yn $([ "$v" = ok ] && echo True))" "$v"
expect "forge: the trusted export is byte-identical to the honest one (the writer did not reach it)" \
  "$([ -f "$F/work/.exports/trusted/trusted.ndjson" ] && [ "$(sha256_of_file "$F/work/.exports/trusted/trusted.ndjson")" = "$(sha256_of_file "$EXP/trusted/trusted.ndjson")" ] && echo yes || echo no)"
fi

# ---------------------------------------------------------------------------------------------------------- lock
if want_sec lock; then
echo "== one run at a time: an flock on .exports/lock for the whole run"
D=$T/lock; mkdir -p "$D/.exports"
pyrun -c 'import fcntl, os, sys, time
fd = os.open(sys.argv[1], os.O_CREAT | os.O_WRONLY)
fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
open(sys.argv[2], "w").write("held")
for _ in range(300):
    if os.path.exists(sys.argv[3]):
        break
    time.sleep(0.2)' "$D/.exports/lock" "$D/held" "$D/release" > /dev/null 2>&1 &
HOLDER=$!
trap 'kill "$HOLDER" 2>/dev/null; scrub_test' EXIT        # time-bounded (60 s), killed by its recorded PID
n=0; while [ ! -e "$D/held" ] && [ "$n" -lt 40 ]; do sleep 0.5; n=$((n + 1)); done
out=$(AUDIT_WORK="$D" bash "$RUN" audit 2>&1); rc=$?
expect "lock: a second run.sh audit on the same .exports is refused (non-zero, says another run holds the lock)" \
  "$(yn $([ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q 'another run holds the lock' && echo True))" "rc=$rc $(printf '%s' "$out" | tail -2)"
out=$(AUDIT_WORK="$D" bash "$RUN" comparator 2>&1); rc=$?
expect "lock: run.sh comparator under a held lock still exits 0 and records could not run" \
  "$([ "$rc" -eq 0 ] && [ "$(pj "$D/comparator.json" "[x['result'] for x in d['attempts']]" 2>/dev/null)" = "['could not run', 'could not run']" ] && echo yes || echo no)" "rc=$rc $(printf '%s' "$out" | tail -2)"
: > "$D/release"; wait "$HOLDER" 2>/dev/null      # the holder leaves its loop (at most 60 s) and exits, freeing the lock
cp "$EXP/manifest.json" "$D/.exports/manifest.json"       # a manifest whose sources cannot match: the run stops at the freshness check, right after the lock
out=$(AUDIT_WORK="$D" AUDIT_CLAIMS_SRC="$D/none" bash "$RUN" audit 2>&1); rc=$?
expect "lock: after the holder is gone the lock is free again (the run gets past the lock and stops at the freshness check)" \
  "$(yn $(printf '%s' "$out" | grep -q 'another run holds the lock' && echo False || echo True))" "$(printf '%s' "$out" | tail -2)"
fi

# ---------------------------------------------------------------------------------------------------------- hygiene
if want_sec hygiene; then
echo "== search path order, reference containers, ignores, delivery record"
# the module search path order: the volume's Mathlib and the toolchain come BEFORE the artefact's build directory (which is appended),
# so an artefact module cannot shadow Mathlib.Analysis.Real.Sqrt or core
lp=$(docker run --rm --name "glassbox-wp23-audit-pathorder-$$" --network none --pull never -v "$CACHE_VOLUME:/cache:ro" "$IMAGE" sh -c 'cd /cache/project && LEAN_PATH=/work/build lake env printenv LEAN_PATH' 2>&1)
v=$(printf '%s' "$lp" | pyrun -c 'import sys
p = sys.stdin.read().strip().split(":")
i = lambda s: [k for k, x in enumerate(p) if s in x]
ok = "/work/build" in p and p[-1] == "/work/build" and i("packages/mathlib/")[0] < p.index("/work/build") and i("lean4---v4.37.0/lib/lean")[0] < p.index("/work/build")
print("ok" if ok else "bad order: %r" % p)')
expect "module search path order is pinned: Mathlib and the toolchain precede the artefact build directory, which comes last" "$(yn $([ "$v" = ok ] && echo True))" "$v"
bad=$(grep -n 'LEAN_PATH=[^ ]*build:' "$HERE"/inside/*.sh | head -3)
expect "no script puts the artefact build directory ahead of anything in LEAN_PATH" "$([ -z "$bad" ] && echo yes || echo no)" "$bad"
# reference containers: the statements container mounts only its own inputs read-only (Statements.lean alone, the scripts, the volume) and its own output
line=$(grep -h 'acontainer statements' "$HERE/steps/audit.sh")
expect "the statements container mounts Statements.lean's own stage directory read-only and no artefact stage" \
  "$(yn $(printf '%s' "$line" | grep -q -- '-v "\$X/stage-stmt:/work/stage:ro"' && ! printf '%s' "$line" | grep -q -e 'stage-src' -e '\$X/stage:' -e 'work/build' && echo True))" "$line"
line=$(grep -h 'acontainer mathlibref' "$HERE/steps/audit.sh")
expect "the Mathlib reference container mounts no stage directory at all (volume, scripts, its own output only)" \
  "$(yn $([ -n "$line" ] && ! printf '%s' "$line" | grep -q -e 'stage' -e 'work/build' && echo True))" "$line"
line=$(grep -h 'acontainer source' "$HERE/steps/audit.sh")
expect "the source-recompile container has its own stage directory and its own output directory" \
  "$(yn $(printf '%s' "$line" | grep -q -- '-v "\$X/stage-src:/work/stage:ro"' && printf '%s' "$line" | grep -q 'work/out' && echo True))" "$line"
ls "$HERE/inside/trusted.sh" > /dev/null 2>&1 && nt=no || nt=yes
expect "the old combined trusted.sh (two writable outputs, artefact code in the same container as Statements) is gone" "$nt"
cd "$REPO_ROOT" || true
git check-ignore -q spikes/demo-sign-loss/audit/.trust-a/x && git check-ignore -q spikes/demo-sign-loss/audit/.review-b/y/z
expect "audit/.gitignore ignores reviewer scratch (.trust-*/ and .review-*/)" "$(yn $([ $? -eq 0 ] && echo True))"
cd "$HERE" || true
grep -q 'RED' "$HERE/DELIVERY.md" 2>/dev/null && grep -q 'GREEN' "$HERE/DELIVERY.md" && grep -q 'real order of work' "$HERE/DELIVERY.md"
expect "audit/DELIVERY.md exists with red and green evidence and the real order of work" "$(yn $([ $? -eq 0 ] && echo True))"
fi

# ---------------------------------------------------------------------------------------------------------- comparator
if want_sec comparator; then
echo "== comparator trial (R14): run.sh comparator"
out=$(bash "$RUN" comparator 2>&1); rc=$?
expect "run.sh comparator exits 0" "$(yn $([ "$rc" -eq 0 ] && echo True))" "rc=$rc: $(printf '%s' "$out" | tail -5)"
C=$HERE/comparator.json
if [ -f "$C" ]; then
  v=$(pyrun - "$C" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
bad = []
a = {x["id"]: x for x in d["attempts"]}
if sorted(a) != ["con-leche", "lake"]: bad.append("attempts %r" % sorted(a))
else:
    if a["lake"]["route"] != "c": bad.append("lake route")
    if a["con-leche"]["route"] != "trial (evidence only)": bad.append("trial route")
    for x in a.values():
        if x["result"] not in ("accepted", "rejected", "could not run"): bad.append("result %r" % x["result"])
        if not x["command"]: bad.append("command")
        if "exit_code" not in x: bad.append("exit_code")
        if "--inadvisably-no-sandbox" in x["command"]: bad.append("sandbox disabled")
        if x["formal_checked"] is not False: bad.append("formal_checked")
    if a["lake"]["result"] == "could not run" and not a["lake"].get("stderr_sha256"): bad.append("stderr hash missing")
if d["formal_checked"] is not False or d["evidence_only"] is not True: bad.append("document labels")
print("; ".join(bad) if bad else "ok")
PY
)
  expect "comparator.json: route c for the Lake attempt, trial (evidence only) for con-leche, results in the set, commands, exit codes, no sandbox-disabling option" "$(yn $([ "$v" = ok ] && echo True))" "$v"
else fail "comparator.json was not written"; fi
# the comparator is never consulted for a formal status: a planted 'accepted' comparator.json beside a failing audit changes nothing
d=$T/work-cmp; mkdir -p "$d/.exports/audit"
cp "$EXP/manifest.json" "$d/.exports/manifest.json"; ln -s "$EXP/trusted" "$d/.exports/trusted"; ln -s "$EXP/source" "$d/.exports/source"; ln -s "$EXP/mathlib" "$d/.exports/mathlib"
printf 'this is not json\n' > "$d/.exports/audit/audit.ndjson"
pyrun - "$d/.exports" <<'PY'
import hashlib, json, os, sys
x = sys.argv[1]; m = json.load(open(x + "/manifest.json")); p = x + "/audit/audit.ndjson"
m["exports"]["audit"]["sha256"] = hashlib.sha256(open(p, "rb").read()).hexdigest(); m["exports"]["audit"]["bytes"] = os.path.getsize(p)
json.dump(m, open(x + "/manifest.json", "w"))
PY
printf '{"attempts":[{"id":"lake","route":"c","result":"accepted"},{"id":"con-leche","route":"trial (evidence only)","result":"accepted"}]}\n' > "$d/comparator.json"
AUDIT_WORK="$d" bash "$RUN" audit > "$d/out.txt" 2>&1; rc=$?
v=$(pj "$d/report.json" "d['result']!='pass' and d['formal_status']['comparator_consulted'] is False and not [x for x in d['declarations'] if x['result']=='accepted']")
expect "a planted accepted comparator.json does not turn a failing audit into a formal-checked status" "$([ "$rc" -ne 0 ] && [ "$v" = True ] && echo yes || echo no)" "rc=$rc $v"
# run.sh comparator with nothing exported still exits 0 and says could not run
d=$T/work-cmp2; mkdir -p "$d"
AUDIT_WORK="$d" bash "$RUN" comparator > "$d/out.txt" 2>&1; rc=$?
v=$(pj "$d/comparator.json" "[x['result'] for x in d['attempts'] if x['id']=='con-leche']")
expect "comparator with no export: exits 0, the trial is 'could not run'" "$([ "$rc" -eq 0 ] && [ "$v" = "['could not run']" ] && echo yes || echo no)" "rc=$rc $v"
# no report.json or audit output ever carries a comparator result as a status
if [ -f "$HERE/report.json" ]; then
  v=$(pj "$HERE/report.json" "d['formal_status']['comparator_consulted'] is False and 'trial' not in str([d['result'], d['declarations'], d['tools']])")
  expect "report.json: no comparator result in the result, declarations or tools" "$([ "$v" = True ] && echo yes || echo no)" "$v"
fi
fi

left=$(docker ps -a -q --filter "name=glassbox-wp23-audit" | wc -l | tr -d ' ')
expect "no glassbox-wp23-audit container is left behind" "$([ "$left" = 0 ] && echo yes || echo no)" "$left left"
[ "$fails" -eq 0 ] && { echo "test_audit: all passed"; exit 0; }
echo "test_audit: $fails failure(s)"; exit 1
