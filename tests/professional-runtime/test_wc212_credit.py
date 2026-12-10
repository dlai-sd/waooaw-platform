"""WC212 pack M, Professional Runtime: the ladder, the estimate tool and the refusals around a cost."""

# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §9 (GM-R003, R004, R011, R012, R014)
# Constitutional basis: C-051, C-058, C-088, C-091
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any
from uuid import uuid4


from credit.ladder import DENY, NEEDS_OWNER_YES, PROCEED, check
from tool_handlers import ToolContext
from tool_handlers.credit import ALLOWANCE_CHOICES, CreditToolHandler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from extract_dma_mesh_fixtures import load_scenario  # noqa: E402

SKETCH, PREVIEW = str(uuid4()), str(uuid4())
CONTEXT = ToolContext("demo", "t", "r", "a", "SKILL_X", "1.0.0", "OP", "i", 1, "ce", "ev", "c", "LIVE")


def approved_ids(*ids: str) -> Any:
    return lambda artifact: artifact in ids


def test_a_final_render_without_an_approved_preview_is_denied_and_a_preview_needs_a_sketch_unless_simple() -> None:
    """GM-R003: level 1 case 8, replayed from the fixture."""
    scenario = load_scenario(ROOT, 1, 10)
    assert scenario["rs"]["error"]["code"] == "ladder_not_satisfied"
    assert load_scenario(ROOT, 1, 11)["rs"]["decision"] == NEEDS_OWNER_YES
    verdict = check({"rung": "final"}, approved_ids())
    assert (verdict.decision, verdict.reason) == (DENY, "LADDER_NOT_SATISFIED")
    assert check({"rung": "final", "approvedPreviewArtifactId": PREVIEW}, approved_ids()).decision == DENY
    assert check({"rung": "final", "approvedPreviewArtifactId": PREVIEW}, approved_ids(PREVIEW)).decision == PROCEED
    assert check({"rung": "preview"}, approved_ids()).decision == DENY
    assert check({"rung": "preview", "approvedSketchArtifactId": SKETCH}, approved_ids(SKETCH)).decision == PROCEED
    assert check({"rung": "preview", "simple": True}, approved_ids()).decision == PROCEED
    assert check({"rung": "sketch"}, approved_ids()).decision == PROCEED
    assert check(None, approved_ids()).decision == PROCEED


def test_the_first_retry_is_inside_the_allowance_and_the_second_needs_the_owners_yes() -> None:
    """GM-R004: level 1 case 9."""
    ladder = {"rung": "final", "approvedPreviewArtifactId": PREVIEW}
    assert check({**ladder, "retryNumber": 1}, approved_ids(PREVIEW)).decision == PROCEED
    second = check({**ladder, "retryNumber": 2}, approved_ids(PREVIEW))
    assert (second.decision, second.reason) == (NEEDS_OWNER_YES, "SECOND_RETRY")


class Port:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer, self.calls = answer, []

    def estimate(self, _context: ToolContext, items: list[dict[str, Any]], ladder: dict[str, Any] | None) -> dict[str, Any]:
        self.calls.append((items, ladder))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def handler(port: Port, *, estimate: bool = True, ladder: bool = True) -> CreditToolHandler:
    return CreditToolHandler(
        port, lambda _context, artifact: artifact == PREVIEW, estimate_enabled=estimate, ladder_enabled=ladder
    )


def request(args: dict[str, Any]) -> dict[str, Any]:
    return {"id": "tr_s1a", "tool": "credit.estimate", "args": args}


ITEMS = [{"componentId": "media.image", "units": 3}]


def test_the_ladder_refuses_before_billing_engine_is_asked() -> None:
    port = Port({"decision": "PROCEED", "reason": "NONE"})
    outcome = handler(port).handle(CONTEXT, request({"items": ITEMS, "ladder": {"rung": "final"}}))
    assert (outcome.status, outcome.error_code, outcome.data["decision"]) == ("REFUSED", "ladder_not_satisfied", DENY)
    assert port.calls == []
    second = handler(port).handle(
        CONTEXT, request({"items": ITEMS, "ladder": {"rung": "final", "approvedPreviewArtifactId": PREVIEW, "retryNumber": 2}})
    )
    assert second.status == "OK" and second.data["decision"] == NEEDS_OWNER_YES and port.calls == []


def test_a_proceed_comes_back_with_the_estimate_and_costs_nothing() -> None:
    answer = {"decision": "PROCEED", "reason": "NONE", "estimate": {"lowUnits": 3}}
    outcome = handler(Port(answer)).handle(CONTEXT, request({"items": ITEMS, "ladder": {"rung": "preview", "simple": True}}))
    assert outcome.status == "OK" and outcome.data == answer and outcome.cost_rupees == 0


def test_allowance_reached_returns_the_two_choices_and_never_charges() -> None:
    """GM-R011."""
    outcome = handler(Port({"decision": "NEEDS_OWNER_YES", "reason": "ALLOWANCE_REACHED", "estimate": {}})).handle(
        CONTEXT, request({"items": ITEMS})
    )
    assert outcome.data["choices"] == ALLOWANCE_CHOICES and outcome.data["charged"] is False and outcome.cost_rupees == 0


def test_an_unpriced_component_is_refused_with_its_reason_and_an_unreachable_billing_engine_fails_closed() -> None:
    unpriced = handler(Port({"decision": "DENY", "reason": "PRICE_UNKNOWN", "estimate": None})).handle(
        CONTEXT, request({"items": ITEMS})
    )
    assert (unpriced.status, unpriced.error_code) == ("REFUSED", "price_unknown")
    closed = handler(Port(RuntimeError("down"))).handle(CONTEXT, request({"items": ITEMS}))
    assert (closed.status, closed.error_code) == ("REFUSED", "credit_service_unavailable")


def test_a_skill_that_supplies_a_rupee_amount_or_a_rate_is_rejected() -> None:
    """GM-R012."""
    port = Port({"decision": "PROCEED", "reason": "NONE"})
    for args in (
        {"items": ITEMS, "rupees": 5},
        {"items": [{"componentId": "media.image", "units": 1, "pricePaise": 10}]},
        {"items": ITEMS, "rate": 1},
    ):
        assert handler(port).handle(CONTEXT, request(args)).error_code == "price_supplied_by_skill"
    assert port.calls == []


def test_the_estimate_is_off_until_a_founder_authorized_setting_turns_it_on() -> None:
    port = Port({"decision": "PROCEED", "reason": "NONE"})
    outcome = handler(port, estimate=False).handle(CONTEXT, request({"items": ITEMS}))
    assert outcome.error_code == "credit_estimate_disabled" and port.calls == []
    assert handler(port, ladder=False).handle(CONTEXT, request({"items": ITEMS, "ladder": {"rung": "final"}})).status == "OK"
