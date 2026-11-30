# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R013, WC186-R014, WC186-R015
# Constitutional basis: C-023, C-059, C-063, C-088
"""The Founder screens keep to their contracts: the controller, the public spec, the owner calls and the grants agree."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "architecture/reference/api-specs"
CONTROLLER = (ROOT / "src/business-platform/Controllers/FounderController.cs").read_text(encoding="utf-8")
SERVICE = (ROOT / "src/business-platform/Services/FounderService.cs").read_text(encoding="utf-8")


def _spec() -> dict:
    return yaml.safe_load((SPECS / "founder-sales-money-business-platform.openapi.yaml").read_text(encoding="utf-8"))


def _controller_routes() -> set[tuple[str, str]]:
    found = {
        (verb.upper(), "/api/v1/founder/" + re.sub(r"\{(\w+)\}", r"{\1}", template))
        for verb, template in re.findall(r'\[Http(Get|Post)\("([^"]+)"\)\]', CONTROLLER)
    }
    assert 'Route(FounderService.PublicRoutePrefix)' in CONTROLLER and 'PublicRoutePrefix = "api/v1/founder"' in SERVICE
    return found


def test_the_controller_serves_exactly_the_public_contract_and_only_to_the_founder() -> None:
    spec = _spec()
    declared = {
        (method.upper(), route)
        for route, item in spec["paths"].items()
        for method in item
        if method in {"get", "post"}
    }
    assert _controller_routes() == declared
    for item in spec["paths"].values():
        for operation in item.values():
            assert operation["x-required-roles"] == ["founder"]
    assert "[StaffIdentityRoute]" in CONTROLLER and "[Authorize]" in CONTROLLER
    # Only the Founder role is accepted: no pricing administrator, operations authority or customer path exists in the controller.
    assert "RequireFounder(actor)" in CONTROLLER and "IsRole(PlatformRoles.PricingAdmin)" in CONTROLLER
    assert "PlatformRoles.HasStepUp(User, DateTimeOffset.UtcNow)" in CONTROLLER, "the existing step-up helper is the only step-up check"


def test_every_owner_call_the_service_makes_is_granted_to_the_business_platform() -> None:
    registry = yaml.safe_load((ROOT / "infrastructure/workload-identity/registry.yaml").read_text(encoding="utf-8"))
    granted = {
        (grant["method"], grant["route"], grant["operation"])
        for grant in registry["route_grants"]
        if grant["caller"] == "business-platform" and grant["target"] == "billing-engine"
    }
    prefixes = {"Founder": "/internal/v1/founder", "Money": "/internal/v1/money"}
    calls = {
        (method, prefixes[prefix] + path.replace("{{", "{").replace("}}", "}"), operation)
        for operation, method, prefix, path in re.findall(
            r'new\(\s*"\w+",\s*"(wbe\w+)",\s*"(GET|POST)",\s*\$"\{(Founder|Money)\}([^"]*)"', SERVICE
        )
    }
    assert len(calls) == 9, calls
    assert calls <= granted, calls - granted
    # The writes are the existing money controls and nothing else: the Founder screens add no new write to Billing.
    assert {operation for method, _, operation in calls if method == "POST"} == {"wbeSetMoneyGate", "wbeResolveMoneyDiscrepancy"}
