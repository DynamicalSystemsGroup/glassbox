"""`run.sh semweb` (S0/WP25-U1, R3 and R4): writes the SHACL record, the SPARQL tables, the OWL RL record and the
API-versus-raw comparison. Exit 0 only if the clean complex conforms and no record's provenance problem was found.

Usage: run_semweb.py COMPLEX_OUT SEMWEB_OUT"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from semweb.api_vs_raw import CASES, compare_all  # noqa: E402
from semweb.owl_pass import owl_record  # noqa: E402
from semweb.shacl_record import check_provenance, run_shacl  # noqa: E402
from semweb.sparql_tables import tables  # noqa: E402


def _path(cx: Path, name: str) -> Path:
    return cx / "clean.ttl" if name == "clean" else cx / "defects" / f"{name}.ttl"


def _dump(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(complex_out, semweb_out) -> int:
    cx, out = Path(complex_out), Path(semweb_out)
    out.mkdir(parents=True, exist_ok=True)

    records, problems = [], []
    for name in CASES:
        p = _path(cx, name)
        rec = run_shacl(p, label=name)
        problems += [f"{name}: {x}" for x in check_provenance(rec, p)]
        records.append(rec)
    _dump(out / "shacl_record.json", {"schema": "s0-wp25-shacl-set-1", "records": records, "provenance_problems": problems})

    clean_tables = tables(_path(cx, "clean"))
    _dump(out / "sparql_tables.json", clean_tables)

    _dump(
        out / "owl_rl.json",
        {
            "schema": "s0-wp25-owlrl-set-1",
            "records": {n: owl_record(_path(cx, n)) for n in ("clean", "mistyped_edge")},
        },
    )

    _dump(out / "api_vs_raw.json", {"schema": "s0-wp25-apiraw-1", "cases": compare_all(cx)})

    clean = next(r for r in records if r["label"] == "clean")
    for r in records:
        print(f"shacl  {r['label']:<20} {r['status']:<17} violations={len(r['violations'])} targeted={r['complex_nodes_targeted']}")
    print(f"sparql counts (clean): {clean_tables['counts']}")
    for c in json.loads((out / "api_vs_raw.json").read_text())["cases"]:
        print(f"api/raw {c['name']:<20} api={c['api']['status']:<17} raw={c['raw']['status']:<17} agree={c['agree']}")
    if clean["status"] != "conforms":
        print(f"semweb: FAIL the clean complex is '{clean['status']}'", file=sys.stderr)
        return 1
    if problems:
        print("semweb: FAIL provenance problems: " + "; ".join(problems), file=sys.stderr)
        return 1
    print(f"semweb: wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
