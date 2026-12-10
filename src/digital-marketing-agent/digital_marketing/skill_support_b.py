"""Shared support for the wave 1 skills 13, P9 and P10: guarded tool requests, evidence readers, ranges and the closed output."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §2, §5, §7 and §10 of skills 13, P9 and P10
# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.4, §4.6, §4.7 and §7
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from runtime_contract.tool_loop import TOOL_GROUPS

from .owner_message import item, owner_message
from .skills import SkillInputDenied

Request = Callable[[str, dict[str, Any], str, str, bool, str], dict[str, Any]]

LAYER = re.compile(r"^[a-z0-9_]+@[0-9]+$")
MINIMUM_BASIS_ROWS = 3
CONFIDENCES = ("low", "medium", "high")
READABLE = frozenset({"OK", "PARTIAL"})
CONFIRMED_PROVENANCE = frozenset({"OWNER_SAID", "CONFIRMED"})
# A key that names a secret, or a value shaped like one, is never allowed in the arguments of a tool.
_CREDENTIAL_KEY = re.compile(r"(?i)pass(word|code)|secret|token|api[_-]?key|credential|\botp\b|verification[_-]?code|cvv")
_CREDENTIAL_VALUE = re.compile(
    r"(?i)(pass(word|code)\s*[:=]\s*\S+|\b(sk|pk|ghp|xox[bp])[-_][A-Za-z0-9_-]{10,}|bearer\s+[A-Za-z0-9._-]{16,}|^[A-Za-z0-9+/_=-]{40,}$)"
)
_UNSAFE_TEXT = re.compile(r"[<>{}`\\]")
_WORDS = re.compile(r"[^\W_]+")
_POLICY_CHANNEL = {"google_business": "google", "instagram": "instagram", "facebook": "facebook"}


class UndeclaredToolError(SkillInputDenied):
    """The skill version does not declare this tool for this operation (C-041)."""


class CredentialInArgsError(SkillInputDenied):
    """A credential-looking value was about to leave in tool arguments."""


class UnpinnedLayerError(SkillInputDenied):
    """A prompt layer is not pinned as name@version, so no model call is made."""


class PredictionRefusedError(SkillInputDenied):
    """A prediction without a range, a basis or a valid confidence is refused."""


class EvidenceMissingError(SkillInputDenied):
    """A claim without observed evidence on every side it names is refused."""


def key(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]


def ref_of(*parts: str) -> str:
    """A short reference with a single letter run, so a stored code never reads as a sentence to the owner-prose check."""
    return "r" + str(int(hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest(), 16) % 10**8)


def plain(value: Any, maximum: int = 500) -> str:
    return _UNSAFE_TEXT.sub("", str(value)).strip()[:maximum]


def fold(value: Any) -> str:
    return " ".join(str(value).casefold().split())


def refuse_credentials(value: Any, where: str = "args") -> None:
    if isinstance(value, Mapping):
        for name, child in value.items():
            if isinstance(name, str) and _CREDENTIAL_KEY.search(name):
                raise CredentialInArgsError(f"{where}.{name}")
            refuse_credentials(child, f"{where}.{name}")
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            refuse_credentials(child, f"{where}[{index}]")
    elif isinstance(value, str) and _CREDENTIAL_VALUE.search(value):
        raise CredentialInArgsError(where)


def guarded(request: Request) -> Request:
    """The request builder of the router, with the credential refusal in front of it."""

    def build(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        refuse_credentials(args)
        return request(tool, args, cost_class, purpose, required, suffix)

    return build


class Requester:
    """Builds the requests of a later step from the tools the operation declares; mirrors the router's builder."""

    def __init__(self, declared: Mapping[str, bool], step: int) -> None:
        self._declared = dict(declared)
        self._step = step

    def __call__(
        self, tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str
    ) -> dict[str, Any]:
        if tool not in self._declared or tool not in TOOL_GROUPS:
            raise UndeclaredToolError(tool)
        refuse_credentials(args)
        return {
            "id": f"tr_s{self._step}{suffix}",
            "group": TOOL_GROUPS[tool],
            "tool": tool,
            "args": args,
            "costClass": cost_class,
            "purpose": purpose[:200],
            "required": required and self._declared[tool],
        }


def planned(state: dict[str, Any], requests: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """The same shape a stepped `start` returns: the state to resume from and the tools it needs."""
    return {"state": state, "tool_requests": list(requests)}


def is_planned(outcome: Mapping[str, Any]) -> bool:
    return set(outcome) == {"state", "tool_requests"}


def pinned_layers(payload: Mapping[str, Any], defaults: Mapping[str, str]) -> dict[str, str]:
    """L3 and L4 as name@version; anything else is refused before any request is built."""
    supplied = payload.get("promptLayers", {})
    layers = {**defaults, **(supplied if isinstance(supplied, Mapping) else {})}
    for name in ("L3", "L4"):
        if not isinstance(layers.get(name), str) or not LAYER.fullmatch(layers[name]):
            raise UnpinnedLayerError(name)
    return {"L3": layers["L3"], "L4": layers["L4"]}


def llm_request(
    request: Request, layers: Mapping[str, str], text: str, language: str, purpose: str, suffix: str
) -> dict[str, Any]:
    pinned = {name: layers[name] for name in ("L3", "L4")}
    if not all(LAYER.fullmatch(value) for value in pinned.values()):
        raise UnpinnedLayerError("promptLayers")
    args = {"promptLayers": pinned, "tier": "mid", "input": {"text": plain(text, 8000) or "none", "language": language}}
    return request("llm.complete", args, "model_mid", purpose, False, suffix)


def policy_request(request: Request, kind: str, channel: str, text: str, language: str, suffix: str) -> dict[str, Any]:
    args = {
        "kind": kind,
        "channel": _POLICY_CHANNEL.get(channel, "google"),
        "content": {"language": language, "text": text[:10000] or "none"},
    }
    return request("policy.check", args, "none", f"check the exact text for {kind.lower()}", False, suffix)


def usable_data(result: Any) -> dict[str, Any] | None:
    """What a tool returned, or None when it was refused, failed, out of scope or empty: nothing from a denied read is used."""
    if not isinstance(result, Mapping) or result.get("status") not in READABLE or result.get("errorCode") == "scope_denied":
        return None
    data = result.get("data")
    return dict(data) if isinstance(data, dict) else None


def error_of(result: Any) -> str:
    if not isinstance(result, Mapping):
        return "missing"
    code = result.get("errorCode")
    return str(code) if isinstance(code, str) and code else str(result.get("status", "missing")).lower()


def observation(result: Any) -> tuple[dict[str, dict[str, Any]], str] | None:
    """Facts of an observe.read result by key with their evidence, and the observation time; None when nothing was read."""
    data = usable_data(result)
    if data is None or data.get("status") not in {"ok", "partial"}:
        return None
    facts = {
        fact["key"]: fact
        for fact in data.get("facts", [])
        if isinstance(fact, dict) and isinstance(fact.get("key"), str) and fact.get("evidence")
    }
    return (facts, plain(data.get("observedAt", ""), 40)) if facts else None


def confirmed_facts(data: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Facts the owner said or confirmed, by key: the only facts a drafted text may use."""
    if data is None:
        return {}
    return {
        fact["key"]: fact
        for fact in data.get("facts", [])
        if isinstance(fact, dict) and isinstance(fact.get("key"), str) and fact.get("provenance") in CONFIRMED_PROVENANCE
    }


def invented_facts(text: str, used: Sequence[Any], facts: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """What a draft claims that no confirmed fact holds: a fact it names but is not confirmed, or a number nobody gave."""
    problems = [f"fact:{plain(name, 40)}" for name in used if name not in facts]
    known = " ".join(str(fact.get("value", "")) for fact in facts.values())
    known_numbers = set(re.findall(r"\d+", known))
    problems.extend(f"number:{number}" for number in re.findall(r"\d+", text) if number not in known_numbers)
    return problems


def build_prediction(
    metric: str, low: Any, high: Any, unit: str, confidence: str, horizon_days: int, basis: Sequence[str]
) -> dict[str, Any]:
    """A range with a confidence, a horizon and a basis; a single number, or no basis, is refused."""
    numbers = (low, high)
    if not all(isinstance(number, (int, float)) and not isinstance(number, bool) for number in numbers) or not low < high:
        raise PredictionRefusedError("range")
    if confidence not in CONFIDENCES or horizon_days < 1 or not basis or not all(isinstance(ref, str) and ref for ref in basis):
        raise PredictionRefusedError("confidence_horizon_basis")
    return {
        "type": "PREDICTION_RANGE",
        "metric": metric,
        "low": low,
        "high": high,
        "unit": unit,
        "confidence": confidence,
        "horizonDays": horizon_days,
        "basis": list(dict.fromkeys(basis)),
    }


def basis_rows(ledger: Mapping[str, Any] | None, metric: str) -> list[dict[str, Any]]:
    """The independent results of this relationship for one metric; a value the agent stated never counts."""
    if ledger is None:
        return []
    return [
        row
        for row in ledger.get("results", [])
        if isinstance(row, dict)
        and row.get("metric") == metric
        and row.get("derivation") == "INDEPENDENT"
        and isinstance(row.get("value"), (int, float))
        and not isinstance(row.get("value"), bool)
        and isinstance(row.get("resultId"), str)
    ]


def range_from_basis(ledger: Mapping[str, Any] | None, metric: str, unit: str, horizon_days: int) -> dict[str, Any] | None:
    """A range only from this relationship's own results or a dated public benchmark; None means "not enough data"."""
    rows = basis_rows(ledger, metric)
    if len(rows) >= MINIMUM_BASIS_ROWS:
        values = [float(row["value"]) for row in rows]
        if min(values) < max(values):
            confidence = "medium" if len(rows) > MINIMUM_BASIS_ROWS + 1 else "low"
            return build_prediction(
                metric, min(values), max(values), unit, confidence, horizon_days, [r["resultId"] for r in rows]
            )
    for benchmark in (ledger or {}).get("benchmarks", []):
        if isinstance(benchmark, dict) and benchmark.get("metric") == metric and isinstance(benchmark.get("benchmarkId"), str):
            span = benchmark.get("valueRange")
            if isinstance(span, dict) and benchmark.get("source") and benchmark.get("sourceDate"):
                return build_prediction(
                    metric, span.get("low"), span.get("high"), unit, "low", horizon_days, [benchmark["benchmarkId"]]
                )
    return None


def enough_data(ledger: Mapping[str, Any] | None, metric: str) -> bool:
    return len(basis_rows(ledger, metric)) >= MINIMUM_BASIS_ROWS


def copies_text(text: str, sources: Sequence[str], window: int = 5) -> bool:
    """True when the text repeats a run of `window` words from any source text (a competitor sentence or claim)."""
    words = [word.casefold() for word in _WORDS.findall(text)]
    grams = {tuple(words[index : index + window]) for index in range(max(len(words) - window + 1, 0))}
    for source in sources:
        tokens = [word.casefold() for word in _WORDS.findall(source)]
        if any(tuple(tokens[index : index + window]) in grams for index in range(max(len(tokens) - window + 1, 0))):
            return True
    return False


def proposal(kind: str, parts: Sequence[str], title: str, payload: dict[str, Any], reason: str = "") -> dict[str, Any]:
    return {
        "proposalKey": key(kind.lower(), *parts),
        "kind": kind,
        "title": plain(title, 160) or kind.title(),
        "reason": plain(reason, 200),
        "payload": payload,
        "sideEffects": [],
    }


def finish(
    kind: str,
    status: str,
    proposals: Sequence[dict[str, Any]],
    message: dict[str, Any],
    *,
    reason: str | None = None,
    withheld: Sequence[dict[str, str]] = (),
    limitations: Sequence[str] = (),
) -> dict[str, Any]:
    output: dict[str, Any] = {
        "kind": kind,
        "status": status,
        "proposals": list(proposals),
        "withheld": list(withheld),
        "limitations": list(dict.fromkeys(limitations)),
        "ownerMessage": message,
        "sideEffects": [],
    }
    if reason is not None:
        output["reason"] = reason
    return output


def not_ready(
    kind: str,
    reason: str,
    *,
    ask: dict[str, Any] | None = None,
    options: Sequence[dict[str, Any]] = (),
    observed: Sequence[dict[str, Any]] = (),
    unknown: Sequence[dict[str, Any]] = (),
    next_step: dict[str, Any] | None = None,
    status: str = "NOT_READY",
) -> dict[str, Any]:
    message = owner_message(
        observed=observed,
        unknown=[item("not_ready.reason", {"reason": reason}), *unknown],
        ask=ask,
        next_step=next_step,
        options=options,
    )
    return finish(kind, status, [], message, reason=reason)


def loop_required(kind: str) -> dict[str, Any]:
    """The 1.0.0 form of an operation that must observe before it answers: it says so and proposes nothing."""
    return not_ready(kind, "tool_loop_required", status="TOOL_LOOP_REQUIRED")


def policy_verdict(result: Any) -> tuple[str, str]:
    """The strictest reading of a policy.check result: only ALLOW passes, and an unavailable check holds the text."""
    data = usable_data(result)
    verdict = data.get("verdict") if data else None
    if verdict not in {"ALLOW", "ALLOW_WITH_CHANGES", "HOLD_FOR_OWNER", "BLOCK"}:
        return "HOLD_FOR_OWNER", ""
    return str(verdict), plain((data or {}).get("ruleSetVersion", ""), 40)


def policy_stamp(verdict: str, rule_set: str) -> dict[str, str]:
    return {"verdict": verdict, "ruleSetVersion": rule_set}


POLICY_BATCH = 8
_HELD = {"ALLOW_WITH_CHANGES": "policy_changes", "HOLD_FOR_OWNER": "policy_held", "BLOCK": "policy_blocked"}


def policy_batch(
    request: Request, drafts: Sequence[Mapping[str, Any]], start: int, language: str, kind: str
) -> list[dict[str, Any]]:
    """One policy.check per exact text, at most eight a step; the id suffix carries the draft's position."""
    chosen = drafts[start : start + POLICY_BATCH]
    return [
        policy_request(request, kind, str(draft["channel"]), str(draft["text"]), language, f"p{start + index}")
        for index, draft in enumerate(chosen)
    ]


def held_code(verdict: str) -> str | None:
    """None when the text passed; otherwise why it is held back: a changed text needs a new draft and a new check."""
    return _HELD.get(verdict)
