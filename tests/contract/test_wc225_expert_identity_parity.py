# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.6 (CS-10)
# Constitutional basis: C-059 (Implementation Traceability)
"""The web build cannot read the agent's contracts folder, so its copy of the expert identity must equal the declared one."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECLARED = ROOT / "src/digital-marketing-agent/contracts/expert-identity.v1.json"
WEB_COPY = ROOT / "web/config/expert-identity.json"


def test_the_web_copy_of_the_expert_identity_equals_the_declared_one() -> None:
    assert json.loads(WEB_COPY.read_text(encoding="utf-8")) == json.loads(DECLARED.read_text(encoding="utf-8"))


def test_the_declared_avatar_is_a_file_the_web_serves() -> None:
    declared = json.loads(DECLARED.read_text(encoding="utf-8"))

    assert (ROOT / "web/public" / declared["avatarPath"].lstrip("/")).is_file()
