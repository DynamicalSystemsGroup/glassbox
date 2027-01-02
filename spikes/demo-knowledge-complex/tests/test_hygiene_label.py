"""F6 (S0/WP25-U7): every container the launch policy starts carries this package's label and a run id the policy made, and
`run.sh hygiene` counts only containers with this package's label. Another session's `glassbox-` container (no label, or
another package's label) never fails hygiene.

Pure tests: stub `docker` and `uv` on PATH under tmp_path, no docker daemon, nothing under the checkout.
"""

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from test_hygiene_failclosed import launch, shell, tmp_places  # noqa: F401  (the fixtures and the launcher)

from hygiene import mountpolicy, scan

SPIKE = Path(__file__).resolve().parents[1]
STEP = SPIKE / "hygiene" / "steps" / "hygiene.sh"
ZONE = "spikes/demo-knowledge-complex"
PACKAGE = "demo-knowledge-complex"
RUN_ID = re.compile(r"run\.[A-Za-z0-9_]{8}")


def labels(argv):
    return [argv[i + 1] for i, a in enumerate(argv) if a == "--label"]


def request(**kw):
    r = {"name": "glassbox-kc-x-1", "image": "img", "mounts": [], "env": {}, "workdir": None, "command": ["true"]}
    r.update(kw)
    return r


# ---- the policy labels every launch


def test_every_launch_carries_the_package_label_and_a_run_id_the_policy_made():
    argv, problems = mountpolicy.build_argv(request())
    assert problems == []
    got = labels(argv)
    assert got[0] == f"glassbox.package={PACKAGE}"
    assert len(got) == 2 and RUN_ID.fullmatch(got[1].removeprefix("glassbox.run="))


def test_the_labels_come_before_the_image_so_they_are_docker_options_not_command_words():
    argv, _ = mountpolicy.build_argv(request(command=["--label", "glassbox.package=other"]))
    assert argv.index("--label") < argv.index("img")
    assert labels(argv)[0] == f"glassbox.package={PACKAGE}"


def test_an_id_the_policy_made_is_passed_back_and_used():
    rid = mountpolicy.run_new()
    assert RUN_ID.fullmatch(rid)
    argv, problems = mountpolicy.build_argv(request(run_id=rid))
    assert problems == [] and labels(argv)[1] == f"glassbox.run={rid}"


def test_two_run_ids_are_different_and_a_launch_without_one_gets_its_own():
    assert mountpolicy.run_new() != mountpolicy.run_new()
    a, _ = mountpolicy.build_argv(request())
    b, _ = mountpolicy.build_argv(request())
    assert labels(a)[1] != labels(b)[1]


@pytest.mark.parametrize("bad", ["", "run.short", "run.bad id!!", "other.abcdefgh", "run.abcdefgh\n", "run.abcdefgh,x=y", 7])
def test_a_run_id_outside_the_closed_form_is_refused_and_starts_nothing(bad):
    argv, problems = mountpolicy.build_argv(request(run_id=bad))
    assert argv is None and any(p.startswith("MOUNT-REFUSED bad-run-id") for p in problems)


def test_a_caller_cannot_pass_a_label_flag():
    req = mountpolicy._parse_cli(["--name", "glassbox-x", "--image", "img", "--label", "glassbox.package=other", "--", "true"])
    argv, problems = mountpolicy.build_argv(req)
    assert argv is None and any("raw-flag" in p for p in problems)


def test_the_cli_makes_a_run_id_and_passes_it_back_the_way_the_scratch_id_is():
    p = subprocess.run([sys.executable, "-I", str(SPIKE / "hygiene" / "mountpolicy.py"), "run-new"], capture_output=True, text=True)
    assert p.returncode == 0 and RUN_ID.fullmatch(p.stdout.strip())
    rid = p.stdout.strip()
    q = subprocess.run(
        [sys.executable, "-I", str(SPIKE / "hygiene" / "mountpolicy.py"), "--run-id", rid, "--name", "glassbox-x-1", "--image", "img", "--", "true"],
        capture_output=True, text=True,
    )  # fmt: skip
    assert q.returncode == 0 and f"glassbox.run={rid}" in q.stdout.split("\0")


def test_policy_sh_starts_the_container_with_the_labels(shell):  # noqa: F811
    p = launch(shell)
    assert "rc=0" in p.stdout, p.stdout + p.stderr
    args = shell["marker"].read_text().split("\n")
    got = labels(args)
    assert got[0] == f"glassbox.package={PACKAGE}" and RUN_ID.fullmatch(got[1].removeprefix("glassbox.run="))


# ---- hygiene counts only this package's label


def row(name, state="running", package=PACKAGE, run="run.abcd1234"):
    return (name, state, package, run)


def test_a_container_without_the_label_is_not_counted():
    assert scan.check_containers([row("glassbox-kc-x", package="", run="")]) == []


def test_a_container_with_another_packages_label_is_not_counted():
    assert scan.check_containers([row("glassbox-kc-lean-1", package="demo-sign-loss")]) == []


def test_a_labelled_leftover_is_named_with_its_run():
    msgs = scan.check_containers([row("glassbox-kc-lean-1"), row("glassbox-kc-print-2-1", state="exited", run="run.zzzz9999")])
    assert [m.split(":")[0] for m in msgs] == ["HYGIENE-FAIL container-running", "HYGIENE-FAIL container-stopped"]
    assert "glassbox-kc-lean-1" in msgs[0] and "run.abcd1234" in msgs[0]
    assert "glassbox-kc-print-2-1" in msgs[1] and "run.zzzz9999" in msgs[1]


def test_the_label_not_the_name_decides():
    """A labelled container is ours whatever it is called; an unlabelled one with our name prefix is not."""
    assert scan.check_containers([row("glassbox-kc-lean-9", package="")]) == []
    assert len(scan.check_containers([row("glassbox-something-else")])) == 1


def test_docker_rows_asks_docker_for_this_packages_label(tmp_path, monkeypatch):
    seen = {}

    def fake(cmd, **kw):
        seen["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0, "glassbox-kc-x\trunning\tdemo-knowledge-complex\trun.abcd1234\nshort\trunning\n", "")

    monkeypatch.setattr(scan.subprocess, "run", fake)
    rows = scan.docker_rows()
    assert f"label=glassbox.package={PACKAGE}" in seen["cmd"]
    assert rows[0] == ("glassbox-kc-x", "running", PACKAGE, "run.abcd1234")
    assert rows[1][2] == ""  # a line with fewer fields reads as unlabelled, never as ours


# ---- run.sh hygiene with a stub docker


def git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def fake(tmp_path):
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


def hygiene(fake):
    env = dict(os.environ)
    env.update(REPO_ROOT=str(fake["repo"]), SPIKE_DIR=str(SPIKE), PATH=f"{fake['bin']}:{os.environ['PATH']}")
    return subprocess.run(["bash", str(STEP), fake["base"]], capture_output=True, text=True, env=env, timeout=300)


def test_run_sh_hygiene_stays_clean_while_another_sessions_container_runs(fake):
    (fake["bin"] / "ps.txt").write_text("glassbox-kc-x\trunning\t\t\n")
    p = hygiene(fake)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "container-running" not in p.stdout


def test_run_sh_hygiene_stays_clean_for_a_container_of_another_package(fake):
    (fake["bin"] / "ps.txt").write_text("glassbox-kc-x\trunning\tdemo-sign-loss\trun.abcd1234\n")
    assert hygiene(fake).returncode == 0


def test_run_sh_hygiene_fails_for_a_labelled_leftover_and_names_its_run(fake):
    (fake["bin"] / "ps.txt").write_text(f"glassbox-kc-lean-7\trunning\t{PACKAGE}\trun.abcd1234\n")
    p = hygiene(fake)
    assert p.returncode == 1
    assert "HYGIENE-FAIL container-running: glassbox-kc-lean-7" in p.stdout and "run.abcd1234" in p.stdout
