"""R13: `run.sh hygiene` exits 0 on the clean tree and fails with a named message for each planted failure (S0/WP25-U3c).

Each plant is in a scratch git repository under tmp_path, with a fake `docker` first on PATH (so no container is needed, and
none on the host can change the result). Names contain `run_sh` (they start uv): the mutation run excludes them.
"""

import os
import stat
import subprocess
from pathlib import Path

import pytest

SPIKE = Path(__file__).resolve().parents[1]
REPO = SPIKE.parents[1]
STEP = SPIKE / "hygiene" / "steps" / "hygiene.sh"
ZONE = "spikes/demo-knowledge-complex"
HOME = "/Us" + "ers/"
VENDOR = "Anth" + "ropic"


def git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip


@pytest.fixture
def fake(tmp_path):
    """A scratch repo with one commit inside the zone, and a fake docker whose `ps -a` prints the lines in bin/ps.txt."""
    repo = tmp_path / "repo"
    (repo / ZONE).mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    (repo / ZONE / "ok.txt").write_text("fine\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "ps.txt").write_text("")
    d = bindir / "docker"
    d.write_text(f'#!/bin/sh\n[ "$1" = ps ] && cat "{bindir}/ps.txt"\nexit 0\n')
    d.chmod(d.stat().st_mode | stat.S_IEXEC)
    return {"repo": repo, "bin": bindir, "base": git(repo, "rev-parse", "HEAD")}


def hygiene(fake, *args, repo=None, base=True):
    env = dict(os.environ)
    env.update(REPO_ROOT=str(repo or fake["repo"]), SPIKE_DIR=str(SPIKE), PATH=f"{fake['bin']}:{os.environ['PATH']}")
    a = list(args) if args else ([fake["base"]] if base else [])
    return subprocess.run(["bash", str(STEP), *a], capture_output=True, text=True, env=env, timeout=300)


def commit(fake, msg="work"):
    git(fake["repo"], "add", "-A")
    git(fake["repo"], "commit", "-q", "-m", msg)


def test_run_sh_hygiene_exits_zero_on_a_clean_scratch_tree(fake):
    p = hygiene(fake)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "hygiene: clean" in p.stdout


def test_run_sh_hygiene_names_a_path_outside_the_zone(fake):
    (fake["repo"] / "README.md").write_text("x\n")
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert "HYGIENE-FAIL outside-zone: README.md" in p.stdout


def test_run_sh_hygiene_names_any_src_path(fake):
    (fake["repo"] / "src").mkdir()
    (fake["repo"] / "src" / "a.py").write_text("x\n")
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert "HYGIENE-FAIL src-path: src/a.py" in p.stdout


def test_run_sh_hygiene_names_a_file_over_one_megabyte(fake):
    (fake["repo"] / ZONE / "big.bin").write_bytes(b"0" * (1024 * 1024 + 1))
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert f"HYGIENE-FAIL big-file: {ZONE}/big.bin" in p.stdout


@pytest.mark.parametrize(
    "row, name, word",
    [
        ("glassbox-kc-lean-42\trunning\tdemo-knowledge-complex\trun.aaaaaaaa", "glassbox-kc-lean-42", "container-running"),
        ("glassbox-kc-print-42-1\texited\tdemo-knowledge-complex\trun.bbbbbbbb", "glassbox-kc-print-42-1", "container-stopped"),
        ("glassbox-wp25-env-42\tcreated\tdemo-knowledge-complex\trun.cccccccc", "glassbox-wp25-env-42", "container-stopped"),
    ],
)  # fmt: skip
def test_run_sh_hygiene_names_a_container_left_behind(fake, row, name, word):
    (fake["bin"] / "ps.txt").write_text(row + "\n")
    p = hygiene(fake)
    assert p.returncode == 1
    assert f"HYGIENE-FAIL {word}: {name}" in p.stdout


def test_run_sh_hygiene_ignores_other_glassbox_containers(fake):
    (fake["bin"] / "ps.txt").write_text("glassbox-library-process-1\trunning\n")
    assert hygiene(fake).returncode == 0


def test_run_sh_hygiene_names_a_host_path_as_a_hint(fake):
    (fake["repo"] / ZONE / "n.md").write_text(f"at {HOME}someone/x\n")
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert "HYGIENE-FAIL host-path: " in p.stdout and "n.md:1" in p.stdout and "hint" in p.stdout


def test_run_sh_hygiene_names_a_vendor_name_as_a_hint(fake):
    (fake["repo"] / ZONE / "n.md").write_text(f"by {VENDOR}\n")
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert "HYGIENE-FAIL vendor-name: " in p.stdout and "hint" in p.stdout


def test_run_sh_hygiene_names_a_launch_outside_the_policy_as_a_hint(fake):
    (fake["repo"] / ZONE / "x" / "steps").mkdir(parents=True)
    (fake["repo"] / ZONE / "x" / "steps" / "a.sh").write_text('docker run --rm -v "$D:/w" img sh\n')
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert "HYGIENE-FAIL launch-unchecked: " in p.stdout and "a.sh:1" in p.stdout and "hint" in p.stdout


def test_run_sh_hygiene_reports_every_failure_not_only_the_first(fake):
    (fake["repo"] / "README.md").write_text("x\n")
    (fake["bin"] / "ps.txt").write_text("glassbox-kc-lean-1\trunning\tdemo-knowledge-complex\trun.aaaaaaaa\n")
    commit(fake)
    p = hygiene(fake)
    assert p.returncode == 1
    assert "outside-zone" in p.stdout and "container-running" in p.stdout


def test_run_sh_hygiene_default_base_is_the_merge_base_with_origin_dev(fake):
    git(fake["repo"], "update-ref", "refs/remotes/origin/dev", fake["base"])
    (fake["repo"] / "README.md").write_text("x\n")
    commit(fake)
    p = hygiene(fake, base=False)
    assert p.returncode == 1 and "outside-zone: README.md" in p.stdout
    # with the base moved past the change, the same tree is clean
    git(fake["repo"], "update-ref", "refs/remotes/origin/dev", git(fake["repo"], "rev-parse", "HEAD"))
    again = hygiene(fake, base=False)
    assert again.returncode == 0 and "outside-zone" not in again.stdout


def test_run_sh_hygiene_without_a_base_and_without_origin_dev_is_a_named_failure(fake):
    p = hygiene(fake, base=False)
    assert p.returncode == 1 and "HYGIENE-FAIL no-base" in p.stdout


def test_run_sh_hygiene_is_a_target_of_the_dispatcher():
    p = subprocess.run(["bash", str(SPIKE / "run.sh"), "--help"], capture_output=True, text=True)
    assert "hygiene" in p.stdout


def test_run_sh_hygiene_passes_on_this_tree(fake):
    """The real tracked tree (base HEAD: no diff), with a fake docker that lists no container."""
    p = hygiene(fake, "HEAD", repo=REPO)
    assert p.returncode == 0, p.stdout + p.stderr
