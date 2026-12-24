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

import pytest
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
    "ProfessionalRuntime:VoiceBaseUrl": "voice is an optional modality (ADR-058); its absence disables only voice",
}


def _service_address_keys() -> set[str]:
    program = (SOURCE / "Program.cs").read_text(encoding="utf-8")
    constants = dict(
        re.findall(
            r'const string (\w+) = "([^"]+)"',
            (SOURCE / "Services" / "StartupConfigurationFindings.cs").read_text(encoding="utf-8"),
        )
    )
    keys = set()
    for variable, key, constant in re.findall(
        r'var (\w+) = builder\.Configuration\[\s*(?:"([^"]+)"|StartupConfigurationFindings\.(\w+))\s*\]', program
    ):
        if f"Uri.TryCreate({variable}," in program:
            keys.add(key or constants[constant])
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


# WC-181 R001 / ADR-059 section A item 7: the domain adapter joins the workload-identity issuer and the Business Platform
# reaches it on a private listener. Every piece below is a separate Terraform place; omitting any one leaves the Trial
# without a workspace while Terraform still applies cleanly, so the contract is a function that returns every problem.
ADAPTER_WORKLOAD = "domain-adapter-dma"
ADAPTER_MEMBER = "agent-runtime-adapter-digital-marketing"
ADAPTER_PORT = "8444"
FOUNDATION = TERRAFORM / "phase2" / "modules" / "foundation" / "main.tf"
MANIFEST = ROOT / "src" / "digital-marketing-agent" / "contracts" / "employment-interface-manifest.v1.json"
APPSETTINGS = SOURCE / "appsettings.json"
ADAPTER_ENVIRONMENT = (
    'WAOOAW_WID_SOURCE = "keyvault"',
    "WAOOAW_WID_VAULT_URL = local.wid_vault_url",
    "WAOOAW_WID_WORKLOAD = workload",
    "WAOOAW_WID_ENVIRONMENT = var.environment",
    "WAOOAW_WID_TRUST_DOMAIN = local.wid_trust_domain",
    'WAOOAW_WID_REFRESH_SECONDS = "300"',
    'DMA_PRIVATE_PORT = tostring(local.wid_private_listeners["agent-runtime-adapter-digital-marketing"])',
)


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _between(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0] if start in text else ""


def _manifest_binding_problems(bindings: list[dict[str, str]], manifest: dict[str, str]) -> list[str]:
    """ADR-059 B.3: every manifest version bound for the adapter's agent version must be the one the adapter serves."""
    own = [
        item
        for item in bindings
        if item.get("AgentType") == manifest["agentType"] and item.get("AgentVersion") == manifest["agentVersion"]
    ]
    if not own:
        return [f"no manifest is bound for {manifest['agentType']} {manifest['agentVersion']}"]
    return [
        f"bound manifest version {item.get('ManifestVersion')} is not the {manifest['manifestVersion']} the adapter serves"
        for item in own
        if item.get("ManifestVersion") != manifest["manifestVersion"]
    ]


def _employment_channel_problems(
    workload_tf: str, foundation_tf: str, bindings: list[dict[str, str]], manifest: dict[str, str]
) -> list[str]:
    workload = _squash(workload_tf)
    problems: list[str] = []

    if not _terraform_declares(workload_tf, "AgentAdapters__EmploymentBaseUrl"):
        problems.append("AgentAdapters__EmploymentBaseUrl is not mapped for the Business Platform")
    elif (
        f'AgentAdapters__EmploymentBaseUrl = "https://ca-${{var.environment}}-dma:${{local.wid_private_listeners["{ADAPTER_MEMBER}"]}}"'
        not in workload
    ):
        problems.append("AgentAdapters__EmploymentBaseUrl must be https://ca-<env>-dma:<private listener port>")

    if f'"{ADAPTER_WORKLOAD}" = "{ADAPTER_MEMBER}"' not in _between(workload, "wid_workload_members = {", "}"):
        problems.append(f"{ADAPTER_WORKLOAD} is not mapped to the {ADAPTER_MEMBER} container member")
    if f'"{ADAPTER_WORKLOAD}"]' not in _between(workload, "wid_workloads =", "wid_vault_url"):
        problems.append(f"{ADAPTER_WORKLOAD} is not in the issuer workload list")

    slots = re.findall(r'"([a-z-]+)"', _between(_squash(foundation_tf), "workload_identity_secret_names = [", "]"))
    if f"wid-bundle-{ADAPTER_WORKLOAD}" not in slots:
        problems.append(f"the foundation module has no wid-bundle-{ADAPTER_WORKLOAD} Key Vault slot")

    if f'"{ADAPTER_MEMBER}" = {ADAPTER_PORT}' not in _between(workload, "wid_private_listeners = {", "}"):
        problems.append(f"wid_private_listeners does not expose {ADAPTER_PORT} on {ADAPTER_MEMBER}")

    environment = _between(workload, "wid_service_environment = {", "wid_member_environment")
    problems += [f"the adapter environment lacks {setting}" for setting in ADAPTER_ENVIRONMENT if setting not in environment]

    readers = _between(workload, "wid_reader_grants =", "wid_service_environment")
    if (
        re.findall(r"scope = (local\.wid_secret_scopes\[[^\]]+\])", readers)
        != [
            'local.wid_secret_scopes["wid-bundle-${workload}"]',
            'local.wid_secret_scopes["wid-trust-bundle"]',
        ]
        or readers.count("member = local.wid_workload_members[workload]") != 2
    ):
        problems.append("reader grants must give each workload member read on its own bundle and the trust bundle only")

    problems += _manifest_binding_problems(bindings, manifest)
    return problems


def _real_employment_channel_inputs() -> tuple[str, str, list[dict[str, str]], dict[str, str]]:
    return (
        _terraform_text(),
        FOUNDATION.read_text(encoding="utf-8"),
        json.loads(APPSETTINGS.read_text(encoding="utf-8"))["EmploymentWorkspace"]["AdmittedManifests"],
        json.loads(MANIFEST.read_text(encoding="utf-8")),
    )


def test_the_domain_adapter_employment_channel_is_mapped_in_every_environment_definition() -> None:
    assert _employment_channel_problems(*_real_employment_channel_inputs()) == []

    for environment in ("demo", "uat", "prod"):
        definition = (TERRAFORM / "phase2" / "environments" / environment / "workload" / "main.tf").read_text(encoding="utf-8")
        assert 'source = "../../../modules/workload"' in _squash(definition), environment

    compose = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    assert compose["business-platform"]["environment"]["AgentAdapters__EmploymentBaseUrl"] == (
        f"https://agent-runtime-adapter-digital-marketing:{ADAPTER_PORT}"
    )
    adapter = compose["agent-runtime-adapter-digital-marketing"]["environment"]
    assert adapter["DMA_PRIVATE_PORT"] == ADAPTER_PORT and adapter["WAOOAW_WID_WORKLOAD"] == ADAPTER_WORKLOAD
    assert "agent-runtime-private" in compose["business-platform"]["networks"]

    leaf = _squash(_terraform_text()).split('"leaf-issuer" = concat(', 1)[1].split("wid_job_grant_list", 1)[0]
    assert "for workload in local.wid_workloads" in leaf and 'wid_secret_scopes["wid-bundle-${workload}"]' in leaf


def test_the_contract_fails_visibly_when_the_employment_address_is_omitted() -> None:
    workload, foundation, bindings, manifest = _real_employment_channel_inputs()
    broken = re.sub(r"^\s*AgentAdapters__EmploymentBaseUrl\s*=.*\n", "", workload, flags=re.M)

    assert broken != workload
    assert _employment_channel_problems(broken, foundation, bindings, manifest) == [
        "AgentAdapters__EmploymentBaseUrl is not mapped for the Business Platform"
    ]
    assert not _terraform_declares(broken, "AgentAdapters__EmploymentBaseUrl")
    unmapped = {key for key in _service_address_keys() if not _terraform_declares(broken, _env_name(key))}
    assert unmapped == {"AgentAdapters:EmploymentBaseUrl", "ProfessionalRuntime:VoiceBaseUrl"}
    wrong_port = workload.replace(f'wid_private_listeners["{ADAPTER_MEMBER}"]}}"', 'wid_private_listeners["ai-runtime"]}"', 1)
    assert "must be https://ca-<env>-dma" in "".join(_employment_channel_problems(wrong_port, foundation, bindings, manifest))


def test_the_contract_fails_visibly_when_the_foundation_slot_is_omitted() -> None:
    workload, foundation, bindings, manifest = _real_employment_channel_inputs()
    broken = foundation.replace(', "wid-bundle-domain-adapter-dma"', "")

    assert broken != foundation
    assert _employment_channel_problems(workload, broken, bindings, manifest) == [
        "the foundation module has no wid-bundle-domain-adapter-dma Key Vault slot"
    ]


@pytest.mark.parametrize(
    ("bindings", "expected"),
    [
        (
            [{"AgentType": "DIGITAL_MARKETING_LOCAL_SERVICE", "AgentVersion": "1.0.0", "ManifestVersion": "9.9.0"}],
            "bound manifest version 9.9.0 is not the SERVED the adapter serves",
        ),
        (
            [
                {"AgentType": "DIGITAL_MARKETING_LOCAL_SERVICE", "AgentVersion": "1.0.0", "ManifestVersion": "SERVED"},
                {"AgentType": "DIGITAL_MARKETING_LOCAL_SERVICE", "AgentVersion": "1.0.0", "ManifestVersion": "1.1.0"},
            ],
            "bound manifest version 1.1.0 is not the SERVED the adapter serves",
        ),
        ([], "no manifest is bound for DIGITAL_MARKETING_LOCAL_SERVICE 1.0.0"),
    ],
)
def test_the_contract_fails_visibly_when_a_wrong_manifest_version_is_bound(bindings: list[dict[str, str]], expected: str) -> None:
    workload, foundation, _, manifest = _real_employment_channel_inputs()
    served = manifest["manifestVersion"]
    bindings = [
        {**item, "ManifestVersion": served if item["ManifestVersion"] == "SERVED" else item["ManifestVersion"]}
        for item in bindings
    ]

    assert _employment_channel_problems(workload, foundation, bindings, manifest) == [expected.replace("SERVED", served)]


def test_the_contract_fails_visibly_when_the_member_map_listener_or_reader_grants_are_wrong() -> None:
    workload, foundation, bindings, manifest = _real_employment_channel_inputs()
    broken_member = workload.replace(
        f'"{ADAPTER_WORKLOAD}"   = "{ADAPTER_MEMBER}"', f'"{ADAPTER_WORKLOAD}"   = "{ADAPTER_WORKLOAD}"'
    )
    broken_port = re.sub(rf'("{ADAPTER_MEMBER}"\s*=\s*)8444', r"\g<1>5443", workload)
    broken_readers = workload.replace(
        '"${workload}|trust"  = { member = local.wid_workload_members[workload], scope = local.wid_secret_scopes["wid-trust-bundle"] }',
        '"${workload}|trust"  = { member = local.wid_workload_members[workload], scope = local.wid_vault_id }',
    )

    for broken in (broken_member, broken_port, broken_readers):
        assert broken != workload
    assert any(
        f"{ADAPTER_WORKLOAD} is not mapped" in item
        for item in _employment_channel_problems(broken_member, foundation, bindings, manifest)
    )
    assert any(
        "does not expose 8444" in item for item in _employment_channel_problems(broken_port, foundation, bindings, manifest)
    )
    assert any("reader grants" in item for item in _employment_channel_problems(broken_readers, foundation, bindings, manifest))
