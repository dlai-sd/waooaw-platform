"""Real-listener WBE host for the WC-186 customer billing cross-stack test.

The mutual TLS listener, the route grants, the delegated-context verification (including the signed body digest and the
single-use envelope) and the customer billing and commercial command routes are the real ones. Only the data behind
them is a stand-in that records what reached it, because the business rules are proved on the real tables elsewhere
(tests/billing-engine/test_wc186_customer_billing_postgres.py).
"""

# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R006
# constitutional_basis: C-023, C-059, C-063

from __future__ import annotations

import os
import ssl
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace

from fastapi import FastAPI

REPO_ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(REPO_ROOT / "src/billing-engine"))

config = ModuleType("config")
config.settings = SimpleNamespace(DATABASE_URL="sqlite+aiosqlite:///:memory:", REDIS_URL="redis://127.0.0.1:1/0")
config.Settings = lambda: config.settings
sys.modules["config"] = config

import uvicorn  # noqa: E402
from customer_billing_routes import router as customer_billing_router  # noqa: E402
from invoicing import profile_routes  # noqa: E402
from invoicing.profile import BillingProfile, validated  # noqa: E402
from mtls_protocol import MutualTlsH11Protocol  # noqa: E402
from relationship_workspace import (  # noqa: E402
    CommercialOutcome,
    CommercialProjection,
    CommercialReceipt,
    configure_relationship_workspace,
)
from relationship_workspace import router as relationship_router  # noqa: E402

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)
PROFILES: dict[tuple[uuid.UUID, uuid.UUID], BillingProfile] = {}


class StubProfileStore:
    """Keeps profiles in memory; the real store's rules and row security are proved on the real tables elsewhere."""

    def __init__(self, session) -> None:
        pass

    async def get(self, tenant_id: uuid.UUID, customer_id: uuid.UUID) -> BillingProfile | None:
        return PROFILES.get((tenant_id, customer_id))

    async def put(self, tenant_id: uuid.UUID, customer_id: uuid.UUID, *, legal_name, gstin, address, state_code):
        name, number, place, state = validated(legal_name, gstin, address, state_code)
        PROFILES[(tenant_id, customer_id)] = BillingProfile(customer_id, tenant_id, name, number, state, place, NOW)
        return PROFILES[(tenant_id, customer_id)]


class _Transaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def begin(self):
        return self


profile_routes.get_session_factory = lambda: _Transaction
profile_routes.BillingProfileStore = StubProfileStore


class StubCustomerBilling:
    """Echoes what the signed call named, so the test sees the tenant and body the real verifier accepted."""

    async def summary(self, tenant_id: uuid.UUID, relationship_id: uuid.UUID) -> dict:
        return {"schemaVersion": "1.0", "relationshipId": str(relationship_id), "state": "ACTIVE", "signedTenant": str(tenant_id)}

    async def consequence(self, tenant_id: uuid.UUID, relationship_id: uuid.UUID, request) -> dict:
        return {
            "schemaVersion": "1.0", "relationshipId": str(relationship_id), "commandKind": request.command_kind,
            "status": "PENDING", "signedTenant": str(tenant_id), "targetPackageCode": request.target_package_code,
            "componentIds": request.component_ids,
        }


class StubStore:
    def __init__(self) -> None:
        self.commands: dict[uuid.UUID, tuple[str, str, str | None, list[str] | None, str]] = {}

    async def projection(self, tenant_id: str, relationship_id: uuid.UUID) -> CommercialProjection:
        return CommercialProjection(
            schemaVersion="1.0", relationshipId=relationship_id, projectionVersion="projection-1", producedAt=NOW,
            currencyState="CURRENT", actuals="3 of 8 units used", allowance="5 units left", budget="b", forecast="f",
            thresholds="t", commercialConsequences="none",
        )

    async def submit(self, context, request, key: str) -> CommercialReceipt:
        command_id = uuid.uuid4()
        payload = request.payload
        self.commands[command_id] = (
            payload.command_kind, request.expected_projection_version, payload.target_package_code,
            payload.component_ids, key,
        )
        return CommercialReceipt(
            schemaVersion="1.0", commandId=command_id, commandKind=payload.command_kind, status="PENDING",
            acceptedAt=NOW, replayed=False,
        )

    async def outcome(self, context, command_id: uuid.UUID) -> CommercialOutcome | None:
        if command_id not in self.commands:
            return None
        kind, version, target, components, key = self.commands[command_id]
        return CommercialOutcome(
            schemaVersion="1.0", commandId=command_id, commandKind=kind, status="PENDING",
            relationshipId=uuid.UUID(context.relationship_id), effectiveAt=NOW, refundFeePaise=0,
            exportAvailableUntil=NOW,
            outcomeVersion=f"{version}|{target}|{','.join(components or [])}|{key}",
        )


app = FastAPI()
app.include_router(relationship_router)
app.include_router(customer_billing_router)
app.include_router(profile_routes.router)
configure_relationship_workspace(app)
app.state.customer_billing = StubCustomerBilling()
app.state.relationship_commercial_store = StubStore()


if __name__ == "__main__":
    credentials = Path(os.environ["WAOOAW_WORKLOAD_CREDENTIALS"])
    workload = credentials / "workloads/billing-engine"
    server = uvicorn.Config(
        app, host="127.0.0.1", port=int(os.environ["WBE_PRIVATE_PORT"]),
        http=MutualTlsH11Protocol, ssl_keyfile=str(workload / "tls-key.pem"),
        ssl_certfile=str(workload / "tls-cert.pem"),
        ssl_ca_certs=str(credentials / "trust/ca-bundle.pem"), ssl_cert_reqs=ssl.CERT_REQUIRED,
    )
    server.load()
    server.ssl.minimum_version = ssl.TLSVersion.TLSv1_2
    uvicorn.Server(server).run()
