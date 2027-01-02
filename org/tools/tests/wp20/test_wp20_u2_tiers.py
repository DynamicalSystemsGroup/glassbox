"""S0/WP20-R2, R3 and R4's summary line (unit U2): the merge gate's test tiers.

Two kinds of test. The functions of `org/tools/merge_gate.py` that read, validate and apply the tier map
(`load_map`, `classify`, `checks_for_tier`, `with_workers`, `diff_paths`) are called in process. The gate itself runs
as a subprocess on a throwaway repository (a bare origin, a clone, unit branches), with `--checks-file` naming stub
checks that record their own run: the five real checks are never run here, and neither the real repository nor its
merge lock is touched. The remote's `ops/limits.yaml` carries the tier map under test.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
for extra in (TOOLS, TOOLS / "tests" / "wp2b"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

import merge_gate as mg
from wp2bhelpers import (
    LOCK_NAME,
    Repo,
    Result,
    clean_env,
    git,
    need,
    plant_lock,
)

MG = TOOLS / "merge_gate.py"
MSG = "S0/WP20-U2: test the tiers"
NAMES = ["ruff-check", "ruff-format", "pytest", "scheduled-pytest", "records-check"]
REAL_NAMES = [c["name"] for c in mg.CHECKS]
RECORDS_CHECKS = ["ruff-check", "ruff-format", "records-check"]
SCHEDULED_CHECKS = [*RECORDS_CHECKS, "scheduled-pytest"]
RECORDS_PATHS = [
    "ops/logs/",
    "ops/inbox/",
    "ops/briefs/",
    "ops/trades/",
    "ops/records/",
    "ops/work-packages/",
]
SCHEDULED_PATHS = ["org/tools/scheduled/"]
FULL_PATHS = [
    "ops/work-packages/S0/WP2a-scope-of-work.md",
    "org/tools/scheduled/watchdog.py",
]
DRAIN_STUB = """\
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[sys.argv.index("--root") + 1])
plan = root.parent / "drain.json"
cfg = json.loads(plan.read_text()) if plan.exists() else {}
for rel, text in cfg.get("write", {}).items():
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)
if cfg.get("fail"):
    sys.exit(3)
print(json.dumps({"changed": list(cfg.get("write", {})), "rejected": [], "left": [],
                  "author": "wd", "email": "wd@example.invalid", "applied": [],
                  "spool_dir": str(root.parent / "spool")}))
"""
SUMMARY = re.compile(
    r"^merge-gate: tier=(none|records|scheduled|full) wait=(\d+(?:\.\d+)?) hold=(\d+(?:\.\d+)?) exit=(\d+)$"
)


def tier_block(records=None, scheduled=None, full=None, workers=1, names=NAMES):
    """The `testing` block with the tiers as the ACE will have them (U3's paths), each part replaceable."""
    return {
        "unit_review": "touched",
        "merge_gate_tiers": {
            "records": {
                "paths": list(RECORDS_PATHS if records is None else records),
                "checks": list(RECORDS_CHECKS),
            },
            "scheduled": {
                "paths": list(SCHEDULED_PATHS if scheduled is None else scheduled),
                "checks": list(SCHEDULED_CHECKS),
            },
            "full": {
                "paths": list(FULL_PATHS if full is None else full),
                "checks": list(names),
            },
        },
        "merge_gate_pytest_workers": workers,
    }


def limits(mutate=None, **kw):
    doc = {"concurrency": {"agents_per_subsystem": 1}, "testing": tier_block(**kw)}
    if mutate:
        mutate(doc)
    return yaml.safe_dump(doc, sort_keys=False)


def unreadable_maps():
    return {
        # yaml.safe_load raises ValueError
        "impossible-date": limits() + "extra: 2027-13-45\n",
        # git show's bytes do not decode as UTF-8
        "not-utf8": limits().encode() + b"\n# \xff\xfe\n",
    }


def tiers_of(doc):
    return doc["testing"]["merge_gate_tiers"]


# ------------------------------------------------------------------------------------------------ the map, in process


def test_the_real_limits_file_validates_against_the_schema():
    from recordslib.schemas import SchemaRegistry

    instance = yaml.safe_load((ROOT / "ops" / "limits.yaml").read_text())
    assert "testing" in instance, "ops/limits.yaml has the testing block (R2)"
    registry = SchemaRegistry(ROOT / "org" / "schemas")
    assert list(registry.validate("limits.schema.yaml", instance)) == []


def test_the_schema_rejects_a_plant_with_a_missing_tier_and_a_bad_workers_value():
    from recordslib.schemas import SchemaRegistry

    registry = SchemaRegistry(ROOT / "org" / "schemas")
    real = yaml.safe_load((ROOT / "ops" / "limits.yaml").read_text())
    for mutate in (
        lambda d: tiers_of(d).pop("scheduled"),
        lambda d: d["testing"].__setitem__("merge_gate_pytest_workers", 0),
        lambda d: d["testing"].__setitem__("merge_gate_pytest_workers", True),
        lambda d: tiers_of(d)["records"].__setitem__("checks", "ruff-check"),
        lambda d: tiers_of(d).__setitem__("fast", {"paths": [], "checks": ["x"]}),
    ):
        doc = yaml.safe_load(yaml.safe_dump(real))
        mutate(doc)
        assert list(registry.validate("limits.schema.yaml", doc)), doc["testing"]


def test_every_check_name_of_the_real_map_exists_and_full_is_all_of_checks():
    real = yaml.safe_load((ROOT / "ops" / "limits.yaml").read_text())
    tiers = tiers_of(real)
    for name, tier in tiers.items():
        assert set(tier["checks"]) <= set(REAL_NAMES), name
    assert tiers["full"]["checks"] == REAL_NAMES, (
        "full runs every check, in CHECKS' order"
    )
    loaded = mg.load_map((ROOT / "ops" / "limits.yaml").read_text(), REAL_NAMES)
    assert loaded.workers >= 1


def test_every_tier_of_the_real_map_and_of_the_plant_runs_records_check():
    for text in (
        (ROOT / "ops" / "limits.yaml").read_text(),
        limits(names=REAL_NAMES),
    ):
        loaded = mg.load_map(text, REAL_NAMES)
        for tier in ("records", "scheduled", "full"):
            picked = mg.checks_for_tier(mg.CHECKS, loaded, tier)
            assert "records-check" in [c["name"] for c in picked], tier


def test_the_plant_loads_and_keeps_the_order_of_checks():
    loaded = mg.load_map(limits(workers=4), NAMES)
    assert loaded.workers == 4
    picked = mg.checks_for_tier(
        [{"name": n, "argv": ["x"]} for n in NAMES], loaded, "scheduled"
    )
    assert [c["name"] for c in picked] == [
        "ruff-check",
        "ruff-format",
        "scheduled-pytest",
        "records-check",
    ]


def _refused(mutate, names=NAMES):
    with pytest.raises(mg.MapError) as info:
        mg.load_map(limits(mutate), names)
    assert info.value.refuse, info.value
    return str(info.value)


def test_a_tier_naming_a_missing_check_is_refused():
    why = _refused(lambda d: tiers_of(d)["records"]["checks"].append("no-such-check"))
    assert "no-such-check" in why


def test_a_full_tier_without_one_check_is_refused():
    why = _refused(lambda d: tiers_of(d)["full"]["checks"].remove("scheduled-pytest"))
    assert "full" in why and "scheduled-pytest" in why


def test_an_empty_full_tier_is_refused():
    _refused(lambda d: tiers_of(d)["full"].__setitem__("checks", []))


def test_a_prefix_in_two_tiers_is_refused():
    why = _refused(lambda d: tiers_of(d)["scheduled"]["paths"].append("ops/logs/"))
    assert "ops/logs/" in why


def test_a_prefix_in_full_and_a_lower_tier_is_refused():
    _refused(lambda d: tiers_of(d)["full"]["paths"].append("org/tools/scheduled/"))


def test_a_lower_tier_with_a_check_the_next_tier_lacks_is_refused():
    why = _refused(lambda d: tiers_of(d)["records"]["checks"].append("pytest"))
    assert "pytest" in why


def test_a_scheduled_tier_with_a_check_full_lacks_is_refused():
    def mutate(d):
        d["testing"]["merge_gate_tiers"]["full"]["checks"].remove("pytest")
        d["testing"]["merge_gate_tiers"]["scheduled"]["checks"].append("pytest")

    _refused(mutate)


@pytest.mark.parametrize("tier", ["records", "scheduled", "full"])
def test_no_tier_can_drop_records_check(tier):
    def mutate(d):
        checks = tiers_of(d)[tier]["checks"]
        checks.remove("records-check")
        if (
            tier != "records"
        ):  # keep the subset rule satisfied, so only this rule can refuse it
            tiers_of(d)["records"]["checks"].remove("records-check")

    why = _refused(mutate)
    assert "records-check" in why


def test_an_unknown_or_missing_tier_is_refused():
    _refused(lambda d: tiers_of(d).__setitem__("fast", {"paths": [], "checks": NAMES}))
    _refused(lambda d: tiers_of(d).pop("scheduled"))
    _refused(lambda d: tiers_of(d).pop("full"))


@pytest.mark.parametrize(
    "paths", ["ops/logs/", [""], [5], ["/abs/"], ["a/../b/"], [["x"]]]
)
def test_a_malformed_path_list_is_refused(paths):
    _refused(lambda d: tiers_of(d)["records"].__setitem__("paths", paths))


def test_names_are_validated_against_the_names_given():
    with pytest.raises(mg.MapError) as info:
        mg.load_map(limits(), ["ruff-check", "records-check"])
    assert info.value.refuse


def _failsafe(text):
    with pytest.raises(mg.MapError) as info:
        mg.load_map(text, NAMES)
    assert not info.value.refuse, info.value
    return str(info.value)


def test_a_missing_or_unreadable_testing_block_fails_safe():
    _failsafe("concurrency: {agents_per_subsystem: 1}\n")
    _failsafe("")
    _failsafe("testing: [1, 2]\n")
    _failsafe("testing: {unit_review: touched}\n")
    _failsafe("testing: [unclosed\n")
    _failsafe("- a\n- b\n")


@pytest.mark.parametrize("workers", [0, -1, 1.5, 4.0, True, False, "four", "4", None])
def test_a_bad_workers_value_fails_safe(workers):
    why = _failsafe(limits(workers=workers))
    assert "merge_gate_pytest_workers" in why


def test_an_absent_workers_key_means_one_worker():
    def mutate(d):
        d["testing"].pop("merge_gate_pytest_workers")

    assert mg.load_map(limits(mutate), NAMES).workers == 1


def test_a_tier_error_wins_over_a_bad_workers_value():
    with pytest.raises(mg.MapError) as info:
        mg.load_map(
            limits(
                lambda d: tiers_of(d)["records"]["checks"].append("no-such-check"),
                workers=0,
            ),
            NAMES,
        )
    assert info.value.refuse


# ----------------------------------------------------------------------------------------------- the workers argument


def stub_checks():
    return [{"name": n, "argv": ["run", n, "-q"]} for n in NAMES]


def test_workers_of_one_leave_every_argv_byte_equal():
    before = json.dumps(mg.CHECKS)
    assert json.dumps(mg.with_workers(mg.CHECKS, 1)) == before
    assert json.dumps(mg.CHECKS) == before


def test_workers_above_one_add_n_to_the_pytest_argv_only():
    before = json.dumps(mg.CHECKS)
    out = mg.with_workers(mg.CHECKS, 4)
    assert json.dumps(mg.CHECKS) == before, "CHECKS itself is never changed"
    by_name = {c["name"]: c["argv"] for c in out}
    orig = {c["name"]: c["argv"] for c in mg.CHECKS}
    assert by_name["pytest"] == [*orig["pytest"], "-n", "4"]
    for name in REAL_NAMES:
        if name != "pytest":
            assert by_name[name] == orig[name], name
    assert by_name["pytest"] is not orig["pytest"], "a copy, not the constant's list"


def test_the_pytest_argv_today_is_unchanged():
    orig = {c["name"]: c["argv"] for c in mg.CHECKS}
    assert orig["pytest"] == [
        "env",
        "UV_PYTHON_PREFERENCE=only-managed",
        "uv",
        "run",
        "pytest",
        "org/tools/tests",
        "-q",
    ]


def test_checks_for_none_is_still_checks_after_a_run_with_workers():
    assert mg.checks_for(None) is mg.CHECKS
    mg.with_workers(mg.CHECKS, 4)
    assert mg.checks_for(None) is mg.CHECKS


# ------------------------------------------------------------------------------------------ classification, in process


def classify(paths, **kw):
    return mg.classify(paths, mg.load_map(limits(**kw), NAMES))


@pytest.mark.parametrize(
    ("paths", "tier"),
    [
        (["ops/logs/worklog.jsonl"], "records"),
        (["ops/inbox/ACE.yaml", "ops/briefs/x.md"], "records"),
        (["ops/work-packages/S0/plan.yaml"], "records"),
        (["ops/work-packages/S0/WP2a-scope-of-work.md"], "full"),
        (["org/tools/scheduled/jobs/standup.yaml"], "scheduled"),
        (["org/tools/scheduled/watchdog.py"], "full"),
        (["org/tools/records.py"], "full"),
        (["org/tools/scheduled/x.py", "ops/logs/worklog.jsonl"], "scheduled"),
        (["ops/logs/worklog.jsonl", "org/tools/records.py"], "full"),
        (["newdir/x.txt"], "full"),
        (["ops/logs/worklog.jsonl", "newdir/x.txt"], "full"),
        ([], "full"),
        (None, "full"),
        (["ops/limits.yaml"], "full"),
        (["ops/logs-but-not/x"], "full"),
        (["ops/work-packages/S0/WP2a-scope-of-work.md.bak"], "records"),
    ],
)
def test_classification_by_the_longest_prefix_and_the_highest_tier(paths, tier):
    assert classify(paths) == tier


@pytest.mark.parametrize(
    "path",
    ["ops/limits.yaml", "org/schemas/limits.schema.yaml", "org/tools/merge_gate.py"],
)
def test_the_forced_full_paths_are_full_whatever_the_map_says(path):
    greedy = ["ops/", "org/"]  # a map that puts the whole of them in the records tier
    assert classify([path], records=greedy, full=[]) == "full"
    assert classify(["ops/logs/x", path], records=greedy, full=[]) == "full"


def test_the_forced_full_paths_are_the_three_the_scope_names():
    assert set(mg.FORCED_FULL) == {
        "ops/limits.yaml",
        "org/schemas/limits.schema.yaml",
        "org/tools/merge_gate.py",
    }


def test_empty_map_lists_classify_everything_full():
    assert (
        classify(["ops/logs/worklog.jsonl"], records=[], scheduled=[], full=[])
        == "full"
    )
    assert (
        classify(["org/tools/scheduled/x.py"], records=[], scheduled=[], full=[])
        == "full"
    )


def test_a_failing_git_diff_gives_none(tmp_path):
    assert mg.diff_paths(tmp_path, "origin", "dev") is None


# --------------------------------------------------------------------------------------------------- the gate, run


class Gate:
    def __init__(self, base):
        self.base = base
        self.origin = base / "origin.git"
        self.work = base / "work"
        self.log = base / "checks.log"
        self.log.write_text("", encoding="utf-8")
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "dev", str(self.origin)],
            check=True,
            env=clean_env(),
        )
        self.work.mkdir()
        git(self.work, "init", "-q", "-b", "dev")
        git(self.work, "config", "user.name", "t")
        git(self.work, "config", "user.email", "t@example.invalid")
        git(self.work, "config", "commit.gpgsign", "false")
        self.write(
            {
                "README": "planted\n",
                "org/tools/records.py": "x = 1\n",
                "org/tools/merge_gate.py": "# the gate\n",
                "org/tools/scheduled/job.py": "x = 1\n",
                "org/tools/scheduled/watchdog.py": DRAIN_STUB,
                "org/schemas/limits.schema.yaml": "a: 1\n",
                ".claude/settings.json": "{}\n",
                "ops/logs/worklog.jsonl": '{"a": 1}\n',
                "ops/inbox/ACE.yaml": "[]\n",
                "ops/work-packages/S0/WP2a-scope-of-work.md": "scope\n",
                "ops/work-packages/S0/plan.yaml": "a: 1\n",
                "ops/limits.yaml": limits(names=NAMES),
            }
        )
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "base")
        git(self.work, "remote", "add", "origin", str(self.origin))
        git(self.work, "push", "-q", "-u", "origin", "dev")

    def write(self, files):
        for f, text in files.items():
            p = self.work / f
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(text, bytes):
                p.write_bytes(text)
            else:
                p.write_text(text, encoding="utf-8")

    @property
    def repo(self):
        return Repo(self.work, self.work, self.work, self.work / ".git")

    @property
    def lock_file(self):
        return self.work / ".git" / LOCK_NAME

    def set_map(self, text, *, base=True, worktree=True):
        """Commit `text` as ops/limits.yaml on this clone's dev; `base` pushes it to the remote's dev, and without
        `worktree` the clone's dev then goes back, so that only the remote has it. Cut branches before calling."""
        self.write({"ops/limits.yaml": text})
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "map")
        if base:
            git(self.work, "push", "-q", "origin", "dev")
        if base and not worktree:
            git(self.work, "reset", "-q", "--hard", "HEAD~1")

    def branch(self, name, files=None, remove=(), move=()):
        git(self.work, "checkout", "-q", "-b", name, "dev")
        self.write(files or {})
        for f in remove:
            git(self.work, "rm", "-q", f)
        for src, dst in move:
            (self.work / dst).parent.mkdir(parents=True, exist_ok=True)
            git(self.work, "mv", src, dst)
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "--allow-empty", "-m", f"work on {name}")
        git(self.work, "checkout", "-q", "dev")

    def origin_dev(self):
        return git(self.origin, "rev-parse", "dev")

    def stub(self, name, code=0, say=""):
        src = (
            "import sys; open(sys.argv[1], 'a').write(' '.join([sys.argv[2], *sys.argv[5:]]) + '\\n'); "
            "print(sys.argv[3]); sys.exit(int(sys.argv[4]))"
        )
        return {
            "name": name,
            "argv": [sys.executable, "-c", src, str(self.log), name, say, str(code)],
        }

    def checks(self, names=NAMES, **overrides):
        out = [overrides.get(n) or self.stub(n) for n in names]
        p = self.base / "checks.json"
        p.write_text(json.dumps(out), encoding="utf-8")
        return p

    def lines(self):
        return self.log.read_text(encoding="utf-8").splitlines()

    def logged(self):
        return [ln.split()[0] for ln in self.lines()]

    def extras(self, name):
        (line,) = [ln for ln in self.lines() if ln.split()[0] == name]
        return line.split()[1:]

    def drain_plan(self, **plan):
        """What the stub `watchdog.py --drain-spool` does: `write` {path: text} into the tree, `fail` to exit 3 after."""
        (self.base / "drain.json").write_text(json.dumps(plan), encoding="utf-8")

    def run(self, checks, *branches, extra=(), timeout=60, message=MSG):
        msg = [] if message is None else ["--message", message]
        return self.raw(
            "--checks-file",
            str(checks),
            *msg,
            *extra,
            *branches,
            timeout=timeout,
        )

    def raw(self, *argv, timeout=60):
        r = subprocess.run(
            [sys.executable, str(MG), *argv],
            cwd=str(self.work),
            env=clean_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return Result(r.returncode, r.stdout, r.stderr)


@pytest.fixture
def gate(tmp_path):
    need(MG)
    return Gate(tmp_path)


def summary(r):
    last = r.err.rstrip("\n").splitlines()[-1]
    m = SUMMARY.match(last)
    assert m, f"the last line of stderr is not the summary line:\n{r.err}"
    return m.group(1), float(m.group(2)), float(m.group(3)), int(m.group(4))


def test_a_records_diff_runs_exactly_the_records_checks(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": '{"a": 1}\n{"b": 2}\n'})
    before = gate.origin_dev()
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == RECORDS_CHECKS
    assert summary(r)[0] == "records" and summary(r)[3] == 0
    assert gate.origin_dev() != before, "pushed"


def test_a_scheduled_diff_runs_the_scheduled_checks(gate):
    gate.branch("u", {"org/tools/scheduled/job.py": "x = 2\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == [n for n in NAMES if n in SCHEDULED_CHECKS], (
        "in the order of CHECKS, whatever the order the map lists them in"
    )
    assert summary(r)[0] == "scheduled"


def test_the_watchdog_diff_runs_what_the_map_says_for_it(gate):
    gate.branch("u", {"org/tools/scheduled/watchdog.py": "x = 2\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES, "the map carves watchdog.py out to full"
    assert summary(r)[0] == "full"


@pytest.mark.parametrize(
    "path",
    [
        "org/tools/records.py",
        "org/schemas/limits.schema.yaml",
        ".claude/settings.json",
        "ops/limits.yaml",
        "org/tools/merge_gate.py",
        "newdir/x.txt",
        "ops/work-packages/S0/WP2a-scope-of-work.md",
    ],
)
def test_code_rule_map_and_unclassified_paths_each_run_every_check(gate, path):
    gate.branch("u", {path: "changed\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert summary(r)[0] == "full"


def test_the_work_packages_plan_alone_runs_the_records_tier(gate):
    gate.branch("u", {"ops/work-packages/S0/plan.yaml": "a: 2\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == RECORDS_CHECKS


def test_a_diff_mixing_records_and_full_paths_runs_every_check(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n", "org/tools/records.py": "y\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES


def test_two_branches_are_classified_together(gate):
    gate.branch("a", {"ops/logs/worklog.jsonl": "{}\n"})
    gate.branch("b", {"org/tools/records.py": "y\n"})
    r = gate.run(gate.checks(), "a", "b")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES


def test_an_empty_diff_runs_every_check(gate):
    git(gate.work, "branch", "u", "dev")  # a branch already in dev merges as nothing
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert summary(r)[0] == "full"


def test_a_rename_counts_as_a_delete_and_an_add(gate):
    gate.branch("u", move=[("org/tools/records.py", "ops/briefs/records.py")])
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES, "the deleted path is a code path"


def test_a_path_with_a_space_is_read_whole(gate):
    gate.branch("u", {"ops/logs/a b.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == RECORDS_CHECKS


def test_the_default_empty_map_runs_all_five_checks_on_a_records_diff(gate):
    gate.set_map(limits(records=[], scheduled=[], full=[], names=NAMES))
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert summary(r)[0] == "full"


def test_a_branch_cannot_narrow_its_own_checks(gate):
    """The branch moves org/tools/ into the records tier in its own copy of the map and changes records.py."""
    own = limits(records=[*RECORDS_PATHS, "org/tools/"], scheduled=[], full=[])
    gate.branch("u", {"ops/limits.yaml": own, "org/tools/records.py": "y\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert summary(r)[0] == "full"


def test_a_branch_that_only_moves_a_path_into_records_still_runs_full_for_the_map(gate):
    own = limits(records=[*RECORDS_PATHS, "org/tools/"], scheduled=[], full=[])
    gate.branch("u", {"ops/limits.yaml": own})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES


def test_the_base_map_classifies_not_the_worktrees(gate):
    """The clone's dev (the PM's worktree) has a map that calls everything records; the remote's does not."""
    loose = limits(records=["org/", "ops/", "newdir/"], scheduled=[], full=[])
    gate.branch("u", {"newdir/x.txt": "x\n"})
    gate.set_map(
        loose, base=False, worktree=True
    )  # committed on the clone's dev, never pushed
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES, "newdir/ is in no tier of the base's map"
    assert summary(r)[0] == "full"


def test_a_base_without_a_testing_block_runs_every_check_and_says_so(gate):
    gate.set_map("concurrency: {agents_per_subsystem: 1}\n")
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert "every check" in r.err and "one worker" in r.err
    assert summary(r)[0] == "full"


def test_a_base_without_a_limits_file_runs_every_check_and_says_so(gate):
    git(gate.work, "rm", "-q", "ops/limits.yaml")
    git(gate.work, "commit", "-q", "-m", "no limits")
    git(gate.work, "push", "-q", "origin", "dev")
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert "every check" in r.err


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: tiers_of(d)["scheduled"]["paths"].append("ops/logs/"),
        lambda d: tiers_of(d)["records"]["checks"].append("pytest"),
        lambda d: tiers_of(d)["full"]["checks"].remove("pytest"),
    ],
    ids=["shared-prefix", "records-has-a-check-scheduled-lacks", "full-incomplete"],
)
def test_an_invalid_base_map_runs_every_check_with_one_worker_and_a_stderr_line(
    gate, mutate
):
    gate.set_map(limits(mutate, workers=4), base=True, worktree=False)
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert gate.extras("pytest") == [], "one worker"
    assert "every check" in r.err and "one worker" in r.err
    assert summary(r)[0] == "full"


@pytest.mark.parametrize("workers", [0, 1.5, True, "four"])
def test_a_bad_workers_value_runs_every_check_with_one_worker(gate, workers):
    gate.set_map(limits(workers=workers))
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == NAMES
    assert gate.extras("pytest") == []
    assert "merge_gate_pytest_workers" in r.err and "one worker" in r.err


def test_workers_above_one_reach_the_pytest_check_only(gate):
    gate.set_map(limits(workers=4))
    gate.branch("u", {"org/tools/records.py": "y\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.extras("pytest") == ["-n", "4"]
    for name in NAMES:
        if name != "pytest":
            assert gate.extras(name) == [], name


def test_a_records_tier_run_has_no_pytest_so_no_workers(gate):
    gate.set_map(limits(workers=4))
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == RECORDS_CHECKS


def test_workers_of_one_leave_the_pytest_argv_as_it_is(gate):
    gate.branch("u", {"org/tools/records.py": "y\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.extras("pytest") == []


@pytest.mark.parametrize("index", range(5))
def test_a_red_check_in_any_tier_exits_5_and_pushes_nothing(gate, index):
    name = NAMES[index]
    if name in ("pytest", "scheduled-pytest"):
        files = {
            "org/tools/records.py": "y\n"
        }  # full: these two run only there (or in scheduled)
    else:
        files = {"ops/logs/worklog.jsonl": "{}\n"}
    gate.branch("u", files)
    before = gate.origin_dev()
    r = gate.run(gate.checks(**{name: gate.stub(name, 1, "the-last-line")}), "u")
    assert r.code == 5, r.text
    assert "the-last-line" in r.err
    assert gate.origin_dev() == before
    assert not gate.lock_file.exists()
    assert summary(r)[3] == 5


def test_a_red_records_check_in_the_records_tier_exits_5(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    before = gate.origin_dev()
    r = gate.run(
        gate.checks(**{"records-check": gate.stub("records-check", 1, "bad")}), "u"
    )
    assert r.code == 5, r.text
    assert gate.origin_dev() == before
    assert summary(r)[0] == "records" and summary(r)[3] == 5


# --------------------------------------------------------- the worktree's map is validated before the lock, exit 2


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: tiers_of(d)["records"]["checks"].append("no-such-check"),
        lambda d: tiers_of(d)["full"]["checks"].remove("scheduled-pytest"),
        lambda d: tiers_of(d)["full"].__setitem__("checks", []),
        lambda d: tiers_of(d)["scheduled"]["paths"].append("ops/logs/"),
        lambda d: tiers_of(d)["records"]["checks"].append("pytest"),
    ],
    ids=[
        "missing-check",
        "full-lacks-one",
        "empty-full",
        "shared-prefix",
        "not-a-subset",
    ],
)
def test_a_bad_map_in_the_worktree_exits_2_before_the_lock(gate, mutate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    before = gate.origin_dev()
    gate.set_map(limits(mutate), base=False, worktree=True)
    plant_lock(gate.repo, holder="other-pm")
    raw = gate.lock_file.read_bytes()
    r = gate.run(gate.checks(), "u")
    assert r.code == 2, r.text  # a held lock would be 3: the refusal comes first
    assert gate.lock_file.read_bytes() == raw
    assert gate.origin_dev() == before
    assert gate.logged() == []
    assert summary(r)[0] == "none" and summary(r)[3] == 2


def test_a_map_naming_a_check_the_checks_file_lacks_exits_2(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    short = gate.checks(names=["ruff-check", "pytest", "records-check"])
    r = gate.run(short, "u")
    assert r.code == 2, r.text
    assert "ruff-format" in r.err or "scheduled-pytest" in r.err
    assert gate.logged() == []


# --------------------------------------------------------------------------------------------------- the summary line


def test_the_summary_line_is_the_last_line_of_stderr_in_each_tier(gate):
    for files, tier in (
        ({"ops/logs/worklog.jsonl": "{}\n"}, "records"),
        ({"org/tools/scheduled/job.py": "x = 3\n"}, "scheduled"),
        ({"org/tools/records.py": "y\n"}, "full"),
    ):
        gate.branch(f"u-{tier}", files)
        r = gate.run(gate.checks(), f"u-{tier}")
        assert r.code == 0, r.text
        got = summary(r)
        assert not gate.lock_file.exists(), "the line comes after the release"
        assert got[0] == tier and got[3] == 0
        assert got[1] >= 0 and got[2] >= 0


def test_a_refused_run_says_tier_none_last(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.run(gate.checks(), "u", message="no form")
    assert r.code == 2, r.text
    assert summary(r) == ("none", 0.0, 0.0, 2)


def test_a_held_lock_says_tier_none_exit_3_with_the_wait(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    plant_lock(gate.repo, holder="other-pm")
    r = gate.run(gate.checks(), "u", extra=["--wait", "1"])
    assert r.code == 3, r.text
    tier, wait, hold, code = summary(r)
    assert (tier, hold, code) == ("none", 0.0, 3)
    assert wait >= 0.5, "the wait is the time to the refusal"


def test_a_run_that_is_red_before_classifying_is_not_reported_with_a_tier(gate):
    """A merge conflict ends the run before the classification: tier=none, exit 4."""
    gate.branch("c1", {"ops/logs/c.txt": "one\n"})
    gate.branch("c2", {"ops/logs/c.txt": "two\n"})
    r = gate.run(gate.checks(), "c1", "c2")
    assert r.code == 4, r.text
    assert summary(r)[0] == "none" and summary(r)[3] == 4


def test_a_run_that_pushes_has_a_positive_hold_and_a_wait(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    slow = {
        "name": "records-check",
        "argv": [sys.executable, "-c", "import time; time.sleep(0.6)"],
    }
    r = gate.run(gate.checks(**{"records-check": slow}), "u")
    assert r.code == 0, r.text
    assert summary(r)[2] >= 0.6


@pytest.mark.parametrize("kind", ["impossible-date", "not-utf8"])
def test_an_unreadable_base_map_runs_every_check_and_the_summary_is_last(gate, kind):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    gate.set_map(unreadable_maps()[kind], base=True, worktree=False)
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert "Traceback" not in r.err
    assert gate.logged() == NAMES
    assert "every check" in r.err and "one worker" in r.err
    assert summary(r)[0] == "full"


@pytest.mark.parametrize("kind", ["impossible-date", "not-utf8"])
def test_an_unreadable_worktree_map_exits_2_before_the_lock(gate, kind):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    before = gate.origin_dev()
    gate.set_map(unreadable_maps()[kind], base=False, worktree=True)
    plant_lock(gate.repo, holder="other-pm")
    r = gate.run(gate.checks(), "u")
    assert r.code == 2, r.text
    assert "Traceback" not in r.err
    assert gate.origin_dev() == before and gate.logged() == []
    assert summary(r)[0] == "none" and summary(r)[3] == 2


def test_no_arguments_ends_with_the_summary_line(gate):
    r = gate.raw()
    assert r.code == 2, r.text
    assert "usage" in r.err
    assert summary(r) == ("none", 0.0, 0.0, 2)


def test_a_missing_message_ends_with_the_summary_line(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    r = gate.raw("--checks-file", str(gate.checks()), "u")
    assert r.code == 2, r.text
    assert summary(r)[0] == "none" and summary(r)[3] == 2


def test_help_is_not_a_failure_and_prints_no_summary(gate):
    r = gate.raw("--help")
    assert r.code == 0 and "usage" in r.out
    assert "tier=" not in r.err


# ------------------------------------------------------ the drain's commit is classified (R3, with S0/WP22's drain)


def test_a_drain_commit_is_classified_by_the_map(gate):
    """The merge is a records diff; the drain commits a path the map calls full: the run is full."""
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    gate.drain_plan(write={"newdir/x.txt": "from the drain\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert git(gate.origin, "show", "dev:newdir/x.txt") == "from the drain"
    assert gate.logged() == NAMES
    assert summary(r)[0] == "full"


def test_a_drain_commit_of_a_records_path_stays_records(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    gate.drain_plan(write={"ops/inbox/ACE.yaml": "- drained\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert gate.logged() == RECORDS_CHECKS
    assert summary(r)[0] == "records"


def test_an_empty_merge_stays_full_even_when_the_drain_commits_a_records_path(gate):
    git(gate.work, "branch", "u", "dev")
    gate.drain_plan(write={"ops/inbox/ACE.yaml": "- drained\n"})
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    assert git(gate.origin, "show", "dev:ops/inbox/ACE.yaml") == "- drained"
    assert gate.logged() == NAMES
    assert summary(r)[0] == "full"


def test_a_failed_drain_keeps_the_merged_head_and_its_tier(gate):
    gate.branch("u", {"ops/logs/worklog.jsonl": "{}\n"})
    gate.drain_plan(write={"newdir/x.txt": "half written\n"}, fail=True)
    r = gate.run(gate.checks(), "u")
    assert r.code == 0, r.text
    tracked = git(gate.origin, "ls-tree", "-r", "--name-only", "dev")
    assert "newdir/x.txt" not in tracked.split()
    assert gate.logged() == RECORDS_CHECKS
    assert summary(r)[0] == "records"


def test_the_module_docstring_describes_the_tiers_and_the_summary_line():
    doc = mg.__doc__
    assert "ops/limits.yaml" in doc and "testing" in doc
    assert "tier=" in doc and "wait=" in doc and "hold=" in doc
    assert "FORCED_FULL" in doc and "checks of the tier" in doc
