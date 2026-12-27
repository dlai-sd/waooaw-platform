# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (platform-composed proactive notification; model-composed wording is a deferred enhancement)
# Constitutional basis: C-059, C-101
"""The wording and the declaration of one proactive nudge.

The intelligence decides whether there is a meaningful reason to engage; the wording is the professional's declared line for that reason (data) and delivery is
the Business Platform's: in-app only, deduplicated by the engagement key, honouring the owner's mute. This module names no profession and no reason: the
professional's texts file does."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

MAXIMUM_BODY = 240
MINIMUM_BODY = 3
MAXIMUM_GOAL_CHARACTERS = 60
FALLBACK = "en-IN"
SEVERITY = "INFO"


def load_texts(directory: Path, name: str = "engagement-texts.v1.json") -> Mapping[str, Any]:
    try:
        document = json.loads((directory / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return document if isinstance(document, dict) else {}


def compose(texts: Mapping[str, Any], trigger: str, goal_line: str, language: str = FALLBACK) -> str | None:
    """The declared line for the reason in the owner's language (else the fallback), with the owner's goal line inserted. None when the professional declared
    no line for the reason: nothing is sent rather than something invented."""
    by_trigger = texts.get("texts", {}).get(trigger) if isinstance(texts.get("texts"), Mapping) else None
    if not isinstance(by_trigger, Mapping):
        return None
    fallback = str(texts.get("fallbackLanguage") or FALLBACK)
    line = by_trigger.get(language) or by_trigger.get(fallback)
    if not isinstance(line, str):
        return None
    goal = " ".join(goal_line.split())[:MAXIMUM_GOAL_CHARACTERS]
    body = line.replace("{goal}", goal)[:MAXIMUM_BODY].strip()
    return body if len(body) >= MINIMUM_BODY else None


class AlertTransport(Protocol):
    async def post(
        self, payload: dict[str, Any], key: str, *, tenant_id: str | None = None, relationship_id: str | None = None
    ) -> Mapping[str, Any]: ...


class GoalEngagementNotifier:
    """EngagementNotifier over the platform's alert declaration route. The body names no class and no channel; the platform fixes both."""

    def __init__(self, transport: AlertTransport, texts: Mapping[str, Any]) -> None:
        self._transport, self._texts = transport, texts

    async def deliver(self, tenant_id: str, relationship_id: str, engagement: Mapping[str, Any]) -> bool:
        raw_reading = engagement.get("reading")
        reading: Mapping[str, Any] = raw_reading if isinstance(raw_reading, Mapping) else {}
        body = compose(
            self._texts,
            str(engagement.get("trigger")),
            str(engagement.get("goalLine", "")),
            str(engagement.get("language") or FALLBACK),
        )
        if body is None:
            return False
        raw_next, raw_evidence = reading.get("next"), reading.get("evidence")
        nxt: Mapping[str, Any] = raw_next if isinstance(raw_next, Mapping) else {}
        evidence: Mapping[str, Any] = raw_evidence if isinstance(raw_evidence, Mapping) else {}
        payload: dict[str, Any] = {
            "schemaVersion": "1.0",
            "tenantId": tenant_id,
            "relationshipId": relationship_id,
            "source": "GOAL_ENGAGEMENT",
            "signal": "NUDGE",
            "severity": SEVERITY,
            "period": str(engagement["key"]),
            "goalRef": str(engagement["goalId"]),
            "state": str(reading.get("state") or ""),
            "body": body,
        }
        for name, value in (
            ("nextKind", nxt.get("kind")),
            ("nextSkill", nxt.get("skill")),
            ("evidenceValue", evidence.get("value")),
        ):
            if value not in (None, ""):
                payload[name] = str(value)
        try:
            answer = await self._transport.post(
                payload, str(engagement["key"]), tenant_id=tenant_id, relationship_id=relationship_id
            )
        except Exception:
            return False
        return answer.get("whatsappDecision") in ("CLASS_NOT_ELIGIBLE", "MUTED") or bool(answer.get("alertId"))


__all__ = ["GoalEngagementNotifier", "compose", "load_texts"]
