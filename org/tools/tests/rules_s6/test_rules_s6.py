"""The rules that bind every agent live in AGENTS.md (S0/records; the ACE's second call for WP1a R4).

The lead-in and nine bullets that were org/PROTOCOL.md section 6 are in AGENTS.md word for word; section 6 keeps
its heading and points to AGENTS.md, with no copy. A planted AGENTS.md that lacks one bullet fails with the bullet
named; its clean twin passes.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

LEAD_IN = "Every agent, whatever its role:"

# Copied from org/PROTOCOL.md section 6 at origin/dev, whitespace-normalised.
BULLETS = [
    "reads its brief, this section, and the sections its role's definition names; the brief governs inside them;",
    (
        "writes only inside its blast zone, on its branch, in its worktree, except the records the Records row of §12"
        " lets any agent write (an alarm it raises, its postboard questions and answers);"
    ),
    (
        "works test first where it builds: its report shows the new test failing before the change and passing after"
        " it, both outputs pasted;"
    ),
    "reports back to whoever briefed it, never to the chief engineer;",
    (
        'interrogates before escalating: "escalate to me only once there is no path forward that you can stand behind"'
        " (the chief engineer's words, `org/ORG.md`). It reports what it tried and the options left, never a bare"
        " problem;"
    ),
    "raises an alarm at once when one of §13's triggers fires, and never works in the scope of an open alarm;",
    (
        "may make peer asks, post to the postboard and join the watercooler as §15 allows, and takes nothing heard"
        " there as a change to its brief;"
    ),
    "takes part in its PM's debriefs while it is active (§16);",
    "keeps the limits (§11) and leaves no scratch in the tree.",
]

# Words of the lead-in and the nine bullets, bullet markers not counted (counted at origin/dev).
RULE_WORDS = 194
SECTION_6_MAX_WORDS = 40


def norm(text):
    """Collapse every run of whitespace to one space."""
    return " ".join(text.split())


def missing_bullets(agents_text):
    """The lead-in and bullets that AGENTS.md text lacks, one message each, naming the item."""
    flat = norm(agents_text)
    problems = []
    if LEAD_IN not in flat:
        problems.append(f"lead-in missing: {LEAD_IN!r}")
    for n, bullet in enumerate(BULLETS, 1):
        if bullet not in flat:
            problems.append(f"bullet {n} missing: {bullet!r}")
    return problems


def rule_list_words(agents_text):
    """Words from the lead-in through the last bullet, bullet markers dropped; None if either end is absent."""
    flat = norm(agents_text)
    start = flat.find(LEAD_IN)
    end = flat.find(BULLETS[-1])
    if start < 0 or end < 0:
        return None
    span = flat[start : end + len(BULLETS[-1])]
    return len([w for w in span.split() if w != "-"])


def section_6_body(protocol_text):
    """The text under `## 6. Every agent`, up to the next `## ` heading."""
    m = re.search(
        r"^## 6\. Every agent\n(.*?)(?=^## )", protocol_text, re.DOTALL | re.MULTILINE
    )
    return m.group(1) if m else None


def test_agents_md_holds_every_bullet_verbatim():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert missing_bullets(text) == []


def test_rule_list_has_the_original_word_count():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert rule_list_words(text) == RULE_WORDS


def test_protocol_section_6_points_to_agents_md_without_a_copy():
    body = section_6_body((ROOT / "org" / "PROTOCOL.md").read_text(encoding="utf-8"))
    assert body is not None, "heading '## 6. Every agent' not found"
    assert len(body.split()) <= SECTION_6_MAX_WORDS
    assert "AGENTS.md" in body
    flat = norm(body)
    copied = [b for b in BULLETS if b in flat]
    assert copied == [], f"section 6 still copies: {copied}"


def test_planted_defect_names_the_missing_bullet():
    clean = (
        "# x\n\n3. **Rules.**\n   "
        + LEAD_IN
        + "\n"
        + "".join(f"   - {b}\n" for b in BULLETS)
    )
    assert missing_bullets(clean) == []
    assert rule_list_words(clean) == RULE_WORDS
    planted = clean.replace(f"   - {BULLETS[3]}\n", "")
    problems = missing_bullets(planted)
    assert len(problems) == 1
    assert "bullet 4 missing" in problems[0] and BULLETS[3] in problems[0]


def item_2_lines(agents_text):
    """AGENTS.md item 2: from the line starting '2. ' up to the line starting '3. '."""
    lines = agents_text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("2. "))
    end = next(i for i, line in enumerate(lines) if line.startswith("3. "))
    return "\n".join(lines[start:end])


def item_2_points_at_item_3(agents_text):
    item = norm(item_2_lines(agents_text))
    return "item 3" in item and "org/PROTOCOL.md` §6" not in item


def test_agents_md_item_2_points_at_item_3_not_at_section_6():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert item_2_points_at_item_3(text)


def test_item_2_check_refuses_a_planted_defect_and_admits_its_twin():
    clean = "2. **Start**\n   - Read `org/PROTOCOL.md` §12 and item 3 below.\n3. **Rules**\n"
    stale = "2. **Start**\n   - Read `org/PROTOCOL.md` §6, then item 3.\n3. **Rules**\n"
    no_pointer = "2. **Start**\n   - Read your brief.\n3. **Rules**\n"
    assert item_2_points_at_item_3(clean)
    assert not item_2_points_at_item_3(stale)
    assert not item_2_points_at_item_3(no_pointer)
