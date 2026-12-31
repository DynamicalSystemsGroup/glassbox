"""Per-record validation: the core's own findings (S0/WP2a R1, R2).

Rule ids raised here: record-unknown, schema-missing, schema-invalid, yaml-unreadable, frontmatter-missing,
jsonl-malformed, ts-unreadable, correction-dated-before, schema.
"""

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.loader import CATALOGUE, Record
from recordslib.yamlio import YamlError, load_yaml, read_jsonl, split_frontmatter

WORKLOG = "ops/logs/worklog.jsonl"

CORE_RULES = {
    "record-unknown": "a file under ops/ that no record of org/records.yaml covers",
    "schema-missing": "a record names a schema file that is not in org/schemas",
    "schema-invalid": "a schema file is not a valid JSON Schema",
    "yaml-unreadable": "a YAML record or front matter that does not parse",
    "frontmatter-missing": "a markdown record with a schema and no leading front matter",
    "jsonl-malformed": "a line of a JSON-lines log that is not JSON",
    "ts-unreadable": "a log line whose `ts` is not a time, so the cutoff cannot be applied",
    "correction-dated-before": "a correcting line, in a log other than the worklog, dated before the line it corrects",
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


def _dated_after(correction, target):
    """True when both `ts` read and the correction is not dated before its target."""
    own, then = parse_ts(correction.get("ts")), parse_ts(target.get("ts"))
    return own is not None and then is not None and own >= then


def _is_backdated(correction, target):
    own, then = parse_ts(correction.get("ts")), parse_ts(target.get("ts"))
    return own is not None and then is not None and own < then


def _superseded(lines, dated_after=False, backdated=None):
    """Map each superseded line number to the correcting line that supersedes it.

    A correcting line names the `ts` of the line it corrects in `corrects` and has the same package, unit and event
    (records are never edited; a correction is a new line, org/PROTOCOL.md §10). It names one line, the nearest
    earlier match, and supersedes that line only: if the named line is already superseded by another correction, the
    correction supersedes nothing and never falls through to an unrelated line that shares its keys (S0/WP2c R4). A
    `corrects` that names no line supersedes nothing (R2; the worklog rules report it).

    With `dated_after` (the validation of a log's lines, which is what hides a defect) a correction dated before the
    line it names supersedes nothing (S0/WP2c R3), which also keeps a correction dated before the cutoff from hiding
    a line at or after it (R1). The worklog replay calls it without, so its own rules (S0/WP2a-U3) see the match as
    before and report the order with `worklog-corrects-order`. With `backdated` (a list) it collects the (correcting
    line, named line) pairs rejected for dating alone, so the validation can report them.
    """
    out = {}
    for n, obj, _ in lines:
        if not isinstance(obj, dict) or "corrects" not in obj:
            continue
        for m, prev, _ in reversed(lines[: n - 1]):
            if not isinstance(prev, dict):
                continue
            if prev.get("ts") == obj["corrects"] and all(
                prev.get(k) == obj.get(k) for k in ("package", "unit", "event")
            ):
                if m not in out:
                    if not dated_after or _dated_after(obj, prev):
                        out[m] = n
                    elif backdated is not None and _is_backdated(obj, prev):
                        backdated.append((n, m))
                break
    return out


def _validate_jsonl(ctx, rec, schema, text):
    lines = list(read_jsonl(text))
    backdated = []
    superseded = _superseded(lines, dated_after=True, backdated=backdated)
    if (
        rec.path != WORKLOG
    ):  # the worklog's own rule, worklog-corrects-order, reports the same defect
        by_n = {n: obj for n, obj, _ in lines}
        for n, m in backdated:
            ts = parse_ts(by_n[n].get("ts"))
            if ctx.cutoff is not None and ctx.cutoff.exempts(ts):
                continue
            yield Finding(
                "correction-dated-before",
                rec.path,
                n,
                f"a correction is dated {by_n[n]['ts']}, earlier than the line it corrects (line {m}, {by_n[m]['ts']})",
            )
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
