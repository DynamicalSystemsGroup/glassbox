"""THROWAWAY SPIKE (S0/WP23-U6): `run.sh views`. Regenerates views/index.html and views/out/open.json from the records.

Host code only, no container: both outputs are trusted, so nothing that runs artefact code writes them. Each goes through
U4's `explore.safeio` (a symlink, directory or hard link at an output name is refused, and so is a symlinked output directory).
Exit 0 when both files were written and read back byte for byte; a section whose records did not validate still renders (as
"not established", with its cause) and is a result, not a failure.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import sys

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from explore import safeio  # noqa: E402
from views import build, open_record  # noqa: E402

dump_open = open_record.dump
DEFAULT_PAGE_DIR = _SPIKE.joinpath("views")
DEFAULT_OUT_DIR = _SPIKE.joinpath("views", "out")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="regenerate views/index.html and views/out/open.json from the records")
    parser.add_argument("--page-dir", default=str(DEFAULT_PAGE_DIR), help="where index.html goes")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR), help="where open.json goes")
    parser.add_argument("--timeout", type=float, default=120.0, help="seconds each status checker may take")
    args = parser.parse_args(argv)
    page = build.build_page(timeout=args.timeout)
    files = (
        (pathlib.Path(args.page_dir), "index.html", page.html.encode("utf-8")),
        (pathlib.Path(args.out_dir), "open.json", dump_open(page.open)),
    )
    try:
        for directory, name, data in files:
            safeio.write_file(directory, name, data)
    except safeio.UnsafeWrite as err:
        print(f"views: FAILED: {err}", file=sys.stderr)
        return 1
    for directory, name, data in files:
        if (directory / name).read_bytes() != data:
            print(f"views: FAILED: {directory / name} does not read back as written", file=sys.stderr)
            return 1
        print(f"views: wrote {directory / name}  {len(data)} bytes  sha256 {hashlib.sha256(data).hexdigest()}")
    for s in page.statuses:
        print(f"views: {s['title']:<38} {s['state']}" + (f"  (cause: {s['cause']})" if s.get("cause") else ""))
    print("views: every status, label and number on the page comes from the records and intent/labels.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
