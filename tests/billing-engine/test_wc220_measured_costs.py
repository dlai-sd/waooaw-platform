# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §7 and architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §7 T7-07 (WC220-R068, WC220-R039)
# Constitutional basis: C-001, C-059, C-101
"""Measured trial costs: the measured paise are stored per settled reservation and reported with a minimum-sample rule, and the
Founder-entered package delivery cost is written through the pricing path, audited, and read for the payback. Nothing here changes a rate."""

from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent))

from pricing_support import (  # noqa: E402
    AGENT_TYPE,
    START,
    FakeReference,
    dma_declarations,
    dma_package_body,
    make_harness,
)
from wc124_init_chain_lint import lint_sql  # noqa: E402

from markup.package_models import PackageBody  # noqa: E402
from pricing.models import (  # noqa: E402
    ActorContext,
    EffectiveRole,
    PricingDraftInvalid,
    PricingForbidden,
    PricingKind,
    VersionState,
)
from pricing.validators import ValidationContext, validate_body  # noqa: E402
from trial import package_economics as economics_module  # noqa: E402
from trial import router as trial_router  # noqa: E402
from trial.measured_costs import (  # noqa: E402
    MINIMUM_SAMPLE_CALLS,
    PROPOSAL_LABEL,
    TOO_FEW,
    TrialMeasuredCosts,
    build_report,
    component_summary,
    nearest_rank,
    proposed_tranche_shares,
    rounded_mean,
)
from trial.package_economics import package_economics  # noqa: E402
from trial.spend_cap import TranchePolicy, TrialSpend, cap_grant  # noqa: E402
from wallet.ledger import WalletLedger  # noqa: E402
from wallet.platform_accounts import PlatformAccounts  # noqa: E402

TENANT = uuid.UUID("11111111-1111-4111-8111-111111111111")
EVIDENCE = uuid.UUID("55555555-5555-4555-8555-555555555555")
SHARES = {"T1": 40, "T2": 20, "T3": 20, "T4": 20}
ON = SimpleNamespace(TRIAL_SPEND_CAP_ENABLED=True, TRIAL_SPEND_CAP_PAISE=20000, TRIAL_TRANCHE_SHARES=SHARES)
ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc220-09-package-delivery-cost.sql"
ADMIN = ActorContext("admin-1", EffectiveRole.PRICING_ADMIN)
FOUNDER = ActorContext("founder-1", EffectiveRole.FOUNDER, step_up=True)


# --- the statistics -------------------------------------------------------------------------------------------------------------------


def test_nearest_rank_and_the_rounded_mean_are_whole_paise():
    ordered = list(range(1, 31))
    assert (nearest_rank(ordered, 50), nearest_rank(ordered, 90), nearest_rank([7], 90)) == (15, 27, 7)
    assert rounded_mean(ordered) == 16  # 15.5 rounds up
    assert rounded_mean([100, 101]) == 101


def test_below_the_minimum_sample_a_component_reads_too_few_and_proposes_nothing():
    summary = component_summary("observe.read", [100] * (MINIMUM_SAMPLE_CALLS - 1))

    assert summary["status"] == TOO_FEW and summary["calls"] == MINIMUM_SAMPLE_CALLS - 1
    assert (summary["meanPaise"], summary["p50Paise"], summary["p90Paise"], summary["proposedPaisePerUnit"]) == (None,) * 4
    assert summary["proposedBasis"] == "ASSUMED_PENDING_MEASUREMENT"


def test_at_the_minimum_sample_the_figures_are_read_and_the_proposal_is_the_p90():
    summary = component_summary("model.mid", range(1, MINIMUM_SAMPLE_CALLS + 1))

    assert summary["status"] == "READABLE"
    assert (summary["meanPaise"], summary["p50Paise"], summary["p90Paise"], summary["minPaise"], summary["maxPaise"]) == (16, 15, 27, 1, 30)
    assert (summary["proposedPaisePerUnit"], summary["proposedBasis"]) == (27, "MEASURED_P90")


def test_tranche_shares_are_whole_numbers_that_sum_to_the_whole():
    shares = proposed_tranche_shares({"T1": 1, "T2": 1, "T3": 1})
    assert sum(shares.values()) == 100 and shares["T4"] == 0 and sorted(shares.values())[-3:] == [33, 33, 34]
    assert proposed_tranche_shares({}) is None


def test_the_report_is_labelled_a_proposal_and_never_proposes_shares_from_a_thin_sample():
    thin = build_report([("observe.read", 100, "T1")] * 5)
    full = build_report([("observe.read", 100, "T1")] * 20 + [("model.mid", 400, "T2")] * 10 + [("model.mid", 400, "")])

    assert thin["label"] == full["label"] == PROPOSAL_LABEL and "Founder reviews" in str(thin["note"])
    assert thin["trancheShares"]["proposedShares"] is None and thin["trancheShares"]["status"] == TOO_FEW
    assert full["trancheShares"]["proposedShares"] == {"T1": 33, "T2": 67, "T3": 0, "T4": 0}
    assert full["trancheShares"]["unassignedPaise"] == 400
    assert [(item["component"], item["status"]) for item in full["components"]] == [
        ("model.mid", TOO_FEW),
        ("observe.read", TOO_FEW),
    ]


# --- the measured paise are stored per settled reservation and read from the ledger ------------------------------------------------------


async def _grant(session, relationship: uuid.UUID) -> uuid.UUID:
    trial_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    await PlatformAccounts(session).credit_trial_grant(
        TENANT, relationship, "DMA", "1.0.0", trial_id, now - timedelta(hours=1), now + timedelta(days=14), grant=cap_grant(ON, None, "DMA", "1.0.0")
    )
    return trial_id


async def _call(session, relationship, run: str, step: int, component: str, reserved: int, measured: int | None, tranche="T1"):
    spend = TrialSpend(session, TranchePolicy(SHARES))
    receipt = await spend.reserve(TENANT, relationship, f"{run}:{step}", component, reserved, tranche, EVIDENCE)
    if measured is not None:
        await WalletLedger(session).settle(TENANT, receipt.reservation_id, measured, uuid.uuid4())
    return receipt


async def _measured_trial(wallet_db):
    relationship = uuid.uuid4()
    async with wallet_db() as session, session.begin():
        await _grant(session, relationship)
        for step in range(MINIMUM_SAMPLE_CALLS):
            await _call(session, relationship, "run-a", step, "observe.read", 100, 40 + step)
        for step in range(3):
            await _call(session, relationship, "run-b", step, "model.mid", 540, 300, tranche="T2")
        await _call(session, relationship, "run-c", 0, "observe.read", 100, None)  # held and not settled: not a measurement
        released = await _call(session, relationship, "run-c", 1, "model.mid", 540, None)
        await WalletLedger(session).release(TENANT, released.reservation_id, uuid.uuid4())


async def test_r068_the_measured_amount_is_stored_on_the_settled_reservation_and_the_report_reads_it(wallet_db):
    await _measured_trial(wallet_db)

    async with wallet_db() as session:
        stored = (
            await session.execute(
                text(
                    "SELECT component_id, reserved_paise, actual_paise FROM business.wallet_reservations "
                    "WHERE state = 'SETTLED' AND component_id = 'model.mid'"
                )
            )
        ).fetchall()
        report = await TrialMeasuredCosts(session).report()

    assert sorted(stored) == [("model.mid", 540, 300)] * 3  # the measured 300, not the reserved 540
    by_name = {item["component"]: item for item in report["components"]}
    assert report["settledCalls"] == MINIMUM_SAMPLE_CALLS + 3  # the held and the released reservations are not measurements
    reads = by_name["observe.read"]
    assert (reads["calls"], reads["status"], reads["minPaise"], reads["maxPaise"]) == (30, "READABLE", 40, 69)
    assert (reads["meanPaise"], reads["p50Paise"], reads["p90Paise"], reads["proposedPaisePerUnit"]) == (55, 54, 66, 66)
    model = by_name["model.mid"]
    assert (model["calls"], model["status"], model["proposedPaisePerUnit"]) == (3, TOO_FEW, None)
    assert model["proposedBasis"] == "ASSUMED_PENDING_MEASUREMENT"
    assert report["trancheShares"]["settledPaiseByTranche"] == {"T1": sum(range(40, 70)), "T2": 900, "T3": 0, "T4": 0}
    assert report["trancheShares"]["proposedShares"] == {"T1": 64, "T2": 36, "T3": 0, "T4": 0}


async def test_r068_a_window_reads_only_the_calls_settled_in_it(wallet_db):
    await _measured_trial(wallet_db)
    now = datetime.now(timezone.utc)

    async with wallet_db() as session:
        inside = await TrialMeasuredCosts(session).report(now - timedelta(hours=1), now + timedelta(hours=1))
        later = await TrialMeasuredCosts(session).report(now + timedelta(days=1), now + timedelta(days=8))

    assert inside["settledCalls"] == MINIMUM_SAMPLE_CALLS + 3
    assert later["settledCalls"] == 0 and later["components"] == []
    assert later["trancheShares"]["status"] == TOO_FEW


async def test_r068_the_report_route_answers_the_proposal_and_refuses_a_bad_window(wallet_db, monkeypatch):
    await _measured_trial(wallet_db)
    monkeypatch.setattr("database.get_session_factory", lambda: wallet_db)
    now = datetime.now(timezone.utc)

    report = await trial_router.get_trial_cost_report(None, None)
    with pytest.raises(HTTPException) as half:
        await trial_router.get_trial_cost_report(now, None)
    with pytest.raises(HTTPException) as backwards:
        await trial_router.get_trial_cost_report(now, now - timedelta(days=1))

    assert report["label"] == PROPOSAL_LABEL and report["minimumSampleCalls"] == 30
    assert (half.value.status_code, backwards.value.status_code) == (422, 422)


# --- the delivery cost is entered beside the price, audited, and read --------------------------------------------------------------------


def _costed(**changes):
    body = dma_package_body()
    body["deliveryCostPaisePerMonth"] = 30000
    body["components"][0]["deliveryCostPaisePerUnit"] = 700
    body.update(changes)
    return body


def _context() -> ValidationContext:
    return ValidationContext(
        reference=FakeReference(), declarations=dma_declarations(), minimum_margin_pct=55, deploy_maximum_paise=50000, now=START
    )


async def test_r068_the_delivery_cost_is_part_of_the_package_body_and_is_optional():
    with_cost = await validate_body(PricingKind.PACKAGE, _costed(), _context())
    without = await validate_body(PricingKind.PACKAGE, dma_package_body(), _context())

    assert with_cost.valid and with_cost.body["deliveryCostPaisePerMonth"] == 30000
    assert with_cost.body["components"][0]["deliveryCostPaisePerUnit"] == 700
    assert without.valid and "deliveryCostPaisePerMonth" not in without.body  # never defaulted
    assert PackageBody.model_validate(dma_package_body()).delivery_cost_paise_per_month is None


@pytest.mark.parametrize("changes", [{"deliveryCostPaisePerMonth": -1}, {"deliveryCostPaisePerMonth": "free"}])
async def test_r068_a_negative_or_non_numeric_delivery_cost_is_refused(changes):
    outcome = await validate_body(PricingKind.PACKAGE, _costed(**changes), _context())

    assert not outcome.valid


async def test_r068_entering_the_cost_goes_through_the_founder_path_and_is_audited():
    harness = make_harness()
    first = (await harness.service.create_draft(ADMIN, PricingKind.PACKAGE, dma_package_body())).version.version_id
    await harness.service.simulate(ADMIN, first)
    await harness.service.submit(ADMIN, first)
    await harness.service.authorize(FOUNDER, first)

    entered = (await harness.service.create_draft(ADMIN, PricingKind.PACKAGE, _costed())).version.version_id
    await harness.service.simulate(ADMIN, entered)
    await harness.service.submit(ADMIN, entered)
    with pytest.raises(PricingForbidden):
        await harness.service.authorize(ADMIN, entered)  # only the Founder authorizes
    live = await harness.service.authorize(FOUNDER, entered)

    assert live.state is VersionState.EFFECTIVE and live.body["deliveryCostPaisePerMonth"] == 30000
    assert live.body["priceInclGstPaise"] == dma_package_body()["priceInclGstPaise"]
    transitions = [(event.from_state, event.to_state, event.actor) for event in harness.repository.events if event.version_id == entered]
    assert (VersionState.SUBMITTED, VersionState.AUTHORIZED, "founder-1") in transitions
    assert harness.repository.versions[first].state is VersionState.SUPERSEDED
    with pytest.raises(PricingDraftInvalid):
        await harness.service.create_draft(ADMIN, PricingKind.PACKAGE, _costed(deliveryCostPaisePerMonth=-5))


@pytest.fixture
def pricing(monkeypatch):
    harness = make_harness()
    monkeypatch.setattr(economics_module, "SqlPricingRepository", lambda session: harness.repository)
    return harness.repository


async def test_r068_the_economics_read_gives_the_price_and_the_entered_cost_or_null(pricing):
    pricing.seed(PricingKind.PACKAGE, "package:DMA|1.0.0|STARTER", dma_package_body())

    before = await package_economics(None, AGENT_TYPE, START)
    pricing.seed(PricingKind.PACKAGE, "package:DMA|1.0.0|STARTER", _costed())
    after = await package_economics(None, AGENT_TYPE, START)
    other = await package_economics(None, "SOMEONE_ELSE", START)

    (priced,) = before["packages"]
    assert (priced["basePricePaise"], priced["monthlyBasePricePaise"]) == (169492, 169492)
    assert priced["deliveryCostPaisePerMonth"] is None and priced["componentDeliveryCosts"] == []
    (costed,) = after["packages"]
    assert costed["deliveryCostPaisePerMonth"] == 30000
    assert costed["componentDeliveryCosts"] == [{"componentId": "PROACTIVE_MESSAGE", "quantity": 30, "deliveryCostPaisePerUnit": 700}]
    assert other["packages"] == []


async def test_r068_a_package_billed_over_another_period_is_normalised_to_a_month(pricing):
    pricing.seed(PricingKind.PACKAGE, "package:DMA|1.0.0|STARTER", dma_package_body())
    pricing.seed(
        PricingKind.PACKAGE,
        "package:DMA|1.0.0|LONG",
        {**dma_package_body(package_code="LONG"), "billingPeriodDays": 60},
    )

    packages = {item["packageCode"]: item for item in (await package_economics(None, AGENT_TYPE, START))["packages"]}

    assert packages["LONG"]["monthlyBasePricePaise"] == packages["STARTER"]["basePricePaise"] // 2


# --- the SQL file -----------------------------------------------------------------------------------------------------------------------


def test_r068_the_sql_file_is_idempotent_update_class_and_adds_no_default_or_column():
    sql = SQL.read_text(encoding="utf-8")

    assert lint_sql(SQL.name, sql) == []
    assert sql.startswith("-- wc177-apply: update")
    assert "IF NOT EXISTS" in sql and "ADD CONSTRAINT pricing_versions_package_delivery_cost_valid" in sql
    assert "ADD COLUMN" not in sql and "DEFAULT" not in sql
