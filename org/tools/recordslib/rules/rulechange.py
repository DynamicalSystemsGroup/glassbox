"""Rule changes against schema and diff (S0/WP2a R11; org/gates.yaml rules-and-library, IN-ACE-9).

For each org/*.yaml and org/schemas/*.yaml that differs between the base (`--base`, default the cutoff commit of
org/records.yaml) and HEAD: the file at HEAD parses and validates against its schema (a schema file: is a valid JSON
Schema); every record that validated against the old schemas still validates against the new ones, unless the register
holds a `call` or `scope-revised` entry whose evidence names the schema; and some register entry names the file.
A register entry names a file when its path appears in `evidence` followed by no path character (`org/gates.yaml.bak` does not
name `org/gates.yaml`). Superseded log lines are not excluded from the orphan check, so it may over-report, never under-report.
Without history the rule reports `history-unavailable` (R18, recordslib/rules/history.py).
"""

import re
import tempfile
from pathlib import Path

from recordslib.cutoff import parse_ts
from recordslib.errors import ToolError
from recordslib.findings import Finding
from recordslib.rules import history
from recordslib.schemas import SchemaRegistry
from recordslib.yamlio import YamlError, load_yaml, read_jsonl, split_frontmatter

RULES = {
    "rule-change-unlogged": "an org/*.yaml or org/schemas/*.yaml changed since the base with no register entry naming the file",
    "rule-change-invalid": "a changed org/*.yaml or schema that does not parse, break its schema, or is not a valid JSON Schema",
    "rule-change-orphans": "a schema change after which a record that validated before no longer does, with no logged call naming the schema",
}

REGISTER = "ops/logs/register.jsonl"
_CHANGED = re.compile(r"^org/(?:[^/]+\.yaml|schemas/[^/]+\.yaml)$")
_EXCUSING = ("call", "scope-revised")


def _show(root, rev, rel):
    r = history.git(root, "show", f"{rev}:{rel}")
    return r.stdout if r is not None and r.returncode == 0 else None


def _changed(root, base):
    r = history.git(
        root, "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--", "org"
    )
    if r is None or r.returncode != 0:
        raise ToolError(
            f"git diff {base} HEAD failed: {r.stderr.strip() if r else 'no git'}"
        )
    return sorted(p for p in r.stdout.split("\0") if _CHANGED.match(p))


def _schemas_at(root, rev, into: Path):
    """Write org/schemas/*.yaml as of `rev` into `into`; return a registry, or None (no schemas, or unusable)."""
    r = history.git(root, "ls-tree", "--name-only", rev, "org/schemas/")
    names = [
        n
        for n in (r.stdout.split("\n") if r and r.returncode == 0 else [])
        if n.endswith(".yaml")
    ]
    if not names:
        return None
    for n in names:
        text = _show(root, rev, n)
        if text is None:
            return None
        (into / Path(n).name).write_text(text, encoding="utf-8")
    try:
        return SchemaRegistry(into)
    except ToolError:
        return None


def _register(root):
    """(entries, None), or (None, why not)."""
    try:
        text = (Path(root) / REGISTER).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return None, f"{REGISTER} cannot be read ({type(e).__name__})"
    return [
        o for _, o, err in read_jsonl(text) if err is None and isinstance(o, dict)
    ], None


def _names(entry, path):
    rx = re.compile(r"(?<![\w./-])" + re.escape(path) + r"(?![\w/~-])(?!\.\w)")
    return any(isinstance(e, str) and rx.search(e) for e in entry.get("evidence") or [])


def _instances(rec):
    """(line or None, instance) for each thing a record validates: the file, its front matter, or each line of a log."""
    try:
        text = rec.file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    if rec.kind == "jsonl":
        for n, obj, err in read_jsonl(text):
            if err is None:
                yield n, obj
        return
    if rec.kind == "md+frontmatter":
        text = split_frontmatter(text)
        if text is None:
            return
    elif rec.kind != "yaml":
        return
    try:
        yield None, load_yaml(text)
    except YamlError:
        return


def _valid(registry, name, instance):
    return not any(True for _ in registry.validate(name, instance))


def _orphans(ctx, old, new, changed_schemas, excused):
    targets = [(r.path, r.schema, r) for r in ctx.records if r.schema]
    for path, schema, rec in targets:
        if not (old.exists(schema) and new.exists(schema)):
            continue
        if new.invalid(schema) or old.invalid(schema):
            continue
        causes = [c for c in changed_schemas if c in (schema, "_defs.schema.yaml")]
        if not causes or any(c in excused for c in causes):
            continue
        for n, inst in _instances(rec):
            if n is not None and isinstance(inst, dict):
                ts = parse_ts(inst.get("ts"))
                if ts is not None and ctx.cutoff is not None and ctx.cutoff.exempts(ts):
                    continue
            if _valid(old, schema, inst) and not _valid(new, schema, inst):
                first = next(iter(new.validate(schema, inst)))
                yield Finding(
                    "rule-change-orphans",
                    path,
                    n,
                    f"valid under the old org/schemas/{schema}, not under the changed one ({', '.join(causes)}): {first[0]}: {first[1]}; "
                    "log a `call` or `scope-revised` entry naming the schema in the register",
                )


def run(ctx):
    base = ctx.base or (ctx.cutoff.commit if ctx.cutoff and ctx.cutoff.commit else None)
    if not base:
        ctx.note(
            "rulechange: no --base and no cutoff commit in org/records.yaml, so no rule change is compared"
        )
        return
    reason = history.unavailable_reason(ctx.root, base)
    if reason is not None:
        yield from history.unavailable(ctx, "rule-change checks", reason, "org")
        return
    changed = _changed(ctx.root, base)
    if not changed:
        ctx.note(
            f"rulechange: no org/*.yaml or org/schemas/*.yaml changed since {base}"
        )
        return
    entries, why = _register(ctx.root)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "new").mkdir()
        (tmp / "old").mkdir()
        new = _schemas_at(ctx.root, "HEAD", tmp / "new")
        old = _schemas_at(ctx.root, base, tmp / "old")
        changed_schemas = [
            Path(p).name for p in changed if p.startswith("org/schemas/")
        ]
        for p in changed:
            if not any(_names(e, p) for e in entries or []):
                yield Finding(
                    "rule-change-unlogged",
                    p,
                    None,
                    f"changed since {base} and no register entry names it"
                    + (f" ({why})" if why else ""),
                )
            text = _show(ctx.root, "HEAD", p)
            if text is None:
                continue  # deleted at HEAD
            try:
                data = load_yaml(text)
            except YamlError as e:
                yield Finding(
                    "rule-change-invalid",
                    p,
                    None,
                    f"does not parse: {' '.join(str(e).split())}",
                )
                continue
            name = Path(p).name
            if p.startswith("org/schemas/"):
                if new is not None and new.invalid(name):
                    yield Finding(
                        "rule-change-invalid",
                        p,
                        None,
                        f"is not a valid JSON Schema: {new.invalid(name)}",
                    )
                continue
            schema = f"{Path(p).stem}.schema.yaml"
            if new is None or not new.exists(schema):
                ctx.note(
                    f"rulechange: {p} has no schema org/schemas/{schema}, so it is not validated"
                )
                continue
            if new.invalid(schema):
                continue  # reported against the schema file itself when it changed
            for ptr, msg in new.validate(schema, data):
                yield Finding(
                    "rule-change-invalid",
                    p,
                    None,
                    f"breaks org/schemas/{schema} at {ptr}: {msg}",
                )
        if changed_schemas and old is not None and new is not None:
            excused = {
                Path(p).name
                for p in changed
                if p.startswith("org/schemas/")
                and any(
                    e.get("decision") in _EXCUSING and _names(e, p)
                    for e in entries or []
                )
            }
            yield from _orphans(ctx, old, new, changed_schemas, excused)
