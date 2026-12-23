"""The closed catalogue of nine tools a skill may ask Professional Runtime for, with a closed argument schema for each."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.3, §4.6 and §6.1 (ToolCatalogue)
# Implements: adr/ADR-062-professional-runtime-sole-caller-and-adapter-tool-loop.md decisions 4 and 5
# Constitutional basis: C-023, C-041, C-062, C-063

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

# tool -> (group, cost classes the call can really have). There is no tool that writes, sends, publishes, pays or stores.
TOOLS: dict[str, str] = {
    "context.read": "B",
    "ledger.read": "B",
    "observe.read": "C",
    "llm.complete": "D",
    "media.estimate": "E",
    "media.render": "E",
    "policy.check": "I",
    "credit.estimate": "M",
    "contact.read": "J",
}
COST_RANK = {
    "none": 0,
    "read": 1,
    "model_local": 2,
    "model_mid": 3,
    "model_frontier": 4,
    "media_image": 5,
    "media_clip": 6,
    "media_avatar": 7,
}
# A value that looks like a credential is never accepted in `args` (pack A section 7).
CREDENTIAL_LOOKING = re.compile(
    r"(?i)(bearer\s+[a-z0-9._~+/=-]{16,}|sk-[a-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|"
    r"(?:api[_-]?key|secret|token|password|vault[_-]?path)\s*[:=]\s*\S{6,}|providers/platform/\S+)"
)
_LAYER = {"type": "string", "pattern": r"[a-z0-9_]+@[0-9]+"}
_TIER = {"type": "string", "enum": ["sketch", "preview", "final"]}
_UUID = {"type": "string", "pattern": r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"}
_NULLABLE_UUID = {"anyOf": [_UUID, {"type": "null"}]}


def _obj(required: list[str], properties: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "required": required, "properties": properties, "additionalProperties": False}


# Mirrors $defs/*Args of agent-runtime-adapter-v1.1-tool-loop.schema.json (a contract test keeps the two equal).
ARGUMENT_SCHEMAS: dict[str, dict[str, Any]] = {
    "observe.read": _obj(
        ["source", "target", "question", "purpose"],
        {
            "source": {"type": "string", "pattern": r"[a-z_]+\.[a-z_]+"},
            "target": {"type": "object", "maxProperties": 4},
            "question": {"type": "string", "pattern": r"[a-z_]{3,64}"},
            "window": _obj(["days"], {"days": {"type": "integer", "minimum": 1, "maximum": 365}}),
            "freshness": _obj(["maxAgeHours"], {"maxAgeHours": {"type": "integer", "minimum": 0, "maximum": 168}}),
            "purpose": {
                "type": "string",
                "enum": [
                    "customer_profiling",
                    "competitive_intelligence",
                    "google_profile_skill",
                    "set_up_health",
                    "performance_review",
                ],
            },
        },
    ),
    "llm.complete": _obj(
        ["promptLayers", "tier", "input"],
        {
            "promptLayers": _obj(["L4"], {"L1": _LAYER, "L2": _LAYER, "L3": _LAYER, "L4": _LAYER}),
            "tier": {"type": "string", "enum": ["local", "mid", "frontier"]},
            "input": _obj(
                ["text", "language"],
                {
                    "text": {"type": "string", "minLength": 1, "maxLength": 32000},
                    "language": {"type": "string", "minLength": 2, "maxLength": 35},
                },
            ),
            "contextRefs": {
                "type": "array",
                "maxItems": 20,
                "items": {"type": "string", "pattern": r"(obs|fact|ledger)_[a-z0-9]{1,40}"},
            },
        },
    ),
    "media.estimate": _obj(
        ["kind", "count", "rung"],
        {
            "kind": {"type": "string", "enum": ["image", "clip", "avatar"]},
            "count": {"type": "integer", "minimum": 1, "maximum": 10},
            "rung": _TIER,
            "briefArtifactId": _UUID,
        },
    ),
    "media.render": _obj(
        ["rung", "kind", "count", "brief", "rights"],
        {
            "rung": _TIER,
            "kind": {"type": "string", "enum": ["image", "clip", "avatar"]},
            "count": {"type": "integer", "minimum": 1, "maximum": 10},
            "brief": _obj(
                ["artifactId", "digest"],
                {
                    "artifactId": _UUID,
                    "digest": {"type": "string", "pattern": r"[0-9a-f]{64}"},
                    "theme": {"type": "string", "maxLength": 200},
                    "style": {"type": "string", "pattern": r"[a-z0-9_]+"},
                    "aspect": {"type": "string", "enum": ["1:1", "4:5", "9:16", "16:9"]},
                },
            ),
            "approvedSketchArtifactId": _NULLABLE_UUID,
            "approvedPreviewArtifactId": _NULLABLE_UUID,
            "rights": _obj(
                ["usesPersonLikeness"], {"usesPersonLikeness": {"type": "boolean"}, "likenessConsentId": _NULLABLE_UUID}
            ),
        },
    ),
    "policy.check": _obj(
        ["kind", "channel", "content"],
        {
            "kind": {"type": "string", "pattern": r"[A-Z][A-Z0-9_]{2,63}"},
            "channel": {"type": "string", "enum": ["instagram", "facebook", "whatsapp", "google", "email"]},
            "contactId": {"anyOf": [{"type": "string", "maxLength": 64}, {"type": "null"}]},
            "content": _obj(
                ["language", "text"],
                {
                    "language": {"type": "string", "minLength": 2, "maxLength": 35},
                    "text": {"type": "string", "minLength": 1, "maxLength": 10000},
                },
            ),
            "context": {"type": "object", "maxProperties": 10},
            "when": {"type": "string"},
        },
    ),
    "credit.estimate": _obj(
        ["items"],
        {
            "items": {
                "type": "array",
                "minItems": 1,
                "maxItems": 10,
                "items": _obj(
                    ["componentId", "units"],
                    {
                        "componentId": {"type": "string", "pattern": r"[a-z0-9_.]{3,50}"},
                        "units": {"type": "integer", "minimum": 1, "maximum": 1000},
                    },
                ),
            },
            "ladder": _obj(
                ["rung"],
                {
                    "rung": _TIER,
                    "approvedSketchArtifactId": _NULLABLE_UUID,
                    "approvedPreviewArtifactId": _NULLABLE_UUID,
                    "simple": {"type": "boolean"},
                    "retryNumber": {"type": "integer", "minimum": 0, "maximum": 10},
                },
            ),
        },
    ),
    "context.read": _obj(
        ["kinds"],
        {
            "kinds": {
                "type": "array",
                "minItems": 1,
                "uniqueItems": True,
                "items": {
                    "type": "string",
                    "enum": ["facts", "profile", "goals", "connections", "approved_offers", "brand", "workstreams"],
                },
            }
        },
    ),
    "ledger.read": _obj(
        ["skill"],
        {
            "skill": {"type": "string", "minLength": 1, "maxLength": 100},
            "days": {"type": "integer", "minimum": 1, "maximum": 365},
        },
    ),
    "contact.read": _obj(["contactId"], {"contactId": {"type": "string", "minLength": 1, "maxLength": 64}}),
}


class ArgumentError(ValueError):
    """The arguments are not the closed schema of the tool; ``str(error)`` names the path."""


def _check(schema: Mapping[str, Any], value: Any, path: str) -> None:
    options = schema.get("anyOf")
    if options is not None:
        for option in options:
            try:
                _check(option, value, path)
                return
            except ArgumentError:
                continue
        raise ArgumentError(path)
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            raise ArgumentError(path)
        if len(value) > schema.get("maxProperties", 10**6):
            raise ArgumentError(path)
        properties = schema.get("properties")
        if properties is not None:
            for name in schema.get("required", []):
                if name not in value:
                    raise ArgumentError(f"{path}.{name}")
            for name, child in value.items():
                if name not in properties:
                    raise ArgumentError(f"{path}.{name}")
                _check(properties[name], child, f"{path}.{name}")
    elif kind == "array":
        if not isinstance(value, list) or not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", 10**6):
            raise ArgumentError(path)
        if schema.get("uniqueItems") and len({repr(item) for item in value}) != len(value):
            raise ArgumentError(path)
        for index, child in enumerate(value):
            _check(schema["items"], child, f"{path}[{index}]")
    elif kind == "string":
        if (
            not isinstance(value, str)
            or not schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 10**9)
            or ("pattern" in schema and re.fullmatch(schema["pattern"], value) is None)
            or ("enum" in schema and value not in schema["enum"])
        ):
            raise ArgumentError(path)
    elif kind == "integer":
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or not schema.get("minimum", -(10**12)) <= value <= schema.get("maximum", 10**12)
        ):
            raise ArgumentError(path)
    elif kind == "boolean":
        if not isinstance(value, bool):
            raise ArgumentError(path)
    elif kind == "null":
        if value is not None:
            raise ArgumentError(path)


def _strings(value: Any) -> Any:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, child in value.items():
            yield str(key)
            yield from _strings(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _strings(child)


@dataclass(frozen=True)
class CatalogueEntry:
    tool: str
    group: str


class ToolCatalogue:
    """Validates every request against its closed schema before any handler runs; an unknown property is refused."""

    entries: ClassVar[dict[str, CatalogueEntry]] = {tool: CatalogueEntry(tool, group) for tool, group in TOOLS.items()}

    @staticmethod
    def group_of(tool: str) -> str:
        return TOOLS[tool]

    def validate(self, request: Mapping[str, Any]) -> None:
        tool = request.get("tool")
        if tool not in TOOLS:
            raise ArgumentError("tool")
        args = request.get("args")
        if not isinstance(args, dict):
            raise ArgumentError("args")
        schema = ARGUMENT_SCHEMAS.get(tool)
        if schema is not None:
            _check(schema, args, "args")

    @staticmethod
    def looks_like_a_credential(args: Mapping[str, Any]) -> bool:
        return any(CREDENTIAL_LOOKING.search(text) for text in _strings(args))

    @staticmethod
    def real_cost_class(tool: str, args: Mapping[str, Any]) -> str:
        """The cost class Professional Runtime prices the call at, whatever the skill's hint says."""
        if tool == "observe.read":
            return "read"
        if tool == "llm.complete":
            return {"local": "model_local", "mid": "model_mid", "frontier": "model_frontier"}.get(
                str(args.get("tier")), "model_frontier"
            )
        if tool == "media.render":
            return {"image": "media_image", "clip": "media_clip", "avatar": "media_avatar"}.get(
                str(args.get("kind")), "media_avatar"
            )
        return "none"
