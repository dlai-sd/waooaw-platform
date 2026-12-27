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
    (r"CE stays read-only", "CE is invoked and governance bound, not modified (IR3-35)"),
    (r"\bno live DMA price\b", "repository-only evidence (IR3-12)"),
]


def strip_history(text: str) -> str:
    """Drop the historical FD list section and Part I and II of the specification (superseded in part by Part III)."""
    text = re.sub(r"### Historical FD list.*?(?=\n## )", "", text, flags=re.S)
    return text


def main() -> int:
    problems: list[str] = []
    for path in CONTRACTS:
        text = strip_history(path.read_text(encoding="utf-8"))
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
