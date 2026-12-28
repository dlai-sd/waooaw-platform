# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R049 (dynamic professional expertise: consult, discover, apply within the turn)
# Constitutional basis: C-059, C-101
"""Admitted skill expertise for the employed reasoner: what the professional knows how to do well, consulted within the same turn.

The compact skill lines tell the reasoner what a skill is for; they do not tell it how a good practitioner does the work. A skill's own instruction layer holds
execution contracts (output formats, evidence ids), which are not advice. This module reads the ONE section of that layer that the skill's owner marked as
consultable expertise (`## EXPERTISE`), through an index of admitted assets.

Discovery is the reasoner's. Two routes put expertise in front of it, and neither is the only one:
  * a shortlist, as an ASSIST: the platform pre-loads the few skills the turn's own signals point at (the confirmed goals and the goal reading, the owner's
    latest words, what the owner said earlier, what the platform knows of the business, and the unverified prerequisites of those skills). Matching the
    owner's words against a skill's declared topics is one signal among these, never the whole selection, and it can only ADD guidance, never withhold it;
  * the reasoner's own request: every consultable skill not yet loaded is offered as a catalogue (`expertiseAvailable`: skill and what it is for), and the
    reasoner names the ones it needs (`needsExpertise`). The platform returns their guidance and the reasoner answers again, once, in the same turn.
    A paraphrase that names no skill and matches no topic is therefore still discoverable by the reasoner's own understanding.

Three separations hold, each by construction:
  * consulting is not executing: a skill is consultable when it is ADMITTED for the relationship, whatever its `execution` word is (recommend-only skills are
    the ones advice is most needed for); whether it can be started is read from the same view and is never changed here;
  * an asset is used only when it is admitted at an allowed review status and its digest matches the index (a draft is never promoted: the allowed statuses are
    a setting of the professional, empty unless declared);
  * nothing here names a profession, a skill or a trade: the professional's index supplies the assets and the words that make one relevant.

The bounds (how many skills the shortlist loads, how many the reasoner may request, how much text each carries) are resource-control defaults the professional's
index may set; the ceilings below are only a safety backstop. They are not an architectural limit on how many skills a professional can have."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any

from intelligence.expertise_applicability import ADMITTED, AssetScope, RelationshipContext, resolve

logger = logging.getLogger(__name__)

SCHEMA = "waooaw.skill-expertise/v1"
SECTION_HEADER = re.compile(r"^## (?P<name>.+?)\s*$", re.MULTILINE)
DEFAULT_MAXIMUM_SKILLS = 3
DEFAULT_MAXIMUM_REQUESTED = 3
DEFAULT_MAXIMUM_CHARACTERS = 1800
DEFAULT_MAXIMUM_PACK_CHARACTERS = 1800
_PACK_ORDER = {"COMPLIANCE": 0, "APPENDIX": 1, "ARCHETYPE": 2}
_PACK_WEIGHT = {"COMPLIANCE": 1.5, "APPENDIX": 1.25, "ARCHETYPE": 1.0}


def _level(pack: ExpertisePack | None) -> str:
    return pack.scope.level if pack is not None and pack.scope is not None else ""


def _cue_words(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-z0-9]+", str(text).lower()) if len(word) >= 4]


def _cues(asset: ExpertiseAsset, extra: Collection[str]) -> set[str]:
    """What the task is about, as words: the skill's own topics and name, and the words of the owner's turn when there is one."""
    cues = {word for topic in asset.topics for word in _cue_words(topic)}
    cues |= set(_cue_words(asset.skill_id.replace("_", " ")))
    return cues | set(extra)


def _mandatory_length(text: str) -> int:
    lines = text.split("\n")
    bullets = [i for i, line in enumerate(lines) if line.startswith("- ")]
    if not bullets:
        return min(len(text), 400)
    chosen = {bullets[0], *(i for i in bullets if "source and freshness" in lines[i].lower())}
    return sum(len(lines[i]) + 1 for i in chosen)


def _excerpt(text: str, limit: int, cues: Collection[str]) -> tuple[str, bool]:
    """`text` when it fits `limit`; otherwise its opening bullet and its source-and-unknowns bullet (always kept, so a cut pack still says where it came from
    and what it does not know) plus the other bullets that mention the task's cues, most relevant first, back in their own order. Never invents or rewrites."""
    if len(text) <= limit:
        return text, False
    lines = text.split("\n")
    bullets = [i for i, line in enumerate(lines) if line.startswith("- ")]
    if not bullets:
        return text[:limit].rsplit("\n", 1)[0], True
    mandatory = {bullets[0], *(i for i in bullets if "source and freshness" in lines[i].lower())}
    chosen = set(mandatory)
    used = sum(len(lines[i]) + 1 for i in chosen)
    scored = sorted(
        (i for i in bullets if i not in chosen),
        key=lambda i: (-sum(1 for cue in cues if cue in lines[i].lower()), i),
    )
    for i in scored:
        if used + len(lines[i]) + 1 <= limit:
            chosen.add(i)
            used += len(lines[i]) + 1
    if used > limit:
        return "\n".join(lines[i] for i in sorted(chosen))[:limit].rsplit("\n", 1)[0], True
    return "\n".join(lines[i] for i in sorted(chosen)), True


CEILING_SKILLS = 12
CEILING_CHARACTERS = 4000
CEILING_PACK_CHARACTERS = (
    6000  # skill text (at most 4000) plus pack text must stay under the request's own guidance ceiling (9000)
)
MAXIMUM_ABOUT_CHARACTERS = 160
MAXIMUM_CONSULT_WHEN_CHARACTERS = 240
VERIFIED = "VERIFIED"


@dataclass(frozen=True)
class ExpertiseAsset:
    skill_id: str
    layer: str
    status: str
    digest: str
    text: str
    topics: tuple[str, ...]
    consult_when: str = ""
    # Present only when the asset declares where it applies (jurisdiction, business type, dates, topic, level); an asset without it is unchanged
    scope: AssetScope | None = None
    regulated: bool = False
    # The shared and archetype packs this skill's guidance is consulted with, in priority order (compliance first)
    packs: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExpertisePack:
    """Craft or domain knowledge several skills share (a shared pack) or that belongs to one kind of business (an archetype or business-type pack). It is never
    consulted on its own: it travels with the skill guidance that names it, under the same review status and applicability rules."""

    pack_id: str
    layer: str
    status: str
    digest: str
    text: str
    scope: AssetScope | None = None
    regulated: bool = False
    # Phrases the platform refuses in owner-facing text while this pack applies to the relationship (a restrictive guard, never a permission)
    refuse: tuple[str, ...] = ()
    # The skills this pack travels with without each skill naming it (a business-type pack is attached by the pack, not listed by every skill)
    attach_to: tuple[str, ...] = ()


@dataclass(frozen=True)
class Consulted:
    """What was consulted for one turn: the words the reasoner receives, and what is kept for the record (never the text itself)."""

    skill_id: str
    layer: str
    digest: str
    status: str
    execution: str
    reason: str
    text: str
    disclosures: tuple[str, ...] = ()
    packs: tuple[tuple[str, str, str], ...] = ()  # (pack id, digest, status) of every pack whose text was added
    excerpted: tuple[
        str, ...
    ] = ()  # the packs of which only the bullets relevant to the task were sent (the digest is still the whole pack's)

    def for_request(self) -> dict[str, Any]:
        request: dict[str, Any] = {"skillId": self.skill_id, "execution": self.execution, "guidance": self.text}
        if self.disclosures:
            request["disclosures"] = list(self.disclosures)
        return request

    def for_record(self) -> dict[str, Any]:
        record: dict[str, Any] = {
            "skillId": self.skill_id,
            "layer": self.layer,
            "digest": self.digest,
            "status": self.status,
            "execution": self.execution,
            "why": self.reason,
        }
        if self.disclosures:
            record["disclosures"] = list(self.disclosures)
        if self.packs:
            record["packs"] = [
                {"packId": pid, "digest": digest, "status": status, "excerpt": pid in self.excerpted}
                for pid, digest, status in self.packs
            ]
        return record


@dataclass(frozen=True)
class Signals:
    """Everything the turn knows that bears on which expertise matters, kept apart so each carries its own weight and none decides alone."""

    latest: str = ""
    earlier: Sequence[str] = ()  # what the owner said before, newest last
    goals: Sequence[Mapping[str, Any]] = ()
    focus: Sequence[Mapping[str, Any]] = ()
    business: Sequence[str] = ()  # what the platform holds about the business, as plain words


def section_text(layer_text: str, name: str) -> str | None:
    """The body of one `## NAME` section of a layer, or None when it has none."""
    matches = list(SECTION_HEADER.finditer(layer_text))
    for position, match in enumerate(matches):
        if match.group("name").strip().upper() == name.upper():
            end = matches[position + 1].start() if position + 1 < len(matches) else len(layer_text)
            body = layer_text[match.end() : end].strip()
            return body or None
    return None


def digest_of(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _words(text: str) -> str:
    """The text as lower-case words, separated by single spaces. A combining mark (a Devanagari vowel sign, for instance) belongs to its word: Python's `\\w`
    treats it as a separator, which cut Hindi and Marathi words into fragments."""
    kept = "".join(ch if unicodedata.category(ch)[0] in "LNM" or ch == "_" else " " for ch in text.lower())
    return " " + " ".join(kept.split()) + " "


def _hits(asset: ExpertiseAsset, text: str) -> int:
    said = _words(text)
    return sum(1 for topic in asset.topics if f" {_words(topic).strip()} " in said)


def _refusals(raw: Any) -> tuple[str, ...]:
    """`gate.refusePhrases` of a pack entry: at most 40 short phrases; anything else names none."""
    phrases = raw.get("refusePhrases") if isinstance(raw, Mapping) else None
    if not isinstance(phrases, list):
        return ()
    return tuple(item.strip() for item in phrases if isinstance(item, str) and 3 <= len(item.strip()) <= 60)[:40]


def _applicability(skill: str, raw: Any) -> tuple[AssetScope, bool] | bool | None:
    """The optional `applicability` block of an index entry: None when absent, False when malformed (the asset is then not served), otherwise its scope."""
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        return False

    def names(key: str) -> tuple[str, ...] | None:
        value = raw.get(key, ())
        if not isinstance(value, (list, tuple)) or not all(isinstance(entry, str) for entry in value):
            return None
        return tuple(str(entry) for entry in value)

    def day(key: str) -> date | bool | None:
        value = raw.get(key)
        if value is None:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return False

    jurisdictions, business_types = names("jurisdictions"), names("businessTypes")
    dates = [day(key) for key in ("effectiveFrom", "effectiveUntil", "reviewBy")]
    level, topic, position = raw.get("level"), raw.get("topic"), raw.get("position")
    if (
        jurisdictions is None
        or business_types is None
        or any(value is False for value in dates)
        or not all(isinstance(value, str) and value for value in (level, topic, position))
    ):
        return False
    effective_from, effective_until, review_by = (value if isinstance(value, date) else None for value in dates)
    return (
        AssetScope(
            skill,
            str(level),
            ADMITTED,
            str(topic),
            str(position),
            jurisdictions,
            business_types,
            effective_from,
            effective_until,
            review_by,
        ),
        raw.get("regulated") is True,
    )


@dataclass
class ExpertiseIndex:
    """The professional's admitted expertise assets. Loading is fail-closed per asset: an asset that is missing, has no expertise section or does not match its
    pinned digest is not served, and is listed in `rejected` so the reason is never silent."""

    assets: Mapping[str, ExpertiseAsset]
    maximum_skills: int = DEFAULT_MAXIMUM_SKILLS
    maximum_requested: int = DEFAULT_MAXIMUM_REQUESTED
    maximum_characters: int = DEFAULT_MAXIMUM_CHARACTERS
    rejected: list[dict[str, str]] = field(default_factory=list)
    disclosures: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    packs: Mapping[str, ExpertisePack] = field(default_factory=dict)
    maximum_pack_characters: int = DEFAULT_MAXIMUM_PACK_CHARACTERS
    # The kinds of business the index knows by the words owners use for them: id -> terms. Data of the professional, resolved here without naming any of them.
    business_types: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    # Set by `for_relationship` when the owner's words fit several kinds: which, and the refusals of all of them (a restriction is never lost to ambiguity)
    unclear_business_types: tuple[str, ...] = ()
    # Of those, the kinds that carry regulated guidance: while the business could be one of them, outward work waits for the owner to say which it is
    unclear_regulated: tuple[str, ...] = ()
    held_refusals: tuple[str, ...] = ()

    def candidate_business_types(self, stated: str) -> list[str]:
        """Every kind the owner's words could mean (more than one when the business is unclear), by the same vocabulary as `resolve_business_type`."""
        folded = re.sub(r"[^a-z0-9]+", " ", stated.lower()).strip()
        if not folded:
            return []
        return [
            business_type
            for business_type, terms in self.business_types.items()
            if folded == business_type.replace("_", " ") or any(re.search(rf"\b{re.escape(term)}", folded) for term in terms)
        ]

    def resolve_business_type(self, stated: str) -> str:
        """The business-type id for what the owner said (a free-text business type), by the index's own vocabulary: an id spelled out, or exactly one id
        whose terms appear at the start of a word. Several ids, or none, leave the text unchanged, so scoped packs fail closed for an unclear business."""
        folded = re.sub(r"[^a-z0-9]+", " ", stated.lower()).strip()
        if not folded or not self.business_types:
            return stated
        for business_type in self.business_types:
            if folded == business_type.replace("_", " "):
                return business_type
        matches = self.candidate_business_types(stated)
        return matches[0] if len(matches) == 1 else stated

    def for_relationship(self, context: RelationshipContext | None, on: date) -> ExpertiseIndex:
        """The index as it applies to one relationship on one date (WC229-R042). An asset that declares no applicability is kept as it is. A declared one is kept
        only when its jurisdiction, business type and dates match, and per topic the precedence of the applicability rules picks the governing asset: a conflict
        between equal assets, or a stale asset for a regulated claim, removes the topic's assets (the reasoner then has no guidance to quote, never a guess); a stale
        asset for an ordinary claim stays with a disclosure. An unknown context matches only assets with no jurisdiction or business-type limit."""
        known = context if context is not None else RelationshipContext("", "")
        resolved = self.resolve_business_type(known.business_type)
        candidates = self.candidate_business_types(known.business_type) if resolved == known.business_type else []
        if resolved != known.business_type:
            known = RelationshipContext(known.jurisdiction, resolved)
        kept: dict[str, ExpertiseAsset] = {}
        topics: dict[str, list[ExpertiseAsset]] = {}
        for skill, asset in self.assets.items():
            if asset.scope is None:
                kept[skill] = asset
            else:
                topics.setdefault(asset.scope.topic_key, []).append(asset)
        rejected = list(self.rejected)
        disclosures: dict[str, tuple[str, ...]] = dict(self.disclosures)
        for topic, members in topics.items():
            scopes = [replace(asset.scope, status=ADMITTED) for asset in members if asset.scope is not None]
            result = resolve(scopes, known, on, topic, regulated_claim=any(asset.regulated for asset in members))
            for asset_id, why in result.rejected:
                rejected.append({"skillId": asset_id, "why": why})
            if result.asset_id is None:
                for asset in members:
                    if asset.skill_id not in {asset_id for asset_id, _ in result.rejected}:
                        rejected.append({"skillId": asset.skill_id, "why": result.outcome})
                continue
            kept[result.asset_id] = self.assets[result.asset_id]
            if result.disclosures:
                disclosures[result.asset_id] = result.disclosures
            for asset in members:
                if asset.skill_id != result.asset_id and asset.skill_id not in {asset_id for asset_id, _ in result.rejected}:
                    rejected.append({"skillId": asset.skill_id, "why": "OUTRANKED"})
        kept_packs: dict[str, ExpertisePack] = {}
        for pack_id, pack in self.packs.items():
            if pack.scope is None:
                kept_packs[pack_id] = pack
                continue
            result = resolve(
                [replace(pack.scope, status=ADMITTED)], known, on, pack.scope.topic_key, regulated_claim=pack.regulated
            )
            if result.asset_id is None:
                reason = result.rejected[0][1] if result.rejected else result.outcome
                rejected.append({"skillId": pack_id, "why": reason})
                continue
            kept_packs[pack_id] = pack
            if result.disclosures:
                disclosures[pack_id] = result.disclosures
        # An unclear business (the words fit several kinds) gets no kind's knowledge, but it must not slip past a kind's restrictions: the refusals of every
        # kind it could be still apply, and the reasoner is told the business is unclear so it can ask the owner.
        held_refusals: list[str] = []
        unclear: tuple[str, ...] = ()
        unclear_regulated: tuple[str, ...] = ()
        if len(candidates) > 1:
            unclear = tuple(candidates)
            unclear_regulated = tuple(
                sorted(
                    {
                        business_type
                        for pack in self.packs.values()
                        if pack.regulated and pack.scope is not None
                        for business_type in pack.scope.business_types
                        if business_type in candidates
                    }
                )
            )
            held_refusals = [
                phrase
                for pack in self.packs.values()
                if pack.scope is not None and set(pack.scope.business_types) & set(candidates)
                for phrase in pack.refuse
            ]
            note = f"BUSINESS_TYPE_UNCLEAR:{'|'.join(candidates)}"
            for asset_id in kept:
                disclosures[asset_id] = (*disclosures.get(asset_id, ()), note)
        return replace(
            self,
            assets=kept,
            rejected=rejected,
            disclosures=disclosures,
            packs=kept_packs,
            unclear_business_types=unclear,
            unclear_regulated=unclear_regulated,
            held_refusals=tuple(held_refusals),
        )

    @classmethod
    def from_directory(cls, index_file: Path, layers_directory: Path) -> ExpertiseIndex:
        try:
            document = json.loads(index_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls({})
        if not isinstance(document, Mapping) or document.get("schema") != SCHEMA:
            return cls({})
        raw_limits = document.get("limits")
        limits: Mapping[str, Any] = raw_limits if isinstance(raw_limits, Mapping) else {}
        assets: dict[str, ExpertiseAsset] = {}
        rejected: list[dict[str, str]] = []
        for item in document.get("skills", ()):
            if not isinstance(item, Mapping) or not isinstance(item.get("skillId"), str):
                continue
            skill = str(item["skillId"])
            if "file" not in item and isinstance(item.get("packs"), (list, tuple)) and item.get("packs"):
                # A skill with no entry of its own that is consulted with its shared packs only (the shared-only tier): no text of its own, so no digest to pin.
                assets[skill] = ExpertiseAsset(
                    skill,
                    str(item.get("layer", "")),
                    str(item.get("reviewStatus", "")),
                    digest_of(""),
                    "",
                    tuple(str(topic).lower() for topic in item.get("topics", ()) if isinstance(topic, str) and topic.strip()),
                    str(item.get("consultWhen", "")).strip()[:MAXIMUM_CONSULT_WHEN_CHARACTERS],
                    None,
                    False,
                    tuple(str(pack) for pack in item["packs"] if isinstance(pack, str)),
                )
                continue
            try:
                text = (layers_directory / str(item["file"])).read_text(encoding="utf-8")
            except (OSError, KeyError):
                rejected.append({"skillId": skill, "why": "ASSET_MISSING"})
                continue
            body = section_text(text, str(item.get("section", "EXPERTISE")))
            if body is None:
                rejected.append({"skillId": skill, "why": "NO_EXPERTISE_SECTION"})
                continue
            if digest_of(body) != item.get("sha256"):
                rejected.append({"skillId": skill, "why": "DIGEST_MISMATCH"})
                continue
            parsed = _applicability(skill, item.get("applicability"))
            if parsed is False:
                rejected.append({"skillId": skill, "why": "BAD_APPLICABILITY"})
                continue
            scope, regulated = parsed if isinstance(parsed, tuple) else (None, False)
            named = item.get("packs", ())
            assets[skill] = ExpertiseAsset(
                skill,
                str(item.get("layer", "")),
                str(item.get("reviewStatus", "")),
                digest_of(body),
                body,
                tuple(str(topic).lower() for topic in item.get("topics", ()) if isinstance(topic, str) and topic.strip()),
                str(item.get("consultWhen", "")).strip()[:MAXIMUM_CONSULT_WHEN_CHARACTERS],
                scope,
                regulated,
                tuple(str(pack) for pack in named if isinstance(pack, str)) if isinstance(named, (list, tuple)) else (),
            )
        packs: dict[str, ExpertisePack] = {}
        for item in document.get("sharedPacks", ()):
            if not isinstance(item, Mapping) or not isinstance(item.get("packId"), str):
                continue
            pack_id = str(item["packId"])
            try:
                pack_text = (layers_directory / str(item["file"])).read_text(encoding="utf-8")
            except (OSError, KeyError):
                rejected.append({"skillId": pack_id, "why": "ASSET_MISSING"})
                continue
            pack_body = section_text(pack_text, str(item.get("section", "EXPERTISE")))
            if pack_body is None:
                rejected.append({"skillId": pack_id, "why": "NO_EXPERTISE_SECTION"})
                continue
            if digest_of(pack_body) != item.get("sha256"):
                rejected.append({"skillId": pack_id, "why": "DIGEST_MISMATCH"})
                continue
            pack_parsed = _applicability(pack_id, item.get("applicability"))
            if pack_parsed is False:
                rejected.append({"skillId": pack_id, "why": "BAD_APPLICABILITY"})
                continue
            pack_scope, pack_regulated = pack_parsed if isinstance(pack_parsed, tuple) else (None, False)
            packs[pack_id] = ExpertisePack(
                pack_id,
                str(item.get("layer", "")),
                str(item.get("reviewStatus", "")),
                digest_of(pack_body),
                pack_body,
                pack_scope,
                pack_regulated,
                _refusals(item.get("gate")),
                tuple(str(skill) for skill in item.get("attachTo", ()) if isinstance(skill, str))
                if isinstance(item.get("attachTo"), list)
                else (),
            )

        def bound(name: str, default: int, ceiling: int, floor: int = 1) -> int:
            try:
                return min(ceiling, max(floor, int(limits.get(name, default))))
            except (TypeError, ValueError):
                return default

        raw_types = document.get("businessTypes")
        business_types = {
            str(key): tuple(str(term).lower() for term in value.get("terms", ()) if isinstance(term, str) and term.strip())
            for key, value in (raw_types.items() if isinstance(raw_types, Mapping) else ())
            if isinstance(value, Mapping)
        }

        return cls(
            assets,
            bound("maximumSkills", DEFAULT_MAXIMUM_SKILLS, CEILING_SKILLS),
            bound("maximumRequested", DEFAULT_MAXIMUM_REQUESTED, CEILING_SKILLS),
            bound("maximumCharacters", DEFAULT_MAXIMUM_CHARACTERS, CEILING_CHARACTERS, 200),
            rejected,
            packs=packs,
            maximum_pack_characters=bound("maximumPackCharacters", DEFAULT_MAXIMUM_PACK_CHARACTERS, CEILING_PACK_CHARACTERS, 200),
            business_types=business_types,
        )

    # ---- what may be consulted -----------------------------------------------------------------------------------------------------------
    def refusals(self, statuses: Collection[str] | None = None) -> list[str]:
        """The phrases the applicable packs refuse in owner-facing text (every review status unless named: a refusal is restrictive, so a draft's holds too).
        Independent of what was consulted: a prohibition that applies to the relationship holds whether or not the guidance was loaded this turn."""
        return [
            phrase for pack in self.packs.values() if statuses is None or pack.status in set(statuses) for phrase in pack.refuse
        ] + list(self.held_refusals)

    def consultable(
        self, skills: Sequence[Mapping[str, Any]], statuses: Collection[str]
    ) -> dict[str, tuple[ExpertiseAsset, Mapping[str, Any]]]:
        """The assets of skills that are ADMITTED (they appear in the admitted skill views) at an allowed review status, with the view of each. The `execution`
        word plays no part: a skill that can only be recommended is consultable, because consulting is not executing."""
        allowed = set(statuses)
        views = {
            str(item["skillId"]): item for item in skills if isinstance(item, Mapping) and isinstance(item.get("skillId"), str)
        }
        return {
            skill: (asset, views[skill]) for skill, asset in self.assets.items() if skill in views and asset.status in allowed
        }

    def _consulted(
        self,
        asset: ExpertiseAsset,
        view: Mapping[str, Any],
        reason: str,
        statuses: Collection[str] = (),
        held_packs: Collection[str] = (),
        extra_cues: Collection[str] = (),
    ) -> Consulted:
        text = (
            asset.text if len(asset.text) <= self.maximum_characters else asset.text[: self.maximum_characters].rsplit("\n", 1)[0]
        )
        # The packs this skill names travel with its guidance, in the order the skill names them (compliance first), under the same review status and the
        # relationship's applicability, within one shared budget so the request stays bounded. A pack that is not admitted, not applicable or not found is
        # simply absent; the reasoner is never told it exists.
        allowed = set(statuses)
        carried: list[tuple[str, str, str]] = []
        notes = list(self.disclosures.get(asset.skill_id, ()))
        budget = self.maximum_pack_characters
        # Packs a pack attaches to this skill join the skill's own; the most specific applicable level comes first (compliance, business-type appendix,
        # archetype, shared) so a truncated budget never drops the narrower knowledge for the general.
        named_packs = [
            *asset.packs,
            *(pid for pid, pack in self.packs.items() if asset.skill_id in pack.attach_to and pid not in asset.packs),
        ]
        named_packs.sort(key=lambda pid: _PACK_ORDER.get(_level(self.packs.get(pid)), 3))
        eligible = [
            pack_id
            for pack_id in named_packs
            if (pack := self.packs.get(pack_id)) is not None and pack.status in allowed and pack_id not in held_packs
        ]
        # The budget is shared by weight, compliance first, and what a pack does not use passes on to the next. A pack larger than its share is cut down to
        # the bullets that matter for this task (never to its opening lines alone), so a regulated business keeps its compliance and its business knowledge
        # without a larger request.
        weights = [_PACK_WEIGHT.get(_level(self.packs[pid]), 1.0) for pid in eligible]
        remaining_weight = sum(weights)
        excerpted: list[str] = []
        cues = _cues(asset, extra_cues)
        for pack_id, weight in zip(eligible, weights, strict=True):
            pack = self.packs[pack_id]
            share = int(budget * weight / remaining_weight) if remaining_weight else 0
            remaining_weight -= weight
            mandatory = pack.scope is not None and pack.scope.level == "COMPLIANCE"
            if mandatory:
                # Mandatory guidance is never dropped for want of budget: its opening and its source-and-unknowns bullets are carried whatever the share.
                share = max(share, _mandatory_length(pack.text))
            if share < 200 and not mandatory:
                continue
            body, partial = _excerpt(pack.text, share, cues)
            if not body.strip():
                continue
            text += f"\n\n[{pack_id}]\n{body}" if text else f"[{pack_id}]\n{body}"
            budget -= len(body)
            carried.append((pack_id, pack.digest, pack.status))
            if partial:
                excerpted.append(pack_id)
            notes.extend(f"{pack_id}:{note}" for note in self.disclosures.get(pack_id, ()))
        return Consulted(
            asset.skill_id,
            asset.layer,
            asset.digest,
            asset.status,
            str(view.get("execution", "")),
            reason,
            text,
            tuple(notes),
            tuple(carried),
            tuple(excerpted),
        )

    # ---- route 1: the shortlist (an assist) ----------------------------------------------------------------------------------------------
    def shortlist(self, signals: Signals, skills: Sequence[Mapping[str, Any]], statuses: Collection[str]) -> list[Consulted]:
        """The few skills the turn's own signals point at, most relevant first. Several signals count, and the owner's topic words are only one of them; a
        turn with no signal at all returns nothing here and the reasoner can still ask (route 2)."""
        usable = self.consultable(skills, statuses)
        if not usable:
            return []
        score: dict[str, int] = {}
        why: dict[str, str] = {}

        def add(skill: str, points: int, reason: str) -> None:
            if skill in usable and points:
                score[skill] = score.get(skill, 0) + points
                why.setdefault(skill, reason)

        for goal in signals.goals:
            if isinstance(goal, Mapping):
                if isinstance(goal.get("skill"), str):
                    add(goal["skill"], 3, "GOAL_SKILL")
                goal_text = " ".join(str(goal.get(key, "")) for key in ("line", "title", "target"))
                for skill, (asset, _view) in usable.items():
                    add(skill, min(_hits(asset, goal_text), 2), "GOAL_WORDS")
        for reading in signals.focus:
            if isinstance(reading, Mapping):
                if isinstance(reading.get("skill"), str):
                    add(reading["skill"], 2, "GOAL_READING")
                for planned in reading.get("plan", ()) or ():
                    if isinstance(planned, str):
                        add(planned, 1, "GOAL_PLAN")
        earlier = " . ".join(signals.earlier[-4:])
        business = " . ".join(signals.business[:20])
        for skill, (asset, _view) in usable.items():
            add(skill, 2 * min(_hits(asset, signals.latest), 3), "OWNER_WORDS")
            add(skill, min(_hits(asset, earlier), 2), "EARLIER_CONVERSATION")
            add(skill, min(_hits(asset, business), 1), "BUSINESS_CONTEXT")
        # A prerequisite is a readiness fact about authority, not a reason to load its guidance: a skill is a capability, never a stage of the conversation.
        # The prerequisite stays on the catalogue and the reasoner asks for it when the owner's concern needs it.
        ranked = sorted(score, key=lambda skill: (-score[skill], skill))[: self.maximum_skills]
        chosen: list[Consulted] = []
        held: set[str] = set()
        for skill in ranked:
            item = self._consulted(usable[skill][0], usable[skill][1], why[skill], statuses, held, _cue_words(signals.latest))
            held.update(pack[0] for pack in item.packs)
            chosen.append(item)
        return chosen

    # ---- route 2: the reasoner's own request ---------------------------------------------------------------------------------------------
    def available(
        self, skills: Sequence[Mapping[str, Any]], statuses: Collection[str], loaded: Collection[str] = ()
    ) -> list[dict[str, str]]:
        """The catalogue the reasoner chooses from: every consultable skill not yet loaded, and what it is for (never its guidance)."""
        skip = set(loaded)
        return [
            {
                "skillId": skill,
                # `admittedSkills` already carries each skill's line; the catalogue repeats it only for a skill with no consultation note of its own
                **(
                    {"consultWhen": asset.consult_when}
                    if asset.consult_when
                    else {"about": str(view.get("line", "")).strip()[:MAXIMUM_ABOUT_CHARACTERS]}
                ),
            }
            for skill, (asset, view) in sorted(self.consultable(skills, statuses).items())
            if skill not in skip
        ]

    def fetch(
        self,
        requested: Sequence[str],
        skills: Sequence[Mapping[str, Any]],
        statuses: Collection[str],
        loaded: Collection[str] = (),
        held_packs: Collection[str] = (),
    ) -> list[Consulted]:
        """The guidance for the skills the reasoner named: only skills that are consultable and not yet loaded, in the order named, up to the professional's
        bound for requests. A name that is not on the catalogue returns nothing. A pack already sent this turn (`held_packs`) is not sent again."""
        usable = self.consultable(skills, statuses)
        skip = set(loaded)
        held = set(held_packs)
        chosen: list[Consulted] = []
        for skill in dict.fromkeys(requested):
            if skill in usable and skill not in skip and len(chosen) < self.maximum_requested:
                item = self._consulted(usable[skill][0], usable[skill][1], "REASONER_REQUEST", statuses, held)
                held.update(pack[0] for pack in item.packs)
                chosen.append(item)
        return chosen


__all__ = ["Consulted", "ExpertiseAsset", "ExpertiseIndex", "ExpertisePack", "Signals", "digest_of", "section_text"]
