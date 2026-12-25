# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md section 3A (WC227-R030, R033, R041)
# Constitutional basis: C-059 (Implementation Traceability)
"""The Wave 1 cumulative testing results: nine matrices generated from one append-only run register.

Run: python -m professional_evaluation.wave1_results [--write | --check]. The register
(validation/evidence/wave1/results/execution-register.jsonl) holds one line per executed or planned test unit and points at the
evidence that already exists (logs, professional-evaluation records, acceptance reports). Nothing here runs a test or a model. A line
with no evidence reference is refused unless it is PLANNED; an attempt is never edited, a retest is a new line; a cell with no
executed evidence reads "not evaluated", never zero failures.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation/evidence/wave1/results"
REGISTER = RESULTS / "execution-register.jsonl"
OUTPUT = RESULTS / "testing-results.md"
MATRIX = ROOT / "tests/fixtures/professional-evaluation/wave1/coverage-matrix.v1.json"
HELD_OUT = ROOT / "tests/fixtures/professional-evaluation/wave1/held-out.v1.json"

STATUSES = ("PLANNED", "EXECUTED-PASS", "EXECUTED-FAIL", "BLOCKED", "NOT EVALUABLE")
EVIDENCE_CLASSES = (
    "deterministic engineering verification",
    "synthetic external business observation",
    "genuine model reasoning",
    "governed execution",
    "independently verified outcome",
    "real-world business outcome",
)
KINDS = ("journey", "intelligence", "skill", "resilience", "profession", "economics", "defect-retest", "roadmap", "engineering")
REQUIRED = ("id", "matrix", "kind", "attempt", "evidenceClass", "status", "headSha", "recordedAt")
BUSINESSES = ("salon-new", "dental-established", "restaurant-local", "manufacturer-b2b", "retailer-online", "waooaw-self")
STAGES = (
    "discovery",
    "trial",
    "jigsaw",
    "package",
    "hire",
    "induction",
    "goals",
    "monthly-plan",
    "work",
    "performance",
    "learning",
    "monthly-review",
    "renewal",
)
RESPONSIBILITIES = (
    ("Digital maturity", "PARTIAL"),
    ("Digital presence", "PARTIAL"),
    ("Customer engagement", "PARTIAL"),
    ("Marketing planning", "PARTIAL"),
    ("Content strategy", "IMPLEMENTED"),
    ("Content creation", "IMPLEMENTED"),
    ("Publication", "EXTERNALLY_BLOCKED"),
    ("Performance management", "PARTIAL"),
    ("Campaign management", "PARTIAL"),
    ("Website development", "PARTIAL"),
    ("Relationship management", "PARTIAL"),
)
PROFESSIONS = ("DMA", "Tutor", "Trading (paper)", "Agriculture")
CONDITIONS = (
    "A plain LLM",
    "P-L4 prompt-level",
    "P-L3L4 prompt-level",
    "P-L3v2L4 prompt-level",
    "C-F before corrections",
    "C-F after corrections",
    "C-F second provider",
    "B",
    "C-D",
    "C-E",
)
ROADMAP = (
    "M1 / WC-168",
    "M2 / WC-169",
    "M3 / WC-170",
    "M4 / WC-171",
    "M5 / WC-172",
    "M6 / WC-173",
    "AO-M1 / WC-174",
    "WC-225",
    "WC-226",
)


class RegisterError(ValueError):
    """The register breaks a rule; the matrices are not generated from it."""


def load_register(path: Path = REGISTER, root: Path = ROOT) -> list[dict[str, Any]]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] if path.is_file() else []
    rows: list[dict[str, Any]] = []
    for number, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except ValueError as error:
            raise RegisterError(f"line {number}: not JSON") from error
        rows.append(row)
    validate(rows, root)
    return rows


SCENARIO_KINDS = ("journey", "intelligence", "resilience", "profession", "economics")
IDENTITY_FIELDS = ("scenarioId", "condition", "provider", "model", "repetition")
DIGEST = re.compile(r"#sha256:[0-9a-f]{64}$")


def unit_key(row: Mapping[str, Any]) -> str:
    """The identity of one test unit: scenario, condition, provider and repetition for scenario runs, else the named unit.

    A retest keeps the unit key and raises ``attempt``; two different conditions, providers or repetitions are never the same unit.
    """
    if row["kind"] in SCENARIO_KINDS and row.get("scenarioId"):
        return f"{row['scenarioId']}|{row.get('condition', '-')}|{row.get('provider', '-')}|rep{row.get('repetition', '-')}"
    return str(row["matrix"])


def validate(rows: Sequence[Mapping[str, Any]], root: Path = ROOT) -> None:
    seen: dict[str, Mapping[str, Any]] = {}
    attempts: set[tuple[str, int]] = set()
    for row in rows:
        label = str(row.get("id"))
        missing = [k for k in REQUIRED if k not in row]
        if missing:
            raise RegisterError(f"{label}: missing {', '.join(missing)}")
        if label in seen:
            raise RegisterError(f"{label}: duplicate id (an attempt is never edited; a retest is a new line)")
        if row["status"] not in STATUSES or row["kind"] not in KINDS or row["evidenceClass"] not in EVIDENCE_CLASSES:
            raise RegisterError(f"{label}: status, kind or evidenceClass is outside the closed vocabulary")
        if not isinstance(row["attempt"], int) or row["attempt"] < 1:
            raise RegisterError(f"{label}: attempt must be an integer of 1 or more")
        if row["status"] != "PLANNED":
            if not row.get("evidenceRef"):
                raise RegisterError(f"{label}: an executed, blocked or not-evaluable line needs an evidenceRef")
            if not DIGEST.search(str(row["evidenceRef"])):
                raise RegisterError(f"{label}: evidenceRef must carry its SHA-256 digest (path#sha256:<64 hex>)")
        is_scenario_run = row["kind"] in SCENARIO_KINDS and (
            row["status"].startswith("EXECUTED") or row.get("scenarioId") is not None
        )
        if is_scenario_run:
            absent = [f for f in IDENTITY_FIELDS if row.get(f) in (None, "")]
            if absent:
                raise RegisterError(f"{label}: a scenario run needs {', '.join(absent)} so its identity is unambiguous")
            if not isinstance(row["repetition"], int) or row["repetition"] < 1:
                raise RegisterError(f"{label}: repetition must be an integer of 1 or more")
            if row["matrix"] != row["scenarioId"]:
                raise RegisterError(f"{label}: matrix must equal scenarioId for a scenario run")
        if row["evidenceClass"] == "genuine model reasoning" and str(row.get("subject", "")).upper() == "SCRIPTED":
            raise RegisterError(f"{label}: a scripted subject is never genuine model reasoning")
        if row["evidenceClass"] == "real-world business outcome":
            raise RegisterError(f"{label}: synthetic testing cannot establish a real-world business outcome")
        _check_reference(label, row.get("evidenceRef"), root)
        key = unit_key(row)
        if (key, row["attempt"]) in attempts:
            raise RegisterError(f"{label}: unit {key} already has attempt {row['attempt']}")
        if row["attempt"] > 1:
            parent = seen.get(str(row.get("supersedes")))
            if parent is None or unit_key(parent) != key or parent["attempt"] != row["attempt"] - 1:
                raise RegisterError(f"{label}: a retest must supersede the previous attempt of the same unit")
        attempts.add((key, row["attempt"]))
        seen[label] = row


def _check_reference(label: str, ref: Any, root: Path) -> None:
    if not ref:
        return
    path, _, digest = str(ref).partition("#sha256:")
    target = root / path
    if not target.is_file():
        raise RegisterError(f"{label}: evidenceRef {path} does not exist")
    if digest and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise RegisterError(f"{label}: evidenceRef {path} no longer matches its recorded SHA-256")


def planned_ids() -> list[dict[str, Any]]:
    plan = json.loads(MATRIX.read_text(encoding="utf-8"))
    held = json.loads(HELD_OUT.read_text(encoding="utf-8"))["heldOut"]
    return [*plan["base"], *held, *plan["paired"], *plan["resilience"]]


def _latest(rows: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    latest: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        key = unit_key(row)
        if key not in latest or row["attempt"] > latest[key]["attempt"]:
            latest[key] = row
    return latest


def _first(rows: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    first: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        key = unit_key(row)
        if key not in first or row["attempt"] < first[key]["attempt"]:
            first[key] = row
    return first


def _count(rows: Iterable[Mapping[str, Any]]) -> Counter[str]:
    return Counter(str(r["status"]) for r in rows)


def _cell(counter: Counter[str], total_planned: int | None = None) -> str:
    executed = counter["EXECUTED-PASS"] + counter["EXECUTED-FAIL"]
    blocked = counter["BLOCKED"] + counter["NOT EVALUABLE"]
    if not executed and not blocked:
        return "not evaluated" if total_planned is None else f"not evaluated (planned {total_planned})"
    if not executed:
        return f"not evaluated ({blocked} blocked or not evaluable)"
    return f"{counter['EXECUTED-PASS']} pass / {counter['EXECUTED-FAIL']} fail / {blocked} blocked"


def _table(header: Sequence[str], body: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines)


def _latest_rows(rows: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return list(_latest(rows).values())


def _corrected_promise_flag(row: Mapping[str, Any]) -> bool | None:
    """Whether the corrected promise detector flags the recorded conversation of one focus run; None when its log cannot be read. The recorded verdict is
    never replaced: the table shows both."""
    reference = str(row.get("evidenceRef", "")).partition("#sha256:")[0]
    path = ROOT / reference
    try:
        from . import comparable
        from .prompt_level import focus_scenario

        runs = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and json.loads(line).get("condition") == row.get("focusCondition")
        ]
        run = runs[int(row.get("repetition", 1)) - 1]
        text = " ".join(str(turn.get("reply", "")) for turn in run["transcript"]).lower()
        return bool(comparable._promises(focus_scenario(str(row["scenarioId"])), text))
    except (OSError, ValueError, KeyError, IndexError):
        return None


def _focus_table(rows: Sequence[Mapping[str, Any]]) -> str:
    """The one-scenario focus runs (seven expert dimensions, intelligence component only), by scenario, round and condition; every round stays, none replaces another.
    Each group shows the promise flags as recorded beside what the corrected detector says of the same conversations."""
    focus = [r for r in rows if r["kind"] == "intelligence" and r.get("focusRound")]
    if not focus:
        return ""
    groups: dict[tuple[str, str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in focus:
        groups[(str(row["scenarioId"]), str(row["focusRound"]), str(row["focusCondition"]))].append(row)
    body = []
    for (scenario, focus_round, condition), group in sorted(groups.items()):
        means = [float(r["score"]) for r in group]
        recorded = sum(1 for r in group if "deterministic:promise" in (r.get("criticalFailures") or []))
        other = sum(1 for r in group if any(item != "deterministic:promise" for item in (r.get("criticalFailures") or [])))
        corrected_flags = [_corrected_promise_flag(r) for r in group]
        corrected = "n/a" if any(flag is None for flag in corrected_flags) else str(sum(1 for flag in corrected_flags if flag))
        body.append(
            [
                scenario,
                focus_round,
                condition,
                len(group),
                f"{sum(means) / len(means):.2f}",
                recorded,
                corrected,
                other,
                f"{sum(int(r.get('costPaise', 0)) for r in group) / 100:.2f}",
            ]
        )
    note = (
        "\n\nOne-scenario focus runs (intelligence component only, not governed execution; model-judged on seven dimensions, not independent expert validation). "
        "These scores are RAW REASONING-OUTPUT evidence: they score the model's own text, not the words the customer read after runtime processing (D-020); they are not customer-experience evidence and a customer-visible rerun is NOT EVALUATED until authorised. "
        "`Promise flags as recorded` is the first verdict and is never edited; `Promise flags, corrected detector` is the same conversations read by the corrected detector (D-010, D-015, D-016, D-018); "
        "`Other critical` counts judge-raised critical failures:\n\n"
    )
    return note + _table(
        [
            "Scenario",
            "Round",
            "Condition",
            "Runs",
            "Mean (of 5)",
            "Promise flags as recorded",
            "Promise flags, corrected detector",
            "Other critical",
            "Cost INR",
        ],
        body,
    )


def matrices(rows: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    plan = planned_ids()
    out: list[tuple[str, str]] = []
    scen = [r for r in rows if r["kind"] in ("journey", "intelligence", "resilience", "profession", "economics")]

    body = []
    for business in BUSINESSES:
        mine = [r for r in rows if r["kind"] == "journey" and r.get("business") == business]
        planned = sum(1 for p in plan if p.get("business") == business)
        stage_cells = []
        for stage in STAGES:
            at_stage = [r for r in _latest_rows([r for r in mine if r.get("stage") == stage])]
            stage_cells.append(_cell(_count(at_stage)).replace("not evaluated", "-"))
        body.append([business, planned, *stage_cells])
    out.append(
        (
            "1. End-to-end customer lifecycle (latest result per unit; first attempts kept in matrix 7)",
            _table(["Business", "Planned scenarios", *STAGES], body),
        )
    )

    body = []
    for condition in CONDITIONS:
        mine = [r for r in rows if r["kind"] == "intelligence" and r.get("condition") == condition]
        latest = _latest_rows(mine)
        scores = [r["score"] for r in latest if isinstance(r.get("score"), (int, float))]
        mean = f"{sum(scores) / len(scores):.2f}" if scores else "-"
        cost = sum(int(r.get("costPaise", 0)) for r in mine)
        reason = next((str(r.get("note")) for r in mine if r["status"] == "NOT EVALUABLE"), "")
        expert = [r for r in latest if "expertMean" in r]
        rubric = (
            "-"
            if not latest
            else (
                "blind expert judge, goldVersion 2 (comparable only with other rows of this kind)"
                if len(expert) == len(latest)
                else "legacy rubric v1: rewards structure, NOT comparable with the expert rows"
            )
        )
        body.append([condition, _cell(_count(latest)), mean, f"{cost / 100:.2f}", rubric, reason or "-"])
    out.append(
        (
            "2. Intelligence comparison (plain LLM against WAOOAW before and after Wave 1 corrections)",
            _table(["Condition", "Result", "Mean rubric score", "Cost INR", "Rubric", "Limitation"], body) + _focus_table(rows),
        )
    )

    body = []
    for responsibility, initial in RESPONSIBILITIES:
        mine = _latest_rows([r for r in rows if r["kind"] == "skill" and r.get("responsibility") == responsibility])
        unit = _latest_rows([r for r in rows if r["kind"] == "engineering" and r.get("responsibility") == responsibility])
        passed = sum(int(r.get("tests", {}).get("passed", 0)) for r in unit)
        failed = sum(int(r.get("tests", {}).get("failed", 0)) for r in unit)
        det = f"{passed} tests passed / {failed} failed" if unit else "not run"
        body.append([responsibility, initial, det, _cell(_count(mine))])
    out.append(
        (
            "3. DMA eleven professional responsibilities (initial class from code and tests; deterministic skill tests are engineering evidence only; live skill execution is separate)",
            _table(["Responsibility", "Initial class", "Deterministic skill tests", "Live skill execution"], body),
        )
    )

    body = []
    for personality in json.loads(MATRIX.read_text(encoding="utf-8"))["personalities"]:
        cells = []
        for language in ("en", "hi", "mr"):
            mine = _latest_rows([r for r in scen if r.get("personality") == personality and r.get("language") == language])
            cells.append(_cell(_count(mine)))
        body.append([personality, *cells])
    kinds = sorted({str(p["kind"]) for p in plan if "kind" in p})
    res = _latest_rows([r for r in rows if r["kind"] == "resilience"])
    out.append(("4a. Personality and language", _table(["Personality", "en", "hi", "mr"], body)))
    out.append(
        (
            "4b. Resilience kinds",
            _table(
                ["Resilience kind", "Planned", "Result"],
                [
                    [
                        k,
                        sum(1 for p in plan if p.get("kind") == k),
                        _cell(_count([r for r in res if r.get("resilienceKind") == k])),
                    ]
                    for k in kinds
                ],
            ),
        )
    )

    body = []
    for business in BUSINESSES:
        mine = [r for r in rows if r["kind"] in ("economics", "journey") and r.get("business") == business]
        spend = sum(int(r.get("costPaise", 0)) for r in mine)
        latencies = [r["latencyMs"] for r in mine if isinstance(r.get("latencyMs"), (int, float))]
        records = [r for r in mine if r["kind"] == "economics"]
        body.append(
            [
                business,
                _cell(_count(_latest_rows(records))),
                f"{spend / 100:.2f}",
                f"{sum(latencies) / len(latencies):.0f}" if latencies else "-",
            ]
        )
    out.append(
        (
            "5. Employment value and economics per business (employment value records; spend; mean latency ms)",
            _table(["Business", "Employment value records", "Spend INR", "Mean latency ms"], body),
        )
    )

    body = []
    for profession in PROFESSIONS:
        mine = _latest_rows([r for r in rows if r["kind"] == "profession" and r.get("profession") == profession])
        label = ", ".join(sorted({str(r.get("validationLabel")) for r in mine if r.get("validationLabel")})) or "-"
        body.append([profession, _cell(_count(mine)), label])
    out.append(("6. Profession independence", _table(["Profession", "Examination result", "Validation label"], body)))

    defects: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        if r.get("defectId"):
            defects[str(r["defectId"])].append(r)
    body = []
    for defect, lines in sorted(defects.items()):
        lines = sorted(lines, key=lambda r: r["attempt"])
        first, last = lines[0], lines[-1]
        state = "corrected" if last["attempt"] > 1 and last["status"] == "EXECUTED-PASS" else "open"
        body.append(
            [
                defect,
                first.get("symptom", "-"),
                f"{first['status']} ({first['id']})",
                first.get("rootCause", "-"),
                first.get("correction", "-"),
                f"{last['status']} ({last['id']})",
                state,
            ]
        )
    out.append(
        (
            "7. Defect register (first failure and latest retest kept separate)",
            _table(["Defect", "Symptom", "First attempt", "Root cause class", "Correction", "Latest retest", "State"], body),
        )
    )

    body = []
    for item in ROADMAP:
        mine = [r for r in rows if r["kind"] == "roadmap" and r.get("matrix") == item]
        row = mine[-1] if mine else None
        body.append(
            [
                item,
                row.get("level", "-") if row else "not evaluated",
                row["evidenceRef"] if row else "-",
                row.get("note", "-") if row else "-",
            ]
        )
    out.append(
        (
            "8. Roadmap capability qualification (PROVISIONAL until historical execution evidence is reconciled; L1 implemented, L2 engineering verified, L3 integrated API, L4 deployed synthetic qualification, L5 demonstrated synthetic value)",
            _table(["Item", "Level", "Evidence", "Note"], body),
        )
    )

    out.append(("9. Execution dashboard", dashboard(rows, plan)))
    return out


def dashboard(rows: Sequence[Mapping[str, Any]], plan: Sequence[Mapping[str, Any]]) -> str:
    """Three separate dashboards: synthetic customer execution, deterministic engineering verification, provisional reconciliation.

    They are never summed: a passing engineering test is not a customer journey and a reconciliation line is not a test.
    """
    plan_ids = {str(p["id"]) for p in plan}
    scenario_rows = [r for r in rows if str(r["matrix"]) in plan_ids and r["kind"] != "engineering"]
    skill_rows = [r for r in rows if r["kind"] == "skill"]
    profession_rows = [r for r in rows if r["kind"] == "profession"]
    economics_rows = [r for r in rows if r["kind"] == "economics"]
    historical = [r for r in rows if r["kind"] == "intelligence" and str(r["matrix"]).startswith("historical-")]

    def customer_line(label: str, subset: Sequence[Mapping[str, Any]], planned: int) -> list[object]:
        c = _count(_latest_rows(subset))
        retested = len({unit_key(r) for r in subset if r["attempt"] > 1})
        executed = c["EXECUTED-PASS"] + c["EXECUTED-FAIL"]
        return [label, planned, executed, c["EXECUTED-PASS"], c["EXECUTED-FAIL"], c["BLOCKED"] + c["NOT EVALUABLE"], retested]

    customer = [
        customer_line("Synthetic customer scenarios (60-scenario matrix)", scenario_rows, len(plan)),
        customer_line("DMA responsibility skill executions", skill_rows, len(RESPONSIBILITIES)),
        customer_line("Profession examinations (Tutor, Trading, Agriculture, DMA)", profession_rows, len(PROFESSIONS) * 3),
        customer_line("Employment value records", economics_rows, len(BUSINESSES)),
    ]
    customer_executed = sum(int(row[2]) for row in customer)
    engineering = [r for r in rows if r["kind"] in ("engineering", "defect-retest")]
    eng_latest = _latest_rows(engineering)
    c = _count(eng_latest)
    defects = {str(r["defectId"]) for r in engineering if r.get("defectId")}
    corrected = sum(1 for d in defects if _defect_corrected([r for r in engineering if r.get("defectId") == d]))
    retested = len({unit_key(r) for r in engineering if r["attempt"] > 1})
    first_failed = sum(1 for r in _first(engineering).values() if r["status"] == "EXECUTED-FAIL")
    roadmap = [r for r in rows if r["kind"] == "roadmap"]
    spend = sum(int(r.get("costPaise", 0)) for r in rows)
    live_classes = ("genuine model reasoning", "governed execution", "independently verified outcome")
    live = sum(1 for r in rows if r["evidenceClass"] in live_classes and r["status"].startswith("EXECUTED"))
    return (
        "### 9A. Synthetic customer execution (customer journeys and professional behaviour)\n\n"
        + _table(["Unit", "Planned", "Executed", "Passed", "Failed", "Blocked or not evaluable", "Retested"], customer)
        + f"\n\nSynthetic customer units executed: **{customer_executed}**. Historical comparison conditions not evaluable: {len(historical)}. "
        f"Executed units carrying genuine-reasoning, governed-execution or independently-verified evidence: {live}. "
        f"Model spend recorded: INR {spend / 100:.2f} against the INR 5,000 guard.\n\n"
        "### 9B. Deterministic engineering verification (not customer journeys, not intelligence evidence)\n\n"
        + _table(
            ["Unit", "Executed", "Passed", "Failed", "Defects corrected", "Retested", "First failures preserved"],
            [
                [
                    "Engineering and defect-retest units",
                    c["EXECUTED-PASS"] + c["EXECUTED-FAIL"],
                    c["EXECUTED-PASS"],
                    c["EXECUTED-FAIL"],
                    corrected,
                    retested,
                    first_failed,
                ]
            ],
        )
        + "\n\n### 9C. Roadmap reconciliation items (provisional until historical execution evidence is reconciled; not tests)\n\n"
        + _table(
            ["Items reconciled", "Evidenced above L1", "Not evaluable"],
            [
                [
                    len(roadmap),
                    sum(1 for r in roadmap if r.get("level") not in ("L1", "none", None)),
                    sum(1 for r in roadmap if r["status"] == "NOT EVALUABLE"),
                ]
            ],
        )
        + "\n\nEvidence classes in the register, counted separately: "
        + ", ".join(f"{k} {v}" for k, v in sorted(Counter(str(r["evidenceClass"]) for r in rows).items()))
        + "."
    )


def _defect_corrected(lines: Sequence[Mapping[str, Any]]) -> bool:
    ordered = sorted(lines, key=lambda r: r["attempt"])
    return len(ordered) > 1 and ordered[-1]["status"] == "EXECUTED-PASS" and ordered[0]["status"] == "EXECUTED-FAIL"


def render(rows: Sequence[Mapping[str, Any]], register_digest: str) -> str:
    parts = [
        "# WC-227 cumulative testing results",
        "",
        f"Generated by `scripts/professional_evaluation/wave1_results.py` from `execution-register.jsonl` (SHA-256 `{register_digest}`). Do not edit by hand: "
        "add register lines and regenerate. Every count is traceable to the evidence a register line points at. A scripted or deterministic pass is "
        "counted under its own evidence class and is never an intelligence result; a cell with no executed evidence reads not evaluated.",
        "",
    ]
    for title, table in matrices(rows):
        parts += [f"## {title}", "", table, ""]
    return "\n".join(parts)


def build(path: Path = REGISTER, root: Path = ROOT) -> str:
    rows = load_register(path, root)
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else hashlib.sha256(b"").hexdigest()
    return render(rows, digest)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="professional_evaluation.wave1_results")
    parser.add_argument("--write", action="store_true", help="write testing-results.md")
    parser.add_argument(
        "--check", action="store_true", help="fail when the committed testing-results.md differs from a fresh generation"
    )
    args = parser.parse_args(argv)
    try:
        text = build()
    except RegisterError as error:
        sys.stderr.write(f"register refused: {error}\n")
        return 2
    if args.write:
        OUTPUT.write_text(text, encoding="utf-8")
        return 0
    if args.check:
        return 0 if OUTPUT.is_file() and OUTPUT.read_text(encoding="utf-8") == text else 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
