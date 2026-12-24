# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §6.1
# Constitutional basis: C-059 (Implementation Traceability)
"""Retain one earlier checkpoint (C-D or C-E) as committed evidence bound to its own historical candidate commit (WC225-R058).

Run it against a checkout of the HISTORICAL candidate commit (a worktree of that commit; it reads only from there)::

    python scripts/professional_evaluation/record_checkpoint.py --checkpoint C-D --candidate <sha> \
        --out validation/evidence/professional-evaluation [--root <historical checkout>]

It refuses to run unless the root's HEAD is the declared ``--candidate`` and the tree is clean. It runs that checkpoint's own
scripted test modules as they exist at that commit and records their outcomes; a module absent at that commit is recorded ABSENT,
never replaced by a later one. The record is INTERIM_SCRIPTED with an ADMISSION_ONLY binding, costs nothing, and is never final
qualification. Output is deterministic: the commit date stands in for a clock.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "waooaw.checkpoint-record/v1"
CHECKPOINTS = ("B", "C-D", "C-E")
B_MODULES = (
    "tests/professional_evaluation/test_budget.py",
    "tests/professional_evaluation/test_cli.py",
    "tests/professional_evaluation/test_conditions.py",
    "tests/professional_evaluation/test_rubric_and_judge.py",
    "tests/professional_evaluation/test_runner_reliability.py",
    "tests/professional_evaluation/test_scenario_and_detectors.py",
    "tests/professional_evaluation/test_scenario_sets.py",
    "tests/professional_evaluation/test_snapshot_binding.py",
)
CD_MODULES = ("tests/professional_evaluation/test_wc225_cd_scripted.py",)
CE_MODULES = (
    *CD_MODULES,
    "tests/professional_evaluation/test_wc225_portability.py",
    "tests/professional_evaluation/test_wc225_four_professionals.py",
    "tests/professional-runtime/test_wc225_learning_pairs.py",
)
MODULES = {"B": B_MODULES, "C-D": CD_MODULES, "C-E": CE_MODULES}
SOURCE_DIRS = ("scripts/professional_evaluation", "tests/fixtures/professional-evaluation")
OUTCOME = re.compile(r"^(PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)\s+(\S+)", re.MULTILINE)
SNAPSHOT_PROBE = (
    "import json, pathlib;"
    "from professional_evaluation.snapshot import initial_snapshot;"
    "s = initial_snapshot(pathlib.Path('src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json'));"
    "print(json.dumps({'digest': s.digest, 'chainHead': s.chain_head}))"
)


class RecordRefusedError(RuntimeError):
    """The record cannot honestly be written for this commit."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_digest(directory: Path, pattern: str = "*") -> str:
    if not directory.is_dir():
        return "ABSENT"
    entries = [
        f"{p.relative_to(directory).as_posix()}:{sha256_bytes(p.read_bytes())}"
        for p in sorted(directory.rglob(pattern))
        if p.is_file() and "__pycache__" not in p.parts
    ]
    return sha256_bytes("\n".join(entries).encode("utf-8"))


def git(root: Path, *arguments: str) -> str:
    done = subprocess.run(  # noqa: S603
        ["git", *arguments],  # noqa: S607
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if done.returncode != 0:
        raise RecordRefusedError(f"GIT_FAILED: git {' '.join(arguments)}: {done.stderr.strip()}")
    return done.stdout.strip()


def bind(root: Path, candidate: str) -> str:
    """The root's HEAD, which must be the declared candidate, on a clean tree."""
    head = git(root, "rev-parse", "HEAD")
    if len(candidate) < 7 or not head.startswith(candidate):
        raise RecordRefusedError(f"CANDIDATE_NOT_CHECKED_OUT: {candidate} is not the checked-out commit {head}")
    if git(root, "status", "--porcelain"):
        raise RecordRefusedError("WORKING_TREE_DIRTY: the record would not bind to the exact commit")
    return head


def run_module(root: Path, module: str) -> dict[str, str]:
    """The per-test outcomes of one module as it exists at the root; ABSENT when the commit has no such module."""
    if not (root / module).is_file():
        return {"": "ABSENT"}
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "pytest", module, "-q", "-rA", "--no-header", "-p", "no:cacheprovider"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
        timeout=1800,
    )
    found = {name: outcome for outcome, name in OUTCOME.findall(done.stdout)}
    return dict(sorted(found.items())) or {"": f"NO_TESTS_EXIT_{done.returncode}"}


def probe_snapshot(root: Path) -> dict[str, str] | None:
    """The initial threshold snapshot digest and chain head from the root's own code; None when that commit has none."""
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-c", SNAPSHOT_PROBE],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env={"PYTHONPATH": str(root / "scripts"), "PATH": "/usr/bin:/bin:/usr/local/bin"},
    )
    if done.returncode != 0:
        return None
    parsed: dict[str, str] = json.loads(done.stdout.strip().splitlines()[-1])
    return parsed


def build_record(
    checkpoint: str,
    candidate: str,
    root: Path,
    *,
    runner: Callable[[Path, str], dict[str, str]] = run_module,
    probe: Callable[[Path], dict[str, str] | None] = probe_snapshot,
) -> dict[str, Any]:
    if checkpoint not in CHECKPOINTS:
        raise RecordRefusedError(f"CHECKPOINT_UNKNOWN: {checkpoint} is not one of {', '.join(CHECKPOINTS)}")
    sha = bind(root, candidate)
    snapshot = probe(root) or {}
    modules = MODULES[checkpoint]
    results = {module: runner(root, module) for module in modules}
    return {
        "schema": SCHEMA,
        "checkpoint": checkpoint,
        "candidateSha": sha,
        "evidenceStatus": "INTERIM_SCRIPTED",
        "bindingCompleteness": "ADMISSION_ONLY",
        "modelProvider": "SCRIPTED",
        "costPaise": 0,
        "inputsDigest": tree_digest(root / "tests/fixtures/professional-evaluation/scenarios", "*.json"),
        "snapshotDigest": snapshot.get("digest"),
        "chainHead": snapshot.get("chainHead"),
        "results": results,
        "sourceDigests": {
            **{directory: tree_digest(root / directory) for directory in SOURCE_DIRS},
            **{
                module: sha256_bytes((root / module).read_bytes()) if (root / module).is_file() else "ABSENT"
                for module in modules
            },
        },
        "recordedAt": git(root, "show", "-s", "--format=%cI", "HEAD"),
    }


def write_record(record: dict[str, Any], out: Path) -> Path:
    target = out / record["checkpoint"] / "record.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, sort_keys=True, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, choices=CHECKPOINTS)
    parser.add_argument("--candidate", required=True, help="the historical candidate commit; must be the root's HEAD")
    parser.add_argument("--out", type=Path, default=ROOT / "validation/evidence/professional-evaluation")
    parser.add_argument("--root", type=Path, default=ROOT, help="a checkout of the historical candidate commit")
    arguments = parser.parse_args(argv)
    try:
        path = write_record(build_record(arguments.checkpoint, arguments.candidate, arguments.root.resolve()), arguments.out)
    except RecordRefusedError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
