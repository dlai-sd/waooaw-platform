"""The show-ahead preview: the first week's calendar and two or three drafts, as previews only. Never published, no package unit used."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.10 (WC220-R030, WC220-R049)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `operation.create_platform_drafts` (the delivered draft builder: platform style and the review checks, so a draft that fails a check is
# never shown), `understanding.never_claim_check` (the domain pack's never-claim words), `improvement.apply_lessons` (what the owner changed
# before shapes the next draft). Text only, no media and no model: every word comes from the pack's themes and the owner's own confirmed facts.

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from .goal_data import fill, text
from .improvement import apply_lessons
from .skills import SkillInputDenied
from .understanding import never_claim_check

PREVIEW_STATE = "PREVIEW"


def business_facts(piece_states: Mapping[str, Any] | None) -> dict[str, str]:
    """What a draft may say about us: the name, the place and what we offer, only from pieces the owner told or confirmed (never a guess)."""
    facts: dict[str, str] = {}
    for key, piece in (("name", "name"), ("where", "where"), ("service", "serv")):
        state = (piece_states or {}).get(piece)
        if isinstance(state, Mapping) and state.get("state") in ("CONFIRMED", "TOLD", "SEEN") and state.get("value"):
            facts[key] = str(state["value"])
    return facts


def _checked(body: str, never_claim: Sequence[str]) -> bool:
    return never_claim_check(body, never_claim)["ok"]


def build_preview(
    pack: Mapping[str, Any],
    facts: Mapping[str, str],
    *,
    never_claim: Sequence[str],
    lessons: Sequence[Mapping[str, Any]] = (),
    as_of: date | None = None,
    language: str = "en",
) -> dict[str, Any] | None:
    """The first week as a preview, or None while we do not know the name of the business (nothing is drafted from nothing)."""
    from .operation import create_platform_drafts  # imported here because the operation module imports the turn that imports this one

    if not facts.get("name"):
        return None
    preview = pack["preview"]
    week: list[dict[str, Any]] = []
    drafts: list[dict[str, Any]] = []
    for index, slot in enumerate(preview["calendar"]):
        theme = preview["themes"][slot["themeId"]]
        channel = preview["channels"][slot["channel"]]
        entry: dict[str, Any] = {
            "day": slot["day"],
            "date": (as_of + timedelta(days=slot["day"] - 1)).isoformat() if as_of else None,
            "channel": slot["channel"],
            "channelLabel": text(channel["label"], language, 80),
            "themeText": text(theme["label"], language, 120),
            "itemId": None,
        }
        week.append(entry)
        if len(drafts) >= int(preview["maxDrafts"]):
            continue
        title = fill(text(theme["title"], language, 160), facts)
        message = fill(text(theme["message"], language, 600), facts)
        try:
            made = create_platform_drafts(
                {
                    "story": {"title": title, "message": message, "layer": None},
                    "platforms": [slot["channel"]],
                    "brand": {"approvedClaims": [], "bannedWords": list(never_claim)},
                }
            )
        except SkillInputDenied:
            # A name or place the draft builder refuses (markup or braces) is never drafted from.
            continue
        if not made["proposals"]:
            continue
        proposal = made["proposals"][0]
        body, applied = proposal["body"], []
        for lesson in lessons:
            trial = apply_lessons(body, [lesson])
            if trial["applied"] and _checked(trial["text"], never_claim):
                body = trial["text"]
                applied.append(lesson)
        item_id = f"pv_{len(drafts) + 1}"
        entry["itemId"] = item_id
        checks = {check["checkId"]: check["passed"] for check in proposal["payload"]["reviewChecks"]}
        drafts.append(
            {
                "itemId": item_id,
                "day": slot["day"],
                "channel": slot["channel"],
                "channelLabel": entry["channelLabel"],
                "title": title,
                "text": body,
                "claimsCheck": "PASSED" if checks.get("CLAIMS") and checks.get("BRAND_VOICE") and _checked(body, never_claim) else "FAILED",
                "fitCheck": "PASSED" if checks.get("PLATFORM_FIT") else "FAILED",
                "learnedFromUs": [str(lesson["text"]) for lesson in applied],
            }
        )
    drafts = [draft for draft in drafts if draft["claimsCheck"] == "PASSED" and draft["fitCheck"] == "PASSED"]
    kept = {draft["itemId"] for draft in drafts}
    for entry in week:
        if entry["itemId"] not in kept:
            entry["itemId"] = None
    return {"week": week, "drafts": drafts}


__all__ = ["PREVIEW_STATE", "build_preview", "business_facts"]
