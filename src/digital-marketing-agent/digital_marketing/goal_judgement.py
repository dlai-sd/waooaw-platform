"""The goal judgement: an evidence packet, a reasoner port, the rule reasoner and the guarded judgement. A goal is judged by reasoning over what can be seen today, never by a model of past data."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.1, §6.2, §6.4 (WC220-R026, D14, Amendment A3)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `goal_guard.check_text` (which runs the shared injection rules, so observations and owner text are data and never commands), `goal_guard` (every draft, the model's or the
# rule's, passes the same deterministic guards), `goal_composer` (the counted units and the track a package acts on), `goal_benchmarks`
# (dated context items), `goal_data` (the ladder, the tracks and the pack's judgement words). The model-backed reasoner is injected by the
# caller through the trial-safe `llm.complete` tool under the trial budget; this module has none and asks for none. `RuleReasoner` is the
# deterministic fallback: it compares the goal's stage with the stage the business shows today and the package's counted units, in words, using
# only counted units and facts the owner confirmed or the agent saw. It never invents a number and never ends in a dead end.
# Domain words come only from the resolved pack (`goals.judgement`); nothing here names a trade.

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

from .goal_benchmarks import context_items
from .goal_composer import compose_tracks, component_availability, level_for_rung, package_units, track_for_rung
from .goal_data import FITS, LEVERS, NOT_ENOUGH, RUNG_IDS, fill, load_goal_words, load_ladder, text
from .goal_guard import JudgementInvalid, cap_fit, check_text, clean_text, fit_rank, guard_draft
from .understanding import to_ascii_digits

PACKET_SCHEMA = "waooaw.goal-evidence-packet/v1"
IN_PLACE = ("SEEN", "TOLD", "CONFIRMED")
STRONG = ("SEEN", "CONFIRMED")
MAX_FACT_TEXT = 200
MAX_OBSERVATIONS = 4
MAX_COMPETITORS = 3
MAX_CORRECTIONS_PER_GOAL = 2
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_COUNT_WORDS = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")

JUDGEMENT_SCHEMA: dict[str, Any] = {
    "schemaVersion": "1.0",
    "description": "Return only this object. Every reason names the evidence it rests on by a reference found in the packet's refs. No digit may express how likely a goal is, no figure may be promised, and no unit may be claimed beyond the counted units of the package.",
    "fit": list(FITS),
    "reasons": [{"text": "plain words", "evidenceRefs": ["a key of the packet's refs"]}],
    "assumptions": [{"id": "as_<measure>_<name>", "text": "plain words", "pieceId": "a piece id or null"}],
    "whatWouldChange": [{"lever": list(LEVERS), "text": "plain words"}],
    "firstSteps": [{"text": "plain words"}],
    "question": {"pieceId": "a piece id or null", "text": "plain words", "reasonKey": "ask.<name>", "skippable": True},
    "questionRule": "Present only when one answer would narrow the judgement most. With evidence thin the fit is NOT_ENOUGH_TO_SAY and the question is required.",
}


class ReasonerUnavailable(RuntimeError):
    """The model-backed reasoner could not answer (a timeout, an exhausted budget, or no answer); the rule reasoner is used."""

    def __init__(self, reason: str = "TIMEOUT") -> None:
        super().__init__(reason)
        self.reason = reason


class Reasoner(Protocol):
    """The reasoning port. Given the evidence packet and the draft schema it returns a JudgementDraft: `fit`, `reasons`, `assumptions`,
    `whatWouldChange`, `firstSteps` and an optional `question`. May raise `ReasonerUnavailable` or `TimeoutError`; nothing it returns is trusted
    until the guards have passed it."""

    def reason(self, packet: Mapping[str, Any], schema: Mapping[str, Any]) -> Mapping[str, Any]: ...


class PrecomputedReasoner:
    """A reasoner whose model call already happened (the tool loop's `llm.complete` result): one raw draft per goal id."""

    def __init__(self, drafts: Mapping[str, Any]) -> None:
        self._drafts = drafts

    def reason(self, packet: Mapping[str, Any], schema: Mapping[str, Any]) -> Mapping[str, Any]:
        draft = self._drafts.get(packet["goal"]["goalId"])
        if draft is None:
            raise ReasonerUnavailable("NO_ANSWER")
        return draft


class FailedReasoner:
    """A reasoner whose model call failed in the tool loop: a timeout, an exhausted budget, or an unusable answer."""

    def __init__(self, reason: str) -> None:
        if reason not in ("TIMEOUT", "INVALID", "BUDGET_EXHAUSTED"):
            raise ValueError("DMA_JUDGEMENT_FAILURE_INVALID")
        self._reason = reason

    def reason(self, packet: Mapping[str, Any], schema: Mapping[str, Any]) -> Mapping[str, Any]:
        if self._reason == "INVALID":
            raise JudgementInvalid("SHAPE_INVALID")
        raise ReasonerUnavailable(self._reason)


def reasoner_from_payload(payload: Mapping[str, Any]) -> Reasoner | None:
    """The reasoner a payload implies: a failed model call, drafts the tool loop already obtained (`judgementResults`, a mapping of goal id to
    draft), or none (the rule reasoner alone)."""
    failure = payload.get("judgementFailure")
    if failure is not None:
        return FailedReasoner(failure)
    drafts = payload.get("judgementResults")
    return PrecomputedReasoner(drafts) if isinstance(drafts, Mapping) else None


def build_reasoner_request(packet: Mapping[str, Any]) -> dict[str, Any]:
    """What the caller sends through `llm.complete`: the packet and the schema the answer must match."""
    return {"packet": dict(packet), "schema": JUDGEMENT_SCHEMA}


# ---- the evidence packet ----

def _piece_state(piece_states: Mapping[str, Any] | None, piece_id: str) -> str | None:
    stored = (piece_states or {}).get(piece_id)
    state = stored if isinstance(stored, str) else (stored.get("state") if isinstance(stored, Mapping) else None)
    return state if state in IN_PLACE else None


def _count(value: float) -> int:
    return int(value) if float(value).is_integer() else int(round(value))


def _numbers_in(value: str) -> list[int]:
    return [int(float(match.group().replace(",", ""))) for match in _NUMBER.finditer(to_ascii_digits(value))]


def owner_text_ok(value: Any) -> str | None:
    """A free text the owner or a page gave (an observation, a competitor, a correction) as inert words, or None when it carries an instruction,
    a promise, a likelihood or a banned word. Digits are allowed: they are facts that were seen or said, and are added to the numbers the packet
    allows only for that fact."""
    if not isinstance(value, str) or not value.strip():
        return None
    cleaned = clean_text(value, MAX_FACT_TEXT)
    probe = {"numbers": _numbers_in(cleaned), "ownerNumbers": [], "refs": {}, "unitCatalogue": []}
    return cleaned if not check_text(cleaned, probe) else None


def clean_observations(entries: Any) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for entry in entries[:MAX_OBSERVATIONS * 2] if isinstance(entries, Sequence) and not isinstance(entries, (str, bytes)) else []:
        words = owner_text_ok(entry.get("text") if isinstance(entry, Mapping) else None)
        if words and len(kept) < MAX_OBSERVATIONS:
            kept.append({"text": words, "sourceId": str(entry.get("sourceId") or "")[:40] or None})
    return kept


def clean_competitors(entries: Any) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for entry in entries[:MAX_COMPETITORS * 2] if isinstance(entries, Sequence) and not isinstance(entries, (str, bytes)) else []:
        if not isinstance(entry, Mapping):
            continue
        name, what = owner_text_ok(entry.get("name")), owner_text_ok(entry.get("observation"))
        if name and what and len(kept) < MAX_COMPETITORS:
            kept.append({"name": name[:60], "text": what})
    return kept


def _stage_state(judgement: Mapping[str, Any], piece_states: Mapping[str, Any] | None, baselines: Mapping[str, Any], measures: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The stage the business shows today, by rule: a stage is in place when enough of its pieces are told, seen or confirmed. A count the owner
    told us for a stage puts that stage and every stage before it in place. The current stage is the highest stage whose stage and every stage
    before it are in place."""
    count_index = max((RUNG_IDS.index(m["rung"]) for m in measures if m["baselineInput"] in baselines), default=-1)
    in_place: dict[str, list[str]] = {}
    current = -1
    reached_all = True
    for index, rung in enumerate(RUNG_IDS):
        spec = judgement["stageEvidence"][rung]
        placed = [piece for piece in spec["pieceIds"] if _piece_state(piece_states, piece)]
        in_place[rung] = placed
        reached = len(placed) >= int(spec["need"]) or index <= count_index
        reached_all = reached_all and reached
        if reached_all and reached:
            current = index
    return {"currentIndex": current, "inPlace": in_place}


def build_packet(
    *,
    pack: Mapping[str, Any],
    benchmarks: Mapping[str, Any],
    goal: Mapping[str, Any],
    measure: Mapping[str, Any],
    goal_text: str,
    state: Mapping[str, Any],
    piece_states: Mapping[str, Any] | None,
    piece_labels: Mapping[str, str],
    measures: Sequence[Mapping[str, Any]],
    package: Mapping[str, Any] | None = None,
    entitlement_known: bool = True,
    observations: Any = (),
    competitors: Any = (),
    message: str = "",
    language: str = "en",
) -> dict[str, Any]:
    """The EvidencePacket of one goal: the owner's goal facts (with their quotes), what each puzzle piece shows and how it is known (seen, told,
    confirmed), observations and competitor findings the caller supplied, the counted units of the package (never a price), the stage the goal
    sits at on the ladder and the stage the business shows today, the owner's corrections, and the dated context items. No number is invented:
    every number in the packet is a counted unit, the owner's own, seen on a page, or the horizon and day marks the pack declares."""
    judgement = pack["goals"]["judgement"]
    baselines = state.get("baselines", {})
    baseline = baselines.get(measure["baselineInput"])
    goal_index = RUNG_IDS.index(goal["rung"])
    stage = _stage_state(judgement, piece_states, baselines, measures)
    refs: dict[str, dict[str, Any]] = {}
    owner_numbers: set[int] = {int(goal["amount"])}
    seen_numbers: set[int] = set()
    owner_text: list[str] = [str(goal.get("quote") or ""), message]

    refs[f"goal:{goal['goalId']}"] = {"kind": "OWNER_WORDS", "text": clean_text(goal.get("quote") or goal_text, MAX_FACT_TEXT)}
    if goal["kind"] == "PERCENT_MORE":
        owner_numbers.add(100)
    if isinstance(baseline, Mapping) and baseline.get("high") is not None:
        owner_numbers.add(_count(baseline["high"]))
        owner_text.append(str(baseline.get("quote") or ""))
        refs[f"owner:{measure['measureId']}"] = {"kind": "OWNER_WORDS", "text": clean_text(baseline.get("quote") or "", MAX_FACT_TEXT) or measure["measureId"]}

    pieces: list[dict[str, Any]] = []
    for rung in RUNG_IDS:
        for piece_id in stage["inPlace"][rung]:
            if any(item["pieceId"] == piece_id for item in pieces):
                continue
            piece_state = _piece_state(piece_states, piece_id)
            pieces.append({"pieceId": piece_id, "state": piece_state, "label": plain_label(piece_labels.get(piece_id) or piece_id), "stage": rung})
            refs[f"piece:{piece_id}"] = {"kind": "PIECE", "state": piece_state, "text": plain_label(piece_labels.get(piece_id) or piece_id)}

    seen = clean_observations(observations)
    for index, entry in enumerate(seen):
        refs[f"obs:{index}"] = {"kind": "OBSERVATION", "text": entry["text"]}
        seen_numbers.update(_numbers_in(entry["text"]))
    rivals = clean_competitors(competitors)
    for index, entry in enumerate(rivals):
        refs[f"competitor:{index}"] = {"kind": "COMPETITOR", "text": f"{entry['name']}: {entry['text']}"}
        seen_numbers.update(_numbers_in(entry["name"] + " " + entry["text"]))

    corrections: list[dict[str, Any]] = []
    for correction in state.get("corrections", []):
        words = owner_text_ok(correction.get("text")) if correction.get("goalId") == goal["goalId"] else None
        if words and len(corrections) < MAX_CORRECTIONS_PER_GOAL:
            corrections.append({"correctionId": correction["correctionId"], "assumptionId": correction["assumptionId"], "text": words})
            refs[f"corr:{correction['correctionId']}"] = {"kind": "CORRECTION", "text": words}
            owner_numbers.update(_numbers_in(words))
            owner_text.append(words)

    composition: list[dict[str, Any]] = []
    units: dict[str, int | float] = {}
    track = track_for_rung(goal["rung"])
    package_block: dict[str, Any] = {"known": False, "packageCode": None, "name": None, "trackLevel": None, "units": []}
    unit_words = judgement["unitWords"]
    if package is not None:
        units = package_units(package)
        composition = compose_tracks(units, entitlement_known=entitlement_known)["composition"]
        package_block = {
            "known": True,
            "packageCode": package["packageCode"],
            "name": package["name"],
            "trackLevel": level_for_rung(composition, goal["rung"]),
            "units": [
                {"componentId": cid, "quantity": _count(quantity), "words": [unit_words[cid]["one"], unit_words[cid]["many"]] if cid in unit_words else []}
                for cid, quantity in sorted(units.items())
                if quantity > 0
            ],
        }
        refs[f"pkg:{package['packageCode']}"] = {"kind": "PACKAGE", "text": clean_text(package["name"], 60)}
    else:
        refs["pkg:unknown"] = {"kind": "PACKAGE", "text": "package not readable"}
    package_block["track"] = (
        {"trackRef": track["trackRef"], "label": text(track["label"], language, 60), "needed": [dict(unit) for unit in track["minimumViableSet"]]} if track else None
    )

    bench: list[dict[str, Any]] = []
    for item in context_items(benchmarks, goal["rung"]):
        bench.append({"itemId": item["itemId"], "text": clean_text(item["contextLine"], 240)})
        refs[f"bench:{item['itemId']}"] = {"kind": "CONTEXT", "text": clean_text(item["contextLine"], 240)}

    evidence_count = len(pieces) + (1 if baseline else 0) + len(seen) + len(rivals) + len(corrections)
    current = stage["currentIndex"]
    current_rung = RUNG_IDS[current] if current >= 0 else None
    supporting = stage["inPlace"].get(current_rung or "", [])
    strong = any(_piece_state(piece_states, piece) in STRONG for piece in supporting)
    has_baseline = isinstance(baseline, Mapping) and baseline.get("high") is not None
    goal_reached = bool(has_baseline and goal["kind"] != "PERCENT_MORE" and int(goal["amount"]) <= _count(baseline["high"]))
    growth_asked = not goal_reached
    spec = judgement["stageEvidence"][goal["rung"]]
    needs_connection = bool(spec.get("inside")) and len(stage["inPlace"][goal["rung"]]) < int(spec["need"])

    numbers = {*owner_numbers, *seen_numbers, int(judgement["trialDays"]), int(judgement["firstFindingsDay"]), int(pack["goals"]["horizonDays"])}
    numbers |= {_count(unit["quantity"]) for unit in package_block["units"]}
    catalogue = [
        {"componentId": cid, "words": [words["one"], words["many"]], "quantity": _count(units.get(cid, 0))} for cid, words in sorted(unit_words.items())
    ]
    measure_words = sorted({text(m["short"], language, 60).lower() for m in measures} | {"rupees"})
    packet: dict[str, Any] = {
        "schema": PACKET_SCHEMA,
        "language": language,
        "goal": {
            "goalId": goal["goalId"],
            "measureId": measure["measureId"],
            "rung": goal["rung"],
            "kind": goal["kind"],
            "amount": int(goal["amount"]),
            "text": goal_text,
            "quote": clean_text(goal.get("quote") or "", MAX_FACT_TEXT),
            "horizonDays": int(goal["horizonDays"]),
        },
        "ladder": {
            "goalStage": goal["rung"],
            "currentStage": current_rung,
            "stagesAhead": goal_index - current,
            "growthAsked": growth_asked,
            "goalReached": goal_reached,
            "strongEvidence": bool(strong),
            "supporting": list(supporting),
            "needsConnection": needs_connection,
            "evidenceCount": evidence_count,
        },
        "pieces": pieces,
        "ownerCount": None if not has_baseline else {"measureId": measure["measureId"], "amount": _count(baseline["high"]), "ref": f"owner:{measure['measureId']}"},
        "observations": [{"ref": f"obs:{i}", **entry} for i, entry in enumerate(seen)],
        "competitors": [{"ref": f"competitor:{i}", **entry} for i, entry in enumerate(rivals)],
        "corrections": corrections,
        "package": package_block,
        "context": bench,
        "refs": refs,
        "thin": evidence_count < int(judgement["thinEvidenceBelow"]),
        "numbers": sorted(numbers),
        "ownerNumbers": sorted(owner_numbers),
        "ownerText": [line for line in owner_text if line],
        "measureWords": measure_words,
        "unitCatalogue": catalogue,
        "domain": pack["domain"],
    }
    packet["evidenceDigest"] = hashlib.sha256(
        json.dumps({key: packet[key] for key in ("goal", "ladder", "pieces", "ownerCount", "observations", "competitors", "corrections", "package", "thin")}, sort_keys=True, default=str).encode()
    ).hexdigest()[:12]
    return packet


def plain_label(value: str) -> str:
    return clean_text(value, 80)


# ---- the rule reasoner: a fit from the ladder and the counted units, with no model and no number ----

def evidence_fit(packet: Mapping[str, Any]) -> str:
    """The goal's fit from the evidence alone (before any package is considered): the further the goal's stage sits above the stage the
    business shows today the lower the word; a goal that asks for growth the rule cannot size never reads above POSSIBLE, and neither does a
    judgement that rests only on what the owner told. Thin evidence is NOT_ENOUGH_TO_SAY."""
    if packet["thin"]:
        return NOT_ENOUGH
    steps = load_ladder()["fitRule"]["fitByStagesAhead"]
    ladder = packet["ladder"]
    fit = steps[min(max(int(ladder["stagesAhead"]), 0), len(steps) - 1)]
    if ladder["growthAsked"] or not ladder["strongEvidence"]:
        fit = fit if fit_rank(fit) <= fit_rank("POSSIBLE") else "POSSIBLE"
    return fit


def rule_fit(packet: Mapping[str, Any]) -> str:
    """The fit the rule reasoner gives: the evidence fit capped by what the counted units of the package allow for the goal's own track."""
    return cap_fit(evidence_fit(packet), packet["package"]["trackLevel"])


def _count_word(quantity: int) -> str:
    return _COUNT_WORDS[quantity] if 0 < quantity < len(_COUNT_WORDS) else "several"


class RuleReasoner:
    """The deterministic reasoner: no model and no number. It compares the goal's stage with the stage the business shows today and the package's
    counted units, in words. It always yields a fit, reasons tied to evidence, a first step and, where it is needed, the one question that
    narrows most. With too little to judge from it says what it can already see, what it needs and asks, and never stops at 'not enough'."""

    def __init__(self, pack: Mapping[str, Any], language: str = "en") -> None:
        self._judgement = pack["goals"]["judgement"]
        self._texts = self._judgement["texts"]
        self._language = language

    def _t(self, key: str, values: Mapping[str, Any] | None = None, maximum: int = 240) -> str:
        return clean_text(fill(text(self._texts[key], self._language, maximum), values or {}), maximum)

    def _word(self, key: str) -> str:
        return text(self._judgement["words"][key], self._language, 40)

    def _units_phrase(self, packet: Mapping[str, Any]) -> str:
        parts = [f"{unit['quantity']} {unit['words'][0] if unit['quantity'] == 1 else unit['words'][1]}" for unit in packet["package"]["units"] if unit["words"]]
        return parts[0] if len(parts) == 1 else (", ".join(parts[:-1]) + " and " + parts[-1] if parts else "")

    def _needed_phrase(self, packet: Mapping[str, Any]) -> str:
        words = self._judgement["unitWords"]
        needed = (packet["package"].get("track") or {}).get("needed", [])
        parts = [f"{_count_word(int(unit['quantity']))} {words[unit['componentId']]['one' if int(unit['quantity']) == 1 else 'many']}" for unit in needed if unit["componentId"] in words]
        return "at least " + (parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]) if parts else ""

    def _stage_label(self, rung: str) -> str:
        return text(next(r for r in load_ladder()["rungs"] if r["rungId"] == rung)["label"], self._language, 60)

    def reason(self, packet: Mapping[str, Any], schema: Mapping[str, Any] | None = None, *, force_thin: bool = False) -> dict[str, Any]:
        thin = bool(packet["thin"]) or force_thin
        ladder, goal, package = packet["ladder"], packet["goal"], packet["package"]
        measure_id = goal["measureId"]
        goal_ref = f"goal:{goal['goalId']}"
        fit = NOT_ENOUGH if thin else rule_fit(packet)
        stage = self._stage_label(ladder["goalStage"])
        measures = {m["measureId"]: m for m in load_goal_words()["measures"]}
        short = text(measures[measure_id]["short"], self._language, 60)
        level = package["trackLevel"]
        track_label = (package.get("track") or {}).get("label") or stage

        ranked: list[tuple[int, dict[str, Any]]] = []

        def add(priority: int, line: str, ref: str) -> None:
            ranked.append((priority, {"text": line, "evidenceRefs": [ref]}))

        add(0, self._t("reason.goal", {"goal": goal["text"], "stage": stage}), goal_ref)
        owner = packet["ownerCount"]
        if owner and not force_thin:
            key = "reason.owner_count_reached" if ladder["goalReached"] else ("reason.owner_count_above" if ladder["growthAsked"] else "reason.owner_count")
            add(2, self._t(key, {"n": owner["amount"], "short": short}), owner["ref"])
        if not force_thin:
            current = ladder["currentStage"]
            support = [piece for piece in packet["pieces"] if piece["pieceId"] in ladder["supporting"]]
            support.sort(key=lambda piece: (piece["state"] not in STRONG, piece["pieceId"]))
            if not thin:
                if current and support:
                    add(1, self._t("reason.stage", {"stage": self._stage_label(current)}), f"piece:{support[0]['pieceId']}")
                elif current and owner:
                    add(1, self._t("reason.stage", {"stage": self._stage_label(current)}), owner["ref"])
                else:
                    other = next((ref for ref in packet["refs"] if not ref.startswith(("goal:", "pkg:", "bench:"))), goal_ref)
                    add(1, self._t("reason.stage_none"), other)
            seen_pieces = support or sorted(packet["pieces"], key=lambda piece: (piece["state"] not in STRONG, piece["pieceId"]))
            for piece in seen_pieces[:2]:
                add(5, self._t(f"reason.piece.{piece['state']}", {"piece": piece["label"]}), f"piece:{piece['pieceId']}")
        if package["known"]:
            units = self._units_phrase(packet)
            level_key = {"ACTING": "reason.package_acting", "WATCHING": "reason.package_watching"}.get(level, "reason.package_off")
            line = self._t(level_key, {"track": track_label})
            add(3, (self._t("reason.package_units", {"units": units}) + " " + line).strip() if units else line, f"pkg:{package['packageCode']}")
        else:
            add(3, self._t("reason.package_unknown"), "pkg:unknown")
        if not force_thin:
            for entry in packet["competitors"][:1]:
                add(5, self._t("reason.competitor", {"name": entry["name"], "what": entry["text"].rstrip(". ")}), entry["ref"])
            for entry in packet["observations"][:1]:
                add(5, self._t("reason.observation", {"what": entry["text"].rstrip(". ")}), entry["ref"])
            for correction in packet["corrections"]:
                add(2, self._t("reason.corrected", {"what": correction["text"].rstrip(". ")}), f"corr:{correction['correctionId']}")
            if not thin:
                for item in packet["context"][:1]:
                    add(4, item["text"], f"bench:{item['itemId']}")
        if thin:
            add(1, self._t("thin.seen"), goal_ref)
        reasons = [reason for _, reason in sorted(ranked, key=lambda pair: pair[0])][:6]

        corrected = {correction["assumptionId"] for correction in packet["corrections"]}
        assumptions: list[dict[str, Any]] = []
        if not thin and ladder["currentStage"] and f"as_{measure_id}_stage"[:32] not in corrected:
            assumptions.append(
                {
                    "id": f"as_{measure_id}_stage"[:32],
                    "text": self._t("assumption.stage", {"stage": self._stage_label(ladder["currentStage"])}),
                    "pieceId": ladder["supporting"][0] if ladder["supporting"] else None,
                }
            )
        if package["known"] and f"as_{measure_id}_package"[:32] not in corrected:
            assumptions.append({"id": f"as_{measure_id}_package"[:32], "text": self._t("assumption.package", {"package": package["name"]}), "pieceId": None})
        if owner and f"as_{measure_id}_count"[:32] not in corrected:
            assumptions.append({"id": f"as_{measure_id}_count"[:32], "text": self._t("assumption.owner_count", {"short": short}), "pieceId": None})

        changes: list[dict[str, str]] = []
        if thin:
            changes.append({"lever": "FACT", "text": self._t("thin.need")})
        if package["known"] and level != "ACTING" and package.get("track"):
            if level == "WATCHING" and self._unavailable(packet):
                changes.append({"lever": "TIME", "text": self._t("change.unavailable", {"track": track_label})})
            elif self._needed_phrase(packet):
                changes.append({"lever": "PACKAGE_UNITS", "text": self._t("change.units", {"units": self._needed_phrase(packet), "track": track_label})})
        if ladder["needsConnection"]:
            changes.append({"lever": "CONNECTION", "text": self._t("change.connection")})
        if not owner and RUNG_IDS.index(ladder["goalStage"]) >= RUNG_IDS.index("ENQUIRIES"):
            changes.append({"lever": "FACT", "text": self._t("change.fact", {"short": short})})
        if int(ladder["stagesAhead"]) >= 1 and not thin:
            changes.append({"lever": "TIME", "text": self._t("change.time", {"stage": stage, "days": goal["horizonDays"]})})
        if not any(piece["stage"] == "FOUND" for piece in packet["pieces"]):
            changes.append({"lever": "FACT", "text": self._t("change.pages")})
        changes = changes[:4]

        step_key = "firstStep.thin" if thin else f"firstStep.{ladder['goalStage']}"
        steps = [
            {
                "text": self._t(
                    step_key,
                    {
                        "day": self._judgement["firstFindingsDay"],
                        "trial": self._judgement["trialDays"],
                        "customer": self._word("customer"),
                    },
                )
            }
        ]
        return {
            "fit": fit,
            "reasons": reasons,
            "assumptions": assumptions[:4],
            "whatWouldChange": changes,
            "firstSteps": steps,
            "question": self._question(packet, thin, measure_id),
        }

    def _unavailable(self, packet: Mapping[str, Any]) -> bool:
        offered = component_availability()
        return any(offered.get(unit["componentId"]) != "AVAILABLE" for unit in (packet["package"].get("track") or {}).get("needed", []))

    def _question(self, packet: Mapping[str, Any], thin: bool, measure_id: str) -> dict[str, Any] | None:
        """The one question that would narrow most: a page to read when none is in place, else the owner's own count for the measure, and when the
        evidence is thin always one. Never a question the packet already answers."""
        has_page = any(piece["stage"] == "FOUND" for piece in packet["pieces"])
        count_keys = {"enquiries": "question.enquiries", "bookings": "question.bookings", "revenue": "question.revenue"}
        candidates: list[tuple[str, str | None]] = []
        if not has_page:
            candidates.append(("question.page", self._judgement.get("questionPieces", {}).get("page")))
        if not packet["ownerCount"] and measure_id in count_keys:
            candidates.append((count_keys[measure_id], None))
        if thin:
            candidates.append(({"traffic": "question.traffic", "reviews": "question.reviews"}.get(measure_id, "question.page"), None))
        if not candidates:
            return None
        key, piece_id = candidates[0]
        return {"pieceId": piece_id, "text": self._t(key), "reasonKey": self._texts[key]["key"], "skippable": True}


# ---- the guarded judgement ----

def _floor(packet: Mapping[str, Any], rule: RuleReasoner) -> dict[str, Any]:
    """The judgement of last resort, built only from the pack's own words and the goal: thin, with the question and the first step."""
    return rule.reason(packet, force_thin=True)


def judge_goal(
    packet: Mapping[str, Any],
    rule: RuleReasoner,
    *,
    reasoner: Reasoner | None = None,
    judge: Any = None,
) -> dict[str, Any]:
    """One goal's judgement. The injected reasoner (the model, under the trial budget) is asked first and its draft must pass every guard and the
    optional second check; any refusal, failure or timeout falls back to the rule judgement, never to silence. The rule judgement passes the same
    guards, and the floor (thin, from the pack's own words) stands behind it."""
    refusals: list[str] = []
    draft: dict[str, Any] | None = None
    source = "RULE"
    if reasoner is not None:
        try:
            guarded = guard_draft(reasoner.reason(packet, JUDGEMENT_SCHEMA), packet, judge=judge)
        except ReasonerUnavailable as error:
            refusals.append(f"REASONER_{error.reason}")
        except TimeoutError:
            refusals.append("REASONER_TIMEOUT")
        except JudgementInvalid:
            refusals.append("SHAPE_INVALID")
        else:
            if guarded["ok"]:
                draft, source = guarded["draft"], "MODEL"
            else:
                refusals += guarded["refusals"]
    if draft is None:
        guarded = guard_draft(rule.reason(packet), packet)
        if guarded["ok"]:
            draft = guarded["draft"]
        else:
            refusals += [f"RULE_{code}" for code in guarded["refusals"]]
            draft, source = guard_draft(_floor(packet, rule), packet)["draft"] or _static_floor(packet, rule), "FLOOR"
    return {**draft, "basis": "JUDGEMENT", "reasonedBy": source, "refusals": list(dict.fromkeys(refusals)), "evidenceDigest": packet["evidenceDigest"]}


def _static_floor(packet: Mapping[str, Any], rule: RuleReasoner) -> dict[str, Any]:
    """Only if the pack's own words fail the guards (a broken pack): a minimal thin judgement that quotes nothing."""
    goal_ref = f"goal:{packet['goal']['goalId']}"
    return {
        "fit": NOT_ENOUGH,
        "reasons": [{"text": rule._t("thin.seen"), "evidenceRefs": [goal_ref]}],
        "assumptions": [],
        "whatWouldChange": [{"lever": "FACT", "text": rule._t("thin.need")}],
        "firstSteps": [{"text": rule._t("firstStep.thin", {"day": rule._judgement["firstFindingsDay"], "trial": rule._judgement["trialDays"], "customer": ""})}],
        "question": {"pieceId": None, "text": rule._t("question.page"), "reasonKey": rule._texts["question.page"]["key"], "skippable": True},
    }


__all__ = [
    "FailedReasoner",
    "JUDGEMENT_SCHEMA",
    "PACKET_SCHEMA",
    "PrecomputedReasoner",
    "Reasoner",
    "ReasonerUnavailable",
    "RuleReasoner",
    "build_packet",
    "build_reasoner_request",
    "clean_competitors",
    "clean_observations",
    "evidence_fit",
    "judge_goal",
    "owner_text_ok",
    "reasoner_from_payload",
    "rule_fit",
]
