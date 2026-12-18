# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §7 (WC220-R068, WC220-R039)
# Constitutional basis: C-001, C-059, C-101
"""The trial cost report script renders the measured report and proposes a rates diff; it never edits the rates file."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import trial_cost_report as script

ROOT = Path(__file__).resolve().parents[2]
RATES = ROOT / script.RATES_FILE


def _component(name: str, calls: int, status: str, p90: int | None) -> dict:
    readable = status == "READABLE"
    return {
        "component": name,
        "calls": calls,
        "status": status,
        "meanPaise": 60 if readable else None,
        "p50Paise": 55 if readable else None,
        "p90Paise": p90 if readable else None,
        "proposedPaisePerUnit": p90 if readable else None,
    }


def _report() -> dict:
    return {
        "label": "PROPOSAL_FOUNDER_REVIEWS",
        "minimumSampleCalls": 30,
        "settledCalls": 45,
        "components": [
            _component("model.mid", 12, "TOO_FEW_TO_READ", None),
            _component("observe.read", 33, "READABLE", 66),
            _component("unrated.thing", 40, "READABLE", 9),
        ],
        "trancheShares": {
            "status": "READABLE",
            "settledPaiseByTranche": {"T1": 2000, "T2": 1000, "T3": 0, "T4": 0},
            "proposedShares": {"T1": 67, "T2": 33, "T3": 0, "T4": 0},
        },
    }


def test_the_table_shows_measured_figures_the_current_rate_and_too_few_to_read():
    table = script.render_table(_report(), json.loads(RATES.read_text(encoding="utf-8")))

    assert "PROPOSAL_FOUNDER_REVIEWS" in table and "the Founder reviews it" in table
    model = next(line for line in table.splitlines() if line.startswith("model.mid"))
    reads = next(line for line in table.splitlines() if line.startswith("observe.read"))
    assert "too few to read" in model and "ASSUMED_PENDING_MEASUREMENT" in model and model.split()[-1] == "-"
    assert reads.split()[1:5] == ["33", "60", "55", "66"] and reads.split()[-1] == "66"
    assert next(line for line in table.splitlines() if line.startswith("unrated.thing")).split()[6] == "unrated"
    assert 'proposed TRIAL_TRANCHE_SHARES={"T1":67,"T2":33,"T3":0,"T4":0}' in table


def test_a_thin_sample_proposes_no_shares():
    report = _report()
    report["trancheShares"] = {"status": "TOO_FEW_TO_READ", "settledPaiseByTranche": {}, "proposedShares": None}

    assert "too few to read: the shares stay as set" in script.render_table(report)


def test_the_diff_replaces_only_the_readable_rated_component_and_dates_it():
    text = RATES.read_text(encoding="utf-8")

    diff, notes = script.proposal_diff(_report(), text, "2027-01-15")

    changed = [line[1:].strip() for line in diff.splitlines() if line[:1] in "+-" and line[:3] not in ("+++", "---")]
    assert '"paisePerUnit": 100,' in changed and '"paisePerUnit": 66,' in changed
    assert '"basis": "MEASURED",' in changed and '"date": "2027-01-15"' in changed
    assert not any("540" in line for line in changed)  # model.mid read too few: it stays
    assert not any("unrated" in line for line in changed)
    assert any(note.startswith("model.mid: too few to read") for note in notes)
    assert any(note.startswith("unrated.thing: not a rated component") for note in notes)


def test_nothing_readable_gives_an_empty_diff():
    report = _report()
    report["components"] = [_component("observe.read", 4, "TOO_FEW_TO_READ", None)]

    diff, _ = script.proposal_diff(report, RATES.read_text(encoding="utf-8"), "2027-01-15")

    assert diff == ""


def test_the_report_is_read_bare_or_inside_either_wrapper():
    bare = _report()

    assert script.unwrap(bare) is bare
    assert script.unwrap({"switchOn": True, "costReport": {"report": bare}}) is bare
    with pytest.raises(ValueError):
        script.unwrap({"switchOn": False})


def test_running_it_prints_the_proposal_and_never_edits_the_rates_file(tmp_path, capsys):
    report_file = tmp_path / "report.json"
    report_file.write_text(json.dumps({"costReport": {"report": _report()}}), encoding="utf-8")
    before = RATES.read_bytes()

    assert script.main(["--report", str(report_file), "--proposal", "--rates-file", str(RATES), "--date", "2027-01-15"]) == 0

    out = capsys.readouterr().out
    assert "Proposal only: nothing has been changed" in out and "+++ b/" in out and '+      "paisePerUnit": 66' in out
    assert RATES.read_bytes() == before


def test_the_script_has_no_way_to_write_a_file():
    source = (ROOT / "scripts/trial_cost_report.py").read_text(encoding="utf-8")

    assert not any(token in source for token in ("write_text", "write_bytes", "shutil", "os.replace", 'mode="w"'))
    assert not re.search(r"(?<![A-Za-z_.])open\(", source)
