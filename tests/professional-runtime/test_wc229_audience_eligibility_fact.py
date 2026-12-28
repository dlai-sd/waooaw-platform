"""WC-229 P1.2: the eligible count Business Platform serves reaches the professional as an observed fact with its counts intact (the shared served-entry fixture)."""

import json
from datetime import datetime, timezone
from pathlib import Path

from intelligence.continuity import read_continuity

FIXTURE = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures/wc229/audience-eligibility-served-entry.json").read_text(encoding="utf-8")
)
NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)


def test_the_served_eligible_count_is_an_observed_fact_with_its_counts_and_no_contact() -> None:
    entry = {**FIXTURE["entry"], "id": "e1", "observedAt": "2026-12-28T09:00:00Z", "relationshipId": "rel-1"}
    facts = read_continuity({"facts": [entry], "goals": [], "approved_offers": []}, now=NOW, relationship_id="rel-1").facts
    fact = next(item for item in facts if item["key"] == "audience_eligibility")
    assert fact["kind"] == "OBSERVED" and fact["value"]["eligibleCount"] == 1 and fact["value"]["purpose"] == "marketing"
    assert fact["value"]["excluded"] == {"NO_CONSENT": 1, "CONSENT_REVOKED": 1, "SUPPRESSED": 1, "MERGED": 1}
    assert set(fact["value"]) == {"segmentRef", "purpose", "channel", "eligibleCount", "excluded"}
