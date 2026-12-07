#!/usr/bin/env python3
"""Provision the exact WC-124 PostgreSQL roles and Key Vault credentials without echoing values."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit

from cli_errors import fail_cli


PROVISIONER = "wc124-db-provisioner"
APPLICATION_DATABASE = "waooaw_application"
KEYCLOAK_DATABASE = "waooaw_keycloak"
TEMPORAL_DATABASE = "waooaw_temporal"
TEMPORAL_VISIBILITY_DATABASE = "waooaw_temporal_visibility"
DEMO_DATABASES = (
    APPLICATION_DATABASE,
    KEYCLOAK_DATABASE,
    TEMPORAL_DATABASE,
    TEMPORAL_VISIBILITY_DATABASE,
)
PRINCIPAL_BOOTSTRAP_NAME = "00-wc124-principal-bootstrap.sql"
PROVISIONING_SCHEMA = "wc124_provisioning"
INIT_CHAIN_LEDGER_TABLE = f"{PROVISIONING_SCHEMA}.init_chain_ledger"
# Reviewed repairs: file name -> {digest recorded on an environment -> the only digest it may move to}.
# The file is idempotent, so it is re-applied and the ledger re-recorded; any other drift still fails.
REVIEWED_DIGEST_SUPERSESSIONS: dict[str, dict[str, str]] = {
    # WC-199: applied to Demo by the update job, then rewritten as one DO block so a fresh full chain applies it.
    "99zzzzzzzz-wc199-02-youtube-connection.sql": {
        "74190d59fa9b872ce2ef39edfa944577a41cb21498ab098520d19be2703629b7": (
            "f810eb6e011b84830a84a4b3ca3e7ac9e542a58437f42d1e3a82b47a810fb4c8"
        ),
    },
}
INIT_CHAIN_LEDGER_SQL = f"""
CREATE SCHEMA IF NOT EXISTS {PROVISIONING_SCHEMA};
REVOKE ALL ON SCHEMA {PROVISIONING_SCHEMA} FROM PUBLIC;
CREATE TABLE IF NOT EXISTS {INIT_CHAIN_LEDGER_TABLE} (
    file_name text PRIMARY KEY,
    sha256 char(64) NOT NULL,
    applied_at timestamptz NOT NULL DEFAULT now(),
    applied_by text NOT NULL DEFAULT current_user
);
"""
# WC-177: the one login role that applies new additive init files through PgBouncer. It holds exactly
# these owner roles, has no default role, and cannot create roles, databases or extensions.
UPDATE_PRINCIPAL = "database_updater"
UPDATE_OWNER_ROLES = ("bp_owner", "wbe_owner")
APPLICATION_MIGRATION_ROLES = {
    "ce_migrator": "ce_owner",
    "bp_migrator": "bp_owner",
    "pr_migrator": "pr_owner",
    "air_migrator": "air_owner",
    "billing_migrator": "billing_owner",
    "web_session_migrator": "web_session_owner",
}
REQUIRED_IDENTITY_RELATIONS = (
    "registrations",
    "idempotency_ledger",
    "accounts",
    "login_methods",
    "actor_bindings",
    "memberships",
)
ACTOR_SUBJECT_POLICY_EXPRESSION = (
    "(((actor_issuer)::text = (NULLIF(current_setting('app.identity_issuer'::text, true), "
    "''::text) COLLATE \"C\")) AND ((actor_subject)::text = "
    "(NULLIF(current_setting('app.identity_subject'::text, true), ''::text) COLLATE \"C\")))"
)
WHATSAPP_RECOGNITION_POLICY_EXPRESSION = "(((state)::text = 'Completed'::text) AND mobile_verified AND (account_id IS NOT NULL))"
# WC-172 operator customer directory: a read-only policy for the function owner, which exposes only the paged
# directory projection and never a raw registrations row.
OPERATOR_DIRECTORY_POLICY_EXPRESSION = "true"
# WC-188 runtime identity by account: the function owner may read, and row-lock, the ACTIVE binding of the issuer and
# account the lock function set for one transaction (empty subject setting); the lock policy never admits a write.
RUNTIME_ACCOUNT_POLICY_EXPRESSION = (
    "(((status)::text = 'ACTIVE'::text) AND ((actor_issuer)::text = (NULLIF(current_setting('app.identity_issuer'::text, true), "
    "''::text) COLLATE \"C\")) AND (NULLIF(current_setting('app.identity_subject'::text, true), ''::text) IS NULL) AND "
    "((account_id)::text = NULLIF(current_setting('app.identity_account'::text, true), ''::text)))"
)


@dataclass(frozen=True)
class PolicyContract:
    roles: frozenset[str]
    expression: str


IDENTITY_POLICY_CONTRACT = {
    "accounts": PolicyContract(
        roles=frozenset(("business_app", "identity_resolver_owner")),
        expression=("(EXISTS ( SELECT 1 FROM identity.actor_bindings actor WHERE (actor.account_id = accounts.account_id)))"),
    ),
    "actor_bindings": PolicyContract(
        roles=frozenset(("business_app", "identity_resolver_owner")),
        expression=ACTOR_SUBJECT_POLICY_EXPRESSION,
    ),
    "idempotency_ledger": PolicyContract(
        roles=frozenset(("business_app",)),
        expression=ACTOR_SUBJECT_POLICY_EXPRESSION,
    ),
    "login_methods": PolicyContract(
        roles=frozenset(("business_app", "identity_resolver_owner")),
        expression=(
            "(EXISTS ( SELECT 1 FROM identity.actor_bindings actor WHERE "
            "((actor.account_id = login_methods.account_id) AND "
            "(actor.login_method_id = login_methods.login_method_id))))"
        ),
    ),
    "memberships": PolicyContract(
        roles=frozenset(("business_app", "identity_resolver_owner")),
        expression=("(EXISTS ( SELECT 1 FROM identity.actor_bindings actor WHERE (actor.account_id = memberships.account_id)))"),
    ),
    "registrations": PolicyContract(
        roles=frozenset(("business_app",)),
        expression=ACTOR_SUBJECT_POLICY_EXPRESSION,
    ),
}


@dataclass(frozen=True)
class CredentialSpec:
    secret_id: str
    vault_name: str
    role: str
    database: str
    value_format: str


SPECS = (
    CredentialSpec("db-keycloak-runtime", "db-keycloak-runtime", "keycloak_runtime", KEYCLOAK_DATABASE, "password"),
    CredentialSpec(
        "db-keycloak-migration",
        "db-keycloak-migration",
        "keycloak_migrator",
        KEYCLOAK_DATABASE,
        "password",
    ),
    CredentialSpec(
        "db-temporal-runtime-demo",
        "db-temporal-runtime-demo",
        "temporal_runtime",
        TEMPORAL_DATABASE,
        "password",
    ),
    CredentialSpec(
        "db-temporal-migration-demo",
        "db-temporal-migration-demo",
        "temporal_migrator",
        TEMPORAL_DATABASE,
        "password",
    ),
    CredentialSpec("db-ce-runtime", "db-ce-runtime", "ce_runtime", APPLICATION_DATABASE, "npgsql"),
    CredentialSpec("db-bp-runtime", "db-bp-runtime", "bp_runtime", APPLICATION_DATABASE, "npgsql"),
    CredentialSpec("db-pr-runtime", "db-pr-runtime", "pr_runtime", APPLICATION_DATABASE, "url"),
    CredentialSpec("db-air-runtime", "db-air-runtime", "air_runtime", APPLICATION_DATABASE, "url"),
    CredentialSpec("db-billing-runtime", "db-billing-runtime", "billing_runtime", APPLICATION_DATABASE, "url"),
    CredentialSpec(
        "web-session-database",
        "web-session-database-url",
        "web_session_app",
        APPLICATION_DATABASE,
        "url",
    ),
    CredentialSpec("db-ce-migration", "db-ce-migration", "ce_migrator", APPLICATION_DATABASE, "url"),
    CredentialSpec("db-bp-migration", "db-bp-migration", "bp_migrator", APPLICATION_DATABASE, "url"),
    CredentialSpec("db-pr-migration", "db-pr-migration", "pr_migrator", APPLICATION_DATABASE, "url"),
    CredentialSpec("db-air-migration", "db-air-migration", "air_migrator", APPLICATION_DATABASE, "url"),
    CredentialSpec(
        "db-billing-migration",
        "db-billing-migration",
        "billing_migrator",
        APPLICATION_DATABASE,
        "url",
    ),
    CredentialSpec("db-database-update", "db-database-update", UPDATE_PRINCIPAL, APPLICATION_DATABASE, "url"),
    CredentialSpec(
        "db-web-session-migration",
        "db-web-session-migration",
        "web_session_migrator",
        APPLICATION_DATABASE,
        "url",
    ),
    CredentialSpec("db-pgbouncer-auth", "db-pgbouncer-auth", "pgbouncer_auth", APPLICATION_DATABASE, "authfile"),
)


def environment_specs(environment: str) -> tuple[CredentialSpec, ...]:
    if environment not in {"demo", "uat"}:
        raise ValueError("environment must be demo or uat")
    return tuple(
        spec
        for spec in SPECS
        if environment == "demo" or spec.secret_id not in {"db-temporal-runtime-demo", "db-temporal-migration-demo"}
    )


def validate_catalog(catalog: dict[str, Any], environment: str) -> tuple[CredentialSpec, ...]:
    specs = environment_specs(environment)
    entries = {
        entry.get("id"): entry
        for entry in catalog.get("entries", [])
        if isinstance(entry, dict) and entry.get("provisioner") == PROVISIONER and environment in entry.get("environments", [])
    }
    expected = {spec.secret_id for spec in specs}
    if set(entries) != expected:
        missing = sorted(expected - set(entries))
        extra = sorted(set(entries) - expected)
        raise ValueError(f"database credential catalog mismatch; missing={missing}, extra={extra}")
    for spec in specs:
        entry = entries[spec.secret_id]
        expected_catalog_principal = "pgbouncer" if spec.secret_id == "db-pgbouncer-auth" else spec.role  # noqa: S105
        if entry.get("vaultSecretName") != spec.vault_name or entry.get("principal") != expected_catalog_principal:
            raise ValueError(f"database credential catalog mapping is invalid for {spec.secret_id}")
        if entry.get("source") != "platform-generated" or entry.get("allowedOperations") != ["get"]:
            raise ValueError(f"database credential catalog authority is invalid for {spec.secret_id}")
    return specs


def generate_password() -> str:
    return secrets.token_urlsafe(48)


def secret_value(spec: CredentialSpec, password: str, pgbouncer_host: str) -> str:
    if spec.value_format == "password":
        return password
    if spec.value_format == "authfile":
        return f'"{spec.role}" "{password}"\n'
    if spec.value_format == "npgsql":
        return (
            f"Host={pgbouncer_host};Port=5432;Database={spec.database};Username={spec.role};"
            f"Password={password};SSL Mode=Disable;Pooling=true"
        )
    return (
        f"postgresql://{quote(spec.role, safe='')}:{quote(password, safe='')}@"
        f"{pgbouncer_host}:5432/{spec.database}?sslmode=disable"
    )


def parse_authfile(value: str) -> dict[str, str]:
    entries: dict[str, str] = {}
    for line in value.splitlines():
        parts = line.split('" "')
        if len(parts) != 2 or not parts[0].startswith('"') or not parts[1].endswith('"'):
            raise ValueError("PgBouncer auth_file contains an invalid entry")
        role = parts[0][1:]
        if not role or role in entries:
            raise ValueError("PgBouncer auth_file contains an invalid or duplicate role")
        entries[role] = parts[1][:-1]
    return entries


def authfile_value(passwords: dict[str, str]) -> str:
    return "".join(f'"{role}" "{password}"\n' for role, password in sorted(passwords.items()))


def password_from_secret(spec: CredentialSpec, value: str) -> str:
    if spec.value_format == "password":
        if not value:
            raise ValueError(f"{spec.secret_id} is empty")
        return value
    if spec.value_format == "authfile":
        entries = parse_authfile(value)
        if spec.role not in entries:
            raise ValueError(f"{spec.secret_id} is not a PgBouncer auth_file entry")
        return entries[spec.role]
    if spec.value_format == "npgsql":
        fields = dict(part.split("=", 1) for part in value.split(";") if "=" in part)
        password = fields.get("Password")
        if not password:
            raise ValueError(f"{spec.secret_id} has no Password field")
        return password
    parsed = urlsplit(value)
    if parsed.scheme not in {"postgres", "postgresql"} or parsed.password is None:
        raise ValueError(f"{spec.secret_id} is not a PostgreSQL URL")
    return unquote(parsed.password)


def run(command: list[str], *, env: dict[str, str] | None = None, stdin: str | None = None) -> str:
    completed = subprocess.run(  # noqa: S603
        command,
        capture_output=True,
        text=True,
        input=stdin,
        env=env,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or "command returned no diagnostic output"
        raise RuntimeError(f"{Path(command[0]).name} failed with exit code {completed.returncode}: {detail}")
    return completed.stdout


def azure_login(client_id: str) -> None:
    run(["az", "login", "--identity", "--client-id", client_id, "--allow-no-subscriptions", "--output", "none"])


def await_vault_authorization(
    vault_name: str,
    *,
    attempts: int = 12,
    delay_seconds: float = 10,
) -> int:
    az_executable = shutil.which("az")
    if az_executable is None:
        raise RuntimeError("Azure CLI is unavailable for the Key Vault authorization probe")
    for attempt in range(1, attempts + 1):
        result = subprocess.run(  # noqa: S603
            [
                az_executable,
                "keyvault",
                "secret",
                "show",
                "--vault-name",
                vault_name,
                "--name",
                "db-keycloak-runtime",
                "--query",
                "id",
                "--output",
                "tsv",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 or "SecretNotFound" in result.stderr:
            return attempt
        if "Forbidden" not in result.stderr:
            raise RuntimeError("Key Vault authorization probe failed with a non-authorization error")
        if attempt < attempts:
            time.sleep(delay_seconds)
    raise RuntimeError(f"Key Vault data-plane authority did not become effective after {attempts} attempts")


def probe_pgbouncer_connectivity(environment: str, host: str, *, timeout_seconds: float = 5) -> dict[str, Any]:
    expected_host = f"ca-{environment}-pgbouncer"
    if host != expected_host:
        raise ValueError(f"PgBouncer host must be the same-environment service name {expected_host}")
    addresses = sorted({record[4][0] for record in socket.getaddrinfo(host, 5432, type=socket.SOCK_STREAM)})
    if not addresses:
        raise RuntimeError("PgBouncer DNS returned no TCP addresses")
    with socket.create_connection((host, 5432), timeout=timeout_seconds):
        pass
    return {
        "schema": "waooaw.wc124-pgbouncer-connectivity/v1",
        "environment": environment,
        "host": host,
        "port": 5432,
        "resolved_addresses": addresses,
        "tcp": "connected",
    }


def access_token() -> str:
    token_record = json.loads(
        run(
            [
                "az",
                "account",
                "get-access-token",
                "--resource",
                "https://ossrdbms-aad.database.windows.net",
                "-o",
                "json",
            ]
        )
    )
    return token_record["accessToken"]


def read_credentials(
    specs: tuple[CredentialSpec, ...],
    vault_name: str,
    *,
    require_existing: bool = False,
) -> tuple[dict[str, str], dict[str, dict[str, Any] | None]]:
    passwords: dict[str, str] = {}
    records: dict[str, dict[str, Any] | None] = {}
    for spec in specs:
        result = subprocess.run(  # noqa: S603
            ["az", "keyvault", "secret", "show", "--vault-name", vault_name, "--name", spec.vault_name, "-o", "json"],  # noqa: S607
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            record = json.loads(result.stdout)
            if record.get("attributes", {}).get("enabled") is not True:
                raise ValueError(f"{spec.secret_id} exists but is disabled")
            tags = record.get("tags") or {}
            if tags.get("wc124-role") != spec.role or tags.get("wc124-database") != spec.database:
                raise ValueError(f"{spec.secret_id} exists with incompatible WC-124 metadata")
            passwords[spec.role] = password_from_secret(spec, record.get("value", ""))
            records[spec.secret_id] = record
        elif "SecretNotFound" in result.stderr:
            if require_existing:
                raise ValueError(f"{spec.secret_id} is missing during canonical URL refresh")
            passwords[spec.role] = generate_password()
            records[spec.secret_id] = None
        else:
            raise RuntimeError(result.stderr.strip() or f"failed to read {spec.secret_id}")
    if len(passwords) != len(specs):
        raise ValueError("database roles must have distinct credentials")
    if len(set(passwords.values())) != len(passwords):
        raise ValueError("database credentials must be distinct")
    auth_spec = next(spec for spec in specs if spec.value_format == "authfile")
    auth_record = records[auth_spec.secret_id]
    if auth_record is not None:
        # A principal added after the auth_file was written has no entry yet; the file is rewritten
        # with it (write_secrets). Any other difference is an integrity failure.
        existing = parse_authfile(auth_record.get("value", ""))
        added = {spec.role for spec in specs if records[spec.secret_id] is None and spec.value_format != "authfile"}
        if existing != {role: password for role, password in passwords.items() if role not in added}:
            raise ValueError("db-pgbouncer-auth does not exactly match the database credential set")
    return passwords, records


def existing_grant_digest(records: dict[str, dict[str, Any] | None]) -> str:
    digests = {str((record.get("tags") or {}).get("wc124-grant-digest", "")) for record in records.values() if record is not None}
    if len(digests) != 1 or not next(iter(digests), ""):
        raise ValueError("existing WC-124 credentials must share one non-empty grant digest")
    return digests.pop()


def sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def sql_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def psql(
    server_fqdn: str,
    bootstrap_name: str,
    database: str,
    access_token: str,
    sql: str,
    *,
    tuples_only: bool = False,
) -> str:
    environment = dict(os.environ)
    environment["PGPASSWORD"] = access_token
    environment["PGSSLMODE"] = "verify-full"
    environment["PGSSLROOTCERT"] = "/etc/ssl/certs/ca-certificates.crt"
    return run(
        [
            "psql",
            "--no-psqlrc",
            "--set",
            "ON_ERROR_STOP=1",
            *(("--tuples-only", "--no-align", "--field-separator=\t") if tuples_only else ()),
            "--host",
            server_fqdn,
            "--port",
            "5432",
            "--username",
            bootstrap_name,
            "--dbname",
            database,
        ],
        env=environment,
        stdin=sql,
    )


def application_migration_files(init_directory: Path) -> tuple[Path, ...]:
    """Return every ``*.sql`` init file after the principal bootstrap in C-locale order.

    Shell init files are local-compose only (legacy LOGIN passwords, preview seeds) and are
    never applied to a managed environment.
    """
    if not (init_directory / PRINCIPAL_BOOTSTRAP_NAME).is_file():
        raise ValueError(f"WC-124 principal bootstrap file is missing: {PRINCIPAL_BOOTSTRAP_NAME}")
    files = tuple(
        sorted(
            (path for path in init_directory.glob("*.sql") if path.name != PRINCIPAL_BOOTSTRAP_NAME),
            key=lambda path: path.name.encode(),
        )
    )
    if not files:
        raise ValueError(f"WC-124 init chain has no application migration files in {init_directory}")
    return files


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reset_demo_databases(
    server_fqdn: str,
    bootstrap_name: str,
    database_access_token: str,
) -> dict[str, Any]:
    for index, database in enumerate(DEMO_DATABASES, start=1):
        print(
            f"[wc124-db-provisioner] phase=demo-reset database={database} progress={index}/{len(DEMO_DATABASES)}",
            file=sys.stderr,
            flush=True,
        )
        quoted_database = sql_identifier(database)
        psql(
            server_fqdn,
            bootstrap_name,
            "postgres",
            database_access_token,
            f"DROP DATABASE IF EXISTS {quoted_database} WITH (FORCE);",
        )
        psql(
            server_fqdn,
            bootstrap_name,
            "postgres",
            database_access_token,
            f"CREATE DATABASE {quoted_database} OWNER {sql_identifier(bootstrap_name)};",
        )
    return {"status": "completed", "databases": list(DEMO_DATABASES)}


# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-04
# Constitutional basis: C-023, C-059, C-063
# Demo stays at INR 500; a Founder-authorized higher ceiling is passed explicitly as hard_maximum_paise.
SPEND_AUTHORITY_MAXIMUM_PAISE = 50_000
UUID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def spend_authority_sql(
    environment: str,
    maximum_paise: int,
    evidence_id: str,
    hard_maximum_paise: int = SPEND_AUTHORITY_MAXIMUM_PAISE,
) -> str:
    """Upsert the environment-wide spend authority; first creation requires no legacy model exposure."""
    if environment != "demo":
        raise ValueError("environment spend authority is provisioned for demo only")
    if not isinstance(hard_maximum_paise, int) or hard_maximum_paise < SPEND_AUTHORITY_MAXIMUM_PAISE:
        raise ValueError(f"the hard maximum cannot be below {SPEND_AUTHORITY_MAXIMUM_PAISE} paise")
    if not isinstance(maximum_paise, int) or not 1 <= maximum_paise <= hard_maximum_paise:
        raise ValueError(f"environment spend authority must be 1 to {hard_maximum_paise} paise")
    if UUID_PATTERN.fullmatch(evidence_id) is None or evidence_id == "00000000-0000-0000-0000-000000000000":
        raise ValueError("environment spend authority evidence id must be a nonzero UUID")
    env = sql_literal(environment)
    return f"""
BEGIN;
SET LOCAL ROLE bp_owner;
DO $spend$
DECLARE existing business.environment_spend_authorities%ROWTYPE;
BEGIN
    SELECT * INTO existing FROM business.environment_spend_authorities WHERE environment = {env};
    IF NOT FOUND THEN
        IF EXISTS (SELECT 1 FROM business.conversation_model_reservations WHERE environment = {env}) THEN
            RAISE EXCEPTION 'legacy model exposure must be mapped before spend authority is created';
        END IF;
        INSERT INTO business.environment_spend_authorities
            (environment, authority_version, maximum_paise, active, migration_complete,
             authority_evidence_id, updated_at)
        VALUES ({env}, 1, {maximum_paise}, true, true, {sql_literal(evidence_id)}::UUID, clock_timestamp());
    ELSIF NOT existing.migration_complete THEN
        RAISE EXCEPTION 'spend authority exists without completed migration; owner reconciliation is required';
    ELSIF existing.maximum_paise <> {maximum_paise} OR NOT existing.active
        OR existing.authority_evidence_id <> {sql_literal(evidence_id)}::UUID THEN
        UPDATE business.environment_spend_authorities
        SET maximum_paise = {maximum_paise}, active = true,
            authority_evidence_id = {sql_literal(evidence_id)}::UUID,
            authority_version = existing.authority_version + 1, updated_at = clock_timestamp()
        WHERE environment = {env};
    END IF;
END
$spend$;
COMMIT;
"""  # noqa: S608 environment, integer and UUID are validated above and quoted


def apply_environment_spend_authority(
    server_fqdn: str,
    bootstrap_name: str,
    environment: str,
    maximum_paise: int,
    evidence_id: str,
    hard_maximum_paise: int = SPEND_AUTHORITY_MAXIMUM_PAISE,
) -> dict[str, Any]:
    statement = spend_authority_sql(environment, maximum_paise, evidence_id, hard_maximum_paise)
    token = access_token()
    psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, token, f"GRANT bp_owner TO {sql_identifier(bootstrap_name)};")
    try:
        psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, token, statement)
    finally:
        psql(
            server_fqdn,
            bootstrap_name,
            APPLICATION_DATABASE,
            token,
            f"REVOKE bp_owner FROM {sql_identifier(bootstrap_name)};",
        )
    return {"environment": environment, "maximum_paise": maximum_paise, "evidence_id": evidence_id}


def read_init_chain_ledger(
    server_fqdn: str,
    bootstrap_name: str,
    access_token: str,
) -> dict[str, str]:
    psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, access_token, INIT_CHAIN_LEDGER_SQL)
    rows = psql(
        server_fqdn,
        bootstrap_name,
        APPLICATION_DATABASE,
        access_token,
        f"SELECT file_name, sha256 FROM {INIT_CHAIN_LEDGER_TABLE} ORDER BY file_name;",  # noqa: S608 constant table
        tuples_only=True,
    )
    ledger: dict[str, str] = {}
    for line in rows.splitlines():
        if "\t" in line:
            file_name, digest = line.split("\t", 1)
            ledger[file_name.strip()] = digest.strip()
    return ledger


def apply_init_chain(
    server_fqdn: str,
    bootstrap_name: str,
    access_token: str,
    files: tuple[Path, ...],
    *,
    force: bool = False,
) -> dict[str, list[str]]:
    """Apply new init files and reject changed applied files unless repair is explicit."""
    ledger = read_init_chain_ledger(server_fqdn, bootstrap_name, access_token)
    outcome: dict[str, list[str]] = {"applied": [], "reapplied": [], "skipped": []}
    for path in files:
        digest = file_digest(path)
        recorded = ledger.get(path.name)
        if recorded == digest and not force:
            outcome["skipped"].append(path.name)
            continue
        reviewed = REVIEWED_DIGEST_SUPERSESSIONS.get(path.name, {}).get(recorded or "") == digest
        if recorded and not force and not reviewed:
            raise ValueError(
                f"init-chain integrity failure for already-applied migration {path.name}: "
                "recorded digest differs; use the explicit force-init-chain recovery path only "
                "after migration-specific repair review"
            )
        psql(
            server_fqdn,
            bootstrap_name,
            APPLICATION_DATABASE,
            access_token,
            path.read_text(encoding="utf-8"),
        )
        psql(
            server_fqdn,
            bootstrap_name,
            APPLICATION_DATABASE,
            access_token,
            f"INSERT INTO {INIT_CHAIN_LEDGER_TABLE} (file_name, sha256) VALUES "  # noqa: S608 constant table, quoted literals
            f"({sql_literal(path.name)}, {sql_literal(digest)}) "
            "ON CONFLICT (file_name) DO UPDATE SET sha256 = EXCLUDED.sha256, "
            "applied_at = now(), applied_by = current_user;",
        )
        outcome["reapplied" if recorded else "applied"].append(path.name)
    return outcome


def verify_identity_schema(
    server_fqdn: str,
    bootstrap_name: str,
    access_token: str,
) -> dict[str, Any]:
    relation_values = ", ".join(f"({sql_literal(name)})" for name in REQUIRED_IDENTITY_RELATIONS)
    catalog_sql = f"""
WITH required(relname) AS (VALUES {relation_values})
SELECT required.relname,
       classes.oid IS NOT NULL,
       COALESCE(classes.relrowsecurity, false),
       COALESCE(classes.relforcerowsecurity, false),
       (SELECT count(*) FROM pg_policies
        WHERE schemaname = 'identity' AND tablename = required.relname AND policyname = 'actor_scope'),
       (SELECT count(*) FROM pg_policies
        WHERE schemaname = 'identity' AND tablename = required.relname
          AND NOT COALESCE((
              required.relname = 'registrations'
              AND policyname = 'whatsapp_verified_registration_recognition'
              AND permissive = 'PERMISSIVE' AND cmd = 'SELECT'
              AND roles = ARRAY['identity_whatsapp_recognizer_owner']::name[]
              AND regexp_replace(qual, E'[\\t\\n\\r ]+', ' ', 'g')
                  = {sql_literal(WHATSAPP_RECOGNITION_POLICY_EXPRESSION)}
              AND with_check IS NULL
          ), false)
          AND NOT COALESCE((
              required.relname = 'registrations'
              AND policyname = 'operator_directory_read'
              AND permissive = 'PERMISSIVE' AND cmd = 'SELECT'
              AND roles = ARRAY['identity_operator_directory_owner']::name[]
              AND regexp_replace(qual, E'[\\t\\n\\r ]+', ' ', 'g')
                  = {sql_literal(OPERATOR_DIRECTORY_POLICY_EXPRESSION)}
              AND with_check IS NULL
          ), false)
          AND NOT COALESCE((
              required.relname = 'actor_bindings'
              AND policyname = 'runtime_account_read'
              AND permissive = 'PERMISSIVE' AND cmd = 'SELECT'
              AND roles = ARRAY['identity_resolver_owner']::name[]
              AND regexp_replace(qual, E'[\\t\\n\\r ]+', ' ', 'g')
                  = {sql_literal(RUNTIME_ACCOUNT_POLICY_EXPRESSION)}
              AND with_check IS NULL
          ), false)
          AND NOT COALESCE((
              required.relname = 'actor_bindings'
              AND policyname = 'runtime_account_row_lock'
              AND permissive = 'PERMISSIVE' AND cmd = 'UPDATE'
              AND roles = ARRAY['identity_resolver_owner']::name[]
              AND regexp_replace(qual, E'[\\t\\n\\r ]+', ' ', 'g')
                  = {sql_literal(RUNTIME_ACCOUNT_POLICY_EXPRESSION)}
              AND with_check = 'false'
          ), false)),
       COALESCE(policy.permissive, ''),
       COALESCE(policy.cmd, ''),
       COALESCE(array_to_string(policy.roles, ','), ''),
       COALESCE(regexp_replace(policy.qual, E'[\\t\\n\\r ]+', ' ', 'g'), ''),
       COALESCE(regexp_replace(policy.with_check, E'[\\t\\n\\r ]+', ' ', 'g'), '')
FROM required
LEFT JOIN pg_namespace AS namespaces ON namespaces.nspname = 'identity'
LEFT JOIN pg_class AS classes ON classes.relnamespace = namespaces.oid
    AND classes.relname = required.relname AND classes.relkind IN ('r', 'p')
LEFT JOIN pg_policies AS policy ON policy.schemaname = 'identity'
    AND policy.tablename = required.relname AND policy.policyname = 'actor_scope'
ORDER BY required.relname;
"""  # noqa: S608 - relation names are fixed constants escaped by sql_literal.
    output = psql(
        server_fqdn,
        bootstrap_name,
        APPLICATION_DATABASE,
        access_token,
        catalog_sql,
        tuples_only=True,
    )
    observed: dict[str, dict[str, Any]] = {}
    for line in output.splitlines():
        fields = line.split("\t")
        if len(fields) != 11:
            raise ValueError(f"invalid identity catalog evidence row: {line}")
        (
            name,
            exists,
            rls,
            forced_rls,
            actor_scope_count,
            total_policy_count,
            permissive,
            command,
            roles,
            qual,
            with_check,
        ) = fields
        contract = IDENTITY_POLICY_CONTRACT.get(name)
        expected_roles = contract.roles if contract else frozenset()
        expected_expression = contract.expression if contract else None
        policy_definition_valid = (
            actor_scope_count == "1"
            and total_policy_count == "1"
            and permissive == "PERMISSIVE"
            and command == "ALL"
            and set(filter(None, roles.split(","))) == expected_roles
            and qual == expected_expression
            and with_check == expected_expression
        )
        canonical_roles = ",".join(sorted(filter(None, roles.split(","))))
        observed[name] = {
            "exists": exists == "t",
            "rls": rls == "t",
            "forced_rls": forced_rls == "t",
            "actor_scope_policy": policy_definition_valid,
            "policy_definition_sha256": hashlib.sha256(
                "\0".join((permissive, command, canonical_roles, qual, with_check)).encode()
            ).hexdigest(),
        }
    failures = [
        name
        for name in REQUIRED_IDENTITY_RELATIONS
        if name not in observed
        or not all(observed[name][field] for field in ("exists", "rls", "forced_rls", "actor_scope_policy"))
    ]
    if failures:
        raise ValueError("identity schema verification failed for required relations: " + ", ".join(failures))
    return {
        "schema": "identity",
        "required_relations": list(REQUIRED_IDENTITY_RELATIONS),
        "relations": observed,
        "status": "passed",
    }


def expected_identity_policy_digest(name: str) -> str:
    contract = IDENTITY_POLICY_CONTRACT[name]
    roles = ",".join(sorted(contract.roles))
    expression = contract.expression
    return hashlib.sha256("\0".join(("PERMISSIVE", "ALL", roles, expression, expression)).encode()).hexdigest()


def provision_postgresql(
    specs: tuple[CredentialSpec, ...],
    passwords: dict[str, str],
    server_fqdn: str,
    bootstrap_name: str,
    init_directory: Path,
    *,
    force_init_chain: bool = False,
    reset_demo: bool = False,
) -> tuple[str, dict[str, list[str]], dict[str, Any], dict[str, Any] | None]:
    database_access_token = access_token()
    database_reset = reset_demo_databases(server_fqdn, bootstrap_name, database_access_token) if reset_demo else None
    role_sql = (init_directory / PRINCIPAL_BOOTSTRAP_NAME).read_text(encoding="utf-8")
    role_sql += "\n" + "\n".join(
        f"ALTER ROLE {sql_identifier(role)} PASSWORD {sql_literal(password)};" for role, password in sorted(passwords.items())
    )
    psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, database_access_token, role_sql)

    application_files = application_migration_files(init_directory)
    psql(
        server_fqdn,
        bootstrap_name,
        APPLICATION_DATABASE,
        database_access_token,
        f"GRANT bp_owner TO {sql_identifier(bootstrap_name)};",
    )
    try:
        init_chain = apply_init_chain(
            server_fqdn,
            bootstrap_name,
            database_access_token,
            application_files,
            force=force_init_chain,
        )
    finally:
        psql(
            server_fqdn,
            bootstrap_name,
            APPLICATION_DATABASE,
            database_access_token,
            f"REVOKE bp_owner FROM {sql_identifier(bootstrap_name)};",
        )

    database_roles = {
        APPLICATION_DATABASE: sorted({spec.role for spec in specs if spec.database == APPLICATION_DATABASE}),
        KEYCLOAK_DATABASE: ["keycloak_migrator", "keycloak_runtime"],
    }
    if any(spec.database == TEMPORAL_DATABASE for spec in specs):
        database_roles[TEMPORAL_DATABASE] = ["temporal_migrator", "temporal_runtime"]
        database_roles[TEMPORAL_VISIBILITY_DATABASE] = ["temporal_migrator", "temporal_runtime"]
    for database, roles in database_roles.items():
        grants = (
            f"REVOKE CONNECT ON DATABASE {sql_identifier(database)} FROM PUBLIC;\n"
            f"GRANT CONNECT ON DATABASE {sql_identifier(database)} TO "
            + ", ".join(sql_identifier(role) for role in roles)
            + ";\n"
        )
        psql(server_fqdn, bootstrap_name, database, database_access_token, grants)
    application_owner_sql = "\n".join(
        (
            f"GRANT {sql_identifier(owner)} TO {sql_identifier(migrator)};\n"
            f"ALTER ROLE {sql_identifier(migrator)} IN DATABASE {sql_identifier(APPLICATION_DATABASE)} "
            f"SET role TO {sql_identifier(owner)};"
        )
        for migrator, owner in APPLICATION_MIGRATION_ROLES.items()
    )
    psql(
        server_fqdn,
        bootstrap_name,
        APPLICATION_DATABASE,
        database_access_token,
        application_owner_sql,
    )
    vendor_databases = {
        KEYCLOAK_DATABASE: ("keycloak_owner", "keycloak_migrator", "keycloak_runtime"),
    }
    if TEMPORAL_DATABASE in database_roles:
        vendor_databases[TEMPORAL_DATABASE] = (
            "temporal_owner",
            "temporal_migrator",
            "temporal_runtime",
        )
        vendor_databases[TEMPORAL_VISIBILITY_DATABASE] = (
            "temporal_owner",
            "temporal_migrator",
            "temporal_runtime",
        )
    for database, (owner, migrator, runtime) in vendor_databases.items():
        extension_sql = "CREATE EXTENSION IF NOT EXISTS btree_gin;" if database == TEMPORAL_VISIBILITY_DATABASE else ""
        vendor_sql = f"""
{extension_sql}
REVOKE ALL ON SCHEMA public FROM PUBLIC;
ALTER SCHEMA public OWNER TO {sql_identifier(owner)};
GRANT {sql_identifier(owner)} TO {sql_identifier(migrator)};
ALTER ROLE {sql_identifier(migrator)} IN DATABASE {sql_identifier(database)}
    SET role TO {sql_identifier(owner)};
GRANT USAGE ON SCHEMA public TO {sql_identifier(runtime)};
ALTER DEFAULT PRIVILEGES FOR ROLE {sql_identifier(owner)} IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {sql_identifier(runtime)};
ALTER DEFAULT PRIVILEGES FOR ROLE {sql_identifier(owner)} IN SCHEMA public
    GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO {sql_identifier(runtime)};
ALTER DEFAULT PRIVILEGES FOR ROLE {sql_identifier(owner)} IN SCHEMA public
    GRANT EXECUTE ON FUNCTIONS TO {sql_identifier(runtime)};
"""
        psql(server_fqdn, bootstrap_name, database, database_access_token, vendor_sql)
    identity_schema = verify_identity_schema(
        server_fqdn,
        bootstrap_name,
        database_access_token,
    )
    del database_access_token
    grant_digest = hashlib.sha256(
        b"\0".join(path.read_bytes() for path in [init_directory / PRINCIPAL_BOOTSTRAP_NAME, *application_files])
    ).hexdigest()
    return grant_digest, init_chain, identity_schema, database_reset


def bootstrap_owned_objects_sql(bootstrap_name: str) -> str:
    """Count of application objects the bootstrap principal owns, excluding its ledger schema and system schemas."""
    owner = f"(SELECT oid FROM pg_roles WHERE rolname = {sql_literal(bootstrap_name)})"  # noqa: S608 quoted literal
    # The ledger schema stays with the bootstrap; TOAST relations and catalogs follow their tables.
    excluded = (
        f"(SELECT oid FROM pg_namespace WHERE nspname = {sql_literal(PROVISIONING_SCHEMA)}"  # noqa: S608 constant
        " OR nspname LIKE 'pg\\_%' OR nspname = 'information_schema')"
    )
    return (
        f"SELECT (SELECT count(*) FROM pg_class WHERE relowner = {owner} AND relnamespace NOT IN {excluded})"  # noqa: S608
        f" + (SELECT count(*) FROM pg_proc WHERE proowner = {owner} AND pronamespace NOT IN {excluded})"
        f" + (SELECT count(*) FROM pg_namespace WHERE nspowner = {owner} AND oid NOT IN {excluded})"
        f" + (SELECT count(*) FROM pg_type WHERE typowner = {owner} AND typrelid = 0 AND typelem = 0"
        f" AND typnamespace NOT IN {excluded});"
    )


def update_principal_state_sql() -> str:
    updater = sql_literal(UPDATE_PRINCIPAL)
    return (
        "SELECT json_build_object("  # noqa: S608 constants and quoted literals
        "'memberships', (SELECT COALESCE(json_agg(r.rolname ORDER BY r.rolname), '[]'::json) "
        "FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.roleid "
        f"WHERE m.member = (SELECT oid FROM pg_roles WHERE rolname = {updater})), "
        "'superuser', rolsuper, 'createrole', rolcreaterole, 'createdb', rolcreatedb, "
        "'bypassrls', rolbypassrls, 'inherit', rolinherit, 'login', rolcanlogin, "
        "'wbe_owner_exists', EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wbe_owner')) "
        f"FROM pg_roles WHERE rolname = {updater};"
    )


def provision_update_principal(
    server_fqdn: str,
    bootstrap_name: str,
    token: str,
) -> dict[str, Any]:
    """Create the WC-177 update principal's authority and move bootstrap-owned objects to ``bp_owner``.

    Runs while the bootstrap authority is open. Bootstrap-owned objects (created by init files with
    no ``SET ROLE``) would otherwise block every later update, because the update principal can
    only alter objects an owner role owns.
    """
    bootstrap = sql_identifier(bootstrap_name)
    updater = sql_identifier(UPDATE_PRINCIPAL)
    ledger_schema = sql_identifier(PROVISIONING_SCHEMA)

    def count() -> int:
        output = psql(
            server_fqdn,
            bootstrap_name,
            APPLICATION_DATABASE,
            token,
            bootstrap_owned_objects_sql(bootstrap_name),
            tuples_only=True,
        )
        return int(output.strip())

    psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, token, f"GRANT bp_owner TO {bootstrap};")
    try:
        before = count()
        psql(
            server_fqdn,
            bootstrap_name,
            APPLICATION_DATABASE,
            token,
            f"""
REASSIGN OWNED BY {bootstrap} TO bp_owner;
DO $restore$
DECLARE
    item record;
BEGIN
    EXECUTE format('ALTER SCHEMA %I OWNER TO %I', {sql_literal(PROVISIONING_SCHEMA)}, current_user);
    FOR item IN
        SELECT c.oid::regclass AS relation FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = {sql_literal(PROVISIONING_SCHEMA)} AND c.relkind IN ('r', 'S', 'v')
    LOOP
        EXECUTE format('ALTER TABLE %s OWNER TO %I', item.relation, current_user);
    END LOOP;
END
$restore$;
""",  # noqa: S608 constants and quoted identifiers
        )
        after = count()
    finally:
        psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, token, f"REVOKE bp_owner FROM {bootstrap};")
    psql(
        server_fqdn,
        bootstrap_name,
        APPLICATION_DATABASE,
        token,
        f"""
-- The role is created NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE by the principal bootstrap; a non-superuser
-- bootstrap may not even name SUPERUSER or BYPASSRLS here, and the verification below proves the attributes.
ALTER ROLE {updater} NOINHERIT;
ALTER ROLE {updater} IN DATABASE {sql_identifier(APPLICATION_DATABASE)} RESET role;
GRANT bp_owner TO {updater};
DO $owners$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wbe_owner') THEN
        GRANT wbe_owner TO {updater};
    END IF;
END
$owners$;
GRANT USAGE ON SCHEMA {ledger_schema} TO {updater};
GRANT SELECT, INSERT, UPDATE ON {INIT_CHAIN_LEDGER_TABLE} TO {updater};
""",  # noqa: S608 constants and quoted identifiers
    )
    state = json.loads(
        psql(server_fqdn, bootstrap_name, APPLICATION_DATABASE, token, update_principal_state_sql(), tuples_only=True)
    )
    expected = sorted(UPDATE_OWNER_ROLES) if state["wbe_owner_exists"] else ["bp_owner"]
    if state["memberships"] != expected or any(
        state[flag] for flag in ("superuser", "createrole", "createdb", "bypassrls", "inherit")
    ):
        raise ValueError(f"{UPDATE_PRINCIPAL} holds authority beyond the update class: {json.dumps(state, sort_keys=True)}")
    return {
        "principal": UPDATE_PRINCIPAL,
        "memberships": state["memberships"],
        "bootstrap_owned_objects_before": before,
        "bootstrap_owned_objects_after": after,
    }


def write_secrets(
    specs: tuple[CredentialSpec, ...],
    passwords: dict[str, str],
    records: dict[str, dict[str, Any] | None],
    vault_name: str,
    pgbouncer_host: str,
    grant_digest: str,
) -> list[dict[str, str]]:
    evidence: list[dict[str, str]] = []
    for spec in specs:
        record = records[spec.secret_id]
        status = "preserved"
        value: str | None = None
        if record is None:
            if spec.value_format == "authfile":
                value = authfile_value(passwords)
            else:
                value = secret_value(spec, passwords[spec.role], pgbouncer_host)
            status = "created"
        elif spec.value_format in {"url", "npgsql"}:
            value = secret_value(spec, passwords[spec.role], pgbouncer_host)
            if record.get("value") != value:
                status = "updated"
        elif spec.value_format == "authfile":
            value = authfile_value(passwords)
            if record.get("value") != value:
                status = "updated"
        if status in {"created", "updated"}:
            assert value is not None
            record = json.loads(
                run(
                    [
                        "az",
                        "keyvault",
                        "secret",
                        "set",
                        "--vault-name",
                        vault_name,
                        "--name",
                        spec.vault_name,
                        "--value",
                        value,
                        "--tags",
                        f"wc124-role={spec.role}",
                        f"wc124-database={spec.database}",
                        f"wc124-grant-digest={grant_digest}",
                        "wc124-provisioner=wc124-db-provisioner",
                        "-o",
                        "json",
                    ]
                )
            )
        if value is not None:
            del value
        evidence.append(
            {
                "logical_secret_id": spec.secret_id,
                "role": spec.role,
                "database": spec.database,
                "vault_name": vault_name,
                "version_id": record["id"].rsplit("/", 1)[-1],
                "status": status,
            }
        )
    return evidence


def execute(arguments: argparse.Namespace) -> dict[str, Any]:
    catalog = json.loads(arguments.catalog.read_text(encoding="utf-8"))
    specs = validate_catalog(catalog, arguments.environment)
    refresh_only = getattr(arguments, "refresh_existing_urls", False)
    azure_login(arguments.provisioner_client_id)
    authorization_attempts = await_vault_authorization(arguments.vault_name)
    passwords, records = read_credentials(specs, arguments.vault_name, require_existing=refresh_only)
    if refresh_only:
        grant_digest = existing_grant_digest(records)
        evidence = write_secrets(
            specs,
            passwords,
            records,
            arguments.vault_name,
            arguments.pgbouncer_host,
            grant_digest,
        )
        passwords.clear()
        return {
            "schema": "waooaw.wc124-db-provisioning/v1",
            "environment": arguments.environment,
            "grant_digest": grant_digest,
            "password_authentication_ready": True,
            "mode": "canonical-url-refresh",
            "vault_authorization_attempts": authorization_attempts,
            "credentials": evidence,
        }
    azure_login(arguments.bootstrap_client_id)
    reset_demo = getattr(arguments, "reset_demo_databases", False)
    if reset_demo and arguments.environment != "demo":
        raise ValueError("--reset-demo-databases is restricted to the demo environment")
    grant_digest, init_chain, identity_schema, database_reset = provision_postgresql(
        specs,
        passwords,
        arguments.server_fqdn,
        arguments.bootstrap_name,
        arguments.init_directory,
        force_init_chain=getattr(arguments, "force_init_chain", False),
        reset_demo=reset_demo,
    )
    update_principal = provision_update_principal(arguments.server_fqdn, arguments.bootstrap_name, access_token())
    spend_paise = getattr(arguments, "demo_spend_authority_paise", None)
    spend_authority = None
    if spend_paise is not None:
        spend_authority = apply_environment_spend_authority(
            arguments.server_fqdn,
            arguments.bootstrap_name,
            arguments.environment,
            spend_paise,
            getattr(arguments, "demo_spend_authority_evidence_id", "") or "",
            getattr(arguments, "demo_spend_authority_hard_maximum_paise", None) or SPEND_AUTHORITY_MAXIMUM_PAISE,
        )
    azure_login(arguments.provisioner_client_id)
    evidence = write_secrets(
        specs,
        passwords,
        records,
        arguments.vault_name,
        arguments.pgbouncer_host,
        grant_digest,
    )
    passwords.clear()
    return {
        "schema": "waooaw.wc124-db-provisioning/v1",
        "environment": arguments.environment,
        "grant_digest": grant_digest,
        "password_authentication_ready": True,
        "vault_authorization_attempts": authorization_attempts,
        "database_reset": database_reset,
        "spend_authority": spend_authority,
        "init_chain": {
            "ledger": INIT_CHAIN_LEDGER_TABLE,
            "applied": len(init_chain["applied"]),
            "reapplied": len(init_chain["reapplied"]),
            "skipped": len(init_chain["skipped"]),
            "changed_files": init_chain["applied"] + init_chain["reapplied"],
        },
        "identity_schema": identity_schema,
        "update_principal": update_principal,
        "credentials": evidence,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--vault-name")
    parser.add_argument("--server-fqdn")
    parser.add_argument("--pgbouncer-host")
    parser.add_argument("--bootstrap-client-id")
    parser.add_argument("--bootstrap-name")
    parser.add_argument("--provisioner-client-id")
    parser.add_argument("--init-directory", type=Path, default=Path("/opt/waooaw/postgres/init"))
    parser.add_argument("--refresh-existing-urls", action="store_true")
    parser.add_argument(
        "--reset-demo-databases",
        action="store_true",
        help="drop and recreate all four demo databases before applying the clean init chain",
    )
    parser.add_argument(
        "--force-init-chain",
        action="store_true",
        help="re-apply every init file regardless of the ledger digest (files are idempotent)",
    )
    parser.add_argument(
        "--demo-spend-authority-paise",
        type=int,
        help="demo only: set the environment-wide spend authority after the init chain",
    )
    parser.add_argument("--demo-spend-authority-evidence-id")
    parser.add_argument(
        "--demo-spend-authority-hard-maximum-paise",
        type=int,
        help="demo only: Founder-authorized environment hard maximum above the default 50000 paise",
    )
    parser.add_argument("--network-probe", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    arguments = parser.parse_args()
    try:
        if arguments.network_probe:
            if not arguments.pgbouncer_host:
                raise ValueError("missing execution arguments: pgbouncer_host")
            result = probe_pgbouncer_connectivity(arguments.environment, arguments.pgbouncer_host)
            json.dump(result, sys.stdout, indent=2, sort_keys=True)
            sys.stdout.write("\n")
            return 0
        if arguments.catalog is None:
            raise ValueError("missing execution arguments: catalog")
        catalog = json.loads(arguments.catalog.read_text(encoding="utf-8"))
        specs = validate_catalog(catalog, arguments.environment)
        if arguments.validate_only:
            result = {
                "schema": "waooaw.wc124-db-provisioning-plan/v1",
                "environment": arguments.environment,
                "credential_count": len(specs),
                "databases": sorted(
                    {spec.database for spec in specs}
                    | ({TEMPORAL_VISIBILITY_DATABASE} if arguments.environment == "demo" else set())
                ),
                "roles": sorted(spec.role for spec in specs),
            }
        else:
            required = ["vault_name", "pgbouncer_host", "provisioner_client_id"]
            if not arguments.refresh_existing_urls:
                required.extend(("server_fqdn", "bootstrap_client_id", "bootstrap_name"))
            missing = [name for name in required if not getattr(arguments, name)]
            if missing:
                raise ValueError("missing execution arguments: " + ", ".join(missing))
            result = execute(arguments)
    except (OSError, json.JSONDecodeError, KeyError, RuntimeError, subprocess.CalledProcessError, ValueError) as error:
        fail_cli(parser, str(error), cause=error)
    else:
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
