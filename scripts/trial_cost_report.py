#!/usr/bin/env python3
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5, §6.8 (WC220-R068)
# Constitutional basis: C-001, C-059, C-101
"""Render the measured trial cost report and propose, never apply, a change to the spend rates.

Input is the report of billing (``GET /trial/cost-report``) or the Founder endpoint that wraps it
(``GET api/v1/founder/trial-cost-report``), saved as JSON or read from billing with --url. Output is a table, and with --proposal a
unified diff of ``src/digital-marketing-agent/contracts/trial-spend-rates.v1.json`` for the Founder to review. This script never
writes that file or any other: no rate and no tranche share changes until the Founder applies the diff or the setting himself.
A component below the minimum sample reads "too few to read" and is never proposed; its rate stays ASSUMED_PENDING_MEASUREMENT.

Docker only: scripts/run_trial_cost_report.sh --report report.json [--proposal]
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RATES_FILE = Path("src/digital-marketing-agent/contracts/trial-spend-rates.v1.json")
READABLE = "READABLE"
MEASURED = "MEASURED"
TOO_FEW_TEXT = "too few to read"


def unwrap(document: dict[str, Any]) -> dict[str, Any]:
    """The report itself, whether given bare, inside billing's answer, or inside the Founder endpoint's wrapper."""
    candidate = document
    for key in ("costReport", "report"):
        if isinstance(candidate.get(key), dict):
            candidate = candidate[key]
    if not isinstance(candidate.get("components"), list):
        raise ValueError("the input is not a measured cost report (no components)")
    return candidate


def fetch_report(url: str, window: tuple[str | None, str | None]) -> dict[str, Any]:
    query = {}
    if window[0] and window[1]:
        query = {"settled_from": window[0], "settled_to": window[1]}
    target = url.rstrip("/") + "/trial/cost-report" + ("?" + urllib.parse.urlencode(query) if query else "")
    request = urllib.request.Request(target, headers={"X-Ops-Token": os.environ.get("OPS_AUTH_TOKEN", "")})  # noqa: S310 - the Founder names the billing address
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - the Founder names the billing address
        return json.load(response)


def _cell(value: object) -> str:
    return "-" if value is None else str(value)


def render_table(report: dict[str, Any], rates: dict[str, Any] | None = None) -> str:
    """The report as a plain table: measured figures, the current rate and basis, and the proposal."""
    current = (rates or {}).get("components", {})
    header = ("component", "calls", "mean", "p50", "p90", "status", "current", "basis now", "proposed")
    rows = [header]
    for item in report["components"]:
        rated = current.get(item["component"], {})
        status = TOO_FEW_TEXT if item.get("status") != READABLE else "readable"
        rows.append(
            (
                item["component"],
                _cell(item.get("calls")),
                _cell(item.get("meanPaise")),
                _cell(item.get("p50Paise")),
                _cell(item.get("p90Paise")),
                status,
                _cell(rated.get("paisePerUnit")) if rated else "unrated",
                _cell(rated.get("basis")),
                _cell(item.get("proposedPaisePerUnit")),
            )
        )
    widths = [max(len(row[index]) for row in rows) for index in range(len(header))]
    lines = ["  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)).rstrip() for row in rows]
    lines.insert(1, "  ".join("-" * width for width in widths))
    lines.insert(0, f"{report.get('label', 'PROPOSAL_FOUNDER_REVIEWS')}: a proposal, the Founder reviews it. Paise per call.")
    lines.append(
        f"Minimum sample: {report.get('minimumSampleCalls')} settled calls per component; {report.get('settledCalls')} read in all."
    )
    shares = report.get("trancheShares", {})
    lines.append("")
    lines.append("Tranche shares (percent of the cap opened by each tranche, from where measured spend landed):")
    lines.append("  measured paise by tranche: " + json.dumps(shares.get("settledPaiseByTranche")))
    proposed = shares.get("proposedShares")
    if proposed is None:
        lines.append(f"  {TOO_FEW_TEXT}: the shares stay as set (ASSUMED_PENDING_MEASUREMENT)")
    else:
        lines.append("  proposed TRIAL_TRANCHE_SHARES=" + json.dumps(proposed, separators=(",", ":")))
    return "\n".join(lines) + "\n"


def propose_rates(report: dict[str, Any], rates: dict[str, Any], on: str) -> tuple[dict[str, Any], list[str]]:
    """A copy of the rates with each readable, already rated component replaced by its measured p90; and the reasons for the rest."""
    proposed = json.loads(json.dumps(rates))
    notes: list[str] = []
    for item in report["components"]:
        name = item["component"]
        entry = proposed.get("components", {}).get(name)
        if item.get("status") != READABLE or item.get("proposedPaisePerUnit") is None:
            notes.append(f"{name}: {TOO_FEW_TEXT}; the rate stays as it is")
        elif entry is None:
            notes.append(f"{name}: not a rated component in the rates file; not added by this script")
        elif entry.get("paisePerUnit") == item["proposedPaisePerUnit"] and entry.get("basis") == MEASURED:
            notes.append(f"{name}: already the measured value")
        else:
            entry["paisePerUnit"] = item["proposedPaisePerUnit"]
            entry["basis"] = MEASURED
            entry["source"] = f"trial cost report: measured p90 of {item['calls']} settled calls"
            entry["date"] = on
    return proposed, notes


def proposal_diff(report: dict[str, Any], rates_text: str, on: str, name: str = str(RATES_FILE)) -> tuple[str, list[str]]:
    """The unified diff the Founder reviews; empty when nothing is readable. Nothing is written."""
    proposed, notes = propose_rates(report, json.loads(rates_text), on)
    new_text = json.dumps(proposed, indent=2, ensure_ascii=False) + "\n"
    diff = "".join(difflib.unified_diff(rates_text.splitlines(True), new_text.splitlines(True), f"a/{name}", f"b/{name}"))
    return diff, notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--report", help="the report as JSON, a file path or - for standard input")
    source.add_argument("--url", help="the billing address; the ops token is read from OPS_AUTH_TOKEN")
    parser.add_argument("--from", dest="window_from", help="settled from (ISO time), with --to; --url only")
    parser.add_argument("--to", dest="window_to", help="settled to (ISO time), with --from; --url only")
    parser.add_argument("--rates-file", default=str(RATES_FILE))
    parser.add_argument("--proposal", action="store_true", help="print the diff of the rates file for the Founder to review")
    parser.add_argument("--date", default=datetime.now(timezone.utc).date().isoformat(), help="the date a measured rate is dated")
    args = parser.parse_args(argv)

    if args.url:
        document = fetch_report(args.url, (args.window_from, args.window_to))
    else:
        document = json.loads(sys.stdin.read() if args.report == "-" else Path(args.report).read_text(encoding="utf-8"))
    report = unwrap(document)
    rates_path = Path(args.rates_file)
    rates_text = rates_path.read_text(encoding="utf-8")
    sys.stdout.write(render_table(report, json.loads(rates_text)))
    if args.proposal:
        diff, notes = proposal_diff(report, rates_text, args.date, str(rates_path))
        sys.stdout.write("\n")
        for note in notes:
            sys.stdout.write(f"# {note}\n")
        sys.stdout.write(
            "# Proposal only: nothing has been changed. The Founder applies this diff, or not.\n"
            + (diff or "# no readable change to propose\n")
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
