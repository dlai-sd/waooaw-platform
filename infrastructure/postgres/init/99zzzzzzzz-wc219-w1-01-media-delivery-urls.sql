-- wc177-apply: update
-- Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: durable delivery URLs of approved assets)
-- Constitutional basis: C-023, C-059, C-062, C-063
-- WC-219 (package W1): the delivery URLs of approved pictures were held in the memory of one instance, so a restart or a second instance
-- could not serve a URL it did not issue. This table keeps them. A row holds the SHA-256 of the random token (never the token or the URL),
-- the approved asset reference and its digest, and the expiry; it holds no customer text, no credential and no secret. The public delivery
-- route knows only the token, so a row is found by the hash through a function that returns that row alone; every other read and write runs
-- inside the tenant and relationship scope like the neighbouring Contact Book tables. A URL is revoked, never edited otherwise, and a row
-- leaves only through the purge function, seven days after it expired. The update job wraps this file in one transaction, so it carries no
-- BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.media_delivery_urls (
    locator_hash CHAR(64) PRIMARY KEY CHECK (locator_hash ~ '^[0-9a-f]{64}$'),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    idempotency_key TEXT NOT NULL CHECK (char_length(idempotency_key) BETWEEN 1 AND 200),
    asset_ref TEXT NOT NULL CHECK (asset_ref ~ '^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$'),
    asset_digest CHAR(64) NOT NULL CHECK (asset_digest ~ '^[0-9a-f]{64}$'),
    issued_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ
);
ALTER TABLE business.media_delivery_urls OWNER TO bp_owner;

CREATE INDEX IF NOT EXISTS idx_media_delivery_urls_intent
    ON business.media_delivery_urls (tenant_id, idempotency_key);
CREATE INDEX IF NOT EXISTS idx_media_delivery_urls_expiry
    ON business.media_delivery_urls (expires_at);

ALTER TABLE business.media_delivery_urls ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.media_delivery_urls FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS media_delivery_urls_relationship_isolation ON business.media_delivery_urls;
CREATE POLICY media_delivery_urls_relationship_isolation ON business.media_delivery_urls TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS media_delivery_urls_owner ON business.media_delivery_urls;
CREATE POLICY media_delivery_urls_owner ON business.media_delivery_urls TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.media_delivery_urls FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.media_delivery_urls TO business_app;

-- The delivery route has a token and no relationship: it finds the one row of that token's hash. The hash is of 32 random bytes, so it
-- names nothing a caller could guess. Identifiers and the asset reference come back, never anything else.
CREATE OR REPLACE FUNCTION business.wc219_media_url_resolve(p_locator_hash text)
RETURNS TABLE (
    tenant_id uuid,
    relationship_id uuid,
    idempotency_key text,
    asset_ref text,
    asset_digest text,
    expires_at timestamptz,
    revoked boolean
)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT u.tenant_id, u.relationship_id, u.idempotency_key, u.asset_ref, u.asset_digest::text, u.expires_at,
           u.revoked_at IS NOT NULL
    FROM business.media_delivery_urls u
    WHERE u.locator_hash = p_locator_hash
$function$;

-- Settling an intent revokes every URL it issued and names the asset digests it revoked. Revoking twice changes nothing.
CREATE OR REPLACE FUNCTION business.wc219_media_url_revoke(p_tenant uuid, p_idempotency_key text, p_at timestamptz)
RETURNS TABLE (asset_digest text)
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    UPDATE business.media_delivery_urls u
    SET revoked_at = p_at
    WHERE u.tenant_id = p_tenant AND u.idempotency_key = p_idempotency_key AND u.revoked_at IS NULL
    RETURNING u.asset_digest::text
$function$;

-- Retention: a row that expired more than seven days ago is of no use to anyone.
CREATE OR REPLACE FUNCTION business.wc219_media_url_purge(p_as_of timestamptz DEFAULT now())
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    removed integer;
BEGIN
    DELETE FROM business.media_delivery_urls WHERE expires_at < p_as_of - interval '7 days';
    GET DIAGNOSTICS removed = ROW_COUNT;
    RETURN removed;
END
$function$;

REVOKE ALL ON FUNCTION business.wc219_media_url_resolve(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc219_media_url_revoke(uuid, text, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc219_media_url_purge(timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc219_media_url_resolve(text) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc219_media_url_revoke(uuid, text, timestamptz) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc219_media_url_purge(timestamptz) TO business_app;
