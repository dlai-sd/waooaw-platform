# Implements: validation/evidence/wc229/wc229-strategic-implementation-plan.md (EM-1: strategic plan and requirement-level traceability, WC229-R054)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds registers/strategic-plan-traceability.csv: every WC-229, WC-230 and WC-231 story and requirement mapped to workstream, dependency layer, components,
files (inspected on main, not assumed), shared foundation, migration and rollback, acceptance cases, evidence path, blockers and closure owner. Fails if a
story or requirement of the three contracts is missing or duplicated. No model, network or spend.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_strategic_plan [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

from professional_evaluation.wc229_dependency_graph import CONTRACTS, ROW, analyse

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "validation/evidence/wc229/registers"
OUT = REG / "strategic-plan-traceability.csv"
STATUS_SOURCE = REG / "story-implementation-status.csv"
STATUS_VALUES = {
    "NOT_STARTED",
    "PARTIAL_UNVERIFIED",
    "IMPLEMENTED_UNVERIFIED",
    "SPIKE_PASSED",
    "PARTIAL_UNIT_VERIFIED",
    "IMPLEMENTED_UNIT_VERIFIED",
    "BLOCKED",
}


def implementation_status() -> dict[str, str]:
    """The only place implementation progress enters the generated register: story, status, evidence path. A story not listed is NOT_STARTED; a status outside
    the closed set is a defect, so progress cannot be claimed in words the register does not define."""
    if not STATUS_SOURCE.exists():
        return {}
    statuses: dict[str, str] = {}
    for row in csv.DictReader(STATUS_SOURCE.read_text(encoding="utf-8").splitlines()):
        if row["status"] not in STATUS_VALUES:
            raise ValueError(f"unknown implementation status {row['status']} for {row['story']}")
        statuses[row["story"]] = row["status"]
    return statuses


LEDGERS = {
    "WC-229": ROOT / "work-contracts/WC-229-requirements.yaml",
    "WC-230": ROOT / "work-contracts/WC-230-requirements.yaml",
    "WC-231": ROOT / "work-contracts/WC-231-requirements.yaml",
}

# Files inspected on main (read-only inspection at the verified baseline). "add" means a new file by convention; others are existing.
WS_FILES: dict[str, str] = {
    "WS-1": "validation/evidence/wc229/registers/*; read-only binding checks",
    "WS-2": "src/billing-engine/meter/allowance_service.py; meter/credit_guard.py; meter/reservation_sweeper.py; wallet/spend_events.py; trial/measured_costs.py; config.py; add pooled-capacity, lot and cost-event modules; tests/billing-engine/",
    "WS-3": "src/billing-engine/payment/lifecycle.py; payment/lifecycle_policy.py; payment/prorata.py; invoicing/hooks.py; invoicing/tax.py; web/app/(application)/relationships/[relationshipId]/page.tsx; tests/billing-engine/",
    "WS-4": "src/business-platform/Services/Ledger/*; Infrastructure/PayloadStoreDbContext.cs; Services/RelationshipEvidenceService.cs; Controllers/CustomerDataController.cs; infrastructure/postgres/init/99zzzzzzzz-wc231-*; tests/business-platform.Tests/",
    "WS-5": "src/professional-runtime/conversation_layer/planner.py; intelligence/{discovery,skill_planning,engagement_*,learning}.py; src/digital-marketing-agent/contracts/employed-capabilities.v1.json",
    "WS-6": "src/ai-runtime/media/*; src/digital-marketing-agent/contracts/prompt-layers/*; claims and brand-review skills",
    "WS-7": "src/business-platform publication services and ports; src/constitutional-engine/Evaluators/ArtifactBindingEvaluator.cs (invoked, not modified)",
    "WS-8": "src/business-platform calendar and campaign services; src/digital-marketing-agent calendar skills",
    "WS-9": "src/digital-marketing-agent/contracts/{skill-blocks,skill-expertise,knowledge-policy}.v1.json; contracts/prompt-layers; contracts/domain-packs; digital_marketing/*",
    "WS-10": "scripts/professional_evaluation/*; tests/professional_evaluation/*",
    "WS-X": "all workstreams",
}
COMPONENTS = {
    "WS-1": "evidence",
    "WS-2": "WBE;PR",
    "WS-3": "WBE;BP;Web",
    "WS-4": "BP;PR;CE(invoked)",
    "WS-5": "PR;DMA",
    "WS-6": "AIR;DMA",
    "WS-7": "BP;CE(invoked)",
    "WS-8": "BP;DMA",
    "WS-9": "DMA",
    "WS-10": "Evaluation",
    "WS-X": "all",
}
MIGRATION = {
    "WS-2": "additive tables behind a default-off flag; rollback switches the capability off, enforcement never switches off; no history deleted",
    "WS-3": "additive election and cause-code columns; flag wc230_lifecycle_conformance default off; fenced rollback queues operations and never re-enables the old rule",
    "WS-4": "additive wc231 migrations (99zzzzzzzz-wc231-NN); idempotent; restricted audited migration function revoked after window; rollback never reopens the consent gate or writes text back",
    "WS-5": "no schema change expected; manifest and declaration versions bump",
    "WS-6": "no schema change expected; asset digests bump",
    "WS-7": "no schema change expected",
    "WS-8": "additive state tables only if inspection requires",
    "WS-9": "no schema change; additive digest-bound assets, retired assets keep history",
    "WS-10": "none",
    "WS-1": "none",
    "WS-X": "none",
}
OWNER_FOUNDER = {"P0.3", "P2.4", "WC230-S09"}
STORY_WS = {f"WC230-S{n:02d}": "WS-3" for n in range(1, 11)} | {f"WC231-S{n:02d}": "WS-4" for n in range(1, 13)}
GATES = {
    "P6.8": "WD-42 spike authorised in this authorisation; synthetic schema copy only",
    "P6.11": "G-04-066; Starter approval blocked; no price registered",
    "P6.1": "G-04-066; P6.8 result",
    "WC230-S01": "counsel for refund period beyond pro rata (BLOCKED only that operation)",
    "WC230-S02": "counsel on the lawfulness of the continuation election; absent choice terminates",
    "WC230-S03": "counsel for the credit-claim period",
    "WC230-S07": "tax adviser for GST on refunds; processor-fee treatment",
    "WC230-S08": "counsel for the old-rule remedy",
    "WC230-S09": "counsel and Founder approval of the published text (governance evidence)",
    "WC231-S04": "G-04-069 for the consent addendum; counsel for consent wording",
    "P4.6": "WC231-S12; G-04-068",
    "P2.3": "vendor and Thread Catalog entries (WD-23, WD-24) for paid image generation; synthetic fakes only",
    "P2.4": "WD-26 vendor decision, vendor ADR, consent, counsel",
    "P2.6": "WD-26 vendor; dormant executors stay disclosed",
    "P6.3": "G-15 reviewers and sealed set; G-17 evaluation expenditure",
    "P6.10": "G-17 and G-18 before any paid or live run",
    "P1.9": "G-14 sourcing and G-15 independent review for qualification; infrastructure is buildable now",
    "P3.4": "G-04-069",
    "P1.7": "G-04-074",
    "P6.9": "G-04-074",
}


def contract_rows() -> tuple[dict[str, tuple[str, str]], list[str], dict[str, str]]:
    """Story to (contract, requirement) from the three contracts; ledger requirement ids; requirement to its story."""
    stories: dict[str, tuple[str, str]] = {}
    for contract, path in CONTRACTS.items():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = ROW.match(line)
            if m:
                req = line.split("|")[2].strip()
                stories[m.group("id")] = (contract, req)
    requirements: list[str] = []
    for path in LEDGERS.values():
        requirements += re.findall(r"requirement_id: (\S+)", path.read_text(encoding="utf-8"))
    return stories, requirements, {r: s for s, (_, r) in stories.items()}


def acceptance_by_story() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    with (REG / "csa-acceptance-traceability.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["status"].startswith(("OPEN_UNBOUND", "REPLACED")):
                continue
            for s in row["stories"].split(";"):
                out.setdefault(s.strip(), []).append(row["test_id"])
    return out


def workstream_map() -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    with (REG / "implementation-workstream-map.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            out[row["item"]] = (row["primary_workstream"], row["shared_foundations"])
    return out


def build() -> tuple[str, list[str]]:
    stories, requirements, req_story = contract_rows()
    _, layers, graph_problems = analyse()
    layer = {n: lv for lv, n, _ in layers}
    acc = acceptance_by_story()
    wmap = workstream_map()
    problems = list(graph_problems)
    if len(stories) != 69:
        problems.append(f"expected 69 stories, found {len(stories)}")
    if len(requirements) != 77 or len(set(requirements)) != 77:
        problems.append(f"expected 77 distinct requirements, found {len(requirements)}")
    buf = io.StringIO()
    progress = implementation_status()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(
        [
            "item",
            "requirement",
            "contract",
            "workstream",
            "dependency_layer",
            "components",
            "files",
            "shared_foundation",
            "migration_and_rollback",
            "acceptance_cases",
            "evidence_path",
            "blocked_by",
            "closure_owner",
            "status",
        ]
    )
    for story, (contract, req) in sorted(stories.items(), key=lambda kv: (kv[1][0], layer.get(kv[0], "9"), kv[0])):
        ws, sf = wmap.get(story, (STORY_WS.get(story, "WS-9"), ""))
        ws = STORY_WS.get(story, ws)
        cases = acc.get(story, [])
        area = contract.replace("-", "").lower()
        owner = "Founder with counsel" if story in OWNER_FOUNDER else "PIE"
        w.writerow(
            [
                story,
                req,
                contract,
                ws,
                layer.get(story, ""),
                COMPONENTS[ws],
                WS_FILES[ws],
                sf or "SF-6",
                MIGRATION[ws],
                ";".join(cases[:6]) + (f" (+{len(cases) - 6})" if len(cases) > 6 else ""),
                f"test-results/{area}/{story}/",
                GATES.get(story, "none beyond dependencies"),
                owner,
                progress.get(story, "NOT_STARTED"),
            ]
        )
    for req in requirements:
        if req not in req_story:
            w.writerow(
                [
                    req,
                    req,
                    "rule",
                    "WS-X",
                    "",
                    "all",
                    WS_FILES["WS-X"],
                    "",
                    "none",
                    "",
                    "test-results/wc229/rules/",
                    "applies to every workstream",
                    "PIE",
                    "NOT_STARTED",
                ]
            )
    return buf.getvalue(), problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text, problems = build()
    if problems:
        print("\n".join(problems))
        return 1
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print("wrote strategic plan traceability")
        return 0
    current = OUT.exists() and OUT.read_text(encoding="utf-8") == text
    print("strategic plan traceability current" if current else "STALE: strategic-plan-traceability.csv")
    return 0 if current else 1


if __name__ == "__main__":
    sys.exit(main())
