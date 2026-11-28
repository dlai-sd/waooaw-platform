"""WC-124 post-activation readiness gate (scripts/goal006_activation_readiness.py)."""

from __future__ import annotations

import importlib.util
import json
import runpy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "goal006_activation_readiness.py"
SPEC = importlib.util.spec_from_file_location("goal006_activation_readiness", SCRIPT)
readiness = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(readiness)


class FakeAzure:
    """Scripted `az` answers; revision states advance per show() call to model convergence."""

    def __init__(self, timeline: dict[str, list[dict]]):
        self.timeline = timeline
        self.calls: dict[str, int] = {app: 0 for app in timeline}

    def __call__(self, args):
        if args[:2] == ["containerapp", "list"]:
            return [*self.timeline, "ca-other-web"]
        # `az containerapp revision show` takes --name <app> --revision <revision>; run 39548319770
        # failed with exit 2 because the script passed a non-existent --app flag.
        assert "--app" not in args
        app = args[args.index("--name") + 1]
        if args[:3] == ["containerapp", "revision", "show"]:
            assert args[args.index("--revision") + 1] == self.timeline[app][min(self.calls[app], len(self.timeline[app]) - 1)]["latest"]
        states = self.timeline[app]
        state = states[min(self.calls[app], len(states) - 1)]
        if args[:2] == ["containerapp", "show"]:
            return {"latest": state["latest"], "ready": state.get("ready"), "status": state.get("status", "Running")}
        self.calls[app] += 1
        return {"running": state["running"], "health": state["health"], "replicas": state.get("replicas", 1),
                "active": state.get("active", True)}


def _clock():
    now = [0.0]

    def clock():
        return now[0]

    def sleep(seconds):
        now[0] += seconds

    return clock, sleep


@pytest.mark.parametrize("name", ["..", "%2e%2e", "unknown", "ca-demo-web"])
def test_emulator_start_only_mutates_preconfigured_app_paths(tmp_path, monkeypatch, name):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    emulator = runpy.run_path(str(ROOT / "tests/fixtures/goal006_azure_emulator.py"))
    handler = object.__new__(emulator["AzureHandler"])
    stopped = tmp_path / "stopped-ca-demo-web"
    resumed = tmp_path / "resumed-ca-demo-web.json"
    stopped.touch()
    handler.app_state_paths = {"ca-demo-web": (stopped, resumed)}
    handler.path = f"/subscriptions/local/providers/Microsoft.App/containerApps/{name}/start"
    responses = []
    handler.send_json = lambda status, payload: responses.append((status, payload))

    handler.do_POST()

    assert responses[0][0] == (200 if name == "ca-demo-web" else 404)
    assert stopped.exists() is (name != "ca-demo-web")
    assert resumed.exists() is (name == "ca-demo-web")
    assert {path.name for path in tmp_path.iterdir()} == (
        {"resumed-ca-demo-web.json"} if name == "ca-demo-web" else {"stopped-ca-demo-web"}
    )


def test_passes_once_every_latest_revision_is_running_and_healthy():
    azure = FakeAzure({
        "ca-demo-web": [
            {"latest": "ca-demo-web--r2", "ready": "ca-demo-web--r1", "running": "Processing", "health": "None"},
            {"latest": "ca-demo-web--r2", "ready": "ca-demo-web--r2", "running": "Running", "health": "Healthy"},
        ],
        "ca-demo-temporal": [
            {"latest": "ca-demo-temporal--r9", "ready": "ca-demo-temporal--r9", "running": "Running", "health": "Healthy"},
        ],
    })
    clock, sleep = _clock()
    result = readiness.evaluate("rg", "demo", timeout_seconds=120, interval_seconds=15,
                                run_az=azure, clock=clock, sleep=sleep, log=lambda _: None)
    assert result["status"] == "passed"
    assert result["not_ready"] == []
    assert [r["app"] for r in result["revisions"]] == ["ca-demo-temporal", "ca-demo-web"]
    assert result["attempts"] == 2
    # Apps outside the environment prefix are never consulted.
    assert "ca-other-web" not in azure.calls


def test_fails_closed_on_activation_failed_without_waiting_for_the_deadline():
    azure = FakeAzure({
        "ca-demo-billing-engine": [
            {"latest": "ca-demo-billing-engine--r73", "ready": "ca-demo-billing-engine--r67",
             "running": "ActivationFailed", "health": "Unhealthy", "replicas": 0},
        ],
        "ca-demo-web": [
            {"latest": "ca-demo-web--r72", "ready": "ca-demo-web--r72", "running": "Running", "health": "Healthy"},
        ],
    })
    clock, sleep = _clock()
    result = readiness.evaluate("rg", "demo", timeout_seconds=600, interval_seconds=15,
                                run_az=azure, clock=clock, sleep=sleep, log=lambda _: None)
    assert result["status"] == "failed"
    assert result["not_ready"] == ["ca-demo-billing-engine"]
    assert result["attempts"] == 1
    failed = result["revisions"][0]
    assert failed["latest_ready_revision"] == "ca-demo-billing-engine--r67"
    assert "ActivationFailed" in failed["reason"]


def test_scaled_to_zero_apps_are_ready_but_temporal_must_hold_a_replica():
    # Demo runs ce, pr, ai-runtime, billing-engine and dma with min_replicas=0; Azure reports
    # their idle latest revision as ScaledToZero/Healthy, never Running.
    azure = FakeAzure({
        "ca-demo-billing-engine": [
            {"latest": "ca-demo-billing-engine--r74", "ready": "ca-demo-billing-engine--r74",
             "running": "ScaledToZero", "health": "Healthy", "replicas": 0},
        ],
        "ca-demo-temporal": [
            {"latest": "ca-demo-temporal--r9", "ready": "ca-demo-temporal--r9",
             "running": "ScaledToZero", "health": "Healthy", "replicas": 0},
        ],
    })
    clock, sleep = _clock()
    result = readiness.evaluate("rg", "demo", timeout_seconds=30, interval_seconds=15,
                                run_az=azure, clock=clock, sleep=sleep, log=lambda _: None)
    assert result["status"] == "failed"
    assert result["not_ready"] == ["ca-demo-temporal"]
    assert result["revisions"][0]["ready"] is True
    assert "ScaledToZero" in result["revisions"][1]["reason"]


def test_dependency_scope_waits_for_each_dependency_and_a_ready_replica():
    dependency_apps = [
        "ca-demo-auth-redis",
        "ca-demo-identity-edge",
        "ca-demo-keycloak",
        "ca-demo-pgbouncer",
        "ca-demo-temporal",
    ]
    azure = FakeAzure({
        **{
            app: [
                {"latest": f"{app}--r1", "ready": f"{app}--r1", "running": "Running",
                 "health": "Healthy", "replicas": 1},
            ]
            for app in dependency_apps
        },
        "ca-demo-web": [
            {"latest": "ca-demo-web--r1", "ready": "ca-demo-web--r1", "running": "Processing",
             "health": "None", "replicas": 0},
        ],
    })
    clock, sleep = _clock()

    result = readiness.evaluate(
        "rg",
        "demo",
        timeout_seconds=30,
        interval_seconds=15,
        scope="dependencies",
        run_az=azure,
        clock=clock,
        sleep=sleep,
        log=lambda _: None,
    )

    assert result["status"] == "passed"
    assert result["scope"] == "dependencies"
    assert result["not_ready"] == []
    assert [revision["app"] for revision in result["revisions"]] == dependency_apps
    assert azure.calls["ca-demo-web"] == 0


def test_dependency_scope_fails_closed_when_dependency_is_missing_or_scaled_to_zero():
    azure = FakeAzure({
        "ca-demo-pgbouncer": [
            {"latest": "ca-demo-pgbouncer--r1", "ready": "ca-demo-pgbouncer--r1",
             "running": "ScaledToZero", "health": "Healthy", "replicas": 0},
        ],
    })
    clock, sleep = _clock()

    result = readiness.evaluate(
        "rg",
        "demo",
        timeout_seconds=0,
        interval_seconds=15,
        scope="dependencies",
        run_az=azure,
        clock=clock,
        sleep=sleep,
        log=lambda _: None,
    )

    assert result["status"] == "failed"
    assert result["missing_apps"] == [
        "ca-demo-auth-redis",
        "ca-demo-identity-edge",
        "ca-demo-keycloak",
        "ca-demo-temporal",
    ]
    assert result["not_ready"] == sorted([*result["missing_apps"], "ca-demo-pgbouncer"])


def test_stopped_app_is_not_ready_even_when_revision_metadata_is_healthy():
    azure = FakeAzure({
        "ca-demo-pgbouncer": [
            {"latest": "pg--r1", "ready": "pg--r1", "running": "Running", "health": "Healthy",
             "status": "Stopped", "replicas": 1},
        ],
    })
    result = readiness.evaluate("rg", "demo", timeout_seconds=0, interval_seconds=1,
                                scope="migration", run_az=azure, log=lambda _: None)
    assert result["status"] == "failed"
    assert "runningStatus=Stopped" in result["revisions"][0]["reason"]


@pytest.mark.parametrize("scope,members", [
    ("migration", ["pgbouncer"]),
    ("dependencies", ["auth-redis", "identity-edge", "keycloak", "pgbouncer", "temporal"]),
    ("all", ["pgbouncer", "web"]),
])
def test_deployment_resumes_only_selected_stopped_apps_and_is_idempotent(scope, members):
    states = {f"ca-demo-{member}": "Stopped" for member in [*members, "unselected"]}
    starts = []

    def azure(args):
        if args[:2] == ["containerapp", "list"]:
            return list(states)
        if args[0] == "rest":
            url = args[args.index("--url") + 1]
            assert args[1:3] == ["--method", "post"]
            assert url.endswith("/start?api-version=2025-01-01")
            app = url.split("/containerApps/")[1].split("/")[0]
            states[app] = "Running"
            starts.append(app)
            return None
        app = args[args.index("--name") + 1]
        if args[:2] == ["containerapp", "show"]:
            if args[args.index("--query") + 1] == "{id:id,status:properties.runningStatus}":
                return {"id": f"/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/"
                              f"waooaw-demo-rg/providers/Microsoft.App/containerApps/{app}", "status": states[app]}
            return {"latest": app + "--r1", "ready": app + "--r1", "status": states[app]}
        return {"running": "Running", "health": "Healthy", "replicas": 1, "active": True}

    if scope == "all":
        del states["ca-demo-unselected"]
    for _ in range(2):
        result = readiness.evaluate("waooaw-demo-rg", "demo", timeout_seconds=0, interval_seconds=1,
                                    scope=scope, resume_stopped=True, run_az=azure, log=lambda _: None)
        assert result["status"] == "passed"
    assert sorted(starts) == [f"ca-demo-{member}" for member in sorted(members)]
    if scope != "all":
        assert states["ca-demo-unselected"] == "Stopped"


@pytest.mark.parametrize("case", ["wrong-group", "wrong-id", "unknown-state", "denied"])
def test_resume_fails_closed_on_scope_state_or_provider_error(case):
    calls = []

    def azure(args):
        calls.append(args)
        if args[0] == "rest":
            raise RuntimeError("Azure operation denied")
        return {
            "id": "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/"
                  f"{'other' if case == 'wrong-id' else 'waooaw-demo-rg'}/providers/Microsoft.App/containerApps/ca-demo-pgbouncer",
            "status": "Unknown" if case == "unknown-state" else "Stopped",
        }

    with pytest.raises((ValueError, RuntimeError)):
        readiness.resume_stopped_app("other" if case == "wrong-group" else "waooaw-demo-rg",
                                      "demo", "ca-demo-pgbouncer", azure)
    assert len([args for args in calls if args[0] == "rest"]) == (1 if case == "denied" else 0)


def test_fails_when_the_bounded_wait_expires_while_still_processing():
    azure = FakeAzure({
        "ca-demo-business-platform": [
            {"latest": "ca-demo-business-platform--r68", "ready": "ca-demo-business-platform--r64",
             "running": "Processing", "health": "None"},
        ],
    })
    clock, sleep = _clock()
    result = readiness.evaluate("rg", "demo", timeout_seconds=45, interval_seconds=15,
                                run_az=azure, clock=clock, sleep=sleep, log=lambda _: None)
    assert result["status"] == "failed"
    assert result["attempts"] == 4
    assert result["not_ready"] == ["ca-demo-business-platform"]


def test_a_running_revision_that_is_not_the_latest_ready_one_is_not_ready():
    # latestReadyRevisionName lagging behind latestRevisionName is exactly the state Terraform
    # apply left behind on Demo; Running alone must not satisfy the gate.
    azure = FakeAzure({
        "ca-demo-web": [
            {"latest": "ca-demo-web--r72", "ready": "ca-demo-web--r68", "running": "Running", "health": "Healthy"},
        ],
    })
    clock, sleep = _clock()
    result = readiness.evaluate("rg", "demo", timeout_seconds=0, interval_seconds=15,
                                run_az=azure, clock=clock, sleep=sleep, log=lambda _: None)
    assert result["status"] == "failed"


@pytest.mark.parametrize("replicas", [0, None, "1"])
def test_running_temporal_without_a_proven_replica_is_not_ready(replicas):
    azure = FakeAzure({
        "ca-demo-temporal": [
            {"latest": "r1", "ready": "r1", "running": "Running", "health": "Healthy", "replicas": replicas},
        ],
    })
    assert readiness.observe_revision("rg", "ca-demo-temporal", azure)["ready"] is False


@pytest.mark.parametrize("active", [None, False, "true"])
def test_missing_or_malformed_active_state_is_not_ready(active):
    azure = FakeAzure({
        "ca-demo-web": [
            {"latest": "r1", "ready": "r1", "running": "Running", "health": "Healthy", "active": active},
        ],
    })
    assert readiness.observe_revision("rg", "ca-demo-web", azure)["ready"] is False


def test_main_writes_evidence_and_returns_nonzero_on_failure(tmp_path, monkeypatch, capsys):
    azure = FakeAzure({
        "ca-demo-web": [
            {"latest": "ca-demo-web--r72", "ready": "ca-demo-web--r68", "running": "ActivationFailed",
             "health": "Unhealthy"},
        ],
    })
    monkeypatch.setattr(readiness, "_run_az", azure)
    output = tmp_path / "wc124-activation-readiness.json"
    rc = readiness.main(["--resource-group", "rg", "--environment", "demo", "--timeout-seconds", "0",
                         "--output", str(output)])
    assert rc == 1
    evidence = json.loads(output.read_text())
    assert evidence["schema"] == readiness.SCHEMA
    assert evidence["status"] == "failed"
    assert "::error::" in capsys.readouterr().err


def test_parallel_map_runs_concurrently_keeps_order_and_raises_the_first_failure():
    import threading

    barrier = threading.Barrier(3, timeout=5)

    def wait_for_peers(value):
        barrier.wait()  # only passes when all three calls are in flight at once
        return value * 2

    assert readiness.parallel_map(wait_for_peers, [1, 2, 3]) == [2, 4, 6]

    def fail(value):
        if value >= 2:
            raise RuntimeError(f"boom {value}")
        return value

    with pytest.raises(RuntimeError, match="boom 2"):
        readiness.parallel_map(fail, [1, 2, 3])
    assert readiness.parallel_map(fail, [1]) == [1]


def test_no_apps_for_environment_is_an_error():
    with pytest.raises(SystemExit):
        readiness.evaluate("rg", "demo", timeout_seconds=0, interval_seconds=1,
                           run_az=lambda args: ["ca-uat-web"], log=lambda _: None)


# WC179-R010 / R011: the AI runtime of Demo run 46148903315 and the four apps of resumed run 46154263940.
APP = "ca-demo-ai-runtime"
REVISION = "ca-demo-ai-runtime--0000126"
PREVIOUS_REVISION = "ca-demo-ai-runtime--0000125"
SUBSCRIPTION_ID = "00000000-0000-0000-0000-000000000001"
RESTART = ("containerapp", "revision", "restart")
ACTIVATE = ("containerapp", "revision", "activate")
REPLICA_LIST = ("containerapp", "replica", "list")
PULLING_REPLICA = {
    "name": REVISION + "-abc",
    "properties": {
        "runningState": "NotRunning",
        "runningStateDetails": "Waiting: PullingImage on legion",
        "containers": [{"name": "ai-runtime", "runningState": "Waiting", "runningStateDetails": "PullingImage"}],
    },
}
RUNNING_REPLICA = {
    "name": REVISION + "-def",
    "properties": {"runningState": "Running", "containers": [{"name": "ai-runtime", "runningState": "Running"}]},
}


def _event(reason, message, revision=REVISION, time="2026-11-28T13:47:18Z"):
    log = {"Reason": reason, "Msg": message, "RevisionName": revision, "ReplicaName": revision + "-abc"}
    return {"TimeStamp": time, "Log": json.dumps(log)}


class RevisionAzure:
    """One Container App whose latest revision is scripted; records every command with the fake time."""

    def __init__(self, clock, **state):
        self.clock = clock
        self.state = {
            "status": "Running", "active": True, "running": "Processing", "health": "None", "replicas": 1,
            "ready_revision": PREVIOUS_REVISION, "replica_states": [PULLING_REPLICA],
            "events": [_event("PulledImage", "Successfully pulled image")], "log_error": False, **state,
        }
        self.commands: list[tuple[float, tuple[str, ...]]] = []
        self.converge_at = None
        self.on_activate = lambda: None
        self.on_restart = lambda: None

    def become_ready(self):
        self.state.update(
            running="Running", health="Healthy", active=True, ready_revision=REVISION, replica_states=[RUNNING_REPLICA],
            events=[*self.state["events"], _event("ContainerCreated", "Created container ai-runtime")],
        )

    def times(self, command):
        return [time for time, seen in self.commands if seen == command]

    def __call__(self, args):
        self.commands.append((self.clock(), tuple(args[:3])))
        if self.converge_at is not None and self.clock() >= self.converge_at:
            self.become_ready()
            self.converge_at = None
        if args[0] == "rest":
            assert args[1:3] == ["--method", "post"] and args[args.index("--url") + 1].endswith("/start?api-version=2025-01-01")
            return None
        if args[:2] == ["containerapp", "list"]:
            return [APP]
        assert args[args.index("--name") + 1] == APP
        status = "Running" if self.state.get("running_at", float("inf")) <= self.clock() else self.state["status"]
        if args[:2] == ["containerapp", "show"]:
            if "id:id" in args[args.index("--query") + 1]:
                return {"id": f"/subscriptions/{SUBSCRIPTION_ID}/resourceGroups/waooaw-demo-rg/providers/Microsoft.App/containerApps/{APP}",
                        "status": status}
            return {"latest": REVISION, "ready": self.state["ready_revision"], "status": status}
        if args[:3] == ["containerapp", "revision", "show"]:
            return {"running": self.state["running"], "health": self.state["health"],
                    "replicas": self.state["replicas"], "active": self.state["active"]}
        if tuple(args[:3]) == ACTIVATE:
            assert args[args.index("--revision") + 1] == REVISION
            self.on_activate()
            return None
        if tuple(args[:3]) == RESTART:
            assert args[args.index("--revision") + 1] == REVISION
            self.on_restart()
            return None
        if tuple(args[:3]) == REPLICA_LIST:
            assert args[args.index("--revision") + 1] == REVISION
            return self.state["replica_states"]
        if args[:3] == ["containerapp", "logs", "show"]:
            assert args[args.index("--type") + 1] == "system"
            if self.state["log_error"]:
                raise RuntimeError("az containerapp logs show failed (1): stream unavailable")
            return self.state["events"]
        raise AssertionError(f"unexpected az command: {args}")


def _evaluate(azure, clock, sleep, *, resume_stopped=True, timeout_seconds=600):
    messages: list[str] = []
    result = readiness.evaluate("waooaw-demo-rg", "demo", timeout_seconds=timeout_seconds, interval_seconds=15,
                                resume_stopped=resume_stopped, run_az=azure, clock=clock, sleep=sleep, log=messages.append)
    return result, "\n".join(messages)


def test_inactive_latest_revision_is_activated_and_the_gate_passes():
    # Resumed run 46154263940: the latest revision was inactive with no replica and Terraform had nothing to replace it.
    clock, sleep = _clock()
    azure = RevisionAzure(clock, active=False, running="Degraded", health="None", replicas=0, replica_states=[], events=[])
    azure.on_activate = lambda: azure.state.update(
        active=True, running="Running", health="Healthy", replicas=1, ready_revision=REVISION)

    result, _ = _evaluate(azure, clock, sleep)

    assert result["status"] == "passed"
    assert result["activated_revisions"] == [REVISION]
    assert len(azure.times(ACTIVATE)) == 1
    assert result["attempts"] == 2


def test_inactive_latest_revision_is_reported_not_changed_when_resume_is_not_requested():
    clock, sleep = _clock()
    azure = RevisionAzure(clock, active=False, running="Degraded", health="None", replicas=0, replica_states=[], events=[])

    result, messages = _evaluate(azure, clock, sleep, resume_stopped=False)

    assert result["status"] == "failed"
    assert azure.times(ACTIVATE) == []
    assert result["activated_revisions"] == []
    assert f"{APP}: DIAGNOSTICS revision={REVISION} active=False" in messages


def test_a_revision_that_stays_inactive_after_one_activation_fails_without_a_second_activation():
    clock, sleep = _clock()
    azure = RevisionAzure(clock, active=False, running="Degraded", health="None", replicas=0, replica_states=[], events=[])

    result, messages = _evaluate(azure, clock, sleep)

    assert result["status"] == "failed"
    assert len(azure.times(ACTIVATE)) == 1
    assert "active=False" in result["revisions"][0]["reason"]
    assert "DIAGNOSTICS" in messages


def test_an_app_that_is_still_stopped_is_started_first_and_its_revision_activated_only_once_it_runs():
    clock, sleep = _clock()
    azure = RevisionAzure(clock, status="Stopped", running_at=30.0, active=False, running="Degraded", replicas=0,
                          replica_states=[], events=[])
    azure.on_activate = lambda: azure.state.update(
        active=True, running="Running", health="Healthy", replicas=1, ready_revision=REVISION)

    result, _ = _evaluate(azure, clock, sleep)

    assert result["status"] == "passed"
    assert len(azure.times(("rest", "--method", "post"))) == 1
    assert azure.times(ACTIVATE) == [30.0]


@pytest.mark.parametrize("command", [readiness.activate_inactive_revision, readiness.restart_stuck_revision])
@pytest.mark.parametrize("group,environment,app,revision", [
    ("waooaw-prod-rg", "prod", "ca-prod-web", "ca-prod-web--0000001"),
    ("waooaw-uat-rg", "demo", "ca-demo-web", "ca-demo-web--0000001"),
    ("waooaw-demo-rg", "demo", "ca-uat-web", "ca-uat-web--0000001"),
    ("waooaw-demo-rg", "demo", "ca-demo-web", "ca-demo-api--0000001"),
    ("waooaw-demo-rg", "demo", "ca-demo-web", None),
])
def test_revision_recovery_is_limited_to_the_same_environment_and_the_apps_own_revision(command, group, environment, app, revision):
    def forbidden(_args):
        pytest.fail("No revision mutation may be issued")

    with pytest.raises(ValueError):
        command(group, environment, app, revision, forbidden)


def test_revision_recovery_commands_name_exactly_one_revision():
    seen = []
    readiness.activate_inactive_revision("waooaw-demo-rg", "demo", APP, REVISION, seen.append)
    readiness.restart_stuck_revision("waooaw-demo-rg", "demo", APP, REVISION, seen.append)
    assert seen == [
        ["containerapp", "revision", "activate", "--resource-group", "waooaw-demo-rg", "--name", APP, "--revision", REVISION],
        ["containerapp", "revision", "restart", "--resource-group", "waooaw-demo-rg", "--name", APP, "--revision", REVISION],
    ]


def test_image_pulled_but_no_container_after_three_minutes_restarts_the_revision_once_and_recovers():
    # Run 46148903315: ca-demo-ai-runtime--0000126 pulled its image and never created its container.
    clock, sleep = _clock()
    azure = RevisionAzure(clock)
    azure.on_restart = azure.become_ready

    result, messages = _evaluate(azure, clock, sleep)

    assert result["status"] == "passed"
    assert azure.times(RESTART) == [180.0]
    assert result["restarted_revisions"] == [REVISION]
    assert "requested one revision restart" in messages


def test_a_revision_that_is_still_stuck_after_its_one_restart_fails_with_replica_state_and_events():
    clock, sleep = _clock()
    azure = RevisionAzure(clock)

    result, messages = _evaluate(azure, clock, sleep)

    assert result["status"] == "failed"
    assert azure.times(RESTART) == [180.0]
    assert max(time for time, _ in azure.commands) == 360.0
    revision = result["revisions"][0]
    assert "still not created after one restart" in revision["reason"]
    assert revision["diagnostics"]["stuck_before_container"] is True
    assert "Waiting: PullingImage on legion" in messages
    assert "PulledImage: Successfully pulled image" in messages


def test_a_slow_but_progressing_start_is_never_restarted_or_inspected():
    clock, sleep = _clock()
    azure = RevisionAzure(clock)
    azure.converge_at = 100.0

    result, _ = _evaluate(azure, clock, sleep)

    assert result["status"] == "passed"
    assert azure.times(RESTART) == [] and azure.times(REPLICA_LIST) == []


def test_pulled_image_without_container_created_event_restarts_even_when_replica_state_is_not_pulling():
    clock, sleep = _clock()
    azure = RevisionAzure(clock, replica_states=[RUNNING_REPLICA])
    azure.on_restart = azure.become_ready

    result, _ = _evaluate(azure, clock, sleep)

    assert result["status"] == "passed"
    assert azure.times(RESTART) == [180.0]


@pytest.mark.parametrize("events", [
    [_event("PulledImage", "Successfully pulled image", revision=PREVIOUS_REVISION)],
    [_event("PulledImage", "Successfully pulled image"), _event("ContainerCreated", "Created container ai-runtime")],
], ids=["pull-belongs-to-the-previous-revision", "container-was-created"])
def test_a_revision_that_is_slow_for_another_reason_is_not_restarted(events):
    clock, sleep = _clock()
    azure = RevisionAzure(clock, replica_states=[RUNNING_REPLICA], events=events)

    result, _ = _evaluate(azure, clock, sleep, timeout_seconds=400)

    assert result["status"] == "failed"
    assert azure.times(RESTART) == []


def test_stuck_revision_is_not_restarted_unless_resume_is_requested():
    clock, sleep = _clock()
    azure = RevisionAzure(clock)

    result, _ = _evaluate(azure, clock, sleep, resume_stopped=False, timeout_seconds=400)

    assert result["status"] == "failed"
    assert azure.times(RESTART) == []
    assert len(azure.times(REPLICA_LIST)) == 1  # only the read-only diagnostics after the failure


def test_failed_gate_prints_revision_state_replicas_and_events_even_when_the_system_log_is_unreadable():
    clock, sleep = _clock()
    azure = RevisionAzure(clock, running="ActivationFailed", health="Unhealthy", replicas=0, log_error=True)

    result, messages = _evaluate(azure, clock, sleep, resume_stopped=False)

    assert result["status"] == "failed"
    assert f"{APP}: DIAGNOSTICS revision={REVISION} active=True runningStatus=Running runningState=ActivationFailed" in messages
    assert "Waiting: PullingImage on legion" in messages
    assert "unavailable system log: az containerapp logs show failed (1): stream unavailable" in messages
    assert result["revisions"][0]["diagnostics"]["unavailable"]


def test_az_wrapper_reads_the_one_json_object_per_line_that_the_system_log_prints(monkeypatch):
    import types

    def run(stdout):
        return lambda *_args, **_kwargs: types.SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(readiness.subprocess, "run", run('{"TimeStamp": "t1"}\n{"TimeStamp": "t2"}\n'))
    assert readiness._run_az(["containerapp", "logs", "show"]) == [{"TimeStamp": "t1"}, {"TimeStamp": "t2"}]
    monkeypatch.setattr(readiness.subprocess, "run", run('{"a": 1}'))
    assert readiness._run_az(["containerapp", "list"]) == {"a": 1}
    monkeypatch.setattr(readiness.subprocess, "run", run(""))
    assert readiness._run_az(["containerapp", "list"]) is None
