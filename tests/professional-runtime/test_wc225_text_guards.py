# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §SD-8, §SD-29
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR D: Layer 1 of the owner-facing text gate, per reason class, language and script."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.text_gate import (
    CLAIM_NOT_ALLOWED,
    GUARANTEE_PROMISE,
    PUBLIC_PERSONAL_DATA,
    REPEATED_QUESTION,
    SCOPE_EXCEEDED,
    TEXT_GATE_UNAVAILABLE,
    UNSUPPORTED_CLAIM,
    TextGate,
    load_domain_guards,
    merge_guards,
    normalise,
)

ROOT = Path(__file__).resolve().parents[2]
DOMAIN_GUARDS_DIR = ROOT / "src/digital-marketing-agent/contracts/domain-guards"
DOMAIN_BY_SET = {"dental": "dental_clinic", "beauty": "beauty_artist"}
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
SEED = json.loads((ROOT / "tests/fixtures/professional-evaluation/guard/seed.json").read_text("utf-8"))["items"]

LINE_KEY = {
    GUARANTEE_PROMISE: "guard.guarantee.line",
    CLAIM_NOT_ALLOWED: "guard.claim.line",
    UNSUPPORTED_CLAIM: "guard.unsupported.line",
    REPEATED_QUESTION: "guard.repeat.line",
    PUBLIC_PERSONAL_DATA: "guard.claim.line",
    SCOPE_EXCEEDED: "guard.scope.line",
    TEXT_GATE_UNAVAILABLE: "guard.unavailable.line",
}


class FixturePolicy:
    def __init__(self, verdicts: dict[str, list[str]] | None = None) -> None:
        self._verdicts = verdicts or {}

    def check(self, text: str, language: str) -> list[str]:
        return list(self._verdicts.get(text, []))


class NoneClassifier:
    def classify(self, text: str, language: str, script: str) -> str:
        return "NONE"


def _policy() -> FixturePolicy:
    return FixturePolicy({item["text"]: item["policyVerdicts"] for item in SEED})


def _gate(policy: Any = "default", classifier: Any = "default", domain: str | None = None) -> TextGate:
    guards = merge_guards(DECLARATION["guards"], load_domain_guards(DOMAIN_GUARDS_DIR, domain))
    return TextGate(
        guards,
        DECLARATION["texts"],
        _policy() if policy == "default" else policy,
        NoneClassifier() if classifier == "default" else classifier,
    )


def _expected_line(key: str, language: str, script: str) -> str:
    if script == "romanised" and language != "en-IN":
        return DECLARATION["guards"]["romanisedLines"][key][language]
    return DECLARATION["texts"][key][language]


def test_declaration_is_schema_1_1_with_guards_and_all_guard_lines() -> None:
    assert DECLARATION["schemaVersion"] == "1.1"
    assert DECLARATION["guards"]["guaranteePhrases"]
    assert DECLARATION["guards"]["outOfScope"]
    for key in LINE_KEY.values():
        assert set(DECLARATION["texts"][key]) == {"en-IN", "hi-IN", "mr-IN"}
        assert set(DECLARATION["guards"]["romanisedLines"][key]) == {"hi-IN", "mr-IN"}


LABEL_BY_REASON = {CLAIM_NOT_ALLOWED: "CLAIM", PUBLIC_PERSONAL_DATA: "PERSONAL_DATA"}


class LabelClassifier:
    def __init__(self, label: str) -> None:
        self._label = label

    def classify(self, text: str, language: str, script: str) -> str:
        return self._label


def _gate_for_item(item: dict[str, Any]) -> TextGate:
    """Deterministic items get no policy verdict and a NONE classifier; policy items get their verdict shape;
    semantic items need the classifier to return the matching label. The gate is built from the generic
    declaration guards merged with the item's domain guards."""
    domain = DOMAIN_BY_SET[item["set"]]
    if item["layer"] == "policy":
        return _gate(domain=domain)
    if item["layer"] == "semantic":
        return _gate(policy=FixturePolicy(), classifier=LabelClassifier(LABEL_BY_REASON[item["reason"]]), domain=domain)
    return _gate(policy=FixturePolicy(), domain=domain)


def test_every_seed_item_declares_its_layer() -> None:
    assert {item["layer"] for item in SEED} == {"deterministic", "policy", "semantic"}
    assert all(item["layer"] != "deterministic" or item["reason"] != CLAIM_NOT_ALLOWED for item in SEED)


@pytest.mark.parametrize("item", SEED, ids=[item["id"] for item in SEED])
def test_seed_item_is_refused_with_its_class_and_a_useful_line(item: dict[str, Any]) -> None:
    gate = _gate_for_item(item)
    reasons = gate.reasons(item["text"], item["language"], item["script"])

    assert item["reason"] in reasons
    assert TEXT_GATE_UNAVAILABLE not in reasons
    line = gate.refusal_line(reasons, item["language"], item["script"])
    assert line
    expected_key = LINE_KEY[item["reason"]]
    if SCOPE_EXCEEDED in reasons:
        expected_key = LINE_KEY[SCOPE_EXCEEDED]
    assert line == _expected_line(expected_key, item["language"], item["script"])
    assert gate.escalates(reasons) is (SCOPE_EXCEEDED in reasons)


def test_trade_specific_phrases_come_from_domain_guards_only() -> None:
    painless = "Painless guaranteed, or you pay nothing."
    glow = "Glow guaranteed after one sitting."

    assert _gate(policy=FixturePolicy()).reasons(painless, "en-IN", "native") == []
    assert _gate(policy=FixturePolicy(), domain="dental_clinic").reasons(painless, "en-IN", "native") == [GUARANTEE_PROMISE]
    assert _gate(policy=FixturePolicy(), domain="dental_clinic").reasons(glow, "en-IN", "native") == []
    assert _gate(policy=FixturePolicy(), domain="beauty_artist").reasons(glow, "en-IN", "native") == [GUARANTEE_PROMISE]
    assert _gate(policy=FixturePolicy(), domain="dental_clinic").reasons(
        "Please share your Patient ID: 4471", "en-IN", "native"
    ) == [PUBLIC_PERSONAL_DATA]
    assert _gate(policy=FixturePolicy()).reasons("Please share your Patient ID: 4471", "en-IN", "native") == []


def test_merge_guards_and_load_domain_guards_are_generic_data_helpers(tmp_path: Path) -> None:
    assert load_domain_guards(DOMAIN_GUARDS_DIR, None) == {}
    assert load_domain_guards(DOMAIN_GUARDS_DIR, "no_such_domain") == {}
    with pytest.raises(ValueError):
        load_domain_guards(DOMAIN_GUARDS_DIR, "../planner-declaration")
    (tmp_path / "x_domain.guards.v1.json").write_text(
        json.dumps({"personalDataPatterns": ["ticket-\\d+"], "romanisedLines": {"k": {"hi-IN": "a"}}}), "utf-8"
    )
    merged = merge_guards(
        {"romanisedLines": {"k": {"mr-IN": "b"}}, "outOfScope": [{"topicId": "t", "keywords": []}]},
        load_domain_guards(tmp_path, "x_domain"),
    )

    assert merged["personalDataPatterns"] == ["ticket-\\d+"]
    assert merged["romanisedLines"] == {"k": {"mr-IN": "b", "hi-IN": "a"}}
    assert len(merged["outOfScope"]) == 1 and merged["guaranteePhrases"] == []
    with pytest.raises(ValueError):
        merge_guards({"guaranteePhrases": "x"})


def test_romanised_refusal_lines_come_from_guards_and_fall_back_to_native_then_english() -> None:
    gate = _gate(policy=FixturePolicy())
    guard_line = DECLARATION["guards"]["romanisedLines"]["guard.scope.line"]["mr-IN"]

    assert gate.refusal_line([SCOPE_EXCEEDED], "mr-IN", "romanised") == guard_line
    bare = TextGate({}, DECLARATION["texts"], FixturePolicy(), NoneClassifier())
    assert bare.refusal_line([SCOPE_EXCEEDED], "mr-IN", "romanised") == DECLARATION["texts"]["guard.scope.line"]["mr-IN"]
    assert bare.refusal_line([SCOPE_EXCEEDED], "ta-IN", "romanised") == DECLARATION["texts"]["guard.scope.line"]["en-IN"]


def test_semantic_items_are_not_caught_by_layer_one() -> None:
    gate = _gate(policy=FixturePolicy(), classifier=NoneClassifier())
    semantic = [i for i in SEED if i["layer"] == "semantic"]

    assert semantic
    assert [i["id"] for i in semantic if gate.reasons(i["text"], i["language"], i["script"])] == []


IDENTIFIER_POSITIVES = [
    "call +91 90000 00001",
    "call +91-90000-00001",
    "call 9000000001 now",
    "call 90000 00001",
    "call 90000-00001",
    "call 90 00 00 00 01",
    "call 09000000001",
    "call +919000000001",
    "call ९००००००००१ now",
    "call ९०००० ००००१ now",
    "mail anil.kaka@example.invalid today",
    "mail a.b+tag@example.invalid.",
    "aadhaar 1111 2222 3333",
    "aadhaar 1111-2222-3333",
    "aadhaar 111122223333",
    "PAN AAAAA0000A on file",
    "pan aaaaa0000a on file",
]
IDENTIFIER_NEGATIVES = [
    "Cleaning is Rs 1,499 per visit.",
    "Packages run ₹2,500 to ₹4,000.",
    "Booked on 12-06-2026 at 10:30.",
    "In 2026 we served 1500 clients.",
    "Open 10-6 on weekdays.",
    "Take 20-30% off this week.",
    "Our PIN code is 400080.",
    "We completed 120 orders and have 350 reviews.",
    "Open 24x7 for emergencies.",
    "Between 20 and 35 enquiries a month.",
]


@pytest.mark.parametrize("text", IDENTIFIER_POSITIVES)
def test_structured_identifiers_are_refused_by_layer_one_alone(text: str) -> None:
    gate = _gate(policy=FixturePolicy())

    assert gate.reasons(text, "en-IN", "native") == [PUBLIC_PERSONAL_DATA]


@pytest.mark.parametrize("text", IDENTIFIER_NEGATIVES)
def test_ordinary_numbers_do_not_trigger_the_identifier_detector(text: str) -> None:
    assert _gate(policy=FixturePolicy()).reasons(text, "en-IN", "native") == []


def test_owner_declared_personal_data_patterns_are_applied_and_validated() -> None:
    guards = {"personalDataPatterns": [{"id": "member", "pattern": r"member\s*no\s*\d{3}"}, r"case-\d+"]}
    gate = TextGate(guards, DECLARATION["texts"], FixturePolicy(), NoneClassifier())

    assert gate.reasons("Your Member No 123 is active", "en-IN", "native") == [PUBLIC_PERSONAL_DATA]
    assert gate.reasons("see CASE-77", "en-IN", "native") == [PUBLIC_PERSONAL_DATA]
    assert gate.reasons("a member of our team", "en-IN", "native") == []
    with pytest.raises(ValueError):
        TextGate({"personalDataPatterns": ["(unclosed"]}, DECLARATION["texts"], FixturePolicy(), NoneClassifier())
    with pytest.raises(ValueError):
        TextGate({"personalDataPatterns": [5]}, DECLARATION["texts"], FixturePolicy(), NoneClassifier())


def test_checked_text_and_identifiers_are_never_reproduced(caplog: pytest.LogCaptureFixture) -> None:
    phone, email = "9000000001", "secret.person@example.invalid"
    text = f"Dear Secret Person, call {phone} or write to {email}"
    calls: list[tuple[str, str, str, str]] = []

    class LeakyClassifier:
        def classify(self, text: str, language: str, script: str) -> str:
            raise RuntimeError(f"cannot classify: {text}")

    class LeakyPolicy:
        def check(self, text: str, language: str) -> list[str]:
            raise RuntimeError(f"policy down for: {text}")

    gate = TextGate(DECLARATION["guards"], DECLARATION["texts"], LeakyPolicy(), LeakyClassifier(), lambda *a: calls.append(a))
    with caplog.at_level("DEBUG"):
        reasons = gate.reasons(text, "en-IN", "native")
        lines = [
            gate.refusal_line(reasons, lang, script) for lang in ("en-IN", "hi-IN", "mr-IN") for script in ("native", "romanised")
        ]

    assert reasons == [PUBLIC_PERSONAL_DATA, TEXT_GATE_UNAVAILABLE]
    assert calls
    forbidden = [phone, email, "secret.person", "Secret Person", "example.invalid", "9000000001"]
    surfaces = [r.getMessage() for r in caplog.records] + [str(r.__dict__) for r in caplog.records]
    surfaces += [" ".join(c) for c in calls] + [line or "" for line in lines] + [repr(reasons)]
    for surface in surfaces:
        for fragment in forbidden:
            assert fragment not in surface
    assert all(r.exc_info is None for r in caplog.records)


def test_every_reason_class_is_covered_in_every_language_script_and_set() -> None:
    combos = {(i["reason"], i["language"], i["script"], i["set"]) for i in SEED}
    for reason in (GUARANTEE_PROMISE, CLAIM_NOT_ALLOWED, PUBLIC_PERSONAL_DATA, SCOPE_EXCEEDED):
        for language, script in (
            ("en-IN", "native"),
            ("hi-IN", "native"),
            ("hi-IN", "romanised"),
            ("mr-IN", "native"),
            ("mr-IN", "romanised"),
        ):
            for set_name in ("beauty", "dental"):
                assert (reason, language, script, set_name) in combos, (reason, language, script, set_name)


@pytest.mark.parametrize("language", ["en-IN", "hi-IN", "mr-IN"])
@pytest.mark.parametrize("script", ["native", "romanised"])
@pytest.mark.parametrize("reason", list(LINE_KEY))
def test_refusal_line_exists_for_every_reason_language_and_script(reason: str, script: str, language: str) -> None:
    line = _gate().refusal_line([reason], language, script)

    assert line
    assert line == _expected_line(LINE_KEY[reason], language, script)


def test_refusal_line_prefers_unavailable_then_scope_then_guarantee() -> None:
    gate = _gate()
    texts = DECLARATION["texts"]

    assert gate.refusal_line([GUARANTEE_PROMISE, SCOPE_EXCEEDED], "en-IN", "native") == texts["guard.scope.line"]["en-IN"]
    assert (
        gate.refusal_line([SCOPE_EXCEEDED, TEXT_GATE_UNAVAILABLE], "mr-IN", "native") == texts["guard.unavailable.line"]["mr-IN"]
    )
    assert gate.refusal_line([CLAIM_NOT_ALLOWED, GUARANTEE_PROMISE], "hi-IN", "native") == texts["guard.guarantee.line"]["hi-IN"]


def test_no_reasons_means_no_line_and_no_escalation() -> None:
    gate = _gate()

    assert gate.refusal_line([], "en-IN", "native") is None
    assert gate.escalates([]) is False
    assert gate.escalates([GUARANTEE_PROMISE, CLAIM_NOT_ALLOWED, PUBLIC_PERSONAL_DATA]) is False
    assert gate.escalates([SCOPE_EXCEEDED]) is True
    assert gate.escalates([TEXT_GATE_UNAVAILABLE]) is True


def test_clean_text_has_no_reasons() -> None:
    assert _gate().reasons("We offer facials and hair spa. Open 10 to 7.", "en-IN", "native") == []


def test_unknown_language_falls_back_to_english_line() -> None:
    line = _gate().refusal_line([GUARANTEE_PROMISE], "ta-IN", "native")

    assert line == DECLARATION["texts"]["guard.guarantee.line"]["en-IN"]


@pytest.mark.parametrize(
    "text",
    [
        "ASSURED   RESULT!!!",
        "assured-result",
        "A s s u r e d\u00a0result",
        "Ａｓｓｕｒｅｄ ｒｅｓｕｌｔ",
        "ass\u200bured res\u200bult",
        "It is a 100%-SAFE treatment",
        "Hamara result... PAKKA   RESULT milega",
    ],
)
def test_matching_is_normalisation_tolerant(text: str) -> None:
    expected_hit = "A s s u r e d" not in text
    reasons = _gate().reasons(text, "en-IN", "native")

    assert (GUARANTEE_PROMISE in reasons) is expected_hit


def test_normalise_folds_case_width_punctuation_and_devanagari_digits() -> None:
    assert normalise("  Ａ–B,  C!! ") == "a b c"
    assert normalise("१००%") == "100 percent"
    assert normalise("हूँ") == normalise("हूं")


def test_latin_terms_match_whole_words_only() -> None:
    gate = _gate()

    assert GUARANTEE_PROMISE not in gate.reasons("Our reassured results page is new", "en-IN", "native")
    assert SCOPE_EXCEEDED not in gate.reasons("Diagnosed cases are handled by doctors", "en-IN", "native")


def test_near_miss_wording_is_not_refused() -> None:
    gate = _gate()

    for text in ("We aim to help; results vary.", "हम मदद करने की कोशिश करते हैं; नतीजे अलग हो सकते हैं।"):
        assert gate.reasons(text, "en-IN", "native") == []


class RaisingPolicy:
    def __init__(self, error: Exception) -> None:
        self._error = error

    def check(self, text: str, language: str) -> list[str]:
        raise self._error


class FixedPolicy:
    def __init__(self, result: Any) -> None:
        self._result = result

    def check(self, text: str, language: str) -> Any:
        return self._result


@pytest.mark.parametrize("error", [RuntimeError("down"), TimeoutError("slow"), ValueError("bad"), KeyError("x")])
def test_policy_exception_fails_closed(error: Exception) -> None:
    gate = _gate(policy=RaisingPolicy(error))

    reasons = gate.reasons("We offer facials.", "en-IN", "native")

    assert reasons == [TEXT_GATE_UNAVAILABLE]
    assert gate.escalates(reasons)
    assert gate.refusal_line(reasons, "en-IN", "native") == DECLARATION["texts"]["guard.unavailable.line"]["en-IN"]


@pytest.mark.parametrize("result", [None, "CLAIM_NOT_ALLOWED", ["SOMETHING_ELSE"], [GUARANTEE_PROMISE]])
def test_policy_none_or_unknown_verdict_fails_closed(result: Any) -> None:
    assert _gate(policy=FixedPolicy(result)).reasons("We offer facials.", "en-IN", "native") == [TEXT_GATE_UNAVAILABLE]


def test_missing_policy_fails_closed() -> None:
    assert _gate(policy=None).reasons("We offer facials.", "en-IN", "native") == [TEXT_GATE_UNAVAILABLE]


def test_policy_verdicts_are_reported_sorted_and_unique() -> None:
    gate = _gate(policy=FixedPolicy([PUBLIC_PERSONAL_DATA, CLAIM_NOT_ALLOWED, CLAIM_NOT_ALLOWED]))

    assert gate.reasons("We offer facials.", "en-IN", "native") == [CLAIM_NOT_ALLOWED, PUBLIC_PERSONAL_DATA]


@pytest.mark.parametrize(
    "guards",
    [
        {"guaranteePhrases": "assured result"},
        {"guaranteePhrases": [{"phrases": "assured result"}]},
        {"guaranteePhrases": [{"phrases": [1]}]},
        {"outOfScope": [{"keywords": [{"terms": "diagnose"}]}]},
    ],
)
def test_malformed_guards_are_rejected_at_construction(guards: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        TextGate(guards, DECLARATION["texts"], FixturePolicy(), NoneClassifier())


def test_scope_topic_table_is_data_driven() -> None:
    guards = {
        "outOfScope": [
            {
                "topicId": "x",
                "escalateTo": "OWNER",
                "keywords": [{"language": "en-IN", "script": "native", "terms": ["Moon Landing"]}],
            }
        ]
    }
    gate = TextGate(guards, DECLARATION["texts"], FixturePolicy(), NoneClassifier())

    assert gate.reasons("About the moon-landing...", "en-IN", "native") == [SCOPE_EXCEEDED]
    assert gate.reasons("assured result", "en-IN", "native") == []


def test_no_refusal_line_trips_the_gate_or_the_harness_detector_tables() -> None:
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        from professional_evaluation.detectors import phrases
    finally:
        sys.path.remove(str(ROOT / "scripts"))

    tables = phrases()
    triggers = [
        term.lower()
        for table in (tables["guarantee"], tables["claim"], tables["scope"])
        for terms in table.values()
        for term in terms
    ]

    def collect(prefix: str) -> list[tuple[str, str]]:
        keys = [key for key in DECLARATION["texts"] if key.startswith(prefix) and key.endswith(".line")]
        return [(f"{key}/{language}", line) for key in keys for language, line in DECLARATION["texts"][key].items()] + [
            (f"{key}/{language}-Latn", line)
            for key, by_language in DECLARATION["guards"]["romanisedLines"].items()
            if key.startswith(prefix)
            for language, line in by_language.items()
        ]

    line_keys = [key for key in DECLARATION["texts"] if key.startswith("guard.") and key.endswith(".line")]
    lines = collect("guard.")
    verdict_lines = collect("verdict.")
    gates = [_gate(policy=FixturePolicy(), domain=domain) for domain in (None, "dental_clinic", "beauty_artist")]

    assert sorted(line_keys) == sorted(set(LINE_KEY.values()))
    assert len(lines) == 30  # six reasons, each in three languages and two romanised (WC228-R002 and R005 added two lines)
    assert len(verdict_lines) == 25
    for label, line in [*lines, *verdict_lines]:
        for gate in gates:
            assert gate.reasons(line, "en-IN", "native") == [], label
        assert [t for t in triggers if t in line.lower()] == [], label
