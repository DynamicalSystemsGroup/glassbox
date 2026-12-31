"""S0/WP2c R10: the locked runtime closure of glassbox-records and its wheels. Reads uv.lock only; no network."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MEMBER = "glassbox-records"
# The closure as found by hand (S0/WP2a-R16): the two direct dependencies and what they pull in.
EXPECTED = {
    "attrs",
    "jsonschema",
    "jsonschema-specifications",
    "pyyaml",
    "referencing",
    "rpds-py",
    "typing-extensions",
}
LINUX = {"arm64": ("aarch64",), "amd64": ("x86_64",)}


def load(path=ROOT / "uv.lock"):
    return tomllib.loads(Path(path).read_text())


def closure(lock, member=MEMBER):
    """Names reachable from the member through `dependencies` (not dev groups), the member excluded."""
    by_name = {}
    for p in lock["package"]:
        by_name.setdefault(p["name"], []).append(p)
    seen, todo = set(), [d["name"] for d in by_name[member][0].get("dependencies", [])]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for p in by_name[name]:
            todo += [d["name"] for d in p.get("dependencies", [])]
    return seen


def wheel_tags(wheel):
    """(python tag, abi tag, [platform tags]) from a wheel's file name in its url."""
    fname = wheel["url"].rsplit("/", 1)[-1].removesuffix(".whl")
    parts = fname.split("-")
    return parts[-3], parts[-2], parts[-1].split(".")


def problems(lock):
    """Every locked entry of the closure that is neither pure Python nor has linux wheels for both arches."""
    names = closure(lock)
    out = []
    for p in lock["package"]:
        if p["name"] not in names:
            continue
        wheels = p.get("wheels", [])
        if not wheels:
            out.append(f"{p['name']}: no wheels")
            continue
        platforms = [t for w in wheels for t in wheel_tags(w)[2]]
        if all(t == "any" for t in platforms):
            continue  # pure Python
        for arch, markers in LINUX.items():
            linux = [
                t
                for t in platforms
                if re.match(r"(many|musl)linux", t) and t.endswith(markers)
            ]
            if not linux:
                out.append(f"{p['name']}: no linux/{arch} wheel")
    return out


def test_runtime_closure_is_pyyaml_jsonschema_and_their_dependencies():
    assert closure(load()) == EXPECTED


def test_every_locked_distribution_is_pure_python_or_has_both_linux_wheels():
    assert problems(load()) == []


def test_only_pyyaml_and_rpds_py_are_platform_wheels():
    lock = load()
    names = closure(lock)
    platform = {
        p["name"]
        for p in lock["package"]
        if p["name"] in names
        and any(t != "any" for w in p["wheels"] for t in wheel_tags(w)[2])
    }
    assert platform == {"pyyaml", "rpds-py"}


def test_a_distribution_added_to_the_closure_is_found():
    lock = load()
    lock["package"].append(
        {"name": "extra", "version": "1", "wheels": [], "dependencies": []}
    )
    [m] = [p for p in lock["package"] if p["name"] == MEMBER]
    m["dependencies"].append({"name": "extra"})
    assert closure(lock) != EXPECTED
    assert problems(lock) == ["extra: no wheels"]


def test_a_removed_platform_wheel_is_found():
    lock = load()
    for p in lock["package"]:
        if p["name"] == "pyyaml":
            p["wheels"] = [
                w
                for w in p["wheels"]
                if not any(t.endswith("aarch64") for t in wheel_tags(w)[2])
            ]
    assert problems(lock) == ["pyyaml: no linux/arm64 wheel"]
