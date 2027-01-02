"""THROWAWAY SPIKE (S0/WP7-U5): the B9 scan and the no-model scan on the planted trees. Each planted case is refused FOR the reason in its expect.txt; an empty or missing plant directory fails."""

from pathlib import Path

import pytest
from checks import scans

WORKER = Path(__file__).resolve().parent.parent
B9_CASES = sorted(p.parent for p in (WORKER / "test" / "planted" / "b9").glob("*/gb_worker"))
NM_CASES = sorted(p for p in (WORKER / "test" / "planted" / "no-model").iterdir() if p.is_dir())


def test_the_plant_directories_are_not_empty():
    assert len(B9_CASES) >= 20
    assert len(NM_CASES) >= 10


@pytest.mark.parametrize("case", B9_CASES, ids=lambda p: p.name)
def test_b9_plant_is_refused_for_its_reason(case):
    want = (case / "expect.txt").read_text(encoding="utf-8").strip()
    assert want, f"{case.name}: the expected text is empty (an empty text is found in every finding)"
    found = scans.b9_scan(case / "gb_worker")
    assert found, f"{case.name} was accepted"
    assert any(want in f for f in found), f"{case.name} refused for another reason: {found}"


def test_b9_control_and_the_real_worker_pass():
    assert scans.b9_scan(WORKER / "test" / "planted" / "b9-clean" / "gb_worker") == []
    assert scans.b9_scan(WORKER / "gb_worker") == []


def test_b9_scan_of_an_empty_package_is_a_finding(tmp_path):
    (tmp_path / "gb_worker").mkdir()
    assert scans.b9_scan(tmp_path / "gb_worker")


def test_b9_does_not_flag_projection_in_a_docstring_only(tmp_path):
    pkg = tmp_path / "gb_worker"
    pkg.mkdir()
    (pkg / "reflection.py").write_text('"""Never import projection here."""\n\n\ndef f():\n    """projection is the other side"""\n    return 1\n')
    assert scans.b9_scan(pkg) == []


@pytest.mark.parametrize("case", NM_CASES, ids=lambda p: p.name)
def test_no_model_plant_is_refused_for_its_reason(case):
    want = (case / "expect.txt").read_text(encoding="utf-8").strip()
    assert want, f"{case.name}: the expected text is empty (an empty text is found in every finding)"
    found = scans.no_model_scan(case)
    assert found, f"{case.name} was accepted"
    assert any(want in f for f in found), f"{case.name} refused for another reason: {found}"


def test_no_model_real_worker_passes():
    assert scans.no_model_scan(WORKER) == []


def test_no_model_scan_of_a_missing_worker_is_a_finding(tmp_path):
    assert scans.no_model_scan(tmp_path)
