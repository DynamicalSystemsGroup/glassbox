# THROWAWAY SPIKE (S0/WP7-U7): the checks behind `run.sh hygiene` (R6) and `run.sh findings-cite` (R7, R8's sentences).
# Every function takes text or paths and returns findings (name, text, where); a finding never repeats what it matched, so a report
# cannot leak a name or a path. The vendor names and the personal name are built from fragments, never written whole, so that this
# file passes its own scan (the same device as spikes/demo-sign-loss/failures/hygiene.py). Standard library only.
# CLI: hygiene_check.py hygiene | findings-cite   (from the repository root or any directory; it finds the repository itself)
import fnmatch
import os
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
SPIKE = "spikes/walking-skeleton/"
LOG = SPIKE + "LOG.md"
FINDINGS = "docs/design/skeleton-findings.md"
ZONE_PREFIXES = (SPIKE,)
ZONE_FILES = (
    FINDINGS,
    "docs/design/skeleton-checks/rows/walking-skeleton.rows.yaml",
    "docs/design/skeleton-checks/landed.yaml",
    "docs/design/skeleton-checks/skeleton-checks.schema.yaml",
    "docs/design/skeleton-checks/check_rows.py",
)
ZONE_GLOBS = ("ops/briefs/S0-WP7-*.md",)
NOTICE_LINES = 8
SOURCE_SUFFIXES = (".rs", ".py", ".sh", ".lean")
SOURCE_NAMES = ("Dockerfile",)
# Vendor names, in fragments (never whole in the tree): a word-bounded, case-insensitive search.
VENDOR_FRAGMENTS = (
    ("anthro", "pic"),
    ("open", "ai"),
    ("cla", "ude"),
    ("chat", "g", "pt"),
    ("co", "dex"),
    ("gem", "ini"),
    ("gp", "t"),
    ("son", "net"),
    ("hai", "ku"),
    ("copi", "lot"),
    ("mis", "tral"),
    ("deep", "seek"),
)
VENDOR = re.compile(
    r"\b(?:" + "|".join("".join(p) for p in VENDOR_FRAGMENTS) + r")\b", re.IGNORECASE
)
PERSONAL = re.compile("zarg" + "ham", re.IGNORECASE)
HOME = re.compile(
    r"/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+/|[A-Za-z]:[\\/]Users[\\/]",
    re.IGNORECASE,
)
SPIKE_REF = re.compile(r"spikes/walking-skeleton[^\s`'\")\],;]*")
STRICT_ROOTS = ("src/", "tests/", "build/", ".github/", "org/tools/")
STRICT_FILES = ("pyproject.toml", "Cargo.toml", "uv.lock", "Cargo.lock")
PY_TOOLS = ("python", "python3", "pip", "pip3", "pytest", "ruff", "mypy", "pyright")
# Planted fixtures of U6's scans: inputs that must not carry the notice (a file with it would be a different fixture). Exact paths only.
NOTICE_EXEMPT = (
    SPIKE + "lean-real/test/fixtures/breach-planted.lean",
    SPIKE + "lean-real/test/fixtures/scan-planted/planted.rs",
)
PY_PREFIX = "UV_PYTHON_PREFERENCE=only-managed uv run"
SPAN = re.compile(r"`([^`\n]+)`")
LD1_SENTENCES = (
    "holds only for the pinned v4.37.0",
    "is not a proof",
    "the separate process is the default",
)


def notice_findings(root, relpaths):
    """Every source file among relpaths (under root) begins with the throwaway notice (within the first lines, any case)."""
    found = []
    root = pathlib.Path(root)
    for rel in relpaths:
        p = pathlib.PurePosixPath(rel)
        if rel in NOTICE_EXEMPT:
            continue
        if not (p.suffix in SOURCE_SUFFIXES or p.name in SOURCE_NAMES):
            continue
        try:
            head = (
                (root / rel)
                .read_text(encoding="utf-8", errors="replace")
                .splitlines()[:NOTICE_LINES]
            )
        except OSError:
            found.append(("no-notice", "a listed source file cannot be read", rel))
            continue
        if not any("throwaway" in line.lower() for line in head):
            found.append(
                (
                    "no-notice",
                    f"no throwaway notice in the first {NOTICE_LINES} lines",
                    rel,
                )
            )
    return found


def text_findings(relpath, text):
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        where = f"{relpath}:{number}"
        if HOME.search(line):
            found.append(("home-path", "an absolute home path", where))
        if VENDOR.search(line):
            found.append(("vendor-name", "a vendor name", where))
        if PERSONAL.search(line):
            found.append(("personal-name", "a personal name", where))
    return found


def zone_findings(paths):
    found = []
    for rel in paths:
        inside = (
            rel.startswith(ZONE_PREFIXES)
            or rel in ZONE_FILES
            or any(fnmatch.fnmatchcase(rel, g) for g in ZONE_GLOBS)
        )
        if not inside:
            found.append(("outside-zone", "a changed file outside the blast zone", rel))
    return found


def reference_findings(relpath, text):
    """A file outside the spike: docs/design/skeleton-* may cite only the log; product code, tests, build files, CI and the
    records tool may cite nothing under the spike."""
    found = []
    skeleton_doc = relpath.startswith("docs/design/skeleton-")
    strict = relpath.startswith(STRICT_ROOTS) or relpath in STRICT_FILES
    if not (skeleton_doc or strict):
        return found
    for number, line in enumerate(text.splitlines(), 1):
        for m in SPIKE_REF.finditer(line):
            cited = m.group(0).rstrip(".:")
            if skeleton_doc and cited == LOG:
                continue
            found.append(
                (
                    "outside-reference",
                    "a path under the spike that is not the log"
                    if skeleton_doc
                    else "product code names the spike",
                    f"{relpath}:{number}",
                )
            )
    return found


def python_command_findings(relpath, text):
    """Every command that starts python, pip, pytest or uv (in a code span or a fenced block) begins with the managed-python prefix."""
    found = []
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        candidates = (
            [line.strip().removeprefix("$ ").strip()]
            if fenced
            else [m.group(1).strip() for m in SPAN.finditer(line)]
        )
        for cmd in candidates:
            words = cmd.split()
            rest = [w for w in words if not re.fullmatch(r"[A-Z_][A-Z0-9_]*=\S*", w)]
            runs_python = len(rest) >= 2 and (
                rest[0] in PY_TOOLS or (rest[0] == "uv" and rest[1] == "run")
            )
            if runs_python and not cmd.startswith(PY_PREFIX):
                found.append(
                    (
                        "python-command",
                        "a Python command that does not begin with the managed-python prefix",
                        f"{relpath}:{number}",
                    )
                )
    return found


def findings_cite_findings(text, log_ids):
    """Every numbered finding (### F01 ...) cites existing log entries (a `- cites:` line); the finding tagged LD1-library carries R8's sentences."""
    found = []
    sections = []
    current = None
    for line in text.splitlines():
        head = re.match(r"^###\s+(F[0-9]{2})\b", line)
        if head:
            current = {"id": head.group(1), "lines": []}
            sections.append(current)
        elif re.match(r"^#{1,3}\s", line):
            current = None
        elif current is not None:
            current["lines"].append(line)
    if not sections:
        return [
            (
                "no-findings",
                "the document has no numbered finding (### F01 ...)",
                "findings",
            )
        ]
    tagged = []
    for sec in sections:
        body = "\n".join(sec["lines"])
        cites = []
        for line in sec["lines"]:
            m = re.match(r"^-\s+cites\s*:\s*(.*)$", line)
            if m:
                cites += re.findall(r"E[0-9]{2}", m.group(1))
        if not cites:
            found.append(
                ("finding-no-cite", "the finding cites no log entry", sec["id"])
            )
        for cid in cites:
            if cid not in log_ids:
                found.append(
                    (
                        "finding-cite-missing",
                        f"the finding cites {cid}, which is not an entry of the log",
                        sec["id"],
                    )
                )
        if re.search(r"^-\s+calls\s*:.*\bLD1-library\b", body, re.MULTILINE):
            tagged.append(re.sub(r"\s+", " ", body.replace("`", "")).lower())
    if not tagged:
        found.append(
            (
                "ld1-sentences",
                "no finding is tagged LD1-library, the finding that must carry R8's sentences",
                "findings",
            )
        )
    for body in tagged:
        for sentence in LD1_SENTENCES:
            if sentence.lower() not in body:
                found.append(
                    (
                        "ld1-sentences",
                        f"the LD1-library finding lacks the sentence: {sentence}",
                        "findings",
                    )
                )
    return found


# ---- the run over the repository -------------------------------------------------------------------------------------------------


def git(*args):
    out = subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, text=True, check=False
    )
    return out.returncode, out.stdout


def lines_of(text):
    return [line for line in text.splitlines() if line]


def changed_paths():
    base = os.environ.get("HYGIENE_BASE")
    if not base:
        rc, out = git("merge-base", "origin/dev", "HEAD")
        base = out.strip() if rc == 0 else ""
    paths = set()
    if base:
        paths |= set(lines_of(git("diff", "--name-only", f"{base}...HEAD")[1]))
    paths |= set(lines_of(git("diff", "--name-only", "HEAD")[1]))
    paths |= set(lines_of(git("ls-files", "-o", "--exclude-standard")[1]))
    return sorted(paths), bool(base)


def tree_files(*roots):
    _rc, out = git("ls-files", "-co", "--exclude-standard", "--", *roots)
    return sorted(p for p in set(lines_of(out)) if os.path.lexists(REPO / p))


def read_text(rel):
    p = REPO / rel
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 4_000_000:
        return None
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def run_hygiene():
    bad = []

    def step(label, found):
        bad.extend(found)
        print(
            ("ok: " if not found else "ERR: ")
            + label
            + ("" if not found else f" ({len(found)} finding(s))")
        )

    paths, have_base = changed_paths()
    if not have_base:
        bad.append(
            (
                "no-base",
                "cannot find the merge base with origin/dev (set HYGIENE_BASE)",
                "git",
            )
        )
    step(
        f"the diff against the merge base and the working tree ({len(paths)} path(s)) lies inside the blast zone",
        zone_findings(paths),
    )
    spike = tree_files(SPIKE)
    step(
        f"every source file of the spike ({len(spike)} file(s) listed) begins with the throwaway notice",
        notice_findings(REPO, spike),
    )
    docs = tree_files("docs/design/skeleton-checks", FINDINGS)
    text_found = []
    for rel in spike + docs:
        text = read_text(rel)
        if text is not None:
            text_found += text_findings(rel, text)
    step(
        f"no vendor name, absolute home path or personal name in {len(spike) + len(docs)} file(s) of the spike and the design documents",
        text_found,
    )
    ref_found = []
    outside = tree_files(
        "src", "tests", "build", ".github", "org/tools", "docs/design", *STRICT_FILES
    )
    for rel in outside:
        if rel.startswith(SPIKE):
            continue
        text = read_text(rel)
        if text is not None:
            ref_found += reference_findings(rel, text)
    step(
        f"nothing under the spike is referenced from outside it, and docs/design/skeleton-* cite only the log ({len(outside)} file(s) read)",
        ref_found,
    )
    py_found = []
    logs = [LOG, FINDINGS] + [p for p in spike if p.endswith("/log.md")]
    for rel in logs:
        text = read_text(rel)
        if text is not None:
            py_found += python_command_findings(rel, text)
    step(
        f"every Python command in the log ({len(logs)} file(s) read) begins with the managed-python prefix",
        py_found,
    )
    env = dict(os.environ, UV_PYTHON_PREFERENCE="only-managed")
    rec = subprocess.run(
        ["uv", "run", "--offline", "org/tools/records.py", "check"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    step(
        "`records.py check` exits 0",
        []
        if rec.returncode == 0
        else [
            (
                "records-check",
                f"records.py check exited {rec.returncode}",
                "org/tools/records.py",
            )
        ],
    )
    for name, text, where in bad:
        print(f"ERR {name}: {text} [{where}]")
    print("hygiene: " + ("FAIL" if bad else "ok"))
    return 1 if bad else 0


def run_findings_cite():
    log_text = read_text(LOG)
    doc_text = read_text(FINDINGS)
    if log_text is None or doc_text is None:
        print(f"ERR missing-input: {LOG} or {FINDINGS} cannot be read")
        return 1
    ids = set(re.findall(r"^#{2,4}\s+(E[0-9]{2})\b", log_text, re.MULTILINE))
    found = findings_cite_findings(doc_text, ids)
    for name, text, where in found:
        print(f"ERR {name}: {text} [{where}]")
    count = len(re.findall(r"^###\s+F[0-9]{2}\b", doc_text, re.MULTILINE))
    print(
        f"findings-cite: {count} finding(s), {len(ids)} log entr{'y' if len(ids) == 1 else 'ies'}: "
        + ("FAIL" if found else "ok")
    )
    return 1 if found else 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "hygiene":
        sys.exit(run_hygiene())
    if mode == "findings-cite":
        sys.exit(run_findings_cite())
    print("usage: hygiene_check.py hygiene | findings-cite")
    sys.exit(2)
