# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §4 Protected deployment boundary
# Constitutional basis: C-059 (Implementation Traceability)
"""Record and verify the protected deployment boundary of WC-233 (WC233-R034).

`deploy.yaml` is a protected architectural boundary. WC-233 may not change it, nor the deployment engine, the
deployment scripts, the infrastructure definitions or the environment configuration it drives. This module digests
those paths once (`record`, from unchanged `origin/main`) and checks them again (`verify`) at every work package
and at closure. A digest that differs, or a path that appears or disappears, fails closed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path

SCHEMA = "waooaw.wc233-protected-boundary/v1"
# File paths are digested one by one; directory and glob entries are digested as a sorted (path, digest) listing.
PROTECTED = (
    ".github/workflows/deploy.yaml",
    ".github/workflows/environment-deployment.yaml",
    ".github/workflows/environment-deployment-verification.yaml",
    ".github/workflows/application-lifecycle.yaml",
    "scripts/goal006_*",
    "infrastructure",
)
EXCLUDED_PARTS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "node_modules"}


def _files(root: Path, entry: str) -> list[Path]:
    if "*" in entry:
        found = [path for path in sorted(root.glob(entry)) if path.is_file()]
    else:
        target = root / entry
        found = (
            sorted(path for path in target.rglob("*") if path.is_file())
            if target.is_dir()
            else ([target] if target.is_file() else [])
        )
    return [path for path in found if not EXCLUDED_PARTS.intersection(path.relative_to(root).parts)]


def digest_entry(root: Path, entry: str) -> dict[str, object]:
    files = _files(root, entry)
    listing = [(path.relative_to(root).as_posix(), hashlib.sha256(path.read_bytes()).hexdigest()) for path in files]
    combined = hashlib.sha256("\n".join(f"{name} {value}" for name, value in listing).encode()).hexdigest()
    return {"files": len(listing), "sha256": combined}


def snapshot(root: Path, entries: Sequence[str] = PROTECTED) -> dict[str, object]:
    deploy = root / ".github/workflows/deploy.yaml"
    return {
        "schema": SCHEMA,
        "deploy_yaml_sha256": hashlib.sha256(deploy.read_bytes()).hexdigest(),
        "entries": {entry: digest_entry(root, entry) for entry in entries},
    }


def differences(recorded: dict[str, object], current: dict[str, object]) -> list[str]:
    found: list[str] = []
    if recorded.get("schema") != SCHEMA:
        return ["boundary record has an unknown schema"]
    if recorded["deploy_yaml_sha256"] != current["deploy_yaml_sha256"]:
        found.append("deploy.yaml changed")
    recorded_entries = recorded["entries"]
    current_entries = current["entries"]
    assert isinstance(recorded_entries, dict) and isinstance(current_entries, dict)
    exceptions = recorded.get("authorized_exceptions", {})
    for entry, value in recorded_entries.items():
        if current_entries.get(entry) == value:
            continue
        exception = exceptions.get(entry) if isinstance(exceptions, dict) else None
        # An authorised exception pins the exact amended state: any further change is a violation again.
        if isinstance(exception, dict) and current_entries.get(entry) == exception.get("amended"):
            continue
        found.append(f"{entry} changed (files {value['files']} -> {current_entries.get(entry, {}).get('files')})")
    return found


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--record-file", type=Path, default=Path("validation/evidence/wc233/protected-deployment-boundary.json"))
    parser.add_argument("--base-sha", help="the origin/main commit the record describes (record only)")
    arguments = parser.parse_args(argv)
    current = snapshot(arguments.root)
    record_file = arguments.root / arguments.record_file
    if arguments.command == "record":
        record_file.parent.mkdir(parents=True, exist_ok=True)
        stored = {**current, "base_sha": arguments.base_sha} if arguments.base_sha else current
        record_file.write_text(json.dumps(stored, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"recorded deploy.yaml {current['deploy_yaml_sha256']}")
        return 0
    found = differences(json.loads(record_file.read_text(encoding="utf-8")), current)
    for item in found:
        print(f"protected boundary: {item}", file=sys.stderr)
    print("protected boundary unchanged" if not found else "protected boundary VIOLATED")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
