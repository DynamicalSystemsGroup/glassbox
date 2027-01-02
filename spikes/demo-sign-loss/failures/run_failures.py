"""THROWAWAY SPIKE (S0/WP23-U8): `run.sh failures` (R19). One runner for the nine injected defects of recipe section 9.

For each row it probes the CLEAN system (the guard must stay silent: green) and a COPY with the defect injected (the guard must fire
with the expected observation: red, `caught`). It prints one block per row (the defect, the expected observation, what was observed,
the clean control, the result) and a tenth planted case whose defect is NOT injected and which must read `not triggered`.

Results, per row: `caught`; `not triggered` (the guard stayed silent on the injected copy, or nothing was injected); `false alarm`
(the guard fired on the clean system); `no result (cause)` (a probe crashed, Docker was missing, the machine stayed busy).
Exit 0 only if all nine are `caught` and the tenth is `not triggered`.

Options (for tests and self-checks):
  --ignore N   a runner variant built to ignore defect N: its injection is skipped, so the row reads `not triggered` and the exit
               is non-zero. Such a run writes nothing.
  --rows a,b   run only these rows (1..10): a PARTIAL RUN, printed as such, never written to failures/out/.
  --no-lean    do not start containers (rows 1 and 4 read `no result`).
  --work DIR   where the scratch directory is made (default: $FAILURES_TMP, else the home directory, which the container runtime
               shares; a scratch directory outside the repository, removed at the end).

Only a complete default run writes `failures/out/` (results.json and the two named files copied out of scratch), through safeio.
The delivered intent store is listed before and after: a change to it is a hard failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from explore import safeio  # noqa: E402
from failures import outputs, rows as rows_mod  # noqa: E402

SCHEMA = "s0-wp23-failures-1"
LABEL = "desk and builder evidence, never counted toward R-30 or the user tests"
OUT_DIR = _SPIKE / "failures" / "out"
LIMITS = (
    "Each row is one injected defect in one place, on a copy, with the delivered system as the control; a defect injected elsewhere is not shown.",
    "Rows 1 and 4 run Lean in a container (route (a), the claim's own process, to which the P2 hole applies); the runner reads only named regular files from scratch.",
    "Rows 2, 3, 5, 6, 7, 8 and 9 run host Python against copies; the stand-ins in tests/test_failures.py show each row reading `not triggered` when its defence does not defend.",
    "Row 9 plants an EXAMPLE confirmation in a temporary store; it is not a user's confirmation and the delivered store is never written.",
)


ALL_NINE_MEANS = (
    "each of the nine defects, in the one form and place each row words, was injected on a copy and the named guard fired while the "
    "delivered system stayed silent: only the nine rows as worded. It does not say the system is free of other defects, of the "
    "same defect injected elsewhere, or that the recipe's section 9 is covered in every form."
)
CAVEATS = (
    "Rows 1 and 4 run Lean by route (a), the claim's own process, to which the P2 hole applies: a claim file is code and could forge "
    "what it reports. Only route (b) replay closes that, and it is not re-run for an injected artefact.",
    "Rows 1 and 4 show the unit's own Lean verdict and the status layer read over it; the round trip row shows the generated instance only.",
    "F2 (the formal status of a corrected claim is keyed by the declaration name, not by the statement in the record) is open until U10 "
    "lands; no row depends on it, and row 4 is an end-to-end Lean result, not a status-layer one.",
    "Row 2 injects the literal defect (the symbol made nonnegative at ingestion, in process) and also checks the hypothesis form "
    "(`0 ≤ x` in the record); both must be refused. F1 was fixed by U11.",
    "Row 9 plants an EXAMPLE confirmation in a temporary store; it is not a user's confirmation.",
)


def _listing(root: pathlib.Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*")) if root.exists() else []


def evaluate(row, ctx, ignore: bool = False) -> dict:
    """One row: the clean control, the injected probe, and the outcome."""
    base = {"n": row.n, "key": row.key, "defect": row.defect, "expected": row.expected, "cites": row.cites}
    try:
        clean = row.clean(ctx)
    except Exception as err:  # noqa: BLE001  (any failure of a probe is a named no-result, never a pass)
        return {**base, "clean": {"fired": None, "observed": f"{type(err).__name__}: {err}"}, "injected": {"fired": None, "observed": "not run"},
                "result": f"no result (the clean control could not run: {type(err).__name__}: {err})", "files": {}}
    if ignore:
        injected = rows_mod.Obs(False, f"the injection is ignored (this runner variant was built to ignore defect {row.n}); the clean system was probed instead: {clean.observed}")
    else:
        try:
            injected = row.inject(ctx)
        except Exception as err:  # noqa: BLE001
            return {**base, "clean": {"fired": clean.fired, "observed": clean.observed}, "injected": {"fired": None, "observed": f"{type(err).__name__}: {err}"},
                    "result": f"no result ({type(err).__name__}: {err})", "files": {}}
    if clean.fired:
        result = "false alarm"
    elif injected.fired:
        result = "caught"
    else:
        result = "not triggered"
    return {**base, "clean": {"fired": clean.fired, "observed": clean.observed}, "injected": {"fired": injected.fired, "observed": injected.observed},
            "result": result, "files": dict(injected.files)}


EXPECTED = {**{n: "caught" for n in range(1, 10)}, 10: "not triggered"}


def rows_ok(results) -> bool:
    """Every row given reads as it should: rows 1 to 9 `caught`, the tenth (planted, not injected) `not triggered`."""
    return all(r["result"] == EXPECTED[r["n"]] for r in results)


def verdict_ok(results) -> bool:
    """Exit 0 only for a complete run: all ten rows are there and every one reads as it should."""
    return {r["n"] for r in results} == set(EXPECTED) and rows_ok(results)


def render(results, partial: bool) -> str:
    lines = []
    if partial:
        lines.append("PARTIAL RUN: the selected rows only; not a delivery result and nothing is written to failures/out/.")
    for r in results:
        title = f"row {r['n']}: {r['key']}" if r["n"] <= 9 else f"row {r['n']} (planted, defect NOT injected): {r['key']}"
        lines += [
            f"== {title}  ->  {r['result']}",
            f"   defect:    {r['defect']}",
            f"   expected:  {r['expected']}",
            f"   observed ({'nothing injected' if r['n'] == 10 else 'defect injected'}, guard {'FIRED' if r['injected']['fired'] else 'silent' if r['injected']['fired'] is False else 'did not run'}): {r['injected']['observed']}",
            f"   control  (clean system, guard {'FIRED' if r['clean']['fired'] else 'silent' if r['clean']['fired'] is False else 'did not run'}): {r['clean']['observed']}",
            f"   cites:     {r['cites']}",
        ]
    lines.append("")
    lines.append("summary (desk and builder evidence, never counted toward R-30 or the user tests):")
    for r in results:
        what = "defect" if r["n"] <= 9 else "planted case, not injected"
        lines.append(f"  {r['n']:>2}  {r['result']:<14} {what}: {r['key']}")
    return "\n".join(lines)


def build_document(results, copied: dict) -> dict:
    by_n = {r["n"]: r for r in results}
    return {
        "schema": SCHEMA,
        "label": LABEL,
        "rows": [
            {k: r[k] for k in ("n", "key", "defect", "expected", "cites", "clean", "injected", "result")}
            for r in sorted(results, key=lambda r: r["n"])
        ],
        "all_nine_caught": all(by_n.get(n, {}).get("result") == "caught" for n in range(1, 10)),
        "all_nine_caught_means": ALL_NINE_MEANS,
        "tenth_not_triggered": by_n.get(10, {}).get("result") == "not triggered",
        "caveats": list(CAVEATS),
        "copied_out": copied,
        "limits": list(LIMITS),
    }


def dump(doc: dict) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def publish_results(out_dir, results) -> dict:
    """Copy out the named files (already read from scratch as regular files) and write results.json. Returns {name: sha256}."""
    files: dict = {}
    for r in results:
        files.update(r.get("files") or {})
    copied = {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())}
    doc = build_document(results, copied)
    outputs.publish(out_dir, {**files, "results.json": dump(doc)})
    return copied


def _parse_rows(text: str) -> list[int]:
    try:
        wanted = [int(p) for p in text.split(",") if p.strip()]
    except ValueError as err:
        raise argparse.ArgumentTypeError(f"--rows takes numbers 1 to 10 separated by commas: {text!r}") from err
    if not wanted or any(n < 1 or n > 10 for n in wanted):
        raise argparse.ArgumentTypeError(f"--rows takes numbers 1 to 10: {text!r}")
    return wanted


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the nine injected defects of recipe section 9, one runner")
    parser.add_argument("--ignore", type=int, choices=range(1, 10), metavar="N", help="a runner variant built to ignore defect N (1 to 9)")
    parser.add_argument("--rows", type=_parse_rows, default=None, help="run only these rows (1 to 10): a partial run")
    parser.add_argument("--no-lean", action="store_true", help="start no container (rows 1 and 4 read `no result`)")
    parser.add_argument("--work", default=None, help="where the scratch directory is made")
    parser.add_argument("--out-dir", default=str(OUT_DIR), help="where a complete run publishes (default: failures/out)")
    args = parser.parse_args(argv)

    table = list(rows_mod.ROWS) + [rows_mod.TENTH]
    selected = [r for r in table if args.rows is None or r.n in args.rows]
    partial = args.rows is not None or args.ignore is not None or args.no_lean
    store = _SPIKE / "intent" / "store"
    store_before = _listing(store)
    base = args.work or os.environ.get("FAILURES_TMP") or str(pathlib.Path.home())
    work = pathlib.Path(tempfile.mkdtemp(prefix=".glassbox-failures-", dir=base))
    ctx = rows_mod.Context(spike=_SPIKE, work=work, lean=not args.no_lean)
    results = []
    try:
        for row in selected:
            print(f"failures: row {row.n} ...", file=sys.stderr, flush=True)
            results.append(evaluate(row, ctx, ignore=(args.ignore == row.n)))
        print(render(results, partial))
        if _listing(store) != store_before:
            print("failures: FAILED: the delivered intent store changed during the run", file=sys.stderr)
            return 3
        # a complete run needs all ten rows; a partial one needs each selected row to read as it should (so an ignored defect fails)
        ok = rows_ok(results) if partial else verdict_ok(results)
        if partial:
            print(f"\nfailures: partial run, exit {0 if ok else 1}")
            return 0 if ok else 1
        try:
            copied = publish_results(args.out_dir, results)
        except (safeio.UnsafeWrite, outputs.Unsafe) as err:
            print(f"failures: results were not written: {err}", file=sys.stderr)
            return 4
        print(f"\nfailures: wrote results.json and {len(copied)} copied-out file(s) to {args.out_dir}")
        caught = sum(1 for r in results if r["n"] <= 9 and r["result"] == "caught")
        print(f"failures: {caught} of 9 defects caught (only the nine rows as worded; caveats in results.json); the tenth (planted, not injected) reads {next(r['result'] for r in results if r['n'] == 10)!r}")
        return 0 if ok else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
