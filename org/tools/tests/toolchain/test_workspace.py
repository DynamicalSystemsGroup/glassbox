"""Toolchain tests for the root uv workspace (S0/WP2a R16, unit U1)."""

import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
SCOPE = ROOT / "ops/work-packages/S0/WP2a-scope-of-work.md"
CHECK_CMD = "uv run org/tools/records.py check"
TEST_CMD = "uv run pytest org/tools/tests"


def _files():
    """Tracked and untracked-not-ignored files; a plain walk where there is no git checkout."""
    r = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode == 0:
        return r.stdout.splitlines()
    skip = {".venv", ".git", "__pycache__", ".pytest_cache", ".ruff_cache"}
    out = []
    for d, dirs, names in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in skip]
        out += [str((Path(d) / n).relative_to(ROOT)) for n in names]
    return out


def _toml(path):
    return tomllib.loads(path.read_text())


def _name(requirement):
    return (
        re.split(r"[<>=!~;\[ ]", requirement.strip(), maxsplit=1)[0]
        .lower()
        .replace("_", "-")
    )


def test_root_pyproject_is_the_workspace_stub():
    data = _toml(ROOT / "pyproject.toml")
    assert data["project"]["name"] == "glassbox"
    assert data["tool"]["uv"]["workspace"]["members"] == ["org/tools"]
    assert "glassbox-records" in [_name(d) for d in data["project"]["dependencies"]]
    assert data["tool"]["uv"]["sources"]["glassbox-records"] == {"workspace": True}
    assert sorted(_name(d) for d in data["dependency-groups"]["dev"]) == [
        "pytest",
        "pytest-xdist",
        "ruff",
    ]


def test_member_is_glassbox_records_with_exactly_two_dependencies():
    data = _toml(ROOT / "org/tools/pyproject.toml")
    assert data["project"]["name"] == "glassbox-records"
    assert sorted(_name(d) for d in data["project"]["dependencies"]) == [
        "jsonschema",
        "pyyaml",
    ]


def test_lock_records_the_member_with_exactly_those_dependencies():
    lock = _toml(ROOT / "uv.lock")
    member = [p for p in lock["package"] if p["name"] == "glassbox-records"]
    assert len(member) == 1
    assert sorted(d["name"] for d in member[0]["dependencies"]) == [
        "jsonschema",
        "pyyaml",
    ]


def test_exactly_one_uv_lock_in_the_workspace():
    # spikes/** hold their own, separate projects' locks; the workspace is the root and org/tools
    locks = [
        p for p in _files() if p.endswith("uv.lock") and not p.startswith("spikes/")
    ]
    assert locks == ["uv.lock"]


def test_uv_lock_check_passes_from_the_root():
    r = subprocess.run(
        ["uv", "lock", "--check"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert r.returncode == 0, r.stdout + r.stderr


def test_scope_documents_the_two_commands_word_for_word():
    text = SCOPE.read_text()
    assert f"`{CHECK_CMD}`" in text
    assert f"`{TEST_CMD}`" in text


@pytest.mark.skipif(
    os.environ.get("GLASSBOX_CLEAN_CLONE") == "1", reason="no recursion"
)
def test_test_command_runs_from_a_clean_copy_of_the_tree():
    files = _files()
    with tempfile.TemporaryDirectory(prefix="glassbox-clean-") as tmp:
        for f in files:
            if (ROOT / f).is_file():
                dest = Path(tmp) / f
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / f, dest)
        env = {**os.environ, "GLASSBOX_CLEAN_CLONE": "1"}
        env.pop("VIRTUAL_ENV", None)
        r = subprocess.run(
            ["uv", "run", "--frozen", "pytest", "org/tools/tests/toolchain", "-q"],
            check=False,
            cwd=tmp,
            env=env,
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stdout + r.stderr
