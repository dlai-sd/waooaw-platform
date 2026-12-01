# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
# constitutional_basis: C-023, C-026, C-059, C-088
"""The billing profile on a database built from the REAL init files, as the real billing role under forced row security.

A table with tenant_id and no policy refuses every application write, and a policy written against the wrong setting
refuses it just as quietly, so only the real role on the real table proves that the profile route's write is accepted,
that another tenant can neither read nor overwrite it, and that the invoice issuer (which sets no tenant) still reads it.

It skips unless WC179_TRIAL_CHAIN_DATABASE_URL is set; scripts/test-wc186-customer-billing-postgres.sh sets it.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from invoicing.identity import gstin_checksum, supplier_from
from invoicing.profile import GST_STATE_CODES, PROFILE_NOT_OWNED, BillingProfileError, BillingProfileStore, validated
from invoicing.service import TaxDocumentService
import test_wc179_trial_chain_postgres as _chain

# Fixtures are re-exported by name so pytest finds them in this module.
_admin, admin_url, billing_url, session_factory = (
    _chain._admin,
    _chain.admin_url,
    _chain.billing_url,
    _chain.session_factory,
)

SUPPLIER = supplier_from("DLAI Satellite Data (OPC) Pvt Ltd", "27AAKCD8188R1ZH", "Pune, Maharashtra", "27")
KARNATAKA_GSTIN = "29AAKCD8188R1Z" + gstin_checksum("29AAKCD8188R1Z")


async def _save(factory, tenant, customer, **values):
    async with factory() as session, session.begin():
        return await BillingProfileStore(session).put(
            tenant,
            customer,
            **({"legal_name": "Asha Traders Pvt Ltd", "gstin": None, "address": None, "state_code": "29"} | values),
        )


def test_the_profile_table_has_forced_row_security_with_policies_only_for_the_billing_role(admin_url: str) -> None:
    with _admin(admin_url) as cursor:
        cursor.execute(
            "SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid = 'business.billing_profiles'::regclass"
        )
        assert cursor.fetchone()[0]
        cursor.execute(
            "SELECT cmd, roles::text[] FROM pg_policies WHERE schemaname = 'business' AND tablename = 'billing_profiles'"
        )
        policies = cursor.fetchall()
    assert sorted(cmd for cmd, _ in policies) == ["INSERT", "SELECT", "UPDATE"]
    assert all(roles == ["wbe_app"] for _, roles in policies)


async def test_the_billing_role_saves_reads_and_replaces_a_profile_with_an_optional_address(admin_url, session_factory) -> None:
    tenant, customer = uuid4(), uuid4()

    saved = await _save(session_factory, tenant, customer)
    assert (saved.legal_name, saved.state_code, saved.address) == ("Asha Traders Pvt Ltd", "29", None)
    await _save(session_factory, tenant, customer, legal_name="Asha Traders LLP", gstin=KARNATAKA_GSTIN, address="MG Road")

    async with session_factory() as session, session.begin():
        read = await BillingProfileStore(session).get(tenant, customer)
    assert (read.legal_name, read.gstin, read.address) == ("Asha Traders LLP", KARNATAKA_GSTIN, "MG Road")
    with _admin(admin_url) as cursor:
        cursor.execute("SELECT count(*) FROM business.billing_profiles WHERE customer_id = %s", (str(customer),))
        assert cursor.fetchone()[0] == 1


async def test_another_tenant_can_neither_read_nor_overwrite_the_profile(session_factory) -> None:
    tenant, other, customer = uuid4(), uuid4(), uuid4()
    await _save(session_factory, tenant, customer)

    async with session_factory() as session, session.begin():
        assert await BillingProfileStore(session).get(other, customer) is None
        # Even a query that forgets its own tenant filter sees nothing of another tenant's rows inside a tenant.
        await BillingProfileStore(session)._scope(other)
        assert (
            await session.execute(
                text("SELECT count(*) FROM business.billing_profiles WHERE customer_id = :customer"), {"customer": str(customer)}
            )
        ).scalar_one() == 0
    with pytest.raises(BillingProfileError) as refused:
        await _save(session_factory, other, customer, legal_name="Someone Else")
    assert refused.value.code == PROFILE_NOT_OWNED
    async with session_factory() as session, session.begin():
        assert (await BillingProfileStore(session).get(tenant, customer)).legal_name == "Asha Traders Pvt Ltd"


async def test_a_write_that_names_no_tenant_or_a_different_one_is_refused_by_the_database(session_factory) -> None:
    insert = text(
        "INSERT INTO business.billing_profiles (customer_id, tenant_id, legal_name, state_code, updated_at) "
        "VALUES (:customer, :tenant, 'No Scope', '29', :at)"
    )
    values = {"customer": str(uuid4()), "tenant": str(uuid4()), "at": datetime.now(timezone.utc)}
    with pytest.raises(DBAPIError, match="row-level security"):
        async with session_factory() as session, session.begin():
            await session.execute(insert, values)
    with pytest.raises(DBAPIError, match="row-level security"):
        async with session_factory() as session, session.begin():
            await session.execute(text("SELECT set_config('app.current_tenant_id', :tenant, true)"), {"tenant": str(uuid4())})
            await session.execute(insert, values)


async def test_the_invoice_issuer_with_no_tenant_set_still_names_the_buyer_from_the_profile(session_factory) -> None:
    tenant, customer = uuid4(), uuid4()
    await _save(session_factory, tenant, customer, gstin=KARNATAKA_GSTIN)

    async with session_factory() as session, session.begin():
        invoice = await TaxDocumentService(session, SUPPLIER).issue_for_payment(
            payment_reference=f"pay_{uuid4().hex}", amount_paise=59_000, payer_customer_id=customer, tenant_id=tenant
        )

    assert invoice.bill_to["name"] == "Asha Traders Pvt Ltd"
    assert (invoice.bill_to["source"], invoice.place_of_supply, invoice.supply_type) == ("BILLING_PROFILE", "29", "INTER_STATE")


@settings(max_examples=60, deadline=None)
@given(
    state=st.sampled_from(sorted(GST_STATE_CODES)),
    pan=st.text(alphabet="ABCDEFGHJKLMNPQRSTUVWXYZ", min_size=5, max_size=5),
    digits=st.text(alphabet="0123456789", min_size=4, max_size=4),
    letter=st.sampled_from("ABCDEFGHJKLMNPQRSTUVWXYZ"),
    entity=st.sampled_from("123456789ABCDEFGHJKLMNPQRSTUVWXYZ"),
)
def test_a_gstin_with_the_right_check_character_is_accepted_for_its_own_state(
    state: str, pan: str, digits: str, letter: str, entity: str
) -> None:
    first_fourteen = f"{state}{pan}{digits}{letter}{entity}Z"
    number = first_fourteen + gstin_checksum(first_fourteen)

    assert validated("Asha Traders", number.lower(), None, state)[1] == number
