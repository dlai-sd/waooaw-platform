# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
# Constitutional basis: C-023, C-059, C-088
"""The billing profile: written and read inside one tenant, GSTIN checked, and carried onto the tax invoice."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from fastapi import HTTPException
from hypothesis import given, settings
from hypothesis import strategies as st
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent))

from invoicing import profile_routes  # noqa: E402
from invoicing.identity import gstin_checksum, supplier_from  # noqa: E402
from invoicing.profile import (  # noqa: E402
    GSTIN_INVALID,
    GSTIN_STATE_MISMATCH,
    LEGAL_NAME_REQUIRED,
    PROFILE_NOT_OWNED,
    STATE_INVALID,
    BillingProfileError,
    BillingProfileStore,
    validated,
)
from invoicing.render import render_html  # noqa: E402
from invoicing.service import TaxDocumentService  # noqa: E402
from wc136_commercial_ddl import WC172_DDL, install  # noqa: E402

TENANT = UUID("11111111-1111-4111-8111-111111111111")
OTHER_TENANT = UUID("55555555-5555-4555-8555-555555555555")
CUSTOMER = UUID("22222222-2222-4222-8222-222222222222")
SUPPLIER = supplier_from("DLAI Satellite Data (OPC) Pvt Ltd", "27AAKCD8188R1ZH", "Pune, Maharashtra", "27")
JAN = datetime(2027, 1, 15, 6, 0, tzinfo=timezone.utc)
KARNATAKA_GSTIN = "29AAKCD8188R1Z" + gstin_checksum("29AAKCD8188R1Z")


@pytest_asyncio.fixture
async def installed(wallet_db):
    async with wallet_db() as opened, opened.begin():
        await install(opened, WC172_DDL)
        await opened.execute(
            text(
                "CREATE TABLE IF NOT EXISTS business.payment_intents "
                "(razorpay_payment_id TEXT, tenant_id TEXT, relationship_id TEXT)"
            )
        )
    return wallet_db


@pytest_asyncio.fixture
async def session(installed):
    async with installed() as opened:
        yield opened


async def _put(store: BillingProfileStore, tenant: UUID = TENANT, **overrides):
    values = {"legal_name": "Asha Traders Pvt Ltd", "gstin": None, "address": None, "state_code": "29"} | overrides
    return await store.put(tenant, CUSTOMER, **values)


async def test_a_profile_is_saved_read_back_and_replaced_by_the_next_save(session) -> None:
    store = BillingProfileStore(session, now=lambda: JAN)
    assert await store.get(TENANT, CUSTOMER) is None

    saved = await _put(store, legal_name="  Asha   Traders Pvt Ltd ", address="12 MG Road\nBengaluru")
    assert (saved.legal_name, saved.state_code, saved.gstin) == ("Asha Traders Pvt Ltd", "29", None)
    assert (await store.get(TENANT, CUSTOMER)).address == "12 MG Road\nBengaluru"

    await _put(store, legal_name="Asha Traders LLP", gstin=KARNATAKA_GSTIN.lower())
    again = await store.get(TENANT, CUSTOMER)
    assert (again.legal_name, again.gstin, again.address) == ("Asha Traders LLP", KARNATAKA_GSTIN, None)


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"legal_name": "   "}, LEGAL_NAME_REQUIRED),
        ({"state_code": ""}, STATE_INVALID),
        ({"state_code": "28"}, STATE_INVALID),
        ({"state_code": "KA"}, STATE_INVALID),
        ({"gstin": "29AAKCD8188R1ZA"}, GSTIN_INVALID),
        ({"gstin": "not-a-gstin"}, GSTIN_INVALID),
        ({"gstin": "27AAKCD8188R1ZH"}, GSTIN_STATE_MISMATCH),
    ],
)
async def test_a_profile_without_a_name_and_state_or_with_a_wrong_gstin_is_refused_and_nothing_is_stored(
    session, overrides: dict, code: str
) -> None:
    store = BillingProfileStore(session, now=lambda: JAN)
    with pytest.raises(BillingProfileError) as refused:
        await _put(store, **overrides)
    assert refused.value.code == code
    assert await store.get(TENANT, CUSTOMER) is None


async def test_a_profile_is_invisible_to_and_cannot_be_overwritten_by_another_tenant(session) -> None:
    store = BillingProfileStore(session, now=lambda: JAN)
    await _put(store)

    assert await store.get(OTHER_TENANT, CUSTOMER) is None
    with pytest.raises(BillingProfileError) as refused:
        await _put(store, tenant=OTHER_TENANT, legal_name="Someone Else")
    assert refused.value.code == PROFILE_NOT_OWNED
    assert (await store.get(TENANT, CUSTOMER)).legal_name == "Asha Traders Pvt Ltd"


async def test_the_invoice_names_the_buyer_and_takes_the_place_of_supply_from_the_profile(session) -> None:
    await _put(BillingProfileStore(session, now=lambda: JAN), gstin=KARNATAKA_GSTIN)
    service = TaxDocumentService(session, SUPPLIER, now=lambda: JAN)

    invoice = await service.issue_for_payment(payment_reference="pay_188", amount_paise=59_000, payer_customer_id=CUSTOMER)

    assert invoice.bill_to["name"] == "Asha Traders Pvt Ltd"
    assert invoice.bill_to["source"] == "BILLING_PROFILE"
    assert (invoice.place_of_supply, invoice.supply_type) == ("29", "INTER_STATE")
    assert invoice.split.igst_paise > 0 and invoice.split.cgst_paise == 0
    readable = render_html(invoice)
    assert "Asha Traders Pvt Ltd" in readable and f"GSTIN {KARNATAKA_GSTIN}" in readable
    assert "Place of supply: state code 29" in readable


async def test_the_route_writes_and_reads_for_the_signed_customer_with_the_exact_body_digest(installed, monkeypatch) -> None:
    seen: list[tuple[str, str]] = []

    def verified(request, operation, digest, predicate):
        seen.append((operation, digest))
        context = SimpleNamespace(
            tenant_id=str(TENANT), subject_reference=str(CUSTOMER), actor_subject="actor-1", correlation_id="corr-1"
        )
        assert predicate(context)
        assert not predicate(SimpleNamespace(**{**vars(context), "subject_reference": str(uuid4())}))
        assert not predicate(SimpleNamespace(**{**vars(context), "tenant_id": str(OTHER_TENANT)}))
        return context

    monkeypatch.setattr(profile_routes, "get_session_factory", lambda: installed)
    monkeypatch.setattr(profile_routes, "_verify", verified)
    raw = json.dumps({"legalName": "A & B <Traders> Café", "stateCode": "29", "gstin": None, "address": None}).encode()

    async def body() -> bytes:
        return raw

    request = SimpleNamespace(headers={"X-Correlation-ID": "corr-1"}, method="PUT", body=body)
    written = await profile_routes.put_billing_profile(request, tenant_id=TENANT, customer_id=CUSTOMER)
    read = await profile_routes.get_billing_profile(request, tenant_id=TENANT, customer_id=CUSTOMER)

    assert written["profile"]["legalName"] == "A & B <Traders> Café"
    assert read["profile"] == written["profile"] and read["profile"]["stateCode"] == "29"
    assert seen[0] == (profile_routes.PUT_OPERATION, hashlib.sha256(raw).hexdigest())
    assert seen[1] == (profile_routes.GET_OPERATION, hashlib.sha256(b"").hexdigest())


@pytest.mark.parametrize(
    ("payload", "status", "code"),
    [
        ({"legalName": "Asha", "stateCode": ""}, 422, STATE_INVALID),
        ({"legalName": "Asha", "stateCode": "29", "gstin": "29AAKCD8188R1ZA"}, 422, GSTIN_INVALID),
        ({"legalName": "Asha", "stateCode": "29", "unexpected": True}, 422, "BILLING_PROFILE_INVALID"),
    ],
)
async def test_the_route_refuses_an_incomplete_or_malformed_profile_with_a_code(
    installed, monkeypatch, payload: dict, status: int, code: str
) -> None:
    monkeypatch.setattr(profile_routes, "get_session_factory", lambda: installed)
    monkeypatch.setattr(profile_routes, "_verify", lambda request, operation, digest, predicate: None)

    async def body() -> bytes:
        return json.dumps(payload).encode()

    request = SimpleNamespace(headers={}, method="PUT", body=body)
    with pytest.raises(HTTPException) as refused:
        await profile_routes.put_billing_profile(request, tenant_id=TENANT, customer_id=CUSTOMER)
    assert (refused.value.status_code, refused.value.detail) == (status, {"code": code})


@settings(max_examples=60, deadline=None)
@given(name=st.text(alphabet=st.characters(blacklist_categories=("Cc", "Cs")), min_size=1, max_size=60))
def test_a_legal_name_is_trimmed_once_and_stays_the_same_when_checked_again(name: str) -> None:
    if not " ".join(name.split()):
        with pytest.raises(BillingProfileError):
            validated(name, None, None, "27")
        return

    first = validated(name, None, None, "27")[0]

    assert first == " ".join(name.split())
    assert validated(first, None, None, "27")[0] == first
