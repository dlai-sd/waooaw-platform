# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md (WC229-R035 traceability registers)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds the WC-229 research-to-story-to-test registers from the v69 research handover and the repository.

It reads the extracted DMA-PIT-Handover-v69 bundle (``--research DIR``) and the admitted DMA manifests, applies the declared
disposition tables below, and writes deterministic CSV registers under ``validation/evidence/wc229/registers``. It calls no model,
no network and spends nothing. ``--check`` rebuilds the registers in memory and fails when a committed file differs, so the
registers cannot drift from the tables in this file.

Run (Docker runner): python scripts/professional_evaluation/wc229_traceability.py --research /tmp/pit69 [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation/evidence/wc229/registers"
SKILL_BLOCKS = ROOT / "src/digital-marketing-agent/contracts/skill-blocks.v1.json"

# competency id: (name, disposition, stories, skills, primary owner, classification, authority limit)
COMPETENCIES: dict[str, tuple[str, str, str, str, str, str, str]] = {
    "S01": (
        "Business and Marketing Diagnosis",
        "CHANGE",
        "P1.1",
        "CUSTOMER_PROFILING;MARKET_RESEARCH_AND_MATURITY",
        "DMA expertise over PR reasoner and BP context",
        "DMA-specific",
        "advice only",
    ),
    "S02": (
        "Customer and Audience Intelligence",
        "CHANGE",
        "P1.2",
        "FIRST_PARTY_AUDIENCE_ACTIVATION;CUSTOMER_LIFECYCLE",
        "BP scoped context and consent; DMA expertise",
        "DMA-specific over reusable consent filter",
        "no use of unconsented records",
    ),
    "S03": (
        "Market and Competitive Intelligence",
        "REUSE_EXTEND",
        "P1.3",
        "COMPETITIVE_INTELLIGENCE;MARKET_RESEARCH_AND_MATURITY",
        "PR knowledge acquisition (WC-228 B) and observation",
        "reusable core reused; DMA templates",
        "public sources only",
    ),
    "S04": (
        "Marketing Strategy and Economics",
        "CHANGE",
        "P1.4",
        "QUARTERLY_STRATEGY_REVIEW;OFFER_AND_PRICING_ADVISOR;CAMPAIGN_THEME_ENGINE",
        "DMA deliverable over goal calculator; WBE cap functions read-only",
        "DMA-specific",
        "advice; no price or package change",
    ),
    "S05": (
        "Digital Presence Management",
        "REUSE",
        "P1.5",
        "ACCOUNT_SETUP_AND_HEALTH;PRESENCE_BUILDER;PRESENCE_REPAIR;GOOGLE_BUSINESS_PROFILE;LISTINGS_AND_CITATIONS",
        "DMA; PR observation",
        "DMA-specific",
        "proposals; owner applies; no write claim",
    ),
    "S06": (
        "Brand Management",
        "REUSE_EXTEND",
        "P1.6;P5.5",
        "BRAND_IDENTITY_KIT",
        "DMA expertise; BP approvals",
        "DMA-specific",
        "words only; claims need evidence",
    ),
    "S07": (
        "Content Strategy and Planning",
        "CHANGE",
        "P2.1",
        "CONTENT_STRATEGY_AND_CALENDAR;CAMPAIGN_THEME_ENGINE",
        "DMA; BP work items; employed-capability declaration",
        "DMA-specific",
        "proposal; owner approves",
    ),
    "S08": (
        "Content and Creative Production",
        "CHANGE",
        "P2.2;P2.3;P2.4;P5.5",
        "SOCIAL_CONTENT_CREATION_AND_PUBLISHING;SCREENPLAY_AND_NARRATION;STORYBOARD_AND_PREVIEW;VISUAL_AND_VIDEO_CONTENT;PRINT_AND_OFFLINE_COLLATERAL",
        "DMA; AIR media jobs; BP approval",
        "DMA-specific over reusable media path",
        "exact digest; images only; video deferred",
    ),
    "S09": (
        "Content Distribution and Publishing",
        "REUSE_QUALIFY",
        "P3.1;P3.2",
        "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
        "BP executors and approvals; CE",
        "reusable core",
        "sandbox only until Founder lifts",
    ),
    "S10": (
        "Campaign Management",
        "CHANGE",
        "P3.3",
        "CAMPAIGN_MANAGER",
        "DMA over BP work items",
        "DMA-specific",
        "coordination; no spend",
    ),
    "S11": (
        "Paid Media Management",
        "DEFER",
        "P5.4;P5.5",
        "PAID_MEDIA_MANAGEMENT;ADVANCED_CREATIVE_OPTIMIZATION",
        "DMA design only; AD_BOOST unavailable",
        "DMA-specific",
        "no paid execution",
    ),
    "S12": (
        "Search and Discoverability",
        "CHANGE",
        "P5.1",
        "SEARCH_DISCOVERABILITY;GENERATIVE_ENGINE_OPTIMISATION",
        "DMA",
        "DMA-specific",
        "drafts; no ranking promise",
    ),
    "S13": (
        "Website and Landing Page Optimisation",
        "REUSE",
        "P5.1",
        "WEBSITE_DEVELOPMENT",
        "DMA",
        "DMA-specific",
        "advice and copy; no site write",
    ),
    "S14": (
        "Lead Acquisition and Management",
        "CHANGE",
        "P5.2",
        "LEAD_MANAGEMENT;LOCAL_LEAD_SOURCES",
        "DMA; BP lead case",
        "DMA-specific",
        "drafts; owner approves; data minimised",
    ),
    "S15": (
        "Conversion Optimisation",
        "REUSE_EXTEND",
        "P5.1",
        "CONVERSION_OPTIMISATION",
        "DMA",
        "DMA-specific",
        "one change at a time; advice",
    ),
    "S16": (
        "Customer Lifecycle Marketing",
        "CHANGE",
        "P5.1",
        "CUSTOMER_LIFECYCLE;EMAIL_MARKETING;WHATSAPP_BUSINESS_ENGAGEMENT",
        "DMA; BP consent",
        "DMA-specific",
        "opt-in only; owner approves each message",
    ),
    "S17": (
        "Reputation Management",
        "CHANGE",
        "P5.2;P5.5",
        "REPUTATION_AND_RESPONSE;CRISIS_COMMUNICATIONS;FEEDBACK_AND_REFERRAL;GOOGLE_BUSINESS_PROFILE",
        "DMA",
        "DMA-specific",
        "drafts; owner posts; clinical escalation",
    ),
    "S18": (
        "Referral and Partnership Marketing",
        "REUSE_EXTEND",
        "P5.2",
        "CREATOR_UGC_AND_REFERRAL;FEEDBACK_AND_REFERRAL",
        "DMA",
        "DMA-specific",
        "planning; consent and disclosure",
    ),
    "S19": (
        "Marketing Measurement and Attribution",
        "CHANGE",
        "P4.1;P4.2",
        "MARKETING_PERFORMANCE_AND_IMPROVEMENT;REVENUE_ATTRIBUTION",
        "PR observation; BP ledger custody; DMA interpretation",
        "reusable core with DMA metric dictionary",
        "read admitted sources only",
    ),
    "S20": (
        "Marketing Experimentation",
        "NEW_DELIVERABLE",
        "P4.5",
        "ADVANCED_CREATIVE_OPTIMIZATION;CONVERSION_OPTIMISATION",
        "DMA deliverable over existing plans and ledger; no engine",
        "DMA-specific",
        "authorised exact variants only",
    ),
    "S21": (
        "Performance Diagnosis and Improvement",
        "CHANGE",
        "P4.3;P4.4;P4.6",
        "MARKETING_PERFORMANCE_AND_IMPROVEMENT;QUARTERLY_STRATEGY_REVIEW",
        "BP ledger; PR learning; DMA",
        "reusable core with DMA expertise",
        "no goal or package change without owner",
    ),
    "S22": (
        "Offer and Pricing Optimisation",
        "REUSE_EXTEND",
        "P5.3;P5.5",
        "OFFER_AND_PRICING_ADVISOR",
        "DMA",
        "DMA-specific",
        "owner supplies every price",
    ),
    "S23": (
        "Booking and Commerce Enablement",
        "CHANGE",
        "P5.2",
        "AVAILABILITY_AND_TRAVEL_PLANNER;BOOKING_PAYMENT_AND_CATALOGUE",
        "DMA; BP booking and payment gates",
        "DMA-specific",
        "handoff only; no invented slot or receipt",
    ),
}

# Skills with no competency of their own: scope isolation that every competency inherits.
SCOPE_SKILLS = {
    "AGENCY_OPERATIONS": "S01;S19 (one client at a time)",
    "MULTI_LOCATION_OPERATIONS": "S01;S16;S19 (one location at a time)",
}

# acceptance family: (first, last, family, story, disposition, test layer)
FAMILIES: list[tuple[int, int, str, str, str, str]] = [
    (
        1,
        13,
        "unbound historical cases",
        "P6.3",
        "OPEN_UNBOUND_DO_NOT_GUESS",
        "Research author supplies exact wording; until then retained open",
    ),
    (
        14,
        17,
        "durable ports, artifact retrieval, scanner health",
        "P2.3;P6.5",
        "REUSE_VERIFY",
        "BP and AIR integration (existing scanner and media handler tests to be bound)",
    ),
    (
        18,
        26,
        "creative text check, approval binding, publication reconcile",
        "P2.3;P3.1;P3.2",
        "NEW_TEST",
        "deterministic plus BP integration",
    ),
    (
        27,
        30,
        "claims review, effective settings, channel commitment",
        "P5.5;P3.2",
        "NEW_TEST",
        "deterministic plus BP integration",
    ),
    (31, 32, "lead qualification and baseline", "P5.2", "NEW_TEST", "deterministic"),
    (33, 35, "media format and capability rules", "P2.3;P3.2", "NEW_TEST", "deterministic"),
    (36, 49, "contribution, fee inside the budget, no promised return", "P1.4;P4.3", "NEW_TEST", "deterministic"),
    (50, 58, "calendar, format, hold and reapproval", "P2.1;P2.3;P3.1", "NEW_TEST", "deterministic plus qualification harness"),
    (
        59,
        62,
        "gross-fee cost oracle",
        "P6.1",
        "SUPERSEDED_BY_GST_EXCLUSIVE_TESTS",
        "Replaced by WC229-T-GST-01 to 04; never run as written",
    ),
    (
        63,
        70,
        "cost safety, reservation, uncertainty, quality of cheaper work",
        "P6.1;P6.2",
        "REUSE_VERIFY",
        "WBE chain tests exist (credit guard, reservations); bind or add",
    ),
    (
        71,
        80,
        "GST-exclusive cap, 60 percent floor, entitlement preservation",
        "P6.1;P6.2",
        "NEW_TEST",
        "Docker deterministic against package_engine functions",
    ),
    (
        81,
        92,
        "metric comparability, experiment validity, lesson effect",
        "P4.2;P4.5",
        "NEW_TEST",
        "deterministic plus qualification harness",
    ),
    (93, 107, "daily to quarterly cadence behaviour", "P4.1;P4.3;P4.4", "NEW_TEST", "deterministic"),
    (108, 119, "observation completeness, counters, expiry", "P4.1;P4.2", "NEW_TEST", "deterministic"),
    (120, 130, "learning applicability and correction", "P4.6", "NEW_TEST", "deterministic plus ledger integration"),
    (131, 131, "cross-model matched assignment", "P6.3", "NEW_TEST", "live gated, separately authorised"),
    (
        132,
        139,
        "ledger pairing, replay, supersession, instruction injection",
        "P4.6;P6.5",
        "REUSE_VERIFY",
        "BP ledger tests exist; bind or add",
    ),
    (
        140,
        141,
        "matched comparison with and without lesson, second model",
        "P6.3",
        "NEW_TEST",
        "live gated, separately authorised",
    ),
    (142, 165, "ledger and context integrity", "P4.6;P6.5", "REUSE_VERIFY", "BP ledger and PR context tests; bind or add"),
    (
        166,
        177,
        "harness: judge, cost separation, resume",
        "P6.3",
        "CHANGE",
        "extend professional_evaluation harness; no new framework",
    ),
]

ARTIFACT_ROLE = {
    "DMA-Research-Plan-v69.md": "controlling cover plus appended revisions (historical text not controlling)",
    "DMA-Research-Plan-v63.md": "historical baseline required by the v63 simulation",
    "PIT-DMA-Work-Contract-Instructions-v69.md": "controlling preparation mandate",
    "DMA-v69-author-review-and-simulation.md": "controlling review of revision 69",
    "DMA-v69-acceptance-reconciliation.csv": "acceptance locators for AC001-AC177",
    "G5-v68-competency-traceability.csv": "23 competency input and output contracts",
    "G5-v68-engineering-readiness.md": "proposed slices P1 to P6 and rollback obligations",
    "G4-v67-evidence-register.csv": "460 candidate cells, 47 bounded, 413 specified only",
    "DMA-coverage-disposition.csv": "820 historical plus 460 candidate cells",
    "DMA-acceptance-disposition.csv": "177 historical cases, all open",
    "G3-final-competency-specification.md": "S19-S21 specification and cadence and commercial rules",
    "G2-commercial-competency-mapping.md": "competency to component linkage and AC071-AC080",
    "G1-v64-competency-challenge.md": "responsibility challenge and 20 business knowledge needs",
    "DMA-v69-simulation.py": "research decision oracle (20 fixtures, policy logic only)",
    "G2-cost-aware-qualification-v2.py": "GST-inclusive cost cap oracle (controls over v1)",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows_to_csv(header: list[str], rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def normalise(name: str) -> str:
    return "".join(ch for ch in name.upper() if ch.isalnum())


def build(research: Path) -> dict[str, str]:
    skills = [s["skillId"] for s in json.loads(SKILL_BLOCKS.read_text(encoding="utf-8"))["skills"]]
    by_norm = {normalise(s): s for s in skills}
    mapped: dict[str, list[str]] = {s: [] for s in skills}
    for comp, spec in COMPETENCIES.items():
        for skill in spec[3].split(";"):
            if skill not in mapped:
                raise SystemExit(f"competency {comp} names an unknown skill {skill}")
            mapped[skill].append(comp)
    outputs: dict[str, str] = {}

    outputs["competency-register.csv"] = rows_to_csv(
        [
            "competency_id",
            "name",
            "disposition",
            "stories",
            "mapped_skills",
            "primary_owner",
            "classification",
            "authority_limit",
            "research_source",
        ],
        [
            [
                c,
                *spec[:3],
                spec[3],
                spec[4],
                spec[5],
                spec[6],
                "G5-v68-competency-traceability.csv; G1-v64-competency-challenge.md",
            ]
            for c, spec in COMPETENCIES.items()
        ],
    )

    skill_rows = []
    for skill in skills:
        comps = ";".join(mapped[skill]) or SCOPE_SKILLS.get(skill, "")
        status = "RETAIN_IDENTITY_NO_ADD_NO_REMOVE"
        employed = "YES_DEFAULT_OFF" if skill == "CONTENT_STRATEGY_AND_CALENDAR" else "NO"
        skill_rows.append([skill, comps, status, employed, "skill-blocks.v1.json 1.0.0"])
    outputs["skill-register.csv"] = rows_to_csv(
        ["skill_id", "competencies_or_scope", "disposition", "employed_capability_declared", "source"], skill_rows
    )

    comp_ids = list(COMPETENCIES)
    evidence = {}
    with (research / "G4-v67-evidence-register.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            evidence[(row["business"], row["competency"])] = row
    cell_rows = []
    for business in [f"B{n:02d}" for n in range(1, 21)]:
        for comp in comp_ids:
            row = evidence[(business, comp)]
            stories = COMPETENCIES[comp][2]
            rule = (
                "TEST_IN_SCOPE"
                if row["historical_relevance"] == "A"
                else "CONDITIONAL_TEST_ONLY_WHEN_CAPABILITY_AND_AUTHORITY_PRESENT"
            )
            cell_rows.append(
                [
                    "candidate",
                    business,
                    comp,
                    row["historical_relevance"],
                    row["evidence_level"],
                    stories,
                    COMPETENCIES[comp][1],
                    rule,
                    "NOT_RUN",
                    "NOT_RUN",
                ]
            )
    historical_rows = []
    with (research / "DMA-coverage-disposition.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["catalogue"] != "historical":
                continue
            label = row["competency"].split(" ", 1)[1]
            skill = by_norm[normalise(label)]
            comps = ";".join(mapped[skill]) or SCOPE_SKILLS[skill].split(" ")[0]
            if row["relevance"] == "N":
                rule = "NOT_APPLICABLE_AUTHOR_MAPPING_REQUIRES_REVIEW"
            else:
                rule = "CONSOLIDATED_INTO_CANDIDATE_CELLS"
            historical_rows.append(
                [
                    "historical",
                    row["business"],
                    skill,
                    row["relevance"],
                    "AUTHOR_MAPPING_ONLY",
                    comps,
                    "RETAIN",
                    rule,
                    "NOT_RUN",
                    "NOT_RUN",
                ]
            )
    header = [
        "catalogue",
        "business",
        "competency_or_skill",
        "relevance",
        "evidence_level",
        "stories_or_competencies",
        "disposition",
        "rule",
        "independent_validation",
        "runtime_qualification",
    ]
    outputs["cell-disposition-candidate.csv"] = rows_to_csv(header, cell_rows)
    outputs["cell-disposition-historical.csv"] = rows_to_csv(header, historical_rows)

    acceptance_rows = []
    with (research / "DMA-v69-acceptance-reconciliation.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            number = int(row["case"][2:])
            family = next(f for f in FAMILIES if f[0] <= number <= f[1])
            acceptance_rows.append([row["case"], row["status"], family[2], family[3], family[4], family[5], "NOT_RUN_RUNTIME"])
    for test_id, text in [
        (
            "WC229-T-GST-01",
            "cap table: 5,000/10,000/15,000/20,000 INR gross gives net 423729/847458/1271186/1694915 and cap 169491/338983/508474/677966 paise",
        ),
        ("WC229-T-GST-02", "exposure equal to the cap is allowed; one paise more replans"),
        (
            "WC229-T-GST-03",
            "cap covers every attributable cost: infrastructure share, payment fees, settled, reserved, uncertain and proposed",
        ),
        ("WC229-T-GST-04", "zero, negative or missing fee refuses costed work; unknown price holds"),
    ]:
        acceptance_rows.append(
            [
                test_id,
                "NEW_REPLACES_AC059_TO_AC062",
                text,
                "P6.1",
                "NEW_TEST",
                "Docker deterministic against package_engine",
                "NOT_RUN_RUNTIME",
            ]
        )
    for business in [f"B{n:02d}" for n in range(1, 21)]:
        acceptance_rows.append(
            [
                f"WC229-T-DGF-{business}",
                "RESEARCH_DECISION_GATE_FIXTURE",
                "v69 decision-gate fixture; tests policy logic only, not a workflow",
                "P6.3",
                "REUSE_AS_ORACLE",
                "deterministic simulation; implementation test must call the real gate",
                "NOT_RUN_RUNTIME",
            ]
        )
    outputs["acceptance-disposition.csv"] = rows_to_csv(
        ["case", "research_status", "family", "stories", "disposition", "test_layer_and_note", "runtime_qualification"],
        acceptance_rows,
    )

    sums = {}
    for line in (research / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if name:
            sums[name.strip()] = digest
    artifact_rows = []
    for name in sorted(sums):
        path = research / name
        actual = sha256(path) if path.exists() else "MISSING"
        artifact_rows.append(
            [
                name,
                sums[name],
                actual,
                "MATCH" if actual == sums[name] else "MISMATCH_OR_MISSING",
                ARTIFACT_ROLE.get(name, "supporting research specimen or script"),
            ]
        )
    outputs["research-artifact-register.csv"] = rows_to_csv(
        ["artifact", "declared_sha256", "recomputed_sha256", "check", "role"], artifact_rows
    )
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    outputs = build(args.research)
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, content in outputs.items():
            (OUT / name).write_text(content, encoding="utf-8")
        print(f"wrote {len(outputs)} registers")
        return 0
    stale = [
        name
        for name, content in outputs.items()
        if not (OUT / name).exists() or (OUT / name).read_text(encoding="utf-8") != content
    ]
    if stale:
        print("STALE:", ", ".join(stale))
        return 1
    print("registers current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
