"""Shared builders for the WC-224 outcome proof tests. Everything built here is synthetic and says so."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §11 (Milestone A replay set)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R011, WC224-R016
# Constitutional basis: C-049, C-059

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from digital_marketing.outcome_proof import (
    ActorEvidence,
    ApprovedTarget,
    ExperimentEvidence,
    NonExecutionEvidence,
    Observation,
    ObservationContext,
    ObservationKind,
    Origin,
    OwnerExecutionClaim,
    ProposedContent,
    ProviderPending,
    ProviderRejection,
    Session,
    TargetIdentity,
    UntrustedText,
)
from digital_marketing.outcome_proof.capability import SourceClass, VisibilityClass

ROOT = Path(__file__).resolve().parents[3]
SCENARIOS = Path(__file__).resolve().parent / "fixtures" / "wc224" / "outcome-proof-scenarios.v1.json"
UTC = timezone.utc
T0 = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)
URL = "https://rupali.example/about"
ORIGINAL = "Bridal makeup artist in Pune"
APPROVED = "Rupali Bridal Studio is a bridal and party makeup studio at 12 Lake Road, Pune, open Monday to Saturday."


def hours(count: float) -> datetime:
    return T0 + timedelta(hours=count)


def target(**changes: str) -> TargetIdentity:
    values = {
        "page_url": URL,
        "locator": "main section.about p:nth-of-type(1)",
        "field_meaning": "the business description paragraph on the About page",
        "extraction_method": "rendered-text-of-locator",
        "extraction_method_version": "1",
    }
    values.update(changes)
    return TargetIdentity(**values)


def context(**changes: Any) -> ObservationContext:
    values: dict[str, Any] = {
        "url": URL,
        "retrieved_at": T0,
        "rendering_method": "BROWSER_RENDERED",
        "response_status": 200,
        "browser_family": "chromium",
        "browser_version": "124.0",
        "viewport": "1280x800",
        "session": Session.ANONYMOUS,
        "cache_conditions": "ORDINARY",
    }
    values.update(changes)
    return ObservationContext(**values)


def raw_context(**changes: Any) -> ObservationContext:
    values: dict[str, Any] = {
        "rendering_method": "RAW_HTTP",
        "browser_family": "NOT_APPLICABLE",
        "browser_version": "NOT_APPLICABLE",
        "viewport": "NOT_APPLICABLE",
    }
    values.update(changes)
    return context(**values)


def observation(text: str, at: datetime = T0, oid: str = "obs_1", **changes: Any) -> Observation:
    """An anonymous, rendered, public view of the target field: the only kind that can support VERIFIED."""
    values: dict[str, Any] = {
        "observation_id": oid,
        "kind": ObservationKind.ANONYMOUS_PUBLIC_VIEW,
        "provider": "site.anonymous_public_view",
        "adapter_version": "synthetic-1",
        "renderer": "chromium 124.0",
        "api_version": None,
        "source_is_api": False,
        "field": "website.target_text",
        "source_class": SourceClass.CONSUMER_FACING,
        "visibility_class": VisibilityClass.ANONYMOUS_PUBLIC_VIEW,
        "observed_at": at,
        "target": target(),
        "context": context(retrieved_at=at),
        "content": UntrustedText(text),
        "origin": Origin.SYNTHETIC,
    }
    values.update(changes)
    return Observation(**values)


def raw_observation(text: str, at: datetime, oid: str = "obs_raw") -> Observation:
    return observation(
        text,
        at,
        oid,
        kind=ObservationKind.RAW_HTTP_RESPONSE,
        provider="site.raw_http",
        renderer=None,
        context=raw_context(retrieved_at=at),
    )


def approved(text: str = APPROVED, at: datetime | None = None, version: int = 1) -> ApprovedTarget:
    return ApprovedTarget.approve(text, approved_at=at or hours(1), version=version, approver_ref="owner_rupali")


def claim(at: datetime | None = None) -> OwnerExecutionClaim:
    return OwnerExecutionClaim(claimed_at=at or hours(2), claimant_ref="owner_rupali")


def proposal(text: str = APPROVED) -> ProposedContent:
    return ProposedContent(text=text, proposed_at=hours(0.5))


def evidence(later: tuple[Observation, ...] = (), with_claim: bool = True, **changes: Any) -> ExperimentEvidence:
    values: dict[str, Any] = {
        "original": observation(ORIGINAL),
        "approved": approved(),
        "execution_claim": claim() if with_claim else None,
        "observations": later,
    }
    values.update(changes)
    return ExperimentEvidence(**values)


def load_scenarios() -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    return loaded


def build_observation(spec: dict[str, Any], original_text: str) -> Observation | ProposedContent:
    at = hours(spec.get("atHours", 3))
    if spec.get("kind") == "PROPOSED_CONTENT":
        return ProposedContent(text=spec["text"], proposed_at=at)
    text = original_text if spec["text"] == "@original" else spec["text"]
    context_changes: dict[str, Any] = dict(spec.get("context", {}))
    target_changes: dict[str, str] = dict(spec.get("target", {}))
    if spec.get("kind") == "RAW_HTTP_RESPONSE":
        return raw_observation(text, at)
    return observation(
        text, at, spec.get("id", "obs_2"), target=target(**target_changes), context=context(retrieved_at=at, **context_changes)
    )


def build_scenario(case: dict[str, Any]) -> tuple[ExperimentEvidence, datetime]:
    original_text = case["original"]
    approved_text = case["approved"]
    items = tuple(build_observation(spec, original_text) for spec in case.get("observations", []))
    flags = case.get("flags", {})
    values: dict[str, Any] = {
        "original": observation(original_text),
        "approved": approved(approved_text),
        "execution_claim": claim(hours(case["claimAtHours"])) if "claimAtHours" in case else None,
        "observations": items,
    }
    if flags.get("rejection"):
        values["provider_rejection"] = ProviderRejection(hours(3), "provider_review")
    if flags.get("pending"):
        values["provider_pending"] = ProviderPending(hours(3), "provider_review")
    if flags.get("nonExecution"):
        values["non_execution"] = NonExecutionEvidence(hours(3), "deployment_log")
    if flags.get("actor"):
        values["actor_evidence"] = ActorEvidence(flags["actor"], "deployment_log")
    return ExperimentEvidence(**values), hours(case.get("nowHours", 4))
