#!/usr/bin/env python3
"""Start/stop existing Demo Container Apps without deploying or touching databases."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from collections.abc import Callable

from goal006_activation_readiness import _run_az, observe_revision
from goal006_image_mirror import LOGIN_SERVER, parse_source, target_reference

ROOT = Path(__file__).resolve().parents[1]
SUBSCRIPTION = "2ed11839-6a0f-4eaa-bd94-44ca96ff5d84"
API_VERSION = "2025-01-01"
START_ORDER = (
    "pgbouncer",
    "auth-redis",
    "keycloak",
    "identity-edge",
    "temporal",
    "constitutional-engine",
    "business-platform",
    "billing-engine",
    "ai-runtime",
    "professional-runtime",
    "dma",
    "web",
)
RESET_COMPONENTS = tuple(member for member in START_ORDER if member not in {"auth-redis", "identity-edge"})
# Each group is started first and verified second; a group only starts after the previous one is verified.
START_GROUPS = (
    ("pgbouncer", "auth-redis"),
    ("keycloak", "temporal", "constitutional-engine"),
    ("identity-edge", "business-platform", "billing-engine", "ai-runtime", "professional-runtime", "dma"),
    ("web",),
)
assert sorted(member for group in START_GROUPS for member in group) == sorted(START_ORDER)
IMAGE_SOURCES = ("azure", "github")
# The WC-127 mirrored release members (workload module release_members); each runs one container named like the app.
MIRRORED_MEMBERS = (
    "constitutional-engine",
    "business-platform",
    "professional-runtime",
    "ai-runtime",
    "web",
    "billing-engine",
    "dma",
)
GHCR_HOST = "ghcr.io"
GHCR_NOTE = "Mirrored apps keep their GHCR image until the next Start with image_source=azure or the next deployment."


def registry_login_server(environment: str) -> str:
    config = json.loads((ROOT / "infrastructure/image-registry/acr-mirrors.json").read_text(encoding="utf-8"))
    login_server = config["environments"][environment]["login_server"]
    server = LOGIN_SERVER.fullmatch(login_server)
    if server is None or server["environment"] != environment:
        raise ValueError(f"{environment} mirror login server is not that environment's WAOOAW ACR")
    return login_server


def canonical_reference(image: str, login_server: str) -> str:
    """Return the GHCR reference for a mirrored image already homed in GHCR or the environment ACR."""
    if image.startswith(f"{GHCR_HOST}/"):
        reference = image
    elif image.startswith(f"{login_server}/"):
        reference = f"{GHCR_HOST}/{image[len(login_server) + 1 :]}"
    else:
        raise ValueError(f"image is neither in GHCR nor in {login_server}: {image}")
    parse_source(reference)
    return reference


def container_image(app: dict[str, Any], member: str) -> str | None:
    for container in app["properties"]["template"].get("containers", []):
        if container.get("name") == member:
            return container.get("image")
    return None


def plan_images(
    inventory: list[dict[str, Any]], environment: str, source: str, login_server: str
) -> tuple[dict[str, str], dict[str, str]]:
    """Return {app: desired image} for apps that must change and {app: digest} for the evidence.

    An app already on the requested host is left alone. The digest is never changed: the target is rebuilt from
    the deployed repository and digest, and refused when the two digests differ.
    """
    by_name = {app["name"]: app for app in inventory}
    changes: dict[str, str] = {}
    digests: dict[str, str] = {}
    for member in MIRRORED_MEMBERS:
        name = f"ca-{environment}-{member}"
        current = container_image(by_name[name], member)
        try:
            reference = canonical_reference(current or "", login_server)
        except ValueError:
            if source == "github":
                raise ValueError(f"{name}: cannot move to GHCR, deployed image is not an immutable mirrored digest") from None
            continue
        digest = parse_source(reference)[1]
        digests[name] = digest
        desired = reference if source == "github" else target_reference(login_server, reference)
        if desired != current:
            changes[name] = desired
    return changes, digests


def retained_configuration(app: dict[str, Any], member: str | None = None) -> str:
    """Hash template and configuration; with a member, ignore only the host of that container's image."""
    properties = copy.deepcopy(app["properties"])
    if member is not None:
        for container in properties["template"].get("containers", []):
            if container.get("name") == member and "@" in container.get("image", ""):
                container["image"] = "@" + container["image"].rsplit("@", 1)[1]
    retained = {"template": properties["template"], "configuration": properties["configuration"]}
    return hashlib.sha256(json.dumps(retained, sort_keys=True).encode()).hexdigest()


def fingerprint(app: dict[str, Any], revisions: list[dict[str, Any]]) -> str:
    properties = app["properties"]
    retained = {
        "template": properties["template"],
        "configuration": properties["configuration"],
        "revisions": sorted((r["name"], r["properties"]["active"]) for r in revisions),
    }
    return hashlib.sha256(json.dumps(retained, sort_keys=True).encode()).hexdigest()


def execute(
    environment: str,
    action: str,
    *,
    run_az: Callable[[list[str]], Any] = _run_az,
    timeout: int = 600,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    evidence: dict[str, Any] | None = None,
    component: str | None = None,
    image_source: str = "azure",
) -> dict[str, Any]:
    if environment != "demo" or action not in {"Start", "Stop"}:
        raise ValueError("Only Demo Start/Stop is enabled; UAT is excluded by Founder decision")
    if image_source not in IMAGE_SOURCES:
        raise ValueError("image_source must be azure or github")
    if component is not None and (component not in {"temporal", "database-reset"} or action != "Stop"):
        raise ValueError("Scoped lifecycle operations only permit stopping Demo reset consumers")
    operation_deadline = clock() + 1800
    result = evidence if evidence is not None else {}
    result.update(schema="waooaw.application-lifecycle/v1", environment=environment, action=action, status="failed", apps=[])
    group = f"waooaw-{environment}-rg"
    members = list(RESET_COMPONENTS) if component == "database-reset" else [component] if component else list(START_ORDER)
    expected = {f"ca-{environment}-{member}" for member in members}
    inventory = run_az(["containerapp", "list", "--resource-group", group])
    if component:
        inventory = [app for app in inventory if app["name"] in expected]
        result["component"] = component
        if not inventory:
            result.update(status="passed", disposition="not-provisioned")
            return result
        if component == "database-reset":
            members = [member for member in members if f"ca-{environment}-{member}" in {app["name"] for app in inventory}]
            expected = {f"ca-{environment}-{member}" for member in members}
    found = {app["name"] for app in inventory}
    if found != expected:
        raise ValueError(f"App inventory mismatch: missing={sorted(expected - found)} unexpected={sorted(found - expected)}")
    snapshots = {}
    for app in inventory:
        name = app["name"]
        containers = app["properties"]["template"].get("containers", [])
        if any("postgres" in (container["name"] + " " + container.get("image", "")).lower() for container in containers):
            raise ValueError(f"{name}: embedded PostgreSQL would violate database exclusion")
        revisions = run_az(["containerapp", "revision", "list", "-g", group, "-n", name, "--all"])
        if app["properties"].get("runningStatus") not in {"Running", "Stopped"}:
            raise ValueError(f"{name}: application is not in a settled Running/Stopped state")
        snapshots[name] = fingerprint(app, revisions)
    if action == "Start":
        return _start_groups(
            environment,
            group,
            inventory,
            snapshots,
            result,
            source=image_source,
            run_az=run_az,
            timeout=timeout,
            operation_deadline=operation_deadline,
            clock=clock,
            sleep=sleep,
        )
    members.reverse()
    for member in members:
        name = f"ca-{environment}-{member}"
        args = ["-g", group, "-n", name]
        app = run_az(["containerapp", "show", *args])
        revisions = run_az(["containerapp", "revision", "list", *args, "--all"])
        if fingerprint(app, revisions) != snapshots[name]:
            raise ValueError(f"{name}: deployment/configuration changed during lifecycle operation")
        target = "Stopped"
        entry = {"app": name, "target": target, "status": "pending", "configuration_digest": snapshots[name]}
        result["apps"].append(entry)
        if app["properties"]["runningStatus"] != target:
            run_az(_power_request(group, name, "stop"))
        deadline = min(clock() + timeout, operation_deadline)
        while True:
            observed = run_az(["containerapp", "show", *args])
            revisions = run_az(["containerapp", "revision", "list", *args, "--all"])
            if fingerprint(observed, revisions) != snapshots[name]:
                raise ValueError(f"{name}: lifecycle operation changed revision/configuration identity")
            properties = observed["properties"]
            if properties.get("provisioningState") == "Failed":
                raise RuntimeError(f"{name}: Azure provisioning failed")
            settled = properties.get("runningStatus") == target
            settled = settled and all(r["properties"].get("replicas") == 0 for r in revisions)
            if settled:
                entry["status"] = "passed"
                break
            if clock() >= deadline:
                raise RuntimeError(f"{name}: timed out waiting for {target} and revision verification")
            sleep(5)
    result["status"] = "passed"
    return result


def _power_request(group: str, name: str, operation: str) -> list[str]:
    resource = f"/subscriptions/{SUBSCRIPTION}/resourceGroups/{group}/providers/Microsoft.App/containerApps/{name}"
    return [
        "rest",
        "--method",
        "post",
        "--url",
        f"https://management.azure.com{resource}/{operation}?api-version={API_VERSION}",
    ]


def _start_groups(
    environment: str,
    group: str,
    inventory: list[dict[str, Any]],
    snapshots: dict[str, str],
    result: dict[str, Any],
    *,
    source: str,
    run_az: Callable[[list[str]], Any],
    timeout: int,
    operation_deadline: float,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    login_server = registry_login_server(environment)
    changes, digests = plan_images(inventory, environment, source, login_server)
    result.update(image_source=source, image_registry=login_server, image_digests=digests, groups=[])
    if source == "github":
        result["image_note"] = GHCR_NOTE
    entries: dict[str, dict[str, Any]] = {}
    baseline: dict[str, tuple[str, Any]] = {}

    def begin(member: str) -> None:
        name = f"ca-{environment}-{member}"
        args = ["-g", group, "-n", name]
        app = run_az(["containerapp", "show", *args])
        revisions = run_az(["containerapp", "revision", "list", *args, "--all"])
        if fingerprint(app, revisions) != snapshots[name]:
            raise ValueError(f"{name}: deployment/configuration changed during lifecycle operation")
        entry = entries[name]
        previous = app
        if name in changes:
            before = container_image(app, member)
            run_az(["containerapp", "update", *args, "--container-name", member, "--image", changes[name]])
            app = run_az(["containerapp", "show", *args])
            revisions = run_az(["containerapp", "revision", "list", *args, "--all"])
            after = container_image(app, member)
            if after != changes[name] or parse_source(canonical_reference(after, login_server))[1] != digests[name]:
                raise ValueError(f"{name}: image update changed the digest or did not apply the requested host")
            if retained_configuration(app, member) != retained_configuration(previous, member):
                raise ValueError(f"{name}: image update changed more than the registry host")
            snapshots[name] = fingerprint(app, revisions)
            entry.update(image_before=before, image_after=after)
        baseline[name] = (retained_configuration(app), app["properties"].get("latestRevisionName"))
        if app["properties"]["runningStatus"] != "Running":
            run_az(_power_request(group, name, "start"))

    def verify(member: str) -> bool:
        name = f"ca-{environment}-{member}"
        args = ["-g", group, "-n", name]
        observed = run_az(["containerapp", "show", *args])
        properties = observed["properties"]
        if (retained_configuration(observed), properties.get("latestRevisionName")) != baseline[name]:
            raise ValueError(f"{name}: lifecycle operation changed revision/configuration identity")
        if properties.get("provisioningState") == "Failed":
            raise RuntimeError(f"{name}: Azure provisioning failed")
        if properties.get("runningStatus") != "Running" or properties.get("latestReadyRevisionName") != properties.get(
            "latestRevisionName"
        ):
            return False
        revisions = run_az(["containerapp", "revision", "list", *args, "--all"])
        if fingerprint(observed, revisions) != snapshots[name]:
            raise ValueError(f"{name}: lifecycle operation changed revision/configuration identity")
        if not observe_revision(group, name, run_az)["ready"]:
            return False
        entries[name]["status"] = "passed"
        return True

    for number, members in enumerate(START_GROUPS, start=1):
        record: dict[str, Any] = {"group": number, "apps": [f"ca-{environment}-{m}" for m in members], "status": "pending"}
        result["groups"].append(record)
        started = clock()
        try:
            for member in members:
                name = f"ca-{environment}-{member}"
                entries[name] = {
                    "app": name,
                    "target": "Running",
                    "status": "pending",
                    "configuration_digest": snapshots[name],
                    "image_digest": digests.get(name),
                }
                result["apps"].append(entries[name])
            with ThreadPoolExecutor(max_workers=len(members)) as pool:
                list(pool.map(begin, members))
            record["start_seconds"] = round(clock() - started, 1)
            deadline = min(clock() + timeout, operation_deadline)
            pending = list(members)
            while True:
                pending = [member for member in pending if not verify(member)]
                if not pending:
                    break
                if clock() >= deadline:
                    raise RuntimeError(f"ca-{environment}-{pending[0]}: timed out waiting for Running and revision verification")
                sleep(5)
            record["status"] = "passed"
        finally:
            record["seconds"] = round(clock() - started, 1)
    result["status"] = "passed"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", choices=("demo",), required=True)
    parser.add_argument("--action", choices=("Start", "Stop"), required=True)
    parser.add_argument(
        "--component", choices=("temporal", "database-reset"), help="Stop Demo consumers before reset/qualification"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--image-source",
        choices=IMAGE_SOURCES,
        default="azure",
        help="Start only: azure keeps the mirrored ACR images, github points the 7 mirrored apps at GHCR (Stop ignores it)",
    )
    args = parser.parse_args()
    result: dict[str, Any] = {}
    try:
        execute(args.environment, args.action, evidence=result, component=args.component, image_source=args.image_source)
    except (ValueError, KeyError, TypeError, RuntimeError) as error:
        result.update(status="failed", error=str(error))
        print(f"::error::Application lifecycle failed: {error}", file=sys.stderr)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
