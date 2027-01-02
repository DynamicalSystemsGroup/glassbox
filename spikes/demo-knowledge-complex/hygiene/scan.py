"""THROWAWAY SPIKE (S0/WP25-U3c, R13): the hygiene scanners behind `run.sh hygiene`.

Each `check_*` takes plain data (paths, sizes, container rows, file text) and returns messages, `HYGIENE-FAIL <name>: ...`,
so a fixture can plant each failure. The text scans (host path, vendor name) and the launch-site scan are hints: they read
text, they do not prove the tree is clean or every launch checked. `run_checks` gathers the data from git and docker.
Standard library only.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ZONE = "spikes/demo-knowledge-complex/"
MAX_BYTES = 1024 * 1024
PACKAGE_LABEL = "demo-knowledge-complex"  # the label the launch policy (mountpolicy.py PACKAGE_LABEL) puts on every container
HINT = "(hint: a text scan, not the guarantee)"
LAUNCH_HINT = "(hint: a static text check, not the guarantee)"

# Built from pieces: this file is tracked and scanned too, and must not hold a host path or a vendor name as one literal.
_HOME_DIRS = "|".join(["/Us" + "ers/", "/ho" + "me/", r"[A-Za-z]:\\Us" + r"ers\\"])
HOST_PATH_RE = re.compile(r"(?:%s)[A-Za-z0-9_.-]" % _HOME_DIRS)
_VENDORS = ["anth" + "ropic", "open" + "ai", "chat" + "gpt", "gem" + "ini", "cla" + "ude"]
VENDOR_RE = re.compile("|".join(_VENDORS), re.IGNORECASE)

# a shell launch: `docker run` where a command can start (line start, after ; & | ( $( or a keyword), not inside a message
SH_LAUNCH_RE = re.compile(
    r"""(?:^|[;&|(`{]|\$\(|\b(?:then|do|else|exec|command|sudo|env))\s*(?:\w+=\S*\s+)*["']?docker["']?\s+(?:container\s+)?(?:run|create|start)\b"""
)
PY_LAUNCH_RE = re.compile(
    r"""["']docker["']\s*,\s*(?:["']container["']\s*,\s*)?["'](run|create|start)["']|\bdocker\s+(?:container\s+)?(run|create|start)\b"""
)


POLICY_CALLS = ("build_argv(", "policy_argv(")  # the policy as a function, and as the program bridge/ runs


class NoBase(Exception):
    pass


def _fail(name, detail):
    return f"HYGIENE-FAIL {name}: {detail}"


def check_zone(paths):
    return [_fail("outside-zone", f"{p} is a tracked path outside {ZONE}") for p in paths if not p.startswith(ZONE)]


def check_src(paths):
    return [_fail("src-path", f"{p} is a src/ path") for p in paths if "src" in Path(p).parts[:-1]]


def check_sizes(sizes, limit=MAX_BYTES):
    return [_fail("big-file", f"{p} is {n} bytes, over {limit}") for p, n in sizes.items() if n > limit]


def check_containers(rows):
    """rows: (name, state, package label, run label). F6: a container counts only if it carries THIS package's label (the launch
    policy puts `glassbox.package=<this package>` and a run id on every container it starts, and every one is --rm, so one that
    still exists when hygiene runs outlived its run). Another session's `glassbox-` container, with no label or another
    package's, is not this package's and never fails hygiene. The name decides nothing."""
    out = []
    for name, state, package, run in rows:
        if package != PACKAGE_LABEL:
            continue
        word = "container-running" if state == "running" else "container-stopped"
        out.append(_fail(word, f"{name} ({state}, {run or 'no run id'}) outlived its run; remove it"))
    return out


def check_text(files):
    """files: {path: text}. Host paths and model-vendor names, a text scan: a hint, never the guarantee."""
    out = []
    for path, text in files.items():
        for n, line in enumerate(text.splitlines(), 1):
            if HOST_PATH_RE.search(line):
                out.append(_fail("host-path", f"{path}:{n} looks like a host home-directory path {HINT}"))
            if VENDOR_RE.search(line):
                out.append(_fail("vendor-name", f"{path}:{n} names a model vendor {HINT}"))
    return out


# B13 floor (condition 3): words that let Lean code redefine meaning or escape the kernel, in the claim and data modules.
B13_WORDS = ("notation", "macro", "macro_rules", "syntax", "elab", "implemented_by", "extern", "partial", "unsafe", "opaque")
B13_RE = re.compile(r"(?<![A-Za-z0-9_.'])(%s)(?![A-Za-z0-9_'])" % "|".join(B13_WORDS))
B13_HINT = (
    "(hint: a text scan, not the guarantee; the guarantee is U2b's gate in lean/steps/statements.sh: structural Expr "
    "comparison, the origin of each constant, the claim module's exact imports, and the pins; known misses: strings and "
    "unterminated comments confuse the comment blanker, other words (axiom, initialize, infix, run_cmd, #eval, sorry) and "
    "other files are not read)"
)


def _b13_target(rel):
    return rel == "lean/KC/Claims.lean" or (rel.startswith("lean/KC/Data/") and rel.endswith(".lean") and rel.count("/") == 3)


def b13_texts(root):
    """{path relative to the spike root: text} for the claim module and the data modules under `root`."""
    root = Path(root)
    out = {}
    for f in sorted((root / "lean" / "KC").rglob("*.lean")):
        rel = f.relative_to(root).as_posix()
        if _b13_target(rel) and f.is_file() and not f.is_symlink():
            out[rel] = f.read_text(encoding="utf-8", errors="replace")
    return out


def _lean_code_lines(text):
    """(line number, text with Lean comments blanked): `--` to end of line and nested `/- ... -/` blocks."""
    depth, out = 0, []
    for n, line in enumerate(text.splitlines(), 1):
        kept, i = [], 0
        while i < len(line):
            two = line[i : i + 2]
            if two == "/-":
                depth += 1
                i += 2
            elif two == "-/" and depth:
                depth -= 1
                i += 2
            elif depth:
                i += 1
            elif two == "--":
                break
            else:
                kept.append(line[i])
                i += 1
        out.append((n, "".join(kept)))
    return out


def check_b13(files):
    """files: {path: Lean text} of the claim module and the data modules. A hint, never the guarantee (see B13_HINT)."""
    out = []
    for path, text in files.items():
        for n, line in _lean_code_lines(text):
            for m in B13_RE.finditer(line):
                out.append(_fail("b13-word", f"{path}:{n} has the word `{m.group(1)}` {B13_HINT}"))
    return out


# R6 (condition 6): a model client, or an import from lean/, in a bridge Python file.
_CLIENT_MODULES = ["anth" + "ropic", "open" + "ai", "google.generativeai", "litellm", "langchain", "ollama", "cohere", "mistralai"]
_LEAN_MODULES = ["lean", "KC"]
BRIDGE_HINT = (
    "(hint: a static scan of import statements, not the guarantee; the guarantee is the lock's pinned, hashed imports "
    "(uv run --frozen from uv.lock) and the network being off)"
)


def _imported_modules(tree):
    import ast

    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                yield n.lineno, a.name
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            yield n.lineno, n.module


def check_bridge_imports(files):
    """files: {path: text}. Only `bridge/*.py` (relative to the spike, or with the zone prefix) is read. A hint."""
    import ast

    out = []
    for path, text in files.items():
        rel = path[len(ZONE):] if path.startswith(ZONE) else path
        if not (rel.startswith("bridge/") and rel.endswith(".py")):
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError:
            out.append(_fail("bridge-import", f"{path} does not parse, so its imports were not read {BRIDGE_HINT}"))
            continue
        for n, mod in _imported_modules(tree):
            if any(mod == c or mod.startswith(c + ".") for c in _CLIENT_MODULES):
                out.append(_fail("bridge-import", f"{path}:{n} imports `{mod}`, a model client {BRIDGE_HINT}"))
            elif mod.split(".")[0] in _LEAN_MODULES:
                out.append(_fail("bridge-import", f"{path}:{n} imports `{mod}` from lean/ {BRIDGE_HINT}"))
    return out


def _launch_exempt(path):
    rel = path[len(ZONE):] if path.startswith(ZONE) else path
    return rel.startswith(("tests/", "hygiene/")) or not rel.endswith((".sh", ".py"))


def _code_only(text):
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


def check_launches(files):
    """files: {path: text}. Every container launch in the package goes through the launch policy: a shell `docker run` (or
    create, start; `docker container run`, `command docker`, a quoted docker) is only through `policy_docker_run`, a Python one
    only in a file that calls `build_argv(` or `policy_argv(` outside a comment. A hint: see log/U9.md for the spellings it misses."""
    out = []
    for path, text in files.items():
        if _launch_exempt(path):
            continue
        if path.endswith(".sh"):
            for n, line in enumerate(text.splitlines(), 1):
                if not line.lstrip().startswith("#") and SH_LAUNCH_RE.search(line):
                    out.append(_fail("launch-unchecked", f"{path}:{n} starts a container outside policy_docker_run {LAUNCH_HINT}"))
        elif not any(call in _code_only(text) for call in POLICY_CALLS):
            for n, line in enumerate(text.splitlines(), 1):
                if not line.lstrip().startswith("#") and PY_LAUNCH_RE.search(line):
                    out.append(_fail("launch-unchecked", f"{path}:{n} starts a container in a file that never asks the mount policy ({' or '.join(POLICY_CALLS)}) {LAUNCH_HINT}"))
    return out


# ---- gathering (git, docker)


def _git(repo, *args):
    p = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    return p


def default_base(repo):
    p = _git(repo, "merge-base", "origin/dev", "HEAD")
    if p.returncode != 0 or not p.stdout.strip():
        raise NoBase("no base given and no merge-base with origin/dev (fetch it, or pass the base as the argument)")
    return p.stdout.strip()


def changed_paths(repo, base):
    p = _git(repo, "diff", "--name-only", f"{base}..HEAD")
    if p.returncode != 0:
        raise NoBase(f"git diff --name-only {base}..HEAD failed: {p.stderr.strip()}")
    return sorted(x for x in p.stdout.splitlines() if x)


def tracked_files(repo):
    p = _git(repo, "ls-files")
    return sorted(x for x in p.stdout.splitlines() if x)


def sizes(repo, paths):
    out = {}
    for rel in paths:
        f = Path(repo) / rel
        if f.is_file() and not f.is_symlink():
            out[rel] = f.stat().st_size
    return out


def read_texts(repo, paths):
    out = {}
    for rel in paths:
        f = Path(repo) / rel
        if not f.is_file() or f.is_symlink():
            continue
        try:
            out[rel] = f.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
    return out


def docker_rows():
    """(name, state, package label, run label) of every container, running or not, that docker says carries this package's
    label. None if docker cannot be asked. The label is read back from each row, so a row that does not carry it (an
    unfiltered answer, a short line) reads as unlabelled and is never this package's."""
    fmt = '{{.Names}}\t{{.State}}\t{{.Label "glassbox.package"}}\t{{.Label "glassbox.run"}}'
    try:
        p = subprocess.run(
            ["docker", "ps", "-a", "--filter", f"label=glassbox.package={PACKAGE_LABEL}", "--format", fmt],
            capture_output=True, text=True, timeout=60,
        )  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    rows = []
    for line in p.stdout.splitlines():
        f = line.split("\t")
        if len(f) >= 2:
            rows.append((f[0], f[1], f[2] if len(f) > 2 else "", f[3] if len(f) > 3 else ""))
    return rows


def run_checks(repo, base, containers):
    """Every message for the repository at `repo`, diffed from `base`. containers: rows, or None if docker was unreachable."""
    tracked = tracked_files(repo)
    zone = [p for p in tracked if p.startswith(ZONE)]
    changed = changed_paths(repo, base)
    mine = sorted(set(changed) | set(zone))  # what this package changed or holds; the rest of the repository is not its to judge
    msgs = check_zone(changed) + check_src(mine)
    msgs += check_sizes(sizes(repo, mine))
    if containers is None:
        msgs.append(_fail("container-check-unavailable", "docker could not be asked for the containers"))
    else:
        msgs += check_containers(containers)
    texts = read_texts(repo, zone)
    msgs += check_text(texts) + check_launches(texts)
    msgs += check_b13(b13_texts(Path(repo) / ZONE))
    msgs += check_bridge_imports(texts)
    return msgs


def main(argv):
    repo = os.environ.get("REPO_ROOT") or os.getcwd()
    base = argv[0] if argv else ""
    try:
        base = base or default_base(repo)
        msgs = run_checks(repo, base, docker_rows())
    except NoBase as e:
        print(_fail("no-base", str(e)))
        return 1
    for m in msgs:
        print(m)
    if msgs:
        print(f"hygiene: {len(msgs)} problem(s) (base {base})")
        return 1
    print(f"hygiene: clean (base {base}; the host-path, vendor-name, launch-site, b13-word and bridge-import checks are hints, not the guarantee)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
