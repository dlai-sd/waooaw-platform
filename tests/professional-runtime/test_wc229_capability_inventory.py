"""WC229-R040 (P1.7): the target inventory has the 26 rows of specification T6, each complete; the declaration equals the inventory for what is declared; nothing
is declared that the inventory does not name; no capability is granted a standing rule (A3); a row that is not buildable says why."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
INVENTORY = json.loads((CONTRACTS / "capability-inventory.v1.json").read_text(encoding="utf-8"))["capabilities"]
DECLARED = json.loads((CONTRACTS / "employed-capabilities.v1.json").read_text(encoding="utf-8"))["capabilities"]
SPEC = (ROOT / "architecture/reference/components/dma-professional-competency-wc229-specification.md").read_text(encoding="utf-8")
SCHEMAS = {path.name.removesuffix(".schema.json") for path in (CONTRACTS / "proposal-payloads").glob("*.json")}


def test_the_inventory_has_the_26_rows_of_the_specification_in_order_and_each_is_complete() -> None:
    spec_ids = [match.group(1) for match in re.finditer(r"^\| (EC-\d{2}) ", SPEC, re.M)]
    assert [row["id"] for row in INVENTORY] == spec_ids and len(spec_ids) == 26
    for row in INVENTORY:
        assert all(
            row[name] for name in ("capability", "trigger", "actions", "output", "maxAutonomy", "today", "phase", "status")
        ), row["id"]


def test_every_payload_type_a_row_names_exists_unless_the_row_says_it_is_new() -> None:
    for row in INVENTORY:
        missing = [name for name in row["outputPayloadTypes"] if name not in SCHEMAS]
        assert not missing or row["newPayloadType"], (row["id"], missing)


def test_no_standing_rule_is_granted_and_a_target_row_states_what_it_waits_for() -> None:
    assert not any(re.search(r"\bA3\b", row["maxAutonomy"]) for row in INVENTORY)
    assert all(row["blocking"] for row in INVENTORY if row["status"] == "TARGET")


def test_the_declaration_equals_the_inventory_for_what_is_declared_and_declares_nothing_else() -> None:
    declared_rows = {name: row for row in INVENTORY if row["status"] == "DECLARED" for name in row["declarationIds"]}
    assert set(declared_rows) == {entry["capabilityId"] for entry in DECLARED}
    for entry in DECLARED:
        row = declared_rows[entry["capabilityId"]]
        assert set(entry["actions"]) <= set(row["actions"]) and entry["trialSafe"] is False
