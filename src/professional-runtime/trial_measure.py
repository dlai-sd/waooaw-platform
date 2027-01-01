# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5 and §6.9 (WC220-R068, WC220-R039)
# Constitutional basis: C-001, C-059, C-101
"""Measured cost of the trial's own calls: every planner model call and every observation read records what it really cost.

The record is the measurement the Founder-reviewed cost report is built from: paise, tokens and latency per call, kept against the reservation the
call was made under (the settlement through the spend port carries the same paise as `actual_paise`). Each record is one bounded, structured log
line and one entry in a small in-process window the billing side can read; it holds identifiers, enumerations and numbers only, never a page, an
owner message, a prompt or a completion. Domain-neutral: nothing here knows which agent or which business it is measuring.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from collections import deque
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import ROUND_CEILING, Decimal
from typing import Any

logger = logging.getLogger("trial.measure")
# Measurements are how the Founder replaces assumed prices with real ones. The runtime configures no INFO output, so without its own handler every
# measurement was silently dropped; this logger writes to stderr (the container log) at INFO and no further.
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

KIND_MODEL = "model"
KIND_OBSERVE = "observe"
KINDS = (KIND_MODEL, KIND_OBSERVE)
MAXIMUM_RECORDS = 2000
MAXIMUM_TEXT = 64


def paise_from_rupees(rupees: float) -> int:
    """Whole paise from a measured rupee amount, rounded up so a measured cost is never understated."""
    return max(0, int((Decimal(str(rupees)) * 100).to_integral_value(rounding=ROUND_CEILING)))


# One pricing basis (WC236-R008): the AI Runtime approved rate artifact (schemaVersion 1.0, INR, CEIL_COMPONENT_PER_MILLION, input and output paise per
# million tokens), the same values the Business Platform binding uses (one Terraform variable). Those rates are the institutional cost of a call; the
# customer charge is that cost (no markup in a trial) and the provider's invoice is reconciled separately. A missing or invalid rate raises
# RateUnavailable: there is no upper-bound fallback and a charge is never raised silently.
RATE_SCHEMA_VERSION = "1.0"
RATE_ROUNDING = "CEIL_COMPONENT_PER_MILLION"


class RateUnavailable(RuntimeError):  # noqa: N818 (named for the condition, as the other refusal classes of this module)
    """No approved model rate is configured (or its digest disagrees); the call cannot be priced."""


def _configured_rate(name: str) -> int:
    try:
        value = int(os.environ.get(name, ""))
    except ValueError:
        raise RateUnavailable(name) from None
    if value <= 0:
        raise RateUnavailable(name)
    return value


def rate_artifact_digest(input_rate: int, output_rate: int) -> str:
    """The digest the AI Runtime computes over the resolved rates of an approved binding."""
    artifact = {
        "schemaVersion": RATE_SCHEMA_VERSION,
        "currency": "INR",
        "rounding": RATE_ROUNDING,
        "inputPaisePerMillion": input_rate,
        "outputPaisePerMillion": output_rate,
    }
    body = json.dumps(artifact, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(body).hexdigest()


def approved_rates() -> tuple[int, int]:
    """(input, output) paise per million tokens from the approved artifact; TRIAL_MODEL_RATE_DIGEST, when set, must match it."""
    input_rate = _configured_rate("TRIAL_MODEL_INPUT_PAISE_PER_MILLION")
    output_rate = _configured_rate("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION")
    digest = os.environ.get("TRIAL_MODEL_RATE_DIGEST", "")
    if digest and digest != rate_artifact_digest(input_rate, output_rate):
        raise RateUnavailable("TRIAL_MODEL_RATE_DIGEST")
    return input_rate, output_rate


def paise_from_tokens(input_tokens: int, output_tokens: int) -> int:
    """What a call used, priced at the approved rates with each component rounded up (the Business Platform rounding). Raises RateUnavailable when no
    approved rate is configured."""
    input_rate, output_rate = approved_rates()
    return -(-(max(0, input_tokens) * input_rate) // 1_000_000) + -(-(max(0, output_tokens) * output_rate) // 1_000_000)


@dataclass(frozen=True)
class Measured:
    """One call. `measured` is False when the amount is the reservation itself because the call reported no cost of its own."""

    kind: str
    relationship_id: str
    source: str
    paise: int
    reserved_paise: int
    input_tokens: int
    output_tokens: int
    latency_ms: int
    reads: int
    from_cache: bool
    measured: bool
    outcome: str
    reservation_id: str
    at: str


class MeasureLog:
    """A bounded window of the latest measurements, newest last, safe to read from the billing side while the planner writes."""

    def __init__(self, maximum: int = MAXIMUM_RECORDS) -> None:
        self._records: deque[Measured] = deque(maxlen=maximum)
        self._lock = threading.Lock()

    def record(
        self,
        kind: str,
        relationship_id: str,
        source: str,
        *,
        paise: int,
        reserved_paise: int = 0,
        input_tokens: int = 0,
        output_tokens: int = 0,
        latency_ms: int = 0,
        reads: int = 0,
        from_cache: bool = False,
        measured: bool = True,
        outcome: str = "OK",
        reservation_id: str = "",
    ) -> Measured:
        item = Measured(
            kind if kind in KINDS else KIND_OBSERVE,
            str(relationship_id)[:MAXIMUM_TEXT],
            str(source)[:MAXIMUM_TEXT],
            max(0, int(paise)),
            max(0, int(reserved_paise)),
            max(0, int(input_tokens)),
            max(0, int(output_tokens)),
            max(0, int(latency_ms)),
            max(0, int(reads)),
            bool(from_cache),
            bool(measured),
            str(outcome)[:MAXIMUM_TEXT],
            str(reservation_id)[:MAXIMUM_TEXT],
            datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        with self._lock:
            self._records.append(item)
        logger.info("trial.measure %s", json.dumps(asdict(item), separators=(",", ":"), sort_keys=True))
        return item

    def recent(self, relationship_id: str | None = None) -> list[Measured]:
        with self._lock:
            records = list(self._records)
        return [item for item in records if relationship_id is None or item.relationship_id == relationship_id]

    def totals(self, relationship_id: str | None = None) -> dict[str, Any]:
        """Sums by kind for the billing side: the paise really spent, the tokens, the live reads and the time taken."""
        return summarise(self.recent(relationship_id))


def summarise(records: Iterable[Measured]) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "calls": 0,
        "paise": 0,
        "inputTokens": 0,
        "outputTokens": 0,
        "reads": 0,
        "latencyMs": 0,
        "byKind": {},
    }
    for item in records:
        totals["calls"] += 1
        totals["paise"] += item.paise
        totals["inputTokens"] += item.input_tokens
        totals["outputTokens"] += item.output_tokens
        totals["reads"] += item.reads
        totals["latencyMs"] += item.latency_ms
        kind = totals["byKind"].setdefault(item.kind, {"calls": 0, "paise": 0, "unmeasuredCalls": 0})
        kind["calls"] += 1
        kind["paise"] += item.paise
        kind["unmeasuredCalls"] += 0 if item.measured else 1
    return totals


MEASURES = MeasureLog()

__all__ = [
    "KIND_MODEL",
    "KIND_OBSERVE",
    "MEASURES",
    "MeasureLog",
    "Measured",
    "RateUnavailable",
    "approved_rates",
    "paise_from_rupees",
    "paise_from_tokens",
    "rate_artifact_digest",
    "summarise",
]
