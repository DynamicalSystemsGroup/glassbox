"""Tests never touch the real per-user directory (S0/WP22-R5, R6).

The lock helper keeps its wait measure in the per-user directory beside the watchdog's spool, and finds it by the spool's
own setting, `GLASSBOX_SPOOL_DIR` (the measure file is in its parent). Every test gets that setting pointed at a fresh
temporary place, and the child processes the tests start inherit it, so no test, whatever it takes the lock from, writes
`~/.glassbox/lock-waits.jsonl`. A test that wants another place sets the variable itself (`monkeypatch.setenv`).
"""

import pytest


@pytest.fixture(autouse=True)
def _no_ambient_bytecode_variable(monkeypatch):
    """A shell that sets PYTHONDONTWRITEBYTECODE=1 must not decide a test's result (S0/WP24-R9 (b)): remove it for the
    test and for the processes the test starts."""
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)


@pytest.fixture(autouse=True)
def _user_directory_in_a_temporary_place(tmp_path_factory, monkeypatch):
    base = tmp_path_factory.mktemp("user-dir")
    monkeypatch.setenv("GLASSBOX_SPOOL_DIR", str(base / "spool"))
    return base
