"""File names in the prose documents resolve, or are named as planned, or are allow-listed (S0/WP2a R13).

A backticked token that starts with a top-level directory of the repository and has no wildcard or placeholder must
exist, unless the data names it as planned (a catalogue record path, a deliverable in a scope or plan, a shared-file
path) or org/tools/prose-allow.yaml lists it with a reason and a phase. An allow-listed path that now exists is stale.
Fenced code blocks, ops/consultations/ (verbatim records) and spikes/ are not read.
"""

import re

from recordslib.findings import Finding
from recordslib.loader import pattern_regex
from recordslib.yamlio import YamlError, load_yaml, split_frontmatter

RULES = {
    "prose-missing-path": "a file name in a prose document that does not exist and is neither planned by the data nor allow-listed",
    "prose-allow-stale": "an allow-listed path in org/tools/prose-allow.yaml that now exists",
    "prose-allow-invalid": "org/tools/prose-allow.yaml missing, unreadable, or an entry without a path, a reason and a phase",
}

ALLOW = "org/tools/prose-allow.yaml"
TOP = (
    "org",
    "ops",
    "docs",
    ".claude",
    ".github",
    "src",
    "tests",
    "evaluation",
    "build",
    "spikes",
)
FIXED_DOCS = ("README.md", "AGENTS.md", "CLAUDE.md", "ops/README.md")
SKIPPED = ("ops/consultations/", "spikes/")
_SPAN = re.compile(r"(`+)(.+?)\1")
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_PLACEHOLDER = re.compile(r"[*?<>{}\[\]$|\\…]|\.\.\.|\bWPn\b|/S[nN]/|\bn\b")


def _documents(ctx):
    rels = {d for d in FIXED_DOCS if (ctx.root / d).is_file()}
    for base in ("org", "docs"):
        d = ctx.root / base
        if d.is_dir():
            rels.update(p.relative_to(ctx.root).as_posix() for p in d.glob("*.md"))
    rels.update(r.path for r in ctx.records if r.kind == "md")
    return sorted(
        r for r in rels if not r.startswith(SKIPPED) and (ctx.root / r).is_file()
    )


def _tokens(text):
    """Yield (line number, token) for each path-like word in a backticked span outside fences."""
    fence = None
    for n, line in enumerate(text.splitlines(), 1):
        m = _FENCE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)[0]
            elif m.group(1)[0] == fence:
                fence = None
            continue
        if fence is not None:
            continue
        for span in _SPAN.finditer(line):
            for word in span.group(2).split():
                word = word.strip("`'\"(),;.!")
                word = re.sub(r"[:#]\S*$", "", word)
                if (
                    word.split("/")[0] in TOP
                    and "/" in word
                    and not _PLACEHOLDER.search(word)
                ):
                    yield n, word


def _glob(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out)


def _deliverables(node):
    """Every `path` of a `deliverables` list found anywhere in parsed YAML."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "deliverables" and isinstance(v, list):
                for d in v:
                    if isinstance(d, dict) and isinstance(d.get("path"), str):
                        yield d["path"]
            yield from _deliverables(v)
    elif isinstance(node, list):
        for v in node:
            yield from _deliverables(v)


class _Planned:
    def __init__(self, ctx):
        self.literal: set[str] = set()
        self.regex: list[re.Pattern] = []
        for rec in ctx.catalogue.get("records", []):
            p = rec["path"]
            if "<" in p or "WPn" in p:
                self.regex.append(pattern_regex(p))
            else:
                self.literal.add(p)
        shared = ctx.catalogue.get("shared_files")
        for p in (shared or {}).get("paths", []) if isinstance(shared, dict) else []:
            if isinstance(p, str):
                self.regex.append(_glob(p))
        for f in sorted((ctx.root / "ops" / "work-packages").glob("*/*")):
            if f.name in ("scope.md", "plan.yaml") or f.name.endswith(
                "-scope-of-work.md"
            ):
                try:
                    text = f.read_text(encoding="utf-8")
                    body = split_frontmatter(text) if f.suffix == ".md" else text
                    self.literal.update(_deliverables(load_yaml(body or "")))
                except (OSError, UnicodeDecodeError, YamlError):
                    continue

    def names(self, token):
        base = token.rstrip("/")
        for p in self.literal:
            if (
                p == token
                or p.rstrip("/") == base
                or (p.endswith("/") and token.startswith(p))
                or p.startswith(base + "/")
            ):
                return True
        return any(rx.fullmatch(token) or rx.fullmatch(base) for rx in self.regex)


def _read_allow(ctx):
    """Return (entries as (index, path, line), findings)."""
    try:
        text = (ctx.root / ALLOW).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, [
            Finding(
                "prose-allow-invalid",
                ALLOW,
                None,
                "cannot read the allow-list: the file is missing",
            )
        ]
    except (OSError, UnicodeDecodeError) as e:
        return None, [
            Finding(
                "prose-allow-invalid", ALLOW, None, f"cannot read the allow-list: {e}"
            )
        ]
    try:
        data = load_yaml(text)
    except YamlError as e:
        return None, [
            Finding(
                "prose-allow-invalid",
                ALLOW,
                None,
                f"cannot read the allow-list: not YAML ({type(e).__name__})",
            )
        ]
    rows = data.get("allow") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return None, [
            Finding(
                "prose-allow-invalid", ALLOW, None, "the allow-list has no `allow` list"
            )
        ]
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("allow:")), 0)
    item_lines = [
        i + 1 for i in range(start + 1, len(lines)) if re.match(r"\s*-\s", lines[i])
    ]
    entries, found = [], []
    for i, row in enumerate(rows):
        line = item_lines[i] if len(item_lines) == len(rows) else None
        if not (
            isinstance(row, dict)
            and all(
                isinstance(row.get(k), str) and row[k].strip()
                for k in ("path", "reason", "phase")
            )
        ):
            found.append(
                Finding(
                    "prose-allow-invalid",
                    ALLOW,
                    line,
                    "an entry needs a `path`, a `reason` and a `phase`",
                )
            )
            continue
        entries.append((row["path"], line))
    return entries, found


def run(ctx):
    docs = _documents(ctx)
    named = []  # (document, line, token)
    for doc in docs:
        text = (ctx.root / doc).read_text(encoding="utf-8", errors="replace")
        named.extend((doc, n, t) for n, t in _tokens(text))
    if not named:
        ctx.note("prose rules not run: no prose document names a repository path")
        return
    entries, findings = _read_allow(ctx)
    yield from findings
    entries = entries or []
    for path, line in entries:
        if (ctx.root / path.rstrip("/")).exists():
            yield Finding(
                "prose-allow-stale",
                ALLOW,
                line,
                f"`{path}` is allow-listed but now exists; remove the entry",
            )
    allowed = [p for p, _ in entries]
    planned = _Planned(ctx)
    for doc, n, token in named:
        if (ctx.root / token.rstrip("/")).exists() or planned.names(token):
            continue
        if any(
            token == a or (a.endswith("/") and token.startswith(a)) for a in allowed
        ):
            continue
        yield Finding(
            "prose-missing-path",
            doc,
            n,
            f"`{token}` does not exist and is not planned or allow-listed",
        )
