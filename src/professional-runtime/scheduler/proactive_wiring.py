# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (composition of the proactive review; off unless its own switch is exactly true)
# Constitutional basis: C-023, C-059, C-063
"""Composes the proactive review from the professional's declared data and the signed Business Platform routes. Nothing here runs unless the scheduler and
`ProactiveEngagement__Enabled` are both on; absent either, the scheduler's worker is exactly what it was."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from execution_timeline import StopBarrier
from intelligence.discovery import discover
from intelligence.engagement_notice import GoalEngagementNotifier, load_texts
from intelligence.goal_progress import availability_of
from intelligence.skill_readiness import skill_catalogue_from, skill_views
from intelligence.wiring import skill_readiness_from_snapshot
from owner_notifications import alert_transport
from scheduler.gateway import (
    ENGAGEMENT_CONTEXT_OPERATION,
    ENGAGEMENT_CONTEXT_PURPOSE,
    ENGAGEMENT_CONTEXT_ROUTE,
    BusinessPlatformEngagementGateway,
    ScopedSignedPost,
)
from scheduler.proactive import ProactiveActivities, ProactiveReviewStarter
from trial_planner_runtime import load_agent_data

DEFAULT_INTERVAL_SECONDS = 6 * 3600
INTERVAL_KEY = "ProactiveEngagement__IntervalSeconds"


def _language(snapshot: Mapping[str, Any]) -> str:
    kinds = snapshot.get("kinds") if isinstance(snapshot.get("kinds"), Mapping) else {}
    for entry in kinds.get("facts", ()) if isinstance(kinds, Mapping) else ():
        if isinstance(entry, Mapping) and entry.get("key") == "owner_language":
            value = entry.get("value")
            text = value.get("text") if isinstance(value, Mapping) else value
            if isinstance(text, str) and text:
                return text
    return "en-IN"


def availability_for(directory: Path) -> Callable[[Mapping[str, Any]], Mapping[str, str]]:
    """What each skill of the professional can do now, from its own declaration, catalogue and the platform's verified skills in the snapshot; the same
    derivation the conversation turn uses, with the professional's declared capabilities standing for the admitted ones."""
    declaration, _tools = load_agent_data(directory)
    catalogue = skill_catalogue_from(directory)
    admitted = {(item.skill_id, item.skill_version) for item in declaration.capabilities.values()}

    def availability(snapshot: Mapping[str, Any]) -> Mapping[str, str]:
        from datetime import UTC, datetime

        verified, approved = skill_readiness_from_snapshot(snapshot, datetime.now(UTC))
        found = discover(declaration, admitted=admitted)
        return availability_of(
            skill_views(
                catalogue,
                {skill for skill, _ in admitted} | set(catalogue),
                declaration.capabilities,
                found,
                verified,
                set(),
                approved,
            )
        )

    return availability


def proactive_builder(
    *,
    directory: Path,
    credentials: Path,
    business_platform_url: str,
    barrier: StopBarrier | None,
    temporal_client: Callable[[], Any],
    environment: Mapping[str, str],
    client: httpx.AsyncClient | None = None,
) -> Callable[[Callable[[str, str, str], ScopedSignedPost]], tuple[ProactiveActivities, ProactiveReviewStarter]]:
    """The `proactive_build` argument of `compose_scheduler`."""

    def build(transport: Callable[[str, str, str], ScopedSignedPost]) -> tuple[ProactiveActivities, ProactiveReviewStarter]:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        caller, target = manifest["workloads"]["professional-runtime"], manifest["workloads"]["business-platform"]
        workload = credentials / "workloads" / "professional-runtime"
        key = load_pem_private_key((workload / "delegation-key.pem").read_bytes(), password=None)
        if not isinstance(key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
            raise ValueError("PR delegation key must be ECDSA or Ed25519")
        http = client or httpx.AsyncClient(
            verify=str(credentials / "trust" / "ca-bundle.pem"),
            cert=(str(workload / "tls-cert.pem"), str(workload / "tls-key.pem")),
            timeout=15.0,
        )
        alerts = alert_transport(
            base_url=business_platform_url,
            client=http,
            issuer_uri=caller["identity_uri"],
            key_id=caller["delegation_key_id"],
            audience=target["audience"],
            private_key=key,
        )
        activities = ProactiveActivities(
            context=BusinessPlatformEngagementGateway(
                transport(ENGAGEMENT_CONTEXT_ROUTE, ENGAGEMENT_CONTEXT_OPERATION, ENGAGEMENT_CONTEXT_PURPOSE)
            ),
            notifier=GoalEngagementNotifier(alerts, load_texts(directory)),
            barrier=barrier,
            catalogue=skill_catalogue_from(directory),
            enabled=lambda: environment.get("ProactiveEngagement__Enabled", "").strip().lower() == "true",
            availability=availability_for(directory),
            language=_language,
        )
        interval = int(environment.get(INTERVAL_KEY, "") or DEFAULT_INTERVAL_SECONDS)
        return activities, ProactiveReviewStarter(temporal_client, interval)

    return build


__all__ = ["availability_for", "proactive_builder"]
