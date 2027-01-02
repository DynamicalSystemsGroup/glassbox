"""S0/WP24-R1, the first half (unit U2): every check of the merge gate runs in an environment that is built, not inherited.

What a pass means: a check run by the gate sees nothing from the caller's shell (no bytecode setting, no identity, not the
caller's HOME, not its PATH), so a defect the developer's shell hides is red under the gate as it is in CI.

Each test runs the gate as a subprocess on a throwaway repository (see wp24helpers), with stub checks that report what
they see; the real checks are not run here, apart from the one design test the replay needs.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from wp24helpers import MG, ROOT, TOOLS, Gate, git, mg

MARKER = "/wp24u2-marker-bin"


@pytest.fixture
def gate(tmp_path):
    return Gate(tmp_path)


def hostile_env(tmp_path, **more):
    """The caller's environment: a shell that hides the bytecode defect, with an identity, a populated HOME and a PATH
    with a directory of its own, and a variable no check may see."""
    from wp2bhelpers import clean_env

    home = tmp_path / "caller-home"
    home.mkdir()
    (home / ".gitconfig").write_text(
        "[user]\n\tname = leaky\n\temail = leaky@example.invalid\n", encoding="utf-8"
    )
    (home / "leak.txt").write_text("x", encoding="utf-8")
    env = clean_env()
    for ambient in (
        "UV_CACHE_DIR",
        "UV_PYTHON_INSTALL_DIR",
        "UV_PYTHON_PREFERENCE",
        "LANG",
    ):
        env.pop(
            ambient, None
        )  # a test run inside the gate inherits the gate's own; each test sets what it wants
    env.update(
        HOME=str(home),
        PYTHONDONTWRITEBYTECODE="1",
        WP24U2_LEAK="1",
        PATH=f"{MARKER}:/usr/bin:/bin",
        GIT_AUTHOR_NAME="leaky",
        GIT_AUTHOR_EMAIL="leaky@example.invalid",
        GIT_COMMITTER_NAME="leaky",
        GIT_COMMITTER_EMAIL="leaky@example.invalid",
        UV_INDEX_URL="https://wp24u2.invalid/simple",
    )
    env.update(more)
    return env, home


def executable(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)
    return path


# ------------------------------------------------------------------------------------------------- the built environment


def test_a_check_sees_a_built_environment_and_nothing_of_the_callers_shell(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    env, home = hostile_env(tmp_path)
    r = gate.run([gate.envdump()], "unit-a", env=env)
    assert r.code == 0, r.err
    (doc,) = gate.dumped()
    seen = doc["env"]
    assert "PYTHONDONTWRITEBYTECODE" not in seen, "the bytecode setting is not passed"
    for leaked in (
        "WP24U2_LEAK",
        "GIT_AUTHOR_NAME",
        "GIT_COMMITTER_EMAIL",
        "UV_INDEX_URL",
    ):
        assert leaked not in seen, f"{leaked} leaked from the caller's shell"
    assert seen["HOME"] != str(home), "a fresh HOME, not the caller's"
    assert doc["home_listing"] == [], "the fresh HOME is empty"
    assert doc["global_user_name"] == "", "no global git identity"
    assert seen["GIT_CONFIG_GLOBAL"] == "/dev/null"
    assert seen["GIT_CONFIG_SYSTEM"] == "/dev/null"
    assert MARKER not in seen["PATH"], "a fixed PATH, not the caller's"
    assert seen["UV_PYTHON_PREFERENCE"] == "only-managed"


def test_both_passes_of_a_real_design_run_see_a_built_environment_under_a_hostile_caller(
    gate, tmp_path
):
    """The early pass and the fresh-checkout pass under the lock each get the built environment (review P1): a pass run in
    the caller's own environment sees its HOME, its PATH marker and its variables."""
    gate.branch("unit-a", {"a.txt": "a\n"})
    env, home = hostile_env(tmp_path)
    r = gate.run([gate.envdump()], "unit-a", env=env, extra=["--with-fresh-checkout"])
    assert r.code == 0, r.err
    early, fresh = gate.dumped()
    assert "glassbox-gate-early-" in early["cwd"]
    assert "glassbox-gate-fresh-" in fresh["cwd"]
    for doc in (early, fresh):
        seen = doc["env"]
        assert seen["HOME"] != str(home)
        assert doc["home_listing"] == []
        assert doc["global_user_name"] == ""
        assert MARKER not in seen["PATH"]
        for leaked in ("PYTHONDONTWRITEBYTECODE", "WP24U2_LEAK", "GIT_AUTHOR_NAME"):
            assert leaked not in seen, f"{leaked} leaked into {doc['cwd']}"


def test_the_fresh_home_is_made_for_the_run_and_removed_after_it(gate, tmp_path):
    gate.branch("unit-a", {"a.txt": "a\n"})
    env, home = hostile_env(tmp_path)
    r = gate.run([gate.envdump("one"), gate.envdump("two")], "unit-a", env=env)
    assert r.code == 0, r.err
    one, two = gate.dumped()
    assert one["env"]["HOME"] == two["env"]["HOME"], "one HOME for the whole run"
    assert not Path(one["env"]["HOME"]).exists(), "removed after the run"
    assert (home / "leak.txt").exists(), "the caller's own HOME is untouched"


def test_the_fresh_home_is_removed_after_a_red_run_too(gate, tmp_path):
    gate.branch("unit-a", {"a.txt": "a\n"})
    env, _ = hostile_env(tmp_path)
    r = gate.run([gate.envdump(), gate.stub("red", code=1)], "unit-a", env=env)
    assert r.code == 5, r.err
    (doc,) = gate.dumped()
    assert not Path(doc["env"]["HOME"]).exists()


def test_uv_settings_the_callers_cache_and_python_directories_pass_through(
    gate, tmp_path
):
    gate.branch("unit-a", {"a.txt": "a\n"})
    env, _ = hostile_env(
        tmp_path,
        UV_CACHE_DIR="/wp24u2/cache",
        UV_PYTHON_INSTALL_DIR="/wp24u2/python",
        UV_PYTHON_PREFERENCE="system",
        LANG="en_US.UTF-8",
    )
    r = gate.run([gate.envdump()], "unit-a", env=env)
    assert r.code == 0, r.err
    (doc,) = gate.dumped()
    seen = doc["env"]
    assert seen["UV_CACHE_DIR"] == "/wp24u2/cache"
    assert seen["UV_PYTHON_INSTALL_DIR"] == "/wp24u2/python"
    assert seen["UV_PYTHON_PREFERENCE"] == "only-managed", "set by the gate, not passed"
    assert seen["LANG"] == "en_US.UTF-8"


def test_uv_directories_that_the_caller_does_not_set_are_asked_of_uv(gate, tmp_path):
    fake = tmp_path / "fakebin"
    executable(
        fake / "uv",
        '#!/bin/sh\ncase "$*" in\n'
        '  "cache dir") echo /wp24u2/fake-cache ;;\n'
        '  "python dir") echo /wp24u2/fake-python ;;\n'
        "  *) exit 9 ;;\nesac\n",
    )
    gate.branch("unit-a", {"a.txt": "a\n"})
    env, _ = hostile_env(tmp_path, PATH=f"{fake}:/usr/bin:/bin")
    r = gate.run([gate.envdump()], "unit-a", env=env)
    assert r.code == 0, r.err
    (doc,) = gate.dumped()
    seen = doc["env"]
    assert seen["UV_CACHE_DIR"] == "/wp24u2/fake-cache"
    assert seen["UV_PYTHON_INSTALL_DIR"] == "/wp24u2/fake-python"
    assert str(fake) in seen["PATH"].split(":"), "uv is found by its directory"


def test_the_checks_environment_is_built_in_the_gate_from_named_constants():
    assert mg.CHECK_ENV_FIXED == {
        "UV_PYTHON_PREFERENCE": "only-managed",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
    }
    assert "PYTHONDONTWRITEBYTECODE" not in mg.CHECK_ENV_FIXED
    assert "PYTHONDONTWRITEBYTECODE" not in mg.CHECK_ENV_PASSED


# ----------------------------------------------------------------------------------------------- the drain defect


BYTECODE_CHECK = "import sys; sys.path.insert(0, '.'); import helper"  # leaves __pycache__ in the tree, unless bytecode is off


def test_the_drain_defect_replayed_bytecode_left_in_a_tree_with_no_gitignore_is_red(
    gate, tmp_path
):
    """CI lets Python write bytecode and the developer's shell forbids it; a check that leaves a `__pycache__` in a
    repository with no `.gitignore` was green in that shell and red in CI. Under the gate it is red in both."""
    gate.branch("unit-a", {"helper.py": "x = 1\n"})
    env, _ = hostile_env(tmp_path)
    before = gate.origin_dev()
    r = gate.run([gate.script("bytecode", BYTECODE_CHECK)], "unit-a", env=env)
    assert r.code == 5, r.text
    assert "left a dirty tree" in r.err and "__pycache__" in r.err, r.err
    assert gate.origin_dev() == before, "nothing is pushed"


# ---------------------------------------------------------------------------------------------- the design defect


def copy_tracked_files_into(dest):
    """The tracked files of this tree, as they are on disk now (so an edit not yet committed is in the copy)."""
    listing = subprocess.run(
        ["git", "ls-files", "-z"], cwd=str(ROOT), capture_output=True, check=True
    ).stdout
    for name in filter(None, listing.decode().split("\0")):
        src = ROOT / name
        if src.is_file():
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / name)


def check_named(name):
    for c in mg.CHECKS:
        if c["name"] == name:
            return c
    pytest.fail(f"the gate's CHECKS has no `{name}`: {[c['name'] for c in mg.CHECKS]}")


def design_replay(tmp_path, decomposition_from, decomposition_to):
    """A throwaway repository holding this tree's tracked files, a branch with one line of decomposition.md changed
    (or the README touched, when the text is None), and the gate's own `design-tests` check run by this interpreter."""
    g = Gate(tmp_path)
    copy_tracked_files_into(g.work)
    git(g.work, "add", "-A")
    git(g.work, "commit", "-q", "-m", "the tree")
    git(g.work, "push", "-q", "origin", "dev")
    doc = "docs/design/decomposition.md"
    if decomposition_from is None:
        g.branch("unit-a", {"note.txt": "untouched\n"})
    else:
        text = (g.work / doc).read_text(encoding="utf-8")
        assert decomposition_from in text, decomposition_from
        g.branch("unit-a", {doc: text.replace(decomposition_from, decomposition_to)})
    argv = check_named("design-tests")["argv"]
    assert argv[:2] == ["uv", "run"], argv
    mine = {"name": "design-tests", "argv": [sys.executable, "-m", *argv[2:]]}
    env, _ = hostile_env(tmp_path)
    # every name of CHECKS, as the tree's own tier map lists them; only the design test is the real one
    checks = [
        mine if c["name"] == "design-tests" else g.stub(c["name"]) for c in mg.CHECKS
    ]
    return g, g.run(checks, "unit-a", env=env, timeout=240)


def test_the_design_defect_replayed_a_wrong_pm_cap_is_red(tmp_path):
    _, r = design_replay(tmp_path, "12 of 12 (`pm_sessions`)", "6 of 6 (`pm_sessions`)")
    assert r.code == 5, r.text
    assert "test_decomposition_document_passes_form" in r.err, r.err
    assert r.out == "", "no merged commit is printed: nothing was pushed"


def test_the_design_replay_is_green_when_the_tree_is_right(tmp_path):
    _, r = design_replay(tmp_path, None, None)
    assert r.code == 0, r.text


# --------------------------------------------------------------------------------------------------- the entry point


def test_the_gate_still_answers_help_through_uv():
    env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
    env["UV_PYTHON_PREFERENCE"] = "only-managed"
    r = subprocess.run(
        ["uv", "run", str(MG), "--help"],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    assert "merge_gate.py" in r.stdout
    assert TOOLS.exists() and shutil.which("uv")
