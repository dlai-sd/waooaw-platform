-- wc177-apply: update
-- Implements: architecture/reference/components/dma-executors-pack.md section 5.5, 5.11 GX-ADS-R015 (WC218-R037, WC218-R039, WC218-R040, WC218-R055)
-- Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md GM-R023 (WC218-R037)
-- Constitutional basis: C-023, C-043, C-056, C-059, C-062, C-063, ADR-066, ADR-069
-- WC-218 (package C): the paid advertising executor's records. (1) The included boost as typed WAOOAW-funded GRANT_INCLUDED entries in
-- ad_spend_ledger: no cash value, no fee, no invoice, lapsing at a stated time, drawn before anything else, and the customer-funded entries
-- (TOPUP, MANAGEMENT_FEE) refused while the Founder has not enabled them, so the wallet record holds no customer money. (2) The boost
-- campaign record, one row per approved create. (3) The durable safe-direction journal of ADR-069 decision 6: written before any provider
-- pause call, append-only, read back after a restart. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

-- The new entry type. The value is not used in this transaction (the constraints below compare the type as text).
DO $wc218$
DECLARE
    ledger_type regtype;
BEGIN
    -- The enum lives wherever the base chain created it, so it is found through the ledger column rather than by name.
    SELECT a.atttypid::regtype INTO ledger_type
    FROM pg_attribute a
    WHERE a.attrelid = 'business.ad_spend_ledger'::regclass AND a.attname = 'transaction_type';
    IF NOT EXISTS (
        SELECT 1 FROM pg_enum e
        WHERE e.enumtypid = ledger_type::oid AND e.enumlabel = 'GRANT_INCLUDED'
    ) THEN
        EXECUTE format('ALTER TYPE %s ADD VALUE %L', ledger_type, 'GRANT_INCLUDED');
    END IF;
END
$wc218$;

ALTER TABLE business.ad_spend_ledger ADD COLUMN IF NOT EXISTS grant_lapses_at TIMESTAMPTZ;
ALTER TABLE business.ad_spend_ledger ADD COLUMN IF NOT EXISTS grant_ref UUID;

ALTER TABLE business.ad_spend_ledger
    DROP CONSTRAINT IF EXISTS ck_ad_ledger_grant_included,
    ADD CONSTRAINT ck_ad_ledger_grant_included CHECK (
        transaction_type::text <> 'GRANT_INCLUDED'
        OR (
            grant_lapses_at IS NOT NULL
            AND platform = 'WAOOAW'
            AND amount_paise > 0
            AND razorpay_payment_id IS NULL
            AND external_invoice_id IS NULL
            AND management_fee_basis_paise IS NULL
            AND grant_ref IS NULL
        )
    );

-- A charge drawn against a grant names the grant, and a fee never rides on a grant.
ALTER TABLE business.ad_spend_ledger
    DROP CONSTRAINT IF EXISTS ck_ad_ledger_grant_draw,
    ADD CONSTRAINT ck_ad_ledger_grant_draw CHECK (
        grant_ref IS NULL
        OR (transaction_type::text = 'CHARGE' AND management_fee_basis_paise IS NULL)
    );

CREATE INDEX IF NOT EXISTS idx_ad_ledger_grant_ref
    ON business.ad_spend_ledger (grant_ref) WHERE grant_ref IS NOT NULL;

-- The customer-funded top-up and the management fee stay dormant until the Founder enables them (D-ADS-1): nothing is written.
CREATE OR REPLACE FUNCTION business.wc218_ad_ledger_dormant_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF NEW.transaction_type::text IN ('TOPUP', 'MANAGEMENT_FEE')
        AND COALESCE(current_setting('app.wc218_customer_funded_topup', TRUE), '') <> 'on' THEN
        RAISE EXCEPTION 'customer_funded_dormant' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END
$function$;

CREATE OR REPLACE TRIGGER trg_ad_ledger_dormant_guard
    BEFORE INSERT ON business.ad_spend_ledger
    FOR EACH ROW EXECUTE FUNCTION business.wc218_ad_ledger_dormant_guard();

-- Books one included grant. The grant id is chosen by the caller (one per customer and period), so booking twice books once.
CREATE OR REPLACE FUNCTION business.wc218_ad_grant_book(
    p_tenant uuid,
    p_wallet uuid,
    p_grant_id uuid,
    p_amount bigint,
    p_lapses_at timestamptz,
    p_evidence uuid,
    p_description text DEFAULT NULL
)
RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    wallet business.ad_spend_wallets%ROWTYPE;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF p_amount IS NULL OR p_amount <= 0 THEN
        RAISE EXCEPTION 'grant_amount_invalid' USING ERRCODE = 'check_violation';
    END IF;
    SELECT * INTO wallet FROM business.ad_spend_wallets WHERE id = p_wallet AND tenant_id = p_tenant;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'wallet_not_found' USING ERRCODE = 'no_data_found';
    END IF;
    INSERT INTO business.ad_spend_ledger (
        id, organisation_id, employment_contract_id, wallet_id, transaction_type, amount_paise, platform,
        evidence_record_id, description, grant_lapses_at
    ) VALUES (
        p_grant_id, wallet.organisation_id, wallet.employment_contract_id, wallet.id,
        'GRANT_INCLUDED', p_amount, 'WAOOAW', p_evidence, p_description, p_lapses_at
    ) ON CONFLICT (id) DO NOTHING;
    RETURN p_grant_id;
END
$function$;

-- What is left of the grants that have not lapsed at p_as_of. A lapsed grant is worth nothing and is never carried over.
CREATE OR REPLACE FUNCTION business.wc218_ad_grant_remaining(p_tenant uuid, p_wallet uuid, p_as_of timestamptz)
RETURNS bigint
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    remaining bigint;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    SELECT COALESCE(SUM(g.amount_paise - COALESCE(d.drawn, 0)), 0) INTO remaining
    FROM business.ad_spend_ledger g
    LEFT JOIN (
        SELECT grant_ref, SUM(amount_paise) AS drawn FROM business.ad_spend_ledger
        WHERE grant_ref IS NOT NULL GROUP BY grant_ref
    ) d ON d.grant_ref = g.id
    WHERE g.wallet_id = p_wallet AND g.organisation_id = (
            SELECT w.organisation_id FROM business.ad_spend_wallets w WHERE w.id = p_wallet AND w.tenant_id = p_tenant
        )
        AND g.transaction_type::text = 'GRANT_INCLUDED' AND g.grant_lapses_at > p_as_of;
    RETURN remaining;
END
$function$;

-- Draws p_amount from the grants that have not lapsed, the one that lapses first first, as charge rows that name the grant. It never
-- draws more than is left (the rest would be customer-funded, which is dormant) and a repeat of p_draw_id draws nothing more.
CREATE OR REPLACE FUNCTION business.wc218_ad_grant_draw(
    p_tenant uuid,
    p_wallet uuid,
    p_draw_id uuid,
    p_amount bigint,
    p_campaign text,
    p_evidence uuid,
    p_as_of timestamptz
)
RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    wallet business.ad_spend_wallets%ROWTYPE;
    grant_row record;
    left_to_draw bigint := p_amount;
    take bigint;
    drawn_total bigint := 0;
    row_id uuid;
    inserted integer;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF p_amount IS NULL OR p_amount <= 0 THEN
        RAISE EXCEPTION 'draw_amount_invalid' USING ERRCODE = 'check_violation';
    END IF;
    SELECT * INTO wallet FROM business.ad_spend_wallets WHERE id = p_wallet AND tenant_id = p_tenant FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'wallet_not_found' USING ERRCODE = 'no_data_found';
    END IF;
    SELECT COALESCE(SUM(amount_paise), 0) INTO drawn_total FROM business.ad_spend_ledger
        WHERE wallet_id = wallet.id AND transaction_type::text = 'CHARGE' AND grant_ref IS NOT NULL
            AND id IN (SELECT md5(p_draw_id::text || g.id::text)::uuid FROM business.ad_spend_ledger g WHERE g.wallet_id = wallet.id);
    IF drawn_total > 0 THEN
        RETURN drawn_total;
    END IF;
    IF business.wc218_ad_grant_remaining(p_tenant, p_wallet, p_as_of) < p_amount THEN
        RAISE EXCEPTION 'grant_exhausted' USING ERRCODE = 'check_violation';
    END IF;
    FOR grant_row IN
        SELECT g.id, g.amount_paise - COALESCE(d.drawn, 0) AS available
        FROM business.ad_spend_ledger g
        LEFT JOIN (
            SELECT grant_ref, SUM(amount_paise) AS drawn FROM business.ad_spend_ledger
            WHERE grant_ref IS NOT NULL GROUP BY grant_ref
        ) d ON d.grant_ref = g.id
        WHERE g.wallet_id = wallet.id AND g.transaction_type::text = 'GRANT_INCLUDED' AND g.grant_lapses_at > p_as_of
            AND g.amount_paise - COALESCE(d.drawn, 0) > 0
        ORDER BY g.grant_lapses_at, g.created_at, g.id
    LOOP
        EXIT WHEN left_to_draw <= 0;
        take := LEAST(left_to_draw, grant_row.available);
        row_id := md5(p_draw_id::text || grant_row.id::text)::uuid;
        INSERT INTO business.ad_spend_ledger (
            id, organisation_id, employment_contract_id, wallet_id, transaction_type, amount_paise, platform,
            external_campaign_id, evidence_record_id, grant_ref
        ) VALUES (
            row_id, wallet.organisation_id, wallet.employment_contract_id, wallet.id,
            'CHARGE', take, 'META', p_campaign, p_evidence, grant_row.id
        ) ON CONFLICT (id) DO NOTHING;
        GET DIAGNOSTICS inserted = ROW_COUNT;
        left_to_draw := left_to_draw - take;
    END LOOP;
    RETURN p_amount;
END
$function$;

REVOKE ALL ON FUNCTION business.wc218_ad_grant_book(uuid, uuid, uuid, bigint, timestamptz, uuid, text) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc218_ad_grant_remaining(uuid, uuid, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc218_ad_grant_draw(uuid, uuid, uuid, bigint, text, uuid, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc218_ad_grant_book(uuid, uuid, uuid, bigint, timestamptz, uuid, text) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc218_ad_grant_remaining(uuid, uuid, timestamptz) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc218_ad_grant_draw(uuid, uuid, uuid, bigint, text, uuid, timestamptz) TO business_app;

-- One row per approved boost. The approved terms and the stop rules ride in data; the columns are what a sweep and a lookup need.
CREATE TABLE IF NOT EXISTS business.ads_boost_campaigns (
    campaign_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    idempotency_key TEXT NOT NULL CHECK (char_length(idempotency_key) BETWEEN 1 AND 200),
    state TEXT NOT NULL CHECK (
        state IN ('RESERVED', 'DISPATCHING', 'ACTIVE', 'PAUSE_PENDING', 'PAUSED', 'RECONCILING', 'FAILED', 'OUTCOME_UNKNOWN', 'SUPERSEDED')
    ),
    spend_blocked BOOLEAN NOT NULL DEFAULT FALSE,
    data JSONB NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (tenant_id, idempotency_key)
);
ALTER TABLE business.ads_boost_campaigns OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_ads_boost_campaigns_relationship
    ON business.ads_boost_campaigns (tenant_id, relationship_id, state);
CREATE INDEX IF NOT EXISTS idx_ads_boost_campaigns_live
    ON business.ads_boost_campaigns (state) WHERE state IN ('ACTIVE', 'PAUSE_PENDING');

CREATE OR REPLACE FUNCTION business.wc218_ads_boost_campaigns_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'ads_campaign_not_deletable' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.campaign_id IS DISTINCT FROM OLD.campaign_id
        OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
        OR NEW.relationship_id IS DISTINCT FROM OLD.relationship_id
        OR NEW.idempotency_key IS DISTINCT FROM OLD.idempotency_key THEN
        RAISE EXCEPTION 'ads_campaign_identity_immutable' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END
$function$;

CREATE OR REPLACE TRIGGER trg_ads_boost_campaigns_guard
    BEFORE UPDATE OR DELETE ON business.ads_boost_campaigns
    FOR EACH ROW EXECUTE FUNCTION business.wc218_ads_boost_campaigns_guard();

ALTER TABLE business.ads_boost_campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ads_boost_campaigns FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ads_boost_campaigns_relationship_isolation ON business.ads_boost_campaigns;
CREATE POLICY ads_boost_campaigns_relationship_isolation ON business.ads_boost_campaigns TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ads_boost_campaigns_owner ON business.ads_boost_campaigns;
CREATE POLICY ads_boost_campaigns_owner ON business.ads_boost_campaigns TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.ads_boost_campaigns FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.ads_boost_campaigns TO business_app;
GRANT UPDATE (state, spend_blocked, data, version, updated_at) ON business.ads_boost_campaigns TO business_app;

-- The spend monitor has no relationship in hand: it finds the running boosts here (identifiers only) and then acts inside a scope set for
-- one tenant and relationship.
CREATE OR REPLACE FUNCTION business.wc218_ads_live_campaigns()
RETURNS TABLE (tenant_id uuid, relationship_id uuid, campaign_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT c.tenant_id, c.relationship_id, c.campaign_id
    FROM business.ads_boost_campaigns c
    WHERE c.state IN ('ACTIVE', 'PAUSE_PENDING')
$function$;
REVOKE ALL ON FUNCTION business.wc218_ads_live_campaigns() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc218_ads_live_campaigns() TO business_app;

-- The safe-direction journal (ADR-069 decision 6): in the database, not in memory, with a deterministic id, written before the provider
-- call and never deleted. SPEND_HALT_RECORDED goes to the Constitutional Engine on recovery in sequence order, with the delay recorded.
CREATE TABLE IF NOT EXISTS business.safe_direction_journal (
    journal_id UUID PRIMARY KEY,
    sequence BIGINT GENERATED ALWAYS AS IDENTITY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    campaign_id UUID NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('PAUSE_BOOST', 'CANCEL_QUEUED_SENDS')),
    trigger_code TEXT NOT NULL CHECK (char_length(trigger_code) BETWEEN 1 AND 64),
    parent_decision_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    provider_called_at TIMESTAMPTZ,
    provider_outcome TEXT CHECK (provider_outcome IS NULL OR char_length(provider_outcome) BETWEEN 1 AND 64),
    submitted_at TIMESTAMPTZ,
    submit_delay_seconds INTEGER CHECK (submit_delay_seconds IS NULL OR submit_delay_seconds >= 0),
    alerted_at TIMESTAMPTZ
);
ALTER TABLE business.safe_direction_journal OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_safe_direction_journal_open
    ON business.safe_direction_journal (sequence) WHERE submitted_at IS NULL;

CREATE OR REPLACE FUNCTION business.wc218_safe_direction_journal_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'safe_direction_journal_append_only' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.journal_id IS DISTINCT FROM OLD.journal_id
        OR NEW.sequence IS DISTINCT FROM OLD.sequence
        OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
        OR NEW.relationship_id IS DISTINCT FROM OLD.relationship_id
        OR NEW.campaign_id IS DISTINCT FROM OLD.campaign_id
        OR NEW.action IS DISTINCT FROM OLD.action
        OR NEW.trigger_code IS DISTINCT FROM OLD.trigger_code
        OR NEW.parent_decision_id IS DISTINCT FROM OLD.parent_decision_id
        OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
        RAISE EXCEPTION 'safe_direction_journal_append_only' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END
$function$;

CREATE OR REPLACE TRIGGER trg_safe_direction_journal_guard
    BEFORE UPDATE OR DELETE ON business.safe_direction_journal
    FOR EACH ROW EXECUTE FUNCTION business.wc218_safe_direction_journal_guard();

ALTER TABLE business.safe_direction_journal ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.safe_direction_journal FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS safe_direction_journal_relationship_isolation ON business.safe_direction_journal;
CREATE POLICY safe_direction_journal_relationship_isolation ON business.safe_direction_journal TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS safe_direction_journal_owner ON business.safe_direction_journal;
CREATE POLICY safe_direction_journal_owner ON business.safe_direction_journal TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.safe_direction_journal FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.safe_direction_journal TO business_app;
GRANT UPDATE (provider_called_at, provider_outcome, submitted_at, submit_delay_seconds, alerted_at)
    ON business.safe_direction_journal TO business_app;

-- The recovery pass and the overdue alert have no relationship in hand: rows not yet submitted, oldest first, identifiers only.
CREATE OR REPLACE FUNCTION business.wc218_safe_direction_unsubmitted()
RETURNS TABLE (tenant_id uuid, relationship_id uuid, journal_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT j.tenant_id, j.relationship_id, j.journal_id
    FROM business.safe_direction_journal j
    WHERE j.submitted_at IS NULL
    ORDER BY j.sequence
$function$;
REVOKE ALL ON FUNCTION business.wc218_safe_direction_unsubmitted() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc218_safe_direction_unsubmitted() TO business_app;
