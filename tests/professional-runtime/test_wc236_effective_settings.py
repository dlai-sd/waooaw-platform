# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md (WC236-R009: effective value, source, precedence and superseded static value in Professional Runtime)
# Constitutional basis: C-059 (Implementation Traceability)
"""The effective-setting read-back of Professional Runtime: the override wins, and the environment value it replaces is labelled superseded."""

from __future__ import annotations

from runtime_switches import RuntimeSwitches, overlay_digest


def _switches(values: dict[str, str]) -> RuntimeSwitches:
    switches = RuntimeSwitches()
    switches._values = values
    return switches


def test_r009_b4_an_override_of_the_model_pass_is_effective_and_the_environment_value_is_superseded() -> None:
    switches = _switches({"trial_model_pass_enabled": "false"})

    row = switches.effective({"TRIAL_MODEL_PASS_ENABLED": "true"})["switches"]["trial_model_pass_enabled"]

    assert row["value"] == "false" and row["source"] == "founder_override"
    assert row["staticValue"] == "true" and row["staticValueStatus"] == "superseded"
    assert row["conflict"] is True and row["invalid"] is False


def test_r009_the_environment_value_is_in_force_with_no_override_and_an_unset_key_reads_its_default() -> None:
    read_back = _switches({}).effective({"TRIAL_PLANNER_ENABLED": "true"})

    planner = read_back["switches"]["trial_planner_enabled"]
    assert (planner["value"], planner["source"], planner["staticValueStatus"]) == ("true", "environment", "in_force")
    unset = read_back["switches"]["trial_spend_enabled"]
    assert (unset["value"], unset["source"], unset["staticValueStatus"]) == ("false", "default", "not_set")
    assert read_back["switches"]["dma_media_image_vendor"]["value"] == "NONE"
    assert read_back["precedence"].startswith("Founder override")
    assert read_back["overlayDigest"] == overlay_digest()


def test_r009_an_environment_value_outside_the_closed_words_is_flagged_invalid_and_not_used() -> None:
    row = _switches({}).effective({"TRIAL_SPEND_ENABLED": "yes"})["switches"]["trial_spend_enabled"]

    assert row["value"] == "false" and row["source"] == "default" and row["invalid"] is True
