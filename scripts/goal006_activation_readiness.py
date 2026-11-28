#!/usr/bin/env python3
"""Fail closed when an applied Container Apps revision never becomes ready.

``terraform apply`` returns as soon as Azure accepts a new revision; it does not wait for the
replicas to pass their probes. Run 39428513813 therefore reported a successful WC-124 activation
while the latest revisions of web, business-platform, billing-engine and temporal were all
``ActivationFailed`` and traffic stayed on the previous ready revisions. This gate polls every
Container App of the environment until its latest revision is ``Running``/``Healthy`` (or the
bounded wait expires), writes the observed state as evidence, and exits non-zero on any
revision that is not ready.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

# Each ``az`` call costs about two seconds, almost all of it CLI start-up, so inspecting ten apps one
# by one took longer than the revisions took to become ready. The calls are read-only (or an
# idempotent start of one app), so they are issued concurrently.
MAX_PARALLEL_AZ = 8


def parallel_map[T, R](function: Callable[[T], R], items: Iterable[T], workers: int = MAX_PARALLEL_AZ) -> list[R]:
    """Apply ``function`` to every item, preserving order; the first failure in item order is raised."""
    values = list(items)
    if len(values) < 2 or workers < 2:
        return [function(value) for value in values]
    with ThreadPoolExecutor(max_workers=min(workers, len(values))) as pool:
        return list(pool.map(function, values))


SCHEMA = "waooaw.wc124-activation-readiness/v2"
# Running states Azure reports for a revision that is no longer converging.
TERMINAL_FAILURE_STATES = {"ActivationFailed", "Failed", "Degraded", "Deprovisioned"}
RUNTIME_DEPENDENCY_APPS = {"auth-redis", "identity-edge", "keycloak", "pgbouncer"}


# A revision whose image was pulled but whose container was never created after this long is stuck on
# the Azure node (run 46148903315, WC179-R010); every healthy app went from pulled to started in 1 to 6 s.
STUCK_START_SECONDS = 180
SYSTEM_LOG_TAIL = 100
EVENT_LIMIT = 10
KNOWN_EVENT_REASONS = ("PulledImage", "PullingImage", "ContainerCreated", "ContainerStarted", "ContainerTerminated")


def _require_same_environment(resource_group: str, environment: str, app: str) -> None:
    if (
        environment not in {"demo", "uat"}
        or resource_group != f"waooaw-{environment}-rg"
        or not app.startswith(f"ca-{environment}-")
    ):
        raise ValueError("Deployment resume is restricted to the same-environment Demo/UAT resource group")


def activate_inactive_revision(
    resource_group: str, environment: str, app: str, revision: Any, run_az: Callable[[list[str]], Any]
) -> None:
    """Activate a latest revision that is inactive (WC179-R011): Terraform has nothing to replace it with."""
    _require_same_environment(resource_group, environment, app)
    if not isinstance(revision, str) or not revision.startswith(f"{app}--"):
        raise ValueError(f"{app}: revision {revision!r} does not belong to the app")
    run_az(["containerapp", "revision", "activate", "--resource-group", resource_group, "--name", app, "--revision", revision])


def restart_stuck_revision(
    resource_group: str, environment: str, app: str, revision: Any, run_az: Callable[[list[str]], Any]
) -> None:
    """Restart one revision whose container was never created (WC179-R010)."""
    _require_same_environment(resource_group, environment, app)
    if not isinstance(revision, str) or not revision.startswith(f"{app}--"):
        raise ValueError(f"{app}: revision {revision!r} does not belong to the app")
    run_az(["containerapp", "revision", "restart", "--resource-group", resource_group, "--name", app, "--revision", revision])


def resume_stopped_app(resource_group: str, environment: str, app: str, run_az: Callable[[list[str]], Any]) -> bool:
    _require_same_environment(resource_group, environment, app)
    shown = run_az(
        [
            "containerapp",
            "show",
            "--resource-group",
            resource_group,
            "--name",
            app,
            "--query",
            "{id:id,status:properties.runningStatus}",
        ]
    )
    expected_id = (
        rf"/subscriptions/[0-9a-f-]{{36}}/resourceGroups/{re.escape(resource_group)}"
        rf"/providers/Microsoft[.]App/containerApps/{re.escape(app)}"
    )
    if (
        not isinstance(shown, dict)
        or not isinstance(shown.get("id"), str)
        or not re.fullmatch(expected_id, shown["id"], re.IGNORECASE)
    ):
        raise ValueError(f"{app}: Azure returned an unexpected resource ID")
    status = shown.get("status")
    if status == "Running":
        return False
    if status != "Stopped":
        raise RuntimeError(f"{app}: cannot resume unexpected runningStatus={status}")
    run_az(["rest", "--method", "post", "--url", f"{shown['id']}/start?api-version=2025-01-01"])
    return True


def _run_az(args: list[str]) -> Any:
    completed = subprocess.run(  # noqa: S603
        ["az", *args, "--output", "json"],  # noqa: S607
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        # Surface the CLI's own message; a bare CalledProcessError hid a usage error in run 39548319770.
        raise RuntimeError(f"az {' '.join(args[:3])} failed ({completed.returncode}): {completed.stderr.strip()}")
    try:
        return json.loads(completed.stdout or "null")
    except json.JSONDecodeError:
        # `az containerapp logs show` prints one JSON object per line instead of one document.
        return [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]


def list_container_apps(resource_group: str, environment: str, run_az: Callable[[list[str]], Any] | None = None) -> list[str]:
    run_az = run_az or _run_az
    apps = run_az(["containerapp", "list", "--resource-group", resource_group, "--query", "[].name"]) or []
    prefix = f"ca-{environment}-"
    return sorted(name for name in apps if isinstance(name, str) and name.startswith(prefix))


def observe_revision(
    resource_group: str,
    app: str,
    run_az: Callable[[list[str]], Any] | None = None,
    *,
    require_replica: bool | None = None,
) -> dict[str, Any]:
    run_az = run_az or _run_az
    shown = (
        run_az(
            [
                "containerapp",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app,
                "--query",
                "properties.{latest: latestRevisionName, ready: latestReadyRevisionName, status: runningStatus}",
            ]
        )
        or {}
    )
    latest = shown.get("latest")
    observation: dict[str, Any] = {
        "app": app,
        "latest_revision": latest,
        "latest_ready_revision": shown.get("ready"),
        "running_status": shown.get("status"),
        "active": None,
    }
    if not latest:
        observation.update(
            {"running_state": None, "health_state": None, "replicas": None, "ready": False, "reason": "no latest revision"}
        )
        return observation
    revision = (
        run_az(
            [
                "containerapp",
                "revision",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app,
                "--revision",
                latest,
                "--query",
                "properties.{running: runningState, health: healthState, replicas: replicas, active: active}",
            ]
        )
        or {}
    )
    running = revision.get("running")
    health = revision.get("health")
    # Mirror scripts/goal006_verify_deployment.sh: a min_replicas=0 app (Demo ce, pr, ai-runtime,
    # billing-engine, dma) idles as ScaledToZero and is still Healthy once Azure promoted it to
    # latestReadyRevisionName; only Temporal must hold a replica.
    settled = running in {"Running", "RunningAtMaxScale"} or (running == "ScaledToZero" and not app.endswith("-temporal"))
    replicas = revision.get("replicas")
    if require_replica is None:
        require_replica = app.endswith("-temporal")
    replica_ready = not require_replica or (type(replicas) is int and replicas >= 1)
    ready = (
        shown.get("status") == "Running"
        and revision.get("active") is True
        and settled
        and replica_ready
        and health == "Healthy"
        and shown.get("ready") == latest
    )
    observation.update(
        {
            "running_state": running,
            "health_state": health,
            "replicas": replicas,
            "active": revision.get("active"),
            "ready": ready,
        }
    )
    if not ready:
        observation["reason"] = (
            f"runningState={running} healthState={health} active={revision.get('active')} "
            f"replicas={replicas} latestReady={shown.get('ready')} runningStatus={shown.get('status')}"
        )
    return observation


def _state_text(item: dict[str, Any]) -> str:
    return ": ".join(str(item[key]) for key in ("runningState", "runningStateDetails") if item.get(key))


def _replica_states(rows: Any) -> list[dict[str, str]]:
    states: list[dict[str, str]] = []
    for row in rows if isinstance(rows, list) else []:
        properties = row.get("properties") if isinstance(row, dict) else None
        if not isinstance(properties, dict):
            continue
        parts = [_state_text(properties)]
        containers = properties.get("containers")
        for container in containers if isinstance(containers, list) else []:
            if isinstance(container, dict):
                parts.append(f"container {container.get('name')}: {_state_text(container)}")
        states.append({"name": str(row.get("name")), "state": "; ".join(part for part in parts if part)})
    return states


def _revision_events(rows: Any, revision: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for row in rows if isinstance(rows, list) else []:
        record = dict(row) if isinstance(row, dict) else {}
        raw = record.get("Log")
        if isinstance(raw, str):
            try:
                parsed = json.loads(raw)
            except ValueError:
                parsed = None
            record.update(parsed if isinstance(parsed, dict) else {"Msg": raw})
        text = json.dumps(record, default=str)
        if revision not in text:
            continue
        reason = record.get("Reason") or next((known for known in KNOWN_EVENT_REASONS if known in text), None)
        events.append({"time": record.get("TimeStamp"), "reason": reason, "message": record.get("Msg")})
    return events


def inspect_revision(resource_group: str, app: str, revision: str, run_az: Callable[[list[str]], Any]) -> dict[str, Any]:
    """Read replica state and the revision's system events; never raises on an unreadable source."""
    unavailable: list[str] = []

    def read(label: str, args: list[str]) -> Any:
        try:
            return run_az(args)
        except (RuntimeError, ValueError) as error:
            unavailable.append(f"{label}: {error}")
            return None

    replicas = _replica_states(
        read(
            "replica list",
            ["containerapp", "replica", "list", "--resource-group", resource_group, "--name", app, "--revision", revision],
        )
    )
    events = _revision_events(
        read(
            "system log",
            [
                "containerapp",
                "logs",
                "show",
                "--resource-group",
                resource_group,
                "--name",
                app,
                "--type",
                "system",
                "--tail",
                str(SYSTEM_LOG_TAIL),
                "--format",
                "json",
            ],
        ),
        revision,
    )
    reasons = {event["reason"] for event in events}
    pulling = any("PullingImage" in replica["state"] for replica in replicas)
    pulled_without_container = "PulledImage" in reasons and "ContainerCreated" not in reasons
    return {
        "replicas": replicas,
        "events": events[-EVENT_LIMIT:],
        "stuck_before_container": pulling or pulled_without_container,
        "unavailable": unavailable,
    }


def _log_inspection(app: str, observation: dict[str, Any], inspection: dict[str, Any], log: Callable[[str], None]) -> None:
    log(
        f"{app}: DIAGNOSTICS revision={observation.get('latest_revision')} active={observation.get('active')} "
        f"runningStatus={observation.get('running_status')} runningState={observation.get('running_state')}"
    )
    for replica in inspection["replicas"]:
        log(f"{app}:   replica {replica['name']}: {replica['state']}")
    if not inspection["replicas"]:
        log(f"{app}:   no replica reported")
    for event in inspection["events"]:
        log(f"{app}:   event {event['time']} {event['reason']}: {event['message']}")
    for problem in inspection["unavailable"]:
        log(f"{app}:   unavailable {problem}")


def _recover_apps(
    resource_group: str,
    environment: str,
    pending: set[str],
    observations: dict[str, dict[str, Any]],
    state: dict[str, Any],
    *,
    stuck_seconds: int,
    run_az: Callable[[list[str]], Any],
    now: float,
    log: Callable[[str], None],
) -> None:
    """Activate an inactive latest revision once; restart a never-created container once, then give up."""
    for app in sorted(pending):
        observation = observations[app]
        revision = observation.get("latest_revision")
        if not revision or observation.get("running_status") != "Running":
            continue
        if observation.get("active") is False:
            if revision not in state["activated"]:
                activate_inactive_revision(resource_group, environment, app, revision, run_az)
                state["activated"].add(revision)
                state["waiting_since"].pop(app, None)
                log(f"{app}: latest revision {revision} was inactive; requested revision activate")
            continue
        since_revision, since = state["waiting_since"].setdefault(app, (revision, now))
        if since_revision != revision:
            state["waiting_since"][app] = (revision, now)
            continue
        if now - since < stuck_seconds:
            continue
        inspection = inspect_revision(resource_group, app, revision, run_az)
        if not inspection["stuck_before_container"]:
            continue
        if revision not in state["restarted"]:
            restart_stuck_revision(resource_group, environment, app, revision, run_az)
            state["restarted"].add(revision)
            state["waiting_since"][app] = (revision, now)
            log(f"{app}: no container created for {revision} after {stuck_seconds}s; requested one revision restart")
            continue
        observation["reason"] = f"{observation.get('reason')}; container still not created after one restart"
        observation["diagnostics"] = inspection
        pending.discard(app)
        log(f"{app}: container still not created for {revision} after the restart; failing the gate")


def evaluate(
    resource_group: str,
    environment: str,
    *,
    timeout_seconds: int,
    interval_seconds: int,
    scope: str = "all",
    resume_stopped: bool = False,
    stuck_seconds: int = STUCK_START_SECONDS,
    run_az: Callable[[list[str]], Any] | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] = lambda message: print(message, file=sys.stderr),
) -> dict[str, Any]:
    run_az = run_az or _run_az
    available_apps = set(list_container_apps(resource_group, environment, run_az))
    if scope in {"dependencies", "migration"}:
        members = {"pgbouncer"} if scope == "migration" else RUNTIME_DEPENDENCY_APPS
        required_apps = {f"ca-{environment}-{name}" for name in members}
        if scope == "dependencies" and environment == "demo":
            required_apps.add("ca-demo-temporal")
        apps = sorted(required_apps)
        missing_apps = sorted(required_apps - available_apps)
    else:
        apps = sorted(available_apps)
        missing_apps = []
    if scope == "all" and not apps:
        raise SystemExit(f"No Container Apps named ca-{environment}-* in {resource_group}")
    deadline = clock() + timeout_seconds
    pending = set(apps) - set(missing_apps)
    resumed_apps = []
    if resume_stopped and not missing_apps:
        ordered = sorted(pending)
        started = parallel_map(lambda app: resume_stopped_app(resource_group, environment, app, run_az), ordered)
        for app, was_started in zip(ordered, started, strict=True):
            if was_started:
                resumed_apps.append(app)
                log(f"{app}: requested operational Start")
    observations: dict[str, dict[str, Any]] = {
        app: {
            "app": app,
            "latest_revision": None,
            "latest_ready_revision": None,
            "running_state": None,
            "health_state": None,
            "replicas": None,
            "ready": False,
            "reason": "required runtime dependency app is missing",
        }
        for app in missing_apps
    }
    attempts = 0
    recovery: dict[str, Any] = {"activated": set(), "restarted": set(), "waiting_since": {}}
    while True:
        attempts += 1
        observed = sorted(pending)
        results = parallel_map(
            lambda app: observe_revision(
                resource_group,
                app,
                run_az,
                require_replica=True if scope in {"dependencies", "migration"} else None,
            ),
            observed,
        )
        observations.update(zip(observed, results, strict=True))
        for app, observation in observations.items():
            # An inactive latest revision is not a failure while the gate may still activate it.
            awaiting_activation = (
                resume_stopped
                and observation.get("active") is False
                and observation.get("latest_revision") not in recovery["activated"]
            )
            terminal = observation.get("running_state") in TERMINAL_FAILURE_STATES and not awaiting_activation
            if observation["ready"] or terminal:
                pending.discard(app)
        for app in sorted(observations):
            observation = observations[app]
            log(
                f"{app}: latest={observation['latest_revision']} running={observation.get('running_state')} "
                f"health={observation.get('health_state')} replicas={observation.get('replicas')} "
                f"active={observation.get('active')} ready={observation['ready']}"
            )
        if resume_stopped and pending and clock() < deadline:
            _recover_apps(
                resource_group,
                environment,
                pending,
                observations,
                recovery,
                stuck_seconds=stuck_seconds,
                run_az=run_az,
                now=clock(),
                log=log,
            )
        if not pending or clock() >= deadline:
            break
        sleep(interval_seconds)
    not_ready = sorted(app for app, observation in observations.items() if not observation["ready"])
    diagnosed = [app for app in not_ready if observations[app].get("latest_revision")]
    inspections = parallel_map(
        lambda app: (
            observations[app].get("diagnostics")
            or inspect_revision(resource_group, app, observations[app]["latest_revision"], run_az)
        ),
        diagnosed,
    )
    for app, inspection in zip(diagnosed, inspections, strict=True):
        observations[app]["diagnostics"] = inspection
        _log_inspection(app, observations[app], inspection, log)
    return {
        "schema": SCHEMA,
        "environment": environment,
        "resource_group": resource_group,
        "scope": scope,
        "resumed_apps": resumed_apps,
        "activated_revisions": sorted(recovery["activated"]),
        "restarted_revisions": sorted(recovery["restarted"]),
        "timeout_seconds": timeout_seconds,
        "attempts": attempts,
        "revisions": [observations[app] for app in apps],
        "not_ready": not_ready,
        "missing_apps": missing_apps,
        "status": "passed" if not not_ready else "failed",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resource-group", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--scope", choices=("all", "dependencies", "migration"), default="all")
    parser.add_argument("--resume-stopped", action="store_true", help="Start stopped Demo/UAT apps in the selected phase")
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--interval-seconds", type=int, default=15)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = evaluate(
            args.resource_group,
            args.environment,
            timeout_seconds=args.timeout_seconds,
            interval_seconds=args.interval_seconds,
            scope=args.scope,
            resume_stopped=args.resume_stopped,
        )
    except (RuntimeError, ValueError) as error:
        args.output.write_text(json.dumps({"schema": SCHEMA, "status": "failed", "error": str(error)}) + "\n", encoding="utf-8")
        print(f"::error::Container Apps readiness failed: {error}", file=sys.stderr)
        return 1
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if result["status"] != "passed":
        print(
            "::error::Latest Container Apps revisions are not ready: " + ", ".join(result["not_ready"]),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
