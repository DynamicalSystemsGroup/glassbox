"""Reading YAML and JSON lines: PyYAML's safe loader, with times kept as text (the schemas test them as text)."""

import json
import re

import yaml

YamlError = yaml.YAMLError


class _Loader(yaml.SafeLoader):
    pass


# Drop the implicit timestamp resolver: `ts: 2026-12-31` stays a string, as the schemas expect.
_Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def load_yaml(text: str):
    return yaml.load(text, Loader=_Loader)


_FRONT = re.compile(r"\A---[ \t]*\r?\n(.*?\r?\n)?---[ \t]*(?:\r?\n|\Z)", re.DOTALL)


def split_frontmatter(text: str) -> str | None:
    """The YAML between the leading `---` lines of a markdown file, or None when there is none."""
    m = _FRONT.match(text)
    if not m:
        return None
    return m.group(1) or ""


def read_jsonl(text: str):
    """Yield (line number, object, None) for each line, or (line number, None, error) for one that is not JSON."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()  # the final newline ends the last line; it does not start another
    for n, raw in enumerate(lines, 1):
        try:
            yield n, json.loads(raw), None
        except ValueError as e:
            yield n, None, str(e)
