"""Threshold snapshot: replay the hash chain, recompute every value and refuse anything altered (WC225-R018, R021).

Canonical forms (shared with the Business Platform implementation, which has a test that pins the same vectors):

* event line: ``event_id|request_id|professional_type_id|threshold_key|language|action|old_value|new_value|set_version|``
  ``changed_by|sha256(reason)|loosening`` with numbers in canonical decimal (no exponent, no trailing zeros); an event
  that carries step-up evidence appends ``|stepup|<stepUpRef>|<stepUpAt as epoch seconds>`` (version 2);
* ``row_hash = sha256(prev_hash + event_line)`` and the first ``prev_hash`` is the empty string;
* snapshot digest: sha256 of the lines described in ``snapshot_text``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

SCHEMA = "waooaw.quality-threshold-snapshot/v1"
DEFAULT = "*"


class SnapshotInvalid(RuntimeError):  # noqa: N818 - the failure code is SNAPSHOT_INVALID
    """The snapshot is missing, altered, truncated, or unknown to the Business Platform; the harness refuses to run."""


def canonical_number(value: Any) -> str:
    if value is None or value == "":
        return ""
    text = format(Decimal(str(value)).normalize(), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def event_line(event: Mapping[str, Any]) -> str:
    line = "|".join(
        [
            str(event["eventId"]),
            str(event["requestId"]),
            str(event["professionalTypeId"]),
            str(event["thresholdKey"]),
            str(event["language"]),
            str(event["action"]),
            canonical_number(event.get("oldValue")),
            canonical_number(event.get("newValue")),
            str(event["setVersion"]),
            str(event["changedBy"]),
            sha256_hex(str(event["reason"])),
            "true" if event.get("loosening") else "false",
        ]
    )
    # Version 2 appends the step-up evidence; an event without it keeps the version 1 line (older chains still verify).
    step_up_ref = event.get("stepUpRef")
    if step_up_ref is None:
        return line
    return f"{line}|stepup|{step_up_ref}|{_epoch_seconds(event.get('stepUpAt'))}"


def _epoch_seconds(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, int | float):
        return int(value)
    return int(datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp())


def row_hash(previous: str, event: Mapping[str, Any]) -> str:
    return sha256_hex(previous + event_line(event))


def snapshot_text(snapshot: Mapping[str, Any]) -> str:
    lines = [
        f"schema={SCHEMA}",
        f"setVersion={snapshot['setVersion']}",
        f"scope={snapshot['scope']}",
        f"chainHead={snapshot['chainHead']}",
        f"catalogueDigest={snapshot['catalogueDigest']}",
    ]
    values = sorted(snapshot["values"], key=lambda item: (item["professionalTypeId"], item["key"], item["language"]))
    lines += [
        f"value|{item['professionalTypeId']}|{item['key']}|{item['language']}|{canonical_number(item['value'])}|"
        f"{'true' if item.get('accepted') else 'false'}"
        for item in values
    ]
    return "\n".join(lines)


def snapshot_digest(snapshot: Mapping[str, Any]) -> str:
    return sha256_hex(snapshot_text(snapshot))


def _replay(
    events: list[Mapping[str, Any]], catalogue: Mapping[str, Any]
) -> tuple[str, dict[tuple[str, str, str], dict[str, Any]]]:
    initial = {item["id"]: item for item in catalogue["tunables"]}
    head, overrides = "", {}
    for index, event in enumerate(events):
        if event["prevHash"] != head:
            raise SnapshotInvalid(f"event {index}: prevHash does not continue the chain")
        if row_hash(head, event) != event["rowHash"]:
            raise SnapshotInvalid(f"event {index}: rowHash does not match its content")
        if event["thresholdKey"] not in initial:
            raise SnapshotInvalid(f"event {index}: unknown key {event['thresholdKey']}")
        slot = (event["professionalTypeId"], event["thresholdKey"], event["language"])
        if event["action"] == "SET":
            overrides[slot] = {"value": Decimal(str(event["newValue"])), "accepted": False}
        elif event["action"] == "CLEAR":
            overrides.pop(slot, None)
        elif event["action"] == "ACCEPT":
            overrides[slot] = {"value": Decimal(str(event["newValue"])), "accepted": True}
        head = event["rowHash"]
    return head, overrides


class Snapshot:
    """A verified threshold value set; ``value`` resolves language, then type, then the default row, then the catalogue."""

    def __init__(
        self, raw: Mapping[str, Any], overrides: Mapping[tuple[str, str, str], Mapping[str, Any]], catalogue: Mapping[str, Any]
    ) -> None:
        self.set_version = int(raw["setVersion"])
        self.chain_head = str(raw["chainHead"])
        self.digest = str(raw["digest"])
        self.scope = str(raw["scope"])
        self.receipt_verified = False
        self._overrides = overrides
        self._initial = {item["id"]: Decimal(str(item["initial"])) for item in catalogue["tunables"]}

    def is_founder_snapshot(self) -> bool:
        """A Founder snapshot is a replayed value set past the catalogue initial whose Business Platform receipt was verified."""
        return self.receipt_verified and self.set_version > 0 and self.scope != "initial"

    def value(self, professional_type: str, key: str, language: str = DEFAULT) -> Decimal:
        for slot in (
            (professional_type, key, language),
            (professional_type, key, DEFAULT),
            (DEFAULT, key, language),
            (DEFAULT, key, DEFAULT),
        ):
            if slot in self._overrides:
                return Decimal(self._overrides[slot]["value"])
        return self._initial[key]


def load_snapshot(path: Path, catalogue_path: Path, receipt_path: Path | None = None) -> Snapshot:
    """Load an exported snapshot, replay its chain and refuse a missing, altered or unknown one."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        catalogue_bytes = catalogue_path.read_bytes()
    except OSError as error:
        raise SnapshotInvalid(f"SNAPSHOT_INVALID: {error}") from error
    catalogue = json.loads(catalogue_bytes)
    if raw.get("schema") != SCHEMA:
        raise SnapshotInvalid("SNAPSHOT_INVALID: unknown schema")
    if raw.get("catalogueDigest") != hashlib.sha256(catalogue_bytes).hexdigest():
        raise SnapshotInvalid("SNAPSHOT_INVALID: the catalogue differs from the one the snapshot was exported under")
    head, overrides = _replay(list(raw.get("events", ())), catalogue)
    if head != raw.get("chainHead"):
        raise SnapshotInvalid("SNAPSHOT_INVALID: chainHead does not match the replayed chain (events removed or altered)")
    candidate = Snapshot(raw, overrides, catalogue)
    for item in raw.get("values", ()):
        replayed = overrides.get((item["professionalTypeId"], item["key"], item["language"]))
        if bool(item.get("accepted")) != bool(replayed and replayed["accepted"]):
            raise SnapshotInvalid(f"SNAPSHOT_INVALID: accepted flag of {item['key']} does not follow from the events")
        if canonical_number(item["value"]) != canonical_number(
            candidate.value(item["professionalTypeId"], item["key"], item["language"])
        ):
            raise SnapshotInvalid(f"SNAPSHOT_INVALID: value of {item['key']} does not follow from the events")
    if snapshot_digest(raw) != raw.get("digest"):
        raise SnapshotInvalid("SNAPSHOT_INVALID: digest does not match the content")
    if receipt_path is not None:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if (
            not receipt.get("known")
            or receipt.get("chainHead") != head
            or int(receipt.get("setVersion", -1)) != candidate.set_version
            or ("snapshotDigest" in receipt and receipt["snapshotDigest"] != candidate.digest)
        ):
            raise SnapshotInvalid("SNAPSHOT_INVALID: the Business Platform does not know this snapshot")
        candidate.receipt_verified = True
    return candidate


def initial_snapshot(catalogue_path: Path) -> Snapshot:
    """The value set before any Founder change: every value is the catalogue initial. Runs under it are labelled provisional."""
    catalogue_bytes = catalogue_path.read_bytes()
    raw: dict[str, Any] = {
        "schema": SCHEMA,
        "setVersion": 0,
        "scope": "initial",
        "chainHead": "",
        "catalogueDigest": hashlib.sha256(catalogue_bytes).hexdigest(),
        "values": [],
    }
    raw["digest"] = snapshot_digest(raw)
    return Snapshot(raw, {}, json.loads(catalogue_bytes))
