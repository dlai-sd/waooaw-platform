"""The engagement policy port: the three places the shared planner knew the Trial, and the two checks that make speaking to a customer safe."""

# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-8
# Constitutional basis: C-059 (Implementation Traceability)
#
# `TrialEngagementPolicy` carries today's Trial code unchanged (mode, trial-safe capability and tool checks, stop priority) and returns no text
# reasons. `EmployedEngagementPolicy` admits only an active bounded relationship, declared capabilities and declared tools, and runs the text gate
# on every owner-facing `text` and `reason` before the owner sees it. A gate that cannot answer fails closed.

from __future__ import annotations

import logging
from collections.abc import Callable, Collection, Sequence
from datetime import datetime, timezone
from typing import Any, Protocol, runtime_checkable

from planner_declaration import Capability
from trial_tools import CONTINUITY_MODE, ESSENTIAL_MODE, HIRE_ADVISORY_MODE, KNOWN_MODES, TRIAL_MODE, TrialToolSet

logger = logging.getLogger(__name__)


class Wake(Protocol):
    """What a policy reads of a wake; trial_planner.Wake satisfies it (no import, so no cycle)."""

    @property
    def mode(self) -> str | None: ...

    @property
    def now(self) -> datetime: ...

    @property
    def trial_expires_at(self) -> datetime | None: ...


class ProposedStep(Protocol):
    """What a policy reads of a proposed step; trial_planner.ProposedStep satisfies it."""

    @property
    def text(self) -> str | None: ...

    @property
    def reason(self) -> str | None: ...


EMPLOYED_MODE = "ACTIVE_BOUNDED"
TEXT_REASONS = frozenset(
    {
        "GUARANTEE_PROMISE",
        "CLAIM_NOT_ALLOWED",
        "UNSUPPORTED_CLAIM",
        "REPEATED_QUESTION",
        "PUBLIC_PERSONAL_DATA",
        "SCOPE_EXCEEDED",
        "TEXT_GATE_UNAVAILABLE",
    }
)
TEXT_GATE_UNAVAILABLE = "TEXT_GATE_UNAVAILABLE"
# Refusals about the structure of a plan, not about the words: advice that was refused only for these may be given as plain advice (see TurnPlanner._salvage).
STRUCTURAL_PLAN_REASONS = frozenset({"SKILL_PLAN_INVALID", "SKILL_PLAN_CONFLICT"})
# Refusals of what a step would START (an action, a capability, a question, a target, a tool, a skill's readiness): the advice in the same step is judged on its own
# words, so it may still be given when only these refuse the step. Refusals about consent, another relationship, the step cap or the words themselves are not here.
EXECUTION_REFUSAL_REASONS = STRUCTURAL_PLAN_REASONS | frozenset(
    {
        "ACTION_NOT_DECLARED",
        "CAPABILITY_NOT_DECLARED",
        "REQUIRES_UNMET",
        "ASK_UNKNOWN",
        "ASK_DECLINED",
        "TARGET_NOT_ALLOWED",
        "TOOL_NOT_DECLARED",
        "SKILL_INELIGIBLE",
        "LEARNED_FROM_UNKNOWN",
        "REPLAN_DECLINED",
        "REPLAN_REASON_REQUIRED",
        "REPLAN_EXPECTED_REQUIRED",
        "ESCALATE_TARGET_INVALID",
    }
)
STEP_CHECK_UNAVAILABLE = "STEP_CHECK_UNAVAILABLE"
MAXIMUM_REPAIR_DETAILS = 6


def _figure_word(token: str) -> str:
    """A figure the numeric guard could not tie (`4.1` reads `UNTIED_FIGURE:4_1`), as a closed word for the repair request."""
    folded = "".join(ch if ch.isalnum() and ch.isascii() else "_" for ch in str(token).upper())
    return f"UNTIED_FIGURE:{folded}"[:64]


def _promise_word(phrase: str) -> str:
    """A listed promise phrase as a closed word the reasoner can be shown (`100 percent` reads `PROMISE_WORD:100_PERCENT`): upper case, `%` as PERCENT, anything else
    that is not a letter or a digit as `_`, at most 64 characters."""
    folded = "".join(ch if ch.isalnum() and ch.isascii() else "_" for ch in phrase.upper().replace("%", "PERCENT"))
    return f"PROMISE_WORD:{folded}"[:64]


# Refusals of the step's own checks (a citation, a replan); the text gate has no wording for them.
STEP_REASONS = frozenset(
    {
        "LEARNED_FROM_UNKNOWN",
        "REPLAN_DECLINED",
        "REPLAN_REASON_REQUIRED",
        "REPLAN_EXPECTED_REQUIRED",
        "SKILL_PLAN_INVALID",
        "SKILL_PLAN_CONFLICT",
        STEP_CHECK_UNAVAILABLE,
    }
)
TRIAL_STOP_PRIORITY = ("BUDGET_SPENT", "ESTIMATE_UNAVAILABLE", "MODE_UNKNOWN", "MODE_NOT_TRIAL", "TRIAL_EXPIRED")
EMPLOYED_STOP_PRIORITY = ("BUDGET_SPENT", "ESTIMATE_UNAVAILABLE", "MODE_UNKNOWN", "MODE_ESSENTIAL_ONLY", "MODE_NOT_EMPLOYED")
# The modes in which an employed relationship may engage; the bounded one (ADR-074 Amendment 1 decision 1) runs conversation only.
EMPLOYED_ENGAGING_MODES = frozenset({EMPLOYED_MODE, CONTINUITY_MODE})


@runtime_checkable
class EngagementPolicy(Protocol):
    def mode_reason(self, wake: Wake) -> str | None:
        """A closed refusal word when the relationship's mode does not admit this engagement, else None."""

    def capability_reasons(self, capability: Capability) -> list[str]:
        """Tool and safety eligibility of one declared capability; empty when it may run."""

    def stop_priority(self) -> tuple[str, ...]:
        """What a refused step becomes: a wait turn carrying the first of these found among the refusals."""

    def text_reasons(self, step: ProposedStep, language: str, script: str) -> list[str]:
        """Reasons an owner-facing text or reason may not be shown; empty when it may."""

    def refusal_line(self, reasons: Sequence[str], language: str, script: str) -> str | None:
        """One plain line with a compliant alternative for a refused text; None when there is nothing to say."""


class TrialEngagementPolicy:
    """Today's Trial behaviour, moved unchanged out of the admission gate."""

    proposal_schema = 1

    def __init__(self, trial_tools: TrialToolSet) -> None:
        self._trial_tools = trial_tools

    def mode_reason(self, wake: Wake) -> str | None:
        if wake.mode not in KNOWN_MODES:
            return "MODE_UNKNOWN"
        if wake.mode == HIRE_ADVISORY_MODE:
            return None
        if wake.mode != TRIAL_MODE:
            return "MODE_NOT_TRIAL"
        if wake.trial_expires_at is None:
            return "MODE_UNKNOWN"
        expires = wake.trial_expires_at if wake.trial_expires_at.tzinfo else wake.trial_expires_at.replace(tzinfo=timezone.utc)
        return "TRIAL_EXPIRED" if wake.now >= expires else None

    def capability_reasons(self, capability: Capability) -> list[str]:
        reasons: list[str] = []
        if not capability.trial_safe:
            reasons.append("CAPABILITY_NOT_TRIAL_SAFE")
        if any(not self._trial_tools.allows(tool) for tool in capability.tools):
            reasons.append("TOOL_NOT_TRIAL_SAFE")
        return reasons

    def stop_priority(self) -> tuple[str, ...]:
        return TRIAL_STOP_PRIORITY

    def text_reasons(self, step: ProposedStep, language: str, script: str) -> list[str]:
        return []

    def refusal_line(self, reasons: Sequence[str], language: str, script: str) -> str | None:
        return None

    def escalates(self, reasons: Sequence[str]) -> bool:
        return False


class EmployedEngagementPolicy:
    """An active, bounded relationship: the capability is in the admitted declaration (the gate looked it up), its tools are declared for this
    professional, its skill is eligible, and the owner-facing words pass the text gate."""

    proposal_schema = 2

    def __init__(
        self,
        text_gate: Any,
        *,
        declared_tools: Collection[str] | None = None,
        skill_eligible: Callable[[Capability], bool] | None = None,
        step_checks: Sequence[Callable[[Any], list[str]]] = (),
        salvage: Callable[[ProposedStep, Sequence[str]], ProposedStep | None] | None = None,
        continuity_admitted: Callable[[Capability], bool] | None = None,
    ) -> None:
        self._continuity_admitted = continuity_admitted
        self._gate = text_gate
        self._declared_tools = None if declared_tools is None else frozenset(declared_tools)
        self._skill_eligible = skill_eligible
        self._step_checks = tuple(step_checks)
        self._salvage = salvage

    def salvage(self, step: ProposedStep, reasons: Sequence[str]) -> ProposedStep | None:
        """The independently safe advice inside a step refused only for its structure, as a plain advice step, or None. The planner still checks it as any
        other step (text gate, linter, policy); this only removes what the refusal was about."""
        return None if self._salvage is None else self._salvage(step, reasons)

    def mode_reason(self, wake: Wake) -> str | None:
        if wake.mode not in KNOWN_MODES:
            return "MODE_UNKNOWN"
        if wake.mode == ESSENTIAL_MODE:
            return "MODE_ESSENTIAL_ONLY"
        return None if wake.mode in EMPLOYED_ENGAGING_MODES else "MODE_NOT_EMPLOYED"

    def bounded_reasons(self, wake: Wake, capability: Capability | None) -> list[str]:
        """CONTINUITY_BOUNDED is bounded professional duty, not a blanket tool ban (ADR-074 Amendment 1 decision 1): a tool-bearing capability runs only when
        the governed continuity controls admit it: a capability its admitted declaration marks `continuity` (the essential read and reconciliation ones), or the
        stricter `continuity_admitted` control a caller supplies. A capability not so marked is not admitted: unknown is never permissive. The ordinary
        reasons for the step still apply on top. ESSENTIAL_ONLY never reaches here: its deterministic customer rights and controls run ahead of any model turn."""
        if wake.mode != CONTINUITY_MODE or capability is None or not capability.tools:
            return []
        admitted = self._continuity_admitted
        if admitted is None:
            return [] if capability.continuity else ["CONTINUITY_CAPABILITY_NOT_ADMITTED"]
        return [] if admitted(capability) else ["CONTINUITY_CAPABILITY_NOT_ADMITTED"]

    def capability_reasons(self, capability: Capability) -> list[str]:
        reasons: list[str] = []
        if self._declared_tools is not None and any(tool not in self._declared_tools for tool in capability.tools):
            reasons.append("TOOL_NOT_DECLARED")
        if self._skill_eligible is not None and not self._skill_eligible(capability):
            reasons.append("SKILL_INELIGIBLE")
        return reasons

    def stop_priority(self) -> tuple[str, ...]:
        return EMPLOYED_STOP_PRIORITY

    def text_reasons(self, step: ProposedStep, language: str, script: str) -> list[str]:
        found: set[str] = set()
        for check in self._step_checks:
            try:
                found.update(str(reason) for reason in check(step))
            except Exception:
                logger.warning("A step check raised: the step is refused", exc_info=True)
                found.add(STEP_CHECK_UNAVAILABLE)
        # Only the words the customer is shown go through the gate: the rationale is internal (never delivered, kept only as a digest) and still passes the linter.
        for text in (step.text,):
            if not text:
                continue
            try:
                found.update(str(reason) for reason in self._gate.reasons(text, language, script))
            except Exception:
                logger.warning("Text gate raised: the text is refused", exc_info=True)
                found.add(TEXT_GATE_UNAVAILABLE)
        return sorted(found)

    def repair_detail(self, step: ProposedStep) -> list[str]:
        """What a refused step was refused for, in closed words the reasoner is shown beside the reasons (`NEEDS_FIRST:<SKILL>:<NEED>`), so the repair
        changes the cause and not a guess. A check that has nothing more to say adds nothing; a check that raises adds nothing."""
        words: list[str] = []
        figures = getattr(self._gate, "figures_not_tied", None)
        if figures is not None and getattr(step, "text", None):
            try:
                words += [_figure_word(token) for token in (figures(step.text) or [])]
            except Exception:
                logger.warning("The figure check could not name its figure", exc_info=True)
        phrases = getattr(self._gate, "promise_phrases", None)
        if phrases is not None and getattr(step, "text", None):
            try:
                words += [_promise_word(phrase) for phrase in (phrases(step.text) or [])]
            except Exception:
                logger.warning("The promise check could not name its phrase", exc_info=True)
        for check in self._step_checks:
            explain = getattr(check, "detail", None)
            if explain is None:
                continue
            try:
                words += [str(word) for word in explain(step)]
            except Exception:
                logger.warning("A step check could not explain its refusal", exc_info=True)
        return list(dict.fromkeys(words))[:MAXIMUM_REPAIR_DETAILS]

    def refusal_line(self, reasons: Sequence[str], language: str, script: str) -> str | None:
        if not reasons:
            return None
        try:
            line: str | None = self._gate.refusal_line(reasons, language, script)
            return line
        except Exception:
            logger.warning("Text gate could not word the refusal", exc_info=True)
            return None

    def escalates(self, reasons: Sequence[str]) -> bool:
        reasons = [reason for reason in reasons if reason not in STEP_REASONS]
        if not reasons:
            return False
        try:
            return bool(self._gate.escalates(reasons))
        except Exception:
            return True


__all__ = [
    "EMPLOYED_MODE",
    "EMPLOYED_STOP_PRIORITY",
    "EXECUTION_REFUSAL_REASONS",
    "STRUCTURAL_PLAN_REASONS",
    "TEXT_GATE_UNAVAILABLE",
    "TEXT_REASONS",
    "TRIAL_STOP_PRIORITY",
    "EmployedEngagementPolicy",
    "EngagementPolicy",
    "TrialEngagementPolicy",
]
