"""THROWAWAY SPIKE (S0/WP7-U5): the tar-level and hand-built-export plants (checks/plants.py), each of which states the outcome it must produce."""

from checks import plants


def test_all_plants_give_their_required_outcome(tmp_path):
    failures = plants.run_all(tmp_path)
    assert failures == []


def test_there_are_enough_tar_plants():
    assert len(plants.UNTAR_REFUSALS) >= 12
