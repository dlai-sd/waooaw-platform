"""WC186-R009 / ADR-060: a deployment never removes a Keycloak user, and the Founder user comes from the access list.

The behaviour is proved against a real Keycloak and PostgreSQL by scripts/keycloak_google_signin_proof.sh; these checks keep
the deployed job and realm from drifting back to the import that deleted users.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKLOAD = ROOT / "infrastructure/terraform/phase2/modules/workload/main.tf"
LOCAL_REALM = ROOT / "infrastructure/keycloak/waooaw-realm.json"


def migration_script() -> str:
    text = WORKLOAD.read_text(encoding="utf-8")
    job = text.split('resource "azurerm_container_app_job" "keycloak_migration"', 1)[1]
    return job.split("args = [<<-EOT", 1)[1].split("\n      EOT", 1)[0]


def test_the_migration_job_keeps_users_around_the_import() -> None:
    script = migration_script()

    # The import that replaced the realm together with every user in it must not come back.
    assert not re.search(r"kc\.sh import --file\b", script)
    assert "--override true" in script
    steps = [
        '"$kc" export --realm waooaw --dir "$existing" --users different_files',
        '"$kc" import --dir "$work" --override true --db dev-mem',
        '\n        "$kc" import --dir "$work" --override true\n',
        '"$kc" export --realm waooaw --dir "$verify"',
    ]
    positions = [script.index(step) for step in steps]
    assert positions == sorted(positions), "read users out, check offline, import, read users back"
    assert "nothing was changed" in script
    assert "is missing after the import" in script
    # WC-190 R002: the platform binds a customer to the Keycloak user id, so a kept user must keep it.
    assert "no longer has its id after the import" in script
    # Only users read out of the existing realm are compared (a seed user is new), and the expansions are escaped for Terraform.
    assert 'if [ "$index" -lt "$kept" ]' in script and "index=$${file##*waooaw-users-}" in script
    # A seed user is added only when no user with that username or email exists.
    assert "add_seed_user" in script and "already exists; the existing user and its credentials are kept" in script


def test_the_founder_user_is_provisioned_from_the_access_list_without_credentials() -> None:
    text = WORKLOAD.read_text(encoding="utf-8")
    founder_users = text.split("keycloak_founder_users = [", 1)[1].split("  keycloak_realm = merge(", 1)[0]

    assert "var.platform_access.founders" in founder_users
    assert "uuidv5(" in founder_users
    assert "credentials" not in founder_users and "requiredActions" not in founder_users
    assert "emailVerified = true" in founder_users
    assert "local.keycloak_founder_users" in text.split("  keycloak_realm = merge(", 1)[1]
    # The realm file carries no users; the seed files do, one per user.
    assert "merge(local.keycloak_realm, { users = [] })" in text
    assert "keycloak_seed_users" in text


def test_both_realms_record_the_sign_in_provider_the_founder_rule_reads() -> None:
    mapper = re.compile(r"oidc-usersessionmodel-note-mapper[\s\S]{0,400}?identity_provider[\s\S]{0,200}?idp")
    assert mapper.search(WORKLOAD.read_text(encoding="utf-8"))
    web = next(client for client in json.loads(LOCAL_REALM.read_text(encoding="utf-8"))["clients"] if client["clientId"] == "waooaw-web")
    mappers = {item["name"]: item for item in web["protocolMappers"]}
    config = mappers["google_identity_provider_session"]["config"]
    assert config["user.session.note"] == "identity_provider" and config["claim.name"] == "idp"
    assert config["access.token.claim"] == "true" and config["id.token.claim"] == "true"
