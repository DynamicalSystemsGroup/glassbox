#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U7): step `hygiene` (R6). The planted inputs first (a file without the notice, a home path, a vendor name, a
# personal name, a file outside the blast zone, a reference from outside, a bare Python command, each with its named finding), then the
# check over the repository: the diff inside the blast zone, the notice on every source file, no reference to the spike from outside
# (docs/design/skeleton-checks cites only LOG.md), no vendor name, home path or personal name, every Python command in the log
# prefixed, and `records.py check` at exit 0. Host only; it reads the repository and writes nothing in it. Bash 3.2 compatible.
# A pass certifies what the lines it prints say; a text scan is a tripwire for the phrasings we write, never a boundary.
set -eu
export UV_PYTHON_PREFERENCE=only-managed
echo "== hygiene: the planted inputs"
uv run --offline --project "$REPO_ROOT" python -I "$SPIKE_DIR/hygiene/hygiene_plants.py"
echo "== hygiene: the repository"
uv run --offline --project "$REPO_ROOT" python -I "$SPIKE_DIR/hygiene/hygiene_check.py" hygiene
