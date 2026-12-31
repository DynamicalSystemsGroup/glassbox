"""The schema registry: org/schemas/*.schema.yaml, with `$ref` resolved across files (S0/WP2a R1).

PyYAML reads the files, `jsonschema` validates and `referencing` (jsonschema's own resolver) finds a `$ref` such as
`_defs.schema.yaml#/$defs/utc` by the file name each schema gives as its `$id`. Nothing here reimplements either.
"""

from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from recordslib.errors import ToolError
from recordslib.yamlio import YamlError, load_yaml

DEFS = "_defs.schema.yaml"


class SchemaRegistry:
    def __init__(self, schemas_dir: Path):
        self.dir = Path(schemas_dir)
        if not self.dir.is_dir():
            raise ToolError(f"cannot read the schemas: {self.dir} is not a directory")
        self._schemas: dict[str, object] = {}
        self._invalid: dict[str, str] = {}
        for f in sorted(self.dir.glob("*.yaml")):
            try:
                self._schemas[f.name] = load_yaml(f.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, YamlError) as e:
                raise ToolError(f"cannot read schema {f.name}: {e}") from e
        resources = []
        for name, schema in self._schemas.items():
            if isinstance(schema, (dict, bool)):
                resources.append(
                    (
                        name,
                        Resource.from_contents(
                            schema, default_specification=DRAFT202012
                        ),
                    )
                )
        self._registry = Registry().with_resources(resources)
        for name, schema in self._schemas.items():
            try:
                Draft202012Validator.check_schema(schema)
            except SchemaError as e:
                self._invalid[name] = e.message

    def exists(self, name: str) -> bool:
        return name in self._schemas

    def invalid(self, name: str) -> str | None:
        """Why a schema is not a valid JSON Schema, or None."""
        return self._invalid.get(name)

    def validate(self, name: str, instance):
        """Yield (JSON path, message) for each way `instance` breaks the schema `name`, in path order."""
        validator = Draft202012Validator(self._schemas[name], registry=self._registry)
        for err in sorted(
            validator.iter_errors(instance),
            key=lambda e: [str(p) for p in e.absolute_path],
        ):
            yield _pointer(err.absolute_path), err.message

    def validate_def(self, name: str, instance):
        """Validate against one definition of _defs.schema.yaml (a package id, a unit id, ...)."""
        wrapper = {"$ref": f"{DEFS}#/$defs/{name}"}
        validator = Draft202012Validator(wrapper, registry=self._registry)
        for err in validator.iter_errors(instance):
            yield _pointer(err.absolute_path), err.message


def _pointer(path) -> str:
    return "/" + "/".join(str(p) for p in path) if path else "/"
