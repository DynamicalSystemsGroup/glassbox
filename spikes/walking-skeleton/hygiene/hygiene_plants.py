# THROWAWAY SPIKE (S0/WP7-U7): the planted inputs of the hygiene check (R6) and of findings-cite (R7, R8's sentences). Each plant is a
# small input built in memory or in a scratch directory (nothing planted is in the tree), and the named check must report the named
# finding for it; the control (the clean input) must report none. A plant refused for another name, or accepted, fails this step,
# and so does a count of plants below the floor. The vendor names and the personal name are built from fragments here, never
# written whole, so that this file passes its own scan.
# Usage: hygiene_plants.py   (no arguments; run from hygiene/steps/hygiene.sh through uv)
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hygiene_check as hc

FLOOR = 24
failures = []
passed = []


def report(name, ok, text):
    if ok:
        passed.append(name)
        print("ok: plant '" + name + "': " + text)
    else:
        failures.append(name)
        print("FAIL: plant '" + name + "': " + text)


def names(found):
    return sorted({f[0] for f in found})


def must_find(name, want, found, note):
    got = names(found)
    report(
        name,
        want in got,
        note
        + (" -> " + ", ".join(got) if got else " -> nothing found")
        + (" (wanted " + want + ")" if want not in got else ""),
    )


def clean(name, found, note):
    report(
        name,
        not found,
        note + (" -> " + ", ".join(names(found)) if found else " -> nothing found"),
    )


def main():
    vendor = "cla" + "ude"
    personal = "Zarg" + "ham"
    home = "/Us" + "ers/someone/work"
    # the notice
    with tempfile.TemporaryDirectory(prefix="u7-hyg-") as tmp:
        root = pathlib.Path(tmp)
        (root / "a.sh").write_text(
            "#!/usr/bin/env bash\n# THROWAWAY SPIKE (S0/WP7-U1): a step\necho hi\n"
        )
        (root / "b.py").write_text("# THROWAWAY SPIKE (S0/WP7-U5): a check\nprint(1)\n")
        (root / "c.rs").write_text(
            "// throwaway spike (S0/WP7-U2): lower case is fine\nfn main() {}\n"
        )
        (root / "d.lean").write_text("-- THROWAWAY SPIKE (S0/WP7-U4): a claim\n")
        (root / "e.sh").write_text("#!/usr/bin/env bash\necho no notice here\n")
        (root / "f.py").write_text(
            "\n" * 12 + "# THROWAWAY SPIKE (S0/WP7-U5): too far down\n"
        )
        (root / "g.toml").write_text("not a source file\n")
        clean(
            "notice-control",
            hc.notice_findings(root, ["a.sh", "b.py", "c.rs", "d.lean", "g.toml"]),
            "four files with the notice, a manifest that is not a source file",
        )
        must_find(
            "notice-missing-sh",
            "no-notice",
            hc.notice_findings(root, ["e.sh"]),
            "a shell file without the notice",
        )
        must_find(
            "notice-too-late",
            "no-notice",
            hc.notice_findings(root, ["f.py"]),
            "a notice after line 12",
        )
        fixtures = root / "spikes/walking-skeleton/lean-real/test/fixtures"
        fixtures.mkdir(parents=True)
        (fixtures / "breach-planted.lean").write_text(
            "-- a planted input of a scan: no notice, by design\n"
        )
        (fixtures / "other-planted.lean").write_text(
            "-- the same, but not on the list of exact paths\n"
        )
        clean(
            "notice-exempt-exact",
            hc.notice_findings(
                root,
                ["spikes/walking-skeleton/lean-real/test/fixtures/breach-planted.lean"],
            ),
            "a listed planted fixture",
        )
        must_find(
            "notice-exempt-narrow",
            "no-notice",
            hc.notice_findings(
                root,
                ["spikes/walking-skeleton/lean-real/test/fixtures/other-planted.lean"],
            ),
            "a fixture next to it that is not listed",
        )
        must_find(
            "notice-missing-file",
            "no-notice",
            hc.notice_findings(root, ["absent.py"]),
            "a listed file that does not exist",
        )
    # the scans of text
    clean(
        "text-control",
        hc.text_findings(
            "x.md",
            "Lean v4.37.0 on linux/arm64, the cache in /cache, scratch in /tmp.\n",
        ),
        "an ordinary line",
    )
    must_find(
        "home-path",
        "home-path",
        hc.text_findings("x.md", "see " + home + "/file\n"),
        "an absolute home path",
    )
    must_find(
        "home-path-linux",
        "home-path",
        hc.text_findings("x.md", "at /ho" + "me/someone/x\n"),
        "a Linux home path",
    )
    must_find(
        "vendor-name",
        "vendor-name",
        hc.text_findings("x.md", "asked " + vendor.capitalize() + " to draft it\n"),
        "a vendor name",
    )
    must_find(
        "vendor-name-upper",
        "vendor-name",
        hc.text_findings("x.md", vendor.upper() + "\n"),
        "a vendor name in capitals",
    )
    must_find(
        "personal-name",
        "personal-name",
        hc.text_findings("x.md", "by " + personal + "\n"),
        "a personal name",
    )
    must_find(
        "personal-name-lower",
        "personal-name",
        hc.text_findings("x.md", personal.lower() + "\n"),
        "a personal name in lower case",
    )
    # the blast zone
    clean(
        "zone-control",
        hc.zone_findings(
            [
                "spikes/walking-skeleton/LOG.md",
                "docs/design/skeleton-findings.md",
                "docs/design/skeleton-checks/check_rows.py",
                "ops/briefs/S0-WP7-U7-brief.md",
            ]
        ),
        "paths inside the zone",
    )
    must_find(
        "zone-outside-src",
        "outside-zone",
        hc.zone_findings(["spikes/walking-skeleton/LOG.md", "src/lib.rs"]),
        "a file under src/",
    )
    must_find(
        "zone-outside-doc",
        "outside-zone",
        hc.zone_findings(["docs/glossary.md"]),
        "a design document that is not this package's",
    )
    must_find(
        "zone-other-rows",
        "outside-zone",
        hc.zone_findings(["docs/design/skeleton-checks/rows/wp4b.rows.yaml"]),
        "another package's rows file",
    )
    must_find(
        "zone-sibling-spike",
        "outside-zone",
        hc.zone_findings(["spikes/walking-skeleton-x/a.sh"]),
        "a sibling directory that only starts with the name",
    )
    # references from outside the spike
    clean(
        "ref-control",
        hc.reference_findings(
            "docs/design/skeleton-checks/x.yaml",
            "cites spikes/walking-skeleton/LOG.md only\n",
        ),
        "the log",
    )
    must_find(
        "ref-run-sh",
        "outside-reference",
        hc.reference_findings(
            "docs/design/skeleton-checks/x.yaml", "see spikes/walking-skeleton/run.sh\n"
        ),
        "a path into the spike that is not the log",
    )
    must_find(
        "ref-directory",
        "outside-reference",
        hc.reference_findings(
            "docs/design/skeleton-findings.md",
            "the code is in spikes/walking-skeleton/ now\n",
        ),
        "the spike directory",
    )
    must_find(
        "ref-from-src",
        "outside-reference",
        hc.reference_findings("src/lib.rs", "// uses spikes/walking-skeleton/pool\n"),
        "product code naming the spike",
    )
    # the Python commands of the log
    prefix = "UV_PYTHON_PREFERENCE=only-managed uv run"
    clean(
        "python-control",
        hc.python_command_findings(
            "LOG.md",
            "Run `"
            + prefix
            + " pytest -n 2 -q` and `"
            + prefix
            + " docs/design/skeleton-checks/check_rows.py x`, and read `safe_untar.py`.\n",
        ),
        "commands with the prefix and a file name",
    )
    must_find(
        "python-bare",
        "python-command",
        hc.python_command_findings("LOG.md", "Run `python3 check.py` first.\n"),
        "a bare python3",
    )
    must_find(
        "python-pytest",
        "python-command",
        hc.python_command_findings("LOG.md", "Run `pytest -q` first.\n"),
        "a bare pytest",
    )
    must_find(
        "python-uv-no-prefix",
        "python-command",
        hc.python_command_findings("LOG.md", "Run `uv run pytest` first.\n"),
        "uv run without the managed-python variable",
    )
    must_find(
        "python-pip",
        "python-command",
        hc.python_command_findings("LOG.md", "```\n$ pip install x\n```\n"),
        "pip in a fenced block",
    )
    # findings-cite
    ids = {"E07", "E11", "E14"}
    sentences = "`blocked` holds only for the pinned v4.37.0, is not a proof, and the separate process is the default."
    good = (
        "### F01 Passthrough\n- calls: LD1\n- cites: E07\n\n### F06 Where the library runs\n- calls: LD1-library\n- cites: E14\n\n"
        + sentences
        + "\n"
    )
    clean(
        "cite-control",
        hc.findings_cite_findings(good, ids),
        "two findings with entries, the LD1 sentences present",
    )
    must_find(
        "cite-none",
        "finding-no-cite",
        hc.findings_cite_findings(
            good + "\n### F09 Uncited\n- calls: LD1\n\nA claim with no entry.\n", ids
        ),
        "a finding that cites no entry",
    )
    must_find(
        "cite-absent-entry",
        "finding-cite-missing",
        hc.findings_cite_findings(
            good + "\n### F09 Wrong\n- calls: LD1\n- cites: E99\n", ids
        ),
        "a finding citing an entry that is not in the log",
    )
    must_find(
        "cite-no-findings",
        "no-findings",
        hc.findings_cite_findings("# Findings\n\nNothing numbered.\n", ids),
        "a document with no findings",
    )
    lacking = good.replace("is not a proof, ", "")
    must_find(
        "cite-ld1-sentence-1",
        "ld1-sentences",
        hc.findings_cite_findings(lacking, ids),
        "the LD1 finding without 'is not a proof'",
    )
    must_find(
        "cite-ld1-sentence-2",
        "ld1-sentences",
        hc.findings_cite_findings(
            good.replace("holds only for the pinned v4.37.0", "holds for any Lean"), ids
        ),
        "the LD1 finding without 'only for the pinned v4.37.0'",
    )
    must_find(
        "cite-ld1-sentence-3",
        "ld1-sentences",
        hc.findings_cite_findings(
            good.replace(
                "the separate process is the default", "the in-process form is fine"
            ),
            ids,
        ),
        "the LD1 finding without 'the separate process is the default'",
    )
    must_find(
        "cite-no-ld1-finding",
        "ld1-sentences",
        hc.findings_cite_findings(
            "### F01 Passthrough\n- calls: LD1\n- cites: E07\n", ids
        ),
        "no finding for the library location at all",
    )
    if len(passed) < FLOOR:
        failures.append("floor")
        print(
            "FAIL: only "
            + str(len(passed))
            + " plants passed, at least "
            + str(FLOOR)
            + " required"
        )
    print(
        "hygiene_plants: "
        + str(len(passed))
        + " plants behaved, "
        + str(len(failures))
        + " failure(s)"
    )
    return 1 if failures else 0


sys.exit(main())
