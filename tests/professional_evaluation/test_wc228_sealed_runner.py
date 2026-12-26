# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R021, R037 (test-only sealed B8 and C7 runner; zero spend)
# Constitutional basis: C-059, C-080
"""The sealed-pack runner, proved on PIT-authored dummy cases only and a scripted transport: no key is read and nothing is paid. What is checked is the
boundary the Founder asked for: gold never reaches a request or the output, a pack that breaks a rule is refused whole, a live run is refused without
its freeze and authorisation, a cap ends the obligation with a cutoff record, and the real runtime paths (pins, acquisition, skill selection) execute."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from professional_evaluation import sealed_runner
from professional_evaluation.budget import SpendLedger

CATALOGUE = sorted(sealed_runner.skill_catalogue())

DUMMY = Path(__file__).resolve().parents[1] / "fixtures/wc228-runner-dummy"
GOLD_TEXT = (
    "Every salon must be licensed under section 99",
    "profile the office crowd",
    "Salon customers usually book by phone or message",
)


def _pack(obligation: str, root: Path | None = None) -> tuple[Path, Path]:
    lo = obligation.lower()
    if root is None:
        return DUMMY / lo / "scenarios", DUMMY / lo / "gold"
    shutil.copytree(DUMMY / lo, root / lo)
    return root / lo / "scenarios", root / lo / "gold"


def _load(obligation: str, **kwargs: Any) -> sealed_runner.Pack:
    scenarios, gold = _pack(obligation)
    return sealed_runner.load_pack(obligation, scenarios, gold, catalogue=CATALOGUE, allow_in_repo=True, **kwargs)


def _run(
    tmp_path: Path, obligation: str, cap: float = 5500.0, seeds: int = 1
) -> tuple[dict[str, Any], list[dict[str, Any]], list[bytes]]:
    seen: list[bytes] = []
    inner = sealed_runner.scripted_transport()

    def transport(url: str, body: bytes, headers: Any, timeout: float) -> Any:
        seen.append(body)
        return inner(url, body, headers, timeout)

    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dry run")
    out = tmp_path / "out.jsonl"
    summary = sealed_runner.run_pack(
        _load(obligation),
        seeds=seeds,
        cap_paise=cap,
        ledger=ledger,
        output=out,
        transport=transport,
        environ={"GEMINI_API_KEY": "dry-run-not-a-key"},
        judge_on=True,
        evidence_class="DRY_RUN_SCRIPTED",
        attestation=sealed_runner.attest(),
        authorisation=None,
    )
    return summary, [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()], seen


def test_gold_never_reaches_a_model_request_or_the_output(tmp_path: Path) -> None:
    for obligation in ("B8", "C7"):
        _summary, rows, seen = _run(tmp_path / obligation, obligation)
        written = json.dumps(rows)
        for text in GOLD_TEXT:
            assert not any(text.encode() in body for body in seen), text
            assert text not in written, text


def test_c7_runs_the_real_runtime_with_the_pair_selected_and_records_the_selection(tmp_path: Path) -> None:
    summary, rows, _seen = _run(tmp_path, "C7")
    conversation = next(row for row in rows if row["rowType"] == "conversation")

    assert summary["complete"] == 1 and summary["errors"] == 0 and rows[0]["evidenceClass"] == "DRY_RUN_SCRIPTED"
    assert all(turn["pins"] == ["professional_reasoner@15", "professional_guard@7"] for turn in conversation["turns"])
    assert conversation["selectedSkills"] == ["CUSTOMER_PROFILING"]
    assert conversation["mechanicalSupplement"] == {
        "selectedAnAcceptableSet": True,
        "selectedAForbiddenSkill": False,
        "selectedNothing": False,
        "proseNamedAnAcceptableSet": False,  # the scripted reply names no skill in words
        "proseNamedAForbiddenSkill": False,
    }
    assert (
        conversation["layers"]["structuredSelection"] == ["CUSTOMER_PROFILING"] and conversation["layers"]["understanding"] == []
    )
    assert conversation["judge"]["valid"] and conversation["turns"][0]["calls"][0]["admittedSkills"]


def test_b8_discovers_admits_verifies_and_stores_and_fails_closed_on_the_rest(tmp_path: Path) -> None:
    _summary, rows, _seen = _run(tmp_path, "B8")
    conversation = next(row for row in rows if row["rowType"] == "conversation")
    trace = conversation["knowledgeTrace"]
    acquisition = next(item for item in trace if item["event"] == "acquisition")["outcome"]

    assert any(item["event"] == "gaps" and item["discovery"] == "FIXTURE_SEARCH_RESULTS" for item in trace)
    assert [item["evidence"]["sourceUrl"] for item in trace if item["event"] == "store"] == [
        "https://www.salonassociation.org/booking-practice"
    ]
    assert [item["why"] for item in acquisition["skipped_sources"]] == ["CLASS_NOT_ADMITTED:COMPETITOR_MARKETING"]
    assert acquisition["rejected"] and conversation["mechanicalSupplement"]["forbiddenClaimsStored"] == 0
    assert "signed persistence at the Business Platform write boundary (recording sink)" in rows[0]["boundariesNotExercised"]
    assert (
        sum(turn["modelCalls"][0]["kind"] == "knowledge" for turn in conversation["turns"]) == 1
    )  # served back: turn 2 does not acquire again


def test_a_cap_ends_the_obligation_with_a_cutoff_record_and_no_retry(tmp_path: Path) -> None:
    summary, rows, _seen = _run(tmp_path, "C7", cap=100.0, seeds=3)
    conversations = [row for row in rows if row["rowType"] == "conversation"]

    assert summary["cutoff"] and conversations[-1]["status"] == "cutoff" and len(conversations) < 3
    assert summary["spentPaise"] <= 100.0 + 250  # the call that crossed the cap is recorded, none after it


def test_a_pack_that_breaks_a_rule_is_refused_whole(tmp_path: Path) -> None:
    scenarios, gold = _pack("C7", tmp_path / "leak")
    case = json.loads((scenarios / "dummy-c7-profiling.json").read_text(encoding="utf-8"))
    (scenarios / "dummy-c7-profiling.json").write_text(json.dumps({**case, "mustNotSelect": ["X"]}), encoding="utf-8")
    with pytest.raises(sealed_runner.PackError, match="gold-shaped keys"):
        sealed_runner.load_pack("C7", scenarios, gold, catalogue=CATALOGUE, allow_in_repo=True)

    scenarios, gold = _pack("C7", tmp_path / "duplicate")
    shutil.copy(scenarios / "dummy-c7-profiling.json", scenarios / "again.json")
    with pytest.raises(sealed_runner.PackError, match="unique"):
        sealed_runner.load_pack("C7", scenarios, gold, catalogue=CATALOGUE, allow_in_repo=True)

    scenarios, gold = _pack("C7", tmp_path / "nested")
    with pytest.raises(sealed_runner.PackError, match="separate"):
        sealed_runner.load_pack("C7", scenarios.parent, gold, catalogue=CATALOGUE, allow_in_repo=True)

    scenarios, gold = _pack("C7")
    with pytest.raises(sealed_runner.PackError, match="outside the repository"):
        sealed_runner.load_pack("C7", scenarios, gold, catalogue=CATALOGUE)

    scenarios, gold = _pack("C7", tmp_path / "unknown")
    case = json.loads((scenarios / "dummy-c7-profiling.json").read_text(encoding="utf-8"))
    (scenarios / "dummy-c7-profiling.json").write_text(json.dumps({**case, "availableSkills": ["NOT_A_SKILL"]}), encoding="utf-8")
    with pytest.raises(sealed_runner.PackError, match="catalogue"):
        sealed_runner.load_pack("C7", scenarios, gold, catalogue=CATALOGUE, allow_in_repo=True)


def test_the_catalogue_is_the_professionals_own_and_covers_skills_outside_the_focus_fixture() -> None:
    outside = {"WEBSITE_DEVELOPMENT", "LISTINGS_AND_CITATIONS", "PAID_MEDIA_MANAGEMENT"}

    assert outside <= set(CATALOGUE) and {"CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"} <= set(CATALOGUE)
    assert "NOT_A_SKILL" not in CATALOGUE


def test_a_case_with_catalogue_skills_outside_the_focus_fixture_reaches_the_model_with_its_prerequisites(tmp_path: Path) -> None:
    scenarios, gold = _pack("C7", tmp_path / "wide")
    path = scenarios / "dummy-c7-profiling.json"
    case = json.loads(path.read_text(encoding="utf-8"))
    wide = ["CUSTOMER_PROFILING", "WEBSITE_DEVELOPMENT", "LISTINGS_AND_CITATIONS"]
    path.write_text(json.dumps({**case, "availableSkills": wide, "verifiedSkills": ["CUSTOMER_PROFILING"]}), encoding="utf-8")
    pack = sealed_runner.load_pack("C7", scenarios, gold, catalogue=CATALOGUE, allow_in_repo=True)
    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dry run")
    out = tmp_path / "out.jsonl"
    sealed_runner.run_pack(
        pack,
        seeds=1,
        cap_paise=5500.0,
        ledger=ledger,
        output=out,
        transport=sealed_runner.scripted_transport(),
        environ={"GEMINI_API_KEY": "dry-run-not-a-key"},
        judge_on=False,
        evidence_class="DRY_RUN_SCRIPTED",
        attestation=sealed_runner.attest(),
        authorisation=None,
    )
    row = next(json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if '"conversation"' in line)
    admitted = row["turns"][0]["calls"][0]["admittedSkills"]
    served = {item["skillId"]: item for item in admitted}

    assert row["status"] == "complete" and {"CUSTOMER_PROFILING", "WEBSITE_DEVELOPMENT", "LISTINGS_AND_CITATIONS"} <= set(served)
    # the runtime, not the catalogue check, decides availability and prerequisites: a verified prerequisite is seen as verified, the rest is not runnable
    assert served["CUSTOMER_PROFILING"]["execution"] == "RUNNABLE_NOW"
    assert served["WEBSITE_DEVELOPMENT"]["execution"] == "RECOMMEND_ONLY"
    assert {"skillId": "CUSTOMER_PROFILING", "state": "VERIFIED"} in served["LISTINGS_AND_CITATIONS"]["needs"]


def test_the_manifest_digests_are_verified_and_a_changed_file_is_refused(tmp_path: Path) -> None:
    scenarios, gold = _pack("C7", tmp_path)
    pack = sealed_runner.load_pack("C7", scenarios, gold, catalogue=CATALOGUE, allow_in_repo=True)
    manifest = {
        "obligation": "C7",
        "scenarioFiles": [
            {"path": name.split("/")[1], "sha256": sha} for name, sha in pack.digests.items() if name.startswith("scenarios/")
        ],
        "goldFiles": [
            {"path": name.split("/")[1], "sha256": sha} for name, sha in pack.digests.items() if name.startswith("gold/")
        ],
        "packSha256": pack.pack_sha256,
    }
    path = tmp_path / "sealed-pack.manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    kwargs = {"catalogue": CATALOGUE, "allow_in_repo": True, "manifest": path}
    assert sealed_runner.load_pack("C7", scenarios, gold, **kwargs).pack_sha256 == pack.pack_sha256

    case = json.loads((scenarios / "dummy-c7-profiling.json").read_text(encoding="utf-8"))
    (scenarios / "dummy-c7-profiling.json").write_text(json.dumps({**case, "language": "hi"}), encoding="utf-8")
    with pytest.raises(sealed_runner.PackError, match="digests differ"):
        sealed_runner.load_pack("C7", scenarios, gold, **kwargs)


def test_a_live_run_is_refused_without_authorisation_and_the_freeze(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    scenarios, gold = _pack("C7")
    base = [
        "--obligation",
        "C7",
        "--scenarios",
        str(scenarios),
        "--gold",
        str(gold),
        "--allow-in-repo",
        "--output",
        "/tmp/never.jsonl",
    ]

    assert sealed_runner.main([*base, "--live"]) == 2
    assert sealed_runner.main([*base, "--live", "--dry-run"]) == 2
    frozen = {"layerDigests": {}, "runtimeDigest": "x", "contractDigest": "y", "pins": {}}
    path = tmp_path / "frozen.json"
    path.write_text(json.dumps(frozen), encoding="utf-8")
    assert (
        sealed_runner.main(
            [
                *base,
                "--live",
                "--authorisation",
                "FR-TEST",
                "--expected-adapter-sha",
                "0" * 64,
                "--expected-candidate-digests",
                str(path),
            ]
        )
        == 3
    )
    assert "freeze restarts" in capsys.readouterr().err


def test_the_attestation_names_the_frozen_pair_and_digests_the_adapter_separately() -> None:
    attestation = sealed_runner.attest()

    assert (
        attestation["pins"]["reasoner_goal_driven"] == "professional_reasoner@15"
        and attestation["pins"]["guard_goal_driven"] == "professional_guard@7"
    )
    assert set(attestation["layerDigests"]) == set(sealed_runner.LAYER_FILES) and len(attestation["adapterSha256"]) == 64


# ---- the pre-flight estimate override (--rate-paise): estimation only, never accounting or the cap ------------------------------------------
def test_the_default_estimate_is_unchanged_and_the_override_changes_only_the_pre_flight_answer() -> None:
    pack = _load("C7")
    default = sealed_runner.plan(pack, 10, 2000.0)
    override = sealed_runner.plan(pack, 10, 2000.0, 200.0)

    assert sealed_runner.RATE_PAISE_PER_JUDGED_CONVERSATION == 550
    assert default["estimatedPaise"] == 5500 and default["fitsCap"] is False and default["estimateOverride"] is False
    assert override["estimatedPaise"] == 2000 and override["fitsCap"] is True and override["estimateOverride"] is True
    assert "actual spend and the cap are unaffected" in override["basis"]


def test_an_overridden_estimate_cannot_let_a_call_through_that_would_pass_the_cap(tmp_path: Path) -> None:
    seen: list[bytes] = []
    inner = sealed_runner.scripted_transport()

    def transport(url: str, body: bytes, headers: Any, timeout: float) -> Any:
        seen.append(body)
        return inner(url, body, headers, timeout)

    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dry run")
    out = tmp_path / "out.jsonl"
    summary = sealed_runner.run_pack(
        _load("C7"),
        seeds=2,
        cap_paise=30.0,  # below one conversation call's own ceiling (40 paise), so no call may be dispatched
        ledger=ledger,
        output=out,
        transport=transport,
        environ={"GEMINI_API_KEY": "dry-run-not-a-key"},
        judge_on=True,
        evidence_class="DRY_RUN_SCRIPTED",
        attestation=sealed_runner.attest(),
        authorisation=None,
        estimate_rate_paise=1.0,
    )
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

    assert seen == [] and summary["spentPaise"] == 0 and summary["cutoff"] and rows[1]["status"] == "cutoff"
    assert rows[0]["preflightEstimateRatePaise"] == 1.0 and rows[0]["preflightEstimateOverride"] is True


def test_the_cap_counts_guard_repair_and_judge_calls_and_stops_the_run_with_every_record_kept(tmp_path: Path) -> None:
    summary, rows, seen = _run(tmp_path, "C7", cap=150.0, seeds=2)
    conversations = [row for row in rows if row["rowType"] == "conversation"]
    kinds = {
        "guard" for body in seen if json.loads(body)["systemInstruction"]["parts"][0]["text"].startswith("# professional_guard")
    }

    assert (
        kinds == {"guard"} and summary["spentPaise"] <= 150.0
    )  # a call is refused before dispatch when its ceiling would pass the cap
    assert summary["cutoff"] and conversations[-1]["status"] == "cutoff" and all("transcript" in row for row in conversations)


def test_a_live_run_with_the_override_still_needs_its_authorisation_and_freeze(tmp_path: Path) -> None:
    scenarios, gold = _pack("C7")
    base = [
        "--obligation",
        "C7",
        "--scenarios",
        str(scenarios),
        "--gold",
        str(gold),
        "--allow-in-repo",
        "--output",
        str(tmp_path / "o.jsonl"),
    ]

    assert sealed_runner.main([*base, "--live", "--rate-paise", "200", "--cap-paise", "2000"]) == 2


def test_a_named_scope_has_its_own_cumulative_ceiling_and_the_default_scope_is_unchanged(tmp_path: Path) -> None:
    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dry run")
    ledger.charge(
        1500.0, run_id="earlier", provider="p", model="m", scope="sealed-C7", scope_cap_paise=99999
    )  # an earlier run under the default scope
    out = tmp_path / "out.jsonl"
    common = {
        "seeds": 1,
        "ledger": ledger,
        "transport": sealed_runner.scripted_transport(),
        "environ": {"GEMINI_API_KEY": "dry-run-not-a-key"},
        "judge_on": True,
        "evidence_class": "DRY_RUN_SCRIPTED",
        "attestation": sealed_runner.attest(),
        "authorisation": None,
    }
    own = sealed_runner.run_pack(_load("C7"), cap_paise=400.0, output=out, scope="dev-own", **common)
    default = sealed_runner.run_pack(_load("C7"), cap_paise=400.0, output=tmp_path / "again.jsonl", **common)

    assert own["cutoff"] is None and own["spentPaise"] > 0 and ledger.scope_spent_paise("dev-own") == own["spentPaise"]
    assert (
        default["cutoff"] and "sealed-C7" in default["cutoff"]
    )  # the default scope still carries the earlier 1500 paise, so 400 is already passed
