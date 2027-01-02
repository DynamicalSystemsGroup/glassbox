#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U5): sourced by audit.sh. Bash 3.2 compatible. Adapted from WP23's audit/steps/audit-common.sh (copied and
# re-tested here, not imported). Every container is launched through hygiene/policy.sh (policy_docker_run): this file writes no
# docker flag. KC_LEAN_DIR (tests) points at a scratch copy of lean/ whose KC/ sources are audited.
AUDIT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$AUDIT_DIR/../lean/steps/lib.sh"        # LEAN_DIR, IMAGE, CACHE_VOLUME, policy.sh, wait_for_load, cleanup, HARD
. "$STEPS_DIR/statements.sh"               # CLAIM_TABLE (the harness's Exprs), ALLOWED_AXIOMS, the pins
AUDIT_INSIDE=$AUDIT_DIR/inside
# the persisted export (8 MB: more than the package's own size test allows inside the spike folder), its manifest and stages: in a
# scratch at the checkout root, outside the spike folder. The root .gitignore has no `.scratch.*` rule, so the step writes a
# `.gitignore` holding `*` inside it. Nothing mounts it: the replays mount a host copy made inside the policy scratch.
X=${KC_AUDIT_X:-$(git -C "$AUDIT_DIR" rev-parse --show-toplevel)/.scratch.kc-audit-export}
REPORT=${KC_AUDIT_REPORT:-$AUDIT_DIR/report.json}
REPORTS_DIR=$(dirname "$REPORT")/reports
PYAUDIT() { UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$SPIKE_DIR" python -I "$AUDIT_DIR/kcaudit.py" "$@"; }

# the names of the seven claims, as one line
claim_line() { claim_names | tr '\n' ' ' | sed 's/ $//'; }
stmt_line() { for n in $(claim_names); do printf 'stmt_%s ' "${n##*.}"; done | sed 's/ $//'; }

# The trusted reference source: one DEFINITION per claim, `def stmt_<n> : Prop := <statement>`, whose value is the Expr the harness
# built (the same mkConst/mkApp code as the route (a) gate). No axiom enters the environment. It imports no claim file. The one
# `run_cmd` below only calls Lean's own `addDecl` on Exprs the harness built: it parses nothing and elaborates no claim text. The
# kernel checks each statement is a well-formed Prop. KCStmts is compiled only by the `stmts` container, never by the claims build.
gen_stmts_lean() {
  printf 'import Lean\nimport KC.Basic\nimport KC.Data.Clean\nimport KC.Data.OpenTriangle\nimport KC.Data.Degenerate\nopen Lean Elab Command\n\n'
  printf 'run_cmd do\n  let stmts : List (Name × Expr) := [\n'
  first=1
  while IFS='|' read -r n _ _ e; do
    if [ $first -eq 1 ]; then first=0; else printf ',\n'; fi
    printf '    (`stmt_%s, %s)' "${n##*.}" "$e"
  done <<< "$CLAIM_TABLE"
  printf '\n  ]\n  for (n, ty) in stmts do\n    liftCoreM <| addDecl (Declaration.defnDecl { name := n, levelParams := [], type := mkSort levelZero, value := ty, hints := ReducibilityHints.abbrev, safety := DefinitionSafety.safe })\n'
}

# the host-side hash pins of the hand-written definitions (as lean/steps/lean.sh): a changed or linked file gives a non-empty list
pins_bad() {
  for pair in "KC/Cx.lean:$PIN_CX" "KC/Basic.lean:$PIN_BASIC"; do
    f=${pair%%:*}; want=${pair##*:}
    if [ -L "$LEAN_DIR/$f" ] || [ ! -f "$LEAN_DIR/$f" ] || [ "$(shasum -a 256 "$LEAN_DIR/$f" | awk '{print $1}')" != "$want" ]; then printf '%s ' "$f"; fi
  done
}

# Lean-heavy work runs one process at a time on this machine: wait while any other glassbox-kc- container is running (other units
# run Lean prints), then the load wait of lean/steps/lib.sh.
wait_for_idle() {
  w=0
  while [ -n "$(docker ps -q --filter name=glassbox-kc- 2>/dev/null)" ]; do
    [ "$w" -ge 1800 ] && { echo "audit: another glassbox-kc- container is still running after 30 minutes: not starting" >&2; return 1; }
    echo "audit: another glassbox-kc- container is running: waiting" >&2
    sleep 20; w=$((w + 20))
  done
}

# audit_run TAG POLICY-REQUEST-OPTIONS... -- sh SCRIPT [ARGS]: one container, only through policy_docker_run, named glassbox-kc-audit-*;
# the Mathlib volume and audit/inside are read-only mounts added here; a host watchdog removes it after HARD seconds.
audit_run() {
  tag=$1; shift
  name="glassbox-kc-audit-$tag-$$"
  echo "$name" >> "$NAMES_FILE"
  wait_for_idle || return 1
  wait_for_load || return 1
  policy_docker_run --scratch-id "$SCR_ID" --name "$name" --image "$IMAGE" --workdir /work \
    --env KC_LEAN_TIMEOUT="$LIMIT" \
    --mount "$CACHE_VOLUME" /cache ro --mount "$AUDIT_INSIDE" /work/inside ro "$@" &
  dpid=$!
  ( sleep "$HARD"; docker rm -f "$name" >/dev/null 2>&1 ) >/dev/null 2>&1 &
  wpid=$!
  CHILD_PIDS="$dpid $wpid"
  wait "$dpid"; arc=$?
  pkill -P "$wpid" 2>/dev/null; kill "$wpid" 2>/dev/null; wait "$wpid" 2>/dev/null
  CHILD_PIDS=
  if [ -n "$(docker ps -a -q --filter "name=^$name\$")" ]; then echo "audit: container $name is still present" >&2; return 1; fi
  return "$arc"
}

# plain_dir DIR: succeeds if DIR holds only regular files and directories (nothing the host would follow): the container's output is
# untrusted, and a symlink, fifo or device in it is refused before any read.
plain_dir() { [ -z "$(find "$1" ! -type f ! -type d 2>&1)" ]; }
