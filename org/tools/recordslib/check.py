"""`check`: load the catalogue, validate every record, run the discovered rules, report (S0/WP2a R1, R17)."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from recordslib.cutoff import Cutoff, load_cutoff
from recordslib.discovery import discover_rules
from recordslib.errors import ToolError
from recordslib.findings import Finding
from recordslib.loader import SCHEMAS, Record, find_records, load_catalogue
from recordslib.schemas import SchemaRegistry
from recordslib.validate import CORE_RULES, validate_catalogue, validate_record


@dataclass
class Context:
    """What a rule is given: the root, the options, the catalogue, the schemas and the records found."""

    root: Path
    now: datetime
    base: str | None
    strict_history: bool
    verbose: bool
    catalogue: dict
    cutoff: Cutoff | None
    registry: SchemaRegistry
    records: list[Record] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    superseded: int = 0

    def note(self, text: str) -> None:
        """Something a rule did not run, or did not find; printed (to standard error) by `check -v`."""
        self.notes.append(text)


def run_check(
    root,
    now,
    base=None,
    strict_history=False,
    verbose=False,
    rules_dir=None,
    include_warnings=False,
):
    """Return (findings in the order of the files, notes, count of superseded lines). Raises ToolError when the tool cannot run.

    A clock rule's finding (the rule module's `CLOCK_RULES`) is a warning: it is returned only with `include_warnings`.
    """
    root = Path(root)
    if not root.is_dir():
        raise ToolError(f"--root {root} is not a directory")
    catalogue = load_catalogue(root)
    registry = SchemaRegistry(root / SCHEMAS)
    ctx = Context(
        root,
        now,
        base,
        strict_history,
        verbose,
        catalogue,
        load_cutoff(catalogue),
        registry,
    )
    findings: list[Finding] = []
    findings.extend(validate_catalogue(ctx))
    ctx.records, unknown = find_records(root, catalogue)
    for rec in ctx.records:
        findings.extend(validate_record(ctx, rec))
    for path in unknown:
        findings.append(
            Finding(
                "record-unknown",
                path,
                None,
                "no record in org/records.yaml has this path",
            )
        )
    for mod in discover_rules(rules_dir):
        clock = getattr(
            mod, "CLOCK_RULES", {}
        )  # rule id -> its watchdog backstop (S0/WP24-R5)
        try:
            findings.extend(
                replace(f, warning=True) if f.rule in clock else f for f in mod.run(ctx)
            )
        except ToolError:
            raise
        except Exception as e:
            raise ToolError(
                f"rule module {mod.__name__} failed: {type(e).__name__}: {e}"
            ) from e
    findings.sort(
        key=Finding.sort_key
    )  # stable: the order of the files, then of the lines
    if not include_warnings:  # `append` and any caller that asks for findings only
        findings = [f for f in findings if not f.warning]
    return findings, ctx.notes, ctx.superseded


def all_rule_ids(rules_dir=None) -> dict[str, str]:
    ids = dict(CORE_RULES)
    for mod in discover_rules(rules_dir):
        ids.update(mod.RULES)
    return ids
