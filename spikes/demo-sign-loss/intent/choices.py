"""THROWAWAY SPIKE (S0/WP23-U5): the intent choices after the surprise (R16): magnitude, cancellation, neither.

- magnitude: keep the theorem for every real number. The claim is the original one.
- cancellation: restrict to the stated hypothesis. A NEW claim id, claim version and reflection version come from the
  reflection record of the cancellation claim (`reflect/out/cancellation.json`, loaded and guarded by `loader.load_file`'s
  path), whose hypothesis is `0 ≤ x`. The rows are U4's (`explore.rows.build_rows`, imported, not copied); this module
  only classifies each row by the claim's hypotheses. Rows outside the domain are `out of domain`: kept as counterexamples
  to the original expectation, never marked as violations of the corrected claim. A row inside the domain where the
  relation fails would be a `violation`.
- neither: refuse the reflection, explain the mismatch and return to `ask`, with the gap recorded.

The excluded population is found by sample id (`selection_key`), from the claim's own hypotheses evaluated on the claim's
own variable: nothing here knows a variable's name. The corrected claim's formal status is the `cancellation`
declaration's own Lean results AND the binding of the record's statement to that declaration (`status.corrected_formal`, U10:
"checked by Lean" means Lean checked the statement the record states, not the name); nothing here decides a Lean status.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import sympy

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from explore import rows as rows_mod  # noqa: E402
from explore.rows import build_rows, row_to_json  # noqa: E402,F401
from intent import status, store  # noqa: E402

CHOICES = ("magnitude", "cancellation", "neither")
SELECTION_KEY = "sample_id"
_SYMBOL = {"Eq": "=", "Ne": "≠", "Le": "≤", "Lt": "<", "Ge": "≥", "Gt": ">"}


class ClaimError(Exception):
    """A claim cannot be made from the record (missing, refused by the loader, or not a shape this module reads)."""


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _operand(node) -> str | None:
    if isinstance(node, dict) and node.get("op") == "var":
        return str(node["name"])
    if isinstance(node, dict) and node.get("op") == "num":
        return str(node["value"])
    return None


def render_hypothesis(hyp: dict) -> str:
    """A hypothesis as text, from its tree when it is a relation of variables and numbers, else the record's own SymPy text."""
    tree = hyp.get("tree") or {}
    args = tree.get("args") or []
    if tree.get("op") in _SYMBOL and len(args) == 2:
        left, right = _operand(args[0]), _operand(args[1])
        if left is not None and right is not None:
            return f"{left} {_SYMBOL[tree['op']]} {right}"
    return str(hyp.get("sympy", ""))


def claim_from_record(root, record_rel: str, assumptions=()) -> dict:
    """The claim a reflection record states, under `root`. Loaded through the guarded loader (record hash and guards)."""
    rel = pathlib.PurePosixPath(record_rel)
    if rel.is_absolute() or ".." in rel.parts or rel.parts[:2] != ("reflect", "out") or rel.suffix != ".json":
        raise ClaimError(f"{record_rel!r} is not a reflection record under reflect/out/")
    path = pathlib.Path(root) / rel
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        loaded = loader.load(record)
    except (OSError, ValueError, loader.ReflectionError) as err:
        raise ClaimError(f"{record_rel}: {type(err).__name__}: {err}") from err
    hypotheses = [render_hypothesis(h) for h in record.get("hypotheses", [])]
    reflection = {
        "id": loaded.record_id,
        "version": f"{record['reflection_version']}+{record['record_sha256'][:16]}",
        "record_sha256": record["record_sha256"],
    }
    body = {
        "expression": str(loaded.relation),
        "domain": loaded.domain,
        "quantifier": loaded.quantifier,
        "hypotheses": hypotheses,
        "assumptions": list(assumptions),
        "reflection": reflection,
    }
    version = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()[:16]
    return {
        "claim_id": f"claim:{loaded.declaration}",
        "claim_version": version,
        "declaration": loaded.declaration,
        "variables": [str(v) for v in loaded.variables],
        "record": rel.as_posix(),
        **body,
    }


def baseline_claim(paths: status.Paths) -> dict:
    """The original claim: the theorem for every real number, no assumption."""
    return claim_from_record(paths.root, paths.rel(paths.baseline_record), ())


def current_claim(paths: status.Paths, store_dir) -> dict:
    """The latest revision recorded in the store, re-read from its live record, or the original claim."""
    _, revisions, _ = store.load_history(store_dir)
    if not revisions:
        return baseline_claim(paths)
    last = revisions[-1]
    return claim_from_record(paths.root, last["record"], last["assumptions"])


# ---- the rows of the corrected claim -------------------------------------------------------------------------------


def _holds(hypothesis, variable, value) -> bool:
    verdict = hypothesis.xreplace({variable: value})
    if verdict == sympy.true:
        return True
    if verdict == sympy.false:
        return False
    raise ClaimError(f"hypothesis {hypothesis!r} is not decided at {value}: {verdict!r}")


def classify_rows(loaded, provenance: dict) -> list[dict]:
    """U4's exact rows, each marked by the claim's hypotheses: agrees | violation | out of domain."""
    variable = loaded.variables[0]
    out = []
    for row in build_rows(loaded, provenance):
        inside = all(_holds(h, variable, row["input"]) for h in loaded.hypotheses)
        item = row_to_json(row)
        item.pop("provenance", None)
        item["in_domain"] = inside
        item["status"] = ("agrees" if row["theorem_agrees"] else "violation") if inside else "out of domain"
        out.append(item)
    return out


def corrected_claim(paths: status.Paths) -> dict:
    """The corrected claim: the cancellation record's own hypotheses are its assumptions (U10: the reconstruction binding names it)."""
    record_rel = paths.rel(paths.cancellation_record)
    hypotheses = claim_from_record(paths.root, record_rel, ())["hypotheses"]
    return claim_from_record(paths.root, record_rel, hypotheses)


def _cancellation(paths: status.Paths, original: dict) -> dict:
    record_rel = paths.rel(paths.cancellation_record)
    try:
        loaded = loader.load(json.loads(paths.cancellation_record.read_text(encoding="utf-8")))
    except (OSError, ValueError, loader.ReflectionError) as err:
        raise ClaimError(f"{record_rel}: {type(err).__name__}: {err}") from err
    claim = corrected_claim(paths)
    provenance = {
        "expression": claim["expression"],
        "declaration": claim["declaration"],
        "reflection": claim["reflection"],
        "sample_population": rows_mod.population_label(),
    }
    rows = classify_rows(loaded, provenance)
    excluded = [r["sample_id"] for r in rows if not r["in_domain"]]
    counterexamples = [r["sample_id"] for r in rows if not r["in_domain"] and not r["theorem_agrees"]]
    assumption = " and ".join(claim["assumptions"])
    return {
        "choice": "cancellation",
        "state": "corrected",
        "text": (
            f"The claim is restricted to {assumption}. This is a new claim ({claim['claim_id']}, version "
            f"{claim['claim_version']}) with its own reflection ({claim['reflection']['id']}) and its own checks; the original "
            f"claim ({original['claim_id']}) is unchanged and keeps its own evidence."
        ),
        "original": original,
        "claim": claim,
        "population": provenance["sample_population"],
        "rows": rows,
        "excluded_population": {
            "selection_key": SELECTION_KEY,
            "assumption": assumption,
            "sample_ids": excluded,
            "count": len(excluded),
            "kept_as_counterexamples": counterexamples,
            "note": (
                f"These {len(excluded)} sample points fail the assumption {assumption}. They stay as counterexamples to the "
                "original expectation, outside the corrected claim's domain; they are not violations of the corrected claim."
            ),
        },
        "formal": status.corrected_formal(paths, claim),
        "original_formal": status.declaration_formal(paths, original["declaration"]),
    }


def _gap(paths: status.Paths, original: dict) -> dict:
    record, cause = status.read_json(paths, paths.rows)
    gap = {
        "theorem": original["expression"],
        "expectation": "the initial expectation: the left side equals the input",
        "failing_count": None,
        "of": None,
        "sample_ids": [],
        "cause": cause,
    }
    if record is None:
        return gap
    rows = record.get("rows") if isinstance(record.get("rows"), list) else []
    failing = [r.get("sample_id") for r in rows if r.get("expectation_agrees") is False]
    gap.update(failing_count=len(failing), of=len(rows), sample_ids=failing, cause=None)
    return gap


def choose(paths: status.Paths, choice: str) -> dict:
    """What a choice does. Pure: it writes nothing (the store records a revision only when asked to)."""
    if choice not in CHOICES:
        raise ValueError(f"unknown choice {choice!r}: one of {', '.join(CHOICES)}")
    original = baseline_claim(paths)
    if choice == "magnitude":
        formal = status.declaration_formal(paths, original["declaration"])
        return {
            "choice": choice,
            "state": "kept",
            "text": "The theorem is kept for every real number, with no added assumption.",
            "original": original,
            "claim": original,
            "formal": formal,
            "original_formal": formal,
        }
    if choice == "cancellation":
        return _cancellation(paths, original)
    gap = _gap(paths, original)
    where = "" if gap["failing_count"] is None else f" at {gap['failing_count']} of {gap['of']} sample points"
    return {
        "choice": choice,
        "state": "ask",
        "text": (
            f"The reflection is refused as a reading of the expected claim: the theorem it states is {original['expression']}, "
            f"and the expected cancellation fails{where}. Nothing is corrected and nothing is recorded as a claim; back to Ask."
        ),
        "original": original,
        "gap": gap,
    }
