"""The library's packaged core shapes and ontology, read from the installed package and hashed (never copied)."""

from importlib.resources import files

from complex.canon import sha256_hex

SHAPES_NAME = "kc_core_shapes.ttl"
ONTOLOGY_NAME = "kc_core.ttl"


def packaged() -> dict:
    res = files("knowledgecomplex") / "resources"
    shapes = (res / SHAPES_NAME).read_bytes()
    ont = (res / ONTOLOGY_NAME).read_bytes()
    return {
        "shapes_text": shapes.decode("utf-8"),
        "ontology_text": ont.decode("utf-8"),
        "shapes_sha256": sha256_hex(shapes),
        "ontology_sha256": sha256_hex(ont),
        "shapes_source": f"packaged:knowledgecomplex/resources/{SHAPES_NAME}",
        "ontology_source": f"packaged:knowledgecomplex/resources/{ONTOLOGY_NAME}",
    }
