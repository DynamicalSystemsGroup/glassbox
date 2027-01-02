"""R12 (S0/WP25-U7): the failure runner. Nine domain failure tests in one runner, each with its defect, its expected observation
and its observed result, each red with the defect injected (into a scratch copy, never the committed tree) and green without;
a tenth planted case that is not injected shows `not triggered`; a runner built to ignore one defect exits non-zero; row 4
exits non-zero if the runner reports the two worlds as agreeing.

Pure tests: tmp_path only, no docker and no uv (the Lean print of row 6 is faked by reading the module's own numbers), so the
mutation tool can run them. The real run, with Lean in a container, is `run.sh failures`.
"""

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest

from bridge import leanprint
from failures import runner

SPIKE = Path(__file__).resolve().parents[1]
NINE = list(range(1, 10))


def module_printer(name, lean_dir, **kw):
    """A fake of Lean's print that reads the numbers out of the data module itself (as the real print elaborates them)."""
    got = leanprint.read_inputs(name, lean_dir)
    text = got[f"KC/Data/{name}.lean"].decode()
    V, E, F = (int(re.search(rf"\b{k} := (\d+)", text).group(1)) for k in "VEF")
    rows = lambda key: tuple(tuple(int(x) for x in r.split(",")) for r in re.findall(r"!\[(\d+, \d+(?:, \d+)?)\]", re.search(rf"{key} := !\[(.*)\]", text).group(1)))  # noqa: E731
    lists = leanprint.LeanLists(V, E, F, rows("ends"), rows("faces"))
    return leanprint.PrintResult("ok", "", lists, {k: hashlib.sha256(v).hexdigest() for k, v in got.items()})


@pytest.fixture(scope="module")
def table():
    """One full run of the real rows against the committed evidence (copied), with the Lean print faked."""
    return runner.run(spike=SPIKE, printer=module_printer)


def by_n(results):
    return {r.n: r for r in results}


def test_eight_rows_are_caught_row_7_is_partly_caught_and_a_tenth_not_injected_shows_not_triggered(table):
    """The ACE's ruling on row 7: it expects two observations (validation fails, status stale) and the runner sees one for a
    library version, so it is `partly caught`, never rounded up, and the run exits non-zero."""
    assert [r.n for r in table] == list(range(1, 11))
    assert [r.status for r in table[:9]] == ["caught"] * 6 + ["partly caught"] + ["caught"] * 2
    assert table[9].status == "not triggered"
    assert runner.exit_code(table) != 0


def test_the_last_line_counts_the_partly_caught_row_and_names_it(table):
    last = runner.render(table).splitlines()[-1]
    assert last == "failures: 8 of 9 rows caught, 1 partly caught (row 7); row 10 not triggered"


def test_row_7s_line_says_what_was_seen_and_what_was_not(table):
    r = by_n(table)[7]
    assert "validation fails" in r.observed and "library version" in r.observed and "not stale" in r.observed


def test_a_row_with_one_of_two_observations_seen_is_partly_caught_never_caught(monkeypatch):
    half = runner.Row(1, "a defect", "two observations", "a source", lambda ctx, on: ("one seen" if on else "clean", "partial" if on else True))
    monkeypatch.setattr(runner, "ROWS", (half,))
    res = runner.run(spike=SPIKE, printer=module_printer)
    assert [r.status for r in res] == ["partly caught"]
    assert runner.exit_code(res) != 0


def test_partly_caught_is_not_a_pass_even_beside_caught_rows():
    mk = lambda n, s: runner.Result(n, "d", "e", "o", "g", "s", s)  # noqa: E731
    assert runner.exit_code([mk(1, "caught"), mk(2, "partly caught")]) != 0
    assert runner.exit_code([mk(1, "caught"), mk(2, "caught")]) == 0


def test_every_row_prints_its_defect_its_expectation_and_what_was_observed_in_both_worlds(table):
    for r in table:
        assert r.defect and r.expected and r.observed and r.green and r.source, r
    for r in table[:9]:
        assert r.observed != r.green, f"row {r.n}: red and green are the same, so nothing was injected"
    assert table[9].observed == table[9].green  # the tenth is not injected: nothing differs


def test_the_rendered_table_has_one_line_per_row_with_the_status_word(table):
    text = runner.render(table)
    for r in table:
        assert f"row {r.n}" in text and r.defect in text and r.expected in text
    assert text.count("caught") >= 9 and "not triggered" in text


def test_the_nine_defects_are_the_nine_of_the_scope(table):
    want = ["open triangle", "mistyped edge", "dangling boundary", "degenerate triangle", "vacuous conformance", "bridge drift",
            "provenance mismatch", "checker crash", "export that omits the claim"]  # fmt: skip
    for r, w in zip(table, want):
        assert w in r.defect.lower(), (r.n, r.defect)


def test_row_4_shows_a_difference_between_the_worlds_and_names_both_verdicts(table):
    r = by_n(table)[4]
    assert "conforms" in r.observed and "WellFormed" in r.observed and "differ" in r.observed.lower()


def test_row_3_says_not_established_and_never_refuted(table):
    r = by_n(table)[3]
    assert "not established" in r.observed and "e9" in r.observed and "rejected" not in r.observed.lower()


def test_row_5_reads_zero_targeted_and_same_complex_not_established(table):
    r = by_n(table)[5]
    assert "0 complexes targeted" in r.observed and "not established" in r.observed


def test_row_2_records_whether_owl_inference_typed_it(table):
    assert "OWL" in by_n(table)[2].observed


def test_each_row_says_where_its_lean_or_container_evidence_came_from(table):
    srcs = {r.n: r.source for r in table}
    for n in (1, 4):
        assert "hash-bound" in srcs[n]
    assert "container" in srcs[6]


# ---- a runner built to ignore one defect exits non-zero


@pytest.mark.parametrize("n", NINE)
def test_a_runner_built_to_ignore_one_defect_exits_non_zero(n):
    one = runner.run(spike=SPIKE, printer=module_printer, rows=[n], ignore={n})
    assert [r.status for r in one] == ["missed"], one
    assert runner.exit_code(one) != 0


def test_ignoring_a_defect_leaves_the_other_rows_caught():
    res = runner.run(spike=SPIKE, printer=module_printer, rows=[1, 2], ignore={2})
    assert [r.status for r in res] == ["caught", "missed"]


def test_a_row_whose_defect_and_clean_worlds_look_the_same_is_missed_even_if_it_says_ok(monkeypatch):
    """Caught needs a DIFFERENCE between the two worlds: a row that reports the same thing with and without the defect is no proof."""
    same = runner.Row(1, "a defect", "an expectation", "a source", lambda ctx, on: ("same either way", True))
    monkeypatch.setattr(runner, "ROWS", (same,))
    res = runner.run(spike=SPIKE, printer=module_printer)
    assert [r.status for r in res] == ["missed"]


def test_a_row_whose_clean_world_fails_is_not_a_pass(monkeypatch):
    broken = runner.Row(1, "a defect", "an expectation", "a source", lambda ctx, on: ("red" if on else "green", on))
    monkeypatch.setattr(runner, "ROWS", (broken,))
    assert [r.status for r in runner.run(spike=SPIKE, printer=module_printer)] == ["green failed"]


# ---- row 4: the two worlds


def test_row_4_exits_non_zero_if_the_runner_reports_the_two_worlds_as_agreeing(monkeypatch):
    real = runner.shacl

    def shape_check_that_agrees_with_lean(ttl, label):
        rec = real(ttl, label)
        if label == "degenerate":
            rec = dict(rec, status="does not conform", conforms=False)
        return rec

    monkeypatch.setattr(runner, "shacl", shape_check_that_agrees_with_lean)
    res = runner.run(spike=SPIKE, printer=module_printer, rows=[4])
    assert res[0].status == "missed" and "agree" in res[0].observed.lower()
    assert runner.exit_code(res) != 0


# ---- a result that is not bound to what was injected does not count


def test_a_lean_result_whose_module_hash_is_not_the_captures_is_not_used(tmp_path):
    spike = tmp_path / "spike"
    for rel in runner.EVIDENCE:
        (spike / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, spike / rel)
    shutil.copytree(SPIKE / "lean" / "KC", spike / "lean" / "KC")
    cap = spike / "lean" / "captures" / "results.json"
    doc = json.loads(cap.read_text())
    doc["sources"]["lean/KC/Data/OpenTriangle.lean"] = "0" * 64
    cap.write_text(json.dumps(doc))
    res = runner.run(spike=spike, printer=module_printer, rows=[1])
    assert res[0].status == "missed" and "not bound" in res[0].observed


def test_a_capture_whose_ok_is_false_is_not_used(tmp_path):
    spike = tmp_path / "spike"
    for rel in runner.EVIDENCE:
        (spike / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, spike / rel)
    shutil.copytree(SPIKE / "lean" / "KC", spike / "lean" / "KC")
    cap = spike / "lean" / "captures" / "results.json"
    doc = json.loads(cap.read_text())
    doc["ok"] = False  # every claim still says accepted, and the module hashes are bound
    cap.write_text(json.dumps(doc))
    res = runner.run(spike=spike, printer=module_printer, rows=[1])
    # the clean world fails too (its claim is not usable), so the row is `green failed`: never `caught`, and a non-zero exit
    assert res[0].status != "caught" and "not accepted" in res[0].green and runner.exit_code(res) != 0


CLEAN_LISTS = leanprint.LeanLists(4, 5, 2, ((0, 1), (1, 2), (0, 2), (2, 3), (0, 3)), ((0, 1, 2), (2, 3, 4)))


def fixed_printer(lists):
    def printer(name, lean_dir, **kw):
        got = leanprint.read_inputs(name, lean_dir)
        return leanprint.PrintResult("ok", "", lists, {k: hashlib.sha256(v).hexdigest() for k, v in got.items()})

    return printer


def test_row_6_is_missed_if_a_print_reports_agreement_with_a_changed_module():
    """A print that ignores the module (always the clean lists) agrees with the clean Turtle when only Lean changed."""
    res = runner.run(spike=SPIKE, printer=fixed_printer(CLEAN_LISTS), rows=[6])
    assert res[0].status == "missed"


def test_row_6_is_missed_if_the_difference_names_no_drifted_element():
    other = leanprint.LeanLists(4, 5, 2, ((0, 2), (1, 2), (0, 2), (2, 3), (0, 3)), ((0, 1, 2), (2, 3, 4)))  # e1 differs, not e5
    right, wrong = fixed_printer(CLEAN_LISTS), fixed_printer(other)

    def printer(name, lean_dir, **kw):  # right for the clean module, wrong in the wrong place for the drifted one
        drifted = "![2, 3], ![0, 1]]" in (Path(lean_dir) / "KC" / "Data" / f"{name}.lean").read_text()
        return (wrong if drifted else right)(name, lean_dir)

    res = runner.run(spike=SPIKE, printer=printer, rows=[6])
    assert res[0].status == "missed"


def test_row_7_points_at_finding_f12_for_the_library_version():
    res = runner.run(spike=SPIKE, printer=module_printer, rows=[7])
    assert "F12" in res[0].observed and "F7" not in res[0].observed


def stub_docker(tmp_path, monkeypatch, body):
    import os
    import stat

    d = tmp_path / "bin"
    d.mkdir()
    (d / "docker").write_text("#!/bin/sh\n" + body)
    (d / "docker").chmod((d / "docker").stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{d}:{os.environ['PATH']}")


def test_the_wait_fails_closed_a_docker_that_exits_non_zero_stops_row_6_with_the_cause(tmp_path, monkeypatch):
    """The plant: a stub `docker` that exits non-zero. The wait must not read that as 'no container is running'."""
    stub_docker(tmp_path, monkeypatch, 'echo "daemon down" >&2\nexit 1\n')
    with pytest.raises(runner.Busy, match="daemon down"):
        runner.docker_kc_containers()
    res = runner.run(spike=SPIKE, printer=runner.real_printer, rows=[6])
    assert res[0].status == "could not run" and "docker ps" in res[0].observed and "daemon down" in res[0].observed
    assert runner.exit_code(res) != 0


def test_the_wait_fails_closed_on_output_it_cannot_read(tmp_path, monkeypatch):
    stub_docker(tmp_path, monkeypatch, 'echo "not a container id"\nexit 0\n')
    with pytest.raises(runner.Busy, match="cannot be read"):
        runner.docker_kc_containers()


def test_the_wait_reads_container_ids_and_an_empty_answer(tmp_path, monkeypatch):
    stub_docker(tmp_path, monkeypatch, 'echo 3f2a9c1d4e5b\nexit 0\n')
    assert runner.docker_kc_containers() == ["3f2a9c1d4e5b"]


def test_a_docker_ps_that_times_out_is_busy_then_row_6_could_not_run_then_non_zero(tmp_path, monkeypatch):
    """w4: a stub `docker` that sleeps past the runner's timeout. Not a traceback: `Busy`, then `could not run`, then exit 1."""
    stub_docker(tmp_path, monkeypatch, "sleep 5\nexit 0\n")
    monkeypatch.setattr(runner, "PS_TIMEOUT", 1)
    with pytest.raises(runner.Busy, match="docker ps could not be run"):
        runner.docker_kc_containers()
    res = runner.run(spike=SPIKE, printer=runner.real_printer, rows=[6])
    assert res[0].status == "could not run" and "docker ps" in res[0].observed
    assert runner.exit_code(res) != 0


def test_no_docker_on_the_host_is_could_not_run(monkeypatch):
    monkeypatch.setenv("PATH", "/nonexistent")
    with pytest.raises(runner.Busy, match="docker ps"):
        runner.docker_kc_containers()


def test_the_committed_tree_is_not_touched_by_a_run(tmp_path):
    def snapshot():
        return {p.relative_to(SPIKE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for d in ("complex/out", "semweb/out", "lean/KC", "lean/captures", "bridge/out", "audit/report.json", "status/out")
                for p in ([SPIKE / d] if (SPIKE / d).is_file() else sorted((SPIKE / d).rglob("*"))) if p.is_file()}  # fmt: skip

    before = snapshot()
    runner.run(spike=SPIKE, printer=module_printer, rows=[1, 6, 7])
    assert snapshot() == before


# ---- a row that cannot run is not a row that passed


def test_a_container_that_cannot_run_is_could_not_run_and_exits_non_zero():
    def no_docker(name, lean_dir, **kw):
        return leanprint.PrintResult("refused", "docker is not reachable", None)

    res = runner.run(spike=SPIKE, printer=no_docker, rows=[6])
    assert res[0].status == "could not run" and "docker is not reachable" in res[0].observed
    assert runner.exit_code(res) != 0


def test_a_tenth_case_that_does_trigger_is_not_a_clean_run():
    res = runner.run(spike=SPIKE, printer=module_printer, rows=[10], inject_tenth=True)
    assert res[0].status == "triggered" and runner.exit_code(res) != 0


# ---- the wait before a Lean container


def test_the_runner_waits_while_any_glassbox_kc_container_runs():
    answers = iter([["glassbox-kc-lean-1"], ["glassbox-kc-audit-2"], []])
    slept = []
    runner.wait_no_kc_container(lambda: next(answers), sleep=slept.append, limit=100)
    assert len(slept) == 2


def test_the_wait_gives_up_rather_than_running_beside_another_container():
    with pytest.raises(runner.Busy):
        runner.wait_no_kc_container(lambda: ["glassbox-kc-lean-1"], sleep=lambda s: None, limit=3)
