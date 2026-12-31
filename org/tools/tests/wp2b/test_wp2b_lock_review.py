"""S0/WP2b-U2 review findings, planted: the recorded pid with an all-wrapper chain, a legacy lock directory, absurd time
to live values, leaked temporary files, a leaked descriptor, and the traceback-free exit set (0, 2, 3, 4)."""

import importlib
import json
import os
import shlex
import subprocess
import time
from pathlib import Path

import pytest
from wp2bhelpers import (
    LOCK_NAME,
    alive,
    clean_env,
    common_listing,
    lock,
    make_repo,
    take,
    taken,
)

rl = importlib.import_module(
    "records_lock"
)  # org/tools is on sys.path once wp2bhelpers is imported

# ------------------------------------------------------------------------------------------ 1. the recorded pid


def _fake_chain(monkeypatch, table, parent):
    monkeypatch.setattr(rl, "_proc_info", lambda pid: table.get(pid))
    monkeypatch.setattr(rl.os, "getppid", lambda: parent)


def test_an_all_wrapper_chain_up_to_init_records_no_pid(monkeypatch):
    """`( sh -c "uv run ... take" & )` under launchd or cron: every process in the chain exits as take returns, so
    no pid is usable; recording any of them would only name a dead process. Only the ttl then decides."""
    table = {
        100: (200, ["uv", "run", "python", "records_lock.py"]),
        200: (1, ["sh", "-c", "uv run python records_lock.py take"]),
    }
    _fake_chain(monkeypatch, table, 100)
    assert rl.long_lived_pid() is None


def test_a_chain_cut_short_after_wrappers_records_no_pid(monkeypatch):
    table = {
        100: (200, ["uv", "run"]),
        200: (300, ["sh", "-c", "x"]),
    }  # 300 cannot be read: unknown, so not recorded
    _fake_chain(monkeypatch, table, 100)
    assert rl.long_lived_pid() is None


def test_an_unreadable_direct_parent_falls_back_to_it(monkeypatch):
    _fake_chain(monkeypatch, {}, 100)
    assert rl.long_lived_pid() == 100


def test_a_detached_take_is_not_stale_after_its_wrappers_exit(tmp_path):
    """LIVE: `( sh -c "... take" & )`: the whole chain is gone within moments; the lock must still read live."""
    repo = make_repo(tmp_path)
    tools = Path(rl.__file__).parent
    inner = shlex.join(
        ["uv", "run", "--project", str(tools), "python", str(rl.__file__)]
        + ["take", "--as", "detached", "--ttl", "5"]
    )
    subprocess.run(
        ["sh", "-c", f"( sh -c {shlex.quote(inner)} >/dev/null 2>&1 & )"],
        cwd=str(repo.a),
        env=clean_env() | {"UV_PYTHON_PREFERENCE": "only-managed"},
        check=True,
    )
    deadline = time.monotonic() + 90
    while not repo.lock_file.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert repo.lock_file.exists(), "the detached take never took the lock"
    time.sleep(3)
    doc = json.loads(repo.lock_file.read_text(encoding="utf-8"))
    assert doc["pid"] is None or alive(doc["pid"]), doc
    s = lock(["status"], repo.b)
    assert s.code == 0 and "detached" in s.out and "stale" not in s.out, s.text
    assert take(repo.b, "other").code == 3, "a seconds-old lock is not reclaimed"


def test_the_first_non_wrapper_ancestor_is_still_the_choice(monkeypatch):
    table = {
        100: (200, ["uv", "run"]),
        200: (300, ["zsh", "-c", "x"]),
        300: (1, ["claude"]),
    }
    _fake_chain(monkeypatch, table, 100)
    assert rl.long_lived_pid() == 300


@pytest.mark.parametrize(
    ("argv", "wrapper"),
    [
        (["bash", "-c", "x"], True),
        (["-zsh", "-lc", "x"], True),
        (["bash", "-e", "-c", "x"], True),
        (["sh", "-c", "x"], True),
        (["bash", "build.sh", "-c", "x"], False),
        (["bash", "script.sh"], False),
        (["bash"], False),
        (["bash", "-l"], False),
        (["uv", "run"], True),
        (["zsh", "--", "-c"], False),
        (["bash", "-o", "pipefail", "-c", "x"], True),
        (["bash", "-O", "extglob", "-c", "x"], True),
        (["bash", "--rcfile", "f", "-c", "x"], True),
        (["bash", "--init-file", "f", "-c", "x"], True),
        (["bash", "-o", "pipefail", "build.sh", "-c"], False),
    ],
)
def test_a_shell_is_a_wrapper_only_if_its_own_c_option_comes_first(argv, wrapper):
    assert rl._is_wrapper(argv) is wrapper


# ------------------------------------------------------------------------------------- 2. a legacy lock directory


def test_a_legacy_lock_directory_is_held_by_an_unknown_lock_with_no_traceback(tmp_path):
    repo = make_repo(tmp_path)
    repo.lock_file.mkdir()
    (repo.lock_file / "pid").write_text("1\n", encoding="utf-8")
    t = take(repo.a, "pm-a")
    assert t.code == 3, t.text
    assert "Traceback" not in t.text and "legacy" in t.text.lower(), t.text
    s = lock(["status"], repo.a)
    assert s.code == 0 and "held" in s.out and "legacy" in s.out.lower(), s.text
    assert "Traceback" not in s.text
    r = lock(["release", "--token", "x"], repo.a)
    assert r.code == 4, r.text
    assert "Traceback" not in r.text
    assert repo.lock_file.is_dir() and (repo.lock_file / "pid").exists(), (
        "nothing removed"
    )
    assert take(repo.a, "pm-a", "--ttl", "0.001").code == 3, (
        "a directory is never reclaimed"
    )


# ------------------------------------------------------------------------------------------ 3. absurd time to live


@pytest.mark.parametrize("bad", ["inf", "-inf", "nan", "1e20", "1441"])
def test_an_absurd_ttl_flag_is_a_usage_error_naming_the_flag(tmp_path, bad):
    repo = make_repo(tmp_path)
    for args in (["status", "--ttl", bad], ["take", "--as", "x", "--ttl", bad]):
        res = lock(args, repo.a)
        assert res.code == 2, f"{args}: {res.code}\n{res.text}"
        assert "--ttl" in res.text and "Traceback" not in res.text, res.text
    assert not repo.lock_file.exists()


@pytest.mark.parametrize("bad", [".inf", "1.0e20", "1441", ".nan"])
def test_an_absurd_limit_is_a_configuration_error_naming_the_key(tmp_path, bad):
    repo = make_repo(tmp_path)
    p = repo.a / "ops" / "limits.yaml"
    p.parent.mkdir()
    p.write_text(f"time_boxes:\n  merge_lock_ttl_minutes: {bad}\n", encoding="utf-8")
    for args in (["status"], ["take", "--as", "x"]):
        res = lock(args, repo.a)
        assert res.code == 2, f"{args}: {res.code}\n{res.text}"
        assert "merge_lock_ttl_minutes" in res.text and "Traceback" not in res.text
    assert not repo.lock_file.exists()


def test_the_cap_itself_is_allowed(tmp_path):
    repo = make_repo(tmp_path)
    assert lock(["status", "--ttl", "1440"], repo.a).code == 0


# ------------------------------------------------------------------------------------------ 4. temporary files


def test_a_failed_write_leaves_no_temporary_file_and_a_clean_exit(
    tmp_path, monkeypatch, capsys
):
    repo = make_repo(tmp_path)
    before = common_listing(repo)

    def boom(fd):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(rl.os, "fsync", boom)
    monkeypatch.chdir(repo.a)
    assert rl.main(["take", "--as", "pm-a"]) == 2
    assert "No space" in capsys.readouterr().err
    assert common_listing(repo) == before, "no .tmp- file is left behind"


def test_a_failure_after_the_temporary_file_exists_also_removes_it(
    tmp_path, monkeypatch
):
    repo = make_repo(tmp_path)
    before = common_listing(repo)

    def boom(*a, **k):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(rl, "look", boom)
    repo.lock_file.write_text("held", encoding="utf-8")  # forces the look
    with pytest.raises(RuntimeError):
        rl.attempt(repo.common, repo.a, "pm-a", 10.0)
    repo.lock_file.unlink()
    assert common_listing(repo) == before


def _age(path, hours):
    t = time.time() - hours * 3600
    os.utime(path, (t, t))


def test_take_sweeps_temporary_and_reclaim_files_older_than_an_hour(tmp_path):
    repo = make_repo(tmp_path)
    old = [
        repo.common / f"{LOCK_NAME}.tmp-1-aaaa",
        repo.common / f"{LOCK_NAME}.reclaim-1-bbbb",
    ]
    young = repo.common / f"{LOCK_NAME}.tmp-2-cccc"
    other = repo.common / "unrelated-file"
    for p in [*old, young, other]:
        p.write_text("x", encoding="utf-8")
    for p in old:
        _age(p, 2)
    _age(other, 2)
    taken(take(repo.a, "pm-a"))
    assert not any(p.exists() for p in old), "old debris is swept"
    assert young.exists(), "a young temporary file may be a take in progress"
    assert other.exists(), "only the tool's own names are swept"


# ------------------------------------------------------------------------------------------ 6. descriptor, 7. docs


def test_look_closes_its_descriptor_if_fdopen_fails(tmp_path, monkeypatch):
    p = tmp_path / "f"
    p.write_text("x", encoding="utf-8")
    opened = []
    real_open = os.open

    def spy(path, flags, *a, **k):
        fd = real_open(path, flags, *a, **k)
        opened.append(fd)
        return fd

    def boom(*a, **k):
        raise OSError("fdopen failed")

    monkeypatch.setattr(rl.os, "open", spy)
    monkeypatch.setattr(rl.os, "fdopen", boom)
    with pytest.raises(OSError):
        rl.look(p)
    with pytest.raises(OSError):
        os.fstat(opened[0])  # closed


def test_the_docstring_states_the_exit_set_and_the_lack_of_renewal():
    doc = rl.__doc__.lower()
    assert "traceback" in doc and "renew" in doc
