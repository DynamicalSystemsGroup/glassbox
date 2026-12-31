"""S0/WP2b-R2: the lock is one file under the git common directory; release, status and the exit statuses."""

import json
import os
from datetime import timedelta

import pytest
from wp2bhelpers import (
    LOCK_KEYS,
    LOCK_NAME,
    PENDING_LOCK,
    common_listing,
    git,
    lock,
    make_repo,
    parse_utc,
    plant_lock,
    put_limits,
    release,
    status,
    take,
    taken,
)

pytestmark = PENDING_LOCK


def test_the_lock_is_one_file_in_the_common_git_directory_and_dirties_no_checkout(
    tmp_path,
):
    repo = make_repo(tmp_path)
    heads = {t: git(t, "rev-parse", "HEAD") for t in repo.trees}
    before = common_listing(repo)
    taken(take(repo.a, "pm-a"))
    common = git(repo.a, "rev-parse", "--path-format=absolute", "--git-common-dir")
    assert (repo.main / ".git") == repo.common and common == str(repo.common)
    assert (repo.common / LOCK_NAME).is_file()
    assert sorted(set(common_listing(repo)) - set(before)) == [LOCK_NAME]
    found = [p for p in tmp_path.resolve().rglob(f"{LOCK_NAME}*")]
    assert found == [repo.common / LOCK_NAME], f"the lock is one file, found {found}"
    for t in repo.trees:
        assert git(t, "status", "--porcelain") == "", f"{t.name} is dirty after take"
        assert git(t, "rev-parse", "HEAD") == heads[t], (
            "the lock never touches git history"
        )
    assert not any((repo.common / "worktrees").rglob(f"{LOCK_NAME}*")), (
        "not in a linked worktree's own git directory"
    )


def test_status_from_every_worktree_shows_the_same_holder(tmp_path):
    repo = make_repo(tmp_path)
    for t in repo.trees:
        s = status(t)
        assert s.code == 0 and "free" in s.out, f"free lock, from {t.name}: {s.text}"
        assert "pm-a" not in s.out
    doc = taken(take(repo.a, "pm-a"))
    for t in repo.trees:
        s = status(t)
        assert s.code == 0, s.text
        assert "pm-a" in s.out, f"status from {t.name} must name the holder:\n{s.text}"
        assert repo.a.name in s.out, "and the holder's worktree"
        assert doc["acquired_at"] in s.out, "and when it took it"
        assert "free" not in s.out


def test_status_changes_nothing(tmp_path):
    repo = make_repo(tmp_path)
    before = common_listing(repo)
    status(repo.a)
    assert common_listing(repo) == before, "status on a free lock creates nothing"
    taken(take(repo.a, "pm-a"))
    st = repo.lock_file.stat()
    raw = repo.lock_file.read_bytes()
    for t in repo.trees:
        assert status(t).code == 0
    now = repo.lock_file.stat()
    assert repo.lock_file.read_bytes() == raw
    assert (now.st_mtime_ns, now.st_ino) == (st.st_mtime_ns, st.st_ino)


def test_status_does_not_reclaim_a_stale_lock(tmp_path):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="old-pm", age_minutes=60)
    raw = repo.lock_file.read_bytes()
    s = status(repo.a)
    assert s.code == 0 and "old-pm" in s.out, s.text
    assert repo.lock_file.read_bytes() == raw, (
        "status never changes anything, stale or not"
    )


def test_release_with_a_wrong_token_refuses_with_4_and_leaves_the_file(tmp_path):
    repo = make_repo(tmp_path)
    taken(take(repo.a, "pm-a"))
    raw = repo.lock_file.read_bytes()
    res = release(repo.b, "not-the-token")
    assert res.code == 4, f"expected 4, got {res.code}:\n{res.text}"
    assert repo.lock_file.read_bytes() == raw
    assert take(repo.b, "pm-b").code == 3, "the lock is still held"


def test_release_with_the_right_token_frees_it_and_a_second_take_succeeds(tmp_path):
    repo = make_repo(tmp_path)
    first = taken(take(repo.a, "pm-a"))
    res = release(repo.a, first["token"])
    assert res.code == 0, res.text
    assert not repo.lock_file.exists()
    assert "free" in status(repo.b).out
    second = taken(take(repo.b, "pm-b"))
    assert second["holder"] == "pm-b" and second["token"] != first["token"]


def test_the_token_is_the_credential_so_any_worktree_may_release_with_it(tmp_path):
    repo = make_repo(tmp_path)
    first = taken(take(repo.a, "pm-a"))
    assert release(repo.main, first["token"]).code == 0
    assert not repo.lock_file.exists()


def test_release_when_nothing_is_held_exits_0_and_says_so(tmp_path):
    repo = make_repo(tmp_path)
    res = release(repo.a, "whatever")
    assert res.code == 0, res.text
    assert res.text.strip(), "release of a free lock is noted, not silent"
    assert not repo.lock_file.exists()


def test_release_twice_is_harmless_the_second_time(tmp_path):
    repo = make_repo(tmp_path)
    first = taken(take(repo.a, "pm-a"))
    assert release(repo.a, first["token"]).code == 0
    assert release(repo.a, first["token"]).code == 0


def test_a_released_token_cannot_release_someone_elses_later_lock(tmp_path):
    repo = make_repo(tmp_path)
    first = taken(take(repo.a, "pm-a"))
    release(repo.a, first["token"])
    taken(take(repo.b, "pm-b"))
    assert release(repo.a, first["token"]).code == 4
    assert repo.lock_file.exists()


def test_tokens_are_unique_per_take(tmp_path):
    repo = make_repo(tmp_path)
    seen = set()
    for _ in range(5):
        d = taken(take(repo.a, "pm-a"))
        seen.add(d["token"])
        assert release(repo.a, d["token"]).code == 0
    assert len(seen) == 5


def test_take_prints_the_whole_record_and_the_lock_file_holds_the_same(tmp_path):
    import socket

    repo = make_repo(tmp_path)
    d = taken(take(repo.b, "pm-b"))
    assert set(d) >= LOCK_KEYS
    assert d["holder"] == "pm-b"
    assert d["host"] == socket.gethostname()
    assert os.path.realpath(d["worktree"]) == str(repo.b)
    assert d["token"] and isinstance(d["pid"], int)
    assert json.loads(repo.lock_file.read_text(encoding="utf-8")) == d
    # the default time to live is ten minutes
    span = parse_utc(d["expires_at"]) - parse_utc(d["acquired_at"])
    assert span == timedelta(minutes=10), span


def test_expires_at_follows_the_limit_and_the_flag(tmp_path):
    repo = make_repo(tmp_path)
    put_limits(repo.a, 7)
    d = taken(take(repo.a, "pm-a"))
    assert parse_utc(d["expires_at"]) - parse_utc(d["acquired_at"]) == timedelta(
        minutes=7
    )
    release(repo.a, d["token"])
    d = taken(take(repo.a, "pm-a", "--ttl", "3"))
    assert parse_utc(d["expires_at"]) - parse_utc(d["acquired_at"]) == timedelta(
        minutes=3
    )


def test_the_worktree_is_found_from_a_subdirectory(tmp_path):
    repo = make_repo(tmp_path)
    sub = repo.a / "deep" / "er"
    sub.mkdir(parents=True)
    d = taken(take(sub, "pm-a"))
    assert os.path.realpath(d["worktree"]) == str(repo.a)


def test_take_never_runs_git_beyond_reading_and_writes_only_the_lock(tmp_path):
    repo = make_repo(tmp_path)
    before = common_listing(repo)
    refs, branches = git(repo.main, "for-each-ref"), git(repo.main, "branch", "-a")
    d = taken(take(repo.a, "pm-a"))
    release(repo.a, d["token"])
    assert common_listing(repo) == before, (
        "after release the git directory is as it was"
    )
    assert git(repo.main, "for-each-ref") == refs
    assert git(repo.main, "branch", "-a") == branches
    assert git(repo.a, "status", "--porcelain") == ""


# ---- exit status 2: usage or configuration -------------------------------------------------------------------------


def test_take_without_a_name_is_a_usage_error(tmp_path):
    repo = make_repo(tmp_path)
    res = lock(["take"], repo.a)
    assert res.code == 2, res.text
    assert not repo.lock_file.exists()


def test_release_without_a_token_is_a_usage_error(tmp_path):
    repo = make_repo(tmp_path)
    taken(take(repo.a, "pm-a"))
    res = lock(["release"], repo.a)
    assert res.code == 2, res.text
    assert repo.lock_file.exists()


def test_an_unknown_subcommand_is_a_usage_error(tmp_path):
    repo = make_repo(tmp_path)
    assert lock(["steal"], repo.a).code == 2
    assert lock([], repo.a).code == 2


@pytest.mark.parametrize("bad", ["abc"])
def test_a_bad_ttl_is_a_usage_error_and_takes_nothing(tmp_path, bad):
    repo = make_repo(tmp_path)
    res = take(repo.a, "pm-a", "--ttl", bad)
    assert res.code == 2, f"--ttl {bad}: {res.code}\n{res.text}"
    assert not repo.lock_file.exists()


def test_outside_a_git_repository_is_a_configuration_error(tmp_path):
    plain = tmp_path / "not-a-repo"
    plain.mkdir()
    for args in (["status"], ["take", "--as", "pm"], ["release", "--token", "t"]):
        res = lock(args, plain)
        assert res.code == 2, f"{args}: {res.code}\n{res.text}"
        assert res.text.strip(), "and it says why"
