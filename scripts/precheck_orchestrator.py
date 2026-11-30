#!/usr/bin/env python3
"""Run applicable PR prechecks as a bounded, evidence-producing DAG."""

# Implements: work-contracts/WC-104-end-to-end-docker-runner-supply.md §4.6
# Constitutional basis: C-023, C-059, C-065, C-071, C-080

from __future__ import annotations

import hashlib
import fnmatch
import json
import os
import signal
import shutil
import subprocess
import sys
import threading
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

MAX_ARTIFACT_BYTES = 64 * 1024
INFRASTRUCTURE_MARKERS = (
    "docker daemon",
    "connection reset",
    "connection refused",
    "no space left",
    "temporary failure",
    "timed out",
)
ACTIVE_PROCESSES: set[subprocess.Popen[str]] = set()
ACTIVE_PROCESSES_LOCK = threading.Lock()
# Processes stopped because a cheap static gate already failed the candidate; their result is not a failure of their own.
STOPPED_BY_FAIL_FAST: set[int] = set()
DEFAULT_PROGRESS_INTERVAL_SECONDS = 30.0
EVIDENCE_FILE_NAME = "precheck-manifest.json"
EVIDENCE_SCHEMA = "waooaw.pr-prechecks/v4"
CARRY_FORWARD_SELECTOR_VERSION = "wc104-gate-inputs-v6"


@dataclass(frozen=True)
class PrecheckNode:
    """One deterministic node in the precheck graph."""

    name: str
    command: tuple[str, ...]
    heavy: bool = False
    dependencies: tuple[str, ...] = ()
    transient_retries: int = 0
    catalog_version: str = ""
    gate_id: str = ""
    command_id: str = ""
    gate_implementation_digest: str = ""
    runner_digest: str = ""
    environment_digest: str = ""
    service_digest: str = ""
    input_digest: str = ""
    input_patterns: tuple[str, ...] = ()
    reusable: bool = True


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def resource_preflight() -> tuple[bool, list[str]]:
    """Return whether bounded parallel execution is safe on this host."""
    reasons: list[str] = []
    if shutil.which("docker") is None:
        reasons.append("docker_unavailable")
    free_disk = shutil.disk_usage(Path.cwd()).free
    minimum_disk = int(os.environ.get("WC100_MIN_FREE_DISK_BYTES", str(5 * 1024**3)))
    if free_disk < minimum_disk:
        reasons.append("low_disk")
    memory_available = 0
    memory_info = Path("/proc/meminfo")
    if memory_info.is_file():
        for line in memory_info.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                memory_available = int(line.split()[1]) * 1024
                break
    minimum_memory = int(os.environ.get("WC100_MIN_AVAILABLE_MEMORY_BYTES", str(4 * 1024**3)))
    if memory_available and memory_available < minimum_memory:
        reasons.append("low_memory")
    current_process = os.getpid()
    for command_line in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            process_id = int(command_line.parent.name)
            command = command_line.read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except (OSError, ValueError):
            continue
        if process_id != current_process and any(
            marker in command for marker in ("run_release_qualification.sh", "run_goal006_local_rehearsal.sh")
        ):
            reasons.append("conflicting_qualification_process")
            break
    return not reasons, reasons


def classify_failure(return_code: int, output: str) -> str:
    normalized = output.lower()
    if return_code in {130, -2, -15}:
        return "cancelled"
    if any(marker in normalized for marker in INFRASTRUCTURE_MARKERS):
        return "infrastructure"
    if "coverage" in normalized:
        return "coverage"
    if "gitleaks" in normalized or "secret" in normalized or "vulnerab" in normalized:
        return "security"
    if "manifest" in normalized or "metadata" in normalized or "schema" in normalized:
        return "metadata"
    return "assertion"


def _write_bounded(path: Path, chunks: list[str]) -> None:
    encoded = "\n".join(chunks).encode()
    if len(encoded) > MAX_ARTIFACT_BYTES:
        encoded = encoded[:MAX_ARTIFACT_BYTES] + b"\n[artifact truncated]\n"
    path.write_bytes(encoded)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _node_identity(node: PrecheckNode, identity_inputs: dict[str, str]) -> str:
    normalized_command: list[str] = []
    candidate_argument = False
    for index, argument in enumerate(node.command):
        if candidate_argument:
            normalized_command.append("<candidate>")
            candidate_argument = False
        elif index == 0 and Path(argument).name in {"python", "python3"}:
            normalized_command.append("<python>")
        else:
            normalized_command.append(argument)
            candidate_argument = argument in {"--base", "--head", "--git-common-dir"}
    payload = {
        "evidence_schema": EVIDENCE_SCHEMA,
        "selector_version": CARRY_FORWARD_SELECTOR_VERSION,
        "graph_version": identity_inputs["graph_version"],
        "configuration_digest": identity_inputs["configuration_digest"],
        "name": node.name,
        "command": normalized_command,
        "heavy": node.heavy,
        "dependencies": node.dependencies,
        "transient_retries": node.transient_retries,
        "catalog_version": node.catalog_version,
        "gate_id": node.gate_id,
        "command_id": node.command_id,
        "gate_implementation_digest": node.gate_implementation_digest,
        "runner_digest": node.runner_digest,
        "environment_digest": node.environment_digest,
        "service_digest": node.service_digest,
        "input_digest": node.input_digest,
        "reusable": node.reusable,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _node_authority(node: PrecheckNode) -> dict[str, str]:
    return {
        "catalog_version": node.catalog_version,
        "gate_id": node.gate_id,
        "command_id": node.command_id,
        "gate_implementation_digest": node.gate_implementation_digest,
        "runner_digest": node.runner_digest,
        "environment_digest": node.environment_digest,
        "service_digest": node.service_digest,
        "input_digest": node.input_digest,
        "selector_version": CARRY_FORWARD_SELECTOR_VERSION,
        "evidence_schema": EVIDENCE_SCHEMA,
    }


def _load_reusable_results(
    evidence_paths: list[Path],
    artifact_dir: Path,
    nodes: list[PrecheckNode],
    identity_inputs: dict[str, str],
    carry_forward_verifier: Callable[[str, str, tuple[str, ...]], tuple[bool, list[str], int | None]] | None,
) -> dict[str, dict[str, object]]:
    reusable: dict[str, dict[str, object]] = {}
    candidates: list[tuple[int, str, Path, bytes, dict[str, object], list[str]]] = []
    for evidence_path in evidence_paths:
        if not evidence_path.is_file():
            continue
        try:
            evidence_bytes = evidence_path.read_bytes()
            evidence = json.loads(evidence_bytes)
        except (OSError, json.JSONDecodeError):
            continue
        prior_nodes = evidence.get("nodes")
        source_head = evidence.get("commit_sha")
        # A node's own PASS is bound to its inputs, runner, artifact digests and carry-forward proof, so it stays
        # reusable when another gate in the same run failed; only a fully green run may bind a PR (prepare_pr_body).
        if (
            evidence.get("schema") != EVIDENCE_SCHEMA
            or not isinstance(prior_nodes, list)
            or not isinstance(source_head, str)
            or len(source_head) != 40
            or any(character not in "0123456789abcdef" for character in source_head)
        ):
            continue
        changed_paths: list[str] = []
        distance = 0
        if source_head != identity_inputs["head_sha"]:
            if carry_forward_verifier is None:
                continue
            verified, changed_paths, distance_value = carry_forward_verifier(
                source_head,
                identity_inputs["head_sha"],
                (),
            )
            if not verified or distance_value is None or distance_value < 0:
                continue
            distance = distance_value
        candidates.append((distance, source_head, evidence_path, evidence_bytes, evidence, changed_paths))

    for distance, source_head, evidence_path, evidence_bytes, evidence, changed_paths in sorted(
        candidates, key=lambda candidate: (candidate[0], candidate[1], str(candidate[2]))
    ):
        prior_nodes = evidence["nodes"]
        assert isinstance(prior_nodes, list)
        prior_by_name = {item.get("name"): item for item in prior_nodes if isinstance(item, dict)}
        for node in nodes:
            if node.name in reusable or not node.reusable:
                continue
            prior = prior_by_name.get(node.name)
            if not isinstance(prior, dict) or prior.get("status") != "PASS":
                continue
            configuration_rebound = False
            if prior.get("evidence_identity") != _node_identity(node, identity_inputs):
                source_configuration_digest = evidence.get("configuration_digest")
                if not isinstance(source_configuration_digest, str):
                    continue
                source_identity_inputs = {**identity_inputs, "configuration_digest": source_configuration_digest}
                if prior.get("evidence_identity") != _node_identity(node, source_identity_inputs):
                    continue
                configuration_rebound = True
            if source_head != identity_inputs["head_sha"]:
                if not node.input_patterns or not node.input_digest:
                    continue
                verified, node_changed_paths, node_distance = carry_forward_verifier(
                    source_head,
                    identity_inputs["head_sha"],
                    node.input_patterns,
                )
                if not verified or node_distance != distance:
                    continue
                changed_paths = node_changed_paths
            artifact_digests = prior.get("artifact_digests")
            if not isinstance(artifact_digests, dict) or not artifact_digests:
                continue
            source_artifact_dir = evidence_path.parent
            artifacts_verified = True
            for path_text, expected_digest in artifact_digests.items():
                path = Path(path_text)
                if not path.is_relative_to(source_artifact_dir) or not path.is_file() or _sha256_file(path) != expected_digest:
                    artifacts_verified = False
                    break
            if not artifacts_verified:
                continue
            reuse: dict[str, object] = {
                "reused": True,
                "provenance": "exact-candidate",
                "trust_source": "local-exact-candidate",
                "invalidation_reason": None,
                "configuration_rebound": configuration_rebound,
            }
            if source_head != identity_inputs["head_sha"] and distance == 0:
                reuse = {
                    **reuse,
                    "provenance": "identical-tree",
                    "trust_source": "local-verified-identical-tree",
                    "configuration_rebound": configuration_rebound,
                    "identical_tree": {
                        "current_head_sha": identity_inputs["head_sha"],
                        "source_execution_head": source_head,
                        "source_evidence_digest": hashlib.sha256(evidence_bytes).hexdigest(),
                        "selector_version": CARRY_FORWARD_SELECTOR_VERSION,
                        "tree_identity_proven": True,
                    },
                }
            elif source_head != identity_inputs["head_sha"]:
                reuse = {
                    **reuse,
                    "provenance": "carry-forward",
                    "trust_source": "local-verified-carry-forward",
                    "configuration_rebound": configuration_rebound,
                    "carry_forward": {
                        "current_base_sha": identity_inputs["base_sha"],
                        "current_head_sha": identity_inputs["head_sha"],
                        "source_execution_head": source_head,
                        "source_evidence_digest": hashlib.sha256(evidence_bytes).hexdigest(),
                        "intervening_commit_range": f"{source_head}..{identity_inputs['head_sha']}",
                        "intervening_changed_path_digest": hashlib.sha256("\n".join(sorted(changed_paths)).encode()).hexdigest(),
                        "selector_version": CARRY_FORWARD_SELECTOR_VERSION,
                        "non_intersection_proven": True,
                    },
                }
            reusable[node.name] = {**prior, "attempts": 0, "reuse": reuse}
    return reusable


def _prior_pass_names(evidence_paths: list[Path]) -> set[str]:
    names: set[str] = set()
    for evidence_path in evidence_paths:
        try:
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        nodes = evidence.get("nodes") if isinstance(evidence, dict) else None
        if not isinstance(nodes, list):
            continue
        names.update(
            str(node["name"])
            for node in nodes
            if isinstance(node, dict) and isinstance(node.get("name"), str) and node.get("status") == "PASS"
        )
    return names


def git_carry_forward_verifier(
    source_head: str,
    current_head: str,
    input_patterns: tuple[str, ...],
) -> tuple[bool, list[str], int | None]:
    git = shutil.which("git")
    if git is None:
        return False, [], None
    source_tree = subprocess.run(  # noqa: S603
        [git, "rev-parse", f"{source_head}^{{tree}}"],
        check=False,
        capture_output=True,
        text=True,
    )
    current_tree = subprocess.run(  # noqa: S603
        [git, "rev-parse", f"{current_head}^{{tree}}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if source_tree.returncode == 0 and current_tree.returncode == 0 and source_tree.stdout.strip() == current_tree.stdout.strip():
        return True, [], 0
    # Ancestry is not required: a rewritten history (reword, rebase) is reusable
    # as long as the tree-to-tree diff below does not touch the gate's inputs.
    distance_result = subprocess.run(  # noqa: S603
        [git, "rev-list", "--count", f"{source_head}..{current_head}"],
        check=False,
        capture_output=True,
        text=True,
    )
    try:
        distance = int(distance_result.stdout.strip())
    except ValueError:
        return False, [], None
    if distance_result.returncode != 0 or distance < 1:
        return False, [], None
    changed = subprocess.run(  # noqa: S603
        [git, "diff", "--name-only", f"{source_head}..{current_head}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if changed.returncode != 0:
        return False, [], None
    changed_paths = changed.stdout.splitlines()
    affected = any(any(fnmatch.fnmatchcase(path, pattern) for pattern in input_patterns) for path in changed_paths)
    return not affected, changed_paths, distance


def _write_manifest_atomically(path: Path, manifest: dict[str, object]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def _run_command(
    command: tuple[str, ...],
    environment: dict[str, str],
    node_name: str,
) -> subprocess.CompletedProcess[str]:
    process = subprocess.Popen(  # noqa: S603
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment,
        start_new_session=True,
    )
    with ACTIVE_PROCESSES_LOCK:
        ACTIVE_PROCESSES.add(process)
    try:
        progress_interval = float(environment.get("WC100_PROGRESS_INTERVAL_SECONDS", str(DEFAULT_PROGRESS_INTERVAL_SECONDS)))
        if progress_interval <= 0:
            raise ValueError("WC100_PROGRESS_INTERVAL_SECONDS must be greater than zero")
        while True:
            try:
                stdout, stderr = process.communicate(timeout=progress_interval)
                break
            except subprocess.TimeoutExpired:
                print(
                    f"[{utc_now()}] WC-100 precheck still running: {node_name} (pid={process.pid})",
                    file=sys.stderr,
                    flush=True,
                )
    finally:
        with ACTIVE_PROCESSES_LOCK:
            ACTIVE_PROCESSES.discard(process)
    completed = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    with ACTIVE_PROCESSES_LOCK:
        completed.stopped_by_fail_fast = process.pid in STOPPED_BY_FAIL_FAST  # type: ignore[attr-defined]
        STOPPED_BY_FAIL_FAST.discard(process.pid)
    return completed


def _terminate_active_processes(*, fail_fast: bool = False) -> None:
    with ACTIVE_PROCESSES_LOCK:
        processes = tuple(ACTIVE_PROCESSES)
        if fail_fast:
            STOPPED_BY_FAIL_FAST.update(process.pid for process in processes)
    for process in processes:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                continue


class _BlockedInterrupts:
    def __enter__(self) -> None:
        self.previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM})

    def __exit__(self, *unused: object) -> None:
        signal.pthread_sigmask(signal.SIG_SETMASK, self.previous_mask)


def _cleanup_compose_projects(nodes: list[PrecheckNode]) -> None:
    docker = shutil.which("docker")
    if docker is None:
        return
    for node in nodes:
        subprocess.run(  # noqa: S603
            [docker, "compose", "-p", f"wc100-{node.name}-{os.getpid()}", "down", "--remove-orphans"],
            check=False,
            capture_output=True,
            text=True,
        )


def _run_node(
    node: PrecheckNode,
    artifact_dir: Path,
    heavy_slots: threading.Semaphore,
    evidence_identity: str,
    failure_event: threading.Event,
) -> dict[str, object]:
    node_dir = artifact_dir / f"{node.name}.tmp"
    node_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = artifact_dir / f"{node.name}.stdout.log"
    stderr_path = artifact_dir / f"{node.name}.stderr.log"
    environment = os.environ.copy()
    environment.update(
        {
            "WC100_NODE": node.name,
            "TMPDIR": str(node_dir),
            "COVERAGE_FILE": str(node_dir / ".coverage"),
            "COMPOSE_PROJECT_NAME": f"wc100-{node.name}-{os.getpid()}",
        }
    )
    docker_socket = Path("/var/run/docker.sock")
    if docker_socket.exists():
        environment["DOCKER_GID"] = str(docker_socket.stat().st_gid)
    stdout_chunks: list[str] = []
    stderr_chunks: list[str] = []
    attempts = 0
    return_code = 1
    classification = "assertion"
    with heavy_slots if node.heavy else _NullContext():
        if failure_event.is_set():
            return {
                "name": node.name,
                "status": "SUPPRESSED_FAILURE",
                "classification": "dependency",
                "exit_code": None,
                "attempts": 0,
                "started_at": None,
                "completed_at": utc_now(),
                "stdout_artifact": None,
                "stderr_artifact": None,
                "reason": "suppressed after first causal failure",
            }
        started_at = utc_now()
        while attempts <= node.transient_retries:
            attempts += 1
            completed = _run_command(node.command, environment, node.name)
            if getattr(completed, "stopped_by_fail_fast", False):
                # Stopped because a static gate already failed the candidate: any fix changes every input digest,
                # so this node's result could never be reused, and waiting for it only delays the verdict.
                _cleanup_compose_projects([node])
                return {
                    "name": node.name,
                    "status": "SUPPRESSED_FAILURE",
                    "classification": "dependency",
                    "exit_code": None,
                    "attempts": attempts,
                    "started_at": started_at,
                    "completed_at": utc_now(),
                    "stdout_artifact": None,
                    "stderr_artifact": None,
                    "reason": "stopped after a static gate failed the candidate",
                }
            stdout_chunks.append(completed.stdout)
            stderr_chunks.append(completed.stderr)
            return_code = completed.returncode
            if return_code == 0:
                classification = "none"
                break
            classification = classify_failure(return_code, f"{completed.stdout}\n{completed.stderr}")
            if classification != "infrastructure":
                break
        if return_code != 0:
            failure_event.set()
            if not node.heavy and classification != "infrastructure" and os.environ.get("WC100_FAIL_FAST") != "0":
                _terminate_active_processes(fail_fast=True)
    _write_bounded(stdout_path, stdout_chunks)
    _write_bounded(stderr_path, stderr_chunks)
    return {
        "name": node.name,
        "status": "PASS" if return_code == 0 else "FAIL",
        "classification": classification,
        "exit_code": return_code,
        "attempts": attempts,
        "started_at": started_at,
        "completed_at": utc_now(),
        "stdout_artifact": str(stdout_path),
        "stderr_artifact": str(stderr_path),
        "artifact_digests": {
            str(stdout_path): _sha256_file(stdout_path),
            str(stderr_path): _sha256_file(stderr_path),
        },
        "authority": _node_authority(node),
        "evidence_identity": evidence_identity,
        "reuse": {
            "reused": False,
            "provenance": "executed",
            "trust_source": "original-run",
            "invalidation_reason": "not-reused",
        },
    }


class _NullContext:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *unused: object) -> None:
        return None


def run_prechecks(
    nodes: list[PrecheckNode],
    *,
    base_sha: str,
    head_sha: str,
    changed_file_digest: str,
    graph_version: str,
    configuration_digest: str,
    runner_digest: str,
    artifact_dir: Path,
    max_heavy: int | None = None,
    force_serial: bool = False,
    disable_reuse: bool = False,
    reuse_evidence_paths: list[Path] | None = None,
    carry_forward_verifier: Callable[[str, str, tuple[str, ...]], tuple[bool, list[str], int | None]] | None = None,
    preflight: Callable[[], tuple[bool, list[str]]] = resource_preflight,
) -> dict[str, object]:
    """Execute a dependency graph and return complete immutable node evidence."""
    artifact_dir.mkdir(parents=True, exist_ok=True)
    max_heavy = max_heavy or int(os.environ.get("WC100_MAX_HEAVY_PRECHECKS", "2"))
    if max_heavy < 1:
        raise ValueError("max_heavy must be at least one")
    resources_ok, fallback_reasons = preflight()
    force_serial = force_serial or os.environ.get("WC100_PRECHECK_MODE") == "serial"
    mode = "parallel" if resources_ok and not force_serial else "serial"
    if force_serial and "configured_serial" not in fallback_reasons:
        fallback_reasons = [*fallback_reasons, "configured_serial"]
    reuse_enabled = not disable_reuse and os.environ.get("WC100_DISABLE_REUSE") != "1"

    names = [node.name for node in nodes]
    if len(names) != len(set(names)):
        raise ValueError("precheck node names must be unique")
    node_by_name = {node.name: node for node in nodes}
    identity_inputs = {
        "base_sha": base_sha,
        "head_sha": head_sha,
        "changed_file_digest": changed_file_digest,
        "graph_version": graph_version,
        "configuration_digest": configuration_digest,
        "runner_digest": runner_digest,
    }
    evidence_path = artifact_dir / EVIDENCE_FILE_NAME
    evidence_paths = [evidence_path, *(reuse_evidence_paths or [])]
    prior_pass_names = _prior_pass_names(evidence_paths)
    results = (
        _load_reusable_results(
            evidence_paths,
            artifact_dir,
            nodes,
            identity_inputs,
            carry_forward_verifier or git_carry_forward_verifier,
        )
        if reuse_enabled
        else {}
    )
    pending = set(names) - results.keys()
    heavy_slots = threading.Semaphore(max_heavy if mode == "parallel" else 1)
    failure_event = threading.Event()
    # A node starts the moment its own dependencies pass; it never waits for unrelated running nodes.
    executor = (
        ThreadPoolExecutor(max_workers=max(1, len(nodes)), thread_name_prefix="wc100-precheck") if mode == "parallel" else None
    )
    running: dict[str, Future[dict[str, object]]] = {}
    while pending or running:
        ready = [
            name
            for name in names
            if name in pending and all(dependency in results for dependency in node_by_name[name].dependencies)
        ]
        if not ready and not running:
            for name in names:
                if name in pending:
                    results[name] = {
                        "name": name,
                        "status": "FAIL",
                        "classification": "metadata",
                        "exit_code": None,
                        "attempts": 0,
                        "started_at": None,
                        "completed_at": utc_now(),
                        "stdout_artifact": None,
                        "stderr_artifact": None,
                        "reason": "dependency cycle or unknown dependency",
                    }
            break
        runnable: list[PrecheckNode] = []
        for name in ready:
            node = node_by_name[name]
            failed_dependencies = [dependency for dependency in node.dependencies if results[dependency]["status"] != "PASS"]
            if failed_dependencies:
                results[name] = {
                    "name": name,
                    "status": "SKIPPED_DEPENDENCY",
                    "classification": "dependency",
                    "exit_code": None,
                    "attempts": 0,
                    "started_at": None,
                    "completed_at": utc_now(),
                    "stdout_artifact": None,
                    "stderr_artifact": None,
                    "reason": f"failed dependencies: {','.join(failed_dependencies)}",
                }
            else:
                runnable.append(node)
            pending.remove(name)
        if executor is not None:
            for node in runnable:
                running[node.name] = executor.submit(
                    _run_node,
                    node,
                    artifact_dir,
                    heavy_slots,
                    _node_identity(node, identity_inputs),
                    failure_event,
                )
            if running:
                try:
                    done, _ = wait(running.values(), return_when=FIRST_COMPLETED)
                    for name in [name for name in names if name in running and running[name] in done]:
                        results[name] = running.pop(name).result()
                except (KeyboardInterrupt, SystemExit):
                    with _BlockedInterrupts():
                        _terminate_active_processes()
                        _cleanup_compose_projects([node_by_name[name] for name in running])
                        executor.shutdown(wait=True, cancel_futures=True)
                    raise
        else:
            for node in runnable:
                results[node.name] = _run_node(
                    node,
                    artifact_dir,
                    heavy_slots,
                    _node_identity(node, identity_inputs),
                    failure_event,
                )
    if executor is not None:
        executor.shutdown(wait=True)
    ordered_results = [results[name] for name in names]
    failures = [result for result in ordered_results if result["status"] != "PASS"]
    causal_failures = [result for result in ordered_results if result["status"] == "FAIL"]
    reuse_assessments = []
    for node, result in zip(nodes, ordered_results, strict=True):
        reused = result.get("reuse", {}).get("reused") is True
        reason = None
        if not reused:
            if not reuse_enabled:
                reason = "reuse-disabled"
            elif not node.reusable:
                reason = "gate-not-reusable"
            elif node.name in prior_pass_names:
                reason = "identity-input-or-artifact-invalidated"
            else:
                reason = "no-prior-pass"
            result.setdefault("reuse", {})["invalidation_reason"] = reason
        reuse_assessments.append(
            {
                "name": node.name,
                "prior_pass_candidate": node.name in prior_pass_names,
                "expected_reuse": reused,
                "reused": reused,
                "reason": reason,
            }
        )
    manifest = {
        "schema": EVIDENCE_SCHEMA,
        "passed": not failures,
        "base_sha": base_sha,
        "commit_sha": head_sha,
        "changed_file_digest": changed_file_digest,
        "graph_version": graph_version,
        "configuration_digest": configuration_digest,
        "runner_digest": runner_digest,
        "mode": mode,
        "max_heavy": max_heavy,
        "reuse_enabled": reuse_enabled,
        "executed_count": sum(result.get("reuse", {}).get("reused") is not True for result in ordered_results),
        "reused_count": sum(result.get("reuse", {}).get("reused") is True for result in ordered_results),
        "reuse_candidate_count": sum(item["prior_pass_candidate"] for item in reuse_assessments),
        "expected_reuse_count": sum(item["expected_reuse"] for item in reuse_assessments),
        "reuse_assessments": reuse_assessments,
        "fallback_reasons": fallback_reasons,
        "first_causal_failure": causal_failures[0]["name"] if causal_failures else None,
        "nodes": ordered_results,
    }
    _write_manifest_atomically(evidence_path, manifest)
    return manifest
