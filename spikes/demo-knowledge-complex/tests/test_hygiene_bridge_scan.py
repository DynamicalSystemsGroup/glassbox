"""R6's scan of bridge/ (S0/WP25-U10, condition 6): a model client, or an import from lean/, in a bridge Python file.

It labels itself a hint in every message. The guarantee is the lock's pinned, hashed imports (`uv run --frozen` from
uv.lock) plus the network being off. Pure tests: text in, messages out.
"""

from pathlib import Path

import pytest

from hygiene import scan

SPIKE = Path(__file__).resolve().parents[1]
# built from pieces: this file is scanned for vendor names
CLIENTS = ["anth" + "ropic", "open" + "ai", "google.generativeai", "litellm", "langchain", "ollama", "cohere", "mistralai"]


def test_the_real_bridge_is_clean():
    texts = {p.relative_to(SPIKE).as_posix(): p.read_text() for p in sorted((SPIKE / "bridge").glob("*.py"))}
    assert texts
    assert scan.check_bridge_imports(texts) == []


@pytest.mark.parametrize("mod", CLIENTS)
def test_a_model_client_import_is_named(mod):
    for line in (f"import {mod}\n", f"from {mod} import Client\n", f"import {mod}.sub as s\n"):
        msgs = scan.check_bridge_imports({"bridge/x.py": "import os\n" + line})
        assert len(msgs) == 1 and msgs[0].startswith("HYGIENE-FAIL bridge-import: "), (line, msgs)
        assert "bridge/x.py:2" in msgs[0] and "model client" in msgs[0]


@pytest.mark.parametrize("line", ["import lean\n", "from lean import steps\n", "from lean.KC import x\n", "import KC\n", "from KC.Cx import y\n"])
def test_an_import_from_lean_is_named(line):
    msgs = scan.check_bridge_imports({"bridge/x.py": line})
    assert len(msgs) == 1 and "lean" in msgs[0]


def test_ordinary_imports_are_clean():
    assert scan.check_bridge_imports({"bridge/x.py": "import json\nfrom pathlib import Path\nfrom rdflib import Graph\nfrom bridge import emit\n"}) == []


def test_only_bridge_python_files_are_scanned():
    assert scan.check_bridge_imports({"hygiene/x.py": f"import {CLIENTS[0]}\n", "bridge/notes.md": "import lean\n"}) == []


def test_every_message_is_labelled_a_hint_and_names_the_guarantee():
    msgs = scan.check_bridge_imports({"bridge/x.py": f"import {CLIENTS[0]}\nimport lean\n"})
    assert len(msgs) == 2
    for m in msgs:
        assert "hint" in m and "not the guarantee" in m
        assert "pinned" in m and "hashed" in m and "network" in m
        assert "closed list" not in m


def test_the_bridge_import_test_names_itself_a_hint_too():
    src = (SPIKE / "tests" / "test_bridge_emit.py").read_text()
    body = src.split("def test_bridge_python_imports", 1)[1].split("\ndef ", 1)[0]
    assert "hint" in body and "lock" in body and "network" in body


def test_run_checks_calls_it_and_the_clean_line_names_it():
    src = (SPIKE / "hygiene" / "scan.py").read_text()
    assert "check_bridge_imports(" in src.split("def run_checks", 1)[1]
    assert "bridge-import" in src.split("def main", 1)[1]
