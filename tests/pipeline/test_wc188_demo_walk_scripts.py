# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R006
# The Demo walk and throwaway-customer tooling run in Docker only (never host az, jq or python) and the walk scripts take an
# empty WALK_USER, which scripts/run_demo_customer_walk.sh always passes when the caller sets none.
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WALK = ROOT / "tests/demo-customer-walk"
WRAPPER = ROOT / "scripts/run_demo_synthetic_customer.sh"
ACCEPTANCE = ROOT / "scripts/run_acceptance_with_synthetic_customers.sh"
HOST_TOOL = re.compile(r"(^\s*|[|;&(]\s*|\$\(\s*)(az|jq|python3?|pip3?|pytest)\s")  # a tool in command position


def _code_lines(path: Path) -> list[str]:
    lines = [line for line in path.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")]
    return [line for line in lines if not re.fullmatch(r"\s*[\w|*= ]+\)", line)]  # case labels such as "az | jq)"


def _run_wrapper(tmp_path: Path, *arguments: str, config: bool = True) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    stub_bin = tmp_path / "bin"
    stub_bin.mkdir()
    record = tmp_path / "docker-arguments.txt"
    stub = stub_bin / "docker"
    stub.write_text('#!/usr/bin/env bash\nprintf "%s\\n" "$@" > "$DOCKER_RECORD"\n')
    stub.chmod(0o755)
    env = {
        **{key: value for key, value in os.environ.items() if not key.startswith(("AZURE_", "WAOOAW_", "SYNTHETIC_"))},
        "PATH": f"{stub_bin}:{os.environ['PATH']}",
        "DOCKER_RECORD": str(record),
        "SYNTHETIC_CUSTOMER_DIRECTORY": str(tmp_path / "private"),
    }
    if config:
        env["WAOOAW_AZURE_CONFIG_DIR"] = str(tmp_path / "azure-config")
    result = subprocess.run(["bash", str(WRAPPER), *arguments], env=env, capture_output=True, text=True, check=False)
    return result, record.read_text().splitlines() if record.exists() else []


def test_wrapper_runs_the_utility_in_the_azure_cli_image_as_the_calling_user(tmp_path: Path) -> None:
    result, docker = _run_wrapper(tmp_path, "list")

    assert result.returncode == 0, result.stderr
    assert docker[: 1] == ["run"]
    assert docker[docker.index("--user") + 1] == f"{os.getuid()}:{os.getgid()}"
    assert "HOME=/tmp" in docker
    assert f"{tmp_path / 'azure-config'}:/azure-config" in docker
    assert f"{tmp_path / 'private'}:/synthetic-customers" in docker
    assert docker[docker.index("--entrypoint") + 1] == "python3"
    assert docker[-3:] == ["mcr.microsoft.com/azure-cli", "scripts/demo_synthetic_customer.py", "list"]
    assert f"{ROOT}:/repo:ro" in docker and docker[docker.index("-w") + 1] == "/repo"


def test_wrapper_mounts_the_harness_folder_and_rewrites_the_argument(tmp_path: Path) -> None:
    harness = tmp_path / "harness"
    result, docker = _run_wrapper(tmp_path, "create", "--count", "1", "--harness-private", str(harness))

    assert result.returncode == 0, result.stderr
    assert f"{harness}:/harness-private" in docker
    assert docker[-2:] == ["--harness-private", "/harness-private"]
    assert str(harness) not in docker[-2:]


def test_wrapper_runs_az_through_the_same_image(tmp_path: Path) -> None:
    result, docker = _run_wrapper(tmp_path, "az", "keyvault", "secret", "show")

    assert result.returncode == 0, result.stderr
    assert docker[docker.index("--entrypoint") + 1] == "az"
    assert "-i" not in docker and docker[-4:] == ["mcr.microsoft.com/azure-cli", "keyvault", "secret", "show"]


def test_wrapper_runs_jq_with_stdin_open(tmp_path: Path) -> None:
    result, docker = _run_wrapper(tmp_path, "jq", "-r", ".name")

    assert result.returncode == 0, result.stderr
    assert docker[docker.index("--entrypoint") + 1] == "jq" and "-i" in docker


def test_wrapper_stops_when_no_azure_config_folder_is_given(tmp_path: Path) -> None:
    result, docker = _run_wrapper(tmp_path, "list", config=False)

    assert result.returncode == 2
    assert docker == []


def test_wrapper_scripts_never_call_host_az_jq_or_python() -> None:
    for line in _code_lines(WRAPPER):
        assert not HOST_TOOL.search(line) or "docker run" in line, line
    for line in _code_lines(ACCEPTANCE):
        if HOST_TOOL.search(line):
            assert "$DOCKER_TOOLS" in line or "docker run" in line, line
    assert "$DOCKER_TOOLS" in ACCEPTANCE.read_text()


def test_empty_walk_user_selects_the_default_customer_in_every_script() -> None:
    signin = (WALK / "signin.mjs").read_text()
    assert 'process.env.WALK_USER || fallback' in signin
    assert "??" not in re.findall(r"process\.env\.WALK_USER[^;]*;", signin)[0]
    for script in WALK.glob("*.mjs"):
        if script.name != "signin.mjs":
            assert "process.env.WALK_USER" not in re.sub(r"^//.*$", "", script.read_text(), flags=re.M), script.name
    assert 'WALK_USER="${WALK_USER:-}"' in (ROOT / "scripts/run_demo_customer_walk.sh").read_text()


def test_every_signing_in_script_uses_the_shared_helper() -> None:
    for script in WALK.glob("*.mjs"):
        if script.name in {"signin.mjs", "stepup.mjs"}:
            continue
        text = re.sub(r"^\s*//.*$", "", script.read_text(), flags=re.M)
        assert 'from "./signin.mjs"' in text, script.name
        assert "/api/auth/signin/keycloak" not in text and 'fetch("/api/auth/csrf")' not in text, script.name


def test_first_message_fails_unless_the_send_is_2xx_and_a_reply_appears() -> None:
    text = (WALK / "first-message.mjs").read_text()

    assert "isSend" in text and "sends[0].status >= 200 && sends[0].status < 300" in text
    assert "const ok = accepted && replied" in text


# WC-190 R007, R008, R009: the walk scripts follow the screens, and the launcher runs the utility from the repository root.
def test_every_sign_in_attempt_reads_a_fresh_csrf_token_and_waits_longer_after_a_429() -> None:
    signin = (WALK / "signin.mjs").read_text()
    start = signin.split("export async function startSignIn", 1)[1].split("export async function completeSignIn", 1)[0]

    assert start.count('fetch("/api/auth/csrf")') == 1 and "const start = async () =>" in start
    # The one csrf read sits inside start(), which the first attempt and every retry call.
    assert start.index('fetch("/api/auth/csrf")') < start.index("let started = await start();")
    assert "started.status === 429" in signin and "retryDelaysMs = [1500, 5000, 15000]" in start
    assert 'waitForLoadState("networkidle"' in start


def test_the_hire_walk_waits_for_the_billing_form_and_clicks_continue_by_role() -> None:
    hire = (WALK / "hire.mjs").read_text()

    assert "Loading your billing details" in hire and 'form[aria-label="Billing details"]' in hire
    assert 'getByRole("button", { name: /save billing details/i })' in hire
    assert 'getByRole("button", { name: /^continue$/i })' in hire
    assert "providerFailure" in hire and "payments\\/create" in hire
    assert "/employment-contract" not in (WALK / "walk.mjs").read_text()


def test_the_utility_finds_its_parameters_file_from_its_own_location_and_the_launcher_runs_from_the_repository_root() -> None:
    utility = (ROOT / "scripts/demo_synthetic_customer.py").read_text()
    launcher = WRAPPER.read_text()

    assert 'REPOSITORY_ROOT / "infrastructure/deployment-stacks/goal006-runner/demo.parameters.json"' in utility
    assert 'Path("infrastructure/deployment-stacks' not in utility
    assert '-v "$REPO:/repo:ro"' in launcher and "-w /repo" in launcher
    assert (ROOT / "infrastructure/deployment-stacks/goal006-runner/demo.parameters.json").exists()


def test_the_revisit_journey_is_wired_into_the_walk_launcher_and_uses_the_shared_sign_in() -> None:
    launcher = (ROOT / "scripts/run_demo_customer_walk.sh").read_text()
    revisit = (WALK / "revisit.mjs").read_text()

    assert 'elif [ "$JOURNEY" = revisit ]; then node revisit.mjs;' in launcher
    assert 'from "./signin.mjs"' in revisit and 'run.persistent !== true' in revisit
    for state in ("registered", "trial", "hire", "paused"):
        assert f'"{state}"' in revisit or f"{state}:" in revisit
    assert "/api/provider-connections" in revisit and "create your account to continue" in revisit
