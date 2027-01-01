# Architecture-Asset: as-implemented-reference-architecture.md#12.3 | finding F9 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 3 (Professional Runtime and Digital Marketing Agent): what the hired professional reads after a trial hire. CHARACTERISATION tests.

Each test asserts the ACTUAL behaviour of the UNCHANGED implementation and carries the PREDICTION (reference architecture section 12.3) and the INVARIANT it
relates to. Select with the file name (the repository runs --strict-markers): tests/professional-runtime/test_wc236_diag_conversion_memory.py.

Interpretation rules applied: a link row is not memory consumed by the professional; stored understanding is not consumed understanding.
Levels: the REAL DMA puzzle pack loader and piece-state normaliser (the state a new conversation starts from), the REAL PR `reservation_of`, and source scans
(text and AST) of the three Python services. No database, no network, no provider.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from digital_marketing.puzzle import DEFAULT_DOMAIN, initial_piece_states, load_induction_pack, normalised_states
from intelligence.loop import reservation_of

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
CARRY_TOKENS = re.compile(
    r"carry_?over|carryover|trial_carry|trial_hire|trialhire|hire-continuity|hire_continuity|fromtrial|from_trial|referenced_from_trial",
    re.IGNORECASE,
)


def _python_files(service: str) -> list[Path]:
    return [path for path in (SRC / service).rglob("*.py") if "/tests/" not in path.as_posix()]


def test_s5_no_python_service_names_the_carry_over_the_link_or_the_continuity_outputs() -> None:
    """S5. PREDICTION (12.3 Memory): nothing dereferences the references; the only consumers are BP's continuity HTTP read, package fit, goal confirmation and the
    trial-hire check.
    INVARIANT: stored understanding is not consumed understanding.
    ACTUAL: CONFIRMED for the runtime side. No source file of the Professional Runtime, the Digital Marketing Agent, the agent adapters or the AI Runtime mentions the
    carry-over, the trial link, the continuity read or a from-trial reference. The hired professional can learn of the trial only through the facts in its own
    relationship's context (and those are ordinary facts: nothing says they were carried).
    """
    offenders = {
        f"{service}/{path.relative_to(SRC / service).as_posix()}"
        for service in ("professional-runtime", "digital-marketing-agent", "agent-adapters", "ai-runtime")
        for path in _python_files(service)
        if CARRY_TOKENS.search(path.read_text(encoding="utf-8"))
    }
    assert offenders == set()


def test_s5_a_new_hire_conversation_starts_every_profiling_piece_in_wait_and_no_code_skips_a_piece_for_a_carried_fact() -> None:
    """S5. PREDICTION (12.3 Memory): the hire's conversation is new, so profiling piece states start empty; the skill sees the carried facts (if it asks for them) but
    no code skips induction questions because of them.
    INVARIANT: what the owner already told the platform should not be asked again.
    ACTUAL: CONFIRMED on the normaliser and on the scan. With no stored piece states (a new ConversationId) every piece of the pack is WAIT with no value, no basis,
    no evidence and asked = False; the general pack and the dental pack are both checked (22 pieces each). The puzzle and understanding modules (DMA) and the trial
    induction and reader modules (PR) read only piece states, the registered business and the turn text: none of them issues a context.read, so a carried SAID fact
    can never move a piece out of WAIT.
    """
    for domain in (DEFAULT_DOMAIN, "dental_clinic"):
        pack = load_induction_pack(domain)
        states = normalised_states(pack, None)
        assert states == initial_piece_states(pack)
        assert {state["state"] for state in states.values()} == {"WAIT"}
        assert all(
            state["value"] is None and state["evidenceRef"] is None and state["asked"] is False for state in states.values()
        )
        assert len(states) == 22
    for module in ("puzzle.py", "understanding.py"):
        source = (SRC / "digital-marketing-agent" / "digital_marketing" / module).read_text(encoding="utf-8")
        assert "context.read" not in source and "context_request" not in source, module
    for module in ("trial_induction.py", "trial_reader.py"):
        source = (SRC / "professional-runtime" / module).read_text(encoding="utf-8")
        assert "context.read" not in source and "context_request" not in source, module
    # The only skills that read the `facts` kind ask for it explicitly through context.read in their own turn (presence, audience match, competitive): a
    # carried fact is visible to them, never to the induction.
    readers = {
        path.name
        for path in (SRC / "digital-marketing-agent" / "digital_marketing").glob("*.py")
        if "context_request(" in path.read_text(encoding="utf-8") or '"context.read"' in path.read_text(encoding="utf-8")
    }
    assert readers and not ({"puzzle.py", "understanding.py"} & readers)


def test_s4_without_a_reservation_the_hired_turn_falls_to_professional_response_or_operation_unsupported_and_never_to_the_trial_branch() -> (
    None
):
    """S4. PREDICTION (12.3 / 12.1): with the loop switch off BP sends no reservation; PR then runs PROFESSIONAL_RESPONSE if the admitted skill declares it, else
    answers OPERATION_UNSUPPORTED; the trial induction branch does not apply to an employed (LIVE) mandate.
    INVARIANT: a customer who has paid should get an answer from the professional, not a system notice.
    ACTUAL: CONFIRMED on the dispatch source order (AST/text of `_dispatch_employment_proposal`) and on `reservation_of`: an envelope with no reservation yields None.
    Order: (1) loop only when a reservation exists and the mandate is not TRIAL, (2) PROFESSIONAL_RESPONSE when the skill declares the operation, (3) trial induction
    only for TRIAL_ACTIVE with engagement TRIAL, (4) otherwise the OPERATION_UNSUPPORTED system notice ("No professional work or workspace change was completed").
    """
    assert reservation_of({}) is None
    assert reservation_of({"reasoningReservation": None}) is None
    source = (SRC / "professional-runtime" / "routers" / "conversation_execution.py").read_text(encoding="utf-8")
    body = source[source.index("async def _dispatch_employment_proposal") :]
    markers = [
        "reasoning_reservation is not None",
        'body.operational_mandate.engagement_mode != "TRIAL"',
        'operation.kind == "PROFESSIONAL_RESPONSE"',
        'body.operational_mandate.engagement_mode == "TRIAL"',
        'code = "OPERATION_UNSUPPORTED" if operation is None else "MODEL_UNAVAILABLE"',
    ]
    positions = [body.index(marker) for marker in markers]
    assert positions == sorted(positions)
    assert "No professional work or workspace change was completed" in body
    tree = ast.parse(source)
    assert any(isinstance(node, ast.AsyncFunctionDef) and node.name == "_dispatch_employment_proposal" for node in ast.walk(tree))
