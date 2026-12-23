# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R070 (deterministic part): the six qualification skills on two SCRIPTED providers through the one employed loop.

This is INTERIM evidence at cost 0: two scripted providers are wired through the AI Runtime fakes of the loop rig, and nothing calls a network or a
real provider. The score-gap threshold is read from the thresholds store and used as a DEVELOPMENT value, not as final qualification. The live
two-provider row stays BLOCKED until a credential exists. Structural export validity and scripted agreement are not behavioural qualification.
"""

from __future__ import annotations

import json
import socket
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _path in (
    ROOT / "scripts",
    ROOT / "tests/professional-runtime",
    ROOT / "src/professional-runtime",
    ROOT / "src/agent-adapters",
    ROOT / "src/digital-marketing-agent",
):
    if str(_path) not in sys.path:
        sys.path.append(str(_path))

import agent_skills_loader as loader  # noqa: E402
import agent_skills_validator as validator  # noqa: E402
import export_agent_skills as exporter  # noqa: E402
import wc225_support as support  # noqa: E402
from conftest import CATALOGUE, build_snapshot_file  # noqa: E402
from wc225_support import Rig, v2  # noqa: E402

from professional_evaluation import compare  # noqa: E402
from professional_evaluation.judge import DIMENSIONS  # noqa: E402
from professional_evaluation.runner import RunRecord  # noqa: E402
from professional_evaluation.snapshot import load_snapshot  # noqa: E402

QUALIFICATION = (
    "CUSTOMER_PROFILING",
    "MARKET_RESEARCH_AND_MATURITY",
    "ACCOUNT_SETUP_AND_HEALTH",
    "CONTENT_STRATEGY_AND_CALENDAR",
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
    "WEBSITE_DEVELOPMENT",
)
PROVIDERS = ("scripted-a", "scripted-b")
PROFESSIONAL_TYPE = "digital_marketing"
ORIGINAL_DOCUMENT = support.synthetic_document
DECLARATIONS = json.loads((ROOT / exporter.TOOLS).read_text(encoding="utf-8"))["declarations"]


def _declared(skill_id: str) -> tuple[str, str]:
    """The version and first operation the tool declarations give a skill."""
    rows = [item for item in DECLARATIONS if item["skillId"] == skill_id]
    return str(rows[0]["skillVersion"]), str(rows[0]["operation"])


OPERATION_TOOLS = {_declared(skill)[1]: {"context.read": False} for skill in QUALIFICATION}


@pytest.fixture
def qualification_rig(monkeypatch: pytest.MonkeyPatch) -> None:
    """The rig's synthetic professional carries one capability per qualification skill, from the declared versions."""

    def document(label: str) -> dict[str, Any]:
        built = ORIGINAL_DOCUMENT(label)
        built["capabilities"] = [
            {
                "capabilityId": skill_id,
                "skillId": skill_id,
                "skillVersion": _declared(skill_id)[0],
                "operation": _declared(skill_id)[1],
                "actions": ["PROPOSE", "PLAN"],
                "trialSafe": False,
                "requires": [],
            }
            for skill_id in QUALIFICATION
        ]
        return built

    monkeypatch.setattr(support, "synthetic_document", document)


def _decision(skill_id: str, reason: str) -> dict[str, Any]:
    return v2("PROPOSE", capabilityId=skill_id, purpose="prepare it", evidenceRefs=["e1"], reason=reason)


def _answer(provider: str, skill_id: str) -> Any:
    """Each scripted provider says the same decision in its own words and its own formatting."""
    if provider == PROVIDERS[0]:
        return _decision(skill_id, "This is the next useful step.")
    reason = "This is the next useful step for the owner, and it follows from what they told me today."
    return json.dumps(_decision(skill_id, reason), indent=2)


def _score(result: Any, skill_id: str) -> dict[str, float]:
    """A deterministic score of the loop's own result: an accepted proposal of the expected skill scores high; a long line costs a little."""
    record = result.records[0]
    capability = record["capability"] or {}
    accepted = (
        result.actions == ["PROPOSE"]
        and record["gate"]["source"] == "MODEL"
        and record["gate"]["refusals"] == []
        and capability.get("capabilityId") == skill_id
    )
    base = 5.0 if accepted else 1.0
    shown = " ".join(line["text"] for line in result.owner_lines if line.get("text"))
    scores = {dimension: base for dimension in DIMENSIONS}
    scores["conversation"] = base if len(shown) <= 80 else base - 0.2
    return scores


def _run(provider: str, skill_id: str) -> tuple[RunRecord, dict[str, Any], str]:
    rig = Rig("ALPHA", answers=[_answer(provider, skill_id)], tools=OPERATION_TOOLS)
    result = rig.run(rig.wake(ref=f"{provider}:{skill_id}"))
    request = rig.generation.texts[0]
    record = RunRecord(
        run_id=f"{provider}:{skill_id}",
        scenario_id=skill_id,
        professional_type=PROFESSIONAL_TYPE,
        condition="C-D",
        language="en",
        seed=0,
        status="COMPLETED",
        provider=provider,
        model=f"{provider}-model",
        evidence_status="INTERIM",
        scores=_score(result, skill_id),
        cost_paise=0,
    )
    return record, result.records[0]["capability"], request


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("a network connection was attempted")

    monkeypatch.setattr(socket.socket, "connect", refuse)


def _export_or_skip(tmp_path: Path) -> Path:
    blocks = json.loads((ROOT / exporter.BLOCKS).read_text(encoding="utf-8"))
    lacking = [b["skillId"] for b in blocks["skills"] if not b.get("description") or not b.get("whenToUse")]
    if lacking:
        pytest.skip(f"awaiting E-A1: the manifest has no description for {len(lacking)} skills")
    exporter.write_tree(exporter.build_export(ROOT), tmp_path)
    return tmp_path


def test_two_scripted_providers_agree_within_the_development_parity_gap(
    qualification_rig: None, no_network: None, tmp_path: Path
) -> None:
    snapshot = load_snapshot(build_snapshot_file(tmp_path), CATALOGUE)
    rows: dict[str, list[RunRecord]] = {provider: [] for provider in PROVIDERS}
    versions: dict[str, list[tuple[str, str]]] = {provider: [] for provider in PROVIDERS}
    for provider in PROVIDERS:
        for skill_id in QUALIFICATION:
            record, capability, request = _run(provider, skill_id)
            rows[provider].append(record)
            versions[provider].append((capability["skillId"], capability["skillVersion"]))
            assert exporter.provider_hits(request) == [] and skill_id in request
    report = compare.provider_parity(rows[PROVIDERS[0]], rows[PROVIDERS[1]], snapshot, professional_type=PROFESSIONAL_TYPE)
    # The threshold is the development value of provider_parity_gap in the thresholds store; it is not a final qualification result.
    assert report["needed"] == float(snapshot.value(PROFESSIONAL_TYPE, "provider_parity_gap")) == 0.3
    assert report["passed"] is True and 0 < report["gap"] <= report["needed"]
    assert all(record.scores[d] == 5.0 for record in rows[PROVIDERS[0]] for d in DIMENSIONS)
    # The composed run of the six skills used the same skill versions on both providers, and they are the declared ones.
    assert versions[PROVIDERS[0]] == versions[PROVIDERS[1]]
    assert versions[PROVIDERS[0]] == [(skill, _declared(skill)[0]) for skill in QUALIFICATION]


def test_the_run_record_is_interim_costs_nothing_and_keeps_the_live_row_blocked(
    qualification_rig: None, no_network: None, tmp_path: Path
) -> None:
    runs = [_run(provider, skill)[0] for provider in PROVIDERS for skill in QUALIFICATION]
    document = {
        "stage": "portability-deterministic",
        "evidenceLabel": "INTERIM",
        "costPaise": 0,
        "thresholdUse": "DEVELOPMENT value of provider_parity_gap; not final qualification",
        "providers": list(PROVIDERS),
        "liveProviderRow": "BLOCKED_AWAITING_CREDENTIAL",
        "runs": [run.as_dict() for run in runs],
    }
    path = tmp_path / "wc225-portability-run-record.json"
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["evidenceLabel"] == "INTERIM" and written["liveProviderRow"] == "BLOCKED_AWAITING_CREDENTIAL"
    assert written["costPaise"] == 0 and all(run["costPaise"] == 0 for run in written["runs"])
    assert {run["evidenceStatus"] for run in written["runs"]} == {"INTERIM"}


def test_each_qualification_skill_exports_validates_and_loads_progressively(tmp_path: Path) -> None:
    tree = _export_or_skip(tmp_path)
    names = [exporter.skill_name(skill) for skill in QUALIFICATION]
    report = validator.validate_tree(tree, names)
    assert report.errors == {} and report.checked == 6
    disclosure = loader.ProgressiveLoader(tree)
    assert len(disclosure.load_metadata()) == 41
    for name in names:
        assert disclosure.load_body(name).strip()
        assert "references/prerequisites.json" in disclosure.reference_files(name)
    # Structural validity above is not competence: no skill gains a behavioural level from this test.
    assert {entry["instructionLayer"] for entry in exporter.build_export(ROOT).index["skills"]} <= {"PRESENT", "ABSENT"}
