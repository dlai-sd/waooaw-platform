# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.7 (WC229-R040)
# Constitutional basis: C-059
"""WC229-R040: every employed capability the declaration holds is a real, declared skill operation whose output payload types are the ones the specification's row
names (T6), and the inventory says what it is."""

import importlib
import json
import pkgutil
from pathlib import Path

import digital_marketing

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
INVENTORY = {
    row["id"]: row for row in json.loads((CONTRACTS / "capability-inventory.v1.json").read_text(encoding="utf-8"))["capabilities"]
}
DECLARED = json.loads((CONTRACTS / "employed-capabilities.v1.json").read_text(encoding="utf-8"))["capabilities"]
TOOLS = {
    (e["skillId"], e["skillVersion"], e["operation"])
    for e in json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
}


def operation_payload_types() -> dict[tuple[str, str], set[str]]:
    found: dict[tuple[str, str], set[str]] = {}
    for module in pkgutil.iter_modules(digital_marketing.__path__):
        if module.name.startswith("skill_"):
            loaded = importlib.import_module(f"digital_marketing.{module.name}")
            for key, types in getattr(loaded, "PAYLOAD_TYPES", {}).items():
                found[key] = set(types.values())
    return found


def test_each_declared_capability_is_a_declared_operation_that_produces_what_its_inventory_row_names() -> None:
    produced = operation_payload_types()
    by_declaration = {name: row for row in INVENTORY.values() if row["status"] == "DECLARED" for name in row["declarationIds"]}
    assert set(by_declaration) == {entry["capabilityId"] for entry in DECLARED}
    for entry in DECLARED:
        assert (entry["skillId"], entry["skillVersion"], entry["operation"]) in TOOLS, entry["capabilityId"]
        row = by_declaration[entry["capabilityId"]]
        expected = {row["producedAs"].get(name, name) for name in row["outputPayloadTypes"]}
        assert produced[(entry["skillId"], entry["operation"])] & expected, entry["capabilityId"]
        assert entry["trialSafe"] is False and set(entry["actions"]) <= set(row["actions"])


def test_the_rows_not_yet_declared_are_the_ones_whose_first_phase_needs_an_executor_a_media_step_or_a_build() -> None:
    waiting = {key for key, row in INVENTORY.items() if row["status"] != "DECLARED"}
    assert {"EC-09", "EC-10", "EC-12", "EC-22"} <= waiting and {"EC-11", "EC-14", "EC-23"} <= waiting
