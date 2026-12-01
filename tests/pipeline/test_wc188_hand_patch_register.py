# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R001
# Every Demo hand patch listed as DONE in the contract's register must exist in Terraform, so a deployment keeps it.
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "infrastructure/terraform/phase2/modules/workload"
CONTRACT = ROOT / "work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md"


def _register_rows() -> list[list[str]]:
    text = CONTRACT.read_text()
    section = text.split("## Hand Patch Register", 1)[1].split("## Definition Of Done", 1)[0]
    rows = [line for line in section.splitlines() if re.match(r"\| H\d+ \|", line)]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]


def test_every_register_row_states_a_permanent_change_and_its_state() -> None:
    rows = _register_rows()
    assert rows
    for row in rows:
        assert len(row) == 7, row[0]
        assert re.match(r"(DONE|DEFERRED|NONE NEEDED|OPEN CLEANUP)", row[5]), row[0]


def test_done_hand_patches_are_in_terraform() -> None:
    identity = (MODULE / "workload-identity.tf").read_text()
    main = (MODULE / "main.tf").read_text()
    done = {row[0] for row in _register_rows() if row[5].startswith("DONE")}

    expected = {
        "H1": (
            identity,
            'Conversation__ProfessionalRuntimeBaseUrl = "https://ca-${var.environment}-professional-runtime:'
            '${local.wid_private_listeners["professional-runtime"]}"',
        ),
        "H2": (
            main,
            'PR_WORKLOAD_URI = "spiffe://${var.environment}.waooaw.internal/workload/professional-runtime"',
        ),
        "H3": (
            identity,
            "AgentPackages__ArtifactDigests__DIGITAL_MARKETING_LOCAL_SERVICE = "
            'split("@", var.image_digests["agent-runtime-adapter-digital-marketing"])[1]',
        ),
        "H4": (
            main,
            'Wc120Conversation__RuntimeEventIngestionEnabled = "true"',
        ),
    }
    assert done - set(expected) <= {
        row[0] for row in _register_rows() if "Terraform not applicable" in row[5]
    }
    assert set(expected) <= done
    for identifier, (content, line) in expected.items():
        assert re.sub(r"\s+", " ", line) in re.sub(r"\s+", " ", content), identifier
