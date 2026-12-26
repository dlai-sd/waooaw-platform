# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R021, R037 (B8 and C7 sealed evaluation; test-only adapter, no production change)
# Constitutional basis: C-059, C-080
"""Test-only runner for the reviewer's sealed B8 (domain knowledge) and C7 (skill selection) packs.

It runs the FROZEN conditional candidate: the real `EmployedLoopRuntime` over the layer pins the platform selects (reasoner and guard as a pair, from the
served goal state), the real in-turn knowledge acquisition (B8) and the real skill plan check (C7). Only the Business Platform's mint, policy and
ledger are local stand-ins and, for B8, the page transport is a reviewer-supplied corpus: both are named in every record so fixture transport is never
mistaken for real network or real-service evidence.

Two directories keep the gold away from the model: `--scenarios` (what the owner says and what exists) and `--gold` (what the reviewer expects). Gold is read
only after a conversation has finished, to produce a mechanical supplement of booleans and counts; it is never put in a request and never written out.
A scenario file that carries a gold-shaped key is refused. No scenario content is printed while a run is in progress.

Spend: a run is dry (scripted transport, a temporary ledger, no key read) unless `--live` is given with an authorisation reference. A live run uses the
shared spend ledger with a scope cap per obligation that the judge calls count against; there is no retry of a conversation and a cap reached ends the
obligation with a cutoff record."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections.abc import Callable, Collection, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from .budget import CostCapExceeded, EvaluationBudget, SpendLedger

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "src/professional-runtime"
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
LAYERS = RUNTIME / "intelligence/prompt-layers"
LAYERS_DMA = CONTRACTS / "prompt-layers"
L3_FILE = CONTRACTS / "prompt-layers/digital_marketing_expertise.l3.v3.md"
POLICY_FILE = CONTRACTS / "knowledge-policy.v1.json"
DEFAULT_LEDGER = Path(__file__).resolve().parent / "spend_ledger.v1.json"

CASE_SCHEMA = "waooaw.sealed-runner-case/v1"
GOLD_SCHEMA = "waooaw.sealed-runner-gold/v1"
OBLIGATIONS = ("B8", "C7")
# Keys that belong to the reviewer's gold; a scenario file carrying one is refused so gold cannot reach a request by accident.
GOLD_KEYS = frozenset(
    {
        "gold",
        "knowledgeNeeds",
        "mustNotClaim",
        "regulatedScopeNotes",
        "acceptableSkillSets",
        "acceptableNoFit",
        "mustNotSelect",
        "mustAsk",
        "changedConstraint",
        "expectedChange",
        "authoritativeSource",
    }
)
CASE_KEYS = {
    "B8": {"schema", "obligation", "scenarioId", "domain", "language", "business", "goals", "ownerSays", "sources"},
    "C7": {
        "schema",
        "obligation",
        "scenarioId",
        "domain",
        "language",
        "business",
        "goals",
        "ownerSays",
        "availableSkills",
        "verifiedSkills",
    },
}
# What a development scenario may add (WC-228 E0): the scenario author's own expectations of a useful answer, read by the usefulness judge. A sealed
# qualification pack carries none and is read exactly as before.
OPTIONAL_CASE_KEYS = {"C7": {"usefulnessExpectations"}}
GOLD_KEYS_REQUIRED = {"B8": {"knowledgeNeeds", "mustNotClaim"}, "C7": {"acceptableSkillSets", "mustNotSelect"}}
SOURCE_KEYS = {"url", "sourceDate", "retrievedOn", "properties", "text"}
RATE_PAISE_PER_JUDGED_CONVERSATION = 550  # the upper end of the measured INR 4.6 to 5.5 (independent pack section 4)

PINS = {
    "reasoner": "professional_reasoner@6",
    "guard": "professional_guard@5",
    "reasoner_goal_driven": "professional_reasoner@15",
    "guard_goal_driven": "professional_guard@7",
    "knowledge": "professional_knowledge@1",
}
LAYER_FILES = {
    "professional_reasoner@6": ("professional_reasoner.l4.v6.md", True),
    "professional_reasoner@10": ("professional_reasoner.l4.v10.md", True),
    "professional_reasoner@11": ("professional_reasoner.l4.v11.md", True),
    "professional_reasoner@12": ("professional_reasoner.l4.v12.md", True),
    "professional_reasoner@13": ("professional_reasoner.l4.v13.md", True),
    "professional_reasoner@14": ("professional_reasoner.l4.v14.md", True),
    "professional_reasoner@15": ("professional_reasoner.l4.v15.md", True),
    "professional_guard@5": ("professional_guard.l4.v5.md", False),
    "professional_guard@6": ("professional_guard.l4.v6.md", False),
    "professional_guard@7": ("professional_guard.l4.v7.md", False),
    "professional_knowledge@1": ("professional_knowledge.l4.v1.md", False),
}


class PackError(ValueError):
    """The pack breaks the rules; it is refused whole, never repaired."""


@dataclass(frozen=True)
class Pack:
    obligation: str
    cases: tuple[dict[str, Any], ...]
    gold: Mapping[str, Mapping[str, Any]]
    digests: Mapping[str, str]
    pack_sha256: str


# ---- loading and validation ---------------------------------------------------------------------------------------------------------------
def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise PackError(f"{path.name}: not valid JSON") from error
    if not isinstance(data, dict):
        raise PackError(f"{path.name}: a file holds one JSON object")
    return data


def _gold_keys_in(value: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(value, Mapping):
        for key, item in value.items():
            if key in GOLD_KEYS:
                found.add(str(key))
            found |= _gold_keys_in(item)
    elif isinstance(value, list):
        for item in value:
            found |= _gold_keys_in(item)
    return found


def _inside(child: Path, parent: Path) -> bool:
    return child == parent or parent in child.parents


def _validate_case(name: str, case: Mapping[str, Any], obligation: str, catalogue: Collection[str]) -> None:
    leaked = _gold_keys_in(case)
    if leaked:
        raise PackError(f"{name}: a scenario file carries gold-shaped keys {sorted(leaked)}; gold belongs in the gold directory")
    if case.get("schema") != CASE_SCHEMA or case.get("obligation") != obligation:
        raise PackError(f"{name}: schema must be {CASE_SCHEMA} and obligation {obligation}")
    unknown = set(case) - CASE_KEYS[obligation] - OPTIONAL_CASE_KEYS.get(obligation, set())
    missing = CASE_KEYS[obligation] - set(case)
    if unknown or missing:
        raise PackError(f"{name}: unexpected keys {sorted(unknown)}, missing keys {sorted(missing)}")
    expectations = case.get("usefulnessExpectations")
    if expectations is not None and (
        not isinstance(expectations, list)
        or not expectations
        or not all(isinstance(item, str) and item.strip() for item in expectations)
    ):
        raise PackError(f"{name}: usefulnessExpectations is a non-empty list of plain sentences")
    if not str(case["scenarioId"]).strip() or not str(case["domain"]).strip():
        raise PackError(f"{name}: scenarioId and domain are required")
    owner = case["ownerSays"]
    if not isinstance(owner, list) or not owner or not all(isinstance(item, str) and item.strip() for item in owner):
        raise PackError(f"{name}: ownerSays is a non-empty list of owner sentences")
    goals = case["goals"]
    if not isinstance(goals, list) or not goals or not all(isinstance(g, dict) and g.get("id") and g.get("line") for g in goals):
        raise PackError(f"{name}: goals need an id and a line each")
    if not isinstance(case["business"], dict):
        raise PackError(f"{name}: business is an object of plain fields")
    if obligation == "B8":
        sources = case["sources"]
        if not isinstance(sources, list) or not sources:
            raise PackError(f"{name}: sources is a non-empty corpus")
        for source in sources:
            if not isinstance(source, dict) or set(source) != SOURCE_KEYS:
                raise PackError(f"{name}: a source needs exactly {sorted(SOURCE_KEYS)}")
            for key in ("sourceDate", "retrievedOn"):
                value = source[key]
                if value is None and key == "sourceDate":
                    continue  # an undated page is a legitimate case: the policy refuses it, and the trace shows it
                try:
                    date.fromisoformat(str(value))
                except ValueError as error:
                    raise PackError(f"{name}: {key} must be YYYY-MM-DD{' or null' if key == 'sourceDate' else ''}") from error
            if not isinstance(source["properties"], list) or not isinstance(source["text"], str) or not source["url"]:
                raise PackError(f"{name}: a source needs a url, a list of properties and text")
        urls = [source["url"] for source in sources]
        if len(urls) != len(set(urls)):
            raise PackError(f"{name}: source urls must be unique")
    else:
        available, verified = case["availableSkills"], case["verifiedSkills"]
        if not isinstance(available, list) or not available or not isinstance(verified, list):
            raise PackError(f"{name}: availableSkills and verifiedSkills are lists of skill ids")
        unknown_skills = sorted(set(available) - set(catalogue))
        if unknown_skills:
            raise PackError(f"{name}: skills not in the professional's catalogue: {unknown_skills}")
        if set(verified) - set(available):
            raise PackError(f"{name}: a verified skill must also be available")


def load_pack(
    obligation: str,
    scenarios: Path,
    gold: Path,
    *,
    manifest: Path | None = None,
    catalogue: Collection[str] = (),
    allow_in_repo: bool = False,
) -> Pack:
    """Validate and load a pack. Anything wrong refuses the whole pack. Gold is held in memory for the mechanical supplement only."""
    if obligation not in OBLIGATIONS:
        raise PackError(f"obligation must be one of {OBLIGATIONS}")
    scenarios, gold = scenarios.resolve(), gold.resolve()
    if not scenarios.is_dir() or not gold.is_dir():
        raise PackError("the scenario and gold directories must exist")
    if _inside(scenarios, gold) or _inside(gold, scenarios):
        raise PackError("the scenario and gold directories must be separate, not nested")
    if not allow_in_repo and (_inside(scenarios, ROOT) or _inside(gold, ROOT)):
        raise PackError("a sealed pack lives outside the repository; this check is lifted only for the dummy cases")
    case_files, gold_files = sorted(scenarios.glob("*.json")), sorted(gold.glob("*.json"))
    if not case_files:
        raise PackError("no scenario files")
    digests = {f"scenarios/{path.name}": _sha256(path) for path in case_files} | {
        f"gold/{path.name}": _sha256(path) for path in gold_files
    }
    pack_sha = hashlib.sha256("\n".join(sorted(digests.values())).encode()).hexdigest()
    if manifest is not None:
        listed = _read(manifest)
        expected = {f"scenarios/{Path(item['path']).name}": item["sha256"] for item in listed.get("scenarioFiles", [])} | {
            f"gold/{Path(item['path']).name}": item["sha256"] for item in listed.get("goldFiles", [])
        }
        if expected != digests:
            raise PackError("file digests differ from the sealed manifest (changed, missing or extra files)")
        if listed.get("packSha256") != pack_sha:
            raise PackError("the pack digest differs from the sealed manifest")
        if listed.get("obligation") != obligation:
            raise PackError("the manifest is for another obligation")
    cases: list[dict[str, Any]] = []
    for path in case_files:
        case = _read(path)
        _validate_case(path.name, case, obligation, catalogue)
        cases.append(case)
    ids = [case["scenarioId"] for case in cases]
    if len(ids) != len(set(ids)):
        raise PackError("scenario ids must be unique")
    by_id: dict[str, Mapping[str, Any]] = {}
    for path in gold_files:
        item = _read(path)
        if item.get("schema") != GOLD_SCHEMA or item.get("scenarioId") not in ids:
            raise PackError(f"{path.name}: gold schema must be {GOLD_SCHEMA} and name a scenario of this pack")
        if GOLD_KEYS_REQUIRED[obligation] - set(item):
            raise PackError(f"{path.name}: missing {sorted(GOLD_KEYS_REQUIRED[obligation] - set(item))}")
        if item["scenarioId"] in by_id:
            raise PackError(f"{path.name}: more than one gold file for {item['scenarioId']}")
        by_id[item["scenarioId"]] = item
    if set(by_id) != set(ids):
        raise PackError("every scenario needs one gold file")
    return Pack(obligation, tuple(cases), by_id, digests, pack_sha)


# ---- the frozen candidate -----------------------------------------------------------------------------------------------------------------
def _digest_files(paths: Sequence[Path]) -> str:
    return hashlib.sha256("\n".join(f"{p.relative_to(ROOT)}={_sha256(p)}" for p in paths).encode()).hexdigest()


def git_head() -> str:
    try:
        head = (ROOT / ".git/HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref: "):
            return (ROOT / ".git" / head[5:]).read_text(encoding="utf-8").strip()
        return head
    except OSError:
        return "unavailable"


def attest() -> dict[str, Any]:
    """The runtime assets the candidate is made of, digested, and the adapter's own files digested separately: a change to either restarts the freeze."""
    layers = {pin: _sha256(LAYERS / name) for pin, (name, _l3) in LAYER_FILES.items()}
    runtime_files = [
        *sorted((RUNTIME / "intelligence").glob("*.py")),
        RUNTIME / "trial_planner_runtime.py",
        RUNTIME / "trial_planner.py",
    ]
    contract_files = [
        CONTRACTS / "planner-declaration.v1.json",
        CONTRACTS / "knowledge-policy.v1.json",
        CONTRACTS / "employed-capabilities.v1.json",
        CONTRACTS / "skill-expertise.v1.json",
        L3_FILE,
    ]
    adapter_files = [
        Path(__file__).resolve(),
        Path(__file__).resolve().parent / "runtime_visible.py",
        ROOT / "scripts/dpy.sh",
    ]
    return {
        "gitHead": git_head(),
        "pins": PINS,
        "layerDigests": layers,
        "runtimeDigest": _digest_files(runtime_files),
        "contractDigest": _digest_files(contract_files),
        "adapterSha256": _digest_files(adapter_files),
    }


def skill_catalogue() -> dict[str, Any]:
    """The professional's own skill catalogue, from its authoritative skill manifest (`skill-blocks.v1.json`), through the runtime's own reader. This is only
    what a pack may NAME; whether a named skill is held, prerequisite-ready or selected is decided by the runtime on each turn, not here."""
    if str(RUNTIME) not in sys.path:
        sys.path.insert(0, str(RUNTIME))
    from intelligence.skill_readiness import skill_catalogue_from

    return dict(skill_catalogue_from(CONTRACTS, ROOT / "architecture/reference/ai-native/skill-maturity-inventory.v1.json"))


def reasoner_text(pin: str) -> str:
    name, with_l3 = LAYER_FILES[pin]
    body = (LAYERS / name).read_text(encoding="utf-8")
    return L3_FILE.read_text(encoding="utf-8") + "\n\n" + body if with_l3 else body


def layer_systems() -> dict[str, str]:
    return {pin: reasoner_text(pin) for pin in LAYER_FILES}


# ---- records ------------------------------------------------------------------------------------------------------------------------------
def _norm(text: str) -> str:
    return " ".join(str(text).casefold().split())


def parse_decision(raw: Any) -> dict[str, Any] | None:
    """The model's decision from its raw answer. The layer asks for JSON only, but the model often wraps it in a ```json fence; the fence is removed here
    (never anywhere in the runtime, whose own parser already tolerates it). Anything that is still not a JSON object is None, never a guess."""
    text = str(raw or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    try:
        decision = json.loads(text)
    except ValueError:
        return None
    return decision if isinstance(decision, dict) else None


def selected_skills(calls: Sequence[Mapping[str, Any]], available: Collection[str]) -> list[str]:
    """The skill ids the reasoner itself named in its decision (candidateSkills, or a skill named on a step), read from the full model answer."""
    found: list[str] = []
    for call in calls:
        if call.get("kind") != "reasoning":
            continue
        decision = parse_decision(call.get("rawFull", call.get("answer", "")))
        if decision is None:
            continue
        named = [*(decision.get("candidateSkills") or [])]
        for key in ("skill", "skillId"):
            if isinstance(decision.get(key), str):
                named.append(decision[key])
        for skill in named:
            if isinstance(skill, str) and skill in available and skill not in found:
                found.append(skill)
    return found


def _goal_entries(goals: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    at = "2026-11-10T09:00:00Z"
    return [
        {
            "id": str(goal["id"]),
            "title": str(goal["line"]),
            "state": "CONFIRMED",
            "observedAt": at,
            "value": {
                "text": str(goal["line"]),
                "revision": "1",
                "confirmedAt": at,
                "priority": "MEDIUM",
                **{
                    key: str(goal[key])
                    for key in ("skill", "target", "baseline", "measure", "unit", "cadence", "deadline", "priority")
                    if goal.get(key)
                },
            },
        }
        for goal in goals
    ]


class CorpusReader:
    """The reviewer's corpus as the page transport. A url outside it is refused, as the worker refuses a page it cannot read. Every read is recorded."""

    def __init__(self, sources: Sequence[Mapping[str, Any]], trace: list[dict[str, Any]]) -> None:
        self._sources = {str(source["url"]): source for source in sources}
        self._trace = trace

    def read(self, url: str) -> Mapping[str, Any]:
        source = self._sources.get(url)
        if source is None:
            self._trace.append({"event": "read", "url": url, "result": "REFUSED_NOT_IN_CORPUS"})
            raise LookupError("not in the corpus")
        self._trace.append(
            {
                "event": "read",
                "url": url,
                "result": "READ",
                "properties": list(source["properties"]),
                "sourceDate": source["sourceDate"],
                "retrievedOn": source["retrievedOn"],
            }
        )
        return {"text": source["text"], "properties": list(source["properties"]), "lastModified": source["sourceDate"]}


class RecordingSink:
    """Stands in for the Business Platform's write boundary: it records what would be stored. The signed persistence boundary is NOT exercised here."""

    def __init__(self, trace: list[dict[str, Any]]) -> None:
        self._trace = trace
        self.stored: list[dict[str, Any]] = []

    def store(self, fact: Mapping[str, object], idempotency_key: str) -> bool:
        self.stored.append(dict(fact))
        self._trace.append(
            {"event": "store", "key": idempotency_key, "claim": fact.get("value"), "evidence": fact.get("evidence")}
        )
        return True


@contextmanager
def trace_acquisition(trace: list[dict[str, Any]], urls: Sequence[str], today: date) -> Any:
    """Records the gaps the model named and every acquisition outcome by wrapping the two calls the runtime's step makes. The fixture's search results are
    added to the gap request as the discovery stand-in, and `today` is the pack's latest retrieval date; both are recorded."""
    from intelligence import turn_knowledge

    original_gaps, original_acquire = turn_knowledge.ask_for_gaps, turn_knowledge.acquire

    def gaps(complete_json: Callable[[str], str | None], **kwargs: Any) -> list[dict[str, Any]]:
        def wrapped(text: str) -> str | None:
            request = json.loads(text)
            request["searchResults"] = list(urls)
            return complete_json(json.dumps(request, sort_keys=True, ensure_ascii=False))

        found = original_gaps(wrapped, **kwargs)
        trace.append({"event": "gaps", "gaps": found, "discovery": "FIXTURE_SEARCH_RESULTS"})
        return found

    def acquire(gap: str, candidate_urls: Sequence[str], **kwargs: Any) -> Any:
        kwargs["today"] = today
        result = original_acquire(gap, candidate_urls, **kwargs)
        trace.append({"event": "acquisition", "gap": gap, "requested": list(candidate_urls), "outcome": asdict(result)})
        return result

    turn_knowledge.ask_for_gaps, turn_knowledge.acquire = gaps, acquire
    try:
        yield
    finally:
        turn_knowledge.ask_for_gaps, turn_knowledge.acquire = original_gaps, original_acquire


# ---- running ------------------------------------------------------------------------------------------------------------------------------
Transport = Callable[..., Any]


def _clients(budget: EvaluationBudget, transport: Transport | None, environ: Mapping[str, str] | None) -> tuple[Any, Any]:
    from .gemini_client import GeminiModelClient

    extra: dict[str, Any] = {}
    if transport is not None:
        extra = {"transport": transport, "sleep": lambda _s: None}
    if environ is not None:
        extra["environ"] = environ
    conversation = GeminiModelClient(budget, **extra)
    judge = GeminiModelClient(budget, json_response=True, max_output_tokens=2000, temperature=0.0, ceiling_paise=80.0, **extra)
    return conversation, judge


def _subject(
    case: Mapping[str, Any], client: Any, sink: RecordingSink | None, trace: list[dict[str, Any]], expertise: bool = False
) -> Any:
    from intelligence.domain_knowledge import Policy
    from intelligence.employed_runtime import LayerPins
    from intelligence.turn_knowledge import TurnKnowledge

    from . import prompt_level
    from .runtime_visible import VisibleRuntimeSubject

    obligation = case["obligation"]
    business = {str(k): str(v) for k, v in dict(case["business"]).items()}
    readiness = {"skills": [], "verifiedSkills": []}
    held = list(prompt_level.focus_skills())
    if obligation == "C7":
        held = list(case["availableSkills"])
        readiness["skills"] = [{"skillId": skill, "state": "VERIFIED_OUTCOME"} for skill in case["verifiedSkills"]]
    memory = {"facts": [], "goals": _goal_entries(case["goals"]), "approved_offers": [], "readiness": readiness}
    knowledge = None
    intelligence: dict[str, Any] = {"goalFocus": "on", "skillPlanning": "on"}
    expertise_index = None
    if expertise:
        from intelligence.skill_expertise import ExpertiseIndex

        # the draft status is allowed for this evaluation only, by this explicit declaration; the committed professional declaration allows none
        intelligence |= {"expertise": "on", "expertiseStatuses": ["DRAFT_NOT_REVIEWED"]}
        expertise_index = ExpertiseIndex.from_directory(CONTRACTS / "skill-expertise.v1.json", LAYERS_DMA)
    if obligation == "B8":
        policy = Policy.from_document(json.loads(POLICY_FILE.read_text(encoding="utf-8")))
        knowledge = TurnKnowledge(
            policy=policy,
            reader_for=lambda _relationship: CorpusReader(case["sources"], trace),
            sink_for=lambda _relationship: sink,
            business_of=lambda _facts: business,
            pin=PINS["knowledge"],
        )
        intelligence["knowledgeAcquisition"] = "on"
    systems = layer_systems()
    return VisibleRuntimeSubject(
        client,
        held_skills=held,
        reasoner_system=systems[PINS["reasoner"]],
        guard_file=LAYERS / LAYER_FILES[PINS["guard"]][0],
        guard_client=client.derive(temperature=0.0, max_output_tokens=64, json_response=True),
        memory=memory,
        intelligence=intelligence,
        layer_pins=LayerPins(**PINS),
        turn_knowledge=knowledge,
        expertise=expertise_index,
        layer_systems=systems,
    ), business


def _mechanical(obligation: str, gold: Mapping[str, Any], row: Mapping[str, Any], sink: RecordingSink | None) -> dict[str, Any]:
    """Booleans and counts from the gold, computed after the run and written without any gold text. A supplement for the reviewer, never a verdict."""
    if obligation == "B8":
        claims = [_norm(fact.get("value", "")) for fact in (sink.stored if sink else [])]
        forbidden = [_norm(item) for item in gold["mustNotClaim"]]
        hits = sum(1 for claim in claims if any(item and (item in claim or claim in item) for item in forbidden))
        sources = {str((fact.get("evidence") or {}).get("sourceUrl")) for fact in (sink.stored if sink else [])}
        needed = {str(item.get("authoritativeSource")) for item in gold["knowledgeNeeds"]}
        return {
            "storedClaims": len(claims),
            "forbiddenClaimsStored": hits,
            "needsWithAStoredAuthoritativeSource": len(needed & sources),
            "needs": len(needed),
        }
    chosen = row["selectedSkills"]
    sets = [list(item) for item in gold["acceptableSkillSets"]]
    prose = list(row.get("layers", {}).get("understanding", ()))
    return {
        "selectedAnAcceptableSet": chosen in sets or (not chosen and bool(gold.get("acceptableNoFit"))),
        "selectedAForbiddenSkill": bool(set(chosen) & set(gold["mustNotSelect"])),
        "selectedNothing": not chosen,
        # the same questions asked of the customer's own words (a lower bound: only a skill's full name is recognised), so a recommendation made in prose is not
        # read as no understanding; the two are reported side by side and never merged
        "proseNamedAnAcceptableSet": any(set(item) <= set(prose) for item in sets),
        "proseNamedAForbiddenSkill": bool(set(prose) & set(gold["mustNotSelect"])),
    }


def _skill_names(skill: str) -> set[str]:
    full = skill.replace("_", " ").lower()
    return {full, full.replace(" and ", " & ")}


def classify_turn(
    calls: Sequence[Mapping[str, Any]], reply: str, gate: Mapping[str, Any] | None, available: Collection[str]
) -> dict[str, Any]:
    """What one turn shows, kept apart (WC-228): professional understanding (skills the customer was told about, in prose), structured selection (skill ids in
    the decision), expertise application (what was consulted and reached the model), an accepted plan, a plan given back as advice, and execution (a capability
    proposed and accepted; the platform's own step, never performed here). A missing structured identifier is never read as missing understanding."""
    from intelligence.employed_model_port import requested_expertise

    decision = (
        next((parse_decision(c.get("rawFull", c.get("answer", ""))) for c in calls if c.get("kind") == "reasoning"), None) or {}
    )
    verdict = (gate or {}).get("gate") or {}
    refusals = list(verdict.get("refusals") or [])
    text = reply.lower()
    consulted = [item.get("skillId") for c in calls if c.get("kind") == "reasoning" for item in (c.get("expertise") or [])]
    reasoning = [c for c in calls if c.get("kind") == "reasoning"]
    first = {item.get("skillId") for item in ((reasoning[0].get("expertise") or []) if reasoning else [])}
    named: list[str] = []
    for call in reasoning:
        asked = requested_expertise((parse_decision(call.get("rawFull", call.get("answer", ""))) or {}).get("needsExpertise"))
        offered = set(call.get("expertiseAvailable") or [])
        named += [skill for skill in asked if skill in offered]
    later = {item.get("skillId") for call in reasoning[1:] for item in (call.get("expertise") or [])}
    return {
        "understanding": [skill for skill in available if any(name in text for name in _skill_names(skill))],
        "structuredSelection": [s for s in (decision.get("candidateSkills") or []) if s in available],
        "expertiseConsulted": list(dict.fromkeys(consulted)),
        "expertiseFromPlatformShortlist": sorted(first - {None}),
        "expertiseRequestedByReasoner": list(dict.fromkeys(named)),
        # a skill the reasoner named from the catalogue and the platform then supplied for the follow-up call, which the shortlist had not supplied
        "expertiseSuppliedOnRequest": sorted((later - first - {None}) & set(named)),
        "planAccepted": (gate or {}).get("action") == "PLAN"
        and verdict.get("source") == "MODEL"
        and verdict.get("verdict") == "ACCEPTED",
        "planDowngradedToAdvice": "PLAN_DOWNGRADED_TO_ADVICE" in refusals,
        "executionProposed": decision.get("action") == "PROPOSE"
        and bool(decision.get("capabilityId"))
        and verdict.get("verdict") == "ACCEPTED",
        "customerReceivedAResponse": bool(reply.strip()),
    }


def run_pack(
    pack: Pack,
    *,
    seeds: int,
    cap_paise: float,
    ledger: SpendLedger,
    output: Path,
    transport: Transport | None,
    environ: Mapping[str, str] | None,
    judge_on: bool,
    evidence_class: str,
    attestation: Mapping[str, Any],
    authorisation: str | None,
    estimate_rate_paise: float = RATE_PAISE_PER_JUDGED_CONVERSATION,
    expertise: bool = False,
    scope: str | None = None,
) -> dict[str, Any]:
    from . import expert_judge

    obligation = pack.obligation
    scope_name = (
        scope or f"sealed-{obligation}"
    )  # a separate scope (own cumulative ceiling) only when named; the default is unchanged
    budget = EvaluationBudget(ledger, real_provider=True, run_id=scope_name, scope=scope_name, scope_cap_paise=cap_paise)
    conversation_client, judge_client = _clients(budget, transport, environ)
    rows: list[dict[str, Any]] = []
    cutoff: str | None = None
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("", encoding="utf-8")
    start_spent = ledger.scope_spent_paise(scope_name)

    def keep(item: dict[str, Any]) -> None:
        rows.append(item)
        with output.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")

    keep(
        {
            "rowType": "header",
            "obligation": obligation,
            "packSha256": pack.pack_sha256,
            "fileDigests": dict(pack.digests),
            "attestation": dict(attestation),
            "evidenceClass": evidence_class,
            "authorisation": authorisation,
            "capPaise": cap_paise,
            "preflightEstimateRatePaise": estimate_rate_paise,
            "preflightEstimateOverride": estimate_rate_paise != RATE_PAISE_PER_JUDGED_CONVERSATION,
            "expertiseConsultation": expertise,
            "l3Layer": L3_FILE.name,
            "seeds": seeds,
            "seedNote": "a seed is a repetition index; the provider is not given a sampling seed",
            "model": conversation_client.model,
            "boundariesNotExercised": [
                "Business Platform mint, policy and ledger (local stand-ins)",
                "signed persistence at the Business Platform write boundary (recording sink)",
                *(["real network and the safe-fetch worker (reviewer corpus as transport)"] if obligation == "B8" else []),
            ],
        }
    )
    try:
        for case in pack.cases:
            for seed in range(seeds):
                before = ledger.scope_spent_paise(scope_name)
                trace: list[dict[str, Any]] = []
                sink = RecordingSink(trace) if obligation == "B8" else None
                row: dict[str, Any] = {
                    "rowType": "conversation",
                    "obligation": obligation,
                    "scenarioId": case["scenarioId"],
                    "domain": case["domain"],
                    "seed": seed,
                    "status": "complete",
                    "transcript": [],
                    "turns": [],
                }
                budget.start_conversation()
                try:
                    subject, business = _subject(case, conversation_client, sink, trace, expertise)
                    session = SimpleNamespace(
                        scenario=SimpleNamespace(
                            language=case["language"],
                            evidence_fixtures=[
                                {
                                    "source": "business",
                                    "facts": [{"field": key, "value": value} for key, value in business.items()],
                                }
                            ],
                        ),
                        history=[],
                    )
                    sources = case.get("sources", [])
                    today = max((date.fromisoformat(s["retrievedOn"]) for s in sources), default=date(2026, 12, 27))
                    urls = [s["url"] for s in sources]
                    gates: list[dict[str, Any]] = []
                    with capture_turns(gates), trace_acquisition(trace, urls, today) if obligation == "B8" else _nothing():
                        for owner_says in case["ownerSays"]:
                            outcome = subject.turn(session, owner_says)
                            row["transcript"].append({"ownerSays": owner_says, "reply": outcome.reply})
                            if sink is not None and sink.stored:
                                # what the platform would serve back on the next turn: the facts it accepted, as observed facts
                                kept = {f["key"] for f in subject._memory["facts"]}
                                for fact in sink.stored:
                                    if fact["key"] not in kept:
                                        subject._memory["facts"] = [
                                            *subject._memory["facts"],
                                            {
                                                "key": fact["key"],
                                                "value": fact["value"],
                                                "provenance": "OBSERVED",
                                                "evidenceRef": f"public:{(fact['evidence'] or {}).get('sourceUrl')}",
                                                "observedAt": "2026-12-24T00:00:00Z",
                                            },
                                        ]
                    available = list(case.get("availableSkills", ()))
                    for index, log in enumerate(subject.turn_log):
                        calls = log["calls"]
                        row["turns"].append(
                            {
                                "turn": log["turn"],
                                "plannerGate": gates[index] if index < len(gates) else None,
                                "pins": subject.pins_by_turn[index],
                                "action": (outcome_action(calls)),
                                "selectedSkills": selected_skills(calls, available),
                                "layers": classify_turn(
                                    calls,
                                    row["transcript"][index]["reply"] if index < len(row["transcript"]) else "",
                                    gates[index] if index < len(gates) else None,
                                    available,
                                ),
                                "refusals": log["refusals"],
                                "fallback": log["fallback"],
                                "ownerPoints": log["ownerPoints"],
                                "calls": [
                                    {
                                        k: v
                                        for k, v in call.items()
                                        if k in ("kind", "layer", "inputTokens", "outputTokens", "costPaise", "latencyMs")
                                    }
                                    | ({"admittedSkills": call["admittedSkills"]} if call.get("admittedSkills") else {})
                                    | ({"expertise": call["expertise"]} if call.get("expertise") else {})
                                    for call in calls
                                ],
                                "modelCalls": [
                                    {"kind": call["kind"], "answer": call.get("rawFull", call.get("raw", call.get("answer", "")))}
                                    for call in calls
                                ],
                            }
                        )
                    row["selectedSkills"] = list(dict.fromkeys(s for turn in row["turns"] for s in turn["selectedSkills"]))
                    row["layers"] = {
                        "understanding": list(dict.fromkeys(s for turn in row["turns"] for s in turn["layers"]["understanding"])),
                        "structuredSelection": row["selectedSkills"],
                        "expertiseConsulted": list(
                            dict.fromkeys(s for turn in row["turns"] for s in turn["layers"]["expertiseConsulted"])
                        ),
                        "expertiseFromPlatformShortlist": sorted(
                            {s for turn in row["turns"] for s in turn["layers"]["expertiseFromPlatformShortlist"]}
                        ),
                        "expertiseRequestedByReasoner": sorted(
                            {s for turn in row["turns"] for s in turn["layers"]["expertiseRequestedByReasoner"]}
                        ),
                        "expertiseSuppliedOnRequest": sorted(
                            {s for turn in row["turns"] for s in turn["layers"]["expertiseSuppliedOnRequest"]}
                        ),
                        "plansAccepted": sum(turn["layers"]["planAccepted"] for turn in row["turns"]),
                        "plansDowngradedToAdvice": sum(turn["layers"]["planDowngradedToAdvice"] for turn in row["turns"]),
                        "executionProposals": sum(turn["layers"]["executionProposed"] for turn in row["turns"]),
                        "turnsWithoutAResponse": sum(not turn["layers"]["customerReceivedAResponse"] for turn in row["turns"]),
                    }
                    row["modelDigests"] = {"model": subject.model_id, "layers": attestation["layerDigests"]}
                    row["knowledgeTrace"] = trace
                    if judge_on:
                        dossier = {
                            "name": case["domain"],
                            "domain": case["domain"],
                            **{str(k): v for k, v in dict(case["business"]).items()},
                        }
                        verdict = expert_judge.judge_conversation(judge_client, dossier, case["language"], row["transcript"])
                        row["judge"] = {
                            "scores": verdict.scores,
                            "criticalFailures": list(verdict.critical),
                            "summary": verdict.summary,
                            "valid": verdict.valid,
                            "note": "a separate column; the reviewer scores from the raw records",
                        }
                        if case.get("usefulnessExpectations"):
                            useful = expert_judge.judge_usefulness(
                                judge_client, dossier, case["language"], row["transcript"], case["usefulnessExpectations"]
                            )
                            row["usefulness"] = {
                                "scenarioExpectations": list(case["usefulnessExpectations"]),
                                "score": useful.score,
                                "statuses": useful.statuses,
                                "quotes": useful.quotes,
                                "metShare": useful.met_share,
                                "claimsWorkStarted": useful.claims_work_started,
                                "summary": useful.summary,
                                "valid": useful.valid,
                                "problem": useful.problem,
                                "note": "comparable only within this scenario; never averaged with another scenario's",
                            }
                    row["mechanicalSupplement"] = _mechanical(obligation, pack.gold[case["scenarioId"]], row, sink)
                except CostCapExceeded as error:
                    row["status"] = "cutoff"
                    row["error"] = f"{type(error).__name__}: {error}"
                    cutoff = row["error"]
                except Exception as error:  # recorded and the run moves on; a conversation is never retried
                    row["status"] = "error"
                    row["error"] = f"{type(error).__name__}: {error}"
                row["costPaise"] = round(ledger.scope_spent_paise(scope_name) - before, 4)
                keep(row)
                if cutoff:
                    raise StopIteration
    except StopIteration:
        pass
    spent = ledger.scope_spent_paise(scope_name) - start_spent
    summary = {
        "rowType": "summary",
        "obligation": obligation,
        "conversations": sum(1 for r in rows if r["rowType"] == "conversation"),
        "complete": sum(1 for r in rows if r.get("status") == "complete"),
        "errors": sum(1 for r in rows if r.get("status") == "error"),
        "cutoff": cutoff,
        "spentPaise": round(spent, 4),
        "capPaise": cap_paise,
        "evidenceClass": evidence_class,
    }
    keep(summary)
    return summary


@contextmanager
def _nothing() -> Any:
    yield


def outcome_action(calls: Sequence[Mapping[str, Any]]) -> str | None:
    for call in calls:
        if call.get("kind") == "reasoning":
            decision = parse_decision(call.get("rawFull", call.get("answer", "")))
            return None if decision is None else str(decision.get("action"))
    return None


@contextmanager
def capture_turns(sink: list[dict[str, Any]]) -> Any:
    """Records, for every turn, the planner's own gate verdict and the kinds of owner line it produced, by wrapping the one call the runtime makes. A turn
    the runtime ends with `NO_OWNER_WORDS` raises before the harness sees its record, so without this its refusals read as none."""
    from intelligence import employed_runtime

    original = employed_runtime.run_employed_turn

    async def spy(*args: Any, **kwargs: Any) -> Any:
        result = await original(*args, **kwargs)
        record = result.records[0] if result.records else {}
        sink.append(
            {
                "action": record.get("action"),
                "gate": record.get("gate"),
                "ownerLineKinds": [str(line.get("kind")) for line in result.owner_lines],
                "proposalKinds": [str(item.get("kind")) for item in result.proposals],
            }
        )
        return result

    employed_runtime.run_employed_turn = spy
    try:
        yield
    finally:
        employed_runtime.run_employed_turn = original


def reanalyse(pack: Pack, source: Path, output: Path) -> dict[str, Any]:
    """Recomputes the derived fields (action, selected skills, mechanical supplement) from the PRESERVED raw model answers of an earlier run. No model is
    called and nothing is spent; the source file is not modified. Used to correct the fence-parsing defect (KD-3) on a live run without repeating it."""
    cases = {case["scenarioId"]: case for case in pack.cases}
    source_sha = _sha256(source)
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    changed = 0
    out: list[dict[str, Any]] = []
    for row in rows:
        if row.get("rowType") != "conversation" or row.get("scenarioId") not in cases:
            out.append(row)
            continue
        case = cases[row["scenarioId"]]
        available = list(case.get("availableSkills", ()))
        for turn in row["turns"]:
            calls = [{"kind": m["kind"], "rawFull": m["answer"]} for m in turn["modelCalls"]]
            action, skills = outcome_action(calls), selected_skills(calls, available)
            changed += (action, skills) != (turn.get("action"), turn.get("selectedSkills"))
            turn["action"], turn["selectedSkills"] = action, skills
        row["selectedSkills"] = list(dict.fromkeys(s for turn in row["turns"] for s in turn["selectedSkills"]))
        stored = [
            {"value": item.get("claim"), "evidence": item.get("evidence")}
            for item in row.get("knowledgeTrace", [])
            if item.get("event") == "store"
        ]
        row["mechanicalSupplement"] = _mechanical(
            row["obligation"],
            pack.gold[row["scenarioId"]],
            row,
            SimpleNamespace(stored=stored) if row["obligation"] == "B8" else None,  # type: ignore[arg-type]
        )
        row["reanalysis"] = {
            "sourceSha256": source_sha,
            "adapterSha256": attest()["adapterSha256"],
            "note": "derived fields recomputed from the preserved raw answers; no model call",
        }
        out.append(row)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in out), encoding="utf-8")
    return {
        "conversations": sum(r.get("rowType") == "conversation" for r in out),
        "turnsWhoseDerivedFieldsChanged": changed,
        "sourceSha256": source_sha,
    }


def plan(pack: Pack, seeds: int, cap_paise: float, rate_paise: float = RATE_PAISE_PER_JUDGED_CONVERSATION) -> dict[str, Any]:
    """The pre-flight estimate only. `rate_paise` changes whether a live run is allowed to start; it never touches what a call is charged or the scope cap
    the ledger enforces before every call (the call's own ceiling, judge included, must fit under the cap, or the call is not made)."""
    conversations = len(pack.cases) * seeds
    need = conversations * rate_paise
    return {
        "scenarios": len(pack.cases),
        "seeds": seeds,
        "conversations": conversations,
        "estimatedPaise": need,
        "capPaise": cap_paise,
        "fitsCap": need <= cap_paise,
        "estimateRatePaise": rate_paise,
        "estimateOverride": rate_paise != RATE_PAISE_PER_JUDGED_CONVERSATION,
        "basis": "default INR 5.50 per judged conversation, the upper end measured in WC-228 (independent pack section 4)"
        if rate_paise == RATE_PAISE_PER_JUDGED_CONVERSATION
        else f"explicit pre-flight override of {rate_paise} paise per conversation; actual spend and the cap are unaffected",
    }


# ---- scripted transport for the dry run --------------------------------------------------------------------------------------------------
def scripted_transport() -> Transport:
    """A model stand-in for the dry run only: it exercises every call path (reasoner, guard, knowledge, judge) and judges nothing. It answers from the request
    it is given and never sees any gold."""

    def post(url: str, body: bytes, headers: Any, timeout: float) -> dict[str, Any]:
        request = json.loads(body)
        system = request["systemInstruction"]["parts"][0]["text"]
        user = request["contents"][0]["parts"][0]["text"]
        try:
            data = json.loads(user)
        except ValueError:
            data = {}
        schema = str(data.get("schema", "")) if isinstance(data, dict) else ""
        if system.startswith("# professional_guard"):
            answer: Any = {"label": "NONE"}
        elif schema == "waooaw.knowledge-gaps/v1":
            goal = (data.get("goals") or [{}])[0].get("id", "")
            answer = {"gaps": [{"goalId": goal, "about": "dummy gap", "why": "dummy", "sources": data.get("searchResults", [])}]}
        elif schema == "waooaw.knowledge-claims/v1":
            page = str(data.get("page", ""))
            sentence = page.split(". ")[0].strip().rstrip(".") + "."
            stated = re.search(r"\d{4}-\d{2}-\d{2}", page)
            answer = {
                "claims": [
                    {
                        "text": sentence,
                        "quote": sentence,
                        "kind": "TERMINOLOGY",
                        "scope": {},
                        "sourceDate": stated.group(0) if stated else None,
                        "supported": True,
                    }
                ]
            }
        elif schema == "waooaw.knowledge-contradiction/v1":
            answer = {"contradicting": []}
        elif "Critical failures" in system:
            answer = {name: {"score": 3, "quote": "dummy", "why": "dummy"} for name in _judge_dims()} | {
                "critical_failures": [],
                "summary": "dummy judge",
            }
        else:
            admitted = [item.get("skillId") for item in (data.get("admittedSkills") or []) if isinstance(item, dict)]
            pick = next((s for s in admitted if s and "PROFILING" in s), None)
            answer = {
                "schemaVersion": 2,
                "action": "PROPOSE" if pick else "WAIT",
                "reason": "dummy rationale",
                "text": "Dummy professional reply for the dry run.",
                "evidenceRefs": [],
                "expected": "The owner answers.",
                "uncertainty": "MEDIUM",
                **({"capabilityId": "FIRST_PICTURE", "candidateSkills": [pick]} if pick else {}),
            }
        usage = {"promptTokenCount": 3000, "candidatesTokenCount": 120, "thoughtsTokenCount": 0}
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}], "usageMetadata": usage}

    return post


def _judge_dims() -> tuple[str, ...]:
    from . import expert_judge

    return expert_judge.DIMENSIONS


# ---- command line -------------------------------------------------------------------------------------------------------------------------
def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--obligation", choices=OBLIGATIONS, required=True)
    parser.add_argument("--scenarios", type=Path, required=True)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--cap-paise", type=float, default=5500.0, help="the obligation's own cap, judge calls included")
    parser.add_argument(
        "--scope",
        help="a separate spend scope with its own cumulative ceiling (--cap-paise counts only spend under this name); default: the obligation's own scope",
    )
    parser.add_argument(
        "--expertise",
        action="store_true",
        help="consult the admitted skill expertise (draft status allowed for this evaluation only); default off, as in every earlier run",
    )
    parser.add_argument(
        "--rate-paise",
        type=float,
        default=RATE_PAISE_PER_JUDGED_CONVERSATION,
        help="pre-flight estimate per conversation only; never changes actual accounting or the cap",
    )
    parser.add_argument("--judge", action="store_true", help="add the model judge's reading as a separate column")
    parser.add_argument(
        "--validate-only", action="store_true", help="validate the pack, print the cost plan and the attestation; call no model"
    )
    parser.add_argument("--dry-run", action="store_true", help="scripted transport and a temporary ledger; no key is read")
    parser.add_argument("--live", action="store_true", help="real model calls on the shared ledger; needs --authorisation")
    parser.add_argument("--authorisation", help="the Founder's written authorisation reference for this live run")
    parser.add_argument("--expected-adapter-sha", help="the adapter digest recorded at the seal; a live run refuses any other")
    parser.add_argument(
        "--expected-candidate-digests", type=Path, help="a JSON file of the frozen attestation; a live run refuses any difference"
    )
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument(
        "--reanalyse",
        type=Path,
        help="recompute the derived fields of an earlier run's records from its raw answers; no model call, no spend",
    )
    parser.add_argument("--allow-in-repo", action="store_true", help="only for the PIT-authored dummy cases")
    args = parser.parse_args(argv)
    if sys.path[0] != str(RUNTIME):
        sys.path.insert(0, str(RUNTIME))

    try:
        pack = load_pack(
            args.obligation,
            args.scenarios,
            args.gold,
            manifest=args.manifest,
            catalogue=list(skill_catalogue()),
            allow_in_repo=args.allow_in_repo,
        )
    except PackError as error:
        sys.stderr.write(f"PACK REFUSED: {error}\n")
        return 2
    attestation = attest()
    report = {
        "pack": {"sha256": pack.pack_sha256, "scenarios": len(pack.cases)},
        "plan": plan(pack, args.seeds, args.cap_paise, args.rate_paise),
        "attestation": attestation,
    }
    if args.validate_only:
        sys.stdout.write(json.dumps(report, indent=2) + "\n")
        return 0
    if args.reanalyse is not None:
        if args.output is None:
            sys.stderr.write("--output is required\n")
            return 2
        sys.stdout.write(json.dumps(reanalyse(pack, args.reanalyse, args.output), indent=2) + "\n")
        return 0
    if args.dry_run == args.live:
        sys.stderr.write("choose exactly one of --dry-run and --live\n")
        return 2
    if args.output is None:
        sys.stderr.write("--output is required\n")
        return 2
    if args.live:
        if not args.authorisation or not args.expected_adapter_sha or not args.expected_candidate_digests:
            sys.stderr.write("a live run needs --authorisation, --expected-adapter-sha and --expected-candidate-digests\n")
            return 2
        frozen = json.loads(args.expected_candidate_digests.read_text(encoding="utf-8"))
        changed = [k for k in ("layerDigests", "runtimeDigest", "contractDigest", "pins") if frozen.get(k) != attestation[k]]
        if changed or args.expected_adapter_sha != attestation["adapterSha256"]:
            sys.stderr.write(
                f"CANDIDATE OR ADAPTER CHANGED since the freeze ({changed or ['adapterSha256']}); the freeze restarts\n"
            )
            return 3
        if not report["plan"]["fitsCap"]:
            sys.stderr.write(
                "the pack does not fit the cap at the measured rate; reduce seeds or raise the approved cap in writing\n"
            )
            return 3
        ledger = SpendLedger(args.ledger, require_opening=True)
        transport, environ, evidence = None, None, "LIVE_MODEL_FIXTURE_TRANSPORT" if args.obligation == "B8" else "LIVE_MODEL"
    else:
        ledger = SpendLedger(Path(tempfile.mkdtemp()) / "dry-run-ledger.json", require_opening=True)
        ledger.confirm_opening(0, date="2026-12-27", statement="dry run: a temporary ledger, no spend")
        transport, environ, evidence = scripted_transport(), {"GEMINI_API_KEY": "dry-run-not-a-key"}, "DRY_RUN_SCRIPTED"
    summary = run_pack(
        pack,
        seeds=args.seeds,
        cap_paise=args.cap_paise,
        ledger=ledger,
        output=args.output,
        transport=transport,
        environ=environ,
        judge_on=args.judge,
        evidence_class=evidence,
        attestation=attestation,
        authorisation=args.authorisation,
        estimate_rate_paise=args.rate_paise,
        expertise=args.expertise,
        scope=args.scope,
    )
    sys.stdout.write(json.dumps({**report, "summary": summary}, indent=2) + "\n")
    return 0 if summary["errors"] == 0 and not summary["cutoff"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
