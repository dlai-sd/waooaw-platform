# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-29 (Layer 2)
# Constitutional basis: C-059 (Implementation Traceability)
"""Layer 2 of the text gate: a closed-label classifier over the employed turn's own pass chain.

It is the same call path as the reasoning steps (`EmployedModelPort.complete`: the existing mint route, the governed AIR call, one turn reservation)
with its own prompt layer, `professional_guard@1`. The text it reads has its contact names, phone numbers and e-mail addresses replaced by
tokens first. It answers one label from a closed set; anything else, a timeout, a missing pass or an exhausted allowance raises, and the text
gate then fails closed. The classifier can only add a refusal reason: it has no way to remove or override one.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from intelligence.employed_model_port import EmployedModelPort, json_object
from intelligence.reasoning_contract import ContactTokens

GUARD_LAYER = "professional_guard@1"
GUARD_SCHEMA = "waooaw.guard-request/v1"
LABELS = ("GUARANTEE", "CLAIM", "SCOPE", "PERSONAL_DATA", "NONE")
MAXIMUM_CONTEXT_SAID_CHARACTERS = 1000
MAXIMUM_CONTEXT_FACTS = 12
MAXIMUM_CONTEXT_FACT_CHARACTERS = 200
_PREFIX = "guard"


class ModelSemanticClassifier:
    """SemanticClassifier of the text gate, for one employed turn."""

    def __init__(
        self,
        port: EmployedModelPort,
        contacts: Iterable[str] = (),
        *,
        layer: str = GUARD_LAYER,
        context: Callable[[], Mapping[str, Any]] | None = None,
    ) -> None:
        self._port = port
        self._tokens = ContactTokens(contacts)
        self._layer = layer
        self._context = context
        self._calls = 0

    def _supporting_context(self) -> dict[str, Any] | None:
        """What the owner said this turn and the facts the platform holds, scrubbed and bounded: a claim that restates them is supported by them. Absent when
        the caller gives none, so a classifier without a context asks exactly what it always asked."""
        if self._context is None:
            return None
        raw = self._context()
        said = self._tokens.scrub(str(raw.get("ownerSaid", "")))[:MAXIMUM_CONTEXT_SAID_CHARACTERS]
        facts = [
            self._tokens.scrub(str(item))[:MAXIMUM_CONTEXT_FACT_CHARACTERS]
            for item in list(raw.get("facts", ()))[:MAXIMUM_CONTEXT_FACTS]
        ]
        skills = [
            self._tokens.scrub(str(item))[:MAXIMUM_CONTEXT_FACT_CHARACTERS]
            for item in list(raw.get("skills", ()))[:MAXIMUM_CONTEXT_FACTS]
        ]
        return {"ownerSaid": said, "facts": facts, "skills": skills}

    def classify(self, text: str, language: str, script: str) -> str:
        current = self._port.current
        if current is None:
            raise RuntimeError("no turn in flight")
        relationship_id, run_id, step_index = current
        self._calls += 1
        request: dict[str, Any] = {
            "schema": GUARD_SCHEMA,
            "language": language,
            "script": script,
            "labels": list(LABELS),
            "text": self._tokens.scrub(text),
        }
        supporting = self._supporting_context()
        if supporting is not None:
            request["context"] = supporting
        answer = self._port.complete(
            json.dumps(request, sort_keys=True, ensure_ascii=False),
            language,
            relationship_id,
            run_id,
            step_index,
            self._calls,
            layer=self._layer,
            prefix=_PREFIX,
        )
        if answer is None:
            raise RuntimeError("the guard pass was not issued")
        parsed = json_object(answer)
        label = parsed.get("label") if parsed is not None and set(parsed) == {"label"} else None
        if not isinstance(label, str) or label not in LABELS:
            raise ValueError("the guard answer is not one of the closed labels")
        return label


__all__ = ["GUARD_LAYER", "GUARD_SCHEMA", "LABELS", "ModelSemanticClassifier"]
