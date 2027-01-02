"""R13's hygiene checks (S0/WP25-U3c): each scanner on fixtures, each failure with its named message.

Pure tests (tmp_path only, no docker, no uv): the scanners take paths, sizes, names and text, so a mutant of one is caught
here. The whole target, through the dispatcher, is in test_hygiene_target.py.
"""

import subprocess
from pathlib import Path

import pytest

from hygiene import scan

ZONE = "spikes/demo-knowledge-complex/"
# built by concatenation: this file is itself scanned, and must not hold a host path or a vendor name as one literal
HOME = "/Us" + "ers/"
VENDOR_A = "Anth" + "ropic"
VENDOR_B = "open" + "ai"


def names(msgs):
    return [m.split(":")[0] for m in msgs]


def test_paths_inside_the_zone_are_clean():
    assert scan.check_zone([ZONE + "run.sh", ZONE + "a/b/c.py"]) == []


def test_a_path_outside_the_zone_is_named():
    msgs = scan.check_zone([ZONE + "run.sh", "README.md", "spikes/demo-knowledge-complexity/x"])
    assert names(msgs) == ["HYGIENE-FAIL outside-zone"] * 2
    assert "README.md" in msgs[0] and "demo-knowledge-complexity" in msgs[1]


def test_any_src_path_is_named():
    msgs = scan.check_src(["src/glassbox/x.py", ZONE + "run.sh", ZONE + "src/y.py", "docs/src/z.md", "srcs/a"])
    assert names(msgs) == ["HYGIENE-FAIL src-path"] * 3
    assert "src/glassbox/x.py" in msgs[0]


def test_a_file_over_one_megabyte_is_named_and_exactly_one_megabyte_is_not():
    assert scan.check_sizes({"a": 1024 * 1024, "b": 0}) == []
    msgs = scan.check_sizes({"a": 1024 * 1024 + 1, "b": 5})
    assert names(msgs) == ["HYGIENE-FAIL big-file"] and "a" in msgs[0] and "1048577" in msgs[0]


def test_a_container_left_running_or_stopped_by_this_package_is_named():
    pkg = "demo-knowledge-complex"  # F6 (U7): a container is this package's by its label, not its name
    rows = [
        ("glassbox-kc-lean-123", "running", pkg, "run.aaaaaaaa"),
        ("glassbox-kc-print-9-1", "exited", pkg, "run.bbbbbbbb"),
        ("glassbox-wp25-env-77", "created", pkg, "run.cccccccc"),
        ("glassbox-library-process-5", "running", "", ""),  # not this package's: ignored
        ("other", "running", "", ""),
    ]
    msgs = scan.check_containers(rows)
    assert names(msgs) == ["HYGIENE-FAIL container-running", "HYGIENE-FAIL container-stopped", "HYGIENE-FAIL container-stopped"]
    assert "glassbox-kc-lean-123" in msgs[0]
    assert "glassbox-kc-print-9-1" in msgs[1]
    assert "glassbox-wp25-env-77" in msgs[2]


def test_no_container_rows_is_clean():
    assert scan.check_containers([]) == []


def test_a_host_path_is_a_named_hint():
    msgs = scan.check_text({ZONE + "a.md": f"ok\nsee {HOME}someone/work/x\n"})
    assert names(msgs) == ["HYGIENE-FAIL host-path"]
    assert "a.md:2" in msgs[0] and "hint" in msgs[0]


@pytest.mark.parametrize("text", ["/ho" + "me/alice/x", "C:\\Us" + "ers\\bob\\x", "at " + HOME + "z"])
def test_other_home_path_shapes(text):
    assert names(scan.check_text({"f": text})) == ["HYGIENE-FAIL host-path"]


def test_a_model_vendor_name_is_a_named_hint_in_any_case():
    for word in (VENDOR_A, VENDOR_A.upper(), VENDOR_B):
        msgs = scan.check_text({ZONE + "a.md": f"x {word} y"})
        assert names(msgs) == ["HYGIENE-FAIL vendor-name"], word
        assert "hint" in msgs[0]


def test_ordinary_text_is_clean():
    assert scan.check_text({"a": "a path like /usr/bin and homepage, user, /homes are fine\n"}) == []


def test_the_text_scan_says_it_is_a_hint_in_every_message():
    for m in scan.check_text({"a": HOME + "x " + VENDOR_A}):
        assert "hint" in m and "not the guarantee" in m


def test_a_shell_launch_outside_the_policy_is_named():
    files = {ZONE + "x/steps/a.sh": 'set -u\ndocker run --rm -v "$D:/w" img sh\n'}
    msgs = scan.check_launches(files)
    assert names(msgs) == ["HYGIENE-FAIL launch-unchecked"]
    assert "a.sh:2" in msgs[0] and "hint" in msgs[0]


def test_the_policy_launcher_and_comments_are_not_launches():
    files = {ZONE + "x/steps/a.sh": '# docker run is only through the policy\npolicy_docker_run "$SCR" --rm img sh\n'}
    assert scan.check_launches(files) == []


def test_a_python_launch_needs_the_policy_call_in_the_same_file():
    bad = {ZONE + "b/x.py": 'argv = ["docker", "run", "--rm"]\n'}
    good = {ZONE + "b/x.py": 'argv = ["docker", "run", "--rm"]\nargv, problems = build_argv(request, scratch)\n'}
    assert names(scan.check_launches(bad)) == ["HYGIENE-FAIL launch-unchecked"]
    assert scan.check_launches(good) == []
    via_program = {ZONE + "b/x.py": 'argv = ["docker", "run"]\nargv, problems = policy_argv(request, scratch)\n'}
    assert scan.check_launches(via_program) == []


def test_a_policy_call_name_in_a_comment_does_not_exempt_a_python_file():
    files = {ZONE + "b/x.py": '# goes through policy_argv( and build_argv( somewhere\nargv = ["docker", "run"]\n'}
    assert names(scan.check_launches(files)) == ["HYGIENE-FAIL launch-unchecked"]


@pytest.mark.parametrize(
    "line",
    [pytest.param(line, id=ident) for ident, line in {
        "container-run": "docker container run --rm img", "command-prefix": "command docker run img",
        "double-quoted": '"docker" run img', "single-quoted": "'docker' run img", "sudo-prefix": "sudo docker run img",
        "env-prefix": "env A=1 docker run img", "and-and": "x && docker run img",
        "then": "if true; then docker run img; fi", "exec-prefix": "exec docker run img",
        "container-create": "docker container create x", "subshell": "( docker run img )", "brace-group": "{ docker run img; }",
    }.items()],
)  # fmt: skip
def test_the_cheap_shell_spellings_of_a_launch_are_caught(line):
    assert names(scan.check_launches({ZONE + "x/steps/a.sh": line + "\n"})) == ["HYGIENE-FAIL launch-unchecked"], line


def test_a_python_container_run_spelling_is_caught():
    assert scan.check_launches({ZONE + "b/x.py": 'subprocess.run(["docker", "container", "run", "x"])\n'})


def test_python_create_and_start_are_launches_too():
    for v in ("create", "start"):
        assert scan.check_launches({ZONE + "b/x.py": f'subprocess.run(["docker", "{v}", "x"])\n'})
    assert scan.check_launches({ZONE + "b/x.sh": "docker create x\n"})


def test_tests_and_the_policy_own_directory_are_not_scanned_for_launches():
    files = {ZONE + "tests/t.py": 'docker run\n', ZONE + "hygiene/policy.sh": "docker run\n", ZONE + "notes.md": "docker run\n"}
    assert scan.check_launches(files) == []


# ---- git-backed: the changed paths and the default base


def git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    (r / "spikes/demo-knowledge-complex").mkdir(parents=True)
    git(r, "init", "-q", "-b", "main")
    (r / "README.md").write_text("x\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "base")
    return r


def test_changed_paths_are_the_diff_from_the_base_to_head(repo):
    base = git(repo, "rev-parse", "HEAD")
    (repo / "spikes/demo-knowledge-complex/a.txt").write_text("a\n")
    (repo / "README.md").write_text("changed\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "work")
    assert scan.changed_paths(repo, base) == ["README.md", "spikes/demo-knowledge-complex/a.txt"]


def test_the_default_base_is_the_merge_base_with_origin_dev(repo):
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "update-ref", "refs/remotes/origin/dev", base)
    (repo / "spikes/demo-knowledge-complex/a.txt").write_text("a\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "work")
    assert scan.default_base(repo) == base


def test_no_origin_dev_is_a_named_failure_not_a_crash(repo):
    with pytest.raises(scan.NoBase) as e:
        scan.default_base(repo)
    assert "origin/dev" in str(e.value)


def test_tracked_files_and_sizes_come_from_git_not_the_directory(repo):
    (repo / "spikes/demo-knowledge-complex/t.txt").write_text("123")
    (repo / "untracked.bin").write_text("zzz")
    git(repo, "add", "spikes")
    assert scan.tracked_files(repo) == ["README.md", "spikes/demo-knowledge-complex/t.txt"]
    assert scan.sizes(repo, ["spikes/demo-knowledge-complex/t.txt"]) == {"spikes/demo-knowledge-complex/t.txt": 3}


def test_src_and_size_checks_look_at_this_packages_change_not_at_the_rest_of_the_repository(repo):
    (repo / "src").mkdir()
    (repo / "src/old.py").write_text("x\n")
    (repo / "big-elsewhere.bin").write_bytes(b"0" * (1024 * 1024 + 1))
    (repo / "spikes/demo-knowledge-complex/ok.txt").write_text("fine\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "product files that exist already")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "spikes/demo-knowledge-complex/more.txt").write_text("more\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "work")
    assert scan.run_checks(repo, base, containers=[]) == []


def test_run_checks_is_empty_on_a_clean_fixture_and_reports_each_plant(repo):
    z = repo / "spikes/demo-knowledge-complex"
    (z / "ok.txt").write_text("fine\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "inside")
    base_inside = git(repo, "rev-parse", "HEAD~1")
    assert scan.run_checks(repo, base_inside, containers=[]) == []
    # plants: a src/ file, an outside file, a big file, a host path, a launch outside the policy, a container
    (repo / "src").mkdir()
    (repo / "src/x.py").write_text("x\n")
    (z / "big.bin").write_bytes(b"0" * (1024 * 1024 + 1))
    (z / "note.md").write_text(f"{HOME}someone/x\n")
    (z / "run.sh").write_text("docker run img\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "plants")
    got = scan.run_checks(repo, base_inside, containers=[("glassbox-kc-print-1-1", "running", "demo-knowledge-complex", "run.aaaaaaaa")])
    kinds = sorted({m.split(":")[0].split(" ")[1] for m in got})
    assert kinds == ["big-file", "container-running", "host-path", "launch-unchecked", "outside-zone", "src-path"]
