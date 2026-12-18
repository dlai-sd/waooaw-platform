from copy import deepcopy
from pathlib import Path

import yaml

from validate_requirement_ledger import (
    conformance_touched_contracts,
    contract_requirement_ids,
    file_digest,
    validate_ai_native_conformance,
    validate_changed_ledgers,
    validate_ledger,
)


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "work-contracts/WC-100-engineering-validation-efficiency.md"
LEDGER = ROOT / "work-contracts/WC-100-requirements.yaml"
WC109_CONTRACT = ROOT / "work-contracts/WC-109-agentic-validation-implementation.md"
WC109_LEDGER = ROOT / "work-contracts/WC-109-requirements.yaml"


def load_ledger() -> dict[str, object]:
    return yaml.safe_load(LEDGER.read_text(encoding="utf-8"))


def test_wc100_ledger_is_complete() -> None:
    requirement_ids = contract_requirement_ids(CONTRACT.read_text(encoding="utf-8"))

    assert requirement_ids == [f"WC100-R{number:03d}" for number in range(1, 34)]
    assert validate_ledger(load_ledger(), requirement_ids) == []


def test_wc109_ledger_is_bound_to_current_contract() -> None:
    contract = WC109_CONTRACT.read_text(encoding="utf-8")
    ledger = yaml.safe_load(WC109_LEDGER.read_text(encoding="utf-8"))

    assert validate_ledger(ledger, contract_requirement_ids(contract), file_digest(contract)) == []


def test_preimplementation_gate_rejects_incomplete_ledger() -> None:
    ledger = load_ledger()
    rows = ledger["requirements"]
    assert isinstance(rows, list)
    rows[0] = {"requirement_id": "WC100-R001"}

    violations = validate_ledger(ledger, contract_requirement_ids(CONTRACT.read_text(encoding="utf-8")))

    assert any("FIELD_MISSING" in violation for violation in violations)


def test_duplicate_and_invalid_vocabulary_are_rejected() -> None:
    ledger = load_ledger()
    rows = ledger["requirements"]
    assert isinstance(rows, list)
    duplicate = deepcopy(rows[0])
    duplicate["initial_state"] = "maybe"
    rows.append(duplicate)

    violations = validate_ledger(ledger, contract_requirement_ids(CONTRACT.read_text(encoding="utf-8")))

    assert any("REQUIREMENT_DUPLICATE" in violation for violation in violations)
    assert any("INITIAL_STATE_INVALID" in violation for violation in violations)


def test_implementation_free_contract_can_be_not_applicable() -> None:
    ledger = {
        "schema": "waooaw.requirement-evidence-ledger/v1",
        "work_contract": "WC-EXAMPLE",
        "contract_path": "work-contracts/WC-EXAMPLE.md",
        "contract_status": "APPROVED",
        "implementation_scope": False,
        "result": "NOT_APPLICABLE",
        "not_applicable_reason": "Knowledge-only contract with no implementation obligations.",
        "requirements": [],
    }

    assert validate_ledger(ledger, []) == []


def test_done_rejects_unresolved_rows() -> None:
    ledger = load_ledger()
    ledger["result"] = "DONE"

    violations = validate_ledger(ledger, contract_requirement_ids(CONTRACT.read_text(encoding="utf-8")))

    assert any("DONE_UNRESOLVED" in violation for violation in violations)


def test_done_accepts_direct_evidence_and_exact_founder_reservation() -> None:
    ledger = load_ledger()
    ledger["result"] = "DONE"
    rows = ledger["requirements"]
    assert isinstance(rows, list)
    for row in rows:
        assert isinstance(row, dict)
        row["result"] = "PASS"
        row["evidence_refs"] = [f"test-results/wc100/{row['requirement_id']}.json"]
    rows[22]["result"] = "FOUNDER_RESERVED"
    rows[22]["evidence_refs"] = ["work-contracts/WC-100-engineering-validation-efficiency.md#83-advisory-first-rollout"]

    assert validate_ledger(ledger, contract_requirement_ids(CONTRACT.read_text(encoding="utf-8"))) == []


def test_contract_digest_change_invalidates_ledger() -> None:
    contract = CONTRACT.read_text(encoding="utf-8")

    violations = validate_ledger(load_ledger(), contract_requirement_ids(contract), file_digest(contract + "changed"))

    assert violations == ["CONTRACT_STALE: ledger digest does not match the Work Contract"]


def test_changed_contract_requires_matching_ledger(tmp_path: Path) -> None:
    contracts = tmp_path / "work-contracts"
    contracts.mkdir()
    contract_path = contracts / "WC-200-example.md"
    contract_path.write_text("| WC200-R001 | Section 1 | obligation | test | PLANNED |\n", encoding="utf-8")

    violations = validate_changed_ledgers(tmp_path, ["work-contracts/WC-200-example.md"])

    assert violations == ["LEDGER_MISSING: work-contracts/WC-200-requirements.yaml"]


def test_changed_contract_uses_ledger_contract_path_with_companion_documents(tmp_path: Path) -> None:
    contracts = tmp_path / "work-contracts"
    contracts.mkdir()
    contract_path = contracts / "WC-200-example.md"
    contract = "| WC200-R001 | Section 1 | obligation | test | PLANNED |\n"
    contract_path.write_text(contract, encoding="utf-8")
    (contracts / "WC-200-product-matrix.md").write_text("supporting evidence\n", encoding="utf-8")
    ledger = {
        "schema": "waooaw.requirement-evidence-ledger/v1",
        "work_contract": "WC-200",
        "contract_path": "work-contracts/WC-200-example.md",
        "contract_digest": file_digest(contract),
        "implementation_scope": True,
        "result": "PLANNED",
        "requirements": [
            {
                "requirement_id": "WC200-R001",
                "source": "Section 1",
                "observable_outcome": "outcome",
                "component_owner": "owner",
                "evidence_class": "test",
                "test_path_or_plan": "tests/example.py",
                "initial_state": "new",
                "dependencies": "none",
                "completion_rule": "passes",
                "residual_risk": "none",
            }
        ],
    }
    (contracts / "WC-200-requirements.yaml").write_text(yaml.safe_dump(ledger), encoding="utf-8")

    violations = validate_changed_ledgers(
        tmp_path,
        [
            "work-contracts/WC-200-example.md",
            "work-contracts/WC-200-product-matrix.md",
            "work-contracts/WC-200-requirements.yaml",
        ],
    )

    assert violations == []


def conformance_contract(rows: dict[int, tuple[str, str]], marker: str = "YES") -> str:
    lines = [f"| WC300-R{number:03d} | Section 1 | obligation | test | PLANNED |" for number in range(1, 4)]
    lines += [
        "## AI-Native Conformance",
        f"**Touches a customer touchpoint or an agent skill:** {marker}",
        "| # | Rule | Met by requirement | Exemption (reason) |",
        "|---|---|---|---|",
    ]
    lines += [f"| {number} | Rule {number} | {met_by} | {reason} |" for number, (met_by, reason) in rows.items()]
    return "\n".join(lines) + "\n"


def full_rows() -> dict[int, tuple[str, str]]:
    return {number: ("R001, WC300-R002", "none") for number in range(1, 11)}


def test_conformance_section_with_ten_met_rules_passes() -> None:
    assert validate_ai_native_conformance(conformance_contract(full_rows()), "WC-300") == []


def test_touching_contract_without_the_section_fails() -> None:
    contract = "| WC300-R001 | Section 1 | obligation | test | PLANNED |\n**Touches a customer touchpoint or an agent skill:** YES\n"

    assert validate_ai_native_conformance(contract, "WC-300") == ["AI_NATIVE_CONFORMANCE_MISSING"]


def test_rows_must_name_an_existing_requirement_or_an_exemption_with_a_reason() -> None:
    rows = full_rows()
    rows[2] = ("R999", "")
    rows[3] = ("EXEMPT", "")
    del rows[4]
    rows[5] = ("EXEMPT", "no customer-facing output in this story")
    rows[6] = ("EXEMPT", "not needed")

    violations = validate_ai_native_conformance(conformance_contract(rows), "WC-300")

    assert violations == [
        "AI_NATIVE_RULE_UNMET:2",
        "AI_NATIVE_EXEMPTION_REASON_MISSING:3",
        "AI_NATIVE_RULE_UNMET:4",
        "AI_NATIVE_RULE_UNMET:6",
    ]


def test_contract_that_does_not_touch_needs_no_table_but_later_contracts_must_answer() -> None:
    assert validate_ai_native_conformance(conformance_contract({}, marker="NO"), "WC-300") == []
    assert validate_ai_native_conformance("| WC200-R001 | S | o | t | P |\n", "WC-200") == []
    assert validate_ai_native_conformance("| WC221-R001 | S | o | t | P |\n", "WC-221") == ["AI_NATIVE_CONFORMANCE_MISSING"]


def test_only_changed_contracts_that_declare_yes_are_touching(tmp_path: Path) -> None:
    contracts = tmp_path / "work-contracts"
    contracts.mkdir()
    contract = conformance_contract(full_rows())
    (contracts / "WC-300-example.md").write_text(contract, encoding="utf-8")
    (contracts / "WC-301-example.md").write_text(conformance_contract({}, marker="NO"), encoding="utf-8")

    assert conformance_touched_contracts(tmp_path, ["work-contracts/WC-300-example.md", "work-contracts/WC-301-example.md"]) == ["WC-300"]
