"""Machine-local facts never become committed text: the redaction, `append`'s use of it, and the `private-path-leak` rule."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[2]
for p in (TOOLS, TOOLS / "tests" / "append"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from ahelpers import CHANNEL, make_tree, run


@pytest.fixture(autouse=True)
def host(monkeypatch):
    import socket

    monkeypatch.setattr(socket, "gethostname", lambda: "Buildbox.lan")


def test_a_path_in_the_checkout_becomes_repository_relative(tmp_path):
    from redact import redact

    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    out = redact(f"the merge lock {root}/.git/glassbox-merge.lock is held", root)
    assert out == "the merge lock .git/glassbox-merge.lock is held"


def test_a_path_in_another_worktree_becomes_worktree_relative(tmp_path):
    from redact import redact

    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "-q", "--allow-empty", "-m", "x"],
        check=True,
        env={
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.invalid",
            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
        },
    )
    wt = tmp_path / "wt" / "S0-pm"
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-q", "-b", "b", str(wt)],
        check=True,
    )
    assert redact(f"in {wt}/org/x.py now", root) == "in <worktree>/org/x.py now"
    assert redact(f"in {wt} now", root) == "in <worktree> now"


@pytest.mark.parametrize(
    "path",
    [
        "/Users/someone/Documents/x",
        "/home/someone/.cache/y",
        "/private/tmp/claude-1/z",
        "/private/var/folders/ab/cd/T/q",
        "/var/folders/ab/cd/T/q",
        "/tmp/scratch/file.txt",
    ],
)
def test_any_other_local_absolute_path_is_replaced(tmp_path, path):
    from redact import redact

    out = redact(f"failed at {path}, then went on.", tmp_path)
    assert out == "failed at <local-path>, then went on."


def test_the_host_name_and_lan_or_local_tokens_are_replaced(tmp_path):
    from redact import redact

    out = redact("host Buildbox.lan and other-box.local", tmp_path)
    assert out == "host <host> and <host>"


def test_a_host_name_without_a_domain_is_replaced_as_a_word(tmp_path, monkeypatch):
    import socket

    from redact import redact

    monkeypatch.setattr(socket, "gethostname", lambda: "zbox")
    assert redact("on zbox, not zboxes or azbox", tmp_path) == (
        "on <host>, not zboxes or azbox"
    )


def test_redaction_is_idempotent_and_leaves_plain_text(tmp_path):
    from redact import redact

    once = redact("lock at /Users/a/b on Buildbox.lan", tmp_path)
    assert redact(once, tmp_path) == once
    assert redact("docs/users.md and org/tools/x.py", tmp_path) == (
        "docs/users.md and org/tools/x.py"
    )


def test_redact_walks_nested_json_strings(tmp_path):
    from redact import redact_json

    out = redact_json(
        {"a": ["/Users/u/x", 3, {"b": "Buildbox.lan"}], "n": None}, tmp_path
    )
    assert out == {"a": ["<local-path>", 3, {"b": "<host>"}], "n": None}


def test_append_redacts_the_string_fields_it_writes(tmp_path):
    tree = make_tree(tmp_path)
    line = {
        "from": "S3",
        "to": "all",
        "topic": "standup",
        "text": "held by /Users/z/Documents/GitHub/glassbox-wt/S0-pm on Buildbox.lan",
    }
    code, _, err = run(tree, CHANNEL, line, "S3")
    assert code == 0, err
    written = json.loads((tree / CHANNEL).read_text().splitlines()[-1])
    assert written["text"] == "held by <local-path> on <host>"


# ---- the check's rule


def _git_tree(tmp_path, files):
    tree = make_tree(tmp_path)
    for rel, text in files.items():
        f = tree / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(tree)], check=True)
    subprocess.run(["git", "-C", str(tree), "add", "-A"], check=True)
    return tree


def _leaks(tree):
    from ahelpers import check

    _, lines = check(tree)
    return [l for l in lines if l.startswith("private-path-leak")]


def test_the_check_names_a_tracked_file_with_a_home_path_or_host(tmp_path):
    tree = _git_tree(
        tmp_path,
        {
            "docs/a.md": "fine\nsee /Users/z/Documents/x here\n",
            "org/b.md": "took it on Buildbox.lan\n",
            "spikes/c.txt": "clean\n",
        },
    )
    found = _leaks(tree)
    assert len(found) == 2
    assert any(l.startswith("private-path-leak docs/a.md:2:") for l in found)
    assert any(l.startswith("private-path-leak org/b.md:1:") for l in found)


def test_the_real_trees_findings_exclude_the_allow_listed_fixtures():
    from recordslib.check import run_check
    from recordslib.cutoff import parse_ts

    root = TOOLS.parents[1]
    found, _, _ = run_check(root, parse_ts("2027-01-05T12:00:00Z"))
    paths = {f.path for f in found if f.rule == "private-path-leak"}
    assert not any(p.startswith("org/tools/tests/corpus/privacy/") for p in paths)


def test_the_check_is_quiet_on_a_clean_tree_and_outside_git(tmp_path):
    tree = _git_tree(
        tmp_path,
        {
            "docs/a.md": "nothing local; a script's /tmp/x and prose on /Users/ are not leaks\n"
        },
    )
    assert _leaks(tree) == []
    assert _leaks(make_tree(tmp_path / "plain")) == []
