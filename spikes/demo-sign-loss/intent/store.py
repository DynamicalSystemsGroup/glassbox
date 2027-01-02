"""THROWAWAY SPIKE (S0/WP23-U5): the confirmation store (R17). Host code only; the store location is always a parameter.

Layout under a store directory: `confirmations/NNNN-<12 hex>.json` and `revisions/NNNN-<12 hex>.json`, plus the delivered
README. Records are written once, never replaced (`safeio.write_new`), and read back with every entry checked: a symlink, a
hard link, a stray file, a changed record or a record whose self-hash does not match is a problem, and a store with a problem
is "not established", never "confirmed".

Only the designated user confirms. The designated user is a ROLE in `designated_user.json`; `confirm` compares the asserted
identity with that role. This checks the asserted identity against the configured role; it does not authenticate a person:
anyone who can write a file here can forge one, and the store's record hash is an integrity check, not a signature.

Nothing is confirmed by default, by a commit, by an assistant or by a test. No function here has a default store, and the
delivered store (`intent/store/`) holds no confirmation.
"""

from __future__ import annotations

import datetime
import errno
import hashlib
import json
import os
import pathlib
import re
import stat

from intent import labels, safeio

CONFIRMATION = "glassbox.intent.confirmation"
REVISION = "glassbox.intent.revision"
DIRS = {CONFIRMATION: "confirmations", REVISION: "revisions"}
NAME = re.compile(r"(\d{4})-([0-9a-f]{12})\.json\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
ROOT_FILES = {"README.md"}
CLAIM_FIELDS = ("claim_id", "claim_version", "expression", "domain", "quantifier", "hypotheses", "assumptions")


class ConfirmationRefused(Exception):
    """A confirmation (or a write to the store) was refused; nothing was written."""


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def record_hash(record: dict) -> str:
    return hashlib.sha256(_canonical({k: v for k, v in record.items() if k != "record_sha256"}).encode("utf-8")).hexdigest()


def binding(claim: dict) -> dict:
    """What a confirmation is tied to: the expression, domain, assumptions, and the claim and reflection ids and versions."""
    missing = [k for k in (*CLAIM_FIELDS, "reflection") if k not in claim]
    if missing:
        raise ConfirmationRefused(f"the claim lacks {', '.join(missing)}")
    return {**{k: claim[k] for k in CLAIM_FIELDS}, "reflection": claim["reflection"]}


def binding_digest(claim: dict) -> str:
    return hashlib.sha256(_canonical(binding(claim)).encode("utf-8")).hexdigest()


def designated_role(config_path) -> str:
    try:
        data = json.loads(pathlib.Path(config_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise ConfirmationRefused(f"the designated-user file cannot be read: {err}") from err
    role = data.get("role") if isinstance(data, dict) else None
    if not isinstance(role, str) or not role.strip():
        raise ConfirmationRefused("the designated-user file names no role: nobody can confirm")
    return role


def evidence_links(root, rels) -> list[dict]:
    """Links to the evidence a confirmation was shown: each file's path (relative to the root) and SHA-256."""
    out = []
    for rel in rels:
        p = pathlib.PurePosixPath(rel)
        if p.is_absolute() or ".." in p.parts:
            raise ConfirmationRefused(f"evidence path {rel!r} is not relative to the root")
        path = pathlib.Path(root) / p
        if path.is_symlink() or not path.is_file():
            raise ConfirmationRefused(f"evidence file {rel} is missing or not a regular file")
        out.append({"path": p.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return out


def _read_linked(root, rel: str) -> tuple[bytes | None, str]:
    """(bytes, "") of a linked file, or (None, reason). Safe read, in the pattern of `explore/safeio.py`: the path must be relative
    with no `..`; the root is opened as a directory and each component below it with O_NOFOLLOW, so a symlink anywhere on the path,
    or a last component that is not a regular file, is refused; the file is opened non-blocking (a FIFO cannot hang the read) and
    checked with `fstat` on the open descriptor."""
    if not isinstance(rel, str) or not rel:
        return None, "the link names no path"
    p = pathlib.PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or "\\" in rel or "\x00" in rel:
        return None, "the path is absolute or contains `..` (outside the root)"
    fd = -1
    try:
        fd = os.open(os.fspath(root), os.O_RDONLY | os.O_DIRECTORY)
        for part in p.parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        name = p.parts[-1]
        st = os.lstat(name, dir_fd=fd)
        if stat.S_ISLNK(st.st_mode):
            return None, "the file is now a symlink"
        if not stat.S_ISREG(st.st_mode):
            return None, "the file is not a regular file"
        leaf = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            if not stat.S_ISREG(os.fstat(leaf).st_mode):
                return None, "the file is not a regular file"
            with os.fdopen(os.dup(leaf), "rb") as handle:
                return handle.read(), ""
        finally:
            os.close(leaf)
    except FileNotFoundError:
        return None, "the file is missing"
    except NotADirectoryError:
        return None, "a directory on the path is a symlink or not a directory"
    except OSError as err:
        if err.errno == errno.ELOOP:
            return None, "a directory on the path or the file is a symlink"
        return None, f"the file cannot be read safely: {err.strerror or type(err).__name__}"
    finally:
        if fd >= 0:
            os.close(fd)


def check_evidence(root, evidence: list[dict]) -> list[dict]:
    """For each recorded link, whether the file is still the one linked: `changed` is True unless the file, read safely, has the
    recorded SHA-256. A missing, unreadable, non-regular or symlinked file, or a path outside the root, is changed."""
    out = []
    for link in evidence:
        recorded = link.get("sha256")
        data, reason = _read_linked(root, link.get("path"))
        current = hashlib.sha256(data).hexdigest() if data is not None else None
        if data is not None and current != recorded:
            reason = "the file's SHA-256 differs from the one recorded"
        out.append(
            {
                "path": link.get("path"),
                "recorded_sha256": recorded,
                "current_sha256": current,
                "changed": current is None or current != recorded,
                "reason": reason,
            }
        )
    return out


def _now(now) -> str:
    return now if now else datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


# ---- reading -------------------------------------------------------------------------------------------------------


def _read_dir(store_dir: pathlib.Path, kind: str, problems: list[str], role=None) -> list[dict]:
    directory = store_dir / DIRS[kind]
    try:
        st = os.lstat(directory)
    except FileNotFoundError:
        return []
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        problems.append(f"{DIRS[kind]}/ is a symlink or not a directory")
        return []
    records = []
    for entry in sorted(os.listdir(directory)):
        path = directory / entry
        where = f"{DIRS[kind]}/{entry}"
        st = os.lstat(path)
        match = NAME.match(entry)
        if stat.S_ISLNK(st.st_mode):
            problems.append(f"{where} is a symlink")
        elif not stat.S_ISREG(st.st_mode):
            problems.append(f"{where} is not a regular file")
        elif st.st_nlink > 1:
            problems.append(f"{where} has {st.st_nlink} links (a hard link to another file?)")
        elif not match:
            problems.append(f"{where} is not a record name (unexpected entry)")
        else:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as err:
                problems.append(f"{where} is unreadable: {err}")
                continue
            if not isinstance(data, dict) or data.get("record_type") != kind:
                problems.append(f"{where} is not a {kind} record")
            elif data.get("record_sha256") != record_hash(data):
                problems.append(f"{where}: record_sha256 does not match the content (changed after it was written)")
            elif data.get("seq") != int(match.group(1)) or not data["record_sha256"].startswith(match.group(2)):
                problems.append(f"{where}: the file name does not match the record's seq and hash")
            else:
                found = _check_fields(data, where, role) if kind == CONFIRMATION else _check_time(data, where)
                problems.extend(found)
                if not found:
                    data["_file"] = f"{DIRS[kind]}/{entry}"
                    records.append(data)
    # the sequence starts at 1, has no gap, and time never runs backwards: a deleted or back-dated record shows
    if [r["seq"] for r in records] != list(range(1, len(records) + 1)):
        problems.append(f"{DIRS[kind]}/: seq is not 1..{len(records)} without a gap (a record is missing, or was added out of order)")
    try:
        stamps = [_parse_time(r["timestamp"]) for r in records]
        if any(b < a for a, b in zip(stamps, stamps[1:])):
            problems.append(f"{DIRS[kind]}/: timestamp goes backwards between records")
    except (TypeError, ValueError):  # a mix of naive and aware times, or one that is not a time: fail closed
        problems.append(f"{DIRS[kind]}/: timestamps cannot be compared (a time zone is missing or a time is malformed)")
    return records


def _parse_time(text):
    return datetime.datetime.fromisoformat(text)


def _check_time(data: dict, where: str) -> list[str]:
    try:
        when = _parse_time(data.get("timestamp"))
    except (TypeError, ValueError):
        return [f"{where}: timestamp is not a time"]
    return [] if when.tzinfo is not None else [f"{where}: timestamp has no time zone"]


def _check_fields(data: dict, where: str, role) -> list[str]:
    """What a confirmation record must say for itself. The self-hash is not a signature, so every field is checked."""
    out = _check_time(data, where)
    by = data.get("confirmed_by")
    if role is not None:
        if not isinstance(by, dict) or by.get("identity") != role:
            out.append(f"{where}: confirmed_by.identity is not the designated role")
        if not isinstance(by, dict) or by.get("role") != role:
            out.append(f"{where}: confirmed_by.role is not the designated role")
    if not isinstance(data.get("words"), str) or not data["words"].strip():
        out.append(f"{where}: words are empty")
    try:
        digest = binding_digest({**data["claim"], "reflection": data["reflection"]})
    except (KeyError, TypeError, ConfirmationRefused):
        out.append(f"{where}: the claim or reflection is malformed")
    else:
        if data.get("binding_sha256") != digest:
            out.append(f"{where}: binding_sha256 is not the digest of the record's own claim and reflection")
    evidence = data.get("evidence")
    if not isinstance(evidence, list) or not evidence or not all(
        isinstance(e, dict) and isinstance(e.get("path"), str) and HEX64.match(str(e.get("sha256", ""))) for e in evidence
    ):
        out.append(f"{where}: evidence is not a non-empty list of path and SHA-256 links")
    return out


def load_history(store_dir, role=None) -> tuple[list[dict], list[dict], list[str]]:
    """(confirmations, revisions, problems), each list in seq order. A store that does not exist is empty.

    With `role` (the designated role) a confirmation must also name that role as its identity and role."""
    store_dir = pathlib.Path(store_dir)
    problems: list[str] = []
    try:
        st = os.lstat(store_dir)
    except FileNotFoundError:
        return [], [], []
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        return [], [], ["the store is a symlink or not a directory"]
    for entry in sorted(os.listdir(store_dir)):
        if entry not in ROOT_FILES and entry not in DIRS.values():
            problems.append(f"{entry} is an unexpected entry in the store")
    confirmations = _read_dir(store_dir, CONFIRMATION, problems, role)
    revisions = _read_dir(store_dir, REVISION, problems)
    return confirmations, revisions, problems


EVIDENCE_CHANGED = "the evidence this confirmation linked has changed since"


def confirmation_state(confirmations: list[dict], claim: dict, root) -> dict:
    """pending | confirmed | not confirmed for `claim`, with every earlier record kept as history with its links.

    A record stands only if its claim binding matches AND every file it linked still has the SHA-256 recorded (`check_evidence`,
    read from `root`). `matches_current` is the claim binding alone; `evidence_changed` and `evidence_check` (which link
    changed) are per record."""
    digest = binding_digest(claim)
    history = [
        {
            "seq": c["seq"],
            "file": c["_file"],
            "timestamp": c["timestamp"],
            "claim_id": c["claim"]["claim_id"],
            "claim_version": c["claim"]["claim_version"],
            "reflection_id": c["reflection"]["id"],
            "reflection_version": c["reflection"]["version"],
            "assumptions": c["claim"]["assumptions"],
            "binding_sha256": c["binding_sha256"],
            "evidence": c["evidence"],
            "words": c["words"],
            "matches_current": c["binding_sha256"] == digest,
        }
        for c in confirmations
    ]
    for h in history:
        h["evidence_check"] = check_evidence(root, h["evidence"])
        h["evidence_changed"] = any(e["changed"] for e in h["evidence_check"])
    if not history:
        return {"state": labels.PENDING, "text": labels.INTENT_PENDING, "history": [], "confirmed": None}
    matching = [h for h in history if h["matches_current"]]
    # Strict reading of "every linked file": only the LATEST record matching the claim can stand. If its links changed, an older
    # matching record with unchanged links does not stand in for it; a later confirmation of the new evidence does.
    standing = [h for h in matching[-1:] if not h["evidence_changed"]]
    if matching and not standing:
        return {
            "state": labels.NOT_CONFIRMED,
            "text": (
                f"not confirmed: {EVIDENCE_CHANGED}. The claim is the one confirmed, but a linked file is not the one the "
                "confirmation was shown; a new confirmation is required. The earlier record stays as history, with each link's check."
            ),
            "history": history,
            "confirmed": None,
        }
    if standing:
        latest = standing[-1]
        return {
            "state": labels.CONFIRMED,
            "text": f"confirmed by {latest['file']}: the designated user's words are tied to this claim and reflection version",
            "history": history,
            "confirmed": latest,
        }
    return {
        "state": labels.NOT_CONFIRMED,
        "text": (
            "not confirmed: the claim, domain, assumptions or reflection version changed since the last confirmation; "
            "a new confirmation is required. The earlier record stays as history, with its links."
        ),
        "history": history,
        "confirmed": None,
    }


# ---- writing -------------------------------------------------------------------------------------------------------


def _write_record(store_dir, kind: str, record: dict) -> dict:
    """Seal and write one record (never replacing); returns the record as written, with its file."""
    record = dict(record)
    record["record_sha256"] = record_hash(record)
    name = f"{record['seq']:04d}-{record['record_sha256'][:12]}.json"
    data = (json.dumps(record, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        safeio.write_new(pathlib.Path(store_dir) / DIRS[kind], name, data)
    except safeio.UnsafeWrite as err:
        raise ConfirmationRefused(f"the store refused the write: {err}") from err
    except OSError as err:
        raise ConfirmationRefused(f"the store cannot be written: {err}") from err
    return {**record, "_file": f"{DIRS[kind]}/{name}"}


def _checked_history(store_dir, role=None):
    confirmations, revisions, problems = load_history(store_dir, role=role)
    if problems:
        raise ConfirmationRefused("the store has a problem, so nothing is written: " + "; ".join(problems))
    return confirmations, revisions


def confirm(store_dir, paths, *, identity, words, evidence, claim=None, now=None) -> dict:
    """Record the designated user's confirmation of the CURRENT claim, derived here from the records (`choices.current_claim`).

    A `claim` that is passed must be that claim (same binding), or the confirmation is refused. Refused (nothing written)
    for any other identity. The identity check compares the asserted identity with the configured role; it does not
    authenticate a person."""
    from intent import choices  # imported here because choices imports this module

    role = designated_role(paths.designated)
    if not isinstance(identity, str) or identity != role:
        raise ConfirmationRefused("only the designated user confirms: no identity, or not the configured role")
    if not isinstance(words, str) or not words.strip():
        raise ConfirmationRefused("a confirmation keeps the user's own words: none were given")
    if (
        not isinstance(evidence, list)
        or not evidence
        or not all(isinstance(e, dict) and isinstance(e.get("path"), str) and HEX64.match(str(e.get("sha256", ""))) for e in evidence)
    ):
        raise ConfirmationRefused("a confirmation links the evidence it was shown: path and SHA-256 for each")
    confirmations, _ = _checked_history(store_dir, role)
    try:
        current = choices.current_claim(paths, store_dir)
    except Exception as err:
        raise ConfirmationRefused(f"the current claim cannot be loaded from the records: {type(err).__name__}: {err}") from err
    if claim is not None and binding_digest(claim) != binding_digest(current):
        raise ConfirmationRefused("the claim given is not the current claim derived from the records")
    claim = current
    bound = binding(claim)
    stamp = _now(now)
    try:
        when = _parse_time(stamp)
        if when.tzinfo is None:
            raise ValueError("no time zone")
        backwards = bool(confirmations) and when < _parse_time(confirmations[-1]["timestamp"])
    except (TypeError, ValueError) as err:
        raise ConfirmationRefused(f"the timestamp {stamp!r} is not a time with a zone: {err}") from err
    if backwards:
        raise ConfirmationRefused("the timestamp is before the last confirmation's: time does not run backwards")
    record = {
        "record_type": CONFIRMATION,
        "schema": "s0-wp23-confirmation-1",
        "seq": max([c["seq"] for c in confirmations], default=0) + 1,
        "confirmed_by": {"identity": identity, "role": role, "check": labels.IDENTITY_CHECK},
        "words": words,
        "claim": {k: bound[k] for k in CLAIM_FIELDS},
        "reflection": bound["reflection"],
        "binding_sha256": binding_digest(claim),
        "timestamp": stamp,
        "evidence": [{"path": e["path"], "sha256": e["sha256"]} for e in evidence],
    }
    return _write_record(store_dir, CONFIRMATION, record)


def record_revision(store_dir, result: dict, *, record: str, now=None) -> dict:
    """Record that a choice (magnitude or cancellation) made its claim the current one. Not a confirmation."""
    claim = result.get("claim") if isinstance(result, dict) else None
    if result.get("choice") not in ("magnitude", "cancellation") or not isinstance(claim, dict):
        raise ValueError("only a choice that yields a claim (magnitude, cancellation) is a revision")
    if claim.get("record") != record:
        raise ValueError(f"the claim was made from {claim.get('record')!r}, not {record!r}")
    _, revisions = _checked_history(store_dir)
    previous = revisions[-1] if revisions else None
    return _write_record(
        store_dir,
        REVISION,
        {
            "record_type": REVISION,
            "schema": "s0-wp23-revision-1",
            "seq": (previous["seq"] if previous else 0) + 1,
            "choice": result["choice"],
            "record": record,
            "assumptions": claim["assumptions"],
            "claim_id": claim["claim_id"],
            "claim_version": claim["claim_version"],
            "reflection": claim["reflection"],
            "previous": {"claim_id": previous["claim_id"], "claim_version": previous["claim_version"]} if previous else None,
            "timestamp": _now(now),
        },
    )
