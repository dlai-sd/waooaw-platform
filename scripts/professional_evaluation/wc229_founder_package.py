# Implements: validation/evidence/wc229/wc229-founder-decision-package.md (PIE Founder decision consolidation)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds the WC-229 Founder decision crosswalk and the decision blocks of the Founder package, and checks completeness. No model, network, spend or write outside the WC-229 evidence folder.

Inputs: registers/founder-decision-register.csv (canonical decisions, hand-authored), the historical mapping below, and the committed WC-229 artifacts that carry
historical identifiers. Outputs: registers/founder-decision-crosswalk.csv and the generated region of wc229-founder-decision-package.md.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_founder_package [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

from professional_evaluation.wc229_founder_record import HEADER as RECORD_HEADER
from professional_evaluation.wc229_founder_record import INTEGRATED, RECORD, record_rows

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "validation/evidence/wc229"
REG = EV / "registers"
PACKAGE = EV / "wc229-founder-decision-package.md"
BEGIN = "<!-- BEGIN GENERATED DECISIONS -->"
END = "<!-- END GENERATED DECISIONS -->"

# (historical id, source, title, status, canonical ids, note)
CORE: list[tuple[str, str, str, str, str, str]] = [
    ("FD-1", "WC-229 contract", "Confirm WC-229 number and ROADMAP deviation", "PRIMARY", "WD-37", ""),
    ("FD-2", "WC-229 contract", "Residual research gaps and the 13 unbound cases", "PRIMARY", "WD-38", ""),
    (
        "FD-3",
        "WC-229 contract",
        "Record the 60 percent minimum margin",
        "PRIMARY",
        "WD-07",
        "Founder decision of 2026-12-26 already made; only the recording and definition remain",
    ),
    ("FD-4", "WC-229 contract", "Read-only read-back of packages, tax, rates, measured cost", "PRIMARY", "WD-39", ""),
    ("FD-5", "WC-229 contract", "Reconcile entitlements and fees with capability", "DUPLICATE", "WD-15", "Merged with FD-12"),
    ("FD-6", "WC-229 contract", "Video: choose a vendor or remove the promise", "PRIMARY", "WD-26", ""),
    ("FD-7", "WC-229 contract", "Independent reviewers and sealed set", "PRIMARY", "WD-33", ""),
    ("FD-8", "WC-229 contract", "Evaluation ceilings and admitted models", "PRIMARY", "WD-32", ""),
    ("FD-9", "WC-229 contract", "Sandbox lift, publication, deployment, activation", "PRIMARY", "WD-44", "None requested"),
    ("FD-10", "WC-229 contract", "Order against WC-228 obligations; release gates", "PRIMARY", "WD-36", ""),
    (
        "FD-11",
        "WC-229 contract",
        "Remedy for an owed entitlement (cost-exception, deferral, credit)",
        "SUPERSEDED",
        "WD-21",
        "CBA-D18 and R2-03 withdraw the cost-exception",
    ),
    ("FD-12", "WC-229 contract", "Approve the target package schedule", "PRIMARY", "WD-15", ""),
    ("FD-13", "WC-229 contract", "Retention and erasure schedule", "PRIMARY", "WD-06", ""),
    (
        "FD-14",
        "WC-229 contract",
        "Latency threshold and expertise review cadence",
        "SPLIT",
        "WD-35;WD-29",
        "Latency to WD-35, cadence to WD-29",
    ),
    ("FD-15", "WC-229 contract", "Pilot owner for evidence level L-C", "PRIMARY", "WD-34", ""),
    (
        "FD-16",
        "CBA revision 2",
        "Sizing rule, credit calibration and top-up rule",
        "SPLIT",
        "WD-10;WD-11",
        "Top-up part restated by D7 (EA M2)",
    ),
    ("FD-17", "CBA revision 2", "Tax classification and rate-change handling", "PRIMARY", "WD-17", ""),
    ("FD-18", "CBA revision 2", "Meaning of the 60 percent floor", "DUPLICATE", "WD-07", "Folded into the economic definition"),
    ("FD-19", "CBA revision 2", "C-038 against D2", "DUPLICATE", "WD-01", "Ruled by the Constitutional Analyst; one decision"),
    (
        "FD-20@CBA",
        "CBA revision 2",
        "Reachability promise and continuity reserve",
        "PRIMARY",
        "WD-18",
        "Collides in number with ADR-068 FD-20",
    ),
    (
        "FD-21@CBA",
        "CBA revision 2",
        "Delegated reallocation bounds",
        "RENAMED",
        "WD-20",
        "Renamed CFD-5 because ADR-068 FD-21 is retention",
    ),
    (
        "FD-20@ADR-068",
        "ADR-068",
        "Founder decision recorded in ADR-068 (WC-211)",
        "ALREADY_DECIDED",
        "-",
        "Accepted 2026-12-21; not re-asked",
    ),
    (
        "FD-21@ADR-068",
        "ADR-068",
        "Retention: relationship life plus 90 days; Google-derived content at most 30 days",
        "ALREADY_DECIDED",
        "WD-06",
        "Decided; only counsel confirmation remains",
    ),
    ("FR-1", "EA", "Accept the proposed ADR amendments", "PRIMARY", "WD-22", ""),
    (
        "FR-2",
        "EA",
        "D7 against a fixed top-up",
        "ALREADY_DECIDED",
        "WD-11",
        "D7 recorded in ADR-066; confirmation merged into the top-up rule",
    ),
    ("FR-3", "EA", "D6 against ceiling sizing", "DUPLICATE", "WD-13", "Merged with CFD-2"),
    ("FR-4", "EA", "C-038 and AD-014 against D2", "DUPLICATE", "WD-01", ""),
    ("FR-5", "EA", "Record 60 percent in the Procurement Ledger", "DUPLICATE", "WD-07", ""),
    ("FR-6", "EA", "Refresh and ratify the pillar register", "PRIMARY", "WD-25", "Route changed by the Constitutional Analyst"),
    ("FR-7", "EA", "Vendor ADR for video, voice and avatar", "DUPLICATE", "WD-26", "Merged with FD-6"),
    ("FR-8", "EA", "Thread Catalog Action for voice, storage, payment fee", "PRIMARY", "WD-24", ""),
    ("FR-A", "CSA", "Accept INV-13 as amended (chain model)", "DUPLICATE", "WD-22", "Part (b) of the ADR-068 amendment decision"),
    ("FR-B", "CSA", "Authorise the weighted-reserve spike", "PRIMARY", "WD-42", ""),
    (
        "FR-C",
        "CSA",
        "Accept the lesson_text location as conforming",
        "REJECTED_BY_LATER_DETERMINATION",
        "WD-27",
        "Constitutional Analyst: not conformant; corrective Work Contract instead",
    ),
    ("FR-D", "CSA", "Thread Catalog price proxy for work capacity", "DUPLICATE", "WD-23", "Typed hold-only parameter"),
    ("FR-E", "CSA", "Counsel confirmation of retention FD-21", "DUPLICATE", "WD-06", "Counsel engagement in WD-43"),
    ("CFD-1", "CBA revision 3", "Top-up rule and limit per period", "PRIMARY", "WD-11", ""),
    ("CFD-2", "CBA revision 3", "Activity-level D6 with margin-bound pool", "PRIMARY", "WD-13", ""),
    ("CFD-3", "CBA revision 3", "Thread Catalog entry for pooled capacity", "DUPLICATE", "WD-23", ""),
    ("CFD-4", "CBA revision 3", "Overrun policy", "PRIMARY", "WD-14", ""),
    (
        "CFD-5",
        "CBA revision 3",
        "Reallocation, reserve and experiment bounds",
        "PRIMARY",
        "WD-20",
        "Also corrects the CSA 20 percent text",
    ),
    ("CFD-6", "CBA revision 3", "Record the 60 percent margin", "DUPLICATE", "WD-07", ""),
    ("CFD-7", "CBA revision 3", "Expertise content programme", "PRIMARY", "WD-28", ""),
    ("CFD-8", "CBA revision 3", "Continuity floor test at the AD-022 minimum tier", "DUPLICATE", "WD-18", ""),
    ("CFR-1", "Constitutional Analyst", "Withdraw D2; conform termination to C-038", "PRIMARY", "WD-01", ""),
    (
        "CFR-2",
        "Constitutional Analyst",
        "Pace capacity release in proportion to elapsed time",
        "PRIMARY",
        "WD-04",
        "Refined to exposure-based pacing, not a rigid weekly quota",
    ),
    ("CFR-3", "Constitutional Analyst", "Type of the hold-only price proxy", "PRIMARY", "WD-23", ""),
    ("CFR-4", "Constitutional Analyst", "Unmetered urgent path for emergency advisory", "PRIMARY", "WD-19", ""),
    ("CFR-5", "Constitutional Analyst", "C-048 guard on capacity and top-up advice", "PRIMARY", "WD-12", ""),
    ("CFR-6", "Constitutional Analyst", "Record the 60 percent margin and its definition", "DUPLICATE", "WD-07", ""),
    ("CFR-7", "Constitutional Analyst", "Route for the pillar register and the ADR amendments", "SPLIT", "WD-25;WD-22", ""),
    ("CFR-8", "Constitutional Analyst", "Correct lesson-text storage", "PRIMARY", "WD-27", ""),
    ("CFR-9", "Constitutional Analyst", "Interpretive note on Art. XI and erasure", "PRIMARY", "WD-05", ""),
    ("GA-1", "Constitutional Analyst", "Record the 60 percent floor (FA-025 supersession)", "DUPLICATE", "WD-07", ""),
    ("GA-2", "Constitutional Analyst", "Withdraw D2 by Resolution", "DUPLICATE", "WD-01", ""),
    ("GA-3", "Constitutional Analyst", "Correct the refund policy", "DUPLICATE", "WD-43", "Counsel route; effect in WD-01"),
    ("GA-4", "Constitutional Analyst", "Correct lesson-text storage", "DUPLICATE", "WD-27", ""),
    ("GA-5", "Constitutional Analyst", "Ratify the pillar register as Design Principles", "DUPLICATE", "WD-25", ""),
    ("U-1", "Constitutional Analyst", "Art. XI evidence floor against erasure", "DUPLICATE", "WD-05", ""),
    ("U-2", "Constitutional Analyst", "C-051 emergency advisory for DMA", "DUPLICATE", "WD-19", ""),
    ("U-3", "Constitutional Analyst", "Hold-only proxy in the Thread Catalog", "DUPLICATE", "WD-23", ""),
    ("U-4", "Constitutional Analyst", "C-089 basis: margin or markup; GST basis; marked-up floor", "DUPLICATE", "WD-07", ""),
    ("U-5", "Constitutional Analyst", "Lawfulness of a free election to keep service", "DUPLICATE", "WD-43", "Counsel"),
    ("U-6", "Constitutional Analyst", "Existing price configurations against 60 percent", "PRIMARY", "WD-08", ""),
    ("M1", "EA", "PWU must not reach the owner", "DETERMINED_NOT_A_DECISION", "-", "C-051 law; CBA section 18.1"),
    ("M2", "EA", "Top-up must follow D7", "DUPLICATE", "WD-11", ""),
    ("M3", "EA", "D6 against ceiling sizing", "DUPLICATE", "WD-13", ""),
    ("M4", "EA", "Two automatic attempts", "DUPLICATE", "WD-13", ""),
    ("M5", "EA", "C-038 and AD-014 against D2", "DUPLICATE", "WD-01", ""),
    ("M6", "EA", "55 percent recorded against 60 percent", "DUPLICATE", "WD-07", ""),
    ("M7", "EA", "Continuity tier rule", "DUPLICATE", "WD-18", ""),
    ("M8", "EA", "ADR-073 and ADR-074 are accepted", "DETERMINED_NOT_A_DECISION", "-", "Informational"),
    (
        "CA-06",
        "CA register",
        "Pause credit redeemed or refunded at termination",
        "PRIMARY",
        "WD-02",
        "New decision arising from the Constitutional Analyst determination",
    ),
    ("CA-10", "CA register", "Top-up refund and carry-over", "DUPLICATE", "WD-02", ""),
    ("CA-24", "CA register", "Promotional prices against the floor", "PRIMARY", "WD-09", "New decision arising from C-089 text"),
    ("CA-27", "CA register", "Winner pool and credit absorption", "PRIMARY", "WD-16", ""),
    (
        "R034",
        "WC-229 ledger",
        "No permanent freeze of the skill catalogue",
        "PRIMARY",
        "WD-30",
        "Founder direction of 2026-12-27 already given; confirmation recorded",
    ),
    ("G2", "CSA", "Allocation grant path and owner balance endpoint not located", "PRIMARY", "WD-40", ""),
    ("CA-17", "CA register", "Evidence export includes lessons (unverified)", "DUPLICATE", "WD-40", ""),
    ("CA-02", "CA register", "Billing to the minute (implementation defect)", "PRIMARY", "WD-41", "Corrective Work Contract"),
]
# Findings and review items with a Founder dependency: mapped; all others are institutional answers.
FOUNDER_LINKED: dict[str, tuple[str, str]] = {
    "F03": ("WD-36", "A12 closure or written deviation"),
    "F04": ("WD-33;WD-29", "Named reviewer; cadence"),
    "F06": ("WD-36", ""),
    "F07": ("WD-36", ""),
    "F08": ("WD-33", ""),
    "F09": ("WD-26", ""),
    "F11": ("WD-44", ""),
    "F14": ("WD-44", "Platform insight scopes"),
    "F18": ("WD-34", ""),
    "F19": ("WD-15", ""),
    "F20": ("WD-07", "Revenue basis"),
    "F21": ("WD-39", ""),
    "F22": ("WD-21", ""),
    "F23": ("WD-03", ""),
    "F26": ("WD-25", ""),
    "F30": ("WD-22", ""),
    "F31": ("WD-03", ""),
    "F35": ("WD-06", ""),
    "F36": ("WD-38", ""),
    "F38": ("WD-32;WD-31", ""),
    "F39": ("WD-36", ""),
    "F40": ("WD-32", ""),
    "R2-03": ("WD-21", "No margin override"),
    "R2-06": ("WD-31", ""),
    "R2-07": ("WD-31", ""),
    "R2-08": ("WD-34", ""),
    "CBA-R04": ("WD-11", ""),
    "CBA-R06": ("WD-21", ""),
    "CBA-R07": ("WD-14;WD-10", ""),
    "CBA-2": ("WD-26;WD-15", ""),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def discovered() -> list[tuple[str, str]]:
    """Institutional identifiers found in the committed artifacts: (id, family)."""
    out: list[tuple[str, str]] = []
    out += [(f"F{n:02d}", "Independent review F01-F40") for n in range(1, 41)]
    out += [(f"R2-{n:02d}", "Independent review revision 2") for n in range(1, 9)]
    out += [(f"CBA-R{n:02d}", "Independent CBA review") for n in range(1, 9)]
    out += [(f"CBA-{n}", "CBA decision request") for n in range(1, 7)]
    out += [(f"CSA-{n}", "CSA request") for n in range(1, 9)]
    out += [(f"EA-{n}", "EA request") for n in range(1, 10)]
    ea = (EV / "wc229-ea-institutional-response.md").read_text(encoding="utf-8")
    out += [(i, "EA decision") for i in sorted(set(re.findall(r"EA-D\d\d", ea)))]
    cba = (EV / "wc229-cba-institutional-response.md").read_text(encoding="utf-8")
    out += [(i, "CBA decision") for i in sorted(set(re.findall(r"CBA-D\d\d", cba)))]
    return out


def crosswalk_rows(reg_ids: set[str]) -> list[list[str]]:
    rows: list[list[str]] = []
    for hid, src, title, status, canon, note in CORE:
        rows.append([hid, src, title, status, canon, note])
    seen = {r[0] for r in rows}
    for hid, fam in discovered():
        if hid in seen:
            continue
        if hid in FOUNDER_LINKED:
            canon, note = FOUNDER_LINKED[hid]
            rows.append([hid, fam, "Item with a Founder dependency", "DUPLICATE" if ";" not in canon else "SPLIT", canon, note])
        else:
            rows.append(
                [
                    hid,
                    fam,
                    "Institutional answer or determination",
                    "INSTITUTIONAL_ANSWERED_NOT_A_DECISION",
                    "-",
                    "Answered or determined in the cited institutional response; no Founder decision needed",
                ]
            )
    for r in rows:
        for c in r[4].split(";"):
            if c != "-" and c not in reg_ids:
                raise SystemExit(f"crosswalk maps {r[0]} to unknown {c}")
    return rows


def to_csv(header: list[str], rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def blocks(reg: list[dict[str, str]], cross: list[list[str]]) -> str:
    by_canon: dict[str, list[str]] = {}
    for xrow in cross:
        for c in xrow[4].split(";"):
            if c != "-":
                by_canon.setdefault(c, []).append(xrow[0])
    lines: list[str] = [BEGIN, ""]
    lines.append("### Decision summary")
    lines.append("")
    lines.append("| Id | Group | Title | When | Blocks final integration | Instrument |")
    lines.append("|---|---|---|---|---|---|")
    for r in reg:
        lines.append(
            f"| {r['id']} | {r['group']} | {r['title']} | {r['timing']} | {r['blocks_integration']} | {r['instrument']} |"
        )
    groups: list[str] = []
    for r in reg:
        if r["group"] not in groups:
            groups.append(r["group"])
    lines += ["", "### Decisions by timing", ""]
    lines.append("| Timing | Meaning | Decisions |")
    lines.append("|---|---|---|")
    meaning = {
        "NOW": "Can be decided now from the record",
        "NOW_PLACEHOLDER": "Can be decided now in principle; a value, period or markup treatment stays a placeholder",
        "AFTER_READBACK": "Needs the authorised commercial read-back or measurement first",
        "AFTER_COUNSEL": "Needs counsel or the tax adviser first",
        "WORK_CONTRACT_GATE": "Authorises a separate Work Contract or implementation increment",
        "GATE": "Future gate (qualification, spend, vendor, activation); not needed to close preparation",
    }
    for t, m in meaning.items():
        ids = [r["id"] for r in reg if r["timing"] == t]
        lines.append(f"| {t} | {m} | {len(ids)}: {', '.join(ids)} |")
    blocking = [r["id"] for r in reg if r["blocks_integration"] == "YES"]
    lines.append("")
    lines.append(f"**Decisions that block final specification integration ({len(blocking)}):** {', '.join(blocking)}.")
    for g in sorted(groups):
        lines += ["", f"### Group {g}", ""]
        for r in (x for x in reg if x["group"] == g):
            lines.append(f"#### {r['id']} {r['title']}")
            lines.append("")
            lines.append(f"1. **Decision required:** {r['decision_required']}")
            lines.append(f"2. **Recommendation:** {r['recommendation']}")
            lines.append(f"3. **Evidence and references:** {r['evidence']}")
            lines.append(f"4. **Alternatives and consequences:** {r['alternatives_consequences']}")
            lines.append(f"5. **Dependencies and implications:** {r['dependencies_implications']}")
            lines.append(f"6. **Governance instrument:** {r['instrument']}")
            lines.append(f"7. **Proposed Founder response:** {r['proposed_response']}")
            lines.append(
                f"8. **Timing:** {r['timing']}; blocks final integration: {r['blocks_integration']}; also blocks: {r['blocks_other']}"
            )
            lines.append(f"9. **Historical identifiers merged here:** {', '.join(by_canon.get(r['id'], [])) or 'none'}")
            lines.append("")
    lines.append(END)
    return "\n".join(lines)


def validate(reg: list[dict[str, str]], cross: list[list[str]]) -> list[str]:
    problems: list[str] = []
    ids = [r["id"] for r in reg]
    if len(ids) != len(set(ids)):
        problems.append("duplicate canonical id")
    titles = [r["title"].lower() for r in reg]
    if len(titles) != len(set(titles)):
        problems.append("duplicate canonical title")
    for r in reg:
        for k, v in r.items():
            if not v.strip():
                problems.append(f"{r['id']} empty field {k}")
    mapped = {c for row in cross for c in row[4].split(";") if c != "-"}
    for i in ids:
        if i not in mapped:
            problems.append(f"{i} has no historical identifier")
    hids = [row[0] for row in cross]
    if len(hids) != len(set(hids)):
        problems.append("duplicate historical id in crosswalk")
    required = ["FD-%d" % n for n in range(1, 20)] + ["FR-%d" % n for n in range(1, 9)] + ["FR-" + c for c in "ABCDE"]
    required += ["CFD-%d" % n for n in range(1, 9)] + ["CFR-%d" % n for n in range(1, 10)]
    for h in required:
        if h not in hids:
            problems.append(f"{h} missing from crosswalk")
    return problems


def integration_report(reg: list[dict[str, str]]) -> str:
    """Founder decision integration report: every disposition, its kind, where it is integrated and what stays open."""
    kinds = {
        "PRINCIPLE": "approved principle",
        "PRINCIPLE_PLACEHOLDER": "principle approved, value or text open",
        "SCOPE": "approved scope, execution subject to implementation authorisation",
        "DEFERRED": "deferred",
        "INVESTIGATION": "authorised read-only investigation (completed)",
        "PREPARE": "preparation approved, external step separate",
        "RESERVED": "Founder-reserved confirmed",
    }
    title = {r["id"]: r["title"] for r in reg}
    lines = [
        "# WC-229 Founder decision integration report",
        "",
        "**Status.** Preparation record. The Founder accepted all 44 canonical dispositions as recommended, with their qualifications, deferrals and coordinated implementation approach. That approval is of the dispositions below; it is **not** blanket approval of every original proposal, numerical assumption, draft instrument or future gate. **No governance instrument is issued, signed, ratified or effective.** Generated by `scripts/professional_evaluation/wc229_founder_package.py` from `registers/founder-decision-record.csv` and the register.",
        "",
        "## 1. Dispositions and where they are integrated",
        "",
        "| Id | Decision | Founder disposition | Kind | Integrated in | Open (placeholder, provisional or deferred) | Instrument status |",
        "|---|---|---|---|---|---|---|",
    ]
    for rid, (disp, typ, pending, inst) in RECORD.items():
        lines.append(f"| {rid} | {title[rid]} | {disp} | {kinds[typ]} | {INTEGRATED[rid]} | {pending} | {inst} |")
    counts: dict[str, int] = {}
    for _, typ, _, _ in RECORD.values():
        counts[typ] = counts.get(typ, 0) + 1
    lines += [
        "",
        "## 2. Counts by kind",
        "",
        "| Kind | Count |",
        "|---|---|",
    ]
    for typ, label in kinds.items():
        lines.append(f"| {label} | {counts.get(typ, 0)} |")
    lines += [
        f"| **Total** | **{len(RECORD)}** |",
        "",
        "## 3. Governance instruments (all drafts)",
        "",
        "I-1 Founder Resolution (termination and billing); I-2 Founder Action (minimum margin); I-3 interpretive note; I-4a and I-4b Founder Actions (Thread Catalog); I-5 decision record; I-6 ADR acceptances (texts for exact-text review in `wc229-adr-amendment-texts-for-review.md`); I-7 investigations (completed); I-8 counsel brief; I-9 pillar ratification; I-10 corrective Work Contract authorisations; I-11 implementation and programme authorisations; I-12 written approval of the number. Text and placeholders: `wc229-proposed-founder-instruments-consolidated.md`. An instrument with an unresolved substantive placeholder is not effective.",
        "",
        "## 4. Preserved dependencies",
        "",
        "WD-22 exact-text review; WD-07 cost-floor and markup treatment confirmation and recording; counsel placeholders (WD-02, WD-05, WD-06, WD-17, WD-43); formal ratification (WD-25); future Thread Catalog authorisations (WD-24); pricing, admission, activation, sandbox lift and deployment (WD-44); package fees and launch set (WD-15); Winner sizing (WD-16, 641 PWU is not fixed); sourcing and expenditure (WD-29, WD-32, WD-33); pilot owner (WD-34); latency threshold (WD-35). The gate register is `registers/dependency-and-gate-register.csv`.",
        "",
        "## 5. Crosswalk",
        "",
        "All 195 historical identifiers map to a canonical decision or are marked as institutional answers, duplicates, superseded, already decided, renamed or rejected: `registers/founder-decision-crosswalk.csv`.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    reg = read_csv(REG / "founder-decision-register.csv")
    cross = crosswalk_rows({r["id"] for r in reg})
    problems = validate(reg, cross)
    if problems:
        print("\n".join(problems))
        return 1
    csv_text = to_csv(["historical_id", "source", "title", "status", "canonical_ids", "note"], cross)
    record_text = to_csv(RECORD_HEADER, record_rows())
    if {r["id"] for r in reg} != set(RECORD):
        print("founder record ids differ from the register")
        return 1
    generated = blocks(reg, cross)
    text = PACKAGE.read_text(encoding="utf-8")
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    new_text = head + generated + tail
    report_text = integration_report(reg)
    report_path = EV / "wc229-founder-decision-integration-report.md"
    if args.write:
        (REG / "founder-decision-crosswalk.csv").write_text(csv_text, encoding="utf-8")
        (REG / "founder-decision-record.csv").write_text(record_text, encoding="utf-8")
        report_path.write_text(report_text, encoding="utf-8")
        PACKAGE.write_text(new_text, encoding="utf-8")
        print(f"wrote {len(reg)} decisions and {len(cross)} crosswalk rows")
        return 0
    rep_current = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
    current = (
        (REG / "founder-decision-crosswalk.csv").read_text(encoding="utf-8")
        if (REG / "founder-decision-crosswalk.csv").exists()
        else ""
    )
    rec_current = (
        (REG / "founder-decision-record.csv").read_text(encoding="utf-8")
        if (REG / "founder-decision-record.csv").exists()
        else ""
    )
    if current != csv_text or rec_current != record_text or rep_current != report_text or text != new_text:
        print("STALE")
        return 1
    print(f"current: {len(reg)} decisions, {len(cross)} crosswalk rows, no duplicates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
