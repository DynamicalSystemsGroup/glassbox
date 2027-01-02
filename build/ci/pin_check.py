"""The pin checker of S0/WP15: exactly what R4, R5 and R6 list, and nothing more.

    uv run build/ci/pin_check.py [ROOT]

ROOT is a repository root (default: the current directory). Exit 0 when clean, 1 with one finding per line
(`file[:line]: rule: message`), 2 for a usage error.

R4  the phase-0 pins agree: `lean-toolchain` is `leanprover/lean4:v<x.y.z>`; `.python-version` satisfies the
    root's `requires-python`; `required-version` is set and is the `version:` of the workflow's uv setup step;
    there is one `uv.lock`; no pin of another `pyproject.toml`, `.python-version` or `lean-toolchain` outside
    `spikes/` disagrees with the root's. (`uv lock --check` is a CI step, not this script's.)
R5  every workflow: `uses:` by full commit SHA with the version in a comment; no `-latest` runner; images by
    digest; a read-only token; no `secrets.`; nothing published, no image or ref pushed; Python only through uv.
R6  every pin file this script knows is listed in `build/pins.md`.
R7  the product image definition (S0/WP26-U6), when `build/image/` has one: every base by digest, the last stage ends
    as a non-root user, no Python, uv or bubblewrap in any stage and no git in the last, every installer in
    `installers.txt` pinned by a sha256; the two files are listed in `build/pins.md` (R6).
"""

import argparse
import json
import os
import re
import sys
import tomllib
from pathlib import Path

import yaml

WORKFLOWS = ".github/workflows"
PINS_MD = "build/pins.md"
# R6: the pin files this checker knows (phase 0's, and the two due by M1, which the page must still list).
KNOWN_PIN_FILES = [
    "lean-toolchain",
    ".python-version",
    "pyproject.toml",
    "uv.lock",
    ".github/workflows/ci.yml",
    "Cargo.lock",
    "lake-manifest.json",
]
SKIP_DIRS = {
    ".git",
    ".venv",
    ".lake",
    ".beam",
    "target",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
}
LEAN_RE = re.compile(r"leanprover/lean4:v\d+\.\d+\.\d+")
SHA_RE = re.compile(r"[0-9a-f]{40}")
DIGEST_RE = re.compile(r"@sha256:[0-9a-f]{64}")
USES_RE = re.compile(r"[\w.-]+/[\w.-]+(?:/[^@\s]+)?@(\S+)")
VERSION_COMMENT_RE = re.compile(r"\s+#\s*v?\d")
LATEST_RE = re.compile(r"-latest\b", re.IGNORECASE)
SECRETS_RE = re.compile(r"\bsecrets\s*[.\[]")
PYTHON_WORD_RE = re.compile(r"(python[\d.]*|pip[\d.]*|pipx|pypy[\d.]*)")
PUBLISH_ACTION_RE = re.compile(
    r"(build-push|login-action|publish|release)", re.IGNORECASE
)
WRAPPERS = {
    "sudo",
    "env",
    "exec",
    "time",
    "command",
    "nohup",
    "if",
    "then",
    "do",
    "else",
    "elif",
    "while",
    "until",
    "!",
}
PUBLISH_COMMANDS = {
    ("docker", "push"),
    ("git", "push"),
    ("uv", "publish"),
    ("cargo", "publish"),
    ("npm", "publish"),
    ("gh", "release"),
}


class Findings:
    def __init__(self) -> None:
        self.items: list[tuple[str, int | None, str, str]] = []

    def add(self, file: str, line: int | None, rule: str, message: str) -> None:
        item = (file, line, rule, message)
        if item not in self.items:
            self.items.append(item)

    def lines(self) -> list[str]:
        out = []
        for file, line, rule, message in self.items:
            where = file if line is None else f"{file}:{line}"
            out.append(f"{where}: {rule}: {message}")
        return out


# ---------------------------------------------------------------------------------------------- R4: the pins


def read(path: Path) -> str | None:
    try:
        return path.read_text()
    except (OSError, UnicodeDecodeError):
        return None


def toml_of(path: Path, rel: str, found: Findings) -> dict | None:
    text = read(path)
    if text is None:
        found.add(rel, None, "R4/pyproject", "missing or unreadable")
        return None
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as err:
        found.add(rel, None, "R4/pyproject", f"not valid TOML: {err}")
        return None


def line_matching(text: str | None, pattern: str) -> int | None:
    for number, line in enumerate((text or "").splitlines(), 1):
        if re.search(pattern, line):
            return number
    return None


def squash(spec: str) -> str:
    return re.sub(r"\s+", "", spec)


def version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def satisfies(version: tuple[int, ...], spec: str) -> bool | None:
    """Whether `version` meets the PEP 440 specifier `spec` (the operators requires-python uses); None if unreadable."""
    for clause in spec.split(","):
        m = re.fullmatch(r"\s*(>=|<=|==|!=|~=|>|<)\s*(\d+(?:\.\d+)*)(\.\*)?\s*", clause)
        if not m:
            return None
        op, bound_text, star = m.groups()
        bound = version_tuple(bound_text)
        width = max(len(version), len(bound), 3)
        v = version + (0,) * (width - len(version))
        b = bound + (0,) * (width - len(bound))
        if star:
            ok = version[: len(bound)] == bound
            ok = ok if op == "==" else (not ok if op == "!=" else None)
        elif op == "~=":
            ok = v >= b and version[: len(bound) - 1] == bound[:-1]
        else:
            ok = {
                ">=": v >= b,
                "<=": v <= b,
                "==": v == b,
                "!=": v != b,
                ">": v > b,
                "<": v < b,
            }[op]
        if ok is None:
            return None
        if not ok:
            return False
    return True


def exact_uv(spec: str | None) -> str | None:
    """The x.y.z of an exact uv pin, written `==x.y.z` or `x.y.z`; None for anything else (a range, say)."""
    m = re.fullmatch(r"(?:==)?\s*(\d+\.\d+\.\d+)", spec.strip()) if spec else None
    return m.group(1) if m else None


def project_pins(data: dict) -> tuple[str | None, str | None]:
    requires = data.get("project", {}).get("requires-python")
    required = data.get("tool", {}).get("uv", {}).get("required-version")
    return (
        requires if isinstance(requires, str) else None,
        required if isinstance(required, str) else None,
    )


def check_pins(root: Path, found: Findings) -> str | None:
    """R4. Returns the root's `required-version` for the workflow check."""
    pyproject_text = read(root / "pyproject.toml")
    data = toml_of(root / "pyproject.toml", "pyproject.toml", found)
    requires, required = project_pins(data) if data is not None else (None, None)
    if data is not None and requires is None:
        found.add(
            "pyproject.toml",
            None,
            "R4/requires-python",
            "the root sets no `requires-python`",
        )
    if data is not None and required is None:
        found.add(
            "pyproject.toml",
            line_matching(pyproject_text, r"^\[tool\.uv\]"),
            "R4/uv-version",
            "the root sets no `required-version` under [tool.uv]",
        )

    if required is not None and exact_uv(required) is None:
        found.add(
            "pyproject.toml",
            line_matching(pyproject_text, "required-version"),
            "R4/uv-version",
            f"required-version {required!r} is not an exact pin (==x.y.z)",
        )

    lean = read(root / "lean-toolchain")
    if lean is None:
        found.add("lean-toolchain", None, "R4/lean-toolchain", "absent")
    elif not LEAN_RE.fullmatch(lean.strip()):
        found.add(
            "lean-toolchain",
            1,
            "R4/lean-toolchain",
            f"{lean.strip()!r} is not of the form leanprover/lean4:v<x.y.z>",
        )

    pyver = read(root / ".python-version")
    root_python = None
    if pyver is None:
        found.add(".python-version", None, "R4/python-version", "absent")
    else:
        first = next(
            (
                ln.strip()
                for ln in pyver.splitlines()
                if ln.strip() and not ln.strip().startswith("#")
            ),
            "",
        )
        if not re.fullmatch(r"\d+\.\d+(\.\d+)?", first):
            found.add(
                ".python-version",
                1,
                "R4/python-version",
                f"{first!r} is not a Python version x.y or x.y.z",
            )
        else:
            root_python = first
            ok = satisfies(version_tuple(first), requires) if requires else None
            if requires and ok is None:
                found.add(
                    "pyproject.toml",
                    line_matching(pyproject_text, "requires-python"),
                    "R4/requires-python",
                    f"cannot read the specifier {requires!r}",
                )
            elif ok is False:
                found.add(
                    ".python-version",
                    1,
                    "R4/python-version",
                    f"{first} contradicts requires-python {requires!r} in pyproject.toml",
                )

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in SKIP_DIRS and not (rel_dir == Path(".") and d == "spikes")
        )
        if rel_dir == Path("."):
            continue
        for name in sorted(filenames):
            rel = (rel_dir / name).as_posix()
            if name == "uv.lock":
                found.add(
                    rel,
                    None,
                    "R4/second-uv-lock",
                    "the workspace has one `uv.lock`, at the root",
                )
            elif name == "pyproject.toml":
                member = toml_of(root / rel, rel, found)
                if member is None:
                    continue
                m_requires, m_required = project_pins(member)
                if requires is not None and (
                    m_requires is None or squash(m_requires) != squash(requires)
                ):
                    found.add(
                        rel,
                        line_matching(read(root / rel), "requires-python"),
                        "R4/member-pin",
                        f"requires-python is {m_requires!r}, the root's is {requires!r}",
                    )
                if (
                    m_required is not None
                    and required is not None
                    and squash(m_required) != squash(required)
                ):
                    found.add(
                        rel,
                        line_matching(read(root / rel), "required-version"),
                        "R4/member-pin",
                        f"required-version is {m_required!r}, the root's is {required!r}",
                    )
            elif name == ".python-version" and root_python is not None:
                text = (read(root / rel) or "").strip()
                if text != root_python:
                    found.add(
                        rel,
                        1,
                        "R4/member-pin",
                        f"{text!r} differs from the root's .python-version {root_python!r}",
                    )
            elif name == "lean-toolchain" and lean is not None:
                text = (read(root / rel) or "").strip()
                if text != lean.strip():
                    found.add(
                        rel,
                        1,
                        "R4/member-pin",
                        f"{text!r} differs from the root's lean-toolchain {lean.strip()!r}",
                    )
    return required


# ------------------------------------------------------------------------------------- R5: the workflows


def walk(node):
    yield node
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            yield from walk(key)
            yield from walk(value)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            yield from walk(item)


def pairs(node):
    """The (key, value) node pairs of a mapping node, whose keys are plain strings."""
    if not isinstance(node, yaml.MappingNode):
        return []
    return [(k, v) for k, v in node.value if isinstance(k, yaml.ScalarNode)]


def get(node, key: str):
    for k, v in pairs(node):
        if k.value == key:
            return k, v
    return None, None


def scalars(node):
    return [n for n in walk(node) if isinstance(n, yaml.ScalarNode)]


def line_of(node, offset: int = 0) -> int:
    """The 1-based line of a scalar, or of the character at `offset` in a block scalar."""
    line = node.start_mark.line + 1
    if isinstance(node, yaml.ScalarNode) and node.style in ("|", ">"):
        line += 1 + node.value.count("\n", 0, offset)
    return line


def commands(script: str):
    """(line offset, words) of each simple command of a shell script, first word after wrappers and assignments."""
    physical = script.split("\n")
    i = 0
    while i < len(physical):
        start, text = i, physical[i]
        while text.endswith("\\") and i + 1 < len(physical):
            i += 1
            text = text[:-1] + " " + physical[i]
        i += 1
        if text.lstrip().startswith("#"):
            continue
        text = re.sub(r'"[^"]*"|\'[^\']*\'', '""', text)
        for segment in re.split(r"&&|\|\||[;|&(){}`]|\$\(", text):
            words = segment.split()
            while words and (
                words[0] in WRAPPERS
                or re.fullmatch(r"\w+=\S*", words[0])
                or (words[0].startswith("-") and len(words) > 1)
            ):
                words.pop(0)
            if words:
                yield start, words


def permissions_problem(node) -> str | None:
    if isinstance(node, yaml.ScalarNode):
        return (
            None
            if node.value == "read-all"
            else f"`permissions: {' '.join(node.value.split())}` is not read-only"
        )
    for key, value in pairs(node):
        if isinstance(value, yaml.ScalarNode) and value.value not in ("read", "none"):
            return f"`{key.value}: {' '.join(value.value.split())}` is not read-only"
    return None


def check_workflow(root: Path, rel: str, found: Findings, required: str | None) -> bool:
    """R5 on one workflow file; returns whether it has a uv setup step (for R4's version check)."""
    text = read(root / rel) or ""
    source = text.splitlines()
    try:
        top = yaml.compose(text)
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        found.add(
            rel,
            mark.line + 1 if mark else None,
            "R5/yaml",
            f"not readable as YAML: {getattr(err, 'problem', err)}",
        )
        return False
    if top is None:
        found.add(rel, None, "R5/yaml", "empty workflow")
        return False

    has_uv_setup = False
    for node in walk(top):
        if not isinstance(node, yaml.MappingNode):
            continue
        for key, value in pairs(node):
            if not isinstance(value, yaml.ScalarNode) and key.value not in (
                "runs-on",
                "matrix",
                "container",
                "services",
                "permissions",
                "secrets",
            ):
                continue
            line = line_of(key)
            if key.value == "uses" and isinstance(value, yaml.ScalarNode):
                has_uv_setup |= check_uses(rel, value, source, found, node, required)
            elif key.value == "run" and isinstance(value, yaml.ScalarNode):
                check_run(rel, value, found)
            elif (
                key.value == "shell"
                and isinstance(value, yaml.ScalarNode)
                and PYTHON_WORD_RE.match(value.value)
            ):
                found.add(
                    rel,
                    line,
                    "R5/python-via-uv",
                    f"`shell: {value.value}`: Python is reached only through uv",
                )
            elif key.value in ("runs-on", "matrix"):
                for s in scalars(value):
                    if LATEST_RE.search(s.value):
                        found.add(
                            rel,
                            line_of(s),
                            "R5/runner-latest",
                            f"{s.value!r}: runner labels are explicit versions, never -latest",
                        )
            elif key.value == "container":
                image = (
                    value
                    if isinstance(value, yaml.ScalarNode)
                    else get(value, "image")[1]
                )
                if image is not None and not DIGEST_RE.search(image.value):
                    found.add(
                        rel,
                        line_of(image),
                        "R5/image-digest",
                        f"container image {image.value!r} is not by digest",
                    )
            elif key.value == "services":
                for _, service in pairs(value):
                    image = get(service, "image")[1]
                    if image is not None and not DIGEST_RE.search(image.value):
                        found.add(
                            rel,
                            line_of(image),
                            "R5/image-digest",
                            f"service image {image.value!r} is not by digest",
                        )
            elif key.value == "secrets":
                found.add(rel, line, "R5/secrets", "a `secrets:` key passes secrets on")
    for s in scalars(top):
        for m in SECRETS_RE.finditer(s.value):
            found.add(
                rel,
                line_of(s, m.start()),
                "R5/secrets",
                "`secrets.` is referenced; the workflow reads no secret",
            )

    top_perm = get(top, "permissions")[1]
    if top_perm is not None:
        problem = permissions_problem(top_perm)
        if problem:
            found.add(rel, line_of(top_perm), "R5/permissions", problem)
    jobs = get(top, "jobs")[1]
    job_pairs = pairs(jobs)
    for key, job in job_pairs:
        perm = get(job, "permissions")[1]
        if perm is not None:
            problem = permissions_problem(perm)
            if problem:
                found.add(
                    rel, line_of(perm), "R5/permissions", f"job {key.value}: {problem}"
                )
        elif top_perm is None:
            found.add(
                rel,
                line_of(key),
                "R5/permissions",
                f"job {key.value} has no `permissions:` and the workflow sets none at the top: the token is not read-only",
            )
    if top_perm is None and not job_pairs:
        found.add(rel, None, "R5/permissions", "no `permissions:` block")
    return has_uv_setup


def check_uses(
    rel: str, value, source: list[str], found: Findings, step, required: str | None
) -> bool:
    ref = value.value
    line = line_of(value)
    if ref.startswith("./"):
        return False
    if ref.startswith("docker://"):
        if not DIGEST_RE.search(ref):
            found.add(rel, line, "R5/image-digest", f"{ref!r} is not by digest")
        return False
    m = USES_RE.fullmatch(ref)
    if not m or not SHA_RE.fullmatch(m.group(1)):
        found.add(
            rel, line, "R5/uses-sha", f"{ref!r} is not pinned by a full commit SHA"
        )
        return False
    name = ref.split("@")[0].lower()
    rest = (
        source[value.end_mark.line][value.end_mark.column :]
        if value.end_mark.line < len(source)
        else ""
    )
    if not VERSION_COMMENT_RE.match(rest):
        found.add(
            rel,
            line,
            "R5/uses-comment",
            f"{ref!r} has no version in a trailing comment",
        )
    if "setup-python" in name:
        found.add(
            rel,
            line,
            "R5/python-via-uv",
            f"{name} used: Python is reached only through uv",
        )
    if PUBLISH_ACTION_RE.search(name.split("/", 1)[1]):
        found.add(rel, line, "R5/publish", f"{name} publishes or pushes an image")
    if name == "astral-sh/setup-uv":
        version = get(get(step, "with")[1], "version")[1]
        if version is None:
            found.add(
                rel, line, "R4/uv-version", "the uv setup step sets no `version:`"
            )
        elif exact_uv(required) is not None and exact_uv(version.value) != exact_uv(
            required
        ):
            found.add(
                rel,
                line_of(version),
                "R4/uv-version",
                f"version {version.value!r} is not the root's required-version {required!r}",
            )
        return True
    return False


def check_run(rel: str, value, found: Findings) -> None:
    for start, words in commands(value.value):
        line = (
            line_of(value, 0)
            if value.style not in ("|", ">")
            else value.start_mark.line + 2 + start
        )
        first = words[0]
        second = words[1] if len(words) > 1 else ""
        if PYTHON_WORD_RE.fullmatch(first):
            found.add(
                rel,
                line,
                "R5/python-via-uv",
                f"bare `{first}`: Python is reached only through uv",
            )
        if (
            (first, second) in PUBLISH_COMMANDS
            or (first == "docker" and "--push" in words)
            or (first == "twine" and ("upload" in words[1:] or "register" in words[1:]))
        ):
            found.add(
                rel, line, "R5/publish", f"`{' '.join(words[:3])}` publishes or pushes"
            )


# ---------------------------------------------------------------------------------------- R6 and the driver


def check_pins_page(root: Path, found: Findings) -> None:
    text = read(root / PINS_MD)
    if text is None:
        found.add(PINS_MD, None, "R6/pins-md", "absent: every pin must be listed there")
        return
    for pin in KNOWN_PIN_FILES + [p for p in IMAGE_PIN_FILES if (root / p).exists()]:
        if pin not in text:
            found.add(
                PINS_MD, None, "R6/pins-md", f"{pin} is a pin file and is not listed"
            )


# ------------------------------------------------------------------------------ R7: the product image definition

IMAGE_DOCKERFILE = "build/image/Dockerfile"
IMAGE_INSTALLERS = "build/image/installers.txt"
IMAGE_MANIFEST = "build/image/project/lake-manifest.json"
IMAGE_PIN_FILES = [IMAGE_DOCKERFILE, IMAGE_INSTALLERS, IMAGE_MANIFEST]
HEX64_RE = re.compile(r"[0-9a-f]{64}")
# Python (with its package tools and uv) and bubblewrap are in no stage of the image; git is in no stage the last stage
# descends from. This is a text HINT, not the guarantee: it names the common spellings (python3*, python3-minimal,
# python3-pip, git, git-core) and nothing cleverer. The guarantee is `build/image/check.sh` on the built image.
FORBIDDEN_RE = re.compile(
    r"(?<![\w-])(python3-minimal|python3-pip|python[\d.]*|pip[\d.]*|pipx|pypy[\d.]*|uv|uvx|bwrap|bubblewrap)(?![\w-])"
)
GIT_RE = re.compile(r"(?<![\w-])git(?:-core)?(?![\w-])")


def dockerfile_instructions(text: str) -> list[tuple[int, str, str]]:
    """(line, KEYWORD, arguments) of each instruction, continuations joined and comments dropped."""
    out = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        start, cur = i, lines[i]
        i += 1
        if cur.strip().startswith("#") or not cur.strip():
            continue
        while cur.rstrip().endswith("\\") and i < len(lines):
            cur = cur.rstrip()[:-1] + " " + lines[i].strip()
            i += 1
        keyword, _, args = cur.strip().partition(" ")
        out.append((start + 1, keyword.upper(), args.strip()))
    return out


def check_manifest(root: Path, found: Findings) -> None:
    """R7, when the cache project's manifest exists: its `mathlib` package is pinned by a full commit that
    `build/pins.md` records, and was asked for by the tag of `lean-toolchain`."""
    text = read(root / IMAGE_MANIFEST)
    if text is None:
        return

    def finding(message: str) -> None:
        found.add(IMAGE_MANIFEST, None, "R7/manifest-rev", message)

    try:
        data = json.loads(text)
        packages = data["packages"]
    except (ValueError, KeyError, TypeError):
        finding("not a Lake manifest: no readable `packages` list")
        return
    mathlib = next(
        (p for p in packages if isinstance(p, dict) and p.get("name") == "mathlib"),
        None,
    )
    if mathlib is None:
        finding("no `mathlib` package")
        return
    rev = mathlib.get("rev")
    if not isinstance(rev, str) or not SHA_RE.fullmatch(rev):
        finding(f"the mathlib rev {rev!r} is not a full commit")
    elif rev not in (read(root / PINS_MD) or ""):
        finding(f"the mathlib rev {rev} is not recorded in {PINS_MD}")
    lean = (read(root / "lean-toolchain") or "").strip()
    if LEAN_RE.fullmatch(lean):
        tag = "v" + lean.rsplit(":v", 1)[1]
        if mathlib.get("inputRev") != tag:
            finding(
                f"the mathlib inputRev is {mathlib.get('inputRev')!r}, lean-toolchain's tag is {tag!r}"
            )


def check_image(root: Path, found: Findings) -> None:
    """R7, only when the product image definition exists: base by digest, a non-root last user, and no Python, uv,
    bubblewrap (anywhere) or git (in the shipped stage); every installer pinned by a sha256."""
    text = read(root / IMAGE_DOCKERFILE)
    if text is not None:
        stages: list[list[tuple[int, str, str]]] = []
        parents: list[str] = []  # the FROM reference of each stage
        names: dict[str, int] = {}  # stage name -> index
        for line, keyword, args in dockerfile_instructions(text):
            if keyword == "FROM":
                words = args.split()
                ref = words[0]
                if ref != "scratch" and ref not in names and not DIGEST_RE.search(ref):
                    found.add(
                        IMAGE_DOCKERFILE,
                        line,
                        "R7/image-digest",
                        f"base {ref!r} is not by digest",
                    )
                if len(words) >= 3 and words[1].upper() == "AS":
                    names[words[2]] = len(stages)
                stages.append([])
                parents.append(ref)
            if stages:
                stages[-1].append((line, keyword, args))
            if keyword != "FROM" and FORBIDDEN_RE.search(args):
                found.add(
                    IMAGE_DOCKERFILE,
                    line,
                    "R7/forbidden",
                    "the image carries no Python, uv or bubblewrap",
                )
        if not stages:
            found.add(IMAGE_DOCKERFILE, None, "R7/image-digest", "no FROM instruction")
        else:
            # the last stage's FROM chain, base first: what the shipped image inherits
            chain = [len(stages) - 1]
            while parents[chain[0]] in names and names[parents[chain[0]]] < chain[0]:
                chain.insert(0, names[parents[chain[0]]])
            last = [item for index in chain for item in stages[index]]
            users = [(ln, a) for ln, k, a in last if k == "USER"]
            if not users:
                found.add(
                    IMAGE_DOCKERFILE,
                    None,
                    "R7/user",
                    "the last stage sets no USER: the image would run as root",
                )
            elif users[-1][1].split(":")[0] in ("root", "0"):
                found.add(
                    IMAGE_DOCKERFILE,
                    users[-1][0],
                    "R7/user",
                    "the last stage ends as root",
                )
            for ln, k, a in last:
                if k != "FROM" and GIT_RE.search(a):
                    found.add(
                        IMAGE_DOCKERFILE,
                        ln,
                        "R7/forbidden",
                        "the shipped stage and the stages it builds from carry no git",
                    )
    check_manifest(root, found)
    pins = read(root / IMAGE_INSTALLERS)
    if pins is not None:
        for number, raw in enumerate(pins.splitlines(), 1):
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            fields = raw.split()
            if (
                len(fields) != 5
                or not HEX64_RE.fullmatch(fields[3])
                or not fields[4].startswith("https://")
            ):
                found.add(
                    IMAGE_INSTALLERS,
                    number,
                    "R7/installer-hash",
                    "a line is `name version arch sha256 https-url`, with a 64-hex sha256",
                )


def run_checks(root: Path) -> list[str]:
    found = Findings()
    required = check_pins(root, found)
    check_image(root, found)
    workflows = sorted(
        p for p in (root / WORKFLOWS).glob("*") if p.suffix in (".yml", ".yaml")
    )
    if not workflows:
        found.add(
            f"{WORKFLOWS}/ci.yml",
            None,
            "R4/uv-version",
            "absent: CI must set the uv version",
        )
    uv_set = False
    for path in workflows:
        uv_set |= check_workflow(
            root, path.relative_to(root).as_posix(), found, required
        )
    if (
        workflows
        and not uv_set
        and not any(
            f[0].startswith(WORKFLOWS) and f[2] == "R5/yaml" for f in found.items
        )
    ):
        found.add(
            workflows[0].relative_to(root).as_posix(),
            None,
            "R4/uv-version",
            "no `astral-sh/setup-uv` step sets the uv version",
        )
    check_pins_page(root, found)
    return found.lines()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pin_check.py", description="Check the phase-0 pins (S0/WP15-R4, R5, R6)."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="repository root (default: the current directory)",
    )
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"pin_check.py: {args.root}: not a directory", file=sys.stderr)
        return 2
    lines = run_checks(root)
    for line in lines:
        print(line)
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
