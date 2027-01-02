"""Load a Turtle file into the library's own `KnowledgeComplex` through its public export/load API."""

import tempfile
from pathlib import Path

from knowledgecomplex import KnowledgeComplex

from complex.schema import make_schema


def load_kc(ttl_path) -> KnowledgeComplex:
    """`KnowledgeComplex.load` of a directory whose instance.ttl is the given Turtle (the schema is the spike's).

    Note `KnowledgeComplex.__init__` always creates the kc:Complex node, so a loaded complex has one even when
    the file has none; callers that care compare against the file."""
    with tempfile.TemporaryDirectory(prefix="glassbox-wp25-kc-") as d:
        d = Path(d)
        KnowledgeComplex(schema=make_schema()).export(d)
        (d / "instance.ttl").write_bytes(Path(ttl_path).read_bytes())
        return KnowledgeComplex.load(d)
