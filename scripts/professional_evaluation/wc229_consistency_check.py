# Implements: validation/evidence/wc229/wc229-reproducibility-procedure.md (IR3-49: normative consistency pass)
# Constitutional basis: C-059 (Implementation Traceability)
"""Fails when a normative WC-229 artifact still carries a superseded rule or an unmapped historical identifier. Normative files: the three contracts and
specification Part III. Historical sections (the 'Historical FD list' and files carrying a supersession banner) are exempt. No model, network or spend.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_consistency_check
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = [
    ROOT / "work-contracts/WC-229-dma-professional-competency-upgrade.md",
    ROOT / "work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md",
    ROOT / "work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md",
]
SPEC = ROOT / "architecture/reference/components/dma-professional-competency-wc229-specification.md"

STALE = [
    (r"FOR UPDATE SKIP LOCKED", "SKIP LOCKED selection is superseded by blocking ordered FOR UPDATE (IR3-31)"),
    (r"text_digest", "the digest lives only in the payload store (IR3-05)"),
    (r"(?<!mutable )`erasure_status`", "erasure state is derived, not a mutable column (IR3-04)"),
    (r"Vendor chosen \(then a contract amendment", "the multimedia promise is never removed (IR3-25)"),
    (r"the promise removed", "the multimedia promise is never removed (IR3-25)"),
    (r"P6\.8 top-up", "top-up behaviour is P6.11 (IR3-29)"),
    (r"absent choice (is )?rejected", "absent choice means immediate termination (IR3-02)"),
    (r"absence of a choice is rejected", "absence of a choice means immediate termination and is accepted (RC-02)"),
    (r"rollback disables the new write path and read gate", "rollback never re-opens the consent gate (RC-01)"),
    (r"customer-favourable (value|default|rule)", "counsel placeholders have no invented default (RC-03)"),
    (r"top-up product \(P6\.8", "the top-up product is P6.11 (RC-03)"),
    (r"CE stays read-only", "CE is invoked and governance bound, not modified (IR3-35)"),
    (r"\bno live DMA price\b", "repository-only evidence (IR3-12)"),
]


def strip_history(text: str) -> str:
    """Drop the historical FD list section and Part I and II of the specification (superseded in part by Part III)."""
    text = re.sub(r"### Historical FD list.*?(?=\n## )", "", text, flags=re.S)
    return text


REQUIRED = {
    "WC-230-employment-lifecycle-pro-rata-conformance.md": [
        "absence of a choice means immediate termination",
        "no invented default",
    ],
    "WC-231-learning-ledger-text-storage-and-erasure.md": ["never re-opens the consent gate"],
}
# Exact stale sentences the checker must detect (proves the patterns match the defects, not only the new wording).
STALE_SAMPLES = [
    "rollback disables the new write path and read gate but never writes text back",
    "absence of a choice is rejected, never defaulted",
    "defaults to the customer-favourable value until counsel advises",
    "WC-229's top-up product (P6.8; this contract",
    "Counsel-dependent values remain configuration with customer-favourable defaults",
]


def story_needs(text: str, story: str) -> str:
    m = re.search(rf"^\| {re.escape(story)} [^\n]*\|([^|\n]*)\|\s*$", text, flags=re.M)
    return m.group(1) if m else ""


def self_test() -> list[str]:
    missed = [s for s in STALE_SAMPLES if not any(re.search(p, s) for p, _ in STALE)]
    return [f"checker would miss: {s}" for s in missed]


def main() -> int:
    problems: list[str] = self_test()
    for path in CONTRACTS:
        text = strip_history(path.read_text(encoding="utf-8"))
        for needle in REQUIRED.get(path.name, []):
            if needle not in text:
                problems.append(f"{path.name}: required wording missing: {needle}")
        if path.name.startswith("WC-229"):
            needs = story_needs(text, "P6.8")
            for forbidden in ("P6.1", "P6.7", "P6.11"):
                if re.search(rf"\b{re.escape(forbidden)}\b", needs):
                    problems.append(f"{path.name}: P6.8 spike must not depend on {forbidden} (RC-04)")
        for pattern, why in STALE:
            for m in re.finditer(pattern, text):
                line = text.count("\n", 0, m.start()) + 1
                problems.append(f"{path.name}:{line}: {why}")
        for m in re.finditer(r"\bFD-\d+", text):
            problems.append(f"{path.name}: unmapped historical identifier {m.group(0)} outside the history section")
    spec = SPEC.read_text(encoding="utf-8")
    part3 = spec[spec.index("## III.0") :]
    for pattern, why in STALE:
        for _ in re.finditer(pattern, part3):
            problems.append(f"specification Part III: {why}")
    print("\n".join(problems) if problems else "normative consistency: no stale rule or unmapped identifier")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
