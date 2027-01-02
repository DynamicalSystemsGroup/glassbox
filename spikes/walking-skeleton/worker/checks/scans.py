"""THROWAWAY SPIKE (S0/WP7-U5): the two static scans of the worker's steps, standard library only.

`b9_scan(package_dir)`: the reflection side (`reflection.py` and everything it imports inside the package, transitively) must not import
from projection (B9), by any static form: `import pkg.projection`, `from pkg import projection`, `from . import projection`,
`from .projection import x`, an import string given to `importlib` or `__import__`, and any dynamic loading whose target cannot be read
(which is refused, since a scan cannot see it). A static scan is not a boundary: it is a check that the written imports keep the two apart.

`no_model_scan(root)`: the worker's imports (every `.py` under `root/gb_worker`), its declared dependencies (`pyproject.toml`) and its
locked packages (`uv.lock`) name no model client, and name nothing beyond the standard library.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

DYNAMIC = {"__import__", "import_module", "spec_from_file_location", "run_path", "run_module", "exec", "eval", "compile"}
IMPORTERS = {"__import__", "import_module"}


def _callee(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def imports_of(path: Path, pkg: str) -> tuple[list[str], list[str]]:
    """The dotted names a module may import (candidates: a `from` import gives the module and each `module.name`), and the dynamic
    loads whose target is not a constant string."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    cands: list[str] = []
    unresolved: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            cands += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level > 0:
                base = pkg + ("." + base if base else "")
            if node.module or node.level == 0:
                cands.append(base)
            cands += [f"{base}.{a.name}" if base else a.name for a in node.names]
        elif isinstance(node, ast.Call) and _callee(node) in DYNAMIC:
            name = _callee(node)
            arg = node.args[0] if node.args else None
            if name in IMPORTERS and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                cands.append(arg.value)
            else:
                unresolved.append(f"{path.name}:{node.lineno}: dynamic loading by {name}() whose target cannot be read")
    return cands, unresolved


def b9_scan(package_dir: Path, entry: str = "reflection") -> list[str]:
    pkg = package_dir.name
    findings: list[str] = []
    seen: set[str] = set()
    stack = [entry]
    while stack:
        mod = stack.pop()
        if mod in seen:
            continue
        seen.add(mod)
        f = package_dir / f"{mod}.py"
        if not f.is_file():
            findings.append(f"{pkg}/{mod}.py is missing")
            continue
        cands, unresolved = imports_of(f, pkg)
        findings += unresolved
        for c in cands:
            parts = c.split(".")
            if "projection" in parts:
                findings.append(f"{pkg}/{mod}.py (reflection side) imports {c}, which is projection")
            if parts[0] == pkg and len(parts) > 1:
                stack.append(parts[1])
    return findings


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name.strip().lower())


def _req_name(spec: str) -> str:
    m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", spec)
    return _norm(m.group(1)) if m else _norm(spec)


def no_model_scan(root: Path, models: set[str]) -> list[str]:
    findings: list[str] = []
    stdlib = set(sys.stdlib_module_names)
    pkg_dir = root / "gb_worker"
    files = sorted(pkg_dir.rglob("*.py"))
    if not files:
        findings.append(f"no worker source under {pkg_dir}")
    for f in files:
        cands, unresolved = imports_of(f, "gb_worker")
        findings += [u for u in unresolved if "import" in u]
        for c in cands:
            top = c.split(".")[0]
            if _norm(top) in models or any(_norm(c).startswith(m + "_") or _norm(c) == m for m in models):
                findings.append(f"{f.name}: imports a model client ({c})")
            elif top not in stdlib and top != "gb_worker":
                findings.append(f"{f.name}: imports {c}, which is not the standard library")
    pyproject = root / "pyproject.toml"
    deps: list[str] = []
    if pyproject.is_file():
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        proj = data.get("project", {})
        deps += proj.get("dependencies", [])
        for group in proj.get("optional-dependencies", {}).values():
            deps += group
        for group in data.get("dependency-groups", {}).values():
            deps += [g for g in group if isinstance(g, str)]
    else:
        findings.append("pyproject.toml is missing")
    lock = root / "uv.lock"
    if lock.is_file():
        own = _norm(tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {}).get("name", "")) if pyproject.is_file() else ""
        for p in tomllib.loads(lock.read_text(encoding="utf-8")).get("package", []):
            if _norm(p["name"]) != own:
                deps.append(p["name"])
    else:
        findings.append("uv.lock is missing")
    for d in deps:
        n = _req_name(d)
        findings.append(f"dependency {d}: " + ("a model client" if n in models else "beyond the standard library"))
    return findings
