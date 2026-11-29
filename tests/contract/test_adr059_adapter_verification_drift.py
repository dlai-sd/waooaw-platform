# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.2 and Implementation Sequence step 2
# constitutional_basis: C-026, C-059, C-063, C-065, C-083, C-084, C-085

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "src/professional-runtime"
ADAPTER = ROOT / "src/agent-adapters/runtime_contract"

LEAF_USAGE_RUNTIME = """    if not (
        has_extended_key_usage(leaf, ExtendedKeyUsageOID.CLIENT_AUTH)
        and has_extended_key_usage(leaf, ExtendedKeyUsageOID.SERVER_AUTH)
    ):
        raise CredentialError("LEAF_USAGE_INVALID")
"""
LEAF_USAGE_ADAPTER = """    if not has_extended_key_usage(leaf, ExtendedKeyUsageOID.SERVER_AUTH):
        raise CredentialError("LEAF_USAGE_INVALID")
"""

ALLOW_COMMENT = re.compile(r"  # gitleaks:allow[^\n]*")

# Every difference the adapter copy is allowed to have; each must occur exactly once. The scanner allow comments on two
# identifier lines are the only other difference and are stripped before comparing.
ALLOWED_DIFFERENCES = {
    "workload_identity.py": [],
    "mtls_protocol.py": [("from .workload_identity import", "from workload_identity import")],
    "runtime_workload_credentials.py": [
        ("from .workload_identity import (", "from workload_identity import ("),
        ('TARGET_WORKLOAD = "domain-adapter-dma"', 'TARGET_WORKLOAD = "professional-runtime"'),
        (LEAF_USAGE_ADAPTER, LEAF_USAGE_RUNTIME),
    ],
}


def _body(path: Path) -> str:
    text = ALLOW_COMMENT.sub("", path.read_text(encoding="utf-8"))
    return text[text.index("from __future__ import annotations") :]


@pytest.mark.parametrize("name", sorted(ALLOWED_DIFFERENCES))
def test_adapter_verification_library_has_not_drifted_from_the_professional_runtime_copy(name: str) -> None:
    adapter = _body(ADAPTER / name)
    for adapter_text, runtime_text in ALLOWED_DIFFERENCES[name]:
        assert adapter.count(adapter_text) == 1, f"{name}: the allowed difference {adapter_text!r} must occur exactly once"
        adapter = adapter.replace(adapter_text, runtime_text)

    assert adapter == _body(RUNTIME / name)
