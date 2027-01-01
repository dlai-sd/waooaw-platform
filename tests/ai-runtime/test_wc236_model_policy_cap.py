# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md (WC236-R018 D6 and R009: AI Runtime model policy cap and effective settings)
# Constitutional basis: C-059 (Implementation Traceability)
"""AI Runtime compares the model policy name with the provider adapter actually bound, and reads back its effective settings."""

from __future__ import annotations

import pytest
import model_policy_cap
from runtime_switches import RuntimeSwitches

POLICY = "model-policy:DMA/CONVERSATION/HOSTED_SARVAM_CAPPED"


def test_d6_a_binding_on_the_named_provider_agrees_and_another_provider_is_a_gap() -> None:
    assert model_policy_cap.gap(POLICY, "SARVAM_HOSTED") is None
    assert model_policy_cap.gap(POLICY, "GOOGLE_HOSTED") == "HOSTED_SARVAM_CAPPED"
    assert model_policy_cap.gap("model-policy:X/Y/UNGOVERNED", "GOOGLE_HOSTED") is None


def test_d6_the_default_observes_and_never_refuses() -> None:
    model_policy_cap.check(POLICY, "GOOGLE_HOSTED", {})

    assert model_policy_cap.observed()["HOSTED_SARVAM_CAPPED"] >= 1


def test_d6_enforce_refuses_a_provider_the_policy_does_not_name_and_admits_the_named_one() -> None:
    environ = {model_policy_cap.ENFORCEMENT_ENVIRONMENT: "enforce"}

    model_policy_cap.check(POLICY, "SARVAM_HOSTED", environ)
    with pytest.raises(ValueError):
        model_policy_cap.check(POLICY, "GOOGLE_HOSTED", environ)


def test_r009_ai_runtime_reads_back_an_override_over_its_environment_value() -> None:
    switches = RuntimeSwitches()
    switches._values = {"dma_policy_checks_enabled": "true"}

    row = switches.effective({"DMA_POLICY_CHECKS_ENABLED": "false"})["switches"]["dma_policy_checks_enabled"]

    assert (row["value"], row["source"], row["staticValueStatus"], row["conflict"]) == (
        "true",
        "founder_override",
        "superseded",
        True,
    )
