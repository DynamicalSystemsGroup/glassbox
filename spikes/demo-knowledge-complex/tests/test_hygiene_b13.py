"""B13 floor (S0/WP25-U10, condition 3): a text scan of the claim module and the data modules for the words that let Lean code
redefine meaning or escape the kernel: notation, macro, macro_rules, syntax, elab, implemented_by, extern, partial, unsafe, opaque.

The scan is a hint and never the guarantee. The guarantee is U2b's gate (lean/steps/statements.sh): structural `Expr`
comparison, the origin of each constant, the claim module's exact imports, and the pins. Pure tests: plants are copies under
tmp_path, no docker.
"""

import shutil
from pathlib import Path

import pytest

from hygiene import scan

SPIKE = Path(__file__).resolve().parents[1]
ZONE = "spikes/demo-knowledge-complex/"
WORDS = ["notation", "macro", "macro_rules", "syntax", "elab", "implemented_by", "extern", "partial", "unsafe", "opaque"]


def _copy(tmp_path):
    dst = tmp_path / "lean"
    shutil.copytree(SPIKE / "lean" / "KC", dst / "KC", ignore=shutil.ignore_patterns(".scratch*"))
    return tmp_path


def test_the_real_claim_and_data_modules_are_clean():
    texts = scan.b13_texts(SPIKE)
    assert set(texts) >= {"lean/KC/Claims.lean", "lean/KC/Data/Clean.lean"}
    assert scan.check_b13(texts) == []


def test_the_scan_covers_exactly_the_ten_words():
    assert sorted(scan.B13_WORDS) == sorted(WORDS)


@pytest.mark.parametrize("word", WORDS)
@pytest.mark.parametrize("where", ["lean/KC/Claims.lean", "lean/KC/Data/Clean.lean"])
def test_plant_each_word_is_caught_in_a_copy(tmp_path, word, where):
    root = _copy(tmp_path)
    assert scan.check_b13(scan.b13_texts(root)) == []
    f = root / where
    f.write_text(f.read_text() + f"\n{word} planted : x := y\n")
    msgs = scan.check_b13(scan.b13_texts(root))
    assert len(msgs) == 1, msgs
    assert msgs[0].startswith("HYGIENE-FAIL b13-word: ") and where in msgs[0] and f"`{word}`" in msgs[0]


def test_a_word_only_in_a_comment_or_as_part_of_a_longer_name_is_not_a_hit():
    text = "-- a macro here\n/- notation /- nested unsafe -/ still comment opaque -/\ntheorem unsafeness : True := trivial\ndef partial_sum := 1\n"
    assert scan.check_b13({"lean/KC/Claims.lean": text}) == []


def test_a_word_after_a_block_comment_on_the_same_line_is_a_hit():
    msgs = scan.check_b13({"lean/KC/Claims.lean": "/- c -/ unsafe def f := 1\n"})
    assert len(msgs) == 1 and "Claims.lean:1" in msgs[0]


def test_files_other_than_the_claim_and_data_modules_are_not_read(tmp_path):
    root = _copy(tmp_path)
    (root / "lean" / "KC" / "Basic.lean").write_text("notation \"x\" => 1\n")  # the definitions are pinned by hash, not scanned
    assert scan.check_b13(scan.b13_texts(root)) == []


def test_every_message_says_it_is_a_hint_and_names_the_guarantee():
    (m,) = scan.check_b13({"lean/KC/Claims.lean": "opaque a : Nat\n"})
    assert "hint" in m and "not the guarantee" in m
    for part in ("structural", "origin", "imports", "pins"):
        assert part in m
    assert "U2b" in m


def test_the_hint_names_its_known_misses_in_short_form():
    (m,) = scan.check_b13({"lean/KC/Claims.lean": "opaque a : Nat\n"})
    for part in ("strings", "unterminated", "other words", "other files"):
        assert part in m, part


def test_the_hygiene_step_calls_the_scan_and_its_clean_line_says_hint():
    src = (SPIKE / "hygiene" / "scan.py").read_text()
    assert "check_b13(" in src.split("def run_checks", 1)[1]
    assert "b13" in src.split("def main", 1)[1]
