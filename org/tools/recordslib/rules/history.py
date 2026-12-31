"""Git history, and what to do when it is not there (S0/WP2a R18; used by evalcards.py and rulechange.py).

History is read with `git` only. A shallow clone (CI's default checkout), a directory that is not a repository of its
own, a base commit that is not in the history: each is detected, never guessed, and the rules that need history report
`history-unavailable` instead of passing or crashing. Without `--strict-history` that is a warning (standard error,
and a note for `check -v`); with it, a finding.
"""

import os
import subprocess
import sys
from pathlib import Path

from recordslib.findings import Finding

RULES = {
    "history-unavailable": "a rule that needs git history (runs before cards, rule changes) found none: a shallow clone, "
    "no repository, or a base commit that is not in it; a warning, a finding under --strict-history",
}


def git(root, *args):
    """Run git in `root` with the GIT_* variables removed; return the completed process, None when git is not found."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
    except (FileNotFoundError, NotADirectoryError, PermissionError):
        return None


def unavailable_reason(root, base) -> str | None:
    """Why history cannot be used from `root` (and from `base`, when given), or None when it can."""
    root = Path(root)
    top = git(root, "rev-parse", "--show-toplevel")
    if top is None:
        return "git cannot be run"
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != root.resolve():
        return f"{root} is not a git repository of its own"
    shallow = git(root, "rev-parse", "--is-shallow-repository")
    if shallow is None or shallow.returncode != 0:
        return "git cannot say whether the repository is shallow"
    if shallow.stdout.strip() == "true":
        return "the repository is a shallow clone (clone or fetch with full depth)"
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    if head is None or head.returncode != 0:
        return "the repository has no commits"
    if base:
        b = git(root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
        if b is None or b.returncode != 0:
            return f"the commit {base} is not in the repository's history"
    return None


def unavailable(ctx, what, reason, path):
    """The `history-unavailable` result for a rule: a finding under --strict-history, otherwise a warning and a note."""
    message = f"{what} not run: {reason}"
    if ctx.strict_history:
        yield Finding("history-unavailable", path, None, message)
        return
    print(f"warning: history-unavailable {path}: {message}", file=sys.stderr)
    ctx.note(f"history-unavailable: {message}")


def run(ctx):
    """Says in `check -v` whether history is there; the rules that need it report its absence themselves."""
    reason = unavailable_reason(ctx.root, None)
    ctx.note("git history: " + ("available" if reason is None else reason))
    return
    yield
