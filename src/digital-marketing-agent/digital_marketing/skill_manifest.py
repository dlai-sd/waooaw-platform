"""Skill manifest loader: stable ids, catalogue codes, prerequisites, proposal types and scheme-qualified aliases."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.7 (the skill block fields)
# Implements: adr/ADR-071-closed-vocabularies-proposal-kinds-and-stable-skill-ids.md section B
# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §4 SD-12
# Constitutional basis: C-041, C-049, C-059

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONTRACTS = Path(__file__).resolve().parent.parent / "contracts"
STABLE_ID = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
CATALOGUE_CODE = re.compile(r"^[0-9A-Za-z]{1,4}$")
QUALIFIED_ALIAS = re.compile(r"^[a-z][a-z0-9-]{1,31}/[^/]{1,64}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
PAYLOAD_TYPE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
# The closed list of 18 proposal kinds (ADR-071 A). A new kind is an addendum to that ADR, never a manifest edit.
PROPOSAL_KINDS = frozenset(
    {
        "EVENT", "PLAN_NODE", "CONTENT", "PROFILE_LABEL", "FINDING", "DIGEST", "GOAL",
        "PREDICTION", "LESSON",
        "MESSAGE_REPLY", "MESSAGE_OUTBOUND", "OFFER", "CAMPAIGN_BRIEF", "SPEND_PLAN", "BOOKING_REQUEST", "HANDOVER",
        "LEAD_TRANSITION", "CONTACT_FACT",
    }
)  # fmt: skip
BLOCK_FIELDS = frozenset(
    {"skillId", "catalogueCodes", "legacyAliases", "prerequisites", "proposalTypes", "description", "whenToUse"}
)
REQUIRED_BLOCK_FIELDS = ("skillId", "catalogueCodes", "prerequisites", "proposalTypes")
DESCRIPTION_FIELDS = ("description", "whenToUse")
DESCRIPTION_MAX = 400
MISSING_DESCRIPTION = "MISSING_DESCRIPTION"


class ManifestError(ValueError):
    """A skill manifest broke a rule; ``str(error)`` is the stable code."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


class UnknownSkillError(KeyError):
    """Only a stable id resolves a skill: not a catalogue code, not an alias."""


@dataclass(frozen=True)
class ProposalType:
    kind: str
    payload_type: str
    schema_digest: str


@dataclass(frozen=True)
class SkillBlock:
    skill_id: str
    catalogue_codes: tuple[str, ...]
    needs: tuple[str, ...]
    any_of: tuple[tuple[str, ...], ...]
    proposal_types: tuple[ProposalType, ...]
    legacy_aliases: tuple[str, ...]
    description: str | None = None
    when_to_use: str | None = None

    def declares(self, kind: str, payload_type: str) -> bool:
        return any(item.kind == kind and item.payload_type == payload_type for item in self.proposal_types)


class SkillRegistry:
    """The union of the admitted skill blocks. A stable id is the only key; labels and aliases never resolve."""

    def __init__(self, blocks: Sequence[SkillBlock], aliases: Mapping[str, str]) -> None:
        self._blocks = {block.skill_id: block for block in blocks}
        self._aliases = dict(aliases)

    @property
    def skill_ids(self) -> frozenset[str]:
        return frozenset(self._blocks)

    @property
    def aliases(self) -> Mapping[str, str]:
        return dict(self._aliases)

    def block(self, skill_id: str) -> SkillBlock:
        try:
            return self._blocks[skill_id]
        except KeyError:
            raise UnknownSkillError(skill_id) from None


def _require(condition: bool, code: str, detail: str) -> None:
    if not condition:
        raise ManifestError(code, detail)


def _ids(values: Any, where: str) -> tuple[str, ...]:
    _require(isinstance(values, list), "SKILL_BLOCK_INVALID", f"{where} must be a list")
    _require(len(set(values)) == len(values), "SKILL_BLOCK_INVALID", f"{where} must not repeat an id")
    for value in values:
        _require(
            isinstance(value, str) and STABLE_ID.fullmatch(value) is not None,
            "SKILL_BLOCK_INVALID",
            f"{where}: {value!r} is not a stable id",
        )
    return tuple(values)


def parse_skill_block(raw: Mapping[str, Any]) -> SkillBlock:
    """Validate one skill block against SkillBlockIdentityV1_1 (the identity projection; other block fields keep their own schema)."""
    for name in REQUIRED_BLOCK_FIELDS:
        _require(name in raw, "SKILL_BLOCK_FIELD_MISSING", name)
    unknown = set(raw) - BLOCK_FIELDS
    _require(not unknown, "SKILL_BLOCK_INVALID", f"unknown fields {sorted(unknown)}")
    skill_id = raw["skillId"]
    _require(
        isinstance(skill_id, str) and STABLE_ID.fullmatch(skill_id) is not None, "SKILL_BLOCK_INVALID", f"skillId {skill_id!r}"
    )
    codes = raw["catalogueCodes"]
    _require(
        isinstance(codes, list) and 1 <= len(codes) <= 4 and len(set(codes)) == len(codes)
        and all(isinstance(code, str) and CATALOGUE_CODE.fullmatch(code) for code in codes),
        "SKILL_BLOCK_INVALID", f"{skill_id}: catalogueCodes",
    )  # fmt: skip
    aliases = raw.get("legacyAliases", [])
    _require(isinstance(aliases, list) and len(set(aliases)) == len(aliases), "SKILL_BLOCK_INVALID", f"{skill_id}: legacyAliases")
    for alias in aliases:
        _require(isinstance(alias, str), "SKILL_BLOCK_INVALID", f"{skill_id}: alias {alias!r}")
        _require(
            QUALIFIED_ALIAS.fullmatch(alias) is not None, "ALIAS_NOT_QUALIFIED", f"{skill_id}: {alias!r} must be <scheme>/<label>"
        )
    prerequisites = raw["prerequisites"]
    _require(
        isinstance(prerequisites, Mapping) and set(prerequisites) == {"needs", "anyOf"},
        "SKILL_BLOCK_INVALID", f"{skill_id}: prerequisites needs needs and anyOf",
    )  # fmt: skip
    needs = _ids(prerequisites["needs"], f"{skill_id}.needs")
    _require(isinstance(prerequisites["anyOf"], list), "SKILL_BLOCK_INVALID", f"{skill_id}.anyOf must be a list")
    any_of = tuple(_ids(group, f"{skill_id}.anyOf") for group in prerequisites["anyOf"])
    _require(all(any_of), "SKILL_BLOCK_INVALID", f"{skill_id}: an anyOf group must not be empty")
    _require(
        skill_id not in needs and all(skill_id not in group for group in any_of),
        "SKILL_BLOCK_INVALID", f"{skill_id}: a skill cannot need itself",
    )  # fmt: skip
    proposal_types: list[ProposalType] = []
    _require(isinstance(raw["proposalTypes"], list), "SKILL_BLOCK_INVALID", f"{skill_id}: proposalTypes")
    for entry in raw["proposalTypes"]:
        _require(
            isinstance(entry, Mapping) and set(entry) == {"kind", "payloadType", "schemaDigest"},
            "SKILL_BLOCK_INVALID", f"{skill_id}: proposalTypes entry",
        )  # fmt: skip
        _require(
            entry["kind"] in PROPOSAL_KINDS, "PROPOSAL_KIND_UNKNOWN", f"{skill_id}: {entry['kind']!r} is outside the closed list"
        )
        _require(
            isinstance(entry["payloadType"], str) and PAYLOAD_TYPE.fullmatch(entry["payloadType"]) is not None,
            "SKILL_BLOCK_INVALID", f"{skill_id}: payloadType",
        )  # fmt: skip
        _require(
            isinstance(entry["schemaDigest"], str) and DIGEST.fullmatch(entry["schemaDigest"]) is not None,
            "SKILL_BLOCK_INVALID",
            f"{skill_id}: schemaDigest",
        )
        proposal_types.append(ProposalType(entry["kind"], entry["payloadType"], entry["schemaDigest"]))
    _require(
        len({(item.kind, item.payload_type) for item in proposal_types}) == len(proposal_types),
        "SKILL_BLOCK_INVALID", f"{skill_id}: a payload type is declared once per kind",
    )  # fmt: skip
    return SkillBlock(
        skill_id, tuple(codes), needs, any_of, tuple(proposal_types), tuple(aliases),
        _description(raw, "description", skill_id), _description(raw, "whenToUse", skill_id),
    )  # fmt: skip


def _description(raw: Mapping[str, Any], name: str, skill_id: str) -> str | None:
    """Read an optional plain-English field (manifest schemaVersion 1.2); a 1.1 block simply has none."""
    if name not in raw:
        return None
    value = raw[name]
    _require(isinstance(value, str) and 1 <= len(value) <= DESCRIPTION_MAX, "SKILL_BLOCK_INVALID", f"{skill_id}: {name} length")
    if name == "whenToUse":
        _require(value[0].islower(), "SKILL_BLOCK_INVALID", f"{skill_id}: whenToUse must start lower-case")
    return str(value)


def missing_descriptions(manifest: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Report every skill of a manifest that lacks a description or a whenToUse as (skill id, MISSING_DESCRIPTION)."""
    return [
        (str(raw.get("skillId")), MISSING_DESCRIPTION)
        for raw in manifest.get("skills", [])
        if any(not isinstance(raw.get(name), str) or not raw[name].strip() for name in DESCRIPTION_FIELDS)
    ]


def build_registry(
    block_manifests: Sequence[Mapping[str, Any]],
    alias_manifests: Sequence[Mapping[str, Any]] = (),
) -> SkillRegistry:
    """Union the manifests and refuse every collision (ADR-071 B.9).

    Refused: an unqualified alias, an alias under two stable ids, two stable ids for one catalogue code and a stable
    id repeated across manifests. An alias only reports where a retired name went; it never resolves a skill.
    """
    blocks: dict[str, SkillBlock] = {}
    code_owner: dict[str, str] = {}
    alias_owner: dict[str, str] = {}

    def claim_alias(alias: Any, skill_id: str) -> None:
        _require(
            isinstance(alias, str) and QUALIFIED_ALIAS.fullmatch(alias) is not None,
            "ALIAS_NOT_QUALIFIED",
            f"{skill_id}: {alias!r} must be <scheme>/<label>",
        )
        _require(
            alias_owner.setdefault(alias, skill_id) == skill_id, "ALIAS_COLLISION", f"{alias!r} is claimed by two stable ids"
        )

    for manifest in block_manifests:
        for raw in manifest.get("skills", []):
            block = parse_skill_block(raw)
            _require(block.skill_id not in blocks, "SKILL_ID_REPEATED", block.skill_id)
            for code in block.catalogue_codes:
                _require(
                    code_owner.setdefault(code, block.skill_id) == block.skill_id,
                    "CATALOGUE_CODE_COLLISION",
                    f"code {code!r} names two stable ids",
                )
            blocks[block.skill_id] = block
            for alias in block.legacy_aliases:
                claim_alias(alias, block.skill_id)
    for manifest in alias_manifests:
        for entry in manifest.get("skills", []):
            skill_id = entry.get("stableId")
            _require(
                isinstance(skill_id, str) and STABLE_ID.fullmatch(skill_id) is not None,
                "SKILL_BLOCK_INVALID",
                f"stableId {skill_id!r}",
            )
            for alias in entry.get("legacyAliases", []):
                claim_alias(alias, skill_id)
    return SkillRegistry(tuple(blocks.values()), alias_owner)


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_default_registry(contracts: Path = CONTRACTS) -> SkillRegistry:
    """Read the skill blocks and the two manifests that still carry aliases from the admitted image's contracts directory."""
    return build_registry(
        [_read(contracts / "skill-blocks.v1.json")],
        [_read(contracts / "content-social-manifest.v1.json"), _read(contracts / "cde" / "cde-manifest.v1.json")],
    )
