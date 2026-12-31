"""Cross-references that can be resolved today (S0/WP2a R12).

Traces and `serves` resolve to the mission or to a scope that exists; `depends_on` in plan.yaml and board.yaml resolves to
a live package, a unit on a board or a named gate; a work package's blast zone lies inside its subsystem's `files`;
a capability has one owner. A rule whose input does not exist yet (a subsystem's scope.md, the capability map) reports
nothing and says so in `check -v`. A data file that is needed and missing or unreadable is `xref-data-unreadable`.
Records are found through the catalogue (by schema name), never by a path listed here.
"""

import re

from recordslib.findings import Finding
from recordslib.yamlio import YamlError, load_yaml, split_frontmatter

RULES = {
    "xref-trace-unresolved": "a `traces_to` or `serves` that names no mission id and no id in a scope that exists",
    "xref-depends-unresolved": "a `depends_on` in plan.yaml or board.yaml naming no live package, unit or named gate",
    "xref-blast-outside": "a work package blast zone not inside the `files` of its subsystem's scope.md",
    "xref-capability-owner": "a capability of the capability map with more than one entry or owner",
    "xref-data-unreadable": "a data file the cross-reference rules need is missing or unreadable while records that need it exist",
}

MISSION = "org/missions/1/mission.yaml"
GATES = "org/gates.yaml"
WP_SCOPE, SUB_SCOPE = "work-package-scope.schema.yaml", "subsystem-scope.schema.yaml"
PLAN, BOARD, CAPS = (
    "plan.schema.yaml",
    "board.schema.yaml",
    "capability-map.schema.yaml",
)

_MISSION_ID = re.compile(r"^(R-[1-9][0-9]*|MG[1-9][0-9]*|D-[1-9][0-9]*)$")
_SCOPE_ID = re.compile(r"^(S(?:[0-9]|10))(?:/(WP[0-9]+[a-z]?))?-([GDR])([0-9]+)$")
_PACKAGE = re.compile(
    r"^S(?:[0-9]|10)/WP[0-9a-z.+]+$"
)  # _defs.schema.yaml#/$defs/package
_UNIT = re.compile(r"^S(?:[0-9]|10)/WP[0-9]+[a-z]?-U[0-9]+$")


class _Run:
    def __init__(self, ctx):
        self.ctx = ctx
        self.out: list[Finding] = []
        self._cache: dict[str, object] = {}
        self._noted: set[str] = set()

    def note(self, text):
        if text not in self._noted:
            self._noted.add(text)
            self.ctx.note(text)

    def data(self, rel, why):
        """A data file that is needed now: its mapping, or None with a finding."""
        if rel not in self._cache:
            data, problem = None, None
            try:
                data = load_yaml((self.ctx.root / rel).read_text(encoding="utf-8"))
            except FileNotFoundError:
                problem = "does not exist"
            except (OSError, UnicodeDecodeError, YamlError) as e:
                problem = f"cannot be read: {e}"
            if problem is None and not isinstance(data, dict):
                problem = "is not a mapping"
            if problem is not None:
                data = None
                if problem != "does not exist" or (self.ctx.root / ".git").exists():
                    self.out.append(
                        Finding(
                            "xref-data-unreadable", rel, None, f"{rel} {problem}; {why}"
                        )
                    )
                else:
                    self.note(f"{rel} {problem} (not a git checkout): {why}")
            self._cache[rel] = data
        return self._cache[rel]

    def records(self, schema):
        """(record path, parsed content) of each record with this schema that can be read (the core reports the rest)."""
        for rec in self.ctx.records:
            if rec.schema != schema:
                continue
            try:
                text = rec.file.read_text(encoding="utf-8")
                if rec.kind == "md+frontmatter":
                    text = split_frontmatter(text)
                data = load_yaml(text) if text is not None else None
            except (OSError, UnicodeDecodeError, YamlError):
                data = None
            if data is None:
                self.note(f"{rec.path} skipped by the cross-references: not readable")
                continue
            yield rec.path, data


def _ids(items):
    return {i.get("id") for i in items or [] if isinstance(i, dict)}


def _mission_ids(run):
    doc = run.data(MISSION, "traces cannot be resolved to mission ids")
    if doc is None:
        return None
    return (
        _ids(doc.get("goals"))
        | _ids(doc.get("deliverables"))
        | _ids(doc.get("requirements"))
    )


def _scopes(run):
    """({'S3/WP1': (path, scope)}, {'S3': scope}) of the scopes that can be read."""
    wp, sub = {}, {}
    for path, data in run.records(WP_SCOPE):
        if isinstance(data, dict):
            parts = path.split("/")
            wp[f"{parts[2]}/{parts[3].split('-scope-of-work')[0]}"] = (path, data)
    for path, data in run.records(SUB_SCOPE):
        if isinstance(data, dict):
            sub[path.split("/")[2]] = data
    return wp, sub


def _own_ids(scope):
    return (
        _ids(scope.get("goals"))
        | _ids(scope.get("deliverables"))
        | _ids(scope.get("requirements"))
    )


def _resolve(run, mission, wp, sub, target):
    """None if `target` resolves, else why not (None-returning also when the rule cannot run)."""
    if not isinstance(target, str):
        return f"{target!r} is not an id"
    if _MISSION_ID.match(target):
        if mission is None:
            return None
        return None if target in mission else f"{target} is not an id in {MISSION}"
    m = _SCOPE_ID.match(target)
    if not m:
        return f"{target} is not a mission id (R-n, MGn, D-n) or a scope id (<S>-Rn, <S>/WPn-Rn)"
    s, n, letter, _ = m.groups()
    if n:
        found = wp.get(f"{s}/{n}")
        if found is None:
            return f"{target}: there is no scope file for {s}/{n}"
        scope = found[1]
        return (
            None
            if target in _own_ids(scope)
            else f"{target} is not an id in the scope of {s}/{n}"
        )
    scope = sub.get(s)
    if scope is None:
        run.note(f"traces to {s}-{letter}n not checked: {s} has no scope.md yet")
        return None
    ids = _ids(scope.get("deliverables")) | _ids(scope.get("requirements"))
    return None if target in ids else f"{target} is not an id in the scope.md of {s}"


def _traces(run):
    scopes = [(p, d) for s in (WP_SCOPE, SUB_SCOPE) for p, d in run.records(s)]
    if not scopes:
        return
    mission = _mission_ids(run)
    wp, sub = _scopes(run)
    for path, scope in scopes:
        refs = []
        for req in scope.get("requirements") or []:
            if isinstance(req, dict):
                refs += [
                    (f"requirement {req.get('id')} traces_to", t)
                    for t in req.get("traces_to") or []
                ]
        for dl in scope.get("deliverables") or []:
            if isinstance(dl, dict):
                refs += [
                    (f"deliverable {dl.get('id')} serves", t)
                    for t in dl.get("serves") or []
                ]
        for where, target in refs:
            why = _resolve(run, mission, wp, sub, target)
            if why:
                run.out.append(
                    Finding("xref-trace-unresolved", path, None, f"{where}: {why}")
                )


def _depends(run):
    rows = []  # (path, id, state, depends_on)
    for path, data in run.records(PLAN):
        rows += [
            (path, r.get("id"), r.get("state"), r.get("depends_on"))
            for r in (data.get("work_packages") or [])
            if isinstance(r, dict)
        ]
    for path, data in run.records(BOARD):
        rows += [
            (path, r.get("id"), r.get("state"), r.get("depends_on"))
            for r in (data if isinstance(data, list) else [])
            if isinstance(r, dict)
        ]
    live, dropped = set(), set()
    for _, i, state, _ in rows:
        (dropped if state == "dropped" else live).add(i)
    dropped -= live
    for path, i, _, deps in rows:
        for dep in deps or []:
            why = _dep_problem(run, dep, live, dropped, lambda: _gate_ids(run))
            if why:
                run.out.append(
                    Finding(
                        "xref-depends-unresolved",
                        path,
                        None,
                        f"{i} depends_on {dep!r}: {why}",
                    )
                )


def _gate_ids(run):
    doc = run.data(GATES, "a `gate:` dependency cannot be resolved")
    return None if doc is None else _ids(doc.get("named_gates"))


def _dep_problem(run, dep, live, dropped, gate_ids):
    if not isinstance(dep, str):
        return "not a string"
    if dep.startswith("gate:"):
        ids = gate_ids()
        if ids is None or dep[5:] in ids:
            return None
        return f"no gate named {dep[5:]} in {GATES} named_gates"
    if dep.startswith("contract:"):
        run.note(
            "contract: dependencies not checked: there are no interface contracts yet"
        )
        return None
    if _PACKAGE.match(dep) or _UNIT.match(dep):
        if dep in live:
            return None
        return "it is dropped" if dep in dropped else "no plan or board lists it"
    return "not a package, unit, contract:<id>@<version> or gate:<name>"


def _glob_regex(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out)


def _inside(zone, files):
    for f in files:
        if zone == f or _glob_regex(f).fullmatch(zone):
            return True
        if f.endswith("/") and zone.startswith(f):
            return True
    return False


def _blast(run):
    wp, sub = _scopes(run)
    for key, (path, scope) in sorted(wp.items()):
        s = key.partition("/")[0]
        sub_scope = sub.get(s)
        if sub_scope is None:
            run.note(f"blast zones of {s} not checked: {s} has no scope.md yet")
            continue
        files = [f for f in sub_scope.get("files") or [] if isinstance(f, str)]
        for zone in scope.get("blast_zone") or []:
            if isinstance(zone, str) and not _inside(zone, files):
                run.out.append(
                    Finding(
                        "xref-blast-outside",
                        path,
                        None,
                        f"blast zone {zone} is not inside the files of {s}'s scope.md",
                    )
                )


def _capabilities(run):
    maps = list(run.records(CAPS))
    if not maps:
        run.note(
            "capability owners not checked: docs/design/capability-map.yaml does not exist yet"
        )
        return
    for path, data in maps:
        owners: dict[str, list] = {}
        for e in data if isinstance(data, list) else []:
            if isinstance(e, dict):
                owners.setdefault(e.get("capability"), []).append(e.get("owner"))
        for cap, who in owners.items():
            if len(who) > 1:
                run.out.append(
                    Finding(
                        "xref-capability-owner",
                        path,
                        None,
                        f"capability {cap!r} is listed {len(who)} times, with owners {', '.join(map(str, who))}; it has exactly one",
                    )
                )


def run(ctx):
    r = _Run(ctx)
    _traces(r)
    _depends(r)
    _blast(r)
    _capabilities(r)
    return r.out
