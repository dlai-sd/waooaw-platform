"""DMA side of the tool loop: declared tools, the request builder, and the router that starts and resumes an operation."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.4, §6.2 and §10 (GA-R004, R009, R010, R015, R022)
# Implements: adr/ADR-062-professional-runtime-sole-caller-and-adapter-tool-loop.md decisions 3, 5 and 10
# Implements: adr/ADR-064-skill-unit-standard-and-catalogue-authority.md section 2 (tool declarations)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061: the puzzle output)
# Constitutional basis: C-041, C-062, C-059

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from runtime_contract.adapter import AdapterContractError
from runtime_contract.tool_loop import (
    TOOL_GROUPS,
    TOOL_LOOP_VERSION,
    Done,
    NeedsTools,
    continuation_is_valid,
    issue_continuation,
)

from .skill_registry import PAYLOAD_TYPES as FIRST_RELEASE_PAYLOAD_TYPES
from .skill_registry import STEPPED_OPERATIONS as FIRST_RELEASE_STEPPED
from .operation import (
    enrichment_resume,
    enrichment_start,
)
from .owner_message import (
    OwnerMessageInvalidError,
    find_owner_prose,
    item,
    owner_message,
    validate_owner_message,
)
from .goal_reader import GoalsInvalid, normalised_goal_state
from .puzzle import ADDITIVE_KINDS, PuzzleDeclarationInvalid, validate_puzzle_output
from .understanding import UnderstandingInvalid, validate_understanding_result
from .skill_manifest import SkillRegistry, UnknownSkillError
from .skills import SkillInputDenied

DECLARATIONS_PATH = Path(__file__).resolve().parent.parent / "contracts" / "tool-declarations.v1.json"
# Each stepped operation: (skill id, operation) -> (start, resume). Everything else runs as in 1.0.0.
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    ("MARKET_RESEARCH_AND_MATURITY", "PUBLIC_ENRICHMENT"): (enrichment_start, enrichment_resume),
}
# The payload type each proposal kind of an operation carries (ADR-071 A: a proposal has a kind and a payload type).
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    ("CUSTOMER_PROFILING", "INDUCTION_TURN"): {"PROFILE_LABEL": "INDUCTION_PROFILE_LABEL"},
    ("MARKET_RESEARCH_AND_MATURITY", "INDUCTION_TURN"): {"PROFILE_LABEL": "INDUCTION_PROFILE_LABEL"},
    ("CONTENT_STRATEGY_AND_CALENDAR", "INDUCTION_TURN"): {"PROFILE_LABEL": "INDUCTION_PROFILE_LABEL"},
    ("CUSTOMER_PROFILING", "PROPOSE_GOALS"): {"GOAL": "SKILL_GOAL"},
    ("MARKET_RESEARCH_AND_MATURITY", "PUBLIC_ENRICHMENT"): {"FINDING": "PUBLIC_FOOTPRINT_FINDING"},
    ("CONTENT_STRATEGY_AND_CALENDAR", "RESEARCH_CALENDAR_EVENTS"): {"EVENT": "CALENDAR_EVENT"},
    ("CONTENT_STRATEGY_AND_CALENDAR", "BUILD_PLAN_LEVEL"): {"PLAN_NODE": "PLAN_LEVEL_NODE"},
    ("SOCIAL_CONTENT_CREATION_AND_PUBLISHING", "CREATE_DRAFTS"): {"CONTENT": "PLATFORM_DRAFT"},
    ("MARKETING_PERFORMANCE_AND_IMPROVEMENT", "BUILD_DIGEST"): {"DIGEST": "MONTHLY_DIGEST"},
}


# WC-214: the nine first-release skills add their own stepped operations and payload types.
STEPPED_OPERATIONS.update(FIRST_RELEASE_STEPPED)
PAYLOAD_TYPES.update(FIRST_RELEASE_PAYLOAD_TYPES)


class ToolNotDeclaredError(ValueError):
    """The skill version does not declare this tool for this operation (C-041)."""


class ToolDeclarations:
    """The one file PR admission and DMA's request builder both read (ADR-064 section 2)."""

    def __init__(self, document: Mapping[str, Any]) -> None:
        self.document = dict(document)
        self._tools: dict[tuple[str, str, str], dict[str, bool]] = {}
        for entry in document.get("declarations", []):
            key = (entry["skillId"], entry["skillVersion"], entry["operation"])
            self._tools[key] = {tool["tool"]: bool(tool["required"]) for tool in entry["tools"]}
            for name in self._tools[key]:
                if name not in TOOL_GROUPS:
                    raise ValueError(f"{key}: {name} is outside the closed catalogue of nine")

    @classmethod
    def load(cls, path: Path = DECLARATIONS_PATH) -> ToolDeclarations:
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def tools_for(self, skill_id: str, skill_version: str, operation: str) -> dict[str, bool]:
        return dict(self._tools.get((skill_id, skill_version, operation), {}))


class ToolRequestBuilder:
    """Builds a valid ToolRequestV1 and refuses an undeclared tool at build time."""

    def __init__(self, declarations: ToolDeclarations, skill_id: str, skill_version: str, operation: str, step: int = 1) -> None:
        self._declared = declarations.tools_for(skill_id, skill_version, operation)
        self._step = step

    def __call__(
        self, tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str
    ) -> dict[str, Any]:
        if tool not in self._declared:
            raise ToolNotDeclaredError(tool)
        return {
            "id": f"tr_s{self._step}{suffix}",
            "group": TOOL_GROUPS[tool],
            "tool": tool,
            "args": args,
            "costClass": cost_class,
            "purpose": purpose[:200],
            "required": required and self._declared[tool],
        }


class ContinuationCodec:
    """Serializes and verifies `continuation.state` and its digest; rejects a state over 65,536 bytes."""

    @staticmethod
    def encode(invocation_id: str, step_number: int, state: dict[str, Any]) -> dict[str, Any]:
        return issue_continuation(invocation_id, step_number, state)

    @staticmethod
    def verify(invocation_id: str, step_number: int, continuation: Any) -> bool:
        return continuation_is_valid(invocation_id, step_number, continuation)


class SkillOperationRouter:
    """Starts an operation, and on `tool-results` resumes it from `continuation` alone (pure step functions)."""

    def __init__(
        self,
        registry: SkillRegistry,
        declarations: ToolDeclarations,
        operations: Mapping[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]],
    ) -> None:
        self._registry = registry
        self._declarations = declarations
        self._operations = operations

    def start(self, envelope: Any, payload: dict[str, Any]) -> NeedsTools | Done | None:
        operation = payload.get("operation")
        key = (envelope.skill_id, str(operation))
        if operation is None or key not in self._operations:
            return None
        try:
            stepped = STEPPED_OPERATIONS.get(key)
            if stepped is not None:
                builder = ToolRequestBuilder(self._declarations, envelope.skill_id, envelope.skill_version, str(operation))
                planned = stepped[0](payload, builder)
                if planned is not None:
                    return NeedsTools(planned["state"], tuple(planned["tool_requests"]))
            return Done(to_v1_1_output(key, self._operations[key](payload)))
        except (KeyError, SkillInputDenied, ToolNotDeclaredError) as error:
            raise AdapterContractError("ADAPTER_DOMAIN_INPUT_DENIED", envelope.correlation_id) from error

    def resume(self, envelope: Any, state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | Done:
        stepped = STEPPED_OPERATIONS.get((envelope.skill_id, str(state.get("op"))))
        if stepped is None:
            raise AdapterContractError("ADAPTER_CONTINUATION_INVALID", envelope.correlation_id)
        outcome = stepped[1](state, dict(results))
        # A later step may ask for more tools (reads, then a model call, then the policy check): the resume function returns
        # either a NeedsTools or a mapping with exactly the keys `state` and `tool_requests`. Anything else is the terminal output.
        if isinstance(outcome, NeedsTools):
            return outcome
        if isinstance(outcome, dict) and set(outcome) == {"state", "tool_requests"}:
            return NeedsTools(outcome["state"], tuple(outcome["tool_requests"]))
        return Done(outcome)

    def declares(self, envelope: Any, state: dict[str, Any], tool: str) -> bool:
        return tool in self._declarations.tools_for(envelope.skill_id, envelope.skill_version, str(state.get("op")))


def to_v1_1_output(key: tuple[str, str], output: dict[str, Any]) -> dict[str, Any]:
    """The 1.1.0 form of a 1.0.0 result: the owner reads structure only, and every proposal names its payload type."""
    converted = {name: value for name, value in output.items() if name not in {"opening", "nextQuestion", "labels", "media"}}
    proposals = list(converted.get("proposals", []))
    types = PAYLOAD_TYPES.get(key, {})
    if key[1] == "INDUCTION_TURN":
        proposals = list(output.get("labels", []))
    stamped = []
    for proposal in proposals:
        payload = dict(proposal.get("payload") or {})
        payload.setdefault("type", types.get(proposal.get("kind", "")))
        stamped.append({**proposal, "payload": payload})
    if proposals or key[1] == "INDUCTION_TURN":
        converted["proposals"] = stamped
    if key[1] == "INDUCTION_TURN":
        question = output.get("nextQuestion")
        converted["nextQuestion"] = (
            {name: question[name] for name in ("requirementRef", "platformId", "pieceId", "reasonKey", "kind") if name in question}
            if question
            else None
        )
        converted["ownerMessage"] = _induction_message(output, stamped)
    elif key[1] == "CREATE_DRAFTS":
        state = output.get("media", {}).get("state", "NOT_REQUESTED")
        converted["media"] = {"state": state}
        converted["ownerMessage"] = owner_message(
            observed=[item("drafts.ready", {"count": len(stamped)})] if stamped else [],
            unknown=[item("media.not_enabled_yet")] if state == "NOT_ENABLED_YET" else [],
            next_step=item("drafts.review") if stamped else None,
        )
    elif "ownerMessage" not in converted:
        converted["ownerMessage"] = owner_message(
            observed=[item("proposals.ready", {"kind": str(output.get("kind", "PROPOSALS")).lower(), "count": len(stamped)})]
            if stamped
            else [],
            unknown=[
                item("proposal.withheld", {"code": str(withheld.get("code", "withheld")).lower()})
                for withheld in output.get("withheld", [])
                if isinstance(withheld, dict)
            ],
            next_step=item("proposals.review") if stamped else None,
        )
    return converted


def _induction_message(output: dict[str, Any], proposals: list[dict[str, Any]]) -> dict[str, Any]:
    question = output.get("nextQuestion")
    observed: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []
    if output.get("opening") and proposals:
        observed.append(item("induction.found", {"count": len(proposals)}))
    elif output.get("opening"):
        observed.append(item("induction.saved_under_our_business"))
    puzzle = output.get("outputs")
    if isinstance(puzzle, list) and puzzle and isinstance(puzzle[0], dict) and isinstance(output.get("understanding"), dict):
        # WC220-R061: the puzzle travels as declared data under `outputs`; the owner message only says it is there, as codes.
        declared = puzzle[0]
        progress, recent = declared["data"]["progress"], declared["data"]["recent"]
        observed.append(
            item(
                "puzzle.declared",
                {
                    "outputId": declared["outputId"],
                    "phase": str(declared["data"]["phase"]).lower(),
                    "inPlace": progress["inPlace"],
                    "total": progress["total"],
                },
            )
        )
        for name, code in (("landed", "puzzle.landed"), ("found", "puzzle.found"), ("completed", "puzzle.completed")):
            if recent[name]:
                observed.append(item(code, {"count": len(recent[name])}))
        for extra in puzzle[1:]:
            if isinstance(extra, dict) and extra.get("componentKind") in ADDITIVE_KINDS:
                observed.append(item("output.declared", {"kind": str(extra["componentKind"]).lower(), "outputId": extra["outputId"]}))
        if output.get("waitReason"):
            unknown.append(item("understanding.wait_turn", {"reason": str(output["waitReason"]).lower()}))
    ask = None
    if question:
        params = {
            name: question[name]
            for name in ("requirementRef", "platformId", "pieceId", "reasonKey")
            if question.get(name) is not None
        }
        ask = item("induction.ask", {**params, "kind": str(question.get("kind", "ASK")).lower()})
    return owner_message(
        observed=observed,
        unknown=unknown,
        ask=ask,
        next_step=None
        if ask
        else item("induction.review_profile", {"state": str(output.get("summaryState", "INCOMPLETE")).lower()}),
    )


class OutputGuard:
    """The adapter boundary check on every terminal result: no side effect, no free owner prose, only declared proposals."""

    def __init__(self, registry: SkillRegistry) -> None:
        self._registry = registry

    def __call__(self, envelope: Any, output: dict[str, Any]) -> None:
        proposals = [proposal for proposal in output.get("proposals", []) if isinstance(proposal, dict)]
        if output.get("sideEffects") or any(proposal.get("sideEffects") for proposal in proposals):
            raise AdapterContractError("ADAPTER_PROPOSAL_HAS_SIDE_EFFECT", envelope.correlation_id)
        if "offerConnection" in output and output["offerConnection"] != "google":
            raise AdapterContractError("ADAPTER_OWNER_PROSE_REFUSED", envelope.correlation_id)
        if any(name in output for name in ("outputs", "understanding", "pieceStates", "goalState", "calibration")):
            # The one place declared labels and the customer's own words may travel: only the closed shapes pass.
            try:
                validate_puzzle_output(output)
                if "understanding" in output:
                    validate_understanding_result(output["understanding"])
                if "goalState" in output:
                    normalised_goal_state(output["goalState"])
                if "calibration" in output and (not isinstance(output["calibration"], dict) or output["calibration"].get("claim") != "NONE_BEFORE_PILOTS"):
                    raise GoalsInvalid("CALIBRATION_CLAIM_REFUSED")
            except (PuzzleDeclarationInvalid, UnderstandingInvalid, GoalsInvalid) as error:
                raise AdapterContractError("ADAPTER_OWNER_PROSE_REFUSED", envelope.correlation_id) from error
        if envelope.schema_version != TOOL_LOOP_VERSION:
            return
        if "ownerMessage" in output:
            try:
                validate_owner_message(output["ownerMessage"])
            except OwnerMessageInvalidError as error:
                raise AdapterContractError("ADAPTER_OWNER_PROSE_REFUSED", envelope.correlation_id) from error
        if find_owner_prose(output):
            raise AdapterContractError("ADAPTER_OWNER_PROSE_REFUSED", envelope.correlation_id)
        if proposals:
            try:
                block = self._registry.block(envelope.skill_id)
            except UnknownSkillError as error:
                raise AdapterContractError("ADAPTER_PROPOSAL_UNDECLARED", envelope.correlation_id) from error
            for proposal in proposals:
                payload = proposal.get("payload")
                payload_type = payload.get("type") if isinstance(payload, dict) else None
                if not isinstance(payload_type, str) or not block.declares(str(proposal.get("kind")), payload_type):
                    raise AdapterContractError("ADAPTER_PROPOSAL_UNDECLARED", envelope.correlation_id)
