# THROWAWAY SPIKE (S0/WP7-U7): the planted inputs of check_rows.py (R5). Each plant is a copy of the real rows file (or of landed.yaml,
# or of LOG.md) with ONE thing broken, written to a scratch directory, and check_rows.py must exit non-zero with the named message
# (`ERR <name>:`). The unbroken copy must pass (the control). A plant that is refused for another name, or accepted, is a failure of
# this step, and so is a count of plants below the floor. Standard library plus PyYAML (the root workspace locks it).
# Usage: rows_plants.py REPO_ROOT SCRATCH_DIR   (SCRATCH_DIR must not exist; the plants are removed at the end)
import copy
import pathlib
import re
import shutil
import subprocess
import sys

import yaml

FLOOR = 20
repo = pathlib.Path(sys.argv[1]).resolve()
scratch = pathlib.Path(sys.argv[2])
checks = repo / "docs/design/skeleton-checks"
checker = checks / "check_rows.py"
base_rows_path = checks / "rows/walking-skeleton.rows.yaml"
base_landed_path = checks / "landed.yaml"
base_log_path = repo / "spikes/walking-skeleton/LOG.md"

failures = []
done = []


def fail(text):
    failures.append(text)
    print("FAIL: " + text)


def run(args):
    proc = subprocess.run(
        [sys.executable, "-I", str(checker)] + [str(a) for a in args],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout + proc.stderr


def plant_path(name):
    # the slug of a rows file is its file name, so every plant has a directory of its own
    folder = scratch / name
    folder.mkdir(parents=True)
    return folder / "walking-skeleton.rows.yaml"


def write_yaml(path, data):
    path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000)
    )


def main():
    if scratch.exists():
        print("rows_plants: the scratch directory exists already: " + str(scratch))
        return 2
    for needed in (checker, base_rows_path, base_landed_path, base_log_path):
        if not needed.is_file():
            fail("missing input of the plants: " + str(needed.relative_to(repo)))
    if failures:
        return 1
    scratch.mkdir(parents=True)
    base = yaml.safe_load(base_rows_path.read_text())
    landed = yaml.safe_load(base_landed_path.read_text())
    log_text = base_log_path.read_text()
    none_matrix = (
        scratch / "no-client-matrix.md"
    )  # never created: the default-deny case
    good_matrix = scratch / "client-matrix-accepted.md"
    good_matrix.write_text("# client matrix findings\n\naccepted by " + "S0/WP7b\n")
    bad_matrix = scratch / "client-matrix-header-missing.md"
    bad_matrix.write_text("# client matrix findings\n\nstatus: draft\n")

    def row(data, rid):
        return next(r for r in data["rows"] if r["id"] == rid)

    def holds_fields(data, source="LD1-passthrough"):
        src = row(data, source)
        return {
            k: src[k]
            for k in ("planted", "step", "log_entry", "command", "date", "exit_status")
        }

    def as_holds(data, rid):
        r = row(data, rid)
        r.pop("reason", None)
        r["verdict"] = "holds"
        r.update(holds_fields(data))

    plant_no = [0]

    def expect(name, message, args, note):
        plant_no[0] += 1
        code, out = run(args)
        want = "ERR " + message + ":"
        if code == 0:
            fail(name + ": accepted, exit 0 (wanted " + message + ")")
        elif want not in out:
            fail(
                name
                + ": exit "
                + str(code)
                + " but no '"
                + want
                + "' in the output: "
                + out.strip().splitlines()[0:3].__repr__()
            )
        else:
            print(
                "ok: plant '"
                + name
                + "' makes it exit "
                + str(code)
                + " with "
                + message
                + "  ("
                + note
                + ")"
            )
            done.append(name)

    def rows_plant(
        name, message, mutate, matrix=None, log=None, landed_file=None, note=""
    ):
        data = copy.deepcopy(base)
        mutate(data)
        path = plant_path(name)
        write_yaml(path, data)
        args = [
            "--client-matrix",
            matrix or good_matrix,
            "--log",
            log or base_log_path,
            "--landed-file",
            landed_file or base_landed_path,
            path,
        ]
        expect(name, message, args, note)

    # the control: the real files, and the same file copied under a scratch name
    control = plant_path("control")
    control.write_text(base_rows_path.read_text())
    code, out = run(
        [
            "--client-matrix",
            none_matrix,
            "--log",
            base_log_path,
            "--landed-file",
            base_landed_path,
            control,
        ]
    )
    if code != 0:
        fail("control: the unbroken rows file does not pass: " + out.strip())
    else:
        print("ok: control, the unbroken copy passes")
    code, out = run(["--landed-form", base_landed_path])
    if code != 0:
        fail("control: landed.yaml does not pass --landed-form: " + out.strip())
    else:
        print("ok: control, landed.yaml passes --landed-form")

    # 1 a missing LD
    rows_plant(
        "missing-ld",
        "missing-decision",
        lambda d: d.update(rows=[r for r in d["rows"] if r["decision"] != "LD1"]),
        note="every LD1 row removed",
    )
    rows_plant(
        "missing-ld-confirm",
        "missing-decision",
        lambda d: d.update(
            rows=[r for r in d["rows"] if r["decision"] != "LD2-confirm"]
        ),
        note="the LD2 Confirm row removed",
    )
    rows_plant(
        "missing-external",
        "missing-decision",
        lambda d: d.update(
            rows=[r for r in d["rows"] if r["decision"] != "EXTERNAL-INTERFACES"]
        ),
        note="the external-interface rows removed",
    )
    # 2 a verdict outside the list
    rows_plant(
        "bad-verdict",
        "bad-verdict",
        lambda d: row(d, "LD1-passthrough").update(verdict="mostly holds"),
        note="verdict 'mostly holds'",
    )
    rows_plant(
        "bad-verdict-case",
        "bad-verdict",
        lambda d: row(d, "LD1-passthrough").update(verdict="Holds"),
        note="verdict 'Holds'",
    )
    # 3 a 1.0 version
    rows_plant(
        "version-1-0",
        "bad-version",
        lambda d: row(d, "LD1-passthrough").update(version="1.0"),
        note="version 1.0",
    )
    rows_plant(
        "version-2",
        "bad-version",
        lambda d: row(d, "LD1-passthrough").update(version="2.3"),
        note="version 2.3",
    )
    rows_plant(
        "version-number",
        "bad-version",
        lambda d: row(d, "LD1-passthrough").update(version=0.1),
        note="version as a number",
    )
    # 4 a row without the scope field
    rows_plant(
        "no-scope",
        "missing-scope",
        lambda d: row(d, "LD1-passthrough").pop("scope"),
        note="scope removed",
    )
    rows_plant(
        "other-scope",
        "bad-scope",
        lambda d: row(d, "LD1-passthrough").update(scope="product"),
        note="scope 'product'",
    )
    # 5 a holds row with no command, and the other fields a holds row needs
    rows_plant(
        "holds-no-command",
        "holds-no-command",
        lambda d: row(d, "LD1-passthrough").pop("command"),
        note="command removed",
    )
    rows_plant(
        "holds-no-step",
        "holds-no-step",
        lambda d: row(d, "LD1-passthrough").pop("step"),
        note="step removed",
    )
    rows_plant(
        "holds-no-log-entry",
        "holds-no-log-entry",
        lambda d: row(d, "LD1-passthrough").pop("log_entry"),
        note="log entry removed",
    )
    rows_plant(
        "holds-no-exit",
        "holds-no-exit-status",
        lambda d: row(d, "LD1-passthrough").pop("exit_status"),
        note="exit status removed",
    )
    rows_plant(
        "holds-no-date",
        "holds-no-date",
        lambda d: row(d, "LD1-passthrough").pop("date"),
        note="date removed",
    )
    rows_plant(
        "holds-nonzero-claimed",
        "holds-exit-not-zero",
        lambda d: row(d, "LD1-passthrough").update(exit_status=1),
        note="the row itself cites exit 1",
    )
    # 6 a holds row for the view-integrity half without the accepted header (and the ruling that it stays not exercised)
    rows_plant(
        "view-integrity-no-file",
        "view-integrity-header",
        lambda d: as_holds(d, "LD2-view-integrity"),
        matrix=none_matrix,
        note="holds, the client matrix file does not exist",
    )
    rows_plant(
        "view-integrity-no-header",
        "view-integrity-header",
        lambda d: as_holds(d, "LD2-view-integrity"),
        matrix=bad_matrix,
        note="holds, the file has no accepted header",
    )
    rows_plant(
        "view-integrity-ruling",
        "view-integrity-not-here",
        lambda d: as_holds(d, "LD2-view-integrity"),
        matrix=good_matrix,
        note="holds with the header present: the ruling keeps it not exercised here",
    )
    # 7 a holds row whose log entry has a different command or a non-zero exit
    rows_plant(
        "log-command-differs",
        "log-command-mismatch",
        lambda d: row(d, "LD1-passthrough").update(command="run.sh faults"),
        note="the row cites another command than the entry",
    )
    rows_plant(
        "log-date-differs",
        "log-date-mismatch",
        lambda d: row(d, "LD1-passthrough").update(date="2026-12-31"),
        note="the row cites another date than the entry",
    )
    rows_plant(
        "log-entry-absent",
        "log-entry-missing",
        lambda d: row(d, "LD1-passthrough").update(log_entry="E99"),
        note="entry E99 does not exist",
    )
    entry = row(base, "LD1-passthrough")["log_entry"]
    pattern = re.compile(
        r"(^#{2,4} " + re.escape(entry) + r"\b.*?^- exit: )0", re.DOTALL | re.MULTILINE
    )
    if not pattern.search(log_text):
        fail("the plants cannot find entry " + entry + " with an exit line in LOG.md")
    else:
        bad_log = scratch / "LOG-exit-nonzero.md"
        bad_log.write_text(pattern.sub(r"\g<1>1", log_text, count=1))
        rows_plant(
            "log-exit-nonzero",
            "log-exit-nonzero",
            lambda d: None,
            log=bad_log,
            note="the entry of the row records exit 1",
        )
    # 8 a holds LD3 row (and the other decisions moved to S0/WP7c)
    rows_plant(
        "ld3-holds",
        "ld3-holds",
        lambda d: as_holds(d, "LD3"),
        note="LD3 reads holds in this package's file",
    )
    rows_plant(
        "confirm-holds",
        "moved-row-holds",
        lambda d: as_holds(d, "LD2-confirm"),
        note="the Confirm half reads holds here",
    )
    rows_plant(
        "manifest-holds",
        "moved-row-holds",
        lambda d: as_holds(d, "MODULE-MANIFEST"),
        note="the module manifest reads holds here",
    )
    rows_plant(
        "confirm-no-move-reason",
        "moved-reason",
        lambda d: row(d, "LD2-confirm").update(reason="not run"),
        note="reason does not say it moved to S0/WP7c",
    )
    # 9 a B13 row reading holds for an unplanted case, and any row reading holds for one
    rows_plant(
        "b13-unplanted",
        "b13-unplanted-holds",
        lambda d: row(d, "LD1-floor-items").update(planted=False),
        note="B13 row, planted false",
    )
    rows_plant(
        "b13-no-planted-field",
        "holds-no-planted",
        lambda d: row(d, "LD1-floor-items").pop("planted"),
        note="planted field removed",
    )
    rows_plant(
        "unplanted-holds",
        "unplanted-holds",
        lambda d: row(d, "LD1-passthrough").update(planted=False),
        note="a holds row for an unplanted case",
    )
    # the other verdicts need their fields
    rows_plant(
        "not-exercised-no-reason",
        "not-exercised-no-reason",
        lambda d: row(d, "LD3").pop("reason"),
        note="reason removed",
    )
    rows_plant(
        "contradicted-no-entry",
        "contradicted-no-log-entry",
        lambda d: row(d, "LD1-failed-vs-open").pop("log_entry"),
        note="log entry removed",
    )
    rows_plant(
        "contradicted-entry-absent",
        "log-entry-missing",
        lambda d: row(d, "LD1-failed-vs-open").update(log_entry="E99"),
        note="entry E99 does not exist",
    )
    rows_plant(
        "contradicted-no-reopen",
        "contradicted-no-reopen",
        lambda d: row(d, "LD1-failed-vs-open").pop("reopens"),
        note="the decision to reopen removed",
    )
    rows_plant(
        "duplicate-id",
        "duplicate-row-id",
        lambda d: d["rows"].append(copy.deepcopy(d["rows"][0])),
        note="a row id twice",
    )
    rows_plant(
        "unknown-field",
        "schema",
        lambda d: row(d, "LD1-passthrough").update(proof="yes"),
        note="a field the schema does not have",
    )
    rows_plant(
        "slug-mismatch",
        "slug-mismatch",
        lambda d: d.update(slug="other"),
        note="slug differs from the file name",
    )
    # the file itself
    notyaml = plant_path("rows-not-yaml")
    notyaml.write_text("rows: [unclosed\n")
    expect(
        "rows-not-yaml",
        "not-yaml",
        [
            "--client-matrix",
            good_matrix,
            "--log",
            base_log_path,
            "--landed-file",
            base_landed_path,
            notyaml,
        ],
        "the file does not parse",
    )

    # 10 landed.yaml
    def landed_plant(name, message, mutate, note):
        data = copy.deepcopy(landed)
        mutate(data)
        path = scratch / (name + ".landed.yaml")
        write_yaml(path, data)
        expect(name, message, ["--landed-form", path], note)

    landed_plant(
        "landed-decisions-string",
        "landed-malformed",
        lambda d: d.update(decisions="none"),
        "decisions is a string",
    )
    landed_plant(
        "landed-no-as-of", "landed-malformed", lambda d: d.pop("as_of"), "as_of removed"
    )
    landed_plant(
        "landed-bad-as-of",
        "landed-malformed",
        lambda d: d.update(as_of="the tip"),
        "as_of is not a commit id",
    )
    landed_plant(
        "landed-decision-no-id",
        "landed-malformed",
        lambda d: d.update(decisions=[{"title": "x", "source": "y"}]),
        "a decision without an id",
    )
    landed_plant(
        "landed-empty-no-note",
        "landed-malformed",
        lambda d: d.update(decisions=[], note=""),
        "an empty list with no note",
    )
    landed_plant(
        "landed-wrong-package",
        "landed-malformed",
        lambda d: d.update(package="S0/WP4a"),
        "package is not S0/WP4b",
    )
    landed_plant(
        "landed-duplicate-id",
        "landed-malformed",
        lambda d: d.update(
            decisions=[{"id": "WP4b-x", "title": "t", "source": "s"}] * 2
        ),
        "a decision id twice",
    )
    broken = scratch / "landed-broken.landed.yaml"
    broken.write_text("decisions: [\n")
    expect("landed-not-yaml", "landed-malformed", ["--landed-form", broken], "not YAML")
    # the empty list is the honest state: it passes the form check and the checker says what it proves
    empty = copy.deepcopy(landed)
    empty["decisions"] = []
    empty_path = scratch / "landed-empty.landed.yaml"
    write_yaml(empty_path, empty)
    code, out = run(["--landed-form", empty_path])
    if code == 0 and "none listed" in out and "proves nothing" in out:
        print(
            "ok: an empty decisions list passes --landed-form and the checker says it proves nothing beyond 'none listed'"
        )
        done.append("landed-empty-passes")
    else:
        fail("an empty decisions list: exit " + str(code) + ", output: " + out.strip())
    # --landed: a listed decision without a row
    listed = copy.deepcopy(landed)
    listed["decisions"] = [
        {
            "id": "WP4b-pool-keys",
            "title": "the REPL pool keys",
            "source": "a planted listing",
        }
    ]
    listed_path = scratch / "landed-one.landed.yaml"
    write_yaml(listed_path, listed)
    expect(
        "landed-decision-without-row",
        "landed-missing-row",
        ["--landed", listed_path, control],
        "WP4b-pool-keys has no row in the file",
    )
    covered = copy.deepcopy(base)
    covered["rows"].append(
        {
            "id": "WP4b-pool-keys-row",
            "decision": "WP4b-pool-keys",
            "scope": "throwaway-skeleton",
            "did": "planted",
            "verdict": "not exercised",
            "version": "0.1",
            "reason": "planted row for the listing",
        }
    )
    covered_path = plant_path("landed-covered")
    write_yaml(covered_path, covered)
    code, out = run(
        [
            "--landed",
            listed_path,
            "--client-matrix",
            good_matrix,
            "--log",
            base_log_path,
            covered_path,
        ]
    )
    if code == 0:
        print("ok: --landed passes when the listed decision has a row")
        done.append("landed-covered")
    else:
        fail(
            "--landed with a row for the listed decision: exit "
            + str(code)
            + ": "
            + out.strip()
        )
    code, out = run(["--landed", empty_path, control])
    if code == 0 and "none listed" in out:
        print("ok: --landed with an empty list passes and says 'none listed'")
        done.append("landed-empty-landed")
    else:
        fail("--landed with an empty list: exit " + str(code) + ": " + out.strip())
    # the listing covered for walking-skeleton.rows.yaml itself: a listed decision with no row fails in the plain run
    plain = copy.deepcopy(base)
    plain_path = plant_path("plain-run")
    write_yaml(plain_path, plain)
    expect(
        "plain-run-listed-decision",
        "landed-missing-row",
        [
            "--client-matrix",
            good_matrix,
            "--log",
            base_log_path,
            "--landed-file",
            listed_path,
            plain_path,
        ],
        "the plain run reads the listing too",
    )
    if len(done) < FLOOR:
        fail(
            "only "
            + str(len(done))
            + " plants found, at least "
            + str(FLOOR)
            + " required"
        )
    shutil.rmtree(scratch)
    print(
        "rows_plants: "
        + str(len(done))
        + " plants and controls behaved, "
        + str(len(failures))
        + " failure(s)"
    )
    return 1 if failures else 0


sys.exit(main())
