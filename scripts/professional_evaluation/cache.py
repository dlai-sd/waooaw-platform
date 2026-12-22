# Implements: architecture/reference/components/professional-intelligence-ef-architectural-direction.md §5 (rule 3)
# Constitutional basis: C-059 (Implementation Traceability)
"""A run-result cache keyed by the complete identity of a run; a reused result records ``cacheHit`` and the key digest."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from .budget import INTERIM_STAGES, SpendLedger

PER_CANDIDATE_STAGES = frozenset({"cd", "ce", "cf"})


class CacheRefusedError(ValueError):
    """A cached entry may not serve this request (another candidate, or not final evidence)."""


@dataclass(frozen=True)
class CacheKey:
    scenario_set_version: str
    scenario_digest: str
    input_digest: str
    prompt_digest: str
    model_id: str
    provider: str
    seed: int
    threshold_snapshot_digest: str
    chain_head: str
    binding: Mapping[str, Any]  # candidate commit, professional id and version, admission, manifest, skill, layer digests

    def digest(self) -> str:
        body = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def candidate(self) -> str:
        return str(self.binding.get("candidateCommit", ""))


class ResultCache:
    """Reuse only on an identical complete key; C-D, C-E and C-F results never cross candidates."""

    def __init__(self) -> None:
        self._entries: dict[str, dict[str, Any]] = {}

    def put(self, key: CacheKey, stage: str, result: Mapping[str, Any]) -> None:
        self._entries[key.digest()] = {"stage": stage, "candidate": key.candidate(), "result": dict(result)}

    def lookup(self, key: CacheKey, stage: str) -> dict[str, Any] | None:
        entry = self._entries.get(key.digest())
        if entry is None:
            return None
        if stage in PER_CANDIDATE_STAGES and (not key.candidate() or entry["candidate"] != key.candidate()):
            raise CacheRefusedError("a candidate-bound result is never reused across candidates")
        if stage == "cf" and entry["stage"] != "cf":
            raise CacheRefusedError("C-F evidence is produced fresh at the exact final candidate")
        return {**entry["result"], "cacheHit": True, "cacheKeyDigest": key.digest()}

    def get_or_run(self, key: CacheKey, stage: str, ledger: SpendLedger, run: Callable[[], Mapping[str, Any]]) -> dict[str, Any]:
        """A hit costs nothing; a miss passes the cumulative cap check before the live call and is then stored."""
        hit = self.lookup(key, stage)
        if hit is not None:
            return hit
        ledger.assert_live_allowed()
        result = dict(run())
        self.put(key, stage, result)
        return {**result, "cacheHit": False, "cacheKeyDigest": key.digest()}


def is_final_evidence(stage: str, label: str) -> bool:
    """An INTERIM result, or any C-D or C-E result, is never final evidence."""
    return label != "INTERIM" and stage not in INTERIM_STAGES
