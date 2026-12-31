"""Catalogue coherence: union marks, schemas that exist, enums that match, thresholds that name a limit (S0/WP2a R4).

Everything compared is read from the data (org/records.yaml, .gitattributes, org/lifecycle.yaml, org/signals.yaml,
ops/limits.yaml and the schemas), so a change in the data changes the verdict. A data file a rule needs that is missing
or unreadable is a finding `catalogue-data-unreadable` when records that need it exist; when nothing needs it the rule
says in `check -v` that it did not run.
"""

import fnmatch
import re
from pathlib import Path

from recordslib.findings import Finding
from recordslib.yamlio import YamlError, load_yaml

RULES = {
    "catalogue-union-unmarked": "a `merge: union` path of org/records.yaml that .gitattributes does not mark merge=union",
    "catalogue-union-stray": "a path marked merge=union in .gitattributes that org/records.yaml does not list as `merge: union`",
    "catalogue-schema-missing": "a schema named by the catalogue or a data file that is not in org/schemas (a record that exists is reported by `schema-missing`)",
    "catalogue-enum-state": "the lifecycle's states and the state enums of _defs.schema.yaml differ",
    "catalogue-enum-event": "the lifecycle's events and the event enum of worklog.schema.yaml differ",
    "catalogue-enum-trigger": "the alarm ids of org/signals.yaml and the trigger enum of alarm.schema.yaml differ",
    "catalogue-threshold-unresolved": "a threshold of org/signals.yaml that names no key in ops/limits.yaml",
    "catalogue-data-unreadable": "a data file the catalogue rules need is missing or unreadable while records that need it exist",
}

CATALOGUE = "org/records.yaml"
GITATTRIBUTES = ".gitattributes"
LIFECYCLE = "org/lifecycle.yaml"
SIGNALS = "org/signals.yaml"
LIMITS = "ops/limits.yaml"
SCHEMAS = "org/schemas"
DEFS = f"{SCHEMAS}/_defs.schema.yaml"
WORKLOG_SCHEMA = f"{SCHEMAS}/worklog.schema.yaml"
ALARM_SCHEMA = f"{SCHEMAS}/alarm.schema.yaml"
# Records whose schemas use the lifecycle's enums, and the alarm log that uses the trigger enum.
NEEDS_LIFECYCLE = ("worklog.schema.yaml", "plan.schema.yaml", "board.schema.yaml")
NEEDS_SIGNALS = ("alarm.schema.yaml",)
# Data files name their schema in a comment: `Schema: org/schemas/<name>.schema.yaml`.
DATA_GLOBS = ("org/*.yaml", "ops/*.yaml")
_SCHEMA_NAME = re.compile(r"org/schemas/([A-Za-z0-9_.-]+\.schema\.yaml)")


def _checkout(ctx) -> bool:
    """The root is a git checkout. Its data files always exist; a bare tree of records (no `.git`) is a test fixture
    that carries only some of them, so for a file that does not exist the rules say so in `check -v` instead."""
    return (ctx.root / ".git").exists()


class _Run:
    def __init__(self, ctx):
        self.ctx = ctx
        self.out: list[Finding] = []
        self._cache: dict[str, object] = {}

    def present(self, *schemas) -> bool:
        return any(r.schema in schemas for r in self.ctx.records)

    def yaml(self, rel, needed, why):
        """The parsed file, or None; a missing or unreadable file is a finding if `needed`, else a note."""
        if rel in self._cache:
            return self._cache[rel]
        f: Path = self.ctx.root / rel
        data, problem = None, None
        try:
            data = load_yaml(f.read_text(encoding="utf-8"))
        except FileNotFoundError:
            problem = "does not exist"
        except (OSError, UnicodeDecodeError, YamlError) as e:
            problem = f"cannot be read: {e}"
        if problem is None and not isinstance(data, (dict, list)):
            data, problem = None, "is empty or not a mapping"
        if problem is not None:
            # A file that exists and cannot be read is always a finding; one that does not exist is, where a
            # checkout (`.git`) holds records that need it. A bare tree of records is a test fixture.
            if needed and (problem != "does not exist" or _checkout(self.ctx)):
                self.out.append(
                    Finding(
                        "catalogue-data-unreadable",
                        rel,
                        None,
                        f"{rel} {problem}; {why}",
                    )
                )
            else:
                self.ctx.note(
                    f"catalogue rules for {rel} not run: it {problem}, and no record needs it"
                )
        self._cache[rel] = data
        return data


def _marks(text):
    """The path patterns of .gitattributes lines that carry `merge=union`."""
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        pattern, *attrs = line.split()
        if "merge=union" in attrs:
            out.append(pattern)
    return out


def _union(run):
    ctx = run.ctx
    specs = [
        r["path"]
        for r in ctx.catalogue["records"]
        if isinstance(r, dict) and r.get("merge") == "union"
    ]
    f = ctx.root / GITATTRIBUTES
    try:
        marks = _marks(f.read_text(encoding="utf-8"))
    except FileNotFoundError:
        have = any(r.spec.get("merge") == "union" for r in ctx.records)
        if have and _checkout(ctx):
            run.out.append(
                Finding(
                    "catalogue-data-unreadable",
                    GITATTRIBUTES,
                    None,
                    f"{GITATTRIBUTES} does not exist, so no union-merged log is marked merge=union (org/PROTOCOL.md §12)",
                )
            )
        else:
            ctx.note(
                f"catalogue union rules not run: {GITATTRIBUTES} does not exist (no union-merged log, or the root is not a git checkout)"
            )
        return
    except (OSError, UnicodeDecodeError) as e:
        run.out.append(
            Finding(
                "catalogue-data-unreadable",
                GITATTRIBUTES,
                None,
                f"{GITATTRIBUTES} cannot be read: {e}",
            )
        )
        return
    for path in specs:
        if not any(fnmatch.fnmatchcase(path, m) for m in marks):
            run.out.append(
                Finding(
                    "catalogue-union-unmarked",
                    CATALOGUE,
                    None,
                    f"{path} is `merge: union` but {GITATTRIBUTES} has no `{path} merge=union`",
                )
            )
    for m in marks:
        if not any(fnmatch.fnmatchcase(p, m) for p in specs):
            run.out.append(
                Finding(
                    "catalogue-union-stray",
                    GITATTRIBUTES,
                    None,
                    f"{m} is marked merge=union but org/records.yaml lists no `merge: union` path it covers",
                )
            )


def _schemas(run):
    ctx = run.ctx
    have = {id(r.spec) for r in ctx.records}
    for spec in ctx.catalogue["records"]:
        name = spec.get("schema")
        if (
            isinstance(name, str)
            and id(spec) not in have
            and not ctx.registry.exists(name)
        ):
            run.out.append(
                Finding(
                    "catalogue-schema-missing",
                    CATALOGUE,
                    None,
                    f"{spec['path']} names org/schemas/{name}, which does not exist",
                )
            )
    seen = set()
    for pattern in DATA_GLOBS:
        for f in sorted(ctx.root.glob(pattern)):
            rel = f.relative_to(ctx.root).as_posix()
            try:
                text = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for line in text.splitlines():
                if not line.startswith("#"):
                    continue
                for name in _SCHEMA_NAME.findall(line):
                    if (rel, name) not in seen and not ctx.registry.exists(name):
                        seen.add((rel, name))
                        run.out.append(
                            Finding(
                                "catalogue-schema-missing",
                                rel,
                                None,
                                f"{rel} names org/schemas/{name}, which does not exist",
                            )
                        )


def _enum(run, rel, path, why):
    """The enum list at `path` (keys) in a schema file, or None with a finding."""
    doc = run.yaml(rel, True, why)
    node = doc
    for key in path:
        node = node.get(key) if isinstance(node, dict) else None
    if isinstance(node, dict):
        node = node.get("enum")
    if not isinstance(node, list):
        if doc is not None:
            run.out.append(
                Finding(
                    "catalogue-data-unreadable",
                    rel,
                    None,
                    f"{rel} has no enum at {'/'.join(path)}; {why}",
                )
            )
        return None
    return [str(x) for x in node]


def _diff(run, rule, rel, label, expected, actual, source):
    for v in sorted(set(expected) - set(actual)):
        run.out.append(
            Finding(rule, rel, None, f"{label} has no `{v}`, which {source} has")
        )
    for v in sorted(set(actual) - set(expected)):
        run.out.append(
            Finding(rule, rel, None, f"{label} has `{v}`, which {source} does not")
        )


def _lifecycle(run):
    needed = run.present(*NEEDS_LIFECYCLE)
    doc = run.yaml(
        LIFECYCLE, needed, "the state and event enums cannot be compared with it"
    )
    if not isinstance(doc, dict):
        return
    wp, unit = doc.get("work_package"), doc.get("unit")
    other = doc.get("other_events")
    if not isinstance(wp, dict) or not isinstance(unit, dict):
        run.out.append(
            Finding(
                "catalogue-data-unreadable",
                LIFECYCLE,
                None,
                f"{LIFECYCLE} has no `work_package` and `unit` mappings",
            )
        )
        return
    why = f"the lifecycle ({LIFECYCLE}) cannot be compared with it"
    states = _enum(run, DEFS, ("$defs", "state"), why)
    ustates = _enum(run, DEFS, ("$defs", "unit_state"), why)
    events = _enum(run, WORKLOG_SCHEMA, ("properties", "event"), why)
    if states is not None:
        _diff(
            run,
            "catalogue-enum-state",
            DEFS,
            "$defs/state",
            list(wp),
            states,
            LIFECYCLE,
        )
    if ustates is not None:
        _diff(
            run,
            "catalogue-enum-state",
            DEFS,
            "$defs/unit_state",
            list(unit),
            ustates,
            LIFECYCLE,
        )
    if events is not None:
        want = {
            v.get("event")
            for v in (*wp.values(), *unit.values())
            if isinstance(v, dict) and v.get("event")
        }
        want |= set(other) if isinstance(other, dict) else set()
        _diff(
            run,
            "catalogue-enum-event",
            WORKLOG_SCHEMA,
            "the event enum",
            sorted(want),
            events,
            LIFECYCLE,
        )


def _dotted(doc, key):
    node = doc
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def _signals(run):
    needed = run.present(*NEEDS_SIGNALS)
    doc = run.yaml(
        SIGNALS, needed, "the trigger enum and the thresholds cannot be checked"
    )
    if not isinstance(doc, dict):
        return
    alarms = [a for a in doc.get("alarms") or [] if isinstance(a, dict)]
    triggers = _enum(
        run,
        ALARM_SCHEMA,
        ("properties", "trigger"),
        f"the alarm ids of {SIGNALS} cannot be compared with it",
    )
    if triggers is not None:
        _diff(
            run,
            "catalogue-enum-trigger",
            SIGNALS,
            "org/signals.yaml's alarm ids",
            triggers,
            [str(a.get("id")) for a in alarms],
            "alarm.schema.yaml's trigger enum",
        )
    keys = [(a.get("id"), k) for a in alarms for k in a.get("threshold") or []]
    if not keys:
        return
    limits = run.yaml(LIMITS, True, f"the thresholds of {SIGNALS} name keys in it")
    if not isinstance(limits, dict):
        return
    for alarm_id, key in keys:
        if not _dotted(limits, str(key)):
            run.out.append(
                Finding(
                    "catalogue-threshold-unresolved",
                    SIGNALS,
                    None,
                    f"alarm {alarm_id}: threshold `{key}` is not a key in {LIMITS}",
                )
            )


def run(ctx):
    r = _Run(ctx)
    _union(r)
    _schemas(r)
    _lifecycle(r)
    _signals(r)
    return r.out
