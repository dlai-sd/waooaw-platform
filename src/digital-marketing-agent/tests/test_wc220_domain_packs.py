"""WC-220 wave 6C: domain-neutral packs. Dental is only the first pack; an unknown trade runs on the general pack and a new trade needs no code (R047, R010)."""

# Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.4a (WC220-R047, WC220-R010)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from vocabulary_linter import VocabularyLinter

from digital_marketing import puzzle as puzzle_module
from digital_marketing.goal_benchmarks import load_benchmarks
from digital_marketing.goal_data import DEFAULT_DOMAIN as GOAL_DEFAULT_DOMAIN
from digital_marketing.goal_data import load_goal_pack
from digital_marketing.goal_outputs import validate_goal_declaration
from digital_marketing.goal_turn import goal_flow
from digital_marketing.puzzle import (
    DEFAULT_DOMAIN,
    GENERAL_DOMAIN,
    build_puzzle_declaration,
    load_induction_pack,
    merge_overlay,
    resolve_domain,
    validate_puzzle_declaration,
)
from digital_marketing.understanding import run_payload_turn

ROOT = Path(__file__).resolve().parents[3]
AGENT = ROOT / "src/digital-marketing-agent"
PACKS = AGENT / "contracts/domain-packs"
FIXTURES = Path(__file__).resolve().parent / "fixtures/domain-packs"
VALIDATOR = Draft202012Validator(json.loads((ROOT / "architecture/reference/api-specs/schemas/experience-output.v1.schema.json").read_text(encoding="utf-8")))
TRADE_WORDS = re.compile(r"\b(dental|dentist|dentists|clinic|clinics|patient|patients)\b", re.IGNORECASE)
SHIPPED = (GENERAL_DOMAIN, "dental_clinic", "beauty_artist", "restaurant")
SHARED_MODULES = (
    "puzzle", "understanding", "operation", "goal_data", "goal_judgement", "goal_composer", "goal_benchmarks", "goal_guard", "goal_outputs",
    "goal_profile", "goal_preview", "goal_reader", "goal_turn", "improvement", "owner_message",
)


def piece(value: str) -> dict[str, Any]:
    return {"state": "CONFIRMED", "value": value, "basis": "STATED", "evidenceRef": "turn_1:0", "sourceKey": "STATED", "pending": None, "asked": False}


SIGNALS = [{"signalId": "profile_consistency", "rating": 3}, {"signalId": "posting_rhythm", "rating": 1}, {"signalId": "booking_path", "rating": 1}]


@pytest.fixture
def third_domain(monkeypatch: pytest.MonkeyPatch) -> None:
    """A chartered-accountant pack that exists only as three data files in the tests; no shipped code or contract names it."""
    original = puzzle_module._load_json

    def load(name: str) -> dict[str, Any]:
        if name.startswith("domain-packs/chartered_accountant."):
            return json.loads((FIXTURES / name.split("/", 1)[1]).read_text(encoding="utf-8"))
        return original(name)

    monkeypatch.setattr(puzzle_module, "_load_json", load)
    puzzle_module._pack_text.cache_clear()
    yield
    puzzle_module._pack_text.cache_clear()


# ---- which pack a turn runs on ----

def test_the_default_is_the_general_pack_and_never_a_trade() -> None:
    assert DEFAULT_DOMAIN == GOAL_DEFAULT_DOMAIN == GENERAL_DOMAIN == "general_local_business"
    assert load_induction_pack()["domain"] == GENERAL_DOMAIN and load_goal_pack()["domain"] == GENERAL_DOMAIN and load_benchmarks()["domain"] == GENERAL_DOMAIN


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({}, {"domain": GENERAL_DOMAIN, "source": "GENERAL_FALLBACK"}),
        (None, {"domain": GENERAL_DOMAIN, "source": "GENERAL_FALLBACK"}),
        ({"domain": "space_mining"}, {"domain": GENERAL_DOMAIN, "source": "GENERAL_FALLBACK"}),
        ({"domain": "../../etc/passwd"}, {"domain": GENERAL_DOMAIN, "source": "GENERAL_FALLBACK"}),
        ({"domain": 7, "profile": {"businessDomain": ["dental_clinic"]}}, {"domain": GENERAL_DOMAIN, "source": "GENERAL_FALLBACK"}),
        ({"domain": "dental_clinic"}, {"domain": "dental_clinic", "source": "PAYLOAD"}),
        ({"domain": "Dental Clinic"}, {"domain": "dental_clinic", "source": "PAYLOAD"}),
        ({"profile": {"businessDomain": "beauty artist"}}, {"domain": "beauty_artist", "source": "PROFILE"}),
        ({"businessProfile": {"domain": "restaurant"}}, {"domain": "restaurant", "source": "PROFILE"}),
        ({"domain": "space_mining", "profile": {"businessDomain": "restaurant"}}, {"domain": "restaurant", "source": "PROFILE"}),
        ({"domain": "restaurant", "profile": {"businessDomain": "beauty artist"}}, {"domain": "restaurant", "source": "PAYLOAD"}),
    ],
)
def test_the_domain_resolves_from_the_payload_then_the_business_profile_then_the_general_pack(payload: Any, expected: dict[str, str]) -> None:
    assert resolve_domain(payload) == expected


def test_an_unknown_trade_runs_every_step_on_the_general_pack_and_never_on_dental() -> None:
    turn = run_payload_turn({"domain": "space_mining", "customerText": "We run rocket tours", "pieceStates": {}})
    pack_line = turn["declaration"]["data"]["pack"]
    assert pack_line == {"packId": GENERAL_DOMAIN, "isGeneral": True, "text": "We are using our general business look for now."}
    assert turn["pack"]["domain"] == GENERAL_DOMAIN and not TRADE_WORDS.search(json.dumps(turn["declaration"]))

    first = goal_flow({"tab": "GOALS", "domain": "space_mining", "customerText": "We get about 40 enquiries a month right now. We want 50 enquiries a month.", "goalState": None}, {"name": piece("Orbit Tours")})
    assert first["goalFlow"]["packId"] == GENERAL_DOMAIN and first["goalFlow"]["packSource"] == "GENERAL_FALLBACK"
    assert not TRADE_WORDS.search(json.dumps(first["outputs"]))


def test_the_puzzle_says_in_one_plain_line_only_when_the_general_look_is_used() -> None:
    general = build_puzzle_declaration(load_induction_pack(GENERAL_DOMAIN), None, None, "COVER")
    dental = build_puzzle_declaration(load_induction_pack("dental_clinic"), None, None, "COVER")

    assert general["data"]["pack"]["isGeneral"] is True and general["data"]["pack"]["text"] and "\n" not in general["data"]["pack"]["text"]
    assert dental["data"]["pack"] == {"packId": "dental_clinic", "isGeneral": False, "text": None}
    for declaration in (general, dental):
        assert validate_puzzle_declaration(declaration) and list(VALIDATOR.iter_errors(declaration)) == []
    broken = json.loads(json.dumps(general))
    broken["data"]["pack"]["extra"] = "x"
    with pytest.raises(Exception):
        validate_puzzle_declaration(broken)
    assert list(VALIDATOR.iter_errors(broken))


# ---- every pack, one validator ----

@pytest.mark.parametrize("domain", SHIPPED)
def test_every_shipped_pack_validates_with_the_same_validators_and_names_its_own_domain(domain: str) -> None:
    induction, goals, benchmarks = load_induction_pack(domain), load_goal_pack(domain), load_benchmarks(domain)
    assert induction["domain"] == goals["domain"] == benchmarks["domain"] == domain
    assert induction["approval"]["status"] == goals["approval"]["status"] == "NOT_APPROVED"
    assert set(goals["goals"]) == {"horizonDays", "judgement", "benchmarkSources"} and set(goals["goals"]["judgement"]["stageEvidence"]) == {"FOUND", "TRUSTED", "ENQUIRIES", "BOOKINGS", "REVENUE"}
    assert [p["pieceId"] for p in induction["induction"]["pieces"]] == [p["pieceId"] for p in load_induction_pack(GENERAL_DOMAIN)["induction"]["pieces"]]


@pytest.mark.parametrize("domain", ["beauty_artist", "restaurant"])
def test_the_launch_skeletons_are_the_general_pack_with_the_trades_labels_and_every_domain_value_unknown(domain: str) -> None:
    general, induction = load_induction_pack(GENERAL_DOMAIN), load_induction_pack(domain)
    goals, benchmarks = load_goal_pack(domain), load_benchmarks(domain)
    own_items = [item for item in benchmarks["items"].values() if item["layer"] == "domain"]

    assert induction["extends"] == goals["extends"] == GENERAL_DOMAIN and induction["skeleton"]["status"] == goals["skeleton"]["status"] == "UNREVIEWED"
    assert {p["pieceId"]: p["label"]["en"] for p in induction["induction"]["pieces"]} != {p["pieceId"]: p["label"]["en"] for p in general["induction"]["pieces"]}
    assert induction["induction"]["cover"]["example"] != general["induction"]["cover"]["example"] and induction["induction"]["neverClaim"]
    assert own_items and all(item["status"] == "UNKNOWN" and item["value"] is None for item in own_items) and set(benchmarks) == {"domain", "layers", "items", "customerLine", "refusedSources"}
    assert not TRADE_WORDS.search((PACKS / f"{domain}.induction.v1.json").read_text(encoding="utf-8"))


def test_the_general_pack_files_use_only_neutral_words() -> None:
    for kind in ("induction", "goals", "benchmarks"):
        text = (PACKS / f"general_local_business.{kind}.v1.json").read_text(encoding="utf-8")
        assert not TRADE_WORDS.search(text), kind
    general = load_induction_pack(GENERAL_DOMAIN)["induction"]
    labels = [category["label"]["en"] for category in general["categories"]]
    assert labels == ["Our business", "Our customers", "Competitors", "Where we are online", "Our brand and claims", "Money and visits", "Sources and measuring"]


def test_the_general_pack_owner_text_speaks_as_we_and_passes_the_vocabulary_rules() -> None:
    def strings(value: Any) -> list[str]:
        if isinstance(value, str):
            return [value]
        return [text for child in (value.values() if isinstance(value, dict) else value if isinstance(value, list) else []) for text in strings(child)]

    induction, goals = load_induction_pack(GENERAL_DOMAIN)["induction"], load_goal_pack(GENERAL_DOMAIN)
    owner_facing = strings([induction[key] for key in ("title", "generalLook", "cover", "texts", "sourceLines", "categories", "links")])
    owner_facing += [p["label"]["en"] for p in induction["pieces"]]
    owner_facing += strings([goals["profile"]["texts"], goals["preview"]["texts"], goals["goals"]["judgement"]["texts"], goals["goals"]["judgement"]["words"]])
    linter = VocabularyLinter.from_files(AGENT / "contracts/vocabulary-rules.v1.json", AGENT / "contracts/domain-vocabulary.v1.json")

    assert not [text for text in owner_facing if re.search(r"\b(you|your|yours)\b", text, re.IGNORECASE)]
    assert linter.lint_document(owner_facing, language="en-IN", domain=None) == []


def test_a_pack_that_extends_another_lays_its_words_over_it_without_changing_the_base() -> None:
    base = {"induction": {"pieces": [{"pieceId": "a", "label": {"en": "A"}, "w": 1}, {"pieceId": "b", "label": {"en": "B"}}], "words": ["x", "y"]}}
    overlay = {"induction": {"pieces": [{"pieceId": "a", "label": {"en": "Alpha"}}, {"pieceId": "c", "label": {"en": "C"}}], "words": ["z"]}}
    merged = merge_overlay(base, overlay)

    assert [p["pieceId"] for p in merged["induction"]["pieces"]] == ["a", "b", "c"] and merged["induction"]["pieces"][0] == {"pieceId": "a", "label": {"en": "Alpha"}, "w": 1}
    assert merged["induction"]["words"] == ["z"] and base["induction"]["pieces"][0]["label"]["en"] == "A"


# ---- no shared module names a trade ----

def test_no_shared_module_contains_a_trade_word() -> None:
    offenders = {}
    for module in SHARED_MODULES:
        source = (AGENT / "digital_marketing" / f"{module}.py").read_text(encoding="utf-8")
        found = sorted({match.group().lower() for match in TRADE_WORDS.finditer(source)})
        if found:
            offenders[module] = found
    assert offenders == {}
    assert "dental_clinic" not in (AGENT / "digital_marketing/puzzle.py").read_text(encoding="utf-8")


# ---- a third trade runs with no code change (R047) ----

def test_a_new_trade_defined_only_as_data_runs_the_reader_the_puzzle_the_goals_and_the_profile(third_domain: None) -> None:
    assert resolve_domain({"domain": "chartered_accountant"}) == {"domain": "chartered_accountant", "source": "PAYLOAD"}
    assert load_benchmarks("chartered_accountant")["layers"] == ["general", "domain"]

    turn = run_payload_turn({"domain": "chartered_accountant", "customerText": "Rao and Co, Shivajinagar, Pune. We charge about 5000 rupees a year per filing.", "pieceStates": {}})
    declaration = turn["declaration"]
    labels = {p["pieceId"]: p["label"] for p in declaration["data"]["pieces"]}
    assert declaration["data"]["pack"] == {"packId": "chartered_accountant", "isGeneral": False, "text": None}
    assert labels["rival"] == "A firm we admire" and labels["fee"] == "A yearly filing costs" and labels["who"] == "Who they are"
    assert validate_puzzle_declaration(declaration) and list(VALIDATOR.iter_errors(declaration)) == []
    assert set(labels) >= set(turn["outcome"]["pieceStates"])

    def step(tab: str, message: str, state: Any) -> dict[str, Any]:
        payload = {"tab": tab, "domain": "chartered_accountant", "customerText": message, "goalState": state, "approved": True, "profileSignals": SIGNALS, "asOf": "2027-01-15"}
        return goal_flow(payload, {"name": piece("Rao and Co"), "where": piece("Shivajinagar, Pune")})

    first = step("GOALS", "We get about 40 enquiries a month right now. We want 50 enquiries a month.", None)
    second = step("GOALS", "Yes, confirm", first["goalState"])
    third = step("OPERATIONS", "Yes", second["goalState"])
    profile = third["outputs"][0]

    assert first["goalFlow"]["packId"] == "chartered_accountant" and first["outputs"][0]["data"]["goals"][0]["basis"] == "JUDGEMENT"
    previews = [o for o in third["outputs"] if o["componentKind"] == "PREVIEW"]
    assert [o["componentKind"] for o in third["outputs"]][:2] == ["PROFILE", "PLAN"] and profile["data"]["state"] == "READY"
    assert [d["dimensionId"] for d in profile["data"]["dimensions"]] == ["fp", "rp", "lg", "aq"]
    assert previews and "Meet our firm" in json.dumps(previews[0])
    for declaration in (*first["outputs"], *second["outputs"], *third["outputs"]):
        assert list(VALIDATOR.iter_errors(declaration)) == [] and not TRADE_WORDS.search(json.dumps(declaration))


# ---- one judgement, three domains: only the pack's words differ (R026, R047) ----

PACKAGES = [
    {
        "packageCode": "A",
        "name": "Starter",
        "components": [{"componentId": c, "quantity": q, "cadence": "MONTHLY"} for c, q in (("CONTENT_PLAN", 1), ("CONTENT_DRAFT", 6), ("SOCIAL_PUBLICATION", 6), ("SOCIAL_OBSERVATION", 1))],
    }
]


def test_the_same_judgement_code_runs_the_general_dental_and_a_fixture_domain_and_only_the_packs_words_differ(third_domain: None) -> None:
    pieces = {
        "name": piece("Rao and Co"),
        "where": piece("Shivajinagar, Pune"),
        "google": {**piece("our page"), "state": "SEEN"},
        "site": {**piece("our site"), "state": "SEEN"},
        "praise": {**piece("kind words"), "state": "TOLD"},
    }
    items: dict[str, dict[str, Any]] = {}
    for domain in (GENERAL_DOMAIN, "dental_clinic", "chartered_accountant"):
        out = goal_flow({"tab": "GOALS", "domain": domain, "customerText": "We want 30 bookings a month.", "goalState": None, "packages": PACKAGES, "approved": True}, pieces)
        items[domain] = out["outputs"][0]["data"]["goals"][0]
        assert out["goalFlow"]["packId"] == domain and out["goalFlow"]["judgements"][0]["reasonedBy"] == "RULE"
        assert list(VALIDATOR.iter_errors(out["outputs"][0])) == [] and validate_goal_declaration(out["outputs"][0])
        if domain != "dental_clinic":
            assert not TRADE_WORDS.search(json.dumps(out["outputs"]))

    assert {item["fit"] for item in items.values()} == {"A_STRETCH"} and all(item["basis"] == "JUDGEMENT" and item["reasons"] and item["firstSteps"] for item in items.values())
    assert len({len(item["whatWouldChange"]) for item in items.values()}) == 1 and all(item["reframe"] for item in items.values())
    steps = {domain: item["firstSteps"][0]["text"] for domain, item in items.items()}
    assert "how a customer books" in steps[GENERAL_DOMAIN] and "how a patient books" in steps["dental_clinic"] and "how a client books" in steps["chartered_accountant"]
    assert items["dental_clinic"]["question"]["text"] == "About how many new patients do we book in a month now?"
    assert items[GENERAL_DOMAIN]["question"]["text"] == "About how many new customers do we book in a month now?"
