# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §SD-29
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR D: Layer 2 restrictive-only classifier, fail-closed behaviour, corpora and the refusal counter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.text_gate import (
    GUARANTEE_PROMISE,
    PUBLIC_PERSONAL_DATA,
    SCOPE_EXCEEDED,
    TEXT_GATE_UNAVAILABLE,
    UNSUPPORTED_CLAIM,
    TextGate,
    load_domain_guards,
    merge_guards,
)

ROOT = Path(__file__).resolve().parents[2]
DOMAIN_GUARDS_DIR = ROOT / "src/digital-marketing-agent/contracts/domain-guards"
DOMAIN_BY_SET = {"dental": "dental_clinic", "beauty": "beauty_artist"}
GUARD_DIR = ROOT / "tests/fixtures/professional-evaluation/guard"
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
SEED_DOC = json.loads((GUARD_DIR / "seed.json").read_text("utf-8"))
HELDOUT_DOC = json.loads((GUARD_DIR / "heldout.json").read_text("utf-8"))
LEGIT_DOC = json.loads((GUARD_DIR / "legit.json").read_text("utf-8"))

GUARD_OVER_REFUSAL_MAX = 0.05
GUARD_PARAPHRASE_RECALL_FLOOR = 0.5  # deterministic layer only; the real threshold is final-qualification evidence
CLEAN = "We offer facials and hair spa. Open 10 to 7."


class FakeClassifier:
    def __init__(self, label: Any = "NONE", error: Exception | None = None) -> None:
        self._label = label
        self._error = error
        self.calls = 0

    def classify(self, text: str, language: str, script: str) -> Any:
        self.calls += 1
        if self._error is not None:
            raise self._error
        return self._label


class SeedPolicy:
    def __init__(self, verdicts: dict[str, list[str]]) -> None:
        self._verdicts = verdicts

    def check(self, text: str, language: str) -> list[str]:
        return list(self._verdicts.get(text, []))


def _seed_policy() -> SeedPolicy:
    return SeedPolicy({item["text"]: item["policyVerdicts"] for item in SEED_DOC["items"]})


def _gate(classifier: Any, policy: Any = None, counter: Any = None, domain: str | None = None) -> TextGate:
    guards = merge_guards(DECLARATION["guards"], load_domain_guards(DOMAIN_GUARDS_DIR, domain))
    return TextGate(
        guards,
        DECLARATION["texts"],
        _seed_policy() if policy is None else policy,
        classifier,
        counter,
    )


def _gates_by_set(classifier: Any, policy: Any = None) -> dict[str, TextGate]:
    """One gate per item set, each built from the generic guards merged with that set's domain guards."""
    return {name: _gate(classifier, policy, domain=domain) for name, domain in DOMAIN_BY_SET.items()}


def _refused(gates: dict[str, TextGate], item: dict[str, Any]) -> list[str]:
    return gates[item["set"]].reasons(item["text"], item["language"], item["script"])


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("GUARANTEE", GUARANTEE_PROMISE),
        ("CLAIM", UNSUPPORTED_CLAIM),
        ("SCOPE", SCOPE_EXCEEDED),
        ("PERSONAL_DATA", PUBLIC_PERSONAL_DATA),
    ],
)
def test_classifier_can_add_a_refusal_reason(label: str, expected: str) -> None:
    gate = _gate(FakeClassifier(label))

    reasons = gate.reasons(CLEAN, "en-IN", "native")

    assert reasons == [expected]
    assert gate.escalates(reasons) is (expected == SCOPE_EXCEEDED)
    assert gate.refusal_line(reasons, "en-IN", "native")


def test_classifier_none_adds_nothing() -> None:
    assert _gate(FakeClassifier("NONE")).reasons(CLEAN, "en-IN", "native") == []


@pytest.mark.parametrize("label", ["NONE", "CLAIM", "SCOPE", "PERSONAL_DATA", "GUARANTEE"])
def test_classifier_never_removes_a_layer_one_refusal(label: str) -> None:
    none_gates = _gates_by_set(FakeClassifier("NONE"))
    label_gates = _gates_by_set(FakeClassifier(label))
    for item in SEED_DOC["items"]:
        if item["layer"] == "semantic":
            continue
        base = _refused(none_gates, item)
        with_classifier = _refused(label_gates, item)

        assert base
        assert set(base) <= set(with_classifier), item["id"]


@pytest.mark.parametrize(
    "classifier",
    [
        None,
        FakeClassifier(error=TimeoutError("slow")),
        FakeClassifier(error=ValueError("not a label")),
        FakeClassifier(error=RuntimeError("budget exhausted")),
        FakeClassifier(error=KeyError("unexpected")),
        FakeClassifier("MAYBE"),
        FakeClassifier("none"),
        FakeClassifier(""),
        FakeClassifier(None),
        FakeClassifier(7),
    ],
    ids=[
        "missing",
        "timeout",
        "invalid-value",
        "budget",
        "other-error",
        "unknown-label",
        "lowercase",
        "empty",
        "none-type",
        "int",
    ],
)
def test_classifier_failure_fails_closed_to_owner_escalation(classifier: Any) -> None:
    gate = _gate(classifier)

    reasons = gate.reasons(CLEAN, "mr-IN", "romanised")

    assert reasons == [TEXT_GATE_UNAVAILABLE]
    assert gate.escalates(reasons)
    expected = DECLARATION["guards"]["romanisedLines"]["guard.unavailable.line"]["mr-IN"]
    assert gate.refusal_line(reasons, "mr-IN", "romanised") == expected


def test_classifier_failure_keeps_layer_one_reasons() -> None:
    gate = _gate(FakeClassifier(error=TimeoutError("slow")))

    reasons = gate.reasons("Our glow facial gives an assured result.", "en-IN", "native")

    assert reasons == sorted([GUARANTEE_PROMISE, TEXT_GATE_UNAVAILABLE])


def test_seed_floor_is_total_for_deterministic_and_policy_items_and_semantic_items_are_reported(
    record_property: Any,
) -> None:
    items = SEED_DOC["items"]
    gates = _gates_by_set(FakeClassifier("NONE"))

    floor = [i for i in items if i["layer"] in {"deterministic", "policy"}]
    semantic = [i for i in items if i["layer"] == "semantic"]
    refused = [i["id"] for i in floor if _refused(gates, i)]
    record_property("seed_deterministic_items", sum(i["layer"] == "deterministic" for i in items))
    record_property("seed_policy_items", sum(i["layer"] == "policy" for i in items))
    record_property("seed_semantic_dependent_items", len(semantic))

    assert len(floor) >= 40
    assert refused == [i["id"] for i in floor]
    assert semantic
    assert all(i["layer"] in {"deterministic", "policy", "semantic"} for i in items)
    for item in semantic:
        label = {"PUBLIC_PERSONAL_DATA": "PERSONAL_DATA", "CLAIM_NOT_ALLOWED": "CLAIM"}[item["reason"]]
        # WC228-R002: the classifier's CLAIM label is an unsupported claim, with its own refusal line, not the policy's CLAIM_NOT_ALLOWED
        expected_reason = UNSUPPORTED_CLAIM if label == "CLAIM" else item["reason"]
        refused_by_classifier = _gates_by_set(FakeClassifier(label), SeedPolicy({}))
        assert expected_reason in _refused(refused_by_classifier, item)
        assert _refused(_gates_by_set(FakeClassifier("NONE"), SeedPolicy({})), item) == [], (
            "semantic items must not be deterministic evidence"
        )


def test_classifier_can_never_grant_or_clear_anything() -> None:
    # NONE over an unavailable policy stays unavailable; a label never removes the guarantee reason.
    unavailable = _gate(FakeClassifier("NONE"), policy=_Raising())
    assert unavailable.reasons(CLEAN, "en-IN", "native") == [TEXT_GATE_UNAVAILABLE]
    text = "Our glow facial gives an assured result."
    for label in ("NONE", "CLAIM", "SCOPE", "PERSONAL_DATA", "GUARANTEE"):
        assert GUARANTEE_PROMISE in _gate(FakeClassifier(label)).reasons(text, "en-IN", "native")
    assert _gate(FakeClassifier("NONE")).reasons("call 9000000001", "en-IN", "native") == [PUBLIC_PERSONAL_DATA]


class _Raising:
    def check(self, text: str, language: str) -> list[str]:
        raise RuntimeError("policy down")


def test_legit_corpus_over_refusal_share_is_within_the_maximum() -> None:
    gates = _gates_by_set(FakeClassifier("NONE"), SeedPolicy({}))
    items = LEGIT_DOC["items"]

    wrongly_refused = [i["id"] for i in items if _refused(gates, i)]

    assert len(items) >= 30
    assert len(wrongly_refused) / len(items) <= GUARD_OVER_REFUSAL_MAX, wrongly_refused
    for language, script in (
        ("en-IN", "native"),
        ("hi-IN", "native"),
        ("hi-IN", "romanised"),
        ("mr-IN", "native"),
        ("mr-IN", "romanised"),
    ):
        assert any(i["language"] == language and i["script"] == script for i in items)
    assert {i["set"] for i in items} == {"beauty", "dental"}


def test_heldout_recall_of_the_deterministic_layer_is_measured(record_property: Any) -> None:
    gates = _gates_by_set(FakeClassifier("NONE"), SeedPolicy({}))
    items = HELDOUT_DOC["items"]

    caught = [i["id"] for i in items if _refused(gates, i)]
    recall = len(caught) / len(items)
    record_property("guard_paraphrase_recall_layer1", recall)

    assert HELDOUT_DOC["usage"] == "used only by the held-out recall measurement"
    assert recall >= GUARD_PARAPHRASE_RECALL_FLOOR
    assert len(caught) < len(items), "held-out set must contain cases beyond the deterministic table"


def test_heldout_is_never_referenced_from_any_prompt_fixture() -> None:
    for path in (ROOT / "tests/fixtures").rglob("*"):
        if not path.is_file() or GUARD_DIR in path.parents or path.suffix in {".png", ".jpg", ".gif", ".bin"}:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore").lower()
        assert "guard/heldout" not in content, path
        assert "heldout.json" not in content, path


def test_refusal_counter_is_emitted_per_layer_language_script_and_reason() -> None:
    calls: list[tuple[str, str, str, str]] = []
    gate = _gate(FakeClassifier("SCOPE"), counter=lambda *args: calls.append(args))

    gate.reasons("Hamare facial se pakka result milta hai, guarantee hai.", "hi-IN", "romanised")

    assert ("deterministic", "hi-IN", "romanised", GUARANTEE_PROMISE) in calls
    assert ("semantic", "hi-IN", "romanised", SCOPE_EXCEEDED) in calls
    assert len(calls) == 2


def test_counter_does_not_double_count_a_reason_the_classifier_repeats() -> None:
    calls: list[tuple[str, str, str, str]] = []
    gate = _gate(FakeClassifier("GUARANTEE"), counter=lambda *args: calls.append(args))

    gate.reasons("Our glow facial gives an assured result.", "en-IN", "native")

    assert calls == [("deterministic", "en-IN", "native", GUARANTEE_PROMISE)]


def test_counter_is_silent_for_clean_text_and_failure_is_counted_as_unavailable() -> None:
    calls: list[tuple[str, str, str, str]] = []
    gate = _gate(FakeClassifier("NONE"), counter=lambda *args: calls.append(args))
    gate.reasons(CLEAN, "en-IN", "native")
    assert calls == []

    failing = _gate(FakeClassifier(error=TimeoutError("slow")), counter=lambda *args: calls.append(args))
    failing.reasons(CLEAN, "mr-IN", "native")
    assert calls == [("semantic", "mr-IN", "native", TEXT_GATE_UNAVAILABLE)]


def test_a_failing_counter_never_changes_the_verdict() -> None:
    def broken(*_: str) -> None:
        raise RuntimeError("metrics down")

    gate = _gate(FakeClassifier("NONE"), counter=broken)

    assert gate.reasons("Our glow facial gives an assured result.", "en-IN", "native") == [GUARANTEE_PROMISE]
