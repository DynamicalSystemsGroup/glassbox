"""Helpers for `run.sh env` (S0/WP25-U1): structured reads of the lockfile and of the volume's lake manifest.

    helpers.py lock LOCKFILE      prints the interpreter, each locked package with its hashes, and whether the installed
                                  version equals the locked one; exit 1 if any installed version differs
    helpers.py mathlib-rev        reads lake-manifest.json on stdin (JSON) and prints the rev of the package `mathlib`
"""

import json
import platform
import re
import sys
import tomllib
from importlib import metadata


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def lock(path: str) -> int:
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    print(f"python: {platform.python_implementation()} {platform.python_version()}")
    bad = 0
    locked = {}  # a package may be locked at several versions (python-version markers)
    for pkg in sorted(data.get("package", []), key=lambda p: (p["name"], p.get("version", ""))):
        name, ver = pkg["name"], pkg.get("version", "")
        if "source" in pkg and ("virtual" in pkg["source"] or "editable" in pkg["source"]):
            continue  # the project itself
        locked.setdefault(name, []).append(ver)
        sd = pkg.get("sdist", {}).get("hash", "none")
        wheels = [
            f"{w['url'].rsplit('/', 1)[-1]} {w['hash']}"
            for w in pkg.get("wheels", [])
            if "arm64" in w["url"] or "aarch64" in w["url"] or "none-any" in w["url"]
        ]
        shown = "; ".join(wheels[:2]) + (f"; ... ({len(wheels) - 2} more in uv.lock)" if len(wheels) > 2 else "")
        print(f"locked package: {name} {ver} | sdist {sd} | wheels (arm64 or pure): {len(wheels)}: {shown}")
    for name, vers in sorted(locked.items()):
        try:
            inst = metadata.version(_norm(name))
        except metadata.PackageNotFoundError:
            print(f"installed: {name} not installed (locked for a python-version or platform marker)")
            continue
        if inst not in vers:
            print(f"ENV-FAIL installed-mismatch: {name} installed {inst}, locked {', '.join(vers)}")
            bad += 1
        else:
            print(f"installed: {name} {inst} equals the locked version")
    return 1 if bad else 0


def mathlib_rev() -> int:
    try:
        m = json.load(sys.stdin)
        revs = [p.get("rev", "") for p in m.get("packages", []) if p.get("name") == "mathlib"]
        print(revs[0] if len(revs) == 1 else "")
    except Exception as ex:  # unreadable manifest: print nothing, the caller reports the mismatch
        print("", end="")
        print(f"manifest unreadable: {ex}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "lock":
        sys.exit(lock(sys.argv[2]))
    if cmd == "mathlib-rev":
        sys.exit(mathlib_rev())
    print("usage: helpers.py lock LOCKFILE | mathlib-rev", file=sys.stderr)
    sys.exit(2)
