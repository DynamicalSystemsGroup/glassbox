"""Tests of the image job's pieces (S0/WP26-U6): the change filter, the free-space guard, and the workflow's shape.

No Docker and no network. The scripts are run as the workflow runs them; the workflow file is read as data.
"""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
CI_DIR = ROOT / "build" / "ci"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
ZERO = "0" * 40


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.org",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.org",
        },
    )
    return out.stdout.strip()


def commit(repo: Path, rel: str) -> str:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rel + os.urandom(4).hex())
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", rel)
    return git(repo, "rev-parse", "HEAD")


def changed(repo: Path, event: str, ref: str, before: str, sha: str) -> str:
    done = subprocess.run(
        ["bash", str(CI_DIR / "image_changed.sh")],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        env={
            **os.environ,
            "EVENT_NAME": event,
            "REF": ref,
            "BEFORE": before,
            "SHA": sha,
        },
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    commit(tmp_path, "README.md")
    return tmp_path


@pytest.mark.parametrize(
    "path,expected",
    [
        ("build/image/Dockerfile", "run=true"),
        ("build/pins.md", "run=true"),
        ("src/glassbox-lean-relay/lib.rs", "run=true"),
        ("tests/slice/smoke.rs", "run=true"),
        (".github/workflows/ci.yml", "run=true"),
        (".github/workflows/image.yml", "run=false"),
        ("ops/logs/x.jsonl", "run=false"),
        ("docs/users.md", "run=false"),
        ("tests/design/test_x.py", "run=false"),
        ("org/PROTOCOL.md", "run=false"),
        ("builder/notes.md", "run=false"),
    ],
)
def test_a_push_runs_only_for_the_paths_that_matter(repo, path, expected):
    before = git(repo, "rev-parse", "HEAD")
    sha = commit(repo, path)
    assert changed(repo, "push", "refs/heads/dev", before, sha) == expected


def test_a_push_of_several_commits_runs_if_any_touches_a_path(repo):
    before = git(repo, "rev-parse", "HEAD")
    commit(repo, "build/pins.md")
    sha = commit(repo, "ops/logs/x.jsonl")
    assert changed(repo, "push", "refs/heads/dev", before, sha) == "run=true"


def test_a_push_to_main_always_runs(repo):
    before = git(repo, "rev-parse", "HEAD")
    sha = commit(repo, "ops/logs/x.jsonl")
    assert changed(repo, "push", "refs/heads/main", before, sha) == "run=true"


def test_a_manual_trigger_always_runs(repo):
    sha = git(repo, "rev-parse", "HEAD")
    assert changed(repo, "workflow_dispatch", "refs/heads/dev", "", sha) == "run=true"


def test_a_new_branch_or_an_unknown_base_runs(repo):
    sha = commit(repo, "ops/logs/x.jsonl")
    assert changed(repo, "push", "refs/heads/dev", ZERO, sha) == "run=true"
    assert changed(repo, "push", "refs/heads/dev", "1" * 40, sha) == "run=true"
    assert changed(repo, "push", "refs/heads/dev", "", sha) == "run=true"


def test_the_free_space_guard_passes_and_fails_with_its_threshold(tmp_path):
    script = CI_DIR / "require_free_disk.sh"
    ok = subprocess.run(
        ["bash", str(script), "0", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok.returncode == 0, ok.stderr
    assert "free" in ok.stdout
    bad = subprocess.run(
        ["bash", str(script), "99999999", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad.returncode == 1
    assert "99999999 GB" in bad.stderr and "image" in bad.stderr


def test_the_free_space_guard_refuses_a_bad_argument(tmp_path):
    done = subprocess.run(
        ["bash", str(CI_DIR / "require_free_disk.sh"), "lots", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2


def steps():
    data = yaml.safe_load(WORKFLOW.read_text())
    return data, data["jobs"]["image"]["steps"]


def test_the_workflow_triggers_and_runs_on_both_architectures():
    data, _ = steps()
    triggers = data.get("on", data.get(True))
    assert "workflow_dispatch" in triggers
    assert {"dev", "main"} <= set(triggers["push"]["branches"])
    assert "pull_request" in triggers
    job = data["jobs"]["image"]
    runners = {m["runner"] for m in job["strategy"]["matrix"]["include"]}
    assert runners == {"ubuntu-24.04", "ubuntu-24.04-arm"}
    assert job["needs"] == "changes"
    assert "needs.changes.outputs.run" in job["if"]


def test_the_image_jobs_live_in_ci_yml_and_there_is_no_second_workflow_file():
    data, _ = steps()
    assert {"changes", "image"} <= set(data["jobs"])
    assert sorted(p.name for p in WORKFLOW.parent.iterdir()) == ["ci.yml"]


def test_both_jobs_are_read_only_and_the_filter_job_is_a_helper():
    data, _ = steps()
    for name in ("changes", "image"):
        assert data["jobs"][name]["permissions"] == {"contents": "read"}, name
    changes = data["jobs"]["changes"]
    assert changes["outputs"]["run"] == "${{ steps.filter.outputs.run }}"
    assert data["jobs"]["image"]["needs"] == "changes"


def test_the_steps_run_in_the_order_that_never_fails_obscurely():
    _, found = steps()
    runs = [s.get("run", "") for s in found]

    def first(needle):
        return next(i for i, r in enumerate(runs) if needle in r)

    assert (
        first("df -h")
        < first("require_free_disk.sh")
        < first("docker build")
        < first("cache-fill.sh")
        < first("check.sh")
        < first("docker image inspect")
    )
    assert "GITHUB_ENV" in runs[first("docker image inspect")]
    assert "build/image/project" in runs[first("cache-fill.sh")]


CACHE_SHA = "55cc8345863c7cc4c66a329aec7e433d2d1c52a9"


def named(fragment):
    _, found = steps()
    matches = [s for s in found if fragment in s.get("name", "")]
    assert len(matches) == 1, (fragment, [s.get("name") for s in found])
    return matches[0]


def test_the_cache_step_is_pinned_and_keyed_per_architecture_and_recipe():
    step = named("Cache the Mathlib volume")
    assert step["uses"] == f"actions/cache@{CACHE_SHA}"
    assert f"{CACHE_SHA} # v6.1.0" in WORKFLOW.read_text()
    key = step["with"]["key"]
    assert "matrix.arch" in key
    for recipe in (
        "build/image/project/lake-manifest.json",
        "build/image/Dockerfile",
        "build/image/installers.txt",
        "build/image/cache-fill.sh",
    ):
        assert recipe in key, recipe
    assert "restore-keys" not in step["with"]


def test_a_cache_hit_restores_as_root_and_a_miss_fills_and_exports():
    restore = named("Restore the Mathlib volume")
    assert restore["if"] == "steps.cache.outputs.cache-hit == 'true'"
    assert "--user 0" in restore["run"] and "docker volume create" in restore["run"]
    fill = named("Fill the Mathlib cache volume")
    assert fill["if"] == "steps.cache.outputs.cache-hit != 'true'"
    export = named("Export the Mathlib volume")
    assert export["if"] == "steps.cache.outputs.cache-hit != 'true'"
    assert "zstd" in export["run"] and "--user 0" in export["run"]


def test_the_restored_volume_is_verified_read_only_and_then_checked():
    _, found = steps()
    names = [s.get("name", "") for s in found]
    restore = names.index(next(n for n in names if n.startswith("Restore the Mathlib")))
    verify = names.index(next(n for n in names if n.startswith("Verify the volume")))
    check = names.index(next(n for n in names if n.startswith("Check the image")))
    assert restore < verify < check
    assert ":ro" in found[verify]["run"] and "--user 0" in found[verify]["run"]
    assert "if" not in found[verify] and "if" not in found[check]


def test_the_job_only_fetches_and_never_publishes():
    text = WORKFLOW.read_text()
    for forbidden in ("docker push", "docker login", "--push", "secrets."):
        assert forbidden not in text


def test_the_scripts_are_executable():
    for name in ("image_changed.sh", "require_free_disk.sh"):
        assert os.access(CI_DIR / name, os.X_OK), name
