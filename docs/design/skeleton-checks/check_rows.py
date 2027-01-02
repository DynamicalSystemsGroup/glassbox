"""Check the rows files of the skeleton checks (S0/WP7, requirement R5).

Run from the repository root through uv, for example:

    UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py docs/design/skeleton-checks/rows/*.rows.yaml
    UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py --landed-form docs/design/skeleton-checks/landed.yaml
    UV_PYTHON_PREFERENCE=only-managed uv run docs/design/skeleton-checks/check_rows.py --landed docs/design/skeleton-checks/landed.yaml <a rows file>

It applies skeleton-checks.schema.yaml (in this folder) and the rules the schema cannot say. Every finding is printed as
`ERR <name>: <text>` and any finding makes the exit status 1 (2 for a usage error). Standard library, PyYAML and jsonschema only
(the root workspace locks both).

The rows are findings of a throwaway skeleton. A rows file that passes this check is well formed and its `holds` rows cite a run
that the log records; it is never evidence that a trust property holds in the product.

An empty landed.yaml list is the honest state while no decision of S0/WP4b has landed: this check says so each time it reads one,
and it takes an empty list to prove nothing beyond "none listed".
"""

import argparse
import pathlib
import re
import sys

import yaml
from jsonschema import Draft202012Validator

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCHEMA = HERE / "skeleton-checks.schema.yaml"
LANDED = HERE / "landed.yaml"
LOG = REPO / "spikes/walking-skeleton/LOG.md"
CLIENT_MATRIX = REPO / "docs/design/client-matrix-findings.md"
HEADER = re.compile(
    r"^[>#*\s-]*(?:status\s*:\s*)?accepted by S0/WP7b\s*$", re.IGNORECASE
)
ENTRY = re.compile(r"^#{2,4}\s+(E[0-9]{2})\b")
FIELD = re.compile(r"^-\s+(command|date|exit)\s*:\s*(.*?)\s*$")
HOLDS_FIELDS = (
    ("planted", "holds-no-planted"),
    ("step", "holds-no-step"),
    ("log_entry", "holds-no-log-entry"),
    ("command", "holds-no-command"),
    ("date", "holds-no-date"),
    ("exit_status", "holds-no-exit-status"),
)
# Decisions that a rows file of the walking skeleton must cover, and those it may only read `not exercised`.
REQUIRED = (
    "LD1",
    "LD2-reflection",
    "LD2-confirm",
    "LD2-view-integrity",
    "LD3",
    "MODULE-MANIFEST",
    "EXTERNAL-INTERFACES",
)
MOVED = ("LD2-confirm", "LD3", "MODULE-MANIFEST")
MOVED_TEXT = "moved to S0/WP7c"
SKELETON_SLUG = "walking-skeleton"


class Findings:
    def __init__(self):
        self.items = []

    def add(self, name, text, where=""):
        self.items.append((name, text, where))

    def __bool__(self):
        return bool(self.items)

    def print(self):
        for name, text, where in self.items:
            print(f"ERR {name}: {text}" + (f" [{where}]" if where else ""))


def load_yaml(path, finds, name):
    try:
        return yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as exc:
        finds.add(
            name,
            f"cannot read {path} as YAML: {str(exc).splitlines()[0] if str(exc) else type(exc).__name__}",
            str(path),
        )
        return None


def validator(section):
    schema = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    return Draft202012Validator(
        {
            "$schema": schema["$schema"],
            "$ref": f"#/$defs/{section}",
            "$defs": schema["$defs"],
        }
    )


def schema_name(error):
    path = list(error.absolute_path)
    last = path[-1] if path else ""
    if error.validator == "required":
        missing = re.search(r"'([A-Za-z_]+)' is a required property", error.message)
        if missing and missing.group(1) == "scope":
            return "missing-scope"
    if last == "verdict":
        return "bad-verdict"
    if last == "version":
        return "bad-version"
    if last == "scope":
        return "bad-scope"
    return "schema"


def check_landed_form(path, finds):
    """Validate landed.yaml against the landed_file section. Returns the listed decision ids (possibly none) or None."""
    data = load_yaml(path, finds, "landed-malformed")
    if data is None:
        return None
    before = len(finds.items)
    for error in sorted(
        validator("landed_file").iter_errors(data),
        key=lambda e: list(map(str, e.absolute_path)),
    ):
        where = "/".join(map(str, error.absolute_path)) or "(top)"
        finds.add("landed-malformed", f"{where}: {error.message[:160]}", str(path))
    if len(finds.items) > before:
        return None
    ids = [d["id"] for d in data["decisions"]]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        finds.add("landed-malformed", f"decision id {dup} is listed twice", str(path))
    if not data["decisions"]:
        if not str(data["note"]).strip():
            finds.add(
                "landed-malformed",
                "an empty decisions list needs a note saying why",
                str(path),
            )
        print(
            f"note: {pathlib.Path(path).name}: 0 decisions listed (none listed); an empty list is the honest state while no decision of "
            f'S0/WP4b has landed, and it proves nothing beyond "none listed".'
        )
    return ids


def read_log(path, finds):
    """The log's entries: id -> {command, date, exit}. An entry is a heading `### E07 ...` and its `- command:` lines."""
    entries = {}
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        finds.add(
            "log-missing",
            f"cannot read the log {path}: {exc.__class__.__name__}",
            str(path),
        )
        return entries
    current = None
    for line in text.splitlines():
        head = ENTRY.match(line)
        if head:
            current = entries.setdefault(head.group(1), {})
            continue
        if line.startswith("#"):
            current = None
            continue
        field = FIELD.match(line)
        if field and current is not None:
            value = field.group(2)
            if field.group(1) == "command":
                value = value.strip("`")
            current.setdefault(field.group(1), value)
    return entries


def has_header(path):
    try:
        lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    return any(HEADER.match(line) for line in lines)


def check_rows_file(path, args, listed, finds):
    path = pathlib.Path(path)
    name = path.name
    slug_match = re.fullmatch(r"([a-z0-9][a-z0-9-]*)\.rows\.yaml", name)
    if not slug_match:
        finds.add("file-name", f"{name} is not named <slug>.rows.yaml", str(path))
    data = load_yaml(path, finds, "not-yaml")
    if data is None:
        return
    for error in sorted(
        validator("rows_file").iter_errors(data),
        key=lambda e: list(map(str, e.absolute_path)),
    ):
        where = "/".join(map(str, error.absolute_path)) or "(top)"
        finds.add(schema_name(error), f"{where}: {error.message[:160]}", str(path))
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        return
    slug = data.get("slug")
    if slug_match and slug != slug_match.group(1):
        finds.add(
            "slug-mismatch",
            f"slug {slug!r} differs from the file name {slug_match.group(1)!r}",
            str(path),
        )
    skeleton = slug_match is not None and slug_match.group(1) == SKELETON_SLUG
    rows = [r for r in data["rows"] if isinstance(r, dict)]
    ids = [r.get("id") for r in rows]
    for dup in sorted({i for i in ids if i is not None and ids.count(i) > 1}):
        finds.add("duplicate-row-id", f"row id {dup} appears twice", str(path))
    entries = read_log(args.log, finds) if rows else {}
    for row in rows:
        check_row(row, skeleton, entries, args, finds, str(path))
    have = {r.get("decision") for r in rows}
    if skeleton:
        for needed in REQUIRED:
            if needed not in have:
                finds.add("missing-decision", f"no row for {needed}", str(path))
    if listed is not None and (skeleton or args.landed):
        for decision in listed:
            if decision not in have:
                finds.add(
                    "landed-missing-row",
                    f"the decision {decision} of S0/WP4b is listed in landed.yaml and has no row",
                    str(path),
                )


def check_row(row, skeleton, entries, args, finds, where):
    rid = row.get("id", "?")
    verdict = row.get("verdict")
    decision = row.get("decision")
    if verdict == "holds":
        for field, name in HOLDS_FIELDS:
            if field not in row:
                finds.add(name, f"row {rid} reads holds and has no {field}", where)
        if row.get("planted") is False:
            if row.get("boundary") == "B13":
                finds.add(
                    "b13-unplanted-holds",
                    f"row {rid} (B13) reads holds for a case that was not planted",
                    where,
                )
            else:
                finds.add(
                    "unplanted-holds",
                    f"row {rid} reads holds for a case that was not planted",
                    where,
                )
        if isinstance(row.get("exit_status"), int) and row["exit_status"] != 0:
            finds.add(
                "holds-exit-not-zero",
                f"row {rid} reads holds and cites exit status {row['exit_status']}",
                where,
            )
        if (
            row.get("step")
            and row.get("command")
            and row["command"] != f"run.sh {row['step']}"
        ):
            finds.add(
                "step-command-mismatch",
                f"row {rid}: command {row['command']!r} is not 'run.sh {row['step']}'",
                where,
            )
        check_log_for_holds(row, entries, finds, where)
        if decision in MOVED and skeleton:
            if decision == "LD3":
                finds.add(
                    "ld3-holds",
                    f"row {rid}: LD3 reads holds in this package's file; it is S0/WP7c's",
                    where,
                )
            else:
                finds.add(
                    "moved-row-holds",
                    f"row {rid}: {decision} reads holds in this package's file; it is S0/WP7c's",
                    where,
                )
        if decision == "LD2-view-integrity":
            if not has_header(args.client_matrix):
                finds.add(
                    "view-integrity-header",
                    f"row {rid} reads holds and {args.client_matrix} is absent or lacks the header line 'accepted by S0/WP7b' (default deny)",
                    where,
                )
            if skeleton:
                finds.add(
                    "view-integrity-not-here",
                    f"row {rid}: view-integrity reads not exercised (S0/WP7b) in this package's file, whatever the client matrix file says",
                    where,
                )
    elif verdict == "contradicted":
        entry_id = row.get("log_entry")
        if not entry_id:
            finds.add(
                "contradicted-no-log-entry",
                f"row {rid} reads contradicted and cites no log entry",
                where,
            )
        elif entry_id not in entries:
            finds.add(
                "log-entry-missing",
                f"row {rid} cites log entry {entry_id}, which is not in the log",
                where,
            )
        if not row.get("reopens"):
            finds.add(
                "contradicted-no-reopen",
                f"row {rid} reads contradicted and names no decision to reopen",
                where,
            )
        if not row.get("evidence"):
            finds.add(
                "contradicted-no-evidence",
                f"row {rid} reads contradicted and gives no evidence",
                where,
            )
    elif verdict == "not exercised":
        if not row.get("reason"):
            finds.add(
                "not-exercised-no-reason",
                f"row {rid} reads not exercised and gives no reason",
                where,
            )
        elif skeleton and decision in MOVED and MOVED_TEXT not in str(row["reason"]):
            finds.add(
                "moved-reason", f"row {rid}: the reason must say '{MOVED_TEXT}'", where
            )


def check_log_for_holds(row, entries, finds, where):
    rid = row.get("id", "?")
    entry_id = row.get("log_entry")
    if not entry_id:
        return
    entry = entries.get(entry_id)
    if entry is None:
        finds.add(
            "log-entry-missing",
            f"row {rid} cites log entry {entry_id}, which is not in the log",
            where,
        )
        return
    if "command" not in entry or "exit" not in entry or "date" not in entry:
        finds.add(
            "log-entry-incomplete",
            f"log entry {entry_id} lacks a command, date or exit line",
            where,
        )
        return
    if row.get("command") is not None and entry["command"] != row["command"]:
        finds.add(
            "log-command-mismatch",
            f"row {rid} cites {row['command']!r}; log entry {entry_id} records {entry['command']!r}",
            where,
        )
    if row.get("date") is not None and entry["date"] != str(row["date"]):
        finds.add(
            "log-date-mismatch",
            f"row {rid} cites {row['date']}; log entry {entry_id} records {entry['date']}",
            where,
        )
    if entry["exit"] != "0":
        finds.add(
            "log-exit-nonzero",
            f"log entry {entry_id} records exit {entry['exit']}, not 0",
            where,
        )


def main(argv):
    parser = argparse.ArgumentParser(
        description="check the skeleton check rows and landed.yaml"
    )
    parser.add_argument("rows", nargs="*", help="rows files (<slug>.rows.yaml)")
    parser.add_argument(
        "--landed-form", metavar="LANDED", help="only check the form of a landed.yaml"
    )
    parser.add_argument(
        "--landed",
        metavar="LANDED",
        help="also fail if a decision listed there has no row in the rows files",
    )
    parser.add_argument(
        "--landed-file",
        default=str(LANDED),
        help="the landed.yaml a plain run reads (default: the one beside this file)",
    )
    parser.add_argument(
        "--log",
        default=str(LOG),
        help="the log that `holds` rows cite (default: spikes/walking-skeleton/LOG.md)",
    )
    parser.add_argument(
        "--client-matrix",
        default=str(CLIENT_MATRIX),
        help="the client matrix findings file",
    )
    args = parser.parse_args(argv)
    finds = Findings()
    if args.landed_form:
        if args.rows or args.landed:
            parser.error("--landed-form takes no rows files and no --landed")
        check_landed_form(args.landed_form, finds)
        finds.print()
        print("check_rows: landed form: " + ("FAIL" if finds else "ok"))
        return 1 if finds else 0
    if not args.rows:
        parser.error("give at least one rows file")
    listed = check_landed_form(args.landed or args.landed_file, finds)
    for path in args.rows:
        check_rows_file(path, args, listed, finds)
    finds.print()
    print(f"check_rows: {len(args.rows)} rows file(s): " + ("FAIL" if finds else "ok"))
    return 1 if finds else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
