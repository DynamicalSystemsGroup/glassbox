"""THROWAWAY SPIKE (S0/WP7-U5): the two static scans of the worker's steps, standard library only. A static scan is NOT a boundary: it checks what is written, and lists below what it does not see.

`b9_scan(package_dir)`: the reflection side is `reflection.py`, the package's `__init__.py` (importing any module of a package runs it) and every module of the package they reach. It must not:
  - import projection by any written form: `import pkg.projection`, `from pkg import projection`, `from . import projection`, `from .projection import x`, a constant import string given to
    `importlib` or `__import__`; import the package root (`import pkg`, whose attributes reach sibling modules); or star-import from the package;
  - mention `projection` in a name, an attribute or a string (outside docstrings);
  - use a route by which a module can be reached without a readable import: `getattr`, `vars`, `globals`, `locals`, `setattr`, `__dict__`, `__builtins__`, `sys.modules`, `import_module`,
    `__import__`, `spec_from_file_location`, `run_path`, `run_module`, `exec`, `eval`, `compile` (any reference, so an alias of one is caught too).
  NOT seen: data flow (the two modules share one process), a module file read as text and run by other means, any route not in the list above, a string assembled to name a module and used by
  a route not in the list.

`no_model_scan(root)`: the worker's imports (every `.py` under `root/gb_worker`), its declared dependencies (`pyproject.toml`) and its locked packages (`uv.lock`) must be the standard library and
the worker itself; no string may be run as code or loaded as a module by a route above; and no standard-library module that can reach the network or start a program may be imported (a list of
module names in this file). NOT seen: what a permitted module does at run time, a model reached through a file or a pipe some other way.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

DYNAMIC = {"__import__", "import_module", "spec_from_file_location", "run_path", "run_module", "exec", "eval", "compile"}
IMPORTERS = {"__import__", "import_module"}
REACH_B9 = DYNAMIC | {"getattr", "setattr", "delattr", "vars", "globals", "locals", "__builtins__", "__dict__"}
# standard-library modules that can reach the network or start another program: a worker has no business with them (module names, not vendor names)
NETWORK_MODULES = {
    "socket", "ssl", "http", "urllib", "ftplib", "smtplib", "poplib", "imaplib", "nntplib", "telnetlib", "xmlrpc", "asyncio", "socketserver",
    "selectors", "select", "webbrowser", "wsgiref", "asyncore", "asynchat", "smtpd", "subprocess", "ctypes", "multiprocessing", "pty", "os",
}  # fmt: skip


def _callee(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def _parse(path: Path) -> ast.AST:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def imports_of(path: Path, pkg: str, modpkg: str | None = None) -> tuple[list[str], list[str], list[str]]:
    """(candidates, unresolved, roots). Candidates: the dotted names a module may import (a `from` import gives the module and each `module.name`). Unresolved: dynamic loads whose target is not a
    constant string, and star imports. Roots: `import pkg` forms that bind the package root. `modpkg` is the dotted package the file lives in (for relative imports); default `pkg`."""
    modpkg = modpkg or pkg
    tree = _parse(path)
    cands: list[str] = []
    unresolved: list[str] = []
    roots: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                cands.append(a.name)
                if a.asname is None and a.name.split(".")[0] == pkg:
                    roots.append(f"{path.name}:{node.lineno}: imports the package root ({a.name}); its attributes reach sibling modules")
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level > 0:
                anchor = modpkg.split(".")
                anchor = anchor[: max(1, len(anchor) - (node.level - 1))]
                base = ".".join(anchor) + ("." + base if base else "")
            if node.module or node.level == 0:
                cands.append(base)
            for a in node.names:
                if a.name == "*":
                    unresolved.append(f"{path.name}:{node.lineno}: star import from {base}: its names cannot be read")
                else:
                    cands.append(f"{base}.{a.name}" if base else a.name)
        elif isinstance(node, ast.Call) and _callee(node) in DYNAMIC:
            name = _callee(node)
            arg = node.args[0] if node.args else None
            if name in IMPORTERS and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                cands.append(arg.value)
            else:
                unresolved.append(f"{path.name}:{node.lineno}: dynamic loading by {name}() whose target cannot be read")
    return cands, unresolved, roots


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                ids.add(id(first.value))
    return ids


def references(path: Path, reach: set[str], token: str | None) -> list[str]:
    """Every reference (a name or an attribute, called or not) to a name in `reach`, `sys.modules`, and (if `token`) any name, attribute or non-docstring string containing the token."""
    tree = _parse(path)
    docs = _docstring_nodes(tree)
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            # `from importlib import import_module as im`: the alias hides the name from every later reference, so the import itself is the finding
            for a in node.names:
                if a.name in reach:
                    out.append(f"{path.name}:{node.lineno}: uses {a.name} (imported as {a.asname or a.name}), which can reach a module by a route the scan cannot read")
        ident = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
        if ident is not None:
            if ident in reach:
                out.append(f"{path.name}:{node.lineno}: uses {ident}, which can reach a module by a route the scan cannot read")
            if isinstance(node, ast.Attribute) and ident == "modules" and isinstance(node.value, ast.Name) and node.value.id == "sys":
                out.append(f"{path.name}:{node.lineno}: uses sys.modules, which can reach a module by a route the scan cannot read")
            if token and token in ident.lower():
                out.append(f"{path.name}:{node.lineno}: mentions {token} ({ident})")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs and token and token in node.value.lower():
            out.append(f"{path.name}:{node.lineno}: mentions {token} (in the string {node.value[:40]!r})")
    return out


def b9_scan(package_dir: Path, entry: str = "reflection") -> list[str]:
    pkg = package_dir.name
    findings: list[str] = []
    seen: set[str] = set()
    stack: list[tuple[str, ...]] = [("__init__",), (entry,)]
    while stack:
        mod = stack.pop()
        if mod in seen:
            continue
        seen.add(mod)
        rel = "/".join(mod)
        # a module is a file `a/b.py` or a package DIRECTORY `a/b/__init__.py`; importing a.b.c runs a, a.b and a.b.c, so every prefix is a module
        if (package_dir / f"{rel}.py").is_file():
            f, modpkg = package_dir / f"{rel}.py", ".".join([pkg, *mod[:-1]])
        elif (package_dir / rel / "__init__.py").is_file():
            f, modpkg = package_dir / rel / "__init__.py", ".".join([pkg, *mod])
        else:
            if mod == (entry,):
                findings.append(f"{pkg}/{entry}.py is missing")
            continue  # `__init__` may be absent (a namespace package); any other name that is no file or package is a name, not a module
        shown = f"{pkg}/{f.relative_to(package_dir).as_posix()}"
        cands, unresolved, roots = imports_of(f, pkg, modpkg)
        findings += unresolved + roots + references(f, REACH_B9, "projection")
        for c in cands:
            parts = c.split(".")
            if "projection" in parts:
                findings.append(f"{shown} (reflection side) imports {c}, which is projection")
            elif parts[0] == pkg and len(parts) > 1:
                for i in range(2, len(parts) + 1):
                    stack.append(tuple(parts[1:i]))
    return findings


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name.strip().lower())


def no_model_scan(root: Path) -> list[str]:
    findings: list[str] = []
    stdlib = set(sys.stdlib_module_names)
    pkg_dir = root / "gb_worker"
    files = sorted(pkg_dir.rglob("*.py"))
    if not files:
        findings.append(f"no worker source under {pkg_dir}")
    for f in files:
        cands, unresolved, _roots = imports_of(f, "gb_worker")
        findings += unresolved
        findings += references(f, DYNAMIC, None)
        for c in cands:
            top = c.split(".")[0]
            if top in NETWORK_MODULES:
                findings.append(f"{f.name}: imports {c}, which can reach the network or start a program")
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
        findings.append(f"dependency {d}: beyond the standard library")
    return findings
