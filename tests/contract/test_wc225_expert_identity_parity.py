# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.6 (CS-10)
# Constitutional basis: C-059 (Implementation Traceability)
"""The web build cannot read the agents' contracts, so its keyed copy of each admitted expert identity must equal the declared one.

Every professional declares its identity beside its contract; the professional type is the one its planner declaration names.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB_COPY = ROOT / "web/config/expert-identity.json"
DECLARED_ROOTS = (
    ROOT / "src/digital-marketing-agent/contracts",
    ROOT / "src/agent-adapters/trading",
    ROOT / "tests/fixtures/professional-intelligence/professionals",
)


def _load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _declared_identities() -> dict[str, Path]:
    """Professional type -> its declared expert identity file, found beside its planner declaration."""
    found: dict[str, Path] = {}
    for base in DECLARED_ROOTS:
        for declaration in sorted(base.rglob("planner-declaration.v1.json")):
            identity = declaration.parent / "expert-identity.v1.json"
            if identity.is_file():
                professional_type = str(_load(declaration)["agentType"])
                assert professional_type not in found, f"{professional_type} is declared twice"
                found[professional_type] = identity
    return found


def test_the_web_identities_are_keyed_by_professional_type_and_equal_the_declared_ones() -> None:
    identities = _load(WEB_COPY)["identities"]
    declared = _declared_identities()

    assert isinstance(identities, dict) and identities
    for professional_type, copy in identities.items():
        assert professional_type in declared, f"the web names {professional_type}, which declared no identity"
        expected = _load(declared[professional_type])
        assert copy == {"familyName": expected["familyName"], "avatarPath": expected["avatarPath"]}


def test_the_declared_avatar_of_every_web_identity_is_a_file_the_web_serves() -> None:
    identities = _load(WEB_COPY)["identities"]

    assert isinstance(identities, dict)
    for copy in identities.values():
        assert (ROOT / "web/public" / str(copy["avatarPath"]).lstrip("/")).is_file()


def test_each_admitted_professional_declares_its_own_identity() -> None:
    names = {kind: _load(path)["familyName"] for kind, path in _declared_identities().items()}

    assert {"DIGITAL_MARKETING_LOCAL_SERVICE", "TRADING_FO_CRYPTO", "SYNTHETIC_TUTOR", "SYNTHETIC_AGRICULTURE"} <= set(names)
    assert len(set(names.values())) == len(names), "two professionals declared the same family name"
