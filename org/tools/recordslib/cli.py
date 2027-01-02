"""The command line of org/tools/records.py (S0/WP2a R17).

Exit codes: 0 clean, 1 findings, 2 the tool could not run (bad arguments, unreadable data, a command not yet built),
3 and the rest as `append` defines (R14).
"""

import argparse
import importlib
import sys
from datetime import UTC, datetime
from pathlib import Path

from recordslib.check import run_check
from recordslib.cutoff import parse_ts
from recordslib.discovery import RuleError
from recordslib.errors import ToolError

DEFAULT_ROOT = Path(__file__).resolve().parents[3]

# The commands other work packages build (org/PROTOCOL.md §1); `check` and `append` are this package's.
BUILT_ELSEWHERE = {
    "S0/WP8": ("query", "set", "board", "trace", "burnup", "forecast"),
    "S0/WP9": ("team", "post", "watercooler", "learnings", "human"),
}
PENDING = {cmd: wp for wp, cmds in BUILT_ELSEWHERE.items() for cmd in cmds}

DESCRIPTION = """\
the organisation's records tool.

commands built here:
  merge-lock  the merge lock (org/tools/records_lock.py): take, release, status; exit 0, 2 cannot run, 3 held
  sample      the sampler (org/tools/records_sample.py): auditors, ace-calls; exit 0, 2 cannot run
  check    validate every record in org/records.yaml against its schema and the rules; exit 0 clean, 1 findings, 2 cannot run
  append   append one line to a JSON-lines record if --as is a listed writer; exit 0 written, 1 schema violation, 2 cannot run, 3 not a writer (--as is self-declared; check is the second gate)

commands built elsewhere (exit 2 naming the package):
  query set board trace burnup forecast (S0/WP8); team post watercooler learnings human (S0/WP9)

findings are printed one per line as `<rule-id> <path>[:<line>]: <message>`.
"""


def _check_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="records.py check", description="validate the organisation's records"
    )
    p.add_argument(
        "--root",
        default=str(DEFAULT_ROOT),
        help="the repository root (default: this checkout)",
    )
    p.add_argument(
        "--now",
        help="the time to use as now, UTC (default: the clock); makes time rules deterministic",
    )
    p.add_argument(
        "--base",
        help="the commit to diff rule changes from (default: the cutoff commit)",
    )
    p.add_argument(
        "--strict-history",
        action="store_true",
        help="a missing git history (a shallow clone) is a finding, not a warning",
    )
    p.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="also say what was checked and which rules did not run",
    )
    p.add_argument("--rules-dir", help=argparse.SUPPRESS)
    return p


def _top_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="records.py",
        usage="records.py [-h] <command> [options]",
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="options of check: --root, --now, --base, --strict-history, -v (see `records.py check -h`)",
    )


def _parse(parser: argparse.ArgumentParser, argv):
    """argparse's exit 2 on a bad argument becomes a return value; -h still exits 0."""
    try:
        return parser.parse_args(argv)
    except SystemExit as e:
        if e.code in (0, None):
            raise
        return None


def _check(argv) -> int:
    args = _parse(_check_parser(), argv)
    if args is None:
        return 2
    if args.now is None:
        now = datetime.now(UTC).replace(microsecond=0)
    else:
        now = parse_ts(args.now)
        if now is None:
            print(
                f"records.py: --now {args.now!r} is not a UTC time (2027-01-04T15:12:00Z)",
                file=sys.stderr,
            )
            return 2
    try:
        found, notes, superseded = run_check(
            args.root,
            now,
            args.base,
            args.strict_history,
            args.verbose,
            args.rules_dir,
            include_warnings=True,
        )
    except (ToolError, RuleError) as e:
        print(f"records.py: cannot run: {e}", file=sys.stderr)
        return 2
    for f in found:
        print(f.format())
    findings = [
        f for f in found if not f.warning
    ]  # a warning is printed and counted, and never decides the exit
    if args.verbose:
        for n in notes:
            print(f"note: {n}", file=sys.stderr)
    warned = (
        f" {len(found) - len(findings)} warning(s),"
        if len(found) > len(findings)
        else ""
    )
    print(
        f"checked: {len(findings)} finding(s),{warned} {superseded} superseded",
        file=sys.stderr,
    )
    return 1 if findings else 0


def _append(argv) -> int:
    try:
        mod = importlib.import_module("recordslib.append")
    except ImportError:
        print("records.py: `append` is not built yet: S0/WP2a unit U8", file=sys.stderr)
        return 2
    return mod.main(argv)


def _module(name: str, argv) -> int:
    """Run a standalone module of org/tools with the arguments it would get on its own (S0/WP2b-R9).

    The module parses, prints and returns its own exit status; argparse exits pass through unchanged.
    """
    return importlib.import_module(name).main(argv)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        _top_parser().print_usage(sys.stderr)
        print("records.py: a command is required (check, append, ...)", file=sys.stderr)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd in ("-h", "--help"):
        _top_parser().parse_args([cmd])  # prints the help and exits 0
    if cmd == "check":
        return _check(rest)
    if cmd == "append":
        return _append(rest)
    if cmd == "merge-lock":
        return _module("records_lock", rest)
    if cmd == "sample":
        return _module("records_sample", rest)
    if cmd in PENDING:
        print(f"records.py: `{cmd}` is not built yet: {PENDING[cmd]}", file=sys.stderr)
        return 2
    print(
        f"records.py: unknown command {cmd!r}; `records.py -h` lists them",
        file=sys.stderr,
    )
    return 2
