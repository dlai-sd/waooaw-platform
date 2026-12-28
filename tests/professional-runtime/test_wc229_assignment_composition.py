"""WC229-R041: how far each T7 assignment composes from the capabilities that are actually declared, through the planner's own composition code. The declared part must
form a runnable workstream; the steps with no declared capability are named, so no assignment is reported as composable when it is not."""

import json
from pathlib import Path
from typing import Any

from intelligence.composition import build_workstream, fits_in_run
from planner_declaration import PlannerDeclaration
from tool_loop import DocumentDeclarations
from trial_tools import TrialToolSet

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"


def load(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


ASSIGNMENTS = load("assignments.v1.json")["assignments"]
INVENTORY = {r["id"]: r for r in load("capability-inventory.v1.json")["capabilities"]}
EXPECTED_UNDECLARED = {
    "MONTH_OF_ORGANIC_MARKETING": ["EC-10", "EC-12", "EC-22"],
    "FILL_CAPACITY": ["EC-17"],
    "REPUTATION_RECOVERY": ["EC-22"],
    "OFFER_LAUNCH": ["EC-12", "EC-23"],
    "QUARTERLY_REVIEW": ["EC-22"],
}


def declaration() -> PlannerDeclaration:
    document = load("planner-declaration.v1.json")
    document.setdefault("intelligence", {})["employedCapabilities"] = "on"
    document = {**document, "capabilities": [*document["capabilities"], *load("employed-capabilities.v1.json")["capabilities"]]}
    return PlannerDeclaration.from_document(
        document, DocumentDeclarations(load("tool-declarations.v1.json")), TrialToolSet.from_document(load("trial-tools.v1.json"))
    )


def test_the_declared_steps_of_every_assignment_form_a_runnable_workstream_that_fits_in_a_run_and_the_undeclared_ones_are_named() -> (
    None
):
    planner = declaration()
    for assignment in ASSIGNMENTS:
        steps = [step["id"] for step in assignment["steps"]]
        declared = [INVENTORY[s]["declarationId"] for s in steps if INVENTORY[s]["status"] == "DECLARED"]
        undeclared = [s for s in steps if INVENTORY[s]["status"] != "DECLARED"]
        assert undeclared == EXPECTED_UNDECLARED[assignment["id"]], assignment["id"]
        workstream = build_workstream(planner, assignment["id"], [{"capabilityId": c} for c in declared])
        assert list(workstream.order) == declared and fits_in_run(planner, workstream, 12)
