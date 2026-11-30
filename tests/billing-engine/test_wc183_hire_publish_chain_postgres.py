# Implements: work-contracts/WC-183-demo-hire-walk-defects.md WC183-R006 (the Founder's publish chain); proves R001 and R002
# constitutional_basis: C-023, C-026, C-059, C-088
"""The Founder's publish chain on a database built from the REAL init files, as the real billing role.

Demo's first Hire walk stopped before any customer saw a price: authorizing a rate answered "Pricing administration
is unavailable" because Billing sent the Constitutional Engine no tenant, and nothing tested the chain from a rate to a
package on sale. Here the production PricingService, the SQL repository, the real Digital Marketing manifest and the
real CE adapter run on a connection of the real `billing_runtime` login with row security forced. The CE itself is a
stand-in that refuses a call without x-tenant-id, exactly as the real engine does.

It skips unless WC179_TRIAL_CHAIN_DATABASE_URL is set; scripts/test-wc179-trial-chain-postgres.sh sets it.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from markup.package_engine import SqlPackageReferenceData
from package_catalog import PackageCatalog
from pricing.declarations import ManifestDeclarationSource, RegistryAliasedReference
from pricing.margin_watch import LoggingBreachReporter
from pricing.models import ActorContext, EffectiveRole, PackageComponentNotAvailable, PricingKind, VersionState
from pricing.repository import SqlPricingRepository
from pricing.service import CeEvidenceRecorder, PricingService
from test_wc179_trial_chain_postgres import admin_url, billing_url, session_factory  # noqa: F401  (fixtures)

BILLING_SOURCE = Path(__file__).resolve().parents[2] / "src" / "billing-engine"


def _real_module(name: str) -> Any:
    """The billing engine's own module: this directory's conftest replaces config and ce_validator with mocks."""
    spec = importlib.util.spec_from_file_location(f"wc183_real_{name}", BILLING_SOURCE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # pydantic resolves forward references through the registered module
    spec.loader.exec_module(module)
    return module

AGENT_TYPE = "DIGITAL_MARKETING_LOCAL_SERVICE"
AGENT_VERSION = "1.0.0"
CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
FOUNDER = ActorContext("founder-chain-test", EffectiveRole.FOUNDER, step_up=True)

WHATSAPP_RATE = {
    "threadId": "whatsapp_template_utility",
    "provider": "Meta WhatsApp Cloud API",
    "unit": "Per message",
    "rawCostPaise": 50,
    "fxBufferPct": 0,
    "opsOverheadPct": 10,
    "riskPremiumPct": 10,
}


def _component(component_id: str, kind: str, quantity: int, share: int, recipe: list[dict[str, Any]], **more: Any) -> dict:
    return {
        "componentId": component_id,
        "kind": kind,
        "quantity": quantity,
        "cadence": "SPREAD",
        "priceAllocationPaise": share,
        "recipe": recipe,
        "topupAllowed": False,
        **more,
    }


def starter_live_body() -> dict[str, Any]:
    """The package in architecture/reference/runbooks/dma-starter-package-demo.md, as the Founder keys it."""
    llm = "llm_mid_gemini"
    return {
        "agentType": AGENT_TYPE,
        "agentVersion": AGENT_VERSION,
        "packageCode": "STARTER_LIVE",
        "displayName": "Digital Marketing Starter",
        "billingPeriodDays": 30,
        "priceInclGstPaise": 59900,
        "gstRatePercent": 18,
        "infrastructureSharePaise": 18000,
        "components": [
            _component("CONTENT_PLAN", "COUNTED", 1, 3000, [{"threadId": llm, "unitsPerUnit": 10}]),
            _component("CONTENT_DRAFT", "COUNTED", 8, 12000, [{"threadId": llm, "unitsPerUnit": 4}]),
            _component("CONTENT_ASSET", "COUNTED", 5, 9000, [{"threadId": "image_gen_per_image", "unitsPerUnit": 1}]),
            _component("SOCIAL_PUBLICATION", "COUNTED", 8, 6000, [{"threadId": llm, "unitsPerUnit": 2}]),
            _component(
                "SOCIAL_OBSERVATION", "SELECTED", 2, 18000, [{"threadId": llm, "unitsPerUnit": 5}], selectableMaximum=4
            ),
            _component(
                "PROACTIVE_MESSAGE", "COUNTED", 30, 11900, [{"threadId": "whatsapp_template_utility", "unitsPerUnit": 1}]
            ),
        ],
    }


class _StrictCeStub:
    """The real engine refuses a call that carries no tenant (Unauthenticated) and allows a pricing action."""

    def __init__(self) -> None:
        self.tenants: list[str] = []

    async def ValidateAction(self, request: Any, *, timeout: float, metadata: Any = ()) -> Any:  # noqa: N802, ASYNC109
        tenant = dict(metadata).get("x-tenant-id")
        if not tenant:
            raise RuntimeError("UNAUTHENTICATED: x-tenant-id gRPC metadata is required")
        self.tenants.append(tenant)
        return SimpleNamespace(decision=1, constitutional_basis="C-088")


class _Protobuf:
    DCM_CATEGORY_DETERMINISTIC_REQUIRED = 1
    DCM_CATEGORY_CONSISTENT_SUFFICIENT = 2
    APPROVAL_TYPE_PRE_AUTHORIZED = 4
    VALIDATION_DECISION_ALLOW = 1

    @staticmethod
    def ValidateActionRequest(**values: Any) -> SimpleNamespace:  # noqa: N802
        return SimpleNamespace(**values)


@pytest.fixture
def contracts_root(tmp_path: Path) -> Path:
    """The real Digital Marketing manifest, as admitted today: every component the Starter package sells is DEFAULT_OFF."""
    shutil.copytree(CONTRACTS, tmp_path / "as-admitted" / "digital-marketing-agent")
    return tmp_path / "as-admitted"


@pytest.fixture
def contracts_with_components_switched_on(tmp_path: Path) -> Path:
    """What WC-169 R014 asks of the Founder: the components the package names are declared AVAILABLE (AD_BOOST is not)."""
    shutil.copytree(CONTRACTS, tmp_path / "switched-on" / "digital-marketing-agent")
    path = tmp_path / "switched-on" / "digital-marketing-agent" / "employment-interface-manifest.v1.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for component in manifest["experience"]["components"]:
        if component["availability"] == "DEFAULT_OFF":
            component["availability"] = "AVAILABLE"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path / "switched-on"


@pytest.fixture
def ce(monkeypatch: pytest.MonkeyPatch) -> tuple[Any, _StrictCeStub]:
    for name, value in {
        "DATABASE_URL": "postgresql+asyncpg://unused",
        "REDIS_URL": "redis://unused:6379/0",
        "OPS_AUTH_TOKEN": "chain-test",
        "CONSTITUTIONAL_ENGINE_ADDRESS": "unused:5002",
        "BILLING_CONTRACT_ID": "goal006-demo",
    }.items():
        monkeypatch.setenv(name, value)
    settings = _real_module("config").Settings()
    stub = _StrictCeStub()
    validator = _real_module("ce_validator").ConstitutionalEngineValidator(
        settings, channel=object(), stub=stub, protobuf=_Protobuf
    )
    return validator, stub


def _service(session: Any, contracts_root: Path, validator: Any) -> PricingService:
    return PricingService(
        repository=SqlPricingRepository(session),
        reference=RegistryAliasedReference(SqlPackageReferenceData(session)),
        declarations=ManifestDeclarationSource.from_directory(contracts_root),
        evidence=CeEvidenceRecorder(validator.validate_action),
        clock=lambda: datetime.now(timezone.utc),
        breach_reporter=LoggingBreachReporter(),
    )


async def _publish(service: PricingService, kind: PricingKind, body: dict[str, Any]) -> Any:
    draft = await service.create_draft(FOUNDER, kind, body)
    assert not draft.violations, [(item.code, item.field, item.message) for item in draft.violations]
    await service.simulate(FOUNDER, draft.version.version_id)
    await service.submit(FOUNDER, draft.version.version_id)
    return await service.authorize(FOUNDER, draft.version.version_id)


@pytest.mark.asyncio
async def test_the_founder_publishes_the_starter_package_and_a_hire_price_appears(
    session_factory: Any,  # noqa: F811
    contracts_root: Path,
    contracts_with_components_switched_on: Path,
    ce: Any,
) -> None:
    validator, stub = ce
    async with session_factory() as session:
        service = _service(session, contracts_root, validator)

        rate = await _publish(service, PricingKind.RATE, WHATSAPP_RATE)
        assert rate.state in (VersionState.AUTHORIZED, VersionState.EFFECTIVE)

        package = await _publish(service, PricingKind.PACKAGE, starter_live_body())
        assert package.state in (VersionState.AUTHORIZED, VersionState.EFFECTIVE)

        # As admitted today the package cannot go on sale: the manifest declares its components DEFAULT_OFF (WC-169 R014).
        with pytest.raises(PackageComponentNotAvailable):
            await service.activate_for_sale(FOUNDER, package.version_id)
        async with session_factory() as nothing_on_sale:
            before = await PackageCatalog(nothing_on_sale).list_for_sale(AGENT_TYPE, AGENT_VERSION, after=None, limit=100)
        assert "STARTER_LIVE" not in {item.package_code for item in before.items}

        # The Founder's R014 decision declares the named components AVAILABLE; the same package then opens for sale.
        switched_on = _service(session, contracts_with_components_switched_on, validator)
        on_sale = await switched_on.activate_for_sale(FOUNDER, package.version_id)
        assert on_sale.version_id == package.version_id

    assert set(stub.tenants) == {"00000000-0000-0000-0000-000000000000"}, "every CE call names the platform tenant"
    async with session_factory() as session:
        page = await PackageCatalog(session).list_for_sale(AGENT_TYPE, AGENT_VERSION, after=None, limit=100)
    offered = {item.package_code: item for item in page.items}
    assert "STARTER_LIVE" in offered, "Hire needs an active bundle profile for the package"
    assert offered["STARTER_LIVE"].price_incl_gst_paise == 59900
    assert offered["STARTER_LIVE"].billing_period_days == 30
