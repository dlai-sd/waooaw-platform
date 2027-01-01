# Architecture-Asset: as-implemented-reference-architecture.md#12.3 | finding F9 | story S2 | desired behaviour (WC236-R005): converted from the batch 3 characterisation
"""WC-236 batch 3 (Professional Runtime and Digital Marketing Agent): what the hired professional reads after a trial hire.

Converted from the diagnostic characterisation to desired-behaviour assertions for WC236-R005. Select with the file name (the repository runs --strict-markers):
tests/professional-runtime/test_wc236_diag_conversion_memory.py.

The platform consumes the carried understanding and hands it to the professional as ordinary inputs: the piece states of the trial (through the same `pieceStates`
the induction already reads) and the context entries (labelled by the platform). The skills never dereference a trial link or a carry table themselves.
Levels: the REAL DMA puzzle pack loader and piece-state normaliser (the state a hire conversation starts from), the REAL PR `reservation_of`, and source scans
(text and AST) of the three Python services and of the one Business Platform wiring. No database, no network, no provider.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from digital_marketing.puzzle import (
    DEFAULT_DOMAIN,
    PuzzleDeclarationInvalid,
    load_induction_pack,
    normalised_states,
    puzzle_phase,
)
from intelligence.loop import reservation_of

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
CARRY_TOKENS = re.compile(
    r"carry_?over|carryover|trial_carry|trial_hire|trialhire|hire-continuity|hire_continuity|fromtrial|from_trial|referenced_from_trial",
    re.IGNORECASE,
)


def _python_files(service: str) -> list[Path]:
    return [path for path in (SRC / service).rglob("*.py") if "/tests/" not in path.as_posix()]


def test_r005_no_python_service_names_the_carry_over_the_link_or_the_continuity_outputs() -> None:
    """R005: carried understanding is consumed by the platform, which hands it to the professional as ordinary inputs; no source file of the Professional Runtime, the
    Digital Marketing Agent, the agent adapters or the AI Runtime names the carry-over, the trial link, the continuity read or a from-trial reference, so a skill can
    neither depend on nor bypass the platform's provenance, correction, freshness and authorisation rules for carried understanding."""
    offenders = {
        f"{service}/{path.relative_to(SRC / service).as_posix()}"
        for service in ("professional-runtime", "digital-marketing-agent", "agent-adapters", "ai-runtime")
        for path in _python_files(service)
        if CARRY_TOKENS.search(path.read_text(encoding="utf-8"))
    }
    assert offenders == set()


def test_r005_a_hire_conversation_seeded_with_the_trials_piece_states_keeps_what_the_owner_told_and_is_not_a_cover_page() -> None:
    """R005 (desired behaviour; was the diagnostic prediction that a hire conversation starts all 22 pieces in WAIT): the Business Platform seeds a hire's first
    conversation with the piece states the trial reached (TrialCarriedContextSource.PieceStatesAsync, wired into the gateway's induction context). The DMA normaliser
    honours them: a told piece stays TOLD with its value, basis and evidence, an unknown piece is still refused (not guessed), and the phase is OPEN, not the COVER
    page of a new conversation. Pieces the trial never reached start WAIT as before, and no induction module reads context itself.
    """
    for domain in (DEFAULT_DOMAIN, "dental_clinic"):
        pack = load_induction_pack(domain)
        assert len(normalised_states(pack, None)) == 22
        piece_ids = [piece["pieceId"] for piece in pack["induction"]["pieces"]]
        told, rest = piece_ids[0], piece_ids[1:]
        carried = {
            told: {"state": "TOLD", "value": "Kapoor Dental", "basis": "STATED", "evidenceRef": "msg_1", "sourceKey": None}
        }
        states = normalised_states(pack, carried)
        assert states[told]["state"] == "TOLD" and states[told]["value"] == "Kapoor Dental"
        assert states[told]["basis"] == "STATED" and states[told]["evidenceRef"] == "msg_1"
        assert {states[piece]["state"] for piece in rest} == {"WAIT"}
        assert puzzle_phase(states) == "OPEN" and puzzle_phase(normalised_states(pack, None)) == "COVER"
        try:
            normalised_states(pack, {"not_a_piece": "TOLD"})
        except PuzzleDeclarationInvalid:
            pass
        else:
            raise AssertionError("an unknown carried piece must be refused")
    for module in ("puzzle.py", "understanding.py"):
        source = (SRC / "digital-marketing-agent" / "digital_marketing" / module).read_text(encoding="utf-8")
        assert "context.read" not in source and "context_request" not in source, module
    for module in ("trial_induction.py", "trial_reader.py"):
        source = (SRC / "professional-runtime" / module).read_text(encoding="utf-8")
        assert "context.read" not in source and "context_request" not in source, module
    gateway = (SRC / "business-platform" / "Services" / "HttpConversationExecutionGateway.cs").read_text(encoding="utf-8")
    assert "carriedContext.PieceStatesAsync(" in gateway and "states is null && carriedContext is not null" in gateway


def test_r021_without_a_reservation_the_hired_turn_falls_to_professional_response_or_operation_unsupported_and_never_to_the_trial_branch() -> (
    None
):
    """R021 (source order unchanged; the customer is protected before payment by the purchase readiness of Business Platform, not by this order): with the loop switch
    off BP sends no reservation; PR then runs PROFESSIONAL_RESPONSE if the admitted skill declares it, else answers OPERATION_UNSUPPORTED; the trial induction branch does
    not apply to an employed (LIVE) mandate. Order (AST/text of `_dispatch_employment_proposal`): (1) loop only when a reservation exists and the mandate is not TRIAL,
    (2) PROFESSIONAL_RESPONSE when the skill declares the operation, (3) trial induction only for TRIAL_ACTIVE with engagement TRIAL, (4) otherwise the
    OPERATION_UNSUPPORTED system notice.
    """
    assert reservation_of({}) is None
    assert reservation_of({"reasoningReservation": None}) is None
    source = (SRC / "professional-runtime" / "routers" / "conversation_execution.py").read_text(encoding="utf-8")
    body = source[source.index("async def _dispatch_employment_proposal") :]
    markers = [
        "reasoning_reservation is not None",
        'body.operational_mandate.engagement_mode != "TRIAL"',
        'operation.kind == "PROFESSIONAL_RESPONSE"',
        "engagement = profiling_engagement(body.operational_mandate)",
        'code = "OPERATION_UNSUPPORTED" if operation is None else "MODEL_UNAVAILABLE"',
    ]
    positions = [body.index(marker) for marker in markers]
    assert positions == sorted(positions)
    assert "No professional work or workspace change was completed" in body
    tree = ast.parse(source)
    assert any(isinstance(node, ast.AsyncFunctionDef) and node.name == "_dispatch_employment_proposal" for node in ast.walk(tree))
