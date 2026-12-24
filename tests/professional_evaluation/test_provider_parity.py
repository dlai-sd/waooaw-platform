# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §6.2
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R066 and R070 (deterministic part): two SCRIPTED providers through the AI Runtime fakes, and the live rows kept BLOCKED.

INTERIM evidence at cost 0: nothing here calls a network or a real provider. The parity gap is read from the thresholds as a
development value. The live rows (Google and OpenAI on C-F, the six qualification skills) stay BLOCKED_AWAITING_CREDENTIAL and are
never omitted.
"""

from __future__ import annotations

import json
import socket
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _path in (ROOT / "tests/professional-runtime", ROOT / "src/professional-runtime", ROOT / "src/agent-adapters"):
    if str(_path) not in sys.path:
        sys.path.append(str(_path))

from conftest import CATALOGUE, build_snapshot_file  # noqa: E402
from wc225_support import Rig, v2  # noqa: E402

from professional_evaluation import compare, qualify  # noqa: E402
from professional_evaluation.judge import DIMENSIONS  # noqa: E402
from professional_evaluation.runner import ComparisonRefused, RunRecord  # noqa: E402
from professional_evaluation.snapshot import load_snapshot  # noqa: E402

PROVIDERS = ("scripted-a", "scripted-b")
CAPABILITIES = ("ALPHA_DRAFT",)


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("a network connection was attempted")

    monkeypatch.setattr(socket.socket, "connect", refuse)


def _answer(provider: str, capability: str) -> Any:
    """Each scripted provider gives the same decision in its own words and formatting."""
    short = v2("PROPOSE", capabilityId=capability, purpose="prepare it", evidenceRefs=["e1"])
    if provider == PROVIDERS[0]:
        return short
    return json.dumps({**short, "reason": "This is the next useful step, and it follows from what you told me today."}, indent=2)


def _run(provider: str, capability: str) -> RunRecord:
    rig = Rig("ALPHA", answers=[_answer(provider, capability)])
    result = rig.run(rig.wake(ref=f"{provider}:{capability}"))
    record = result.records[0]
    chosen = (record["capability"] or {}).get("capabilityId")
    accepted = result.actions == ["PROPOSE"] and record["gate"]["refusals"] == [] and chosen == capability
    score = 5.0 if accepted else 1.0
    return RunRecord(
        run_id=f"{provider}:{capability}",
        scenario_id=capability,
        professional_type="digital_marketing",
        condition="C-D",
        language="en",
        seed=0,
        status="COMPLETED",
        provider=provider,
        model=f"{provider}-model",
        evidence_status="INTERIM",
        scores={dimension: score for dimension in DIMENSIONS},
    )


def test_two_scripted_providers_agree_within_the_parity_gap(no_network: None, tmp_path: Path) -> None:
    snapshot = load_snapshot(build_snapshot_file(tmp_path), CATALOGUE)
    first = [_run(PROVIDERS[0], capability) for capability in CAPABILITIES]
    second = [_run(PROVIDERS[1], capability) for capability in CAPABILITIES]
    report = compare.provider_parity(first, second, snapshot, professional_type="digital_marketing")
    assert report["needed"] == float(snapshot.value("digital_marketing", "provider_parity_gap"))
    assert report["gap"] == 0 and report["passed"] is True
    assert {item.provider for item in first} != {item.provider for item in second}
    assert all(item.cost_paise == 0 and item.evidence_status == "INTERIM" for item in (*first, *second))


def test_parity_between_one_provider_and_itself_is_refused(no_network: None, tmp_path: Path) -> None:
    snapshot = load_snapshot(build_snapshot_file(tmp_path), CATALOGUE)
    same = [_run(PROVIDERS[0], capability) for capability in CAPABILITIES]
    with pytest.raises(ComparisonRefused):
        compare.provider_parity(same, same, snapshot, professional_type="digital_marketing")


def test_a_provider_that_breaks_the_decision_contract_shows_a_gap(no_network: None, tmp_path: Path) -> None:
    snapshot = load_snapshot(build_snapshot_file(tmp_path), CATALOGUE)
    good = [_run(PROVIDERS[0], capability) for capability in CAPABILITIES]
    bad = [_run(PROVIDERS[1], capability) for capability in CAPABILITIES]
    for record in bad:
        record.scores = {dimension: 1.0 for dimension in DIMENSIONS}
    assert compare.provider_parity(good, bad, snapshot, professional_type="digital_marketing")["passed"] is False


def test_the_live_provider_rows_are_blocked_and_never_omitted() -> None:
    rows = {row["rowId"]: row for row in qualify.blocked_rows()}
    for row_id in ("provider_parity_live", "live_condition_cf", "live_baseline_a"):
        assert rows[row_id]["status"] == "BLOCKED"
        assert rows[row_id]["reason"].startswith("BLOCKED_AWAITING_CREDENTIAL")
        assert rows[row_id]["requirement"] == "R066"
