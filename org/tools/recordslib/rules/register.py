"""Register rules: who may sign each decision, the self-approval tiers, the audit window (S0/WP2a R7).

The mapping from a decision to its gate is data: each gate in org/gates.yaml that records in the register lists the
`decisions` it covers. A gate is exercised by its holder, or by whoever `exercised_by` names, except that for S0's own
work (`own_work`) the holder alone signs. Actor tokens map to the register's `by`: ACE is ACE, S0-gate is office, a PM
token (own-PM, S0-delivery, S10) is PM. `by: PM` is allowed only on a gate with `self_approval: true`, and then only
within org/gates.yaml `self_approval`.
"""

import re
from pathlib import Path

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.yamlio import YamlError, load_yaml, read_jsonl, split_frontmatter

RULES = {
    "register-by-gate": "a register entry's `by` is not one the gate for its decision allows (org/gates.yaml)",
    "register-pm-tier": "a `by: PM` approval outside the self-approval types, phase or the PM's own subsystem",
    "register-pm-unaudited": "a `by: PM` approval with no audit entry once older than the register audit cadence",
    "register-gate-field": "`gate` on a register entry that is not a `returned` decision",
    "register-record-missing": "a register entry's `record` names a delivery record that does not exist",
}

# A clock rule (S0/WP24-R5): `check` prints it as a warning; the watchdog's `audit-missed` (org/signals.yaml) is its backstop.
CLOCK_RULES = {"register-pm-unaudited": "audit-missed"}

REGISTER = "ops/logs/register.jsonl"
_AUDIT_DECISIONS = ("audit-exception", "audit-held")
_BY = {
    "ACE": "ACE",
    "S0-gate": "office",
    "own-PM": "PM",
    "S0-delivery": "PM",
    "S10": "PM",
}
_RETURNED_GATE = {
    "approval": "work-package-approval",
    "acceptance": "work-package-acceptance",
}


def _yaml(ctx, rel):
    f = ctx.root / rel
    try:
        return load_yaml(f.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, YamlError) as e:
        ctx.note(f"register rules not run: cannot read {rel}: {e}")
        return None


def _entries(ctx):
    """(line number, entry) of each register line that is a JSON object with a readable `ts` after the cutoff."""
    try:
        text = (ctx.root / REGISTER).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    for n, obj, err in read_jsonl(text):
        if err is not None or not isinstance(obj, dict):
            continue
        ts = parse_ts(obj.get("ts"))
        if ts is None or (ctx.cutoff is not None and ctx.cutoff.exempts(ts)):
            continue
        out.append((n, obj))
    return out


def _allowed_by(gate, subsystem):
    actors = [gate.get("held_by")]
    if gate.get("own_work") and subsystem == "S0":
        actors = [gate["own_work"]]
    elif gate.get("exercised_by"):
        actors.append(gate["exercised_by"])
    return {_BY[a] for a in actors if a in _BY}


def _gate_for(gates, entry):
    decision = entry.get("decision")
    cands = [g for g in gates if decision in (g.get("decisions") or [])]
    if decision == "returned" and len(cands) > 1:
        want = _RETURNED_GATE.get(entry.get("gate"), _RETURNED_GATE["acceptance"])
        cands = [g for g in cands if g["id"] == want] or cands
    return cands[0] if cands else None


def _package_facts(ctx, package):
    """(type, phase) of a package from its subsystem's plan, else its scope's front matter; (None, None) if unknown."""
    sub, _, wp = package.partition("/")
    plan = _yaml_quiet(ctx.root / "ops/work-packages" / sub / "plan.yaml")
    for row in (plan or {}).get("work_packages") or []:
        if isinstance(row, dict) and row.get("id") == package:
            return row.get("type"), row.get("phase")
    scope = ctx.root / "ops/work-packages" / sub / f"{wp}-scope-of-work.md"
    try:
        front = split_frontmatter(scope.read_text(encoding="utf-8"))
        data = load_yaml(front) if front is not None else None
    except (OSError, UnicodeDecodeError, YamlError):
        data = None
    if isinstance(data, dict):
        return data.get("type"), data.get("phase")
    return None, None


def _yaml_quiet(f: Path):
    try:
        data = load_yaml(f.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, YamlError):
        return None
    return data if isinstance(data, dict) else None


def _tier_problem(ctx, entry, sa):
    package = entry.get("package")
    if not isinstance(package, str):
        return "a self-approval names the package it approves"
    if package.partition("/")[0] != entry.get("subsystem"):
        return f"{package} is not a package of {entry.get('subsystem')}, the PM's own subsystem"
    ptype, phase = _package_facts(ctx, package)
    if ptype is None:
        return f"the type of {package} is not in its plan or scope, so the tier cannot be checked"
    allowed = set(sa.get("types") or [])
    for add in sa.get("phase_additions") or []:
        if add.get("phase") == phase and (
            (add.get("who") == "S0-delivery" and entry.get("subsystem") == "S0")
            or add.get("who") == "own-PM"
        ):
            allowed |= set(add.get("extra_types") or [])
    if ptype not in allowed:
        return f"{package} is {ptype} (phase {phase}); a PM may approve its own {sorted(allowed)} only"
    return None


def _audit_hours(ctx):
    limits = _yaml(ctx, "ops/limits.yaml") or {}
    raw = str((limits.get("cadence") or {}).get("register_audit", ""))
    m = re.fullmatch(r"every (\d+) hours?", raw.strip())
    if not m:
        ctx.note(
            f"register-pm-unaudited not run: cadence.register_audit {raw!r} is not 'every N hours'"
        )
        return None
    return int(m.group(1))


def run(ctx):
    gates_doc = _yaml(ctx, "org/gates.yaml")
    if not isinstance(gates_doc, dict):
        return
    gates = [g for g in gates_doc.get("gates") or [] if isinstance(g, dict)]
    sa = gates_doc.get("self_approval") or {}
    entries = _entries(ctx)
    hours = _audit_hours(ctx)
    audited = {
        e.get("corrects")
        for _, e in entries
        if e.get("decision") in _AUDIT_DECISIONS or e.get("by") == "auditor"
    }
    for n, e in entries:
        yield from _check_entry(ctx, n, e, gates, sa, audited, hours)


def _check_entry(ctx, n, e, gates, sa, audited, hours):
    gate = _gate_for(gates, e)
    by, decision = e.get("by"), e.get("decision")
    if gate is None:
        if by == "auditor" and decision not in _AUDIT_DECISIONS:
            yield Finding(
                "register-by-gate",
                REGISTER,
                n,
                f"`by: auditor` on {decision}: an auditor writes only audit-exception and audit-held, and decides nothing else",
            )
    else:
        allowed = _allowed_by(gate, e.get("subsystem"))
        if by == "PM" and gate.get("self_approval") and decision == "approved":
            problem = _tier_problem(ctx, e, sa)
            if problem:
                yield Finding("register-pm-tier", REGISTER, n, problem)
            yield from _unaudited(ctx, n, e, audited, hours)
        elif by not in allowed:
            who = ", ".join(sorted(allowed)) or "nobody in the register"
            yield Finding(
                "register-by-gate",
                REGISTER,
                n,
                f"`by: {by}` on {decision}: gate {gate['id']} allows by: {who} (org/gates.yaml)",
            )
    if "gate" in e and decision != "returned":
        yield Finding(
            "register-gate-field",
            REGISTER,
            n,
            f"`gate` is for a returned decision; this entry is {decision}",
        )
    rec = e.get("record")
    if isinstance(rec, str) and not (ctx.root / rec).is_file():
        yield Finding("register-record-missing", REGISTER, n, f"{rec} does not exist")


def _unaudited(ctx, n, e, audited, hours):
    if hours is None or e.get("ts") in audited:
        return
    ts = parse_ts(e.get("ts"))
    if ts is not None and (ctx.now - ts).total_seconds() > hours * 3600:
        yield Finding(
            "register-pm-unaudited",
            REGISTER,
            n,
            f"a `by: PM` approval with no audit entry after {hours} hours (decision audit-exception or audit-held, or by: auditor, `corrects` {e.get('ts')})",
        )
