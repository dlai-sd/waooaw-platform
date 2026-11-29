# Implements: adr/ADR-058-optional-modalities-never-gate-the-core-conversation.md §Decision 4, 5 and 6
# Constitutional basis: C-049, C-059, C-063
"""WC180-R001: every setting the Business Platform requires is mapped in every environment definition.

Demo incident: the Business Platform threw "Voice:ContentEncryptionKey is required." on every conversation read because the
setting existed only in docker-compose.yml. This static check compares what the code requires with docker-compose.yml and the
Terraform workload module (shared by demo, uat and production), so a value present in one place only cannot reach release.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src" / "business-platform"
COMPOSE = ROOT / "docker-compose.yml"
WORKLOAD = ROOT / "infrastructure" / "terraform" / "phase2" / "modules" / "workload"
TERRAFORM = ROOT / "infrastructure" / "terraform"
CATALOG = ROOT / "infrastructure" / "environment-readiness" / "secret-catalog.json"
WORKFLOW = ROOT / ".github" / "workflows" / "environment-deployment.yaml"

# A configuration key named at the start of a message that says its absence (or shortness) is an error.
REQUIRED_MESSAGE = re.compile(
    r'"([A-Z][A-Za-z0-9]*(?::[A-Za-z0-9]+)+) (?:is required|is not configured|is absent|must contain at least|must be at least)'
)

# The error message names the key differently from the bound configuration path.
MESSAGE_ALIASES = {"Identity:HmacKey": "Identity:Hmac:Key"}

# Keys that are only required when a feature flag is enabled; every environment pins the flag off or leaves it at its default.
CONDITIONALLY_REQUIRED = {
    "VisitorConversation:SimulatorSecret": "validated only when VisitorConversation:SimulatorEnabled is true (Terraform pins it false)",
    "VisitorConversation:SessionTokenKey": "validated only when VisitorConversation:PublicEntryEnabled is true (Terraform pins it false)",
}

# KNOWN GAPS found by this scan on 2026-11-29: required by the Business Platform but not mapped for that environment definition.
# This list must only shrink. A new gap fails the test; fixing a gap fails it until the entry is removed here.
# PhoneIdentity:SigningKey and PhoneIdentity:Audience were the last two gaps and are now mapped; the list is empty.
KNOWN_GAPS: dict[str, set[str]] = {}


def _required_keys() -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(SOURCE.rglob("*.cs")):
        if {"bin", "obj"} & set(path.relative_to(SOURCE).parts):
            continue
        for match in REQUIRED_MESSAGE.finditer(path.read_text(encoding="utf-8")):
            key = MESSAGE_ALIASES.get(match.group(1), match.group(1))
            found.setdefault(key, str(path.relative_to(ROOT)))
    return {key: where for key, where in found.items() if key not in CONDITIONALLY_REQUIRED}


def _env_name(key: str) -> str:
    return key.replace(":", "__")


def _compose_settings() -> set[str]:
    environment = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]["business-platform"]["environment"]
    names = environment.keys() if isinstance(environment, dict) else (item.split("=", 1)[0] for item in environment)
    return {name.lower() for name in names}


def _terraform_text() -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted(WORKLOAD.glob("*.tf")))


def _terraform_declares(text: str, env_name: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(env_name)}(?![A-Za-z0-9_])", text, re.IGNORECASE) is not None


def test_scan_finds_the_incident_key_and_the_other_required_settings() -> None:
    required = _required_keys()

    assert required["Voice:ContentEncryptionKey"] == "src/business-platform/Services/VoiceContributionService.cs"
    assert {"Keycloak:Authority", "ConstitutionalEngine:GrpcUrl", "Conversation:CursorHmacKey"} <= set(required)


def test_every_required_setting_is_mapped_in_compose_and_terraform_except_the_known_gaps() -> None:
    compose = _compose_settings()
    terraform = _terraform_text()
    actual: dict[str, set[str]] = {}
    for key in _required_keys():
        env_name = _env_name(key)
        missing = set()
        if env_name.lower() not in compose:
            missing.add("compose")
        if not _terraform_declares(terraform, env_name):
            missing.add("terraform")
        if missing:
            actual[key] = missing

    assert actual == KNOWN_GAPS, (
        "Required Business Platform settings must be mapped in docker-compose.yml and the Terraform workload module. "
        "New gaps must be fixed; fixed gaps must be removed from KNOWN_GAPS."
    )


# WC-181 R004 / R001: a service address read from configuration chooses between the real service and a silent
# "unconfigured" fallback. The Demo Business Platform had no AgentAdapters:EmploymentBaseUrl, so the manifest source and the
# employment command gateway answered nothing and every Trial lacked a workspace for a whole release. This list must only
# shrink; a new unmapped address fails the test, and mapping one fails it until the entry is removed here.
KNOWN_UNMAPPED_SERVICE_ADDRESSES: dict[str, str] = {
    "AgentAdapters:EmploymentBaseUrl": "WC-181 R001: the employment channel to the domain adapter is not deployed yet",
    "ProfessionalRuntime:VoiceBaseUrl": "voice is an optional modality (ADR-058); its absence disables only voice",
}


def _service_address_keys() -> set[str]:
    program = (SOURCE / "Program.cs").read_text(encoding="utf-8")
    keys = set()
    for variable, key in re.findall(r'var (\w+) = builder\.Configuration\["([^"]+)"\]', program):
        if f"Uri.TryCreate({variable}," in program:
            keys.add(key)
    keys.update(re.findall(r'Uri\.TryCreate\(\s*builder\.Configuration\["([^"]+)"\]', program))
    return keys


def test_every_service_address_that_selects_a_real_service_is_mapped_in_terraform_except_the_known_ones() -> None:
    terraform = _terraform_text()
    addresses = _service_address_keys()
    unmapped = {key for key in addresses if not _terraform_declares(terraform, _env_name(key))}

    assert {"BillingEngine:RelationshipWorkspaceBaseUrl", "AgentAdapters:EmploymentBaseUrl"} <= addresses
    assert unmapped == set(KNOWN_UNMAPPED_SERVICE_ADDRESSES), (
        "A service address the Business Platform reads must be mapped in the Terraform workload module, otherwise the "
        "service silently falls back to its unconfigured version. Map new ones; remove mapped ones from the known list."
    )


def test_voice_content_key_is_a_generated_secret_never_a_literal_or_an_output() -> None:
    catalog = {entry["id"]: entry for entry in json.loads(CATALOG.read_text(encoding="utf-8"))["entries"]}
    entry = catalog["voice-content-key"]
    assert entry["source"] == "platform-generated"
    assert entry["provisioner"] == "environment-deployment"
    assert set(entry["environments"]) == {"demo", "uat", "prod"}
    assert entry["consumers"] == ["business-platform:Voice__ContentEncryptionKey"]
    assert not {"value", "secret", "default"} & set(entry)

    seeder = WORKFLOW.read_text(encoding="utf-8").split("seeder_script=", 1)[1].split("\n", 1)[0]
    assert 'test "$name" = "voice-content-key"' in seeder
    assert 'head -c 32 /dev/urandom | base64 | tr -d "\\n"' in seeder
    assert seeder.index("az keyvault secret show") < seeder.index("head -c 32 /dev/urandom")

    module = (WORKLOAD / "main.tf").read_text(encoding="utf-8")
    bodies = re.findall(r"local\.voice_content_secret_uris : \{\}\s*content \{([^{}]*)\}", module)
    env_bodies = [body for body in bodies if "Voice__ContentEncryptionKey" in body]
    assert len(env_bodies) == 1
    assert "secret_name" in env_bodies[0]
    assert re.search(r"\bvalue\s*=", env_bodies[0]) is None
    assert any("key_vault_secret_id" in body for body in bodies)
    assert "azurerm_role_assignment.voice_content_secret," in module
    assert re.search(r'Voice__ContentEncryptionKey\s*=\s*"', module) is None

    for path in TERRAFORM.rglob("*.tf"):
        for block in re.findall(r'^output\s+"[^"]+"\s*\{.*?^\}', path.read_text(encoding="utf-8"), re.S | re.M):
            assert "voice" not in block.lower(), f"{path.relative_to(ROOT)} must not output the voice content key"


def test_phone_identity_settings_are_mapped_and_issuer_and_verifier_agree() -> None:
    required = _required_keys()
    assert {"PhoneIdentity:SigningKey", "PhoneIdentity:Audience"} <= set(required)
    assert not {"PhoneIdentity:SigningKey", "PhoneIdentity:Audience"} & set(KNOWN_GAPS)

    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    verifier = services["business-platform"]["environment"]
    issuer = services["phone-identity-service"]["environment"]
    assert verifier["PhoneIdentity__Audience"] == issuer["PhoneIdentity__InternalAudience"] == "waooaw-phone-identity-local"
    assert verifier["PhoneIdentity__SigningKey"] == issuer["PhoneIdentity__InternalSigningKey"]

    catalog = {entry["id"]: entry for entry in json.loads(CATALOG.read_text(encoding="utf-8"))["entries"]}
    entry = catalog["phone-identity-signing-key"]
    assert entry["source"] == "platform-generated"
    assert entry["provisioner"] == "environment-deployment"
    assert set(entry["environments"]) == {"demo", "uat", "prod"}
    assert entry["consumers"] == ["business-platform:PhoneIdentity__SigningKey"]
    assert not {"value", "secret", "default"} & set(entry)

    # The default seeding branch writes 48 random bytes as base64 (64 characters), above the 32-character minimum.
    seeder = WORKFLOW.read_text(encoding="utf-8").split("seeder_script=", 1)[1].split("\n", 1)[0]
    assert 'credential=$(head -c 48 /dev/urandom | base64 | tr -d "\\n")' in seeder
    assert 'test "$name" = "phone-identity-signing-key"' not in seeder

    module = (WORKLOAD / "main.tf").read_text(encoding="utf-8")
    bodies = re.findall(r"local\.phone_identity_secret_uris : \{\}\s*content \{([^{}]*)\}", module)
    env_bodies = [body for body in bodies if "PhoneIdentity__SigningKey" in body]
    assert len(env_bodies) == 1
    assert "secret_name" in env_bodies[0]
    assert re.search(r"\bvalue\s*=", env_bodies[0]) is None
    assert any("key_vault_secret_id" in body for body in bodies)
    assert "azurerm_role_assignment.phone_identity_secret," in module
    assert re.search(r'PhoneIdentity__SigningKey\s*=\s*"', module) is None
    assert 'PhoneIdentity__Audience = "waooaw-phone-identity-${var.environment}"' in module

    # Each environment's issuer audience (the identity-config the phone identity service is configured from) equals what Terraform pins.
    for environment in ("demo", "uat", "prod"):
        manifest = json.loads(
            (ROOT / "infrastructure" / "identity-config" / "environments" / f"{environment}.json").read_text(encoding="utf-8")
        )
        assert manifest["phoneIdentity"]["internalAudience"] == f"waooaw-phone-identity-{environment}"

    for path in TERRAFORM.rglob("*.tf"):
        for block in re.findall(r'^output\s+"[^"]+"\s*\{.*?^\}', path.read_text(encoding="utf-8"), re.S | re.M):
            assert "phone_identity" not in block.lower(), (
                f"{path.relative_to(ROOT)} must not output the phone identity signing key"
            )
