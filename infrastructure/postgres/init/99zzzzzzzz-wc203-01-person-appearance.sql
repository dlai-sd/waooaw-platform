-- wc177-apply: update
-- Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R002
-- Constitutional basis: C-023, C-026, C-059, C-063
-- The look and layout a signed-in person keeps on the account (skin, colours, density, layout choices), so they follow the
-- person to another device. One row per person, found by the validated sign-in issuer and subject, so a Founder or a staff
-- member with no customer workspace has one too. The value is cosmetic text built from a fixed list of names and values;
-- the application checks it before it is stored. The role the application uses sees and writes only the row of the actor
-- the request names. Idempotent. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.person_appearance (
    actor_issuer  VARCHAR(256) NOT NULL,
    actor_subject VARCHAR(256) NOT NULL,
    appearance    VARCHAR(512) NOT NULL DEFAULT '',
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    PRIMARY KEY (actor_issuer, actor_subject)
);
ALTER TABLE business.person_appearance OWNER TO bp_owner;

ALTER TABLE business.person_appearance ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.person_appearance FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS person_appearance_actor_scope ON business.person_appearance;
CREATE POLICY person_appearance_actor_scope ON business.person_appearance
    TO business_app
    USING (
        actor_issuer = NULLIF(current_setting('app.identity_issuer', true), '')
        AND actor_subject = NULLIF(current_setting('app.identity_subject', true), '')
    )
    WITH CHECK (
        actor_issuer = NULLIF(current_setting('app.identity_issuer', true), '')
        AND actor_subject = NULLIF(current_setting('app.identity_subject', true), '')
    );

REVOKE ALL ON business.person_appearance FROM PUBLIC, business_app;
GRANT SELECT, INSERT, UPDATE ON business.person_appearance TO business_app;
