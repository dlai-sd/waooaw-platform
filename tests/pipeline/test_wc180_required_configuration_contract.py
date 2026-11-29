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
KNOWN_GAPS = {
    "PhoneIdentity:SigningKey": {"terraform"},
    "PhoneIdentity:Audience": {"compose", "terraform"},
}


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
