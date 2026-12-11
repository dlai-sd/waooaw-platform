"""Shared building blocks of the wave 5 and 4 skills 11B, 11C and CMP: the one test-size rule, owner facts, counsel marker, identifier refusal."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §3, §4 (SH5-3 executor-wait marker, SH5-4 counsel marker, SH5-5 spend-plan shape) and G11C-4
# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill CMP (GCMP-9 test-size rule, SK-CMP-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R248 to WC218-R290
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from statistics import NormalDist
from typing import Any

from .owner_message import item
from .skill_support_d import has_money
from .skill_wave3_common import clean_text, entries, evidence_of, is_number
from .skill_wave4f_common import COUNSEL_NOT_REVIEWED, claim_hit
from .skills import SkillInputDenied

E3_PACK = "dma-executors-pack.md#5"
WINDOW_DAYS = 28
# 80 percent power and 5 percent significance, two sided: the two constants of the one test-size rule (GCMP-9, G11C-4).
Z_SIGNIFICANCE = NormalDist().inv_cdf(0.975)
Z_POWER = NormalDist().inv_cdf(0.80)
_IDENTIFIER_KEYS = frozenset(
    {
        "name", "fullname", "contactname", "phone", "phonenumber", "mobile", "email", "emailaddress", "rows",
        "contacts", "customers", "customerlist", "list", "records",
    }
)  # fmt: skip
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?:T[\d:.+Zz-]*)?")
_MONEY_KEYS = re.compile(r"(?i)^(?:amount|budget|spend|price|cost|rupees?|rs|inr|currency|accountid|adaccountid|account)$")


def required_sample_per_variant(baseline: float, lift: float) -> int | None:
    """The standard two-proportion sample size per variant at 80 percent power and 5 percent significance.

    `baseline` is the owner's own rate (0 to 1, exclusive) and `lift` the smallest relative lift worth acting on; None when
    either is unusable or the lifted rate would reach 1. This is the only place a sample size is worked out.
    """
    if not 0 < baseline < 1 or lift <= 0:
        return None
    lifted = baseline * (1 + lift)
    if lifted >= 1:
        return None
    pooled = (baseline + lifted) / 2
    spread = Z_SIGNIFICANCE * math.sqrt(2 * pooled * (1 - pooled)) + Z_POWER * math.sqrt(
        baseline * (1 - baseline) + lifted * (1 - lifted)
    )
    return math.ceil(spread**2 / (lifted - baseline) ** 2)


def owner_fact(context: Mapping[str, Any] | None, key: str) -> dict[str, Any] | None:
    """The first `facts` entry of this key that is evidence (an id, a provenance and a date); an undated fact is not a fact."""
    return next((entry for entry in entries(context, "facts") if entry.get("key") == key and evidence_of(entry)), None)


def fact_value(context: Mapping[str, Any] | None, key: str) -> tuple[Any, dict[str, str] | None]:
    entry = owner_fact(context, key)
    if entry is None:
        return None, None
    return entry.get("value"), evidence_of(entry)


def sample_gate(context: Mapping[str, Any] | None, variants: int) -> dict[str, Any]:
    """Whether a test may be proposed: the volume forecast within 28 days must reach the required sample for every variant.

    An absent or unusable fact is "not met" and names the item (`volume_missing`, `baseline_missing`, `lift_missing`,
    `volume_too_small`). No minimum visit count is written anywhere: the number comes from the owner's baseline and lift.
    """
    volume, volume_evidence = fact_value(context, "forecast_volume")
    entry = owner_fact(context, "forecast_volume")
    baseline, baseline_evidence = fact_value(context, "baseline_rate")
    lift, lift_evidence = fact_value(context, "smallest_lift")
    evidence = [value for value in (volume_evidence, baseline_evidence, lift_evidence) if value]
    gate: dict[str, Any] = {
        "met": False, "reason": "", "required": None, "forecast": None, "variants": variants, "evidence": evidence,
    }  # fmt: skip
    if not is_number(volume) or volume < 0 or entry is None or entry.get("windowDays") != WINDOW_DAYS:
        return {**gate, "reason": "volume_missing"}
    gate["forecast"] = volume
    if not is_number(baseline) or not 0 < baseline < 1:
        return {**gate, "reason": "baseline_missing"}
    if not is_number(lift) or lift <= 0:
        return {**gate, "reason": "lift_missing"}
    required = required_sample_per_variant(float(baseline), float(lift))
    if required is None:
        return {**gate, "reason": "lift_missing"}
    gate["required"] = required
    if volume < required * variants:
        return {**gate, "reason": "volume_too_small"}
    return {**gate, "met": True}


def wait_for(executor: str) -> str:
    """SH5-3: the one wording of an executor wait; the proposal is not executable and never carries a receipt."""
    return f"needs: {executor}"


def with_counsel(proposals: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """SH5-4: the counsel marker on every owner-facing proposal; ledger records (PREDICTION, LESSON) keep their closed schema."""
    marked: list[dict[str, Any]] = []
    for proposal in proposals:
        if proposal.get("kind") in {"FINDING", "CONTENT", "DIGEST", "CAMPAIGN_BRIEF"}:
            payload = {**proposal["payload"], **COUNSEL_NOT_REVIEWED}
            proposal = {**proposal, "payload": payload}
        marked.append(proposal)
    return marked


def without_ask(result: dict[str, Any]) -> dict[str, Any]:
    """An operation that asks nothing: the one `ask` of the shared review result is dropped."""
    message = dict(result["ownerMessage"])
    message["ask"] = None
    return {**result, "ownerMessage": message}


def _looks_like_identifier(text: str) -> bool:
    """A phone number or an e-mail address; a date or a time stamp is not one."""
    if _EMAIL.search(text):
        return True
    return any(sum(char.isdigit() for char in found.group()) >= 8 for found in _PHONE.finditer(_DATE.sub(" ", text)))


def refuse_identifiers(payload: Mapping[str, Any]) -> None:
    """A raw identifier in an invocation payload is refused by its code alone: nothing of it is echoed, logged or kept.

    A phone number, an e-mail address or a link as a value, or a key such as `phone`, `email`, `name` or a list of
    contacts, is a raw identifier (contract 7.4, SK-11B-R013). The tool results are screened apart, by `scrub_identifiers`.
    """

    def walk(value: Any) -> None:
        if isinstance(value, str):
            if _looks_like_identifier(value):
                raise SkillInputDenied("DMA_AUDIENCE_IDENTIFIER_REFUSED")
        elif isinstance(value, Mapping):
            for key, child in value.items():
                if re.sub(r"[_\-\s]", "", str(key)).lower() in _IDENTIFIER_KEYS:
                    raise SkillInputDenied("DMA_AUDIENCE_IDENTIFIER_REFUSED")
                walk(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                walk(child)

    walk({name: child for name, child in payload.items() if name != "toolResults"})


def scrub_identifiers(results: Mapping[str, dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], int]:
    """The `context.read` result without any fact that holds an identifier, and how many were dropped (they are never used)."""
    context = results.get("context")
    if not isinstance(context, Mapping) or not isinstance(context.get("data"), Mapping):
        return dict(results), 0
    kept: dict[str, Any] = {}
    dropped = 0
    for kind, found in context["data"].items():
        if not isinstance(found, list):
            kept[kind] = found
            continue
        clean = [entry for entry in found if not _holds_identifier(entry)]
        dropped += len(found) - len(clean)
        kept[kind] = clean
    return {**results, "context": {**context, "data": kept}}, dropped


def _holds_identifier(value: Any) -> bool:
    try:
        refuse_identifiers({"value": value})
    except SkillInputDenied:
        return True
    return False


def has_figure_of_money(value: Any) -> bool:
    """A rupee amount or a money-named field anywhere in a proposal: no figure of money without a Thread Catalog basis."""
    if isinstance(value, str):
        return has_money(value)
    if isinstance(value, Mapping):
        return any(_MONEY_KEYS.match(str(key)) or has_figure_of_money(child) for key, child in value.items())
    if isinstance(value, (list, tuple)):
        return any(has_figure_of_money(child) for child in value)
    return False


def clean_claim_text(value: Any, limit: int, approved: Sequence[str] = ()) -> str | None:
    """Plain wording with no banned claim and no money figure, or None."""
    text = clean_text(value, limit)
    if text is None or claim_hit(text, approved) or has_money(text):
        return None
    return text


def evidence_entries(index: Mapping[str, dict[str, str]], ids: Sequence[str]) -> list[dict[str, str]]:
    return [index[ident] for ident in dict.fromkeys(ids) if ident in index]


def not_met(code: str) -> dict[str, Any]:
    return item("not_ready.reason", {"reason": code})
