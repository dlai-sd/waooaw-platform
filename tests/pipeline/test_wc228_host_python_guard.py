# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R036 and the Docker-only discipline (C-080): a preventive control against host Python
"""The host Python guard installs under the interpreter and tool names, blocks with a clear Docker instruction, and uninstalls cleanly."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / "scripts/host_python_guard"
NAMES = ("python", "python3", "pip", "pip3", "pytest", "ruff", "mypy")


def run(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(args), capture_output=True, text=True, env=env, check=False)


def test_every_guarded_name_is_blocked_with_a_docker_instruction(tmp_path: Path) -> None:
    installed = run("sh", str(GUARD / "install.sh"), str(tmp_path))
    assert installed.returncode == 0
    for name in NAMES:
        result = run(str(tmp_path / name), "--version")
        assert result.returncode == 126, name
        assert "forbidden" in result.stderr and "docker" in result.stderr and name in result.stderr


def test_the_guard_leaves_unrelated_commands_alone_and_uninstalls_only_its_own_links(tmp_path: Path) -> None:
    other = tmp_path / "python3.12-custom"
    other.write_text("#!/bin/sh\necho real\n", encoding="utf-8")
    other.chmod(0o755)
    assert run("sh", str(GUARD / "install.sh"), str(tmp_path)).returncode == 0
    assert run(str(other)).stdout.strip() == "real"
    foreign = tmp_path / "ruff"
    foreign.unlink()
    foreign.write_text("#!/bin/sh\necho foreign ruff\n", encoding="utf-8")
    foreign.chmod(0o755)
    assert run("sh", str(GUARD / "install.sh"), "--uninstall", str(tmp_path)).returncode == 0
    assert not (tmp_path / "python3").exists() and foreign.exists()  # a file the guard did not create is not removed


def test_the_shim_is_executable_in_the_repository() -> None:
    assert os.access(GUARD / "shim.sh", os.X_OK) and os.access(GUARD / "install.sh", os.X_OK)
