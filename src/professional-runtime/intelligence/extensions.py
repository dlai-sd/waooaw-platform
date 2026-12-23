"""Context extensions: context beyond the shared kinds, declared as AEC domain blocks of kind CONTEXT_EXTENSION and stored as ordinary facts."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-20
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V2
# Constitutional basis: C-059 (Implementation Traceability)
#
# A block declares a JSON schema file and its digest. A fact of the block is keyed `ext.<block_id>.<field>` (the writer's key pattern has no colon),
# written SAID or OBSERVED, and its value must satisfy the block's schema for that field. The shared kinds and the ledger are unchanged. Nothing
# here names a professional: the declarations and the schemas are data.

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from intelligence.reasoning_contract import canonical_digest

KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_.]{1,63}$")
_PART = re.compile(r"^[a-z][a-z0-9_]{0,40}$")
KIND = "CONTEXT_EXTENSION"
PREFIX = "ext"
WRITTEN_AS = ("SAID", "OBSERVED")
_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
}


class ExtensionInvalid(ValueError):  # noqa: N818 - a domain condition: the block or a fact breaks the extension contract
    """A context extension block, its schema, its digest or one of its facts is refused."""


@dataclass(frozen=True)
class ExtensionBlock:
    block_id: str
    schema: Mapping[str, Any]
    digest: str

    @property
    def prefix(self) -> str:
        return f"{PREFIX}.{self.block_id}."

    def fields(self) -> tuple[str, ...]:
        return tuple(sorted(self.schema.get("properties", {})))


def block_slug(block_id: str) -> str:
    """The lower-case form of a declared block id, as it appears in a key."""
    slug = str(block_id).lower()
    if not _PART.fullmatch(slug):
        raise ExtensionInvalid("EXTENSION_BLOCK_ID_INVALID")
    return slug


def fact_key(block_id: str, field: str) -> str:
    """`ext.<block_id>.<field>`, which must fit the writer's key pattern."""
    if not _PART.fullmatch(str(field)):
        raise ExtensionInvalid("EXTENSION_FIELD_INVALID")
    key = f"{PREFIX}.{block_slug(block_id)}.{field}"
    if not KEY_PATTERN.fullmatch(key):
        raise ExtensionInvalid("EXTENSION_KEY_INVALID")
    return key


def load_block(entry: Mapping[str, Any], read_ref: Callable[[str], bytes]) -> ExtensionBlock:
    """One declared CONTEXT_EXTENSION domain block with its schema read from `ref`. The declared digest must be the sha256 of the file's bytes or of
    its canonical form; anything else refuses the block."""
    if entry.get("kind") != KIND:
        raise ExtensionInvalid("EXTENSION_KIND_INVALID")
    block_id = entry.get("blockId") or entry.get("block_id")
    ref, declared = entry.get("ref"), entry.get("digest")
    if not isinstance(block_id, str) or not isinstance(ref, str) or not isinstance(declared, str):
        raise ExtensionInvalid("EXTENSION_BLOCK_INCOMPLETE")
    raw = read_ref(ref)
    try:
        schema = json.loads(raw)
    except ValueError as error:
        raise ExtensionInvalid("EXTENSION_SCHEMA_UNREADABLE") from error
    if not isinstance(schema, dict) or not isinstance(schema.get("properties"), dict) or not schema["properties"]:
        raise ExtensionInvalid("EXTENSION_SCHEMA_INVALID")
    if declared not in ("sha256:" + hashlib.sha256(raw).hexdigest(), canonical_digest(schema)):
        raise ExtensionInvalid("EXTENSION_DIGEST_MISMATCH")
    block = ExtensionBlock(block_slug(block_id), schema, declared)
    for field in block.fields():
        fact_key(block.block_id, field)
    return block


def validate_value(block: ExtensionBlock, field: str, value: Any) -> None:
    """The value must satisfy the block's schema for the field: its type, enumeration, length and range."""
    spec = block.schema.get("properties", {}).get(field)
    if not isinstance(spec, Mapping):
        raise ExtensionInvalid("EXTENSION_FIELD_UNKNOWN")
    accepted = _TYPES.get(str(spec.get("type")))
    if accepted is None or not isinstance(value, accepted) or (isinstance(value, bool) and bool not in accepted):
        raise ExtensionInvalid("EXTENSION_VALUE_TYPE")
    if "enum" in spec and value not in spec["enum"]:
        raise ExtensionInvalid("EXTENSION_VALUE_ENUM")
    if isinstance(value, str) and not int(spec.get("minLength", 0)) <= len(value) <= int(spec.get("maxLength", 200)):
        raise ExtensionInvalid(
            "EXTENSION_VALUE_TOO_LONG" if len(value) > int(spec.get("maxLength", 200)) else "EXTENSION_VALUE_TOO_SHORT"
        )
    if not isinstance(value, (str, bool)):
        if "minimum" in spec and value < spec["minimum"]:
            raise ExtensionInvalid("EXTENSION_VALUE_RANGE")
        if "maximum" in spec and value > spec["maximum"]:
            raise ExtensionInvalid("EXTENSION_VALUE_RANGE")


def extension_facts(
    block: ExtensionBlock,
    values: Mapping[str, Any],
    *,
    provenance: str,
    evidence_ref: str,
    observed_at: str,
) -> list[dict[str, Any]]:
    """The facts to write for one block: one per field, keyed `ext.<block_id>.<field>`, SAID or OBSERVED only."""
    if provenance not in WRITTEN_AS:
        raise ExtensionInvalid("EXTENSION_PROVENANCE_INVALID")
    facts: list[dict[str, Any]] = []
    for field in sorted(values):
        validate_value(block, field, values[field])
        facts.append(
            {
                "key": fact_key(block.block_id, field),
                "provenance": provenance,
                "value": values[field],
                "evidenceRef": evidence_ref,
                "observedAt": observed_at,
            }
        )
    return facts


def freshness_windows(block: ExtensionBlock) -> dict[str, Any]:
    """The freshness window a property declares (`x-freshnessSeconds`), by fact key, for the fact classes."""
    return {
        fact_key(block.block_id, field): spec["x-freshnessSeconds"]
        for field, spec in block.schema.get("properties", {}).items()
        if isinstance(spec, Mapping) and "x-freshnessSeconds" in spec
    }


def extension_blocks(domain_blocks: Sequence[Mapping[str, Any]], read_ref: Callable[[str], bytes]) -> list[ExtensionBlock]:
    """Every CONTEXT_EXTENSION block among an AEC's domain blocks; knowledge blocks are not read here."""
    return [load_block(entry, read_ref) for entry in domain_blocks if entry.get("kind") == KIND]


__all__ = [
    "KEY_PATTERN",
    "KIND",
    "ExtensionBlock",
    "ExtensionInvalid",
    "block_slug",
    "extension_blocks",
    "extension_facts",
    "fact_key",
    "freshness_windows",
    "load_block",
    "validate_value",
]
