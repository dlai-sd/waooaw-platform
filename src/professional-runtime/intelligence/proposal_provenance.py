"""What a proposal was produced under, read from the professional's own skill manifest (WC229-R031).

The runtime names no skill and no profession: it finds, in the manifest the professional shipped, the one skill block that declares the proposal's kind and payload type, and
reports that skill, the professional version this run was bound to (the mandate's, never the latest) and the digest of the payload schema the manifest pins for the type. A
proposal that matches no block, or more than one, or names no payload type, gets no provenance: it stays unpinned and the platform never defaults it."""

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.4 (WC229-R031)
# Constitutional basis: C-049, C-059, C-063

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

MANIFEST = "skill-blocks.v1.json"


class ProposalProvenance:
    def __init__(self, directory: Path | None, professional_version: str | None) -> None:
        self._version = professional_version or None
        self._types: dict[tuple[str, str], list[tuple[str, str]]] = {}
        if directory is None:
            return
        try:
            skills = json.loads((directory / MANIFEST).read_text(encoding="utf-8")).get("skills", [])
        except (OSError, ValueError):
            return
        for skill in skills if isinstance(skills, list) else []:
            if not isinstance(skill, Mapping) or not skill.get("skillId"):
                continue
            for entry in skill.get("proposalTypes", ()):
                if isinstance(entry, Mapping) and entry.get("kind") and entry.get("payloadType") and entry.get("schemaDigest"):
                    key = (str(entry["kind"]), str(entry["payloadType"]))
                    self._types.setdefault(key, []).append((str(skill["skillId"]), str(entry["schemaDigest"])))

    def for_proposal(self, proposal: Mapping[str, Any]) -> dict[str, str] | None:
        from proposal_applier import canonical_proposal

        proposal = canonical_proposal(proposal)
        kind, payload_type = proposal.get("kind"), proposal.get("payloadType")
        if not isinstance(kind, str) or not isinstance(payload_type, str):
            return None
        matches = self._types.get((kind, payload_type), [])
        if len(matches) != 1:
            return None
        skill_id, digest = matches[0]
        found = {"skillId": skill_id, "schemaDigest": digest}
        if self._version:
            found["professionalVersion"] = self._version
        return found


__all__ = ["ProposalProvenance"]
