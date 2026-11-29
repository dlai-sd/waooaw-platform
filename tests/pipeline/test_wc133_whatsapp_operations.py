from __future__ import annotations

import hashlib
import json
import os
import urllib.error
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

import wc133_whatsapp_operations as operations
from test_wc120_whatsapp_activation import assembly_profile, bundle
from wc120_whatsapp_activation import activation_configuration_digest

NOW = datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[2]
IMAGE = "ghcr.io/dlai-sd/business-platform@sha256:" + "a" * 64
RESOURCE_ROOT = "/subscriptions/12345678-1234-1234-1234-123456789abc/resourceGroups/waooaw-demo-rg"


@pytest.fixture(autouse=True)
def _restore_process_umask():
    # operations.main() sets umask 0o077 for the process; undo it so later tests in the same session see the original.
    original = os.umask(0o022)
    os.umask(original)
    yield
    os.umask(original)


def configuration():
    config = {
        "unrelated": {"preserved": True},
        "whatsapp_provider": {
            "callback_host": operations.HOST,
            "secret_versions": {name: "b" * 32 for name in operations.WHATSAPP_SECRET_NAMES},
            "authority_reference": "FA:registration",
            "verification_enabled": True,
        },
    }
    return operations.add_key_vault_references(
        config,
        RESOURCE_ROOT + "/providers/Microsoft.KeyVault/vaults/kv-waooaw-demo",
        "https://kv-waooaw-demo.vault.azure.net/",
    )


def resource():
    return {
        "id": RESOURCE_ROOT + "/providers/Microsoft.App/containerApps/" + operations.APP,
        "properties": {
            "configuration": {"ingress": {"customDomains": [{"name": operations.HOST, "bindingType": "SniEnabled"}]}},
            "template": {"containers": [{"image": IMAGE, "env": [{"name": "Unrelated", "value": "keep"}]}]},
            "latestRevisionName": "ready",
            "latestReadyRevisionName": "ready",
        },
    }


def plan(operation="register", doc=None, approved="", config=None, app=None):
    return operations.planned_settings(
        operation,
        json.dumps(doc if doc is not None else configuration()["whatsapp_provider"]).encode(),
        approved,
        config or configuration(),
        app or resource(),
        "client",
        NOW,
    )


def test_registration_is_closed_preserves_configuration_and_explicitly_denies_traffic():
    config = configuration()
    before = deepcopy(config)
    updated, settings = plan(config=config)
    assert config == before
    assert updated["unrelated"] == before["unrelated"]
    assert settings["WhatsApp__VerificationEnabled"] == "true"
    assert settings["WhatsAppProvider__ManagedIdentityClientId"] == "client"
    assert all(settings[key] == value for key, value in operations.STOP.items())
    assert settings["IdentityVerification__WhatsApp__Enabled"] == "false"
    assert settings["WhatsAppCapability__Authority__AllowRegistrationVerification"] == "false"
    assert not any(
        key.startswith("WhatsAppCapability__Authority__")
        and key
        not in {
            "WhatsAppCapability__Authority__AllowRegistrationVerification",
            "WhatsAppCapability__Authority__AllowProvisionalOnboarding",
            "WhatsAppCapability__Authority__AllowPublicAdmission",
        }
        for key in settings
    )


@pytest.mark.parametrize("field", ["appId", "phoneNumber", "token", "extra"])
def test_registration_rejects_raw_identity_credentials_and_unknown_fields(field):
    doc = configuration()["whatsapp_provider"]
    doc[field] = "not-allowed"
    with pytest.raises(ValueError, match="closed"):
        plan(doc=doc)


@pytest.mark.parametrize("change", ["active", "otp-active", "tls", "host", "version", "verification", "approval"])
def test_registration_preflights_every_gate_before_mutation(change):
    app = resource()
    doc = configuration()["whatsapp_provider"]
    approved = ""
    if change == "active":
        app["properties"]["template"]["containers"][0]["env"].append(
            {"name": "Wc120Conversation__DispatchEnabled", "value": "true"}
        )
    elif change == "otp-active":
        app["properties"]["template"]["containers"][0]["env"].append(
            {"name": "IdentityVerification__WhatsApp__Enabled", "value": "true"}
        )
    elif change == "tls":
        app["properties"]["configuration"]["ingress"]["customDomains"] = []
    elif change == "host":
        doc["callback_host"] = "api.demo.waooaw.com"
    elif change == "version":
        doc["secret_versions"]["whatsapp-verify-token"] = "latest"
    elif change == "verification":
        doc["verification_enabled"] = False
    else:
        approved = "sha256:" + "a" * 64
    with pytest.raises(ValueError):
        plan(doc=doc, app=app, approved=approved)


def test_activation_reuses_separate_exact_approval_and_never_grants_registration_authority():
    doc = bundle()
    provider = operations.deployment(configuration(), resource())["whatsapp_provider"]
    doc["registration_configuration_digest"] = provider["configuration_digest"]
    doc["authority"]["ConfigurationDigest"] = activation_configuration_digest(
        provider["configuration_digest"],
        doc["binding_digests"],
        doc["policies"],
        doc["templates"],
    )
    with pytest.raises(ValueError, match="independently approved"):
        plan("activate", doc=doc)
    raw = json.dumps(doc).encode()
    approved = "sha256:" + hashlib.sha256(raw).hexdigest()
    _, settings = plan("activate", doc=doc, approved=approved)
    assert settings["WhatsApp__DispatchEnabled"] == "true"
    assert "WhatsAppProvider__Enabled" not in settings
    doc["authority"]["MaximumMessages"] += 1
    with pytest.raises(ValueError, match="independently approved"):
        plan("activate", doc=doc, approved=approved)


@pytest.mark.parametrize("operation", ["stop", "status"])
def test_stop_and_status_require_no_valid_registration_or_activation(operation):
    _, settings = plan(operation, doc={}, config={"unrelated": "preserved"})
    assert settings == (operations.STOP if operation == "stop" else {})
    with pytest.raises(ValueError, match="accepts no"):
        plan(operation, doc={"secret": "rejected"})


def test_stop_explicitly_disables_registration_otp_egress():
    _, settings = plan("stop", doc={})
    assert settings["IdentityVerification__WhatsApp__Enabled"] == "false"
    assert settings["WhatsAppCapability__Authority__AllowRegistrationVerification"] == "false"
    assert settings["WhatsAppCapability__Authority__AllowPublicAdmission"] == "false"
    assert settings["WhatsAppCapability__Authority__AllowProvisionalOnboarding"] == "false"


def test_registration_pins_public_sender_key_without_enabling_public_traffic():
    doc = configuration()["whatsapp_provider"]
    key = operations.WHATSAPP_PUBLIC_SUBJECT_KEY_NAME
    doc["secret_versions"][key] = "e" * 32
    _, settings = plan(doc=doc)
    assert settings["WhatsAppProvider__PhoneSubjectKeyVersion"] == "e" * 32
    assert settings["WhatsAppCapability__PublicAdmissionIdentityKeyAvailable"] == "true"
    assert settings["WhatsAppCapability__Authority__AllowPublicAdmission"] == "false"
    assert all(settings[name] == "false" for name in operations.TRAFFIC)
    _, legacy = plan()
    assert legacy["WhatsAppProvider__PhoneSubjectKeyVersion"] == ""
    assert legacy["WhatsAppCapability__PublicAdmissionIdentityKeyAvailable"] == "false"


def test_stop_preparation_does_not_depend_on_storage(monkeypatch, tmp_path):
    commands = []

    def az(*args):
        commands.append(args)
        if args[:2] == ("identity", "show"):
            return {"clientId": "client", "principalId": "principal"}
        pytest.fail("Stop must not call storage")

    monkeypatch.setattr(operations, "app", resource)
    monkeypatch.setattr(operations, "az", az)
    operations.prepare(tmp_path, "stop", b"{}", "")
    assert not any("storage" in command for command in commands)
    assert json.loads((tmp_path / "plan.json").read_text())["settings"] == operations.STOP
    assert (tmp_path / "plan.json").stat().st_mode & 0o777 == 0o600


def test_persist_backs_up_before_conditional_write_and_checks_readback(monkeypatch, tmp_path):
    before = {"unrelated": "preserved"}
    after = {**before, "whatsapp_provider": configuration()["whatsapp_provider"]}
    operations.private_json(tmp_path / "plan.json", {"operation": "register", "etag": '"old"'})
    operations.private_json(tmp_path / "configuration.before.json", before)
    operations.private_json(tmp_path / "configuration.after.json", after)
    commands = []

    def az(*args):
        commands.append(args)
        if args[:3] == ("storage", "blob", "show"):
            return {"properties": {"etag": '"new"'}}
        if args[:3] == ("storage", "blob", "download"):
            Path(args[args.index("--file") + 1]).write_text(json.dumps(after))
        return {}

    monkeypatch.setattr(operations, "az", az)
    operations.persist(tmp_path, "123-1")
    uploads = [command for command in commands if command[:3] == ("storage", "blob", "upload")]
    assert uploads[0][uploads[0].index("--name") + 1].endswith("/configuration.before.json")
    assert uploads[0][uploads[0].index("--overwrite") + 1] == "false"
    assert uploads[1][uploads[1].index("--if-match") + 1] == '"old"'
    assert json.loads((tmp_path / "configuration.verified.json").read_text()) == after


def test_conditional_storage_conflict_stops_without_an_unconditional_retry(monkeypatch, tmp_path):
    operations.private_json(tmp_path / "plan.json", {"operation": "register", "etag": '"stale"'})
    operations.private_json(tmp_path / "configuration.before.json", {"old": True})
    operations.private_json(tmp_path / "configuration.after.json", {"new": True})
    commands = []

    def az(*args):
        commands.append(args)
        if "--if-match" in args:
            raise RuntimeError("Azure operation failed: storage blob upload")
        return {}

    monkeypatch.setattr(operations, "az", az)
    with pytest.raises(RuntimeError, match="upload"):
        operations.persist(tmp_path, "123-1")
    assert len(commands) == 2
    assert sum("--if-match" in command for command in commands) == 1


@pytest.mark.parametrize("reason", ["disabled", "expired", "not-started", "no-expiry", "absent"])
def test_metadata_validation_never_reads_secret_values(monkeypatch, reason):
    attributes = {"enabled": True, "exp": int(NOW.timestamp()) + 600}
    if reason == "disabled":
        attributes["enabled"] = False
    elif reason == "expired":
        attributes["exp"] = int(NOW.timestamp())
    elif reason == "not-started":
        attributes["nbf"] = int(NOW.timestamp()) + 10
    elif reason == "no-expiry":
        attributes.pop("exp")

    def az(*args):
        url = args[args.index("--url") + 1]
        assert "/versions?" in url
        return {"value": [] if reason == "absent" else [{"id": "https://vault/secret/" + "b" * 32, "attributes": attributes}]}

    monkeypatch.setattr(operations, "az", az)
    with pytest.raises(ValueError):
        operations.validate_versions({"whatsapp-verify-token": "b" * 32}, NOW)


def test_outbound_no_expiry_is_the_only_metadata_exception(monkeypatch):
    monkeypatch.setattr(
        operations,
        "az",
        lambda *args: {"value": [{"id": "https://vault/secret/" + "b" * 32, "attributes": {"enabled": True, "nbf": None}}]},
    )
    operations.validate_versions({"whatsapp-outbound-authority": "b" * 32}, NOW)


def test_callback_probe_uses_tls_and_only_invalid_verification_token(monkeypatch):
    def urlopen(request, **kwargs):
        assert request.full_url.startswith("https://" + operations.HOST)
        assert request.get_method() in ("GET", "POST")
        if request.get_method() == "POST":
            assert request.data == b"{}"
        raise urllib.error.HTTPError(request.full_url, 401 if request.get_method() == "GET" else 503, "expected", {}, None)

    monkeypatch.setattr(operations.urllib.request, "urlopen", urlopen)
    operations.probe_callback("register")
    operations.probe_callback("activate")


def test_callback_unexpected_success_does_not_count_as_verified(monkeypatch):
    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

    monkeypatch.setattr(operations.urllib.request, "urlopen", lambda *args, **kwargs: Response())
    with pytest.raises(RuntimeError, match="invalid verification"):
        operations.probe_callback("status")


def test_provider_workflow_bypasses_terraform_but_retains_existing_runner_cleanup():
    wrapper = yaml.safe_load((ROOT / ".github/workflows/deploy.yaml").read_text())
    engine = yaml.safe_load((ROOT / ".github/workflows/environment-deployment.yaml").read_text())
    jobs = engine["jobs"]
    assert jobs["terraform"]["if"] == "inputs.provider_operation == 'none'"
    assert (
        jobs["provider-operation"]["if"]
        == "inputs.provider_operation != 'none' && inputs.provider_operation != 'whatsapp-activation'"
    )
    assert "provider-operation" in jobs["cleanup-private"]["needs"]
    provider = jobs["provider-operation"]
    assert provider["runs-on"] == jobs["terraform"]["runs-on"]
    assert provider["environment"] == "demo"
    steps = provider["steps"]
    assert any(step.get("if") == "always()" and step["name"] == "Remove private operation files" for step in steps)
    evidence = next(step for step in steps if step.get("name") == "Retain redacted provider evidence only")
    assert evidence["with"]["path"].endswith("/evidence-*.json")
    assert wrapper["jobs"]["deploy"]["with"]["provider_operation"]
    assert wrapper["concurrency"]["group"] == "goal006-${{ inputs.environment || 'demo' }}-deployment"


@pytest.mark.parametrize("configuration_drift", [False, True])
def test_runtime_apply_preserves_unrelated_settings_and_denies_configuration_drift(monkeypatch, tmp_path, configuration_drift):
    current = resource()
    current["properties"]["template"]["containers"][0]["env"].extend(
        [
            {"name": "Database", "secretRef": "existing-secret"},
            {"name": "WhatsApp__TemplateProjections__7__Body", "value": "obsolete"},
        ]
    )
    config = configuration()
    document = json.dumps(config["whatsapp_provider"]).encode()
    _, settings = operations.planned_settings("register", document, "", config, current, "client", NOW)
    operations.private_json(
        tmp_path / "plan.json",
        {
            "operation": "register",
            "image": IMAGE,
            "settings": settings,
            "principal_id": "principal",
            "approved_digest": "",
        },
    )
    operations.private_json(tmp_path / "configuration.after.json", config)
    (tmp_path / "document.raw").write_bytes(document)
    commands = []

    def az(*args):
        commands.append(args)
        if args[:2] == ("identity", "show"):
            return {"clientId": "client", "principalId": "principal"}
        if args[:3] == ("storage", "blob", "show"):
            return {"properties": {"etag": '"current"'}}
        if args[:3] == ("storage", "blob", "download"):
            persisted = deepcopy(config)
            if configuration_drift:
                persisted["concurrent_update"] = True
            Path(args[args.index("--file") + 1]).write_text(json.dumps(persisted))
            return {}
        if args[:3] == ("role", "assignment", "list"):
            return [{"roleDefinitionName": "Key Vault Secrets User"}]
        if args[:2] == ("containerapp", "update"):
            entries = current["properties"]["template"]["containers"][0]["env"]
            entries[:] = [entry for entry in entries if entry["name"] != "WhatsApp__TemplateProjections__7__Body"]
            entries.extend({"name": key, "value": value} for key, value in settings.items())
            return {}
        pytest.fail(f"Unexpected operation class {args[:2]}")

    monkeypatch.setattr(operations, "app", lambda: deepcopy(current))
    monkeypatch.setattr(operations, "az", az)
    monkeypatch.setattr(operations, "validate_versions", lambda *args: None)
    retired = []
    monkeypatch.setattr(operations, "reconcile_revisions", lambda *args, **kwargs: retired.append(kwargs["selected_apps"]))
    if configuration_drift:
        with pytest.raises(RuntimeError, match="configuration changed"):
            operations.apply_settings(tmp_path)
        assert not any(command[:2] == ("containerapp", "update") for command in commands)
        assert retired == []
        return
    operations.apply_settings(tmp_path)
    assert retired == [[operations.APP]]
    update = next(command for command in commands if command[:2] == ("containerapp", "update"))
    assert update[update.index("--remove-env-vars") + 1 :] == ("WhatsApp__TemplateProjections__7__Body",)
    assert "Database" not in update and "Unrelated" not in update
    assert any(
        entry == {"name": "Database", "secretRef": "existing-secret"}
        for entry in current["properties"]["template"]["containers"][0]["env"]
    )


def test_image_drift_denies_apply_before_any_mutation(monkeypatch, tmp_path):
    operations.private_json(tmp_path / "plan.json", {"operation": "stop", "image": IMAGE + "changed"})
    monkeypatch.setattr(operations, "app", resource)
    monkeypatch.setattr(operations, "az", lambda *args: pytest.fail("No mutations are allowed"))
    with pytest.raises(ValueError, match="image changed"):
        operations.apply_settings(tmp_path)


@pytest.mark.parametrize("stuck_replicas", [False, True])
def test_cleanup_targets_only_four_temporary_grants_and_confirms_zero_intake_replicas(monkeypatch, stuck_replicas):
    deleted = set()
    inactive = set()
    commands = []

    def az(*args):
        commands.append(args)
        if args[:2] == ("identity", "show"):
            return {"principalId": "intake-principal"}
        if args[:2] == ("keyvault", "show"):
            return {"id": "/vaults/kv-waooaw-demo"}
        if args[:3] == ("role", "assignment", "list"):
            scope = args[args.index("--scope") + 1]
            assert args[args.index("--assignee-object-id") + 1] == "intake-principal"
            return (
                []
                if scope in deleted
                else [
                    {"id": scope, "scope": scope, "roleDefinitionName": "WAOOAW Key Vault Declared Secret Provisioner"},
                    {"id": "unrelated", "scope": "/vaults/other", "roleDefinitionName": "Contributor"},
                ]
            )
        if args[:3] == ("role", "assignment", "delete"):
            deleted.add(args[-1])
        elif args[:3] == ("containerapp", "revision", "list"):
            return [{"name": "intake-revision", "properties": {"active": "intake-revision" not in inactive}}]
        elif args[:3] == ("containerapp", "revision", "deactivate"):
            inactive.add(args[-1])
        elif args[:3] == ("containerapp", "revision", "show"):
            return {"properties": {"active": False, "replicas": 1 if stuck_replicas else 0}}
        elif args[:2] != ("containerapp", "update"):
            pytest.fail(f"Unexpected cleanup operation {args[:3]}")
        return {}

    monkeypatch.setattr(operations, "az", az)
    if stuck_replicas:
        ticks = iter([0, 121])
        monkeypatch.setattr(operations.time, "monotonic", lambda: next(ticks))
        with pytest.raises(RuntimeError, match="still has active replicas"):
            operations.cleanup_intake()
    else:
        operations.cleanup_intake()
    assert deleted == {"/vaults/kv-waooaw-demo/secrets/" + name for name in operations.WHATSAPP_SECRET_NAMES}
    for command in commands:
        if command[0] == "containerapp":
            assert command[command.index("--name") + 1] == "goal006-demo-runner-key-import"


@pytest.mark.parametrize("app_segment", ["containerApps", "containerapps", "CONTAINERAPPS"])
def test_next_deployment_adopts_existing_tls_and_scoped_roles_without_recreation(monkeypatch, tmp_path, app_segment):
    config = operations.deployment(configuration(), resource())
    operations.private_json(tmp_path / "workload.auto.tfvars.json", config)
    current = resource()
    current["id"] = current["id"].replace("containerApps", app_segment)
    monkeypatch.setattr(operations, "app", lambda: current)
    monkeypatch.setattr(operations, "reconcile_revisions", lambda *args, **kwargs: {})

    def az(*args):
        if args[:2] == ("identity", "show"):
            return {"principalId": "bp"}
        scope = args[args.index("--scope") + 1]
        return [
            {"id": scope + "/assignment", "scope": scope, "principalId": "bp", "roleDefinitionName": "Key Vault Secrets User"}
        ]

    calls = []

    def terraform(*args):
        calls.append(args)
        return "" if args[-1] == "list" else "imported"

    monkeypatch.setattr(operations, "az", az)
    monkeypatch.setattr(operations, "terraform", terraform)
    operations.adopt(tmp_path)
    assert len(calls) == 6
    assert any(command[-1].endswith("/customDomainName/" + operations.HOST) for command in calls)
    domain_import = calls[1]
    assert domain_import[-1] == resource()["id"] + "/customDomainName/" + operations.HOST
    addresses = {command[-2] for command in calls[1:]}
    monkeypatch.setattr(
        operations, "terraform", lambda *args: "\n".join(addresses) if args[-1] == "list" else pytest.fail("Already managed")
    )
    operations.adopt(tmp_path)


def test_azure_failure_never_exports_cli_output_or_private_inputs(monkeypatch):
    import subprocess

    monkeypatch.setattr(operations.shutil, "which", lambda _: "/usr/bin/az")
    monkeypatch.setattr(
        operations.subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(args, 1, "SECRET", "SECRET")
    )
    with pytest.raises(operations.ProviderCommandError, match="azure AZURE_OPERATION failed") as failure:
        operations.az("containerapp", "update", "--name", operations.APP, "--set-env-vars", "key=SECRET")
    assert "SECRET" not in str(failure.value)


@pytest.mark.parametrize(
    ("tool", "command", "stderr", "stage", "reason"),
    [
        ("terraform", ("-chdir=PRIVATE", "import"), "parsing staticContainerApps PRIVATE", "IMPORT", "RESOURCE_ID_CASE_MISMATCH"),
        (
            "terraform",
            ("-chdir=PRIVATE", "state", "list"),
            "Error acquiring the state lock PRIVATE",
            "STATE_LIST",
            "STATE_LOCK_FAILED",
        ),
        ("terraform", ("import",), "Cannot import non-existent remote object PRIVATE", "IMPORT", "REMOTE_OBJECT_NOT_FOUND"),
        ("terraform", ("import",), "Resource already managed by Terraform PRIVATE", "IMPORT", "RESOURCE_ALREADY_MANAGED"),
        ("terraform", ("import",), "Invalid count argument PRIVATE", "IMPORT", "CONFIGURATION_INVALID"),
        ("terraform", ("import",), "Invalid for_each argument PRIVATE", "IMPORT", "CONFIGURATION_INVALID"),
        ("azure", ("containerapp", "show"), "AuthorizationFailed PRIVATE", "APP_READ", "AUTHORIZATION_DENIED"),
        ("azure", ("identity", "show"), "ForbiddenByRbac PRIVATE", "IDENTITY_READ", "AUTHORIZATION_DENIED"),
        ("azure", ("role", "assignment", "list"), "PRIVATE", "ROLE_ASSIGNMENT", "COMMAND_FAILED"),
    ],
)
def test_adoption_command_failures_retain_only_closed_diagnostics(
    monkeypatch, tmp_path, capsys, tool, command, stderr, stage, reason
):
    import subprocess
    import sys

    monkeypatch.setattr(operations.shutil, "which", lambda name: "/bin/" + name)
    monkeypatch.setattr(
        operations.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args, 17, "PRIVATE_STDOUT", stderr),
    )
    run = operations.terraform if tool == "terraform" else operations.az
    monkeypatch.setattr(operations, "adopt", lambda _: run(*command))
    monkeypatch.setattr(
        sys, "argv", ["operation", "adopt", "--operation", "register", "--directory", str(tmp_path), "--run", "123-1"]
    )
    assert operations.main() == 1
    evidence_path = tmp_path / "evidence-adopt.json"
    text = evidence_path.read_text()
    evidence = json.loads(text)
    assert evidence["status"] == "FAILED"
    assert evidence["command_failure"] == {"tool": tool, "stage": stage, "exit_code": 17, "reason": reason}
    assert evidence_path.stat().st_mode & 0o777 == 0o600
    output = capsys.readouterr().out
    assert reason in output
    assert "PRIVATE" not in text + output


def test_normal_deployment_retains_adoption_evidence():
    workflow = yaml.safe_load((ROOT / ".github/workflows/environment-deployment.yaml").read_text())
    upload = next(step for step in workflow["jobs"]["terraform"]["steps"] if step.get("name") == "Upload plans and evidence")
    assert upload["if"] == "always()"
    assert "workload/evidence-adopt.json" in upload["with"]["path"]


@pytest.mark.parametrize("containment_fails", [False, True, "revisions", "not-ready"])
def test_activation_failure_reports_failure_and_confirms_or_escalates_traffic_closure(
    monkeypatch, tmp_path, capsys, containment_fails
):
    import sys

    operations.private_json(tmp_path / "plan.json", {"operation": "activate"})
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "operation",
            "apply",
            "--operation",
            "activate",
            "--directory",
            str(tmp_path),
            "--run",
            "123-1",
        ],
    )
    monkeypatch.setattr(operations, "apply_settings", lambda _: (_ for _ in ()).throw(RuntimeError("Revision failed")))
    current = resource()
    current["properties"]["template"]["containers"][0]["env"] = [
        {"name": key, "value": value} for key, value in operations.STOP.items()
    ]
    if containment_fails == "not-ready":
        current["properties"]["latestReadyRevisionName"] = "previous"

    def az(*args):
        assert args[:2] == ("containerapp", "update")
        for key, value in operations.STOP.items():
            assert f"{key}={value}" in args
        if containment_fails is True:
            raise RuntimeError("Closure failed")
        return {}

    def retire(*args, **kwargs):
        assert kwargs["selected_apps"] == [operations.APP]
        if containment_fails == "revisions":
            raise RuntimeError("Old workers still running")
        return {}

    monkeypatch.setattr(operations, "az", az)
    monkeypatch.setattr(operations, "app", lambda: current)
    monkeypatch.setattr(operations, "reconcile_revisions", retire)
    assert operations.main() == 1
    evidence = json.loads((tmp_path / "evidence-apply.json").read_text())
    assert evidence["status"] == "FAILED"
    assert evidence["containment"] == ("UNCONFIRMED_REQUIRES_OPERATOR" if containment_fails else "TRAFFIC_CLOSED")
    assert ("CRITICAL" in capsys.readouterr().out) is bool(containment_fails)


def test_registration_prepare_preserves_existing_numeric_configuration(monkeypatch, tmp_path):
    config = configuration()
    config["pricing"] = {"rate": 1.25}
    monkeypatch.setattr(operations, "app", resource)

    def az(*args):
        if args[:2] == ("identity", "show"):
            return {"clientId": "client", "principalId": "principal"}
        if args[:3] == ("storage", "blob", "show"):
            return {"properties": {"etag": '"old"'}}
        assert args[:3] == ("storage", "blob", "download")
        Path(args[args.index("--file") + 1]).write_text(json.dumps(config))
        return {}

    monkeypatch.setattr(operations, "az", az)
    operations.prepare(tmp_path, "register", json.dumps(config["whatsapp_provider"]).encode(), "")
    assert json.loads((tmp_path / "configuration.after.json").read_text())["pricing"] == {"rate": 1.25}


def test_registration_prepares_from_stored_configuration_before_foundation_hydration(monkeypatch, tmp_path):
    stored = {"pricing": {"rate": 1.25}, "unrelated": {"preserved": True}}
    monkeypatch.setattr(operations, "app", resource)

    def az(*args):
        if args[:2] == ("identity", "show"):
            return {"clientId": "client", "principalId": "principal"}
        if args[:3] == ("storage", "blob", "show"):
            return {"properties": {"etag": '"old"'}}
        assert args[:3] == ("storage", "blob", "download")
        Path(args[args.index("--file") + 1]).write_text(json.dumps(stored))
        return {}

    monkeypatch.setattr(operations, "az", az)
    operations.prepare(tmp_path, "register", json.dumps(configuration()["whatsapp_provider"]).encode(), "")
    assert json.loads((tmp_path / "configuration.before.json").read_text()) == stored
    after = json.loads((tmp_path / "configuration.after.json").read_text())
    assert after == {**stored, "whatsapp_provider": configuration()["whatsapp_provider"]}
    assert json.loads((tmp_path / "plan.json").read_text())["settings"]["WhatsApp__VerificationEnabled"] == "true"


@pytest.mark.parametrize("field", ["key_vault_secret_uris", "key_vault_secret_resource_ids"])
def test_reference_resolution_does_not_replace_conflicting_stored_authority(field):
    config = configuration()
    config[field]["business-platform"] = "unexpected-vault"
    with pytest.raises(ValueError, match="differ from the Demo foundation"):
        operations.deployment(config, resource())


@pytest.mark.parametrize("part", ["waooaw-demo-rg", operations.APP])
def test_reference_resolution_refuses_another_resource_group_or_application(part):
    current = resource()
    current["id"] = current["id"].replace(part, "another")
    with pytest.raises(ValueError, match="existing Demo Business Platform"):
        operations.deployment(configuration(), current)


@pytest.mark.parametrize("configured", [False, True])
def test_status_reads_private_configuration_and_metadata_without_any_mutation(monkeypatch, tmp_path, configured):
    import sys

    cloud = SimulatedAzure()
    if configured:
        cloud.stored = configuration()
        registered = operations.deployment(cloud.stored, cloud.current)["whatsapp_provider"]
        settings = operations.registration_settings(registered, "client")
        cloud.current["properties"]["template"]["containers"][0]["env"].extend(
            {"name": key, "value": value} for key, value in settings.items()
        )
    cloud.stored["PRIVATE_CANARY"] = "private-value-never-export"
    before = deepcopy(cloud.stored), deepcopy(cloud.current)
    monkeypatch.setattr(operations, "az", cloud)
    monkeypatch.setattr(operations, "probe_callback", lambda _: None)
    for phase in ("prepare", "persist", "apply"):
        monkeypatch.setattr(
            sys, "argv", ["operation", phase, "--operation", "status", "--directory", str(tmp_path), "--run", "123-1"]
        )
        assert operations.main() == 0
    text = (tmp_path / "evidence-apply.json").read_text()
    evidence = json.loads(text)
    assert evidence["status"] == "PASS"
    assert evidence["activation_approval_verified"] is False
    assert evidence["credential_metadata"] == ("READY" if configured else "NOT_CONFIGURED")
    assert evidence["missing_activation_groups"] == (
        ["AUTHORITY", "POLICIES", "ROLLBACK", "TEMPLATES"] if configured else ["REGISTRATION"]
    )
    if configured:
        assert evidence["registration_runtime_matches"] is True
        assert set(evidence["registration"]) == {"release_digest", "configuration_digest", "catalog_digest"}
    assert "PRIVATE_CANARY" not in text and "private-value" not in text
    assert (cloud.stored, cloud.current) == before
    assert not cloud.backups and not cloud.roles
    assert all(
        command[:3] in {("storage", "blob", "show"), ("storage", "blob", "download")}
        or command[:2] in {("identity", "show"), ("containerapp", "show"), ("rest", "--method")}
        for command in cloud.calls
    )
    assert (tmp_path / "configuration.download.json").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("failure", ["image", "configuration", "metadata"])
def test_status_rejects_drift_and_invalid_metadata_before_any_mutation(monkeypatch, tmp_path, failure):
    cloud = SimulatedAzure()
    cloud.stored = configuration()
    monkeypatch.setattr(operations, "az", cloud)
    operations.prepare(tmp_path, "status", b"{}", "")
    if failure == "image":
        cloud.current["properties"]["template"]["containers"][0]["image"] = IMAGE.replace("a" * 64, "c" * 64)
    elif failure == "configuration":
        cloud.stored["unrelated"] = "changed"
    else:
        monkeypatch.setattr(operations, "validate_versions", lambda *args: (_ for _ in ()).throw(ValueError("metadata denied")))
    before = deepcopy(cloud.stored), deepcopy(cloud.current)
    with pytest.raises((ValueError, RuntimeError)):
        operations.apply_settings(tmp_path)
    assert (cloud.stored, cloud.current) == before
    assert not cloud.roles and not cloud.backups


class SimulatedAzure:
    """Stateful, no-network implementation of the exact operation CLI contracts."""

    def __init__(self):
        self.stored = {"pricing": {"rate": 1.25}, "unrelated": {"preserved": True}}
        self.current = resource()
        self.current["properties"]["configuration"]["ingress"]["traffic"] = [{"latestRevision": True, "weight": 100}]
        self.current["properties"]["template"]["containers"][0]["env"].append(
            {"name": "Database", "secretRef": "existing-secret"}
        )
        self.etag = '"first"'
        self.backups = []
        self.candidates = {}
        self.calls = []
        self.roles = {}
        self.revisions = [
            {"name": "ready", "properties": {"active": True, "healthState": "Healthy", "replicas": 1, "trafficWeight": 100}}
        ]
        self.intake_active = True
        self.intake_grants = set(operations.WHATSAPP_SECRET_NAMES)

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("identity", "show"):
            intake = args[args.index("--name") + 1].endswith("-identity")
            return {"clientId": "client", "principalId": "intake" if intake else "principal"}
        if args[:2] == ("keyvault", "show"):
            return {"id": RESOURCE_ROOT + "/providers/Microsoft.KeyVault/vaults/kv-waooaw-demo"}
        if args[:2] == ("storage", "blob"):
            assert args[args.index("--auth-mode") + 1] == "login"
            name = args[args.index("--name") + 1]
            if name.endswith("/activation.bundle.json"):
                if args[2] == "upload":
                    assert args[args.index("--overwrite") + 1] == "false"
                    if name in self.candidates:
                        raise RuntimeError("Candidate already exists")
                    self.candidates[name] = Path(args[args.index("--file") + 1]).read_bytes()
                elif args[2] == "show":
                    assert name in self.candidates
                    return {"properties": {"etag": '"candidate"'}}
                else:
                    assert args[2] == "download" and args[args.index("--if-match") + 1] == '"candidate"'
                    Path(args[args.index("--file") + 1]).write_bytes(self.candidates[name])
                return {}
            if args[2] == "show":
                return {"properties": {"etag": self.etag}}
            if args[2] == "download":
                assert args[args.index("--if-match") + 1] == self.etag
                Path(args[args.index("--file") + 1]).write_text(json.dumps(self.stored))
                return {}
            assert args[2] == "upload"
            value = json.loads(Path(args[args.index("--file") + 1]).read_text())
            if args[args.index("--name") + 1] != operations.BLOB:
                assert args[args.index("--overwrite") + 1] == "false"
                self.backups.append(value)
            else:
                assert args[args.index("--if-match") + 1] == self.etag
                self.stored = value
                self.etag = '"second"'
            return {}
        if args[:2] == ("rest", "--method"):
            assert args[2] == "get"
            url = args[args.index("--url") + 1]
            assert "/versions?api-version=7.4" in url
            name = url.split("/secrets/")[1].split("/")[0]
            assert name in operations.WHATSAPP_SECRET_NAMES
            return {
                "value": [
                    {
                        "id": url.split("/versions?")[0] + "/" + "b" * 32,
                        "attributes": {"enabled": True, "nbf": None, "exp": 4102444800},
                    }
                ]
            }
        if args[:2] == ("role", "assignment"):
            if args[2] == "delete":
                self.intake_grants.remove(args[-1])
                return {}
            scope = args[args.index("--scope") + 1]
            assert "--assignee" not in args
            principal = args[args.index("--assignee-object-id") + 1]
            if args[2] == "list":
                assert args[args.index("--fill-principal-name") + 1] == "false"
                if principal == "intake":
                    name = scope.rsplit("/", 1)[-1]
                    return (
                        [{"id": name, "scope": scope, "roleDefinitionName": "WAOOAW Key Vault Declared Secret Provisioner"}]
                        if name in self.intake_grants
                        else []
                    )
                assert principal == "principal"
                return [self.roles[scope]] if scope in self.roles else []
            assert args[2] == "create" and principal == "principal"
            assert args[args.index("--role") + 1] == "Key Vault Secrets User"
            assert scope.rsplit("/", 1)[-1] in operations.WHATSAPP_SECRET_NAMES
            self.roles[scope] = {
                "id": scope + "/assignment",
                "scope": scope,
                "roleDefinitionName": "Key Vault Secrets User",
                "principalId": principal,
            }
            return self.roles[scope]
        assert args[0] == "containerapp"
        if args[1] == "list":
            return [operations.APP, "ca-demo-other"]
        name = args[args.index("--name") + 1]
        if name == "goal006-demo-runner-key-import":
            if args[1] == "update":
                assert args[args.index("--min-replicas") + 1] == "0"
                return {}
            if args[2] == "deactivate":
                self.intake_active = False
                return {}
            revision = {
                "name": "intake",
                "properties": {"active": self.intake_active, "replicas": 1 if self.intake_active else 0},
            }
            return [revision] if args[2] == "list" else revision
        assert name == operations.APP
        if args[1] == "show":
            return deepcopy(self.current)
        if args[1] == "update":
            stop = args.index("--remove-env-vars") if "--remove-env-vars" in args else len(args)
            updates = dict(value.split("=", 1) for value in args[args.index("--set-env-vars") + 1 : stop])
            env = self.current["properties"]["template"]["containers"][0]["env"]
            removed = set(args[stop + 1 :])
            env[:] = [entry for entry in env if entry["name"] not in updates and entry["name"] not in removed]
            env.extend({"name": key, "value": value} for key, value in updates.items())
            for revision in self.revisions:
                revision["properties"]["trafficWeight"] = 0
            latest = "revision-" + str(len(self.revisions))
            self.revisions.append(
                {"name": latest, "properties": {"active": True, "healthState": "Healthy", "replicas": 1, "trafficWeight": 100}}
            )
            self.current["properties"].update(latestRevisionName=latest, latestReadyRevisionName=latest)
            return {}
        assert args[1] == "revision"
        if args[2] == "list":
            assert "--all" in args
            return deepcopy(self.revisions)
        revision = next(value for value in self.revisions if value["name"] == args[args.index("--revision") + 1])
        if args[2] == "deactivate":
            revision["properties"].update(active=False, replicas=0)
        else:
            assert args[2] == "show"
        return deepcopy(revision)


@pytest.mark.parametrize("activation_failure", [None, "update", "retirement", "containment"])
@pytest.mark.parametrize("candidate_reference", [False, True])
def test_simulated_workflow_runs_register_status_activate_stop_adopt_and_intake_cleanup(
    monkeypatch, tmp_path, activation_failure, candidate_reference
):
    import sys

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    azure = SimulatedAzure()
    monkeypatch.setattr(operations, "datetime", Clock)
    monkeypatch.setattr(operations, "az", azure)
    monkeypatch.setattr(operations.time, "sleep", lambda _: pytest.fail("Simulation should converge immediately"))
    requests = []

    def urlopen(request, **kwargs):
        requests.append(request)
        assert request.full_url.startswith("https://" + operations.HOST + "/api/v1/channels/whatsapp/webhook")
        raise urllib.error.HTTPError(request.full_url, 503 if request.data else 401, "simulated", {}, None)

    monkeypatch.setattr(operations.urllib.request, "urlopen", urlopen)

    def run(operation, document=b"{}", approved="", apply_result=0, reference="123-1"):
        directory = tmp_path / (operation + "-" + str(len(azure.calls)))
        monkeypatch.setenv("PROVIDER_DOCUMENT", document.decode())
        phases = ("cleanup-intake",) if operation == "cleanup-intake" else ("prepare", "persist", "apply")
        for phase in phases:
            monkeypatch.setattr(
                sys,
                "argv",
                [
                    "operation",
                    phase,
                    "--operation",
                    operation,
                    "--directory",
                    str(directory),
                    "--run",
                    reference,
                    "--approved-digest",
                    approved,
                ],
            )
            expected = apply_result if phase == "apply" else 0
            assert operations.main() == expected
            evidence = json.loads((directory / f"evidence-{phase}.json").read_text())
            assert evidence["status"] == ("FAILED" if expected else "PASS")
        return directory

    original = deepcopy(azure.stored)
    run("register", json.dumps(configuration()["whatsapp_provider"]).encode())
    assert azure.backups == [original]
    assert azure.stored == {**original, "whatsapp_provider": configuration()["whatsapp_provider"]}
    assert len(azure.roles) == 4
    assert all(operations.environment(azure.current)[key] == value for key, value in operations.STOP.items())
    assert sum(value["properties"]["active"] for value in azure.revisions) == 1
    # Same registration is idempotent and needs neither another blob write nor new role grants.
    run("register", json.dumps(configuration()["whatsapp_provider"]).encode())
    assert len(azure.backups) == 1 and len(azure.roles) == 4
    start = len(azure.calls)
    run("status")
    assert not any(
        command[:3] == ("storage", "blob", "upload") or command[:2] == ("containerapp", "update")
        for command in azure.calls[start:]
    )
    before_assembly = deepcopy(azure.stored), deepcopy(azure.current), deepcopy(azure.roles), deepcopy(azure.revisions)
    start = len(azure.calls)
    assembled = run("assemble", json.dumps(assembly_profile()).encode())
    candidate = json.loads((assembled / "evidence-apply.json").read_text())["candidate"]
    assert candidate["reference"] == "123-1" and candidate["approval_verified"] is False
    raw = azure.candidates[operations.candidate_blob(candidate["reference"])]
    assert candidate["digest"] == "sha256:" + hashlib.sha256(raw).hexdigest()
    assert (azure.stored, azure.current, azure.roles, azure.revisions) == before_assembly
    assert not any(command[:2] in (("containerapp", "update"), ("role", "assignment")) for command in azure.calls[start:])
    document = json.dumps({"candidate_reference": candidate["reference"]}).encode()
    if not candidate_reference:
        document = raw
    config = operations.deployment(azure.stored, azure.current)
    fault_triggered = []

    def activation_azure(*args):
        if args[:2] == ("containerapp", "update"):
            enabling = "WhatsApp__DispatchEnabled=true" in args
            if enabling and activation_failure in ("update", "containment"):
                fault_triggered.append("update")
                raise RuntimeError("Simulated activation rollout failure")
            if not enabling and activation_failure == "containment":
                fault_triggered.append("containment")
                raise RuntimeError("Simulated containment failure")
        if args[:3] == ("containerapp", "revision", "deactivate") and activation_failure == "retirement" and not fault_triggered:
            fault_triggered.append("retirement")
            raise RuntimeError("Simulated old-worker retirement failure")
        return azure(*args)

    monkeypatch.setattr(operations, "az", activation_azure)
    directory = run("activate", document, candidate["digest"], 1 if activation_failure else 0)
    monkeypatch.setattr(operations, "az", azure)
    if activation_failure:
        assert fault_triggered
        evidence = json.loads((directory / "evidence-apply.json").read_text())
        assert evidence["containment"] == (
            "UNCONFIRMED_REQUIRES_OPERATOR" if activation_failure == "containment" else "TRAFFIC_CLOSED"
        )
        if activation_failure != "containment":
            assert all(operations.environment(azure.current)[key] == value for key, value in operations.STOP.items())
            assert sum(value["properties"]["active"] for value in azure.revisions) == 1
    else:
        assert all(
            operations.environment(azure.current)[key] == "true"
            for key in operations.TRAFFIC
            if key != "IdentityVerification__WhatsApp__Enabled"
        )
        assert operations.environment(azure.current)["IdentityVerification__WhatsApp__Enabled"] == "false"
        assert operations.environment(azure.current)["WhatsApp__TemplateProjections__0__Body"] == "Hello {{1}}"
    start = len(azure.calls)
    run("stop")
    assert not any(command[:2] == ("storage", "blob") for command in azure.calls[start:])
    assert all(operations.environment(azure.current)[key] == value for key, value in operations.STOP.items())
    assert {
        key: value
        for key, value in operations.environment(azure.current).items()
        if key.startswith("WhatsAppCapability__Authority__")
    } == {
        "WhatsAppCapability__Authority__AllowRegistrationVerification": "false",
        "WhatsAppCapability__Authority__AllowProvisionalOnboarding": "false",
        "WhatsAppCapability__Authority__AllowPublicAdmission": "false",
    }
    assert sum(revision["properties"]["replicas"] for revision in azure.revisions) == 1
    assert {"name": "Database", "secretRef": "existing-secret"} in azure.current["properties"]["template"]["containers"][0]["env"]
    if not activation_failure:
        renewed = assembly_profile()
        renewed["authority"].update(ActivationReference="FA:renewed", ExternalTrafficReference="FA:renewed-traffic")
        assembled = run("assemble", json.dumps(renewed).encode(), reference="123-2")
        candidate = json.loads((assembled / "evidence-apply.json").read_text())["candidate"]
        run("activate", b'{"candidate_reference":"123-2"}', candidate["digest"])
        assert all(
            operations.environment(azure.current)[key] == "true"
            for key in operations.TRAFFIC
            if key != "IdentityVerification__WhatsApp__Enabled"
        )
        assert operations.environment(azure.current)["IdentityVerification__WhatsApp__Enabled"] == "false"
        run("stop")
    run("cleanup-intake")
    assert not azure.intake_active and not azure.intake_grants and len(azure.roles) == 4
    directory = tmp_path / "terraform"
    directory.mkdir()
    operations.private_json(directory / "workload.auto.tfvars.json", config)
    imports = []
    monkeypatch.setattr(operations, "terraform", lambda *args: "" if args[-1] == "list" else imports.append(args))
    operations.adopt(directory)
    assert len(imports) == 5
    assert len(requests) == 5


def registered_azure(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    azure = SimulatedAzure()
    azure.stored["whatsapp_provider"] = configuration()["whatsapp_provider"]
    provider = operations.deployment(azure.stored, azure.current)["whatsapp_provider"]
    azure.current["properties"]["template"]["containers"][0]["env"].extend(
        {"name": key, "value": value} for key, value in operations.registration_settings(provider, "client").items()
    )
    monkeypatch.setattr(operations, "datetime", Clock)
    monkeypatch.setattr(operations, "az", azure)
    return azure


@pytest.mark.parametrize("reference", ["", "../123-1", "123-1/extra", "01-1", "1-0", 1, None, {}, []])
def test_candidate_reference_is_closed_to_one_exact_private_run(reference):
    with pytest.raises(ValueError, match="exact operation run"):
        operations.candidate_blob(reference)


@pytest.mark.parametrize("change", ["active", "approval", "missing", "unknown", "duplicate"])
def test_assembly_denials_have_no_cloud_writes(monkeypatch, tmp_path, change):
    azure = registered_azure(monkeypatch)
    profile, approved = assembly_profile(), ""
    if change == "active":
        azure.current["properties"]["template"]["containers"][0]["env"].append(
            {"name": "WhatsApp__DispatchEnabled", "value": "true"}
        )
    elif change == "approval":
        approved = "sha256:" + "a" * 64
    elif change == "missing":
        del profile["prerequisites"]["qualification"]
    elif change == "unknown":
        profile["access_token"] = "PRIVATE-CANARY"
    raw = json.dumps(profile).encode()
    if change == "duplicate":
        raw = raw[:-1] + b', "authority": {}}'
    with pytest.raises(ValueError):
        operations.prepare(tmp_path, "assemble", raw, approved)
    assert not azure.candidates
    assert not any(command[:3] == ("storage", "blob", "upload") for command in azure.calls)
    assert not any(command[:2] == ("containerapp", "update") for command in azure.calls)


@pytest.mark.parametrize("change", ["image", "identity", "source", "runtime", "metadata", "candidate", "profile", "expiry"])
def test_assembly_revalidates_current_state_and_stored_bytes_before_review_evidence(monkeypatch, tmp_path, change):
    azure = registered_azure(monkeypatch)
    operations.prepare(tmp_path, "assemble", json.dumps(assembly_profile()).encode(), "")
    operations.persist(tmp_path, "123-1")
    original = deepcopy(azure.stored), deepcopy(azure.current), deepcopy(azure.roles)
    real_az = azure

    def changed(*args):
        if change == "identity" and args[:2] == ("identity", "show"):
            return {"clientId": "client", "principalId": "other"}
        result = real_az(*args)
        if change == "metadata" and args[:2] == ("rest", "--method"):
            result["value"][0]["attributes"]["enabled"] = False
        return result

    monkeypatch.setattr(operations, "az", changed)
    if change == "image":
        azure.current["properties"]["template"]["containers"][0]["image"] = IMAGE.replace("a" * 64, "c" * 64)
    elif change == "source":
        azure.stored["unrelated"] = "changed"
    elif change == "runtime":
        azure.current["properties"]["template"]["containers"][0]["env"].append(
            {"name": "WhatsAppProvider__BindingVersion", "value": "wrong"}
        )
    elif change == "candidate":
        azure.candidates[operations.candidate_blob("123-1")] += b" "
    elif change == "profile":
        profile = assembly_profile()
        profile["authority"]["MaximumMessages"] = 6
        (tmp_path / "document.raw").write_text(json.dumps(profile))
    elif change == "expiry":

        class Expired(datetime):
            @classmethod
            def now(cls, tz=None):
                return NOW.replace(hour=13)

        monkeypatch.setattr(operations, "datetime", Expired)
    start = len(azure.calls)
    with pytest.raises((ValueError, RuntimeError)):
        operations.apply_settings(tmp_path)
    assert not any(command[:3] == ("storage", "blob", "upload") for command in azure.calls[start:])
    assert not any(command[:2] == ("containerapp", "update") for command in azure.calls)
    assert azure.roles == original[2]


def test_candidates_are_create_only_and_private_and_do_not_export_input_profile(monkeypatch, tmp_path):
    import sys

    azure = registered_azure(monkeypatch)
    monkeypatch.setenv("PROVIDER_DOCUMENT", json.dumps(assembly_profile()).replace("Hello {{1}}", "PRIVATE-CANARY"))
    for phase in ("prepare", "persist", "apply"):
        monkeypatch.setattr(
            sys,
            "argv",
            ["operation", phase, "--operation", "assemble", "--directory", str(tmp_path), "--run", "123-1"],
        )
        assert operations.main() == 0
    evidence = (tmp_path / "evidence-apply.json").read_text()
    assert "PRIVATE-CANARY" not in evidence
    assert "TenantId" not in evidence and "binding_digests" not in evidence and "prerequisites" not in evidence
    assert '"approval_verified": false' in evidence
    for name in ("activation.bundle.json", "candidate.verified.json", "candidate.reference.json", "document.raw"):
        assert (tmp_path / name).stat().st_mode & 0o777 == 0o600
    second = tmp_path / "retry"
    second.mkdir()
    operations.prepare(second, "assemble", json.dumps(assembly_profile()).encode(), "")
    with pytest.raises(RuntimeError, match="already exists"):
        operations.persist(second, "123-1")
    assert len(azure.candidates) == 1


@pytest.mark.parametrize("change", ["missing_approval", "wrong_digest", "changed_bytes", "expired", "image"])
def test_candidate_activation_requires_independent_exact_current_approval(monkeypatch, tmp_path, change):
    azure = registered_azure(monkeypatch)
    assembly = tmp_path / "assembly"
    assembly.mkdir()
    operations.prepare(assembly, "assemble", json.dumps(assembly_profile()).encode(), "")
    operations.persist(assembly, "123-1")
    raw = azure.candidates[operations.candidate_blob("123-1")]
    digest = "sha256:" + hashlib.sha256(raw).hexdigest()
    if change == "missing_approval":
        digest = ""
    elif change == "wrong_digest":
        digest = "sha256:" + "f" * 64
    elif change == "changed_bytes":
        azure.candidates[operations.candidate_blob("123-1")] += b"\n"
    elif change == "expired":

        class Expired(datetime):
            @classmethod
            def now(cls, tz=None):
                return NOW.replace(hour=13)

        monkeypatch.setattr(operations, "datetime", Expired)
    else:
        azure.current["properties"]["template"]["containers"][0]["image"] = IMAGE.replace("a" * 64, "f" * 64)
    activation = tmp_path / "activation"
    activation.mkdir()
    start = len(azure.calls)
    with pytest.raises(ValueError):
        operations.prepare(activation, "activate", b'{"candidate_reference":"123-1"}', digest)
    assert not any(command[:3] == ("storage", "blob", "upload") for command in azure.calls[start:])
    assert not any(command[:2] == ("containerapp", "update") for command in azure.calls)


def test_assembly_is_admitted_by_both_workflow_guards_without_changing_database_routing():
    wrapper = (ROOT / ".github/workflows/deploy.yaml").read_text()
    workflow = (ROOT / ".github/workflows/environment-deployment.yaml").read_text()
    assert "options: [none, register, assemble, activate, stop, status, cleanup-intake]" in wrapper
    assert "register|assemble|activate|stop|status|cleanup-intake)" in wrapper
    assert 'case "$OPERATION" in register|assemble|activate|stop|status|cleanup-intake)' in workflow
    jobs = yaml.safe_load(workflow)["jobs"]
    assert jobs["terraform"]["if"] == "inputs.provider_operation == 'none'"
    assert (
        jobs["provider-operation"]["if"]
        == "inputs.provider_operation != 'none' && inputs.provider_operation != 'whatsapp-activation'"
    )
    assert jobs["provider-operation"]["environment"] == "demo"
    assert "provider-operation" in jobs["cleanup-private"]["needs"]
    artifact = next(
        step for step in jobs["provider-operation"]["steps"] if step.get("name") == "Retain redacted provider evidence only"
    )
    assert artifact["with"]["path"].endswith("/evidence-*.json")
    assert "activation.bundle.json" not in artifact["with"]["path"]


def test_failure_evidence_records_only_source_location_not_private_missing_key(monkeypatch, tmp_path):
    import sys

    def failed(*args):
        raise KeyError("PRIVATE_INPUT_MUST_NOT_BE_EXPORTED")

    monkeypatch.setattr(operations, "prepare", failed)
    monkeypatch.setattr(
        sys, "argv", ["operation", "prepare", "--operation", "register", "--directory", str(tmp_path), "--run", "123-1"]
    )
    assert operations.main() == 1
    text = (tmp_path / "evidence-prepare.json").read_text()
    evidence = json.loads(text)
    assert evidence["failure_location"]["file"] == "wc133_whatsapp_operations.py"
    assert evidence["failure_location"]["function"] == "main"
    assert "PRIVATE_INPUT" not in text and "reason" not in evidence
