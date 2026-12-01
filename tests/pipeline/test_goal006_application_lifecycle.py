import copy
import json
from pathlib import Path

import pytest
import yaml

from goal006_application_lifecycle import (
    MIRRORED_MEMBERS,
    START_GROUPS,
    START_ORDER,
    execute,
    main,
    registry_login_server,
)

ROOT = Path(__file__).resolve().parents[2]
LOGIN = registry_login_server("demo")
DIGEST = "sha256:" + "ab" * 32
OTHER_DIGEST = "sha256:" + "cd" * 32


def acr_image(member):
    return f"{LOGIN}/dlai-sd/waooaw-{member}@{DIGEST}"


def ghcr_image(member):
    return f"ghcr.io/dlai-sd/waooaw-{member}@{DIGEST}"


class Azure:
    def __init__(self, environment="demo", state="Running"):
        self.environment = environment
        self.apps = {}
        self.calls = []
        self.mutations = []
        self.updates = []
        self.events = []
        self.stuck = False
        self.fail_at = None
        self.drift = False
        self.update_digest = None
        self.update_drift = False
        for member in START_ORDER:
            if environment == "uat" and member == "temporal":
                continue
            name = f"ca-{environment}-{member}"
            template = {"scale": {"minReplicas": 1}}
            if member in MIRRORED_MEMBERS:
                template["containers"] = [{"name": member, "image": acr_image(member)}]
            self.apps[name] = {
                "name": name,
                "properties": {
                    "runningStatus": state,
                    "provisioningState": "Succeeded",
                    "latestRevisionName": name + "--current",
                    "latestReadyRevisionName": name + "--current",
                    "template": template,
                    "configuration": {"ingress": {"traffic": [{"latestRevision": True, "weight": 100}]}},
                },
            }

    def __call__(self, args):
        self.calls.append(args)
        if args[:2] == ["containerapp", "list"]:
            return copy.deepcopy(list(self.apps.values()))
        if args[0] == "rest":
            url = args[args.index("--url") + 1]
            assert "api-version=2025-01-01" in url
            name, operation = url.split("/containerApps/")[1].split("/")
            action = operation.split("?")[0]
            if name == self.fail_at:
                raise RuntimeError("Azure operation denied")
            self.mutations.append((name, action))
            self.events.append(("power", name, action))
            if not self.stuck:
                self.apps[name]["properties"]["runningStatus"] = "Running" if action == "start" else "Stopped"
            if self.drift:
                self.apps[name]["properties"]["template"]["scale"]["minReplicas"] = 2
            return None
        name = args[args.index("-n") + 1] if "-n" in args else args[args.index("--name") + 1]
        app = self.apps[name]
        if args[:2] == ["containerapp", "update"]:
            container = args[args.index("--container-name") + 1]
            image = args[args.index("--image") + 1]
            self.updates.append((name, container, image))
            self.events.append(("update", name, image))
            if self.update_digest:
                image = image.split("@")[0] + "@" + self.update_digest
            if self.update_drift:
                app["properties"]["template"]["scale"]["minReplicas"] = 2
            for item in app["properties"]["template"]["containers"]:
                if item["name"] == container:
                    item["image"] = image
            return copy.deepcopy(app)
        if args[:2] == ["containerapp", "show"]:
            if "--query" in args:
                return {"latest": name + "--current", "ready": name + "--current", "status": app["properties"]["runningStatus"]}
            return copy.deepcopy(app)
        properties = {
            "active": True,
            "replicas": 0 if app["properties"]["runningStatus"] == "Stopped" else 1,
            "runningState": "Running",
            "healthState": "Healthy",
        }
        if args[:3] == ["containerapp", "revision", "list"]:
            assert "--all" in args
            return [{"name": name + "--current", "properties": properties}]
        assert args[:3] == ["containerapp", "revision", "show"]
        self.events.append(("verified", name, None))
        return {"running": "Running", "health": "Healthy", "replicas": 1, "active": True}


def images(azure):
    return {
        name: app["properties"]["template"]["containers"][0]["image"]
        for name, app in azure.apps.items()
        if "containers" in app["properties"]["template"]
    }


@pytest.mark.parametrize("environment", ["demo"])
def test_complete_stop_start_and_idempotent_replays_preserve_configuration(environment):
    azure = Azure(environment)
    original = {name: copy.deepcopy(app["properties"]["template"]) for name, app in azure.apps.items()}
    stopped = execute(environment, "Stop", run_az=azure)
    assert stopped["status"] == "passed"
    expected = [f"ca-{environment}-{member}" for member in START_ORDER if environment != "uat" or member != "temporal"]
    assert azure.mutations == [(name, "stop") for name in reversed(expected)]
    execute(environment, "Stop", run_az=azure)
    assert len(azure.mutations) == len(expected)
    assert execute(environment, "Start", run_az=azure)["status"] == "passed"
    started = azure.mutations[len(expected) :]
    assert sorted(started) == sorted((name, "start") for name in expected)
    execute(environment, "Start", run_az=azure)
    assert len(azure.mutations) == 2 * len(expected)
    assert original == {name: app["properties"]["template"] for name, app in azure.apps.items()}
    assert all(call[0] in {"containerapp", "rest"} for call in azure.calls)
    assert all("postgres" not in str(call) and "update" not in call and "delete" not in call for call in azure.calls)


@pytest.mark.parametrize("environment,action", [("prod", "Stop"), ("demo", "delete"), ("other", "Start"), ("uat", "Stop")])
def test_rejects_bad_scope_before_provider_access(environment, action):
    azure = Azure()
    with pytest.raises(ValueError):
        execute(environment, action, run_az=azure)
    assert azure.calls == []


@pytest.mark.parametrize("case", ["missing", "extra", "transition"])
def test_inventory_validated_before_any_mutation(case):
    azure = Azure()
    if case == "missing":
        del azure.apps["ca-demo-web"]
    elif case == "extra":
        azure.apps["unowned"] = {"name": "unowned"}
    else:
        azure.apps["ca-demo-web"]["properties"]["runningStatus"] = "Progressing"
    with pytest.raises(ValueError):
        execute("demo", "Stop", run_az=azure)
    assert azure.mutations == []


def test_stop_timeout_records_partial_attempt_and_does_not_continue():
    azure = Azure()
    azure.stuck = True
    evidence = {}
    with pytest.raises(RuntimeError, match="timed out"):
        execute("demo", "Stop", run_az=azure, timeout=0, evidence=evidence)
    assert len(azure.mutations) == 1
    assert evidence["status"] == "failed"
    assert evidence["apps"][0]["status"] == "pending"


def test_failed_operation_can_resume_by_rerunning_same_action():
    azure = Azure()
    azure.fail_at = "ca-demo-dma"
    with pytest.raises(RuntimeError, match="denied"):
        execute("demo", "Stop", run_az=azure)
    assert azure.apps["ca-demo-web"]["properties"]["runningStatus"] == "Stopped"
    azure.fail_at = None
    assert execute("demo", "Stop", run_az=azure)["status"] == "passed"
    assert azure.mutations.count(("ca-demo-web", "stop")) == 1


def test_configuration_drift_fails_without_continuing():
    azure = Azure()
    azure.drift = True
    with pytest.raises(ValueError, match="identity"):
        execute("demo", "Stop", run_az=azure)
    assert len(azure.mutations) == 1


def test_scoped_temporal_stop_preserves_other_apps_and_is_idempotent():
    azure = Azure()
    before = copy.deepcopy(azure.apps)
    evidence = execute("demo", "Stop", component="temporal", run_az=azure)
    assert evidence["status"] == "passed"
    assert evidence["component"] == "temporal"
    assert azure.mutations == [("ca-demo-temporal", "stop")]
    execute("demo", "Stop", component="temporal", run_az=azure)
    assert azure.mutations == [("ca-demo-temporal", "stop")]
    for name in before:
        if name != "ca-demo-temporal":
            assert azure.apps[name] == before[name]


def test_scoped_temporal_stop_accepts_first_deployment_without_app():
    azure = Azure()
    del azure.apps["ca-demo-temporal"]
    evidence = execute("demo", "Stop", component="temporal", run_az=azure)
    assert evidence["disposition"] == "not-provisioned"
    assert evidence["status"] == "passed"
    assert azure.mutations == []


def test_scoped_temporal_stop_does_not_treat_provider_failure_as_first_deployment():
    def denied(args):
        raise RuntimeError("Azure inventory denied")

    with pytest.raises(RuntimeError, match="inventory denied"):
        execute("demo", "Stop", component="temporal", run_az=denied)


@pytest.mark.parametrize(
    "environment,action,component",
    [
        ("uat", "Stop", "temporal"),
        ("prod", "Stop", "temporal"),
        ("demo", "Start", "temporal"),
        ("demo", "Stop", "pgbouncer"),
    ],
)
def test_scoped_stop_rejects_other_targets_before_provider_access(environment, action, component):
    azure = Azure()
    with pytest.raises(ValueError):
        execute(environment, action, component=component, run_az=azure)
    assert azure.calls == []


def test_scoped_stop_requires_zero_replicas_including_obsolete_revisions():
    azure = Azure(state="Stopped")

    def stale_replica(args):
        response = azure(args)
        if args[:3] == ["containerapp", "revision", "list"]:
            response.append({"name": "obsolete", "properties": {"active": False, "replicas": 1}})
        return response

    with pytest.raises(RuntimeError, match="timed out"):
        execute("demo", "Stop", component="temporal", run_az=stale_replica, timeout=0)


def test_demo_quiescence_precedes_reset_and_qualification_but_resume_follows():
    workflow = yaml.safe_load((ROOT / ".github/workflows/environment-deployment.yaml").read_text())
    steps = workflow["jobs"]["terraform"]["steps"]
    names = [item.get("name") for item in steps]
    stop = names.index("Quiesce Demo consumers before database reset")
    assert stop < names.index("Create WC-124 database provisioner")
    assert stop < names.index("Run WC-124 database provisioner")
    assert stop < names.index("Qualify exact Temporal startup through PgBouncer")
    assert names.index("Qualify exact Temporal startup through PgBouncer") < names.index(
        "Require runtime dependency revisions before application activation"
    )
    assert steps[stop]["if"] == "inputs.apply && steps.database-chain.outputs.reuse != 'true' && inputs.environment == 'demo'"
    assert "--action Stop --component database-reset" in steps[stop]["run"]
    upload = next(item for item in steps if item.get("name") == "Upload plans and evidence")
    assert upload["if"] == "always()"
    assert "wc132-demo-maintenance.json" in upload["with"]["path"]
    ci = (ROOT / ".github/workflows/ci.yaml").read_text()
    assert "tests/pipeline/test_wc124_temporal_readiness.py" in ci
    assert "tests/pipeline/test_wc124_deployment_path.py" in ci


def test_embedded_database_blocks_all_mutations():
    azure = Azure()
    azure.apps["ca-demo-business-platform"]["properties"]["template"]["containers"] = [
        {"name": "postgres", "image": "postgres:16"}
    ]
    with pytest.raises(ValueError, match="database exclusion"):
        execute("demo", "Stop", run_az=azure)
    assert azure.mutations == []


def test_database_reset_quiesces_all_existing_consumers_before_touching_data():
    azure = Azure()
    execute("demo", "Stop", component="database-reset", run_az=azure)
    assert {name for name, _ in azure.mutations} == {
        f"ca-demo-{member}" for member in START_ORDER if member not in {"auth-redis", "identity-edge"}
    }
    assert azure.mutations[0] == ("ca-demo-web", "stop")
    assert all(
        azure.apps[f"ca-demo-{member}"]["properties"]["runningStatus"] == "Running"
        for member in ("auth-redis", "identity-edge")
    )


def test_database_reset_accepts_first_deploy_without_consumers():
    azure = Azure()
    azure.apps = {}
    assert execute("demo", "Stop", component="database-reset", run_az=azure)["disposition"] == "not-provisioned"
    assert azure.mutations == []


@pytest.mark.parametrize("action", ["Start", "Stop"])
def test_target_running_status_alone_is_not_success(action):
    azure = Azure(state="Stopped" if action == "Start" else "Running")

    def unverified(args):
        response = azure(args)
        if action == "Start" and args[:3] == ["containerapp", "revision", "show"]:
            response["health"] = "Unhealthy"
        if action == "Stop" and args[:3] == ["containerapp", "revision", "list"]:
            for revision in response:
                revision["properties"]["replicas"] = 1
        return response

    with pytest.raises(RuntimeError, match="timed out"):
        execute("demo", action, run_az=unverified, timeout=0)
    assert len(azure.mutations) == (len(START_GROUPS[0]) if action == "Start" else 1)


def test_cli_persists_provider_failure(tmp_path, monkeypatch):
    output = tmp_path / "operation.json"
    monkeypatch.setattr("sys.argv", ["lifecycle", "--environment", "demo", "--action", "Stop", "--output", str(output)])

    def fail(*args, **kwargs):
        kwargs["evidence"].update(apps=[], status="failed")
        raise RuntimeError("provider denied")

    monkeypatch.setattr("goal006_application_lifecycle.execute", fail)
    assert main() == 1
    assert json.loads(output.read_text())["error"] == "provider denied"


def test_start_runs_four_groups_each_started_first_and_verified_second():
    azure = Azure(state="Stopped")
    evidence = execute("demo", "Start", run_az=azure)
    assert [group["apps"] for group in evidence["groups"]] == [
        [f"ca-demo-{member}" for member in group] for group in START_GROUPS
    ]
    assert [len(group) for group in START_GROUPS] == [2, 3, 6, 1]
    assert all({"start_seconds", "seconds"} <= set(group) and group["status"] == "passed" for group in evidence["groups"])
    events = [(kind, name) for kind, name, _ in azure.events if kind in {"power", "verified"}]
    position = 0
    for group in START_GROUPS:
        names = {f"ca-demo-{member}" for member in group}
        chunk = events[position : position + 2 * len(group)]
        assert {name for kind, name in chunk if kind == "power"} == names
        assert [kind for kind, _ in chunk] == ["power"] * len(group) + ["verified"] * len(group)
        position += 2 * len(group)
    assert position == len(events)


def test_group_does_not_start_after_an_unverified_group():
    azure = Azure(state="Stopped")
    azure.stuck = True
    with pytest.raises(RuntimeError, match="timed out"):
        execute("demo", "Start", run_az=azure, timeout=0)
    assert {name for name, _ in azure.mutations} == {f"ca-demo-{member}" for member in START_GROUPS[0]}


def test_start_polls_with_one_show_and_verifies_revisions_only_once_running():
    azure = Azure(state="Stopped")
    waiting = {}

    def slow_web(args):
        response = azure(args)
        if args[0] == "rest" and args[args.index("--url") + 1].split("/containerApps/")[1].startswith("ca-demo-web/"):
            waiting["web"] = 0
        if args[:2] == ["containerapp", "show"] and "--query" not in args and "ca-demo-web" in args:
            if "web" in waiting and waiting["web"] < 2:
                waiting["web"] += 1
                response["properties"]["runningStatus"] = "Stopped"
        return response

    execute("demo", "Start", run_az=slow_web, sleep=lambda seconds: None)
    web = [call for call in azure.calls if "ca-demo-web" in call]
    assert sum(call[:2] == ["containerapp", "show"] and "--query" not in call for call in web) == 4
    assert sum(call[:3] == ["containerapp", "revision", "list"] for call in web) == 3


def test_azure_is_the_default_source_and_leaves_images_as_deployed():
    azure = Azure(state="Stopped")
    before = images(azure)
    evidence = execute("demo", "Start", run_az=azure)
    assert evidence["image_source"] == "azure"
    assert azure.updates == []
    assert images(azure) == before
    assert evidence["image_digests"] == {f"ca-demo-{member}": DIGEST for member in MIRRORED_MEMBERS}
    assert "image_note" not in evidence


def test_github_source_moves_only_the_seven_mirrored_apps_to_ghcr_with_the_same_digest():
    azure = Azure(state="Stopped")
    evidence = execute("demo", "Start", run_az=azure, image_source="github")
    assert len(MIRRORED_MEMBERS) == 7
    assert sorted(azure.updates) == sorted(
        (f"ca-demo-{member}", member, ghcr_image(member)) for member in MIRRORED_MEMBERS
    )
    assert images(azure) == {f"ca-demo-{member}": ghcr_image(member) for member in MIRRORED_MEMBERS}
    assert evidence["image_source"] == "github"
    assert "GHCR" in evidence["image_note"]
    assert evidence["image_digests"] == {f"ca-demo-{member}": DIGEST for member in MIRRORED_MEMBERS}
    changed = {entry["app"]: entry for entry in evidence["apps"] if "image_after" in entry}
    assert set(changed) == {f"ca-demo-{member}" for member in MIRRORED_MEMBERS}
    assert changed["ca-demo-web"]["image_before"] == acr_image("web")
    for group in START_GROUPS:
        for member in group:
            updated = [event for event in azure.events if event[:2] == ("update", f"ca-demo-{member}")]
            assert bool(updated) == (member in MIRRORED_MEMBERS)
    for name, app in azure.apps.items():
        assert app["properties"]["runningStatus"] == "Running"


def test_app_already_on_the_requested_host_is_not_changed_and_azure_switches_back():
    azure = Azure(state="Stopped")
    execute("demo", "Start", run_az=azure, image_source="github")
    azure.updates.clear()
    execute("demo", "Start", run_az=azure, image_source="github")
    assert azure.updates == []
    execute("demo", "Stop", run_az=azure)
    execute("demo", "Start", run_az=azure, image_source="azure")
    assert len(azure.updates) == 7
    assert images(azure) == {f"ca-demo-{member}": acr_image(member) for member in MIRRORED_MEMBERS}
    azure.updates.clear()
    execute("demo", "Start", run_az=azure, image_source="azure")
    assert azure.updates == []


def test_github_refuses_when_the_updated_digest_differs_and_does_not_continue():
    azure = Azure(state="Stopped")
    azure.update_digest = OTHER_DIGEST
    with pytest.raises(ValueError, match="digest"):
        execute("demo", "Start", run_az=azure, image_source="github")
    assert {name for name, _ in azure.mutations} <= {f"ca-demo-{member}" for member in START_GROUPS[0] + START_GROUPS[1]}
    assert ("ca-demo-web", "start") not in azure.mutations


@pytest.mark.parametrize("image", ["ghcr.io/dlai-sd/waooaw-web:latest", "docker.io/library/web@" + DIGEST, ""])
def test_github_refuses_mutable_or_foreign_images_before_any_mutation(image):
    azure = Azure(state="Stopped")
    azure.apps["ca-demo-web"]["properties"]["template"]["containers"][0]["image"] = image
    with pytest.raises(ValueError, match="cannot move to GHCR"):
        execute("demo", "Start", run_az=azure, image_source="github")
    assert azure.mutations == [] and azure.updates == []


def test_github_refuses_an_image_update_that_changes_anything_but_the_host():
    azure = Azure(state="Stopped")
    azure.update_drift = True
    with pytest.raises(ValueError, match="more than the registry host"):
        execute("demo", "Start", run_az=azure, image_source="github")
    assert ("ca-demo-constitutional-engine", "start") not in azure.mutations
    assert ("ca-demo-web", "start") not in azure.mutations


def test_stop_ignores_image_source_and_never_touches_images():
    plain = Azure()
    with_source = Azure()
    execute("demo", "Stop", run_az=plain)
    evidence = execute("demo", "Stop", run_az=with_source, image_source="github")
    assert with_source.calls == plain.calls
    assert with_source.updates == []
    assert "image_source" not in evidence and "groups" not in evidence


def test_unknown_image_source_is_rejected_before_provider_access():
    azure = Azure(state="Stopped")
    with pytest.raises(ValueError, match="image_source"):
        execute("demo", "Start", run_az=azure, image_source="docker")
    assert azure.calls == []


def test_workflow_passes_image_source_to_start_only_by_default_azure_and_schedule_stays_stop():
    workflow = yaml.safe_load((ROOT / ".github/workflows/application-lifecycle.yaml").read_text())
    trigger = workflow.get("on", workflow.get(True))
    option = trigger["workflow_dispatch"]["inputs"]["image_source"]
    assert option["options"] == ["azure", "github"] and option["default"] == "azure" and option["required"] is False
    job = workflow["jobs"]["lifecycle"]
    assert "'azure'" in job["env"]["IMAGE_SOURCE"] and "inputs.image_source" in job["env"]["IMAGE_SOURCE"]
    source = (ROOT / ".github/workflows/application-lifecycle.yaml").read_text()
    assert '--image-source "$IMAGE_SOURCE"' in source


def test_workflow_has_three_inputs_schedule_environment_lock_and_no_deploy_path():
    workflow = yaml.safe_load((ROOT / ".github/workflows/application-lifecycle.yaml").read_text())
    trigger = workflow.get("on", workflow.get(True))
    assert set(trigger["workflow_dispatch"]["inputs"]) == {"environment", "action", "image_source"}
    assert trigger["workflow_dispatch"]["inputs"]["environment"]["options"] == ["demo"]
    assert trigger["workflow_dispatch"]["inputs"]["action"]["options"] == ["Stop", "Start"]
    assert trigger["schedule"] == [{"cron": "30 16 * * *"}]
    job = workflow["jobs"]["lifecycle"]
    deployment = yaml.safe_load((ROOT / ".github/workflows/deploy.yaml").read_text())
    assert (
        job["concurrency"]["group"].replace("matrix.environment", "inputs.environment || 'demo'")
        == deployment["concurrency"]["group"]
    )
    assert job["concurrency"]["cancel-in-progress"] is False
    assert job["strategy"]["fail-fast"] is False
    assert "'Stop'" in job["env"]["LIFECYCLE_ACTION"]
    source = (ROOT / ".github/workflows/application-lifecycle.yaml").read_text()
    for denied in ("terraform apply", "wc124_azure_lifecycle.py", "flexible-server", "environment-deployment.yaml"):
        assert denied not in source
    assert 'test "$GITHUB_REF" = refs/heads/main' in source
    assert "id-waooaw-$TARGET_ENVIRONMENT-deployment" in source
