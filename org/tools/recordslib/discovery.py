"""Rule discovery: a module dropped into recordslib/rules/ adds its rules; nothing is registered (S0/WP2a U2).

A rule module defines `RULES`, a dict of rule id to a one-line description, and `run(ctx)`, which yields `Finding`s
(and may call `ctx.note(text)` to say what it did not run, shown by `check -v`). Modules whose name starts with `_`
are not loaded. Rule ids are unique across modules.
"""

import importlib.util
import sys
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent / "rules"


class RuleError(Exception):
    """A rule module that cannot be used (no RULES or run, or a rule id another module already holds)."""


def discover_rules(rules_dir: Path | None = None) -> list:
    d = RULES_DIR if rules_dir is None else Path(rules_dir)
    if not d.is_dir():
        return []
    modules, seen = [], {}
    for f in sorted(d.glob("*.py")):
        if f.name.startswith("_"):
            continue
        name = f"recordslib.rules.{f.stem}"
        spec = importlib.util.spec_from_file_location(name, f)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        rules, run = getattr(mod, "RULES", None), getattr(mod, "run", None)
        if not isinstance(rules, dict) or not rules or not callable(run):
            raise RuleError(
                f"{f.name}: a rule module defines RULES (id to description) and run(ctx)"
            )
        for rid in rules:
            if rid in seen:
                raise RuleError(
                    f"{f.name}: rule id {rid!r} is already held by {seen[rid]}"
                )
            seen[rid] = f.name
        modules.append(mod)
    return modules
