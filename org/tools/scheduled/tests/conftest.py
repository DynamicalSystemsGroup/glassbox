"""Fixtures for the scheduled jobs' tests: temp git repos standing in for the records, a stub notifier, no real home."""

import glob
import importlib.util
import json
import os
import stat
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
SCHEDULED = HERE.parent
REPO = SCHEDULED.parents[2]
WATCHDOG = SCHEDULED / "watchdog.py"
NOW = datetime(2027, 1, 10, 12, 0, 0, tzinfo=UTC)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def load_watchdog():
    spec = importlib.util.spec_from_file_location("glassbox_watchdog", WATCHDOG)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["glassbox_watchdog"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def hermetic_env(monkeypatch, tmp_path):
    """No real home, no user git config, no real notifier."""
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    # a shell's PYTHONDONTWRITEBYTECODE=1 must not decide a result (S0/WP24-R9 (b)), here or in a child process
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(k, raising=False)


def write_fake_gh(bindir, runs=(), *, raw=None, code=0, err="", hang=False):
    """A stub `gh` in `bindir`: it logs `<cwd>|<args>` to gh.calls there and prints `runs` (a list of run dicts) or `raw`.

    It never touches the network. `code` is its exit status, `err` what it prints on stderr, `hang` makes it sleep."""
    bindir = Path(bindir)
    bindir.mkdir(parents=True, exist_ok=True)
    (bindir / "gh.out").write_text(raw if raw is not None else json.dumps(list(runs)))
    (bindir / "gh.err").write_text(err)
    script = bindir / "gh"
    script.write_text(
        "#!/bin/sh\n"
        f'printf "%s|%s\\n" "$PWD" "$*" >> "{bindir}/gh.calls"\n'
        + ("exec sleep 30\n" if hang else "")
        + f'cat "{bindir}/gh.out"\ncat "{bindir}/gh.err" >&2\nexit {code}\n'
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return script


def ci_run(run_id, sha, conclusion, updated, status="completed"):
    """One entry of `gh run list --json ...`: `updated` is a datetime."""
    return {
        "databaseId": run_id,
        "headSha": sha,
        "status": status,
        "conclusion": conclusion,
        "createdAt": iso(updated - timedelta(minutes=8)),
        "updatedAt": iso(updated),
    }


@pytest.fixture(autouse=True)
def fake_gh_on_path(monkeypatch, tmp_path):
    """Every test sees a stub `gh` that reports one green run first on PATH: no test reaches the network or the real CI."""
    bindir = tmp_path / "wp24u4-bin"
    write_fake_gh(bindir, [ci_run(1, "a" * 40, "success", NOW - timedelta(hours=5))])
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    return bindir


@pytest.fixture
def wd():
    return load_watchdog()


def real_limits():
    return yaml.safe_load((REPO / "ops" / "limits.yaml").read_text())


def validator(schema_name):
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    schemas = {}
    reg = Registry()
    for f in glob.glob(str(REPO / "org" / "schemas" / "*.yaml")):
        with open(f) as fh:
            d = yaml.safe_load(fh)
        schemas[os.path.basename(f)] = d
        reg = reg.with_resource(
            os.path.basename(f), Resource.from_contents(d, DRAFT202012)
        )
    return Draft202012Validator(schemas[schema_name], registry=reg)


class Fx:
    """A scratch records repository on branch dev, with a stub notifier and a heartbeat file outside it."""

    def __init__(self, tmp_path, wd):
        self.wd = wd
        self.tmp = tmp_path
        self.root = tmp_path / "records"
        self.state = tmp_path / "state" / "watchdog-last-run"
        self.notify_log = tmp_path / "notified.log"
        self.stub = tmp_path / "notify-stub.sh"
        self.stub.write_text(
            '#!/bin/sh\nprintf "%s|%s\\n" "$1" "$2" >> "' + str(self.notify_log) + '"\n'
        )
        self.stub.chmod(self.stub.stat().st_mode | stat.S_IXUSR)
        self.limits = real_limits()
        self.env = dict(os.environ)
        (self.root / "ops" / "inbox").mkdir(parents=True)
        (self.root / "ops" / "logs").mkdir(parents=True)
        self.write_limits()
        (self.root / "ops" / "inbox" / "ACE.yaml").write_text("owner: ACE\nitems: []\n")
        (self.root / "ops" / "inbox" / "chief-engineer.yaml").write_text(
            "# fixture\nowner: chief-engineer\nitems: []\n"
        )
        for n in ("worklog", "alarms", "register", "channel"):
            (self.root / "ops" / "logs" / (n + ".jsonl")).write_text("")
        self.git("init", "-q", "-b", "dev")
        self.commit("fixture: initial", hours_ago=48, author="gate-pm")

    # git ---------------------------------------------------------------
    def git(self, *args, cwd=None, check=True, env=None):
        r = subprocess.run(
            ["git", *args],
            cwd=cwd or self.root,
            capture_output=True,
            text=True,
            env=env or self.env,
            check=False,
        )
        if check and r.returncode != 0:
            raise AssertionError(f"git {args} failed: {r.stderr}")
        return r.stdout.strip()

    def commit(self, msg, hours_ago=0.0, author="agent", now=NOW):
        when = iso(now - timedelta(hours=hours_ago))
        env = dict(self.env, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        self.git("add", "-A", env=env)
        self.git(
            "-c",
            "user.name=" + author,
            "-c",
            f"user.email={author}@example.invalid",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            msg,
            env=env,
        )

    def count(self, ref="HEAD", cwd=None):
        return int(self.git("rev-list", "--count", ref, cwd=cwd))

    def porcelain(self, cwd=None):
        return self.git("status", "--porcelain", cwd=cwd)

    # records -----------------------------------------------------------
    def write_limits(self, **overrides):
        """overrides: 'gates.moving_hours' = 1/6 and so on."""
        for dotted, v in overrides.items():
            a, b = dotted.split(".")
            self.limits[a][b] = v
        (self.root / "ops" / "limits.yaml").write_text(
            yaml.safe_dump(self.limits, sort_keys=False)
        )

    def jsonl(self, name, rec):
        with open(self.root / "ops" / "logs" / (name + ".jsonl"), "a") as f:
            f.write(json.dumps(rec) + "\n")

    def ace_items(self, items, stamp=None):
        doc = {"owner": "ACE"}
        if stamp:
            doc["gate_pm_stamp"] = stamp
        doc["items"] = items
        (self.root / "ops" / "inbox" / "ACE.yaml").write_text(
            yaml.safe_dump(doc, sort_keys=False)
        )

    def ace(self):
        return yaml.safe_load((self.root / "ops" / "inbox" / "ACE.yaml").read_text())

    def ce(self):
        return yaml.safe_load(
            (self.root / "ops" / "inbox" / "chief-engineer.yaml").read_text()
        )

    @property
    def spool(self):
        """The spool beside the heartbeat, the default place (S0/WP22-R3)."""
        return self.state.parent / "spool"

    def requests(self, kind=None):
        """The queued requests (parsed), oldest first by name."""
        out = []
        for p in sorted(self.spool.glob("*.json")) if self.spool.is_dir() else []:
            doc = json.loads(p.read_text())
            if kind is None or doc["kind"] == kind:
                out.append(doc)
        return out

    def drained(self):
        """(chief engineer's inbox, ACE's inbox) as a drain of the spool would leave them, on a copy; the spool is kept."""
        import contextlib
        import io
        import shutil

        d = self.tmp / "drained"
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.root / "ops" / "inbox", d / "ops" / "inbox")
        with contextlib.redirect_stdout(io.StringIO()):
            rc = self.wd.main(
                ["--drain-spool", "--root", str(d), "--spool-dir", str(self.spool)]
            )
        assert rc == 0
        inbox = d / "ops" / "inbox"
        return (
            yaml.safe_load((inbox / "chief-engineer.yaml").read_text()),
            yaml.safe_load((inbox / "ACE.yaml").read_text()),
        )

    def ce_items(self, check=None):
        items = self.drained()[0]["items"] or []
        if check:
            items = [i for i in items if "watchdog:" + check in i.get("refs", [])]
        return items

    def ace_item(
        self,
        n,
        hours_old,
        pile,
        state="open",
        refs=None,
        text="x",
        kind="other",
        now=NOW,
    ):
        return {
            "id": f"IN-ACE-{n}",
            "ts": iso(now - timedelta(hours=hours_old)),
            "source": "S0",
            "kind": kind,
            "text": text,
            "refs": refs or [],
            "pile": pile,
            "state": state,
        }

    def alarm(self, aid, hours_old, scope="S1", now=NOW, state="open", closes=None):
        rec = {
            "ts": iso(now - timedelta(hours=hours_old)),
            "id": aid,
            "raised_by": "S1",
            "scope": scope,
            "text": "fixture alarm",
            "state": state,
        }
        if state == "open":
            rec["trigger"] = "dev-red"
        if closes:
            rec["closes"] = closes
        self.jsonl("alarms", rec)

    def moving(self, hours_ago=0.2, author="agent"):
        """Someone other than the gate PM commits, so that work is moving."""
        with open(self.root / "ops" / "logs" / "channel.jsonl", "a") as f:
            f.write(
                json.dumps(
                    {
                        "ts": iso(
                            NOW - timedelta(hours=hours_ago)
                        ),  # a readable ts: an unreadable one is counted (U11)
                        "from": "S1",
                        "to": "all",
                        "topic": "other",
                        "text": f"t{hours_ago}",
                    }
                )
                + "\n"
            )
        self.commit("S1/records: standup", hours_ago=hours_ago, author=author)

    def stamp(self, hours_ago, author="gate-pm"):
        self.ace_items([], stamp=iso(NOW - timedelta(hours=hours_ago)))
        self.commit("S0/records: gate pm stamp", hours_ago=hours_ago, author=author)

    # running -----------------------------------------------------------
    def argv(self, now=NOW, extra=()):
        return [
            "--root",
            str(self.root),
            "--limits",
            str(self.root / "ops" / "limits.yaml"),
            "--state-file",
            str(self.state),
            "--notify-cmd",
            str(self.stub),
            "--now",
            iso(now),
            *extra,
        ]

    def run(self, now=NOW, extra=()):
        return self.wd.main(self.argv(now, extra))

    def notified(self):
        return (
            self.notify_log.read_text().splitlines() if self.notify_log.exists() else []
        )


@pytest.fixture
def fx(tmp_path, wd):
    return Fx(tmp_path, wd)
