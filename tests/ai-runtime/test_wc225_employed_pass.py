# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §3 SD-8 and §9 (WC225-R032, R069)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225: AI Runtime admits the generalised pass (an employed professional's reasoning call) and keeps the scrubbed kind scrubbed."""

from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_conversation_generation import Store
from test_wc212_skill_inference import PERSONAL, RecordingProvider, build
from test_wc223_trial_pass import pass_scenario, trial_pass

from conversation_generation import GovernedGenerationService

SEEDED = ("meera.k@example.org", "98765 43210", "ABCDE1234F", "4111 1111 1111 1111", "10.1.2.3")


def employed(**changes: object) -> dict:
    terms = {
        "layer": "professional_reasoner@1",
        "turnId": "model:r1:0:0",
        "reservationId": str(uuid4()),
        "ceilingPaise": 540,
        "issuedAt": "2026-12-22T17:00:00Z",
        "engagementKind": "EMPLOYED",
    }
    return {
        "relationshipLifecycle": "ACTIVE",
        "engagementMode": "LIVE",
        "operationalPurpose": "PROFESSIONAL_REASONING",
        "trialPass": {**terms, **changes},
    }


@pytest.fixture(autouse=True)
def switches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DMA_SKILL_COMPLETION_ENABLED", "true")


async def test_an_employed_pass_generates_once_and_no_seeded_identifier_reaches_the_provider() -> None:
    request, context, key, owner, _ = pass_scenario(**employed())
    provider = RecordingProvider()

    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)

    assert result.state == "COMPLETED" and provider.calls == 1
    assert "[PHONE]" in provider.seen[0] and "[EMAIL]" in provider.seen[0]
    assert not any(value in provider.seen[0] for value in SEEDED)
    assert {"PHONE", "EMAIL"} <= set(result.scrubbed_classes or [])


async def test_the_scrubbed_kind_hides_the_seeded_identifiers_for_the_trial_pass_too() -> None:
    request, context, key, owner, _ = build("SKILL_COMPLETION", conversation=False, text=PERSONAL)
    provider = RecordingProvider()

    await GovernedGenerationService(Store(), owner, provider).execute(trial_pass(request), context, key, recovery=False)

    assert provider.calls == 1
    assert not any(value in provider.seen[0] for value in SEEDED)


@pytest.mark.parametrize(
    "change",
    [
        {"relationshipLifecycle": "TRIAL_ACTIVE"},
        {"engagementMode": "TRIAL"},
        {"operationalPurpose": "TRIAL_PLANNER_THINKING"},
        {"permittedActions": ["llm.complete", "gbp.post.create"]},
        {"trialPass": {"engagementKind": "EMPLOYED", "ceilingPaise": 0}},
        {"trialPass": {"engagementKind": "STAFF", "ceilingPaise": 540}},
    ],
)
async def test_an_employed_pass_that_is_not_one_live_skill_completion_is_refused_before_anything_is_asked(
    change: dict,
) -> None:
    request, context, key, owner, _ = pass_scenario(**{**employed(), **change})
    provider = RecordingProvider()

    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)

    assert provider.calls == 0 and owner.resolve.await_count == 0


async def test_a_trial_pass_still_needs_the_trial_lifecycle() -> None:
    request, context, key, owner, _ = pass_scenario(relationshipLifecycle="ACTIVE", engagementMode="LIVE")
    with pytest.raises(ValueError):
        await GovernedGenerationService(Store(), owner, RecordingProvider()).execute(request, context, key, recovery=False)


@pytest.mark.parametrize("refused", ["resolve", "reserve"])
async def test_an_employed_pass_whose_layers_are_not_published_never_reaches_the_model(refused: str) -> None:
    request, context, key, owner, _ = pass_scenario(**employed())
    denied = httpx.HTTPStatusError(
        "refused",
        request=httpx.Request("POST", "https://business.test"),
        response=httpx.Response(409, json={"status": "REFUSED", "code": "TRIAL_PASS_LAYER_UNKNOWN"}),
    )
    getattr(owner, refused).side_effect = denied
    provider = RecordingProvider()

    result = await GovernedGenerationService(Store(), owner, provider).execute(request, context, key, recovery=False)

    assert result.state == "FAILED" and result.text is None
    assert provider.calls == 0 and owner.settle.await_count == 0
