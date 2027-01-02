"""THROWAWAY SPIKE (S0/WP23-U8): tests for `run.sh hygiene` (R20). Written before failures/hygiene.py.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_hygiene.py

The scope check runs against small throwaway git repositories made here (a branch that merges in main-side paths, a branch that
edits outside its zone, a merge that smuggles a file in), and once against this branch. The scanners run on planted text: every
forbidden shape is assembled from pieces, so that this file and failures/hygiene.py never hold a forbidden string themselves.
"""

import os
import pathlib
import subprocess
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
REPO = SPIKE.parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from failures import hygiene  # noqa: E402

ZONE = "spikes/demo-sign-loss/"
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}


def git(repo, *args, check=True):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
        cwd=repo, check=check, capture_output=True, text=True, env=ENV,
    )


def put(repo, rel, text="x\n"):
    path = pathlib.Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def commit(repo, message, *files):
    git(repo, "add", *files)
    git(repo, "commit", "-m", message)


class RepoPath(type(pathlib.Path("."))):
    """A path that can also carry the commit the branch started from."""


@pytest.fixture()
def repo(tmp_path):
    r = RepoPath(tmp_path / "repo")
    r.mkdir()
    git(r, "init", "-b", "main")
    put(r, "README.md", "readme\n")
    commit(r, "base", "README.md")
    git(r, "checkout", "-b", "work")
    r.start = git(r, "rev-parse", "HEAD").stdout.strip()  # the commit before the branch's first (like 119cbdb^)
    return r


def merge_main_in(repo, *main_files):
    git(repo, "checkout", "main")
    for rel in main_files:
        put(repo, rel, "from main\n")
    commit(repo, "main moves on", *main_files)
    git(repo, "checkout", "work")
    git(repo, "merge", "--no-ff", "-m", "merge main", "main")


# ---- the diff scope ------------------------------------------------------------------------------------------------------


def test_the_branchs_own_commits_inside_the_zone_are_listed_and_main_side_paths_brought_by_a_merge_are_excluded(repo):
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    merge_main_in(repo, "docs/from-main.md", "src/from-main.py")
    put(repo, ZONE + "b.txt")
    commit(repo, "unit 2", ZONE + "b.txt")
    got = hygiene.scope(repo, repo.start, zone=ZONE)
    assert got["branch_paths"] == [ZONE + "a.txt", ZONE + "b.txt"]
    assert got["outside_zone"] == [] and got["src_paths"] == []
    assert [m["incoming_paths"] for m in got["merges"]] == [["docs/from-main.md", "src/from-main.py"]]
    # the naive diff would have listed them, which is why the merge is excluded
    naive = git(repo, "diff", "--name-only", f"{repo.start}..HEAD").stdout.split()
    assert "docs/from-main.md" in naive and "src/from-main.py" in naive
    assert got["outside_incoming"] == []  # what is outside the zone at HEAD is exactly what main brought


def test_a_branch_commit_outside_the_zone_is_found(repo):
    put(repo, "docs/evil.md")
    commit(repo, "oops", "docs/evil.md")
    got = hygiene.scope(repo, repo.start, zone=ZONE)
    assert got["outside_zone"] == ["docs/evil.md"]


def test_a_src_path_is_found_even_when_the_path_is_also_outside_the_zone(repo):
    put(repo, "src/lib.py")
    commit(repo, "oops", "src/lib.py")
    got = hygiene.scope(repo, repo.start, zone=ZONE)
    assert got["src_paths"] == ["src/lib.py"] and "src/lib.py" in got["outside_zone"]


def test_a_merge_that_smuggles_a_file_in_is_found_by_its_combined_diff(repo):
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    git(repo, "checkout", "main")
    put(repo, "docs/from-main.md", "from main\n")
    commit(repo, "main moves on", "docs/from-main.md")
    git(repo, "checkout", "work")
    git(repo, "merge", "--no-ff", "--no-commit", "main")
    put(repo, "docs/smuggled.md", "not from either parent\n")
    git(repo, "add", "docs/smuggled.md")
    git(repo, "commit", "-m", "merge main (with a smuggled file)")
    got = hygiene.scope(repo, repo.start, zone=ZONE)
    assert "docs/smuggled.md" in got["outside_zone"]
    assert "docs/smuggled.md" in got["outside_incoming"]
    assert "docs/from-main.md" not in got["outside_zone"]


def test_an_uncommitted_or_untracked_path_outside_the_zone_is_found(repo):
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    put(repo, "docs/stray.md")
    put(repo, ZONE + "new.txt")
    got = hygiene.scope(repo, repo.start, zone=ZONE)
    assert got["worktree_outside_zone"] == ["docs/stray.md"]
    assert ZONE + "new.txt" in got["worktree_paths"]


def test_an_unknown_start_commit_is_a_failure_not_a_pass(repo):
    with pytest.raises(hygiene.HygieneError):
        hygiene.scope(repo, "0" * 40, zone=ZONE)


def test_this_branch_touches_only_the_zone_outside_what_main_brought():
    got = hygiene.scope(REPO, hygiene.START, zone=ZONE)
    assert got["outside_zone"] == [], got["outside_zone"]
    assert got["src_paths"] == []
    assert got["outside_incoming"] == []
    assert got["worktree_outside_zone"] == [], got["worktree_outside_zone"]
    assert got["merges"], "the branch merged origin/main: the merge must be listed as excluded, with its incoming paths"


# ---- the scanners ---------------------------------------------------------------------------------------------------------


def hit_kinds(text, name="f.txt"):
    return sorted({h["kind"] for h in hygiene.scan_text(name, text)})


def test_a_clean_text_has_no_hits():
    assert hygiene.scan_text("f.txt", "Lean checked it (route a).\nA path like $SPIKE_DIR/out is fine.\n") == []


@pytest.mark.parametrize(
    "pieces, kind",
    [
        (("see /Us", "ers/someone/project"), "host path"),
        (("at /pri", "vate/", "var/folders/xx"), "host path"),
        (("in /ho", "me/someone/work"), "host path"),
        (("key AK", "IA", "ABCDEFGHIJKLMNOP"), "secret"),
        (("token gh", "p_", "a" * 36), "secret"),
        (("-----BEGIN RSA PRI", "VATE KEY-----"), "secret"),
        (("pass", "word = hunter2",), "secret"),
        (("by Zar", "gham",), "personal name"),
        (("by zar", "gham",), "personal name"),
        (("mail someone", "@", "example.com"), "email address"),
        (("Co-Authored", "-By: someone",), "AI attribution"),
    ],
)
def test_each_forbidden_shape_is_found(pieces, kind):
    assert kind in hit_kinds("".join(pieces) + "\n")


def test_a_hit_names_the_file_line_and_kind_but_never_repeats_the_secret():
    secret = "gh" + "p_" + "b" * 36
    (hit,) = hygiene.scan_text("dir/f.txt", "ok\nline two " + secret + "\n")
    assert hit["file"] == "dir/f.txt" and hit["line"] == 2 and hit["kind"] == "secret"
    assert secret not in str(hit)


def test_a_binary_file_is_skipped_not_crashed_on(tmp_path):
    (tmp_path / "b.bin").write_bytes(b"\x00\x01\xff\xfe")
    assert hygiene.scan_files(tmp_path, ["b.bin"]) == []


def test_scan_files_reads_regular_files_only(tmp_path):
    (tmp_path / "ok.txt").write_text("clean\n")
    os.symlink(tmp_path / "ok.txt", tmp_path / "link.txt")
    hits = hygiene.scan_files(tmp_path, ["ok.txt", "link.txt"])
    assert [h["kind"] for h in hits] == ["symlink in the tree"]


def test_the_delivered_tree_has_no_hits():
    files = hygiene.zone_files(REPO, ZONE)
    assert files, "git lists no file under the spike"
    assert hygiene.scan_files(REPO, files) == []


# ---- docker names ---------------------------------------------------------------------------------------------------------


def test_a_clean_docker_state_has_no_problems():
    assert hygiene.docker_problems(
        containers=["some-other-thing"], images=["glassbox-skeleton:latest", "byoo-surface:disposable"],
        volumes=["glassbox-skeleton-mathlib", "3d5e44769717f60fd3097a464bc07e3baa8196246cd74273e2ed7f49132cfa35"],
    ) == []


def test_a_leftover_spike_container_is_a_problem_in_any_state():
    problems = hygiene.docker_problems(containers=["glassbox-wp23-lean-123", "glassbox-wp23-roundtrip-9-full-compile"], images=[], volumes=[])
    assert len(problems) == 2 and all("container" in p for p in problems)


def test_a_glassbox_image_or_volume_that_is_not_an_excepted_one_is_a_problem():
    problems = hygiene.docker_problems(containers=[], images=["glassbox-wp23-scratch:latest"], volumes=["glassbox-scratch"])
    assert len(problems) == 2
    assert hygiene.docker_problems(containers=[], images=["glassbox-skeleton:latest"], volumes=["glassbox-skeleton-mathlib"]) == []


def test_the_exceptions_are_exactly_the_image_and_the_volume_and_are_listed():
    assert hygiene.EXCEPTIONS == {"images": ("glassbox-skeleton",), "volumes": ("glassbox-skeleton-mathlib",)}


def test_a_docker_run_without_a_glassbox_name_is_a_problem():
    bad = {"x.sh": 'docker run --rm --network none img sh -c true\n'}
    assert hygiene.static_docker_problems(bad)
    named = {"x.sh": 'docker run --rm --name "glassbox-wp23-x-$$" --network none img sh -c true\n'}
    assert hygiene.static_docker_problems(named) == []
    pylist = {"x.py": 'cmd = ["docker", "run", "--rm", "--pull", "never", "--name", name, "-v", v]\nname = f"glassbox-wp23-x-{pid}"\n'}
    assert hygiene.static_docker_problems(pylist) == []


def test_a_docker_object_creation_with_another_name_is_a_problem():
    for line in ("docker volume create scratch", "docker build -t scratch .", "docker tag a b", "docker network create n", "docker commit c d"):
        assert hygiene.static_docker_problems({"x.sh": line + "\n"}), line
    assert hygiene.static_docker_problems({"x.sh": "docker volume create glassbox-scratch\n"}) == []


def test_the_spikes_own_scripts_name_every_container():
    files = hygiene.zone_files(REPO, ZONE)
    texts = {}
    for rel in files:
        if rel.endswith((".sh", ".py")) and "/tests/" not in rel and not rel.endswith(("test_lean.sh", "test_audit.sh", "test_roundtrip.sh", "test_env.sh", "test_reflect.sh")):
            try:
                texts[rel] = (REPO / rel).read_text()
            except (OSError, UnicodeDecodeError):
                pass
    assert hygiene.static_docker_problems(texts) == []
