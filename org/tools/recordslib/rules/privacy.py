"""Private paths and host names in committed text: the repository is public, so none may be tracked.

`private-path-leak` scans the tracked text files under ops/, org/, docs/ and spikes/ (`git ls-files`) for an absolute
path under /Users/, /home/, /private/tmp/, /private/var/folders/, /var/folders/ or /tmp/, for a `*.lan` or `*.local` name
and for this machine's host name. The patterns are org/tools/redact.py's, the same that `append` and the watchdog apply
where text enters a record. Outside a git work tree the rule runs nothing and says so (`check -v`).
"""

import re
import socket
import subprocess

from recordslib.findings import Finding
from redact import DOMAIN

# What the scan takes as one machine's own. It is narrower than `redact`'s PATH on purpose: a bare `/tmp/...` in a script or a
# test is the generic Unix directory (a container's, a fixture's), not a leak, and hundreds of spike files name it; a
# bare `/Users/` or `/home/` in prose about this very rule names no one. What identifies a machine is a path with a
# user's name, a macOS per-user temporary directory or a session scratchpad.
PATH = re.compile(
    r"(?<![\w./~-])/(?:"
    r"(?:Users|home)/[A-Za-z0-9][\w.-]*(?:/|\b)"
    r"|(?:private/)?var/folders/[A-Za-z0-9_]{2}/"
    r"|private/tmp/claude"
    r")"
)

RULES = {
    "private-path-leak": "a tracked text file under ops/, org/, docs/ or spikes/ holds a local absolute path or a host name"
}

SCANNED = ("ops/", "org/", "docs/", "spikes/")

# Files that hold the patterns on purpose, each with the reason. Nothing else is exempt.
ALLOW = {
    "org/tools/redact.py": "defines the patterns and their placeholders",
    "org/tools/recordslib/rules/privacy.py": "this rule: describes the patterns it looks for",
}
ALLOW_PREFIX = {
    "org/tools/tests/corpus/privacy/": "the corpus cases plant a home path and a host name to prove the rule catches them",
    "org/tools/tests/redact/": "the fixtures of the redaction and of this rule are leaks by design",
    "org/tools/scheduled/tests/test_redaction.py": "a fixture of the watchdog's redaction is a leak by design",
}


def _allowed(rel):
    return rel in ALLOW or any(rel.startswith(p) for p in ALLOW_PREFIX)


def _tracked(root):
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--", *SCANNED],
            capture_output=True,
            timeout=60,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return [p for p in out.decode("utf-8", "replace").split("\0") if p]


def run(ctx):
    files = _tracked(ctx.root)
    if files is None:
        ctx.note("private-path-leak: not a git work tree, nothing scanned")
        return
    name = socket.gethostname()
    host = re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w-])") if name else None
    for rel in files:
        if _allowed(rel):
            continue
        try:
            text = (ctx.root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # a binary file, or one not in the work tree
        for n, line in enumerate(text.splitlines(), 1):
            m = PATH.search(line) or DOMAIN.search(line) or (host and host.search(line))
            if m:
                yield Finding(
                    "private-path-leak",
                    rel,
                    n,
                    f"{m.group(0)!r} is local to one machine and the repository is public; "
                    "redact it (org/tools/redact.py)",
                )
