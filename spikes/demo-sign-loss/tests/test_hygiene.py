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
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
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
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
    assert got["outside_zone"] == ["docs/evil.md"]


def test_a_src_path_is_found_even_when_the_path_is_also_outside_the_zone(repo):
    put(repo, "src/lib.py")
    commit(repo, "oops", "src/lib.py")
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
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
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
    assert "docs/smuggled.md" in got["outside_zone"]
    assert "docs/smuggled.md" in got["outside_incoming"]
    assert "docs/from-main.md" not in got["outside_zone"]


def test_a_merge_of_a_side_branch_that_is_not_main_is_found_even_though_its_combined_diff_is_empty(repo):
    """The review's plant: a side branch adds src/evil.py and is merged --no-ff. The merge is clean, so the combined diff is empty and
    HEAD equals the second parent outside the zone; only the check that the second parent is in main finds it."""
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    git(repo, "checkout", "-b", "side")
    put(repo, "src/evil.py", "bad\n")
    commit(repo, "side", "src/evil.py")
    git(repo, "checkout", "work")
    git(repo, "merge", "--no-ff", "-m", "merge side", "side")
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
    assert [m["merge"][:7] for m in got["foreign_merges"]] == [got["merges"][0]["merge"][:7]]
    problems = hygiene.scope_problems(got)
    assert problems and any("not in main" in p for p in problems)


def test_a_merge_of_main_itself_is_not_foreign(repo):
    merge_main_in(repo, "docs/from-main.md")
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
    assert got["foreign_merges"] == [] and hygiene.scope_problems(got) == []


def test_a_merge_of_an_old_main_commit_is_still_main(repo):
    git(repo, "checkout", "main")
    put(repo, "docs/one.md")
    commit(repo, "one", "docs/one.md")
    old = git(repo, "rev-parse", "HEAD").stdout.strip()
    put(repo, "docs/two.md")
    commit(repo, "two", "docs/two.md")
    git(repo, "checkout", "work")
    git(repo, "merge", "--no-ff", "-m", "merge an old main commit", old)
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
    assert got["foreign_merges"] == []


def test_a_missing_main_ref_is_a_failure_not_a_pass(repo):
    with pytest.raises(hygiene.HygieneError):
        hygiene.scope(repo, repo.start, zone=ZONE, main_ref="origin/does-not-exist")


def test_scope_problems_names_each_kind_of_finding(repo):
    put(repo, "src/x.py")
    commit(repo, "oops", "src/x.py")
    problems = hygiene.scope_problems(hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main"))
    assert any("outside" in p for p in problems) and any("src/" in p for p in problems)


def test_a_zone_given_without_its_slash_does_not_accept_a_sibling_directory(repo):
    put(repo, "spikes/demo-sign-loss-x/a.txt")
    put(repo, "spikes/demo-sign-loss/b.txt")
    commit(repo, "sibling", "spikes/demo-sign-loss-x/a.txt", "spikes/demo-sign-loss/b.txt")
    got = hygiene.scope(repo, repo.start, zone="spikes/demo-sign-loss", main_ref="main")
    assert got["outside_zone"] == ["spikes/demo-sign-loss-x/a.txt"]


def test_an_uncommitted_or_untracked_path_outside_the_zone_is_found(repo):
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    put(repo, "docs/stray.md")
    put(repo, ZONE + "new.txt")
    got = hygiene.scope(repo, repo.start, zone=ZONE, main_ref="main")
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
        (("Gener", "ated with a tool",), "AI attribution"),
        (("Gener", "ated by Cl", "aude",), "AI attribution"),
        (("at C:", "\\Us", "ers\\someone\\x",), "host path"),
        (("at c:", "/Us", "ers/someone/x",), "host path"),
        (("in /ro", "ot/work",), "host path"),
        (("tok", "en = abcd1234efgh",), "secret"),
        (("sec", "ret = abcd1234efgh",), "secret"),
        (("API_", "KEY: abcd1234",), "secret"),
    ],
)
def test_each_forbidden_shape_is_found(pieces, kind):
    assert kind in hit_kinds("".join(pieces) + "\n")


@pytest.mark.parametrize(
    "pieces",
    [
        ("pass", "word=correcthorsebattery"),
        ("API_", "KEY=abcdefghijklmnop"),
        ("tok", "en: abcdefghijkl"),
        ("GITHUB_TO", "KEN=abcdefghijklmnop"),
        ("sec", "ret: abcdefghijkl   # a comment"),
        ("pass", "wd = abcdefghijkl"),
    ],
)
def test_an_unquoted_digit_free_secret_value_of_twelve_or_more_characters_is_a_hit(pieces):
    assert "secret" in hit_kinds("".join(pieces) + "\n")


@pytest.mark.parametrize(
    "pieces",
    [
        ("sec", 'ret = tmp_path / "x"'),
        ("tok", "en = make_token(user)"),
        ("pass", "word = some long words here"),
        ("tok", "en: abcdefghijkl + 1"),
        ("API_", "KEY=abcdefghijk"),  # eleven characters
        ("tok", "en = self.token_value_abcdef"),
        ("sec", "ret = abcdefghijklmnop(x)"),
        ("tok", "en = abcdefghijklmnop or None"),
        ("tok", "en_count = 3"),
    ],
)
def test_code_and_short_or_compound_values_are_not_secret_hits(pieces):
    assert "secret" not in hit_kinds("".join(pieces) + "\n")


def test_ordinary_words_near_the_new_patterns_are_not_hits():
    for line in ("the file is generated by the compiler", "a root/ directory", "tokens are counted", "the token count", "a secretary", "C is a language"):
        assert hygiene.scan_text("f.txt", line + "\n") == [], line


def test_the_commit_messages_of_the_range_are_scanned(repo):
    put(repo, ZONE + "a.txt")
    commit(repo, "a clean message", ZONE + "a.txt")
    assert hygiene.scan_commit_messages(repo, repo.start) == []
    put(repo, ZONE + "b.txt")
    commit(repo, "unit two\n\nCo-Authored" + "-By: someone <someone@example.invalid>", ZONE + "b.txt")
    put(repo, ZONE + "c.txt")
    commit(repo, "unit three\n\nGener" + "ated with a tool", ZONE + "c.txt")
    hits = hygiene.scan_commit_messages(repo, repo.start)
    assert sorted(h["kind"] for h in hits) == ["AI attribution", "AI attribution"]
    assert all(h["file"].startswith("commit ") for h in hits)


def test_a_message_of_a_commit_that_came_in_from_main_is_not_ours_to_scan(repo):
    git(repo, "checkout", "main")
    put(repo, "docs/m.md")
    commit(repo, "main commit\n\nCo-Authored" + "-By: someone", "docs/m.md")
    git(repo, "checkout", "work")
    git(repo, "merge", "--no-ff", "-m", "merge main", "main")
    assert hygiene.scan_commit_messages(repo, repo.start) == []


def test_the_delivered_commit_messages_have_no_hits():
    assert hygiene.scan_commit_messages(REPO, hygiene.START) == []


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


@pytest.mark.parametrize(
    "line",
    [
        "docker run -d --name other-thing alpine",
        "docker run -d alpine sh",
        "docker run -it alpine sh",
        "docker run alpine true",
        "docker run --rm alpine true",  # --rm but no glassbox- name
        "docker run --name glassbox-wp23-x alpine true",  # a glassbox- name but no --rm
        "docker run -d --rm --name other-thing alpine",
        "docker  run  --rm img",
    ],
)
def test_every_form_of_docker_run_must_carry_rm_and_a_glassbox_name(line):
    assert hygiene.static_docker_problems({"x.sh": line + "\n"}), line


@pytest.mark.parametrize("line", ["docker run --rm --name=evil img true", "docker run --rm --name=other-glassbox img true", "docker run --name=glassbox-x img true"])
def test_the_equals_form_of_the_name_option_is_checked_too(line):
    assert hygiene.static_docker_problems({"x.sh": line + "\n"}), line


def test_the_equals_form_of_a_glassbox_name_passes():
    assert hygiene.static_docker_problems({"x.sh": "docker run --rm --name=glassbox-x img true\n"}) == []


def test_main_fails_the_merge_ancestry_line_on_a_foreign_merge(repo, capsys):
    """The CLI's own line, not just `scope`: a planted repository with a merged side branch must print FAIL for it."""
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    git(repo, "checkout", "-b", "side")
    put(repo, "src/evil.py", "bad\n")
    commit(repo, "side", "src/evil.py")
    git(repo, "checkout", "work")
    git(repo, "merge", "--no-ff", "-m", "merge side", "side")
    rc = hygiene.main([], repo=repo, start=repo.start, main_ref="main")
    lines = capsys.readouterr().out.splitlines()
    (line,) = [ln for ln in lines if "second parent is in" in ln]
    assert line.startswith("FAIL"), line
    assert rc == 1


def test_main_passes_the_merge_ancestry_line_on_a_merge_of_main(repo, capsys):
    put(repo, ZONE + "a.txt")
    commit(repo, "unit", ZONE + "a.txt")
    merge_main_in(repo, "docs/from-main.md")
    hygiene.main([], repo=repo, start=repo.start, main_ref="main")
    (line,) = [ln for ln in capsys.readouterr().out.splitlines() if "second parent is in" in ln]
    assert line.startswith("PASS"), line


@pytest.mark.parametrize(
    "line",
    [
        'docker run --rm --name glassbox-wp23-x img true',
        'docker run -d --rm --name "glassbox-wp23-x-$$" img true',
        'docker run -it --rm --name glassbox-wp23-x img sh',
    ],
)
def test_a_docker_run_with_rm_and_a_glassbox_name_passes_in_any_option_order(line):
    assert hygiene.static_docker_problems({"x.sh": line + "\n"}) == [], line


@pytest.mark.parametrize("line", ["docker compose up -d", "docker-compose up", "docker  compose run x", "docker compose -f x.yml down"])
def test_docker_compose_is_refused_in_both_spellings(line):
    assert hygiene.static_docker_problems({"x.sh": line + "\n"}), line


def test_prose_about_docker_run_in_a_comment_is_not_a_command():
    assert hygiene.static_docker_problems({"x.sh": "# a docker run exited 137 is no result\n"}) == []


def test_a_docker_object_creation_with_another_name_is_a_problem():
    for line in ("docker volume create scratch", "docker build -t scratch .", "docker tag a b", "docker network create n", "docker commit c d"):
        assert hygiene.static_docker_problems({"x.sh": line + "\n"}), line
    assert hygiene.static_docker_problems({"x.sh": "docker volume create glassbox-scratch\n"}) == []


def test_the_spikes_own_scripts_name_every_container():
    files = hygiene.zone_files(REPO, ZONE)
    texts = {}
    for rel in files:
        if rel.endswith((".sh", ".py")) and "/tests/" not in rel and not rel.endswith("failures/hygiene.py") and not rel.endswith(("test_lean.sh", "test_audit.sh", "test_roundtrip.sh", "test_env.sh", "test_reflect.sh")):
            try:
                texts[rel] = (REPO / rel).read_text()
            except (OSError, UnicodeDecodeError):
                pass
    assert hygiene.static_docker_problems(texts) == []
