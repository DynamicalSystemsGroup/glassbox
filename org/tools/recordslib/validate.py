"""Per-record validation: the core's own findings (S0/WP2a R1, R2).

Rule ids raised here: record-unknown, schema-missing, schema-invalid, yaml-unreadable, frontmatter-missing,
jsonl-malformed, ts-unreadable, schema.
"""

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.loader import CATALOGUE, Record
from recordslib.yamlio import YamlError, load_yaml, read_jsonl, split_frontmatter

CORE_RULES = {
    "record-unknown": "a file under ops/ that no record of org/records.yaml covers",
    "schema-missing": "a record names a schema file that is not in org/schemas",
    "schema-invalid": "a schema file is not a valid JSON Schema",
    "yaml-unreadable": "a YAML record or front matter that does not parse",
    "frontmatter-missing": "a markdown record with a schema and no leading front matter",
    "jsonl-malformed": "a line of a JSON-lines log that is not JSON",
    "ts-unreadable": "a log line whose `ts` is not a time, so the cutoff cannot be applied",
    "schema": "a record, or a line of a log, that breaks its schema (the finding names the path inside it)",
}


def _schema_findings(ctx, rec_path, line, schema_name, instance):
    for ptr, msg in ctx.registry.validate(schema_name, instance):
        yield Finding("schema", rec_path, line, f"{ptr}: {msg}")


def validate_record(ctx, rec: Record):
    """Findings for one record; a record whose schema is missing or invalid is reported once and not validated."""
    schema = rec.schema
    if schema is None:
        return
    if not ctx.registry.exists(schema):
        yield Finding(
            "schema-missing", rec.path, None, f"org/schemas/{schema} does not exist"
        )
        return
    bad = ctx.registry.invalid(schema)
    if bad is not None:
        yield Finding(
            "schema-invalid",
            rec.path,
            None,
            f"org/schemas/{schema} is not a valid schema: {bad}",
        )
        return
    try:
        text = rec.file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        yield Finding("yaml-unreadable", rec.path, None, f"cannot read the file: {e}")
        return
    if rec.kind == "jsonl":
        yield from _validate_jsonl(ctx, rec, schema, text)
        return
    if rec.kind == "md+frontmatter":
        front = split_frontmatter(text)
        if front is None:
            yield Finding(
                "frontmatter-missing",
                rec.path,
                None,
                "the file does not start with YAML front matter",
            )
            return
        text = front
    elif rec.kind != "yaml":
        return
    try:
        data = load_yaml(text)
    except YamlError as e:
        yield Finding("yaml-unreadable", rec.path, None, str(e))
        return
    yield from _schema_findings(ctx, rec.path, None, schema, data)


def _superseded(lines):
    """Map each superseded line number to the correcting line that supersedes it.

    A correcting line names the `ts` of the line it corrects in `corrects` and has the same package, unit and event
    (records are never edited; a correction is a new line, org/PROTOCOL.md §10). It supersedes at most one line, the
    nearest earlier match not already superseded; any other matching line keeps its own findings.
    """
    out = {}
    for n, obj, _ in lines:
        if not isinstance(obj, dict) or "corrects" not in obj:
            continue
        for m, prev, _ in reversed(lines[: n - 1]):
            if m in out or not isinstance(prev, dict):
                continue
            if prev.get("ts") == obj["corrects"] and all(
                prev.get(k) == obj.get(k) for k in ("package", "unit", "event")
            ):
                out[m] = n
                break
    return out


def _validate_jsonl(ctx, rec, schema, text):
    lines = list(read_jsonl(text))
    superseded = _superseded(lines)
    for n, obj, err in lines:
        if n in superseded:
            ctx.superseded += 1
            ctx.note(
                f"{rec.path}:{n} superseded by the correcting line {superseded[n]}"
            )
            continue
        if err is not None:
            yield Finding("jsonl-malformed", rec.path, n, err)
            continue
        if isinstance(obj, dict) and "ts" in obj:
            ts = parse_ts(obj["ts"])
            if ts is None:
                yield Finding(
                    "ts-unreadable", rec.path, n, f"`ts` is not a time: {obj['ts']!r}"
                )
                continue
            if ctx.cutoff is not None and ctx.cutoff.exempts(ts):
                continue  # written before the mission merge: exempt from its schema (org/PROTOCOL.md §10)
        yield from _schema_findings(ctx, rec.path, n, schema, obj)


def validate_catalogue(ctx):
    """The catalogue is itself a record: validated against org/schemas/records.schema.yaml."""
    if ctx.registry.exists("records.schema.yaml"):
        yield from _schema_findings(
            ctx, CATALOGUE, None, "records.schema.yaml", ctx.catalogue
        )
    else:
        yield Finding(
            "schema-missing",
            CATALOGUE,
            None,
            "org/schemas/records.schema.yaml does not exist",
        )
