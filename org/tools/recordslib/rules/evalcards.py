"""Evaluation runs and cards: no run predates its card, every card has a trigger row (S0/WP2a R10).

A run is a directory `evaluation/runs/<date>-<card>/`; its card is a file `evaluation/cards/<card>.*` (a file name
`<card>-<words>.*` also serves). The card's first commit must be a proper ancestor of the run's first commit: the commit
that proves it came first, not a date someone typed. Without history the run rule reports `history-unavailable`
(S0/WP2a R18, recordslib/rules/history.py).
"""

import re
from pathlib import Path

from recordslib.findings import Finding
from recordslib.rules import history
from recordslib.yamlio import YamlError, load_yaml

RULES = {
    "run-before-card": "an evaluation run whose card was not committed strictly before the run's first commit",
    "run-no-card": "an evaluation run directory that names no card file in evaluation/cards/",
    "card-no-trigger": "a card in evaluation/cards/ with no row in evaluation/triggers.yaml (or no readable triggers file)",
}

CARDS, RUNS, TRIGGERS = (
    "evaluation/cards",
    "evaluation/runs",
    "evaluation/triggers.yaml",
)
_RUN = re.compile(r"^\d{4}-\d{2}-\d{2}-(.+)$")


def _names_match(a: str, b: str) -> bool:
    return a == b or a.startswith(b + "-") or b.startswith(a + "-")


def _files(root, rel):
    d = Path(root) / rel
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.is_file() and not p.name.startswith("."))


def _dirs(root, rel):
    d = Path(root) / rel
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.is_dir() and not p.name.startswith("."))


def _trigger_cards(root):
    """(set of card ids in triggers.yaml, None) or (None, why it cannot be read)."""
    try:
        data = load_yaml((Path(root) / TRIGGERS).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"{TRIGGERS} does not exist"
    except (OSError, UnicodeDecodeError, YamlError) as e:
        return None, f"{TRIGGERS} cannot be read: {e}"
    if not isinstance(data, list):
        return None, f"{TRIGGERS} is not a list of rows"
    return {str(r["card"]) for r in data if isinstance(r, dict) and "card" in r}, None


def _first_commit(root, rel):
    r = history.git(root, "log", "--reverse", "--format=%H", "--", rel)
    if r is None or r.returncode != 0:
        return None
    out = r.stdout.split()
    return out[0] if out else None


def _is_ancestor(root, a, b):
    r = history.git(root, "merge-base", "--is-ancestor", a, b)
    return r is not None and r.returncode == 0


def _commit_time(root, sha):
    r = history.git(root, "show", "-s", "--format=%ct", sha)
    return int(r.stdout.strip()) if r is not None and r.returncode == 0 else 0


def _earlier(root, first, second):
    """Is commit `first` strictly earlier than `second`: by ancestry, and by commit time only when unrelated."""
    if first == second:
        return False
    if _is_ancestor(root, first, second):
        return True
    if _is_ancestor(root, second, first):
        return False
    return _commit_time(root, first) < _commit_time(root, second)


def run(ctx):
    root = ctx.root
    cards = _files(root, CARDS)
    runs = _dirs(root, RUNS)
    if cards:
        rows, why = _trigger_cards(root)
        for c in cards:
            rel = f"{CARDS}/{c.name}"
            if rows is None:
                yield Finding(
                    "card-no-trigger", rel, None, f"{why}, so the card has no row"
                )
            elif not any(_names_match(c.stem, r) for r in rows):
                yield Finding(
                    "card-no-trigger",
                    rel,
                    None,
                    f"no row for card {c.stem} in {TRIGGERS}",
                )
    if not runs:
        ctx.note(
            "evalcards: no run in evaluation/runs/, so no run is checked against its card"
        )
        return
    reason = history.unavailable_reason(root, None)
    if reason is not None:
        yield from history.unavailable(ctx, "run-before-card", reason, RUNS)
    for d in runs:
        rel = f"{RUNS}/{d.name}"
        m = _RUN.match(d.name)
        if not m:
            yield Finding(
                "run-no-card",
                rel,
                None,
                "the directory name is not <date>-<card>, so it names no card",
            )
            continue
        name = m.group(1)
        files = [c for c in cards if _names_match(c.stem, name)]
        files.sort(key=lambda c: (c.stem != name, c.name))
        if not files:
            yield Finding(
                "run-no-card", rel, None, f"no card file for {name} in {CARDS}/"
            )
            continue
        if reason is not None:
            continue
        card_rel = f"{CARDS}/{files[0].name}"
        card_first = _first_commit(root, card_rel)
        run_first = _first_commit(root, rel)
        if run_first is None:
            continue  # the run is not committed yet, so it cannot predate anything
        if card_first is None:
            yield Finding(
                "run-before-card",
                rel,
                None,
                f"its card {card_rel} has no commit, so it was not registered before the run",
            )
        elif not _earlier(root, card_first, run_first):
            yield Finding(
                "run-before-card",
                rel,
                None,
                f"its card {card_rel} was first committed at {card_first[:7]}, not before the run's first commit {run_first[:7]}",
            )
