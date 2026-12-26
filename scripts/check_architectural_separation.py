# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R040 (architectural separation, mandatory and non-compensable)
# Constitutional basis: C-059 (Implementation Traceability)
"""Architectural separation check: platform cores versus the DMA professional implementation.

Two things are produced from a diff against a base:
* a classification report: every changed path mapped to its owning core and classified reusable platform capability, DMA-specific
  implementation, test or documentation (a changed path no rule maps is a defect);
* a coupling scan: a line ADDED under a reusable core prefix that names a DMA-specific or industry identifier is a defect unless the file and
  identifier are in the recorded exceptions with a justification. Lines that already exist in the base are not this work's defect.

Run: python scripts/check_architectural_separation.py --base origin/main [--report]. Exit 1 on any defect.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "validation/architectural-separation.v1.yaml"


def load_config(path: Path = CONFIG) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def classify(path: str, config: Mapping[str, Any]) -> tuple[str, str] | None:
    for rule in config["paths"]:
        prefix = rule["prefix"]
        if (prefix == "." and "/" not in path) or (path.startswith(prefix) and prefix != "."):
            return rule["owner"], rule["classification"]
    return None


def added_lines(diff: str) -> dict[str, list[str]]:
    """The lines a unified diff adds, by file."""
    added: dict[str, list[str]] = {}
    current = ""
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("+") and not line.startswith("+++") and current:
            added.setdefault(current, []).append(line[1:])
    return added


def scan(added: Mapping[str, Sequence[str]], config: Mapping[str, Any]) -> list[dict[str, str]]:
    identifiers = [*config["dma_identifiers"], *config["industry_identifiers"]]
    allowed = {(item["file"], item["identifier"]) for item in config.get("exceptions", [])}
    defects: list[dict[str, str]] = []
    for path, lines in added.items():
        if not path.startswith(tuple(config["reusable_core_prefixes"])):
            continue
        for number, line in enumerate(lines, 1):
            for identifier in identifiers:
                if re.search(re.escape(identifier), line, re.IGNORECASE) and (path, identifier) not in allowed:
                    defects.append({"file": path, "identifier": identifier, "line": line.strip()[:160], "n": str(number)})
    return defects


def report(paths: Sequence[str], config: Mapping[str, Any]) -> tuple[list[dict[str, str]], list[str]]:
    rows, unmapped = [], []
    for path in sorted(paths):
        mapped = classify(path, config)
        if mapped is None:
            unmapped.append(path)
        else:
            rows.append({"path": path, "owner": mapped[0], "classification": mapped[1]})
    return rows, unmapped


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout  # noqa: S603, S607


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args(argv)
    config = load_config()
    paths = git("diff", "--name-only", f"{args.base}...HEAD").splitlines()
    rows, unmapped = report(paths, config)
    defects = scan(added_lines(git("diff", "-U0", f"{args.base}...HEAD")), config)
    if args.report:
        for row in rows:
            sys.stdout.write(f"{row['classification']:<34} {row['owner']:<34} {row['path']}\n")
    for path in unmapped:
        sys.stdout.write(f"UNCLASSIFIED: {path}\n")
    for defect in defects:
        sys.stdout.write(f"COUPLING: {defect['file']}: {defect['identifier']!r} in added line: {defect['line']}\n")
    sys.stdout.write(
        f"architectural separation: {len(rows)} paths classified, {len(unmapped)} unclassified, {len(defects)} couplings\n"
    )
    return 1 if unmapped or defects else 0


if __name__ == "__main__":
    raise SystemExit(main())
