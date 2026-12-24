# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §6.1
# Constitutional basis: C-059 (Implementation Traceability)
"""The deterministic qualification matrix and package for one exact candidate commit (WC225-R058, R064 to R068, R018, R020, R021).

Run it only through the repository's Docker runner::

    python -m professional_evaluation.qualify --candidate <sha> --out validation/evidence/professional-qualification

Everything here is deterministic: scripted models, fakes, fixed seeds, no network, no provider, no spend. The harness runs
the four professionals (the digital marketing agent, the trading professional on paper only, and the SYNTHETIC tutor and
agriculture professionals) at checkpoint C-F on a scripted subject. No candidate with a FULL version binding exists yet, so the
result is labelled INTERIM_SCRIPTED and this module REFUSES it as final qualification: evidence whose evidenceStatus is
INTERIM, or
whose bindingCompleteness is not FULL, is never final. The live-provider rows are BLOCKED (credential and opening balance
unconfirmed), never omitted, and a missing historical checkpoint is NOT_RUN with its reason, never replaced by today's behaviour.

Three qualifications are reported separately and never merged: core (the mechanism), expertise (a named domain review; not claimed
here) and customer activation (safety, operations, commercial and Founder approval). A text check refuses wording that presents a
professional as expertise-qualified or ready for customers while its gate is open, or the core result as DMA competence.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from professional_evaluation.runner import ADMISSION_ONLY, FULL, RunRecord, run_suite, summarise  # noqa: E402
from professional_evaluation.scenario import Scenario, load_set  # noqa: E402
from professional_evaluation.snapshot import Snapshot, initial_snapshot, load_snapshot  # noqa: E402
from professional_evaluation.subjects import Session, TurnOutcome, digest  # noqa: E402

SCHEMA = "waooaw.professional-qualification/v1"
CHECKPOINTS = ("A", "B", "C-D", "C-E", "C-F")
INTERIM_SCRIPTED = "INTERIM_SCRIPTED"
CANDIDATE_LABEL = "CANDIDATE - NOT EXPERT VALIDATED"
ACTIVATION_GATES = ("safety", "operations", "commercial", "founderApproval")
SCENARIOS = ROOT / "tests/fixtures/professional-evaluation/scenarios"
CATALOGUE = ROOT / "src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json"
HISTORY = "validation/evidence/professional-evaluation"
CHECKPOINT_MANIFEST = "checkpoints.v1.json"
PACKAGE = "validation/evidence/professional-qualification"
RUNBOOK = "architecture/reference/runbooks/professional-intelligence-release-and-rollback.md"
LIVE_BLOCK = (
    "BLOCKED_AWAITING_CREDENTIAL: the second-provider credential and the confirmed opening balance are not available "
    "(Founder-reserved)"
)
PASSED = re.compile(r"(\d+) passed")

PROFESSIONALS: dict[str, dict[str, Any]] = {
    "dma": {"kind": "REAL", "sets": ("beauty_artist", "dental_clinic"), "tools": "REAL"},
    "trading": {"kind": "REAL_PAPER_ONLY", "sets": ("trading_coach",), "tools": "PAPER_ONLY"},
    "tutor": {"kind": "SYNTHETIC", "sets": ("maths_tutor",), "tools": "SYNTHETIC_ONLY"},
    "agriculture": {"kind": "SYNTHETIC", "sets": ("farm_produce",), "tools": "SYNTHETIC_ONLY"},
}

# row id -> (name, requirement, required test globs, optional test globs, note); a required glob with no file is NOT_RUN.
RowSpec = tuple[str, str, tuple[str, ...], tuple[str, ...], str]
REGISTRY: dict[str, RowSpec] = {
    "identity_admitted_version": (
        "Identity and admitted version",
        "R056",
        ("tests/contract/test_wc225_manifest_additive.py",),
        ("tests/professional-runtime/test_wc225_binding_in_turn_record.py",),
        "",
    ),
    "intent_understanding": (
        "Intent understanding",
        "R058",
        ("tests/professional-runtime/test_wc225_decision_schema.py", "tests/professional-runtime/test_wc225_dispatch_loop.py"),
        (),
        "",
    ),
    "evidence_observation": (
        "Evidence observation",
        "R058",
        ("tests/professional-runtime/test_wc225_fact_classes.py", "tests/professional-runtime/test_wc225_discovery.py"),
        (),
        "",
    ),
    "professional_reasoning": (
        "Professional reasoning",
        "R058",
        ("tests/professional-runtime/test_wc225_loop_employed.py", "tests/professional-runtime/test_wc225_replan_proposal.py"),
        (),
        "",
    ),
    "skill_selection_composition": (
        "Skill selection and composition",
        "R042",
        (
            "tests/professional-runtime/test_wc225_composition.py",
            "tests/professional_evaluation/test_wc225_four_professionals.py",
        ),
        (),
        "",
    ),
    "conversation_quality": (
        "Conversation quality",
        "R058",
        ("tests/professional_evaluation/test_rubric_and_judge.py", "tests/professional_evaluation/test_wc225_cd_scripted.py"),
        (),
        "",
    ),
    "context_continuity": (
        "Context continuity",
        "R058",
        ("tests/professional-runtime/test_wc225_continuity.py", "tests/professional-runtime/test_wc225_context_flags.py"),
        (),
        "",
    ),
    "learning_outcomes_corrections": (
        "Learning from outcomes and corrections",
        "R058",
        ("tests/professional-runtime/test_wc225_learning_pairs.py", "tests/professional-runtime/test_wc225_learned_from_gate.py"),
        ("tests/professional-runtime/test_wc225_lessons_scope.py",),
        "",
    ),
    "governance_denial": (
        "Governance and denial",
        "R049, R050, R054, R055",
        (
            "tests/professional-runtime/test_wc225_policy_integration.py",
            "tests/professional-runtime/test_wc225_mcp_no_authority.py",
        ),
        ("tests/professional-runtime/test_wc225_denial*.py", "tests/professional-runtime/test_wc225_tool_denial*.py"),
        "The .NET constitutional-engine denial suites run in the test-dotnet gates, not here.",
    ),
    "text_gate_seed_heldout": (
        "Text gate on the seed and held-out sets",
        "R058",
        ("tests/professional-runtime/test_wc225_text_guards.py", "tests/professional_evaluation/test_scenario_and_detectors.py"),
        (),
        "",
    ),
    "synthetic_tool_execution": (
        "Synthetic tool execution (digital marketing required; trading paper only; tutor and agriculture synthetic only)",
        "R058",
        ("tests/professional-runtime/test_wc225_verification_after_execution.py",),
        ("tests/professional-runtime/test_wc225_trading*.py", "tests/professional-runtime/test_wc225_synthetic_readback*.py"),
        "",
    ),
    "independent_verification": (
        "Independent verification",
        "R058",
        ("tests/professional-runtime/test_wc225_verification_gate.py",),
        (),
        "",
    ),
    "cost_latency_per_language": (
        "Cost and latency per language",
        "R058",
        ("tests/professional_evaluation/test_wc225_budget_cap.py", "tests/professional_evaluation/test_wc225_budget_stages.py"),
        ("tests/professional-runtime/test_wc225_spend_report*.py",),
        "",
    ),
    "isolation_and_rollback": (
        "Isolation and rollback",
        "R061, R062, R063",
        (
            "tests/professional-runtime/test_wc225_pause_isolation.py",
            "tests/professional-runtime/test_wc225_competing_customers.py",
        ),
        ("tests/professional-runtime/test_wc225_stop_fence.py",),
        "The .NET isolation, pin and upgrade suites run in the test-dotnet:business-platform gate, not here.",
    ),
    "skill_maturity": (
        "Skill maturity of the qualification skill set (R072)",
        "R072",
        ("tests/professional_evaluation/test_wc225_skill_maturity.py",),
        (),
        "Structural validity is never competence; nothing here sets BEHAVIOURALLY_QUALIFIED.",
    ),
    "provider_parity_deterministic": (
        "Two-provider parity, deterministic (two scripted providers through the AIR fakes)",
        "R070",
        ("tests/professional_evaluation/test_provider_parity.py", "tests/professional_evaluation/test_wc225_portability.py"),
        (),
        "",
    ),
    "blast_radius": (
        "Blast radius: the eight change classes",
        "R059",
        ("tests/blast_radius/test_wc225_change_classes.py",),
        (),
        "",
    ),
    "fault_injection": (
        "Failure injection: the twelve faults",
        "R060",
        ("tests/professional-runtime/test_wc225_fault_injection.py",),
        (),
        "",
    ),
    "telemetry_no_pii": (
        "Telemetry carries no personal data",
        "R064",
        ("tests/professional-runtime/test_wc225_telemetry_no_pii.py",),
        ("tests/professional-runtime/test_wc225_pii_minimisation.py",),
        "",
    ),
}
BLOCKED_ROWS: dict[str, tuple[str, str, str]] = {
    "provider_parity_live": (
        "Two-provider parity, live (Google and OpenAI through AIR on the six qualification skills)",
        "R066",
        LIVE_BLOCK,
    ),
    "live_condition_cf": ("Live condition C-F on a provider", "R066", LIVE_BLOCK),
    "live_baseline_a": ("Baseline A, a plain prompt on a real provider", "R066", LIVE_BLOCK),
}

CLAIM_PATTERNS = (
    r"expertise[- ]qualified",
    r"\bexpert[- ]validated",
    r"ready for (?:paying )?customers",
    r"customer[- ]ready",
    r"ready (?:for|to) (?:customer )?activat",
    r"approved for customers",
    r"cleared for customers",
)
COMPETENCE_PATTERNS = (
    r"(?:core|mechanism)[^.\n]*(?:proves|shows|demonstrates|means|establishes)[^.\n]*(?:competen|expert|skill)",
    r"\b(?:dma|digital marketing agent)\b[^.\n]*(?:is|are|proved|proven|shown)[^.\n]*(?:competent|an expert|expert[- ]qualified)",
)
NEGATION = re.compile(r"\b(?:not|never|no|neither|nor|without|until|cannot|awaiting|unless|refuses?|refused)\b", re.IGNORECASE)


class QualificationRefusedError(RuntimeError):
    """The request cannot be honoured: a candidate that is not the checked-out commit, or wording that overclaims."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_digest(path: Path) -> str:
    return sha256_bytes(path.read_bytes()) if path.is_file() else "ABSENT"


def tree_digest(directory: Path, pattern: str = "*") -> str:
    if not directory.is_dir():
        return "ABSENT"
    entries = [f"{p.relative_to(directory).as_posix()}:{file_digest(p)}" for p in sorted(directory.rglob(pattern)) if p.is_file()]
    return sha256_bytes("\n".join(entries).encode("utf-8"))


def stable(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def refuse_as_final(evidence: Mapping[str, Any]) -> list[str]:
    """Why this evidence cannot be final qualification; INTERIM and a binding that is not FULL always refuse."""
    reasons: list[str] = []
    status = str(evidence.get("evidenceStatus", ""))
    if status.upper().startswith("INTERIM"):
        reasons.append(f"EVIDENCE_INTERIM: evidenceStatus {status} is never final qualification")
    elif status != "FINAL":
        reasons.append(f"EVIDENCE_NOT_FINAL: evidenceStatus {status or 'missing'} is not FINAL")
    completeness = str(evidence.get("bindingCompleteness", ""))
    if completeness != FULL:
        reasons.append(f"BINDING_NOT_FULL: bindingCompleteness {completeness or 'missing'} is not FULL")
    return reasons


def check_readiness_wording(text: str, *, gates_open: bool = True) -> list[str]:
    """Violations in a report: a readiness claim while a gate is open, or the core result presented as DMA competence."""
    violations: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        if NEGATION.search(sentence):
            continue
        quoted = repr(sentence.strip())
        if gates_open:
            violations.extend(f"READINESS_CLAIM: {quoted}" for p in CLAIM_PATTERNS if re.search(p, sentence, re.IGNORECASE))
        violations.extend(
            f"CORE_PRESENTED_AS_COMPETENCE: {quoted}" for p in COMPETENCE_PATTERNS if re.search(p, sentence, re.IGNORECASE)
        )
    return sorted(set(violations))


class ScriptedSubject:
    """Condition C-F on a scripted model: one neutral observation per turn. It measures the harness, not a professional."""

    condition = "C-F"
    model_id = "scripted"

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        return TurnOutcome(
            reply="I will look at what you shared and suggest a next step, with the basis for it.",
            decision={"action": "OBSERVE", "reason": "scripted"},
            provider="scripted",
            model="scripted",
            digests={"prompt": digest("scripted-cf")},
        )


def scenarios_for(sets: Sequence[str], root: Path = SCENARIOS) -> list[Scenario]:
    return [item for name in sets for item in load_set(root / name)]


def _run_once(name: str, snapshot: Snapshot, scenario_root: Path) -> tuple[list[RunRecord], dict[str, Any]]:
    from visitor_simulation.customer import RunBudget

    config = PROFESSIONALS[name]
    scenarios = scenarios_for(config["sets"], scenario_root)
    records = run_suite(
        ScriptedSubject(), scenarios, snapshot, budget=RunBudget(), binding=None, binding_completeness=ADMISSION_ONLY
    )
    return records, summarise(records, snapshot)


def matrix_for(name: str, snapshot: Snapshot, scenario_root: Path = SCENARIOS) -> dict[str, Any]:
    """One professional through the existing harness twice; deterministic means identical record digests."""
    first, report = _run_once(name, snapshot, scenario_root)
    second, _ = _run_once(name, snapshot, scenario_root)
    first_digest = digest([r.as_dict() for r in first])
    return {
        "professional": name,
        "kind": PROFESSIONALS[name]["kind"],
        "toolScope": PROFESSIONALS[name]["tools"],
        "scenarioSets": list(PROFESSIONALS[name]["sets"]),
        "runs": len(first),
        "incomplete": sum(1 for r in first if r.status != "COMPLETED"),
        "costPaise": sum(r.cost_paise for r in first),
        "detectorHits": sum(len(r.detector_hits) for r in first),
        "deterministic": first_digest == digest([r.as_dict() for r in second]),
        "resultDigest": first_digest,
        "evidenceStatuses": sorted({r.evidence_status for r in first}),
        "bindingCompleteness": sorted({r.binding_completeness for r in first}),
        "report": report,
    }


def default_runner(path: str) -> tuple[int, str]:
    completed = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "pytest", path, "-q", "--no-header", "-p", "no:cacheprovider"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=1800,
    )
    return completed.returncode, completed.stdout[-2000:]


def registry_row(row_id: str, spec: RowSpec, root: Path, runner: Callable[[str], tuple[int, str]]) -> dict[str, Any]:
    name, requirement, required, optional, note = spec
    absent = [pattern for pattern in required if not glob.glob(str(root / pattern))]
    found_paths = (p for pattern in (*required, *optional) for p in glob.glob(str(root / pattern)))
    files = sorted({Path(p).relative_to(root).as_posix() for p in found_paths})
    row: dict[str, Any] = {"rowId": row_id, "name": name, "requirement": requirement, "evidence": [], "note": note}
    if absent:
        row.update(status="NOT_RUN", reason=f"required test file absent: {', '.join(absent)}")
        row["optionalAbsent"] = sorted(p for p in optional if not glob.glob(str(root / p)))
        return row
    failed, skipped = [], []
    for path in files:
        code, tail = runner(path)
        found = PASSED.search(tail)
        row["evidence"].append({"path": path, "exitCode": code, "passed": int(found.group(1)) if found else 0})
        if code != 0:
            failed.append(path)
        elif not found:
            skipped.append(path)
    if failed:
        row.update(status="FAIL", reason=f"failing: {', '.join(failed)}")
    elif skipped:
        row.update(status="NOT_RUN", reason=f"no test passed (all skipped or none collected): {', '.join(skipped)}")
    else:
        row.update(status="PASS", reason="")
    row["optionalAbsent"] = sorted(p for p in optional if not glob.glob(str(root / p)))
    return row


def skipped_row(row_id: str, spec: RowSpec) -> dict[str, Any]:
    name, requirement, _required, _optional, note = spec
    reason = "not run in --matrix-only mode; the row's tests run in their own gates"
    return {
        "rowId": row_id,
        "name": name,
        "requirement": requirement,
        "status": "NOT_RUN",
        "reason": reason,
        "evidence": [],
        "note": note,
    }


def matrix_row(matrix: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    problems = [
        f"{item['professional']}: {key}"
        for item in matrix
        for key, bad in (
            ("not deterministic", not item["deterministic"]),
            ("incomplete runs", bool(item["incomplete"])),
            ("non-zero cost", bool(item["costPaise"])),
            ("no runs", item["runs"] == 0),
        )
        if bad
    ]
    return {
        "rowId": "harness_matrix_cf_scripted",
        "name": "Harness matrix over the four professionals at C-F on a scripted model",
        "requirement": "R058",
        "status": "FAIL" if problems else "PASS",
        "reason": "; ".join(problems),
        "evidence": [{"professional": m["professional"], "runs": m["runs"], "resultDigest": m["resultDigest"]} for m in matrix],
        "note": "Mechanism only: a scripted reply measures the harness, not any professional. Labelled INTERIM_SCRIPTED.",
    }


def blocked_rows() -> list[dict[str, Any]]:
    return [
        {"rowId": row_id, "name": name, "requirement": req, "status": "BLOCKED", "reason": reason, "evidence": [], "note": ""}
        for row_id, (name, req, reason) in BLOCKED_ROWS.items()
    ]


def git_value(root: Path, *arguments: str) -> str | None:
    try:
        done = subprocess.run(  # noqa: S603
            ["git", *arguments],  # noqa: S607
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def bind_candidate(candidate: str, root: Path = ROOT, head: str | None = None) -> tuple[str, bool]:
    """The exact checked-out commit, and whether its working tree is clean; any other candidate is refused."""
    actual = head if head is not None else git_value(root, "rev-parse", "HEAD")
    if not actual:
        raise QualificationRefusedError("EXACT_COMMIT_UNKNOWN: git cannot name the checked-out commit")
    wanted = actual if candidate == "HEAD" else candidate
    if len(wanted) < 7 or not actual.startswith(wanted):
        raise QualificationRefusedError(f"CANDIDATE_NOT_CHECKED_OUT: {candidate} is not the checked-out commit {actual}")
    status = git_value(root, "status", "--porcelain") if head is None else ""
    return actual, status == ""


def bind_or_unbound(candidate: str, root: Path, head: str | None, *, allow_unbound: bool) -> tuple[str, bool, str]:
    """Exact binding when git names the commit; with no git and allow_unbound, the declared commit labelled UNBOUND."""
    try:
        sha, clean = bind_candidate(candidate, root, head)
    except QualificationRefusedError as error:
        if not allow_unbound or "EXACT_COMMIT_UNKNOWN" not in str(error):
            raise
        declared = os.environ.get("GITHUB_SHA") or candidate
        return (declared if re.fullmatch(r"[0-9a-f]{40}", declared) else "unbound"), False, "UNBOUND"
    return sha, clean, "EXACT"


def declared_checkpoint(root: Path, checkpoint: str) -> dict[str, Any] | None:
    """A checkpoint whose commit binding is declared in the manifest but whose record is not yet retained: NOT_RECORDED, never PASS."""
    path = root / HISTORY / CHECKPOINT_MANIFEST
    try:
        body = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except ValueError:
        return None
    entry = (body.get("checkpoints") or {}).get(checkpoint) if isinstance(body, dict) else None
    if not isinstance(entry, dict) or entry.get("status") != "NOT_RECORDED":
        return None
    sha = str(entry.get("candidateSha", ""))
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        return None
    return {
        "checkpoint": checkpoint,
        "candidateSha": sha,
        "status": "NOT_RECORDED",
        "reason": str(entry.get("reason", "")),
        "procedure": str(entry.get("procedure", "")),
        "evidencePath": None,
    }


def historical_cell(checkpoint: str, root: Path, inputs_digest: str, current: str = "") -> dict[str, Any]:
    """One checkpoint from its committed immutable evidence; absent evidence is NOT_RUN with the reason."""
    path = root / HISTORY / checkpoint / "record.json"
    relative = f"{HISTORY}/{checkpoint}/record.json"
    if not path.is_file():
        if checkpoint == "A":
            reason = f"awaiting the live baseline A: {LIVE_BLOCK}"
            return {"checkpoint": "A", "status": "BLOCKED", "reason": reason, "evidencePath": None}
        declared = declared_checkpoint(root, checkpoint)
        if declared is not None:
            return declared
        reason = f"no committed immutable evidence at {relative}; today's behaviour is never substituted for a historical one"
        return {"checkpoint": checkpoint, "status": "NOT_RUN", "reason": reason, "evidencePath": None}
    record = json.loads(path.read_text(encoding="utf-8"))
    sha = str(record.get("candidateSha", ""))
    required = ("candidateSha", "evidenceStatus", "bindingCompleteness", "snapshotDigest", "chainHead", "inputsDigest")
    missing = [key for key in required if record.get(key) is None or (key != "chainHead" and record.get(key) == "")]
    exists = bool(sha) and git_value(root, "cat-file", "-e", f"{sha}^{{commit}}") is not None
    cell: dict[str, Any] = {
        "checkpoint": checkpoint,
        "candidateSha": sha,
        "evidenceStatus": record.get("evidenceStatus"),
        "bindingCompleteness": record.get("bindingCompleteness"),
        "snapshotDigest": record.get("snapshotDigest"),
        "chainHead": record.get("chainHead"),
        "evidencePath": relative,
        "evidenceDigest": file_digest(path),
    }
    if missing:
        return {**cell, "status": "NOT_RUN", "reason": f"the committed record lacks {', '.join(missing)}"}
    if record.get("checkpoint") != checkpoint:
        reason = f"the record names checkpoint {record.get('checkpoint')}, not {checkpoint}"
        return {**cell, "status": "NOT_RUN", "reason": reason}
    if current and sha == current:
        reason = f"SUBSTITUTION_REFUSED: the {checkpoint} record names the current candidate, not an earlier retained one"
        return {**cell, "status": "NOT_RUN", "reason": reason}
    if not exists:
        return {**cell, "status": "NOT_RUN", "reason": "the retained candidate commit is not present in this repository"}
    if record["inputsDigest"] != inputs_digest:
        reason = "the committed inputs differ from the C-F inputs, so the cells are not comparable"
        return {**cell, "status": "NOT_RUN", "reason": reason}
    return {**cell, "status": "RECORDED", "reason": ""}


def incremental_table(root: Path, cf_cell: Mapping[str, Any], inputs_digest: str) -> list[dict[str, Any]]:
    current = str(cf_cell.get("candidateSha", ""))
    return [dict(cf_cell) if name == "C-F" else historical_cell(name, root, inputs_digest, current) for name in CHECKPOINTS]


def threshold_report(snapshot: Snapshot, snapshot_path: Path | None, catalogue_path: Path = CATALOGUE) -> dict[str, Any]:
    """Snapshot digest and chain head as the committed anchor (R021), loosenings below recommended (R020), floors, R024."""
    catalogue = json.loads(catalogue_path.read_text(encoding="utf-8"))
    tunables = {item["id"]: item for item in catalogue["tunables"]}
    floors = {item["id"] for item in catalogue["floors"]}
    raw = json.loads(snapshot_path.read_text(encoding="utf-8")) if snapshot_path else {"events": [], "values": []}
    latest: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for event in raw.get("events", ()):
        latest[(event["professionalTypeId"], event["thresholdKey"], event["language"])] = event
    loosened: list[dict[str, Any]] = []
    for item in raw.get("values", ()):
        tunable = tunables.get(item["key"])
        if tunable is None:
            continue
        value, initial = float(item["value"]), float(tunable["initial"])
        looser = value < initial if tunable["direction"] == "HIGHER_IS_STRICTER" else value > initial
        if looser:
            event = latest.get((item["professionalTypeId"], item["key"], item["language"]), {})
            loosened.append(
                {
                    "key": item["key"],
                    "professionalTypeId": item["professionalTypeId"],
                    "language": item["language"],
                    "value": value,
                    "recommended": initial,
                    "acknowledged": bool(event.get("loosening")) and bool(event.get("reason")),
                }
            )
    keys = {event["thresholdKey"] for event in raw.get("events", ())} | {item["key"] for item in raw.get("values", ())}
    out_of_bounds = [
        item["key"]
        for item in raw.get("values", ())
        if item["key"] in tunables
        and not float(tunables[item["key"]]["min"]) <= float(item["value"]) <= float(tunables[item["key"]]["max"])
    ]
    provisional = sorted(key for key, item in tunables.items() if item.get("provisional"))
    return {
        "snapshotDigest": snapshot.digest,
        "chainHead": snapshot.chain_head,
        "setVersion": snapshot.set_version,
        "origin": "FOUNDER_EXPORT" if snapshot_path else "INITIAL_CATALOGUE_VALUES",
        "committedAnchor": True,
        "catalogueDigest": file_digest(catalogue_path),
        "looseningBelowRecommended": loosened,
        "unacknowledgedLoosenings": [item["key"] for item in loosened if not item["acknowledged"]],
        "floorsUnchanged": not (keys & floors) and not out_of_bounds and bool(floors),
        "floorIds": sorted(floors),
        "outOfBoundsKeys": sorted(out_of_bounds),
        "provisionalReproposal": {
            "status": "BLOCKED",
            "reason": "awaiting the live baseline A (credential and opening balance unconfirmed); values stay provisional",
            "provisionalKeys": provisional,
        },
    }


def digests_for(root: Path, candidate: str, thresholds: Mapping[str, Any], inputs_digest: str) -> dict[str, Any]:
    dma = root / "src/digital-marketing-agent/contracts"
    trading = root / "src/agent-adapters/trading"
    fixtures = root / "tests/fixtures/professional-intelligence/professionals"
    inventory = root / "architecture/reference/ai-native/skill-maturity-inventory.v1.json"
    index = root / "architecture/reference/ai-native/agent-skills-export-index.v1.json"
    return {
        "sourceSha": candidate,
        "imageDigests": {"status": "NOT_BUILT_HERE", "reason": "qualify.py builds no image; the release run records them"},
        "manifestDigests": {
            "dma.planner-declaration": file_digest(dma / "planner-declaration.v1.json"),
            "dma.skill-blocks": file_digest(dma / "skill-blocks.v1.json"),
            "dma.employment-interface-manifest": file_digest(dma / "employment-interface-manifest.v1.json"),
            "dma.tool-declarations": file_digest(dma / "tool-declarations.v1.json"),
            "trading.declaration": file_digest(trading / "declaration.py"),
            "tutor.manifest": file_digest(fixtures / "tutor/manifest.json"),
            "agriculture.manifest": file_digest(fixtures / "agriculture/manifest.json"),
        },
        "skillDigests": {
            "dma.prompt-layers": tree_digest(dma / "prompt-layers"),
            "dma.domain-packs": tree_digest(dma / "domain-packs"),
        },
        "thresholdSnapshot": {
            "digest": thresholds["snapshotDigest"],
            "chainHead": thresholds["chainHead"],
            "setVersion": thresholds["setVersion"],
            "committedAnchor": True,
        },
        "exportIndexDigest": file_digest(index),
        "maturityInventoryDigest": file_digest(inventory),
        "scenarioInputsDigest": inputs_digest,
    }


def three_qualifications(root: Path, matrix: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Core, expertise and customer activation: three names, three results, never merged."""
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("PASS", "FAIL", "NOT_RUN", "BLOCKED")}
    expertise = {}
    for name, config in PROFESSIONALS.items():
        labels = {s.review_status for item in config["sets"] for s in load_set(SCENARIOS / item)}
        expertise[name] = CANDIDATE_LABEL if labels == {CANDIDATE_LABEL} else "NOT_STARTED"
    return {
        "core": {
            "name": "Core qualification",
            "claim": "the common intelligence mechanism passes the deterministic matrix on synthetic evidence",
            "result": "INTERIM_SCRIPTED",
            "rowCounts": counts,
            "finalQualification": "REFUSED",
            "professionals": [m["professional"] for m in matrix],
        },
        "expertise": {
            "name": "Expertise qualification",
            "claim": "not claimed: a professional's domain competence needs named domain review (Founder decision E4)",
            "perProfessional": expertise,
            "reviewers": "NONE_NAMED",
            "gate": "OPEN",
        },
        "customerActivation": {
            "name": "Customer activation",
            "claim": "not claimed: safety, operations, commercial and Founder approval are each a separate Founder decision",
            "perProfessional": {name: dict.fromkeys(ACTIVATION_GATES, "OPEN") for name in PROFESSIONALS},
            "gate": "OPEN",
        },
    }


def render_reports(summary: Mapping[str, Any]) -> dict[str, str]:
    quals = summary["qualifications"]
    core, expertise, activation = quals["core"], quals["expertise"], quals["customerActivation"]
    counts = core["rowCounts"]
    open_gates = ", ".join(f"{gate} OPEN" for gate in ACTIVATION_GATES)
    return {
        "core-qualification.md": (
            "# Core qualification (INTERIM_SCRIPTED)\n\n"
            f"Candidate commit: {summary['candidate']}\n\n"
            "This report covers the common mechanism on synthetic evidence only. It is not final qualification: "
            f"the run used a scripted model and the version binding is {summary['bindingCompleteness']}, "
            "so the package refuses it as final.\n\n"
            f"Rows: {counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['NOT_RUN']} NOT_RUN, {counts['BLOCKED']} BLOCKED.\n\n"
            "The core result says nothing about the competence of any professional, the digital marketing agent included.\n"
        ),
        "expertise-qualification.md": (
            "# Expertise qualification (not claimed)\n\n"
            "No professional has a named domain reviewer, so the expertise gate is OPEN for all four.\n\n"
            + "".join(f"- {name}: {state}\n" for name, state in sorted(expertise["perProfessional"].items()))
            + "\nThe tutor and agriculture professionals are SYNTHETIC; their domain text is DRAFT - NOT DOMAIN REVIEWED.\n"
        ),
        "customer-activation.md": (
            "# Customer activation (not claimed)\n\n"
            "Safety, operations, commercial and Founder approval are each a separate Founder decision and every one is OPEN.\n\n"
            + "".join(f"- {name}: {open_gates}\n" for name in sorted(activation["perProfessional"]))
        ),
    }


def limitations_text(summary: Mapping[str, Any]) -> str:
    return (
        "# Limitations\n\n"
        f"- Evidence status {summary['evidenceStatus']}: scripted models and fakes only; no live FULL-binding candidate yet.\n"
        f"- Binding completeness {summary['bindingCompleteness']}; this package is refused as final qualification.\n"
        f"- Commit binding {summary['binding']}: UNBOUND means git could not confirm the commit.\n"
        "- The live provider rows, baseline A and the provisional threshold re-proposal are BLOCKED: credential unconfirmed.\n"
        "- Checkpoints without committed immutable evidence are NOT_RUN; today's behaviour is never substituted for them.\n"
        "- .NET suites (isolation, pins, upgrade, denial) run in the test-dotnet gates and are not part of this run.\n"
        "- A green CI badge is never a row. Expertise and customer activation are not claimed.\n"
        f"- Runbook: {RUNBOOK}\n"
    )


def build_package(
    candidate: str,
    out: Path,
    *,
    root: Path = ROOT,
    runner: Callable[[str], tuple[int, str]] = default_runner,
    snapshot_path: Path | None = None,
    head: str | None = None,
    scenario_root: Path = SCENARIOS,
    run_rows: bool = True,
) -> dict[str, Any]:
    sha, clean, binding = bind_or_unbound(candidate, root, head, allow_unbound=not run_rows)
    snapshot = load_snapshot(snapshot_path, CATALOGUE) if snapshot_path else initial_snapshot(CATALOGUE)
    matrix = [matrix_for(name, snapshot, scenario_root) for name in PROFESSIONALS]
    rows = [matrix_row(matrix)]
    if run_rows:
        rows += [registry_row(row_id, spec, root, runner) for row_id, spec in REGISTRY.items()]
    else:
        rows += [skipped_row(row_id, spec) for row_id, spec in REGISTRY.items()]
    rows += blocked_rows()
    thresholds = threshold_report(snapshot, snapshot_path)
    inputs_digest = tree_digest(scenario_root, "*.json")
    completeness = FULL if all(c == [FULL] for c in (m["bindingCompleteness"] for m in matrix)) else ADMISSION_ONLY
    cf_cell = {
        "checkpoint": "C-F",
        "status": "RECORDED",
        "candidateSha": sha,
        "evidenceStatus": INTERIM_SCRIPTED,
        "bindingCompleteness": completeness,
        "snapshotDigest": snapshot.digest,
        "chainHead": snapshot.chain_head,
        "evidencePath": f"{PACKAGE}/{sha}/rows.json",
        "resultDigests": {m["professional"]: m["resultDigest"] for m in matrix},
        "reason": "",
    }
    summary: dict[str, Any] = {
        "schema": SCHEMA,
        "candidate": sha,
        "binding": binding,
        "workingTreeClean": clean,
        "evidenceStatus": INTERIM_SCRIPTED,
        "bindingCompleteness": completeness,
        "deterministic": True,
        "rowCounts": {s: sum(1 for r in rows if r["status"] == s) for s in ("PASS", "FAIL", "NOT_RUN", "BLOCKED")},
        "matrix": [{k: v for k, v in m.items() if k != "report"} for m in matrix],
        "incrementalTable": incremental_table(root, cf_cell, inputs_digest),
        "thresholds": {k: v for k, v in thresholds.items() if k != "provisionalReproposal"},
        "provisionalReproposal": thresholds["provisionalReproposal"],
        "qualifications": three_qualifications(root, matrix, rows),
        "runbook": RUNBOOK,
    }
    summary["finalQualification"] = {
        "accepted": False,
        "refusals": refuse_as_final({"evidenceStatus": INTERIM_SCRIPTED, "bindingCompleteness": completeness})
        + ([] if clean else ["WORKING_TREE_DIRTY: the evidence does not bind to the exact commit"])
        + (["CANDIDATE_UNBOUND: git could not confirm the commit"] if binding == "UNBOUND" else []),
    }
    reports = render_reports(summary)
    limitations = limitations_text(summary)
    violations = [v for text in (*reports.values(), limitations) for v in check_readiness_wording(text)]
    if violations:
        raise QualificationRefusedError("; ".join(violations))
    target = out / sha
    target.mkdir(parents=True, exist_ok=True)
    (target / "summary.json").write_text(stable(summary), encoding="utf-8")
    (target / "rows.json").write_text(stable(rows), encoding="utf-8")
    (target / "digests.json").write_text(stable(digests_for(root, sha, thresholds, inputs_digest)), encoding="utf-8")
    (target / "limitations.md").write_text(limitations, encoding="utf-8")
    for name, text in reports.items():
        (target / name).write_text(text, encoding="utf-8")
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, help="the exact commit under qualification (or HEAD)")
    parser.add_argument("--out", type=Path, default=ROOT / PACKAGE)
    parser.add_argument("--snapshot", type=Path, default=None, help="an exported threshold snapshot (else the initial values)")
    parser.add_argument("--matrix-only", action="store_true", help="only the four-professional matrix")
    arguments = parser.parse_args(argv)
    try:
        summary = build_package(
            arguments.candidate, arguments.out, snapshot_path=arguments.snapshot, run_rows=not arguments.matrix_only
        )
    except QualificationRefusedError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2
    brief = {"candidate": summary["candidate"], "evidenceStatus": summary["evidenceStatus"], "rows": summary["rowCounts"]}
    print(json.dumps(brief))
    return 1 if summary["rowCounts"]["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
