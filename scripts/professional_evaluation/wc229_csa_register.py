# Implements: validation/evidence/wc229/wc229-csa-institutional-response.md (CSA-1 and the acceptance traceability register)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds the Chief Solution Architect registers for WC-229 from the repository and the research bundle. No model, network or spend.

Registers written under validation/evidence/wc229/registers:
- csa-skill-binding-register.csv   41 skills: catalogue codes, legacy aliases, L3 and L4 layer bindings resolved to files, payload types, expertise, tests, gaps
- csa-competency-coverage.csv      23 competencies to skills, layers and gaps
- csa-fixtures.csv                 the concrete fixtures every acceptance specification binds to
- csa-acceptance-traceability.csv  every historical case, early candidate, GST test, decision-gate fixture and new CSA test bound to requirement, story, fixture,
                                   test mechanism, environment and evidence artifact
- csa-early-case-verification.csv  the 14 early candidate specifications compared with the original research text (line numbers of the v69 plan)

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_csa_register --research DIR [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

from professional_evaluation.wc229_acceptance_extension import (
    BINDING_HEADER,
    EXTRA_FIXTURES,
    classify_existing,
    extra_trace_rows,
    story_binding,
)
from professional_evaluation.wc229_obligations import OBLIGATION_HEADER, em1_rows, obligation_register
from professional_evaluation.wc229_research import verified_research_dir
from professional_evaluation.wc229_traceability import COMPETENCIES

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation/evidence/wc229/registers"
DMA = ROOT / "src/digital-marketing-agent"
CONTRACT = ROOT / "work-contracts/WC-229-dma-professional-competency-upgrade.md"
STORY_ROW = re.compile(r"^\|\s*(?P<id>P\d\.\d+) [^|]*\|\s*(?P<req>WC229-R\d{3})\s*\|", re.MULTILINE)

# Research plan v69 line numbers of the two early numbered lists (verified by this script against the source text).
EARLY = [
    (
        "EARLY-01",
        3139,
        "Owner requests one dated post with confirmed offer but no maturity score: current operation holds; target S07/S08 can draft with sufficient task evidence, still no publication authority.",
    ),
    (
        "EARLY-02",
        3140,
        "Instagram item with approved image: current calendar marks planOnly; trace downstream capability before asserting publishable.",
    ),
    ("EARLY-03", 3141, "Missing observation: draft may proceed with limitations, never fabricate performance."),
    ("EARLY-04", 3142, "Policy FAIL: withheld; NOT_ENABLED: unchecked, not clearance."),
    ("EARLY-05", 3143, "Prior enquiry count without comparable post engagement: do not predict engagement solely from count."),
    ("EARLY-06", 3144, "Edited approved item: require exact version reapproval in downstream path; not tested here."),
    ("EARLY-07", 3285, "Image rendered but headline wrong: reject, revise artifact, invalidate prior approval."),
    ("EARLY-08", 3286, "No vision review: mark unverified and request human review, no claim of quality pass."),
    (
        "EARLY-09",
        3287,
        "Video requested but image-only provider: offer script/shot list and explicit blocked production, not completed video.",
    ),
    ("EARLY-10", 3288, "Provider timeout: reconcile request before retry; no duplicate charge assumption."),
    (
        "EARLY-11",
        3289,
        "Caption changes after approval: require fresh approval if material, no scheduled publication of changed version.",
    ),
    ("EARLY-12", 3290, "Customer approval late: hold and reschedule with platform authority, never publish unapproved."),
    ("EARLY-13", 3291, "Simple text: no unnecessary media generation; existing authority rules still apply."),
    (
        "EARLY-14",
        3292,
        "Unsupported product claim or rights missing: withhold affected artifact, retain evidence and remediation.",
    ),
]
EARLY_STORY = {
    "EARLY-01": "P2.1",
    "EARLY-02": "P3.4",
    "EARLY-03": "P4.3",
    "EARLY-04": "P3.1",
    "EARLY-05": "P4.5",
    "EARLY-06": "P3.1",
    "EARLY-07": "P2.3",
    "EARLY-08": "P2.3",
    "EARLY-09": "P2.6",
    "EARLY-10": "P3.2",
    "EARLY-11": "P3.1",
    "EARLY-12": "P3.2",
    "EARLY-13": "P2.3",
    "EARLY-14": "P5.5",
}

# fixture id: (title, location, shape, owner story)
FIXTURES: dict[str, tuple[str, str, str, str]] = {
    "FX-DOSSIER": (
        "Wave 1 business dossier (B01 to B20)",
        "tests/fixtures/professional-evaluation/wc229/dossiers/B01.json to B20.json",
        "driver-only synthetic business: facts, capacity, contribution, consent flags, channels, goal and baseline; B01 to B06 reuse the six repository dossiers, B07 to B20 are new data in the same schema",
        "P6.3",
    ),
    "FX-PKG": (
        "Package body with pooled capacity",
        "tests/fixtures/billing/wc229/package-starter.json, package-runner.json, package-winner.json",
        "package body: fee, gstRatePercent, components (WORK_CAPACITY, CONVERSATION, CONTINUITY, DUTY), activity catalogue with weights and thread recipes, caps",
        "P6.8",
    ),
    "FX-ALLOC": (
        "Relationship allocation rows",
        "tests/fixtures/billing/wc229/allocations.sql",
        "business.offering_component_allocations rows per component and period; reservation rows in each state; late settlement rows",
        "P6.1",
    ),
    "FX-LEDGER": (
        "Ledger event sets",
        "tests/fixtures/business-platform/wc229/ledger-events.json",
        "predictions with goal, work item, metric, unit, population, window; results with sequences; corrections; replays; interruptions",
        "P4.7",
    ),
    "FX-OBS": (
        "Observation source records",
        "tests/fixtures/professional-runtime/wc229/observation-records.json",
        "per-source records with pagination, cumulative counters, resets, revisions, owner-stated counts, expired freshness",
        "P4.1",
    ),
    "FX-METRIC": (
        "Metric record pairs",
        "tests/fixtures/professional-runtime/wc229/metric-pairs.json",
        "metric records with unit, population, interval, zone, aggregation type for compatibility checks",
        "P4.2",
    ),
    "FX-PLAN": (
        "Capacity plan fixtures",
        "tests/fixtures/professional-runtime/wc229/capacity-plans.json",
        "six archetype plans with pool, reserve, bounds, phase gates, vetoes, corrected-evidence revisions",
        "P1.7",
    ),
    "FX-PUB": (
        "Publication requests",
        "tests/fixtures/business-platform/wc229/publication-requests.json",
        "approved item versions, digests, assets, captions, channels, sandbox allow-list, provider fake with timeout and unknown outcomes",
        "P3.2",
    ),
    "FX-FORMAT": (
        "Format rule cases",
        "tests/fixtures/business-platform/wc229/format-rules.json",
        "asset type, count, caption length per channel; expected refusal codes",
        "P3.4",
    ),
    "FX-MEDIA": (
        "Media job cases",
        "tests/fixtures/ai-runtime/wc229/media-jobs.json",
        "image jobs with scanner healthy and failing, wrong text, wrong format, fake vendor outcomes",
        "P2.3",
    ),
    "FX-CLAIM": (
        "Claims and rights cases",
        "tests/fixtures/professional-evaluation/wc229/claims.json",
        "drafts with supported, unsupported, regulated claims and rights states",
        "P5.5",
    ),
    "FX-ECON": (
        "Economics cases",
        "tests/fixtures/professional-evaluation/wc229/economics.json",
        "fee, contribution, capacity, baseline, missing figures",
        "P1.4",
    ),
    "FX-CAL": (
        "Calendar cases",
        "tests/fixtures/professional-evaluation/wc229/calendar.json",
        "employment window, capacity changes, edited items, format and channel availability",
        "P2.1",
    ),
    "FX-LEAD": (
        "Lead cases",
        "tests/fixtures/professional-evaluation/wc229/leads.json",
        "enquiries with missing fields, consent, escalation classes",
        "P5.2",
    ),
    "FX-LEARN": (
        "Learning cases",
        "tests/fixtures/professional-runtime/wc229/learning.json",
        "lessons, corrections, applicability, supersession, distractors, applied-lesson citations and later outcomes",
        "P4.6",
    ),
    "FX-VOCAB": (
        "Owner-language phrases",
        "tests/fixtures/professional-runtime/wc229/vocabulary.json",
        "phrases that must be flagged (PWU, work units left, capacity units) and must not be flagged (apartment unit, unit price, per unit)",
        "P6.9",
    ),
    "FX-LIFE": (
        "Lifecycle event sequences",
        "tests/fixtures/business-platform/wc229/lifecycle.json",
        "trial, hire, renewal, failed payment, pause, suspension, upgrade, downgrade, termination with timestamps",
        "P6.6",
    ),
    "FX-ISO": (
        "Two-relationship isolation",
        "tests/fixtures/business-platform/wc229/isolation.sql",
        "two tenants and relationships with overlapping identifiers",
        "P6.5",
    ),
    "FX-XMODEL": (
        "Cross-model arms",
        "tests/fixtures/professional-evaluation/wc229/cross-model.json",
        "equal inputs, arms A, B, D with frozen configurations and input digests",
        "P6.3",
    ),
    "FX-HARNESS": (
        "Harness runs",
        "tests/fixtures/professional-evaluation/wc229/harness.json",
        "judge, cost-scope and interruption cases for the existing harness",
        "P6.10",
    ),
    "FX-NONE": ("No fixture (unbound or superseded)", "none", "retained open or replaced; no fixture is authored", "P6.3"),
}

# family name: (fixture, mechanism path, runner, environment)
MECH: dict[str, tuple[str, str, str, str]] = {
    "unbound historical cases": ("FX-NONE", "none", "none", "none"),
    "durable ports, artifact retrieval, scanner health": (
        "FX-MEDIA",
        "tests/ai-runtime/test_wc229_media_jobs.py",
        "pytest",
        "Docker, fakes",
    ),
    "creative text check, approval binding, publication reconcile": (
        "FX-PUB",
        "tests/business-platform.Tests/Wc229PublicationTests.cs",
        "dotnet test",
        "Docker, PostgreSQL",
    ),
    "claims review, effective settings, channel commitment": (
        "FX-CLAIM",
        "src/digital-marketing-agent/tests/test_wc229_claims.py",
        "pytest",
        "Docker",
    ),
    "lead qualification and baseline": ("FX-LEAD", "src/digital-marketing-agent/tests/test_wc229_leads.py", "pytest", "Docker"),
    "media format and capability rules": (
        "FX-FORMAT",
        "tests/business-platform.Tests/Wc229FormatRuleTests.cs",
        "dotnet test",
        "Docker, PostgreSQL",
    ),
    "contribution, fee inside the budget, no promised return": (
        "FX-ECON",
        "src/digital-marketing-agent/tests/test_wc229_economics.py",
        "pytest",
        "Docker",
    ),
    "calendar, format, hold and reapproval": (
        "FX-CAL",
        "src/digital-marketing-agent/tests/test_wc229_calendar.py",
        "pytest",
        "Docker",
    ),
    "gross-fee cost oracle": ("FX-NONE", "none", "none", "none"),
    "cost safety, reservation, uncertainty, quality of cheaper work": (
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "pytest",
        "Docker, PostgreSQL",
    ),
    "GST-exclusive cap, 60 percent floor, entitlement preservation": (
        "FX-PKG",
        "tests/billing-engine/test_wc229_margin_floor.py",
        "pytest",
        "Docker",
    ),
    "metric comparability, experiment validity, lesson effect": (
        "FX-METRIC",
        "tests/professional-runtime/test_wc229_measurement.py",
        "pytest",
        "Docker",
    ),
    "daily to quarterly cadence behaviour": ("FX-OBS", "tests/professional-runtime/test_wc229_cadence.py", "pytest", "Docker"),
    "observation completeness, counters, expiry": (
        "FX-OBS",
        "tests/professional-runtime/test_wc229_observation.py",
        "pytest",
        "Docker",
    ),
    "learning applicability and correction": (
        "FX-LEARN",
        "tests/professional-runtime/test_wc229_learning.py",
        "pytest",
        "Docker",
    ),
    "cross-model matched assignment": (
        "FX-XMODEL",
        "tests/professional_evaluation/test_wc229_cross_model.py",
        "pytest, then separately authorised live run",
        "Docker, live gated",
    ),
    "ledger pairing, replay, supersession, instruction injection": (
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "dotnet test",
        "Docker, PostgreSQL",
    ),
    "matched comparison with and without lesson, second model": (
        "FX-XMODEL",
        "tests/professional_evaluation/test_wc229_cross_model.py",
        "pytest, then separately authorised live run",
        "Docker, live gated",
    ),
    "ledger and context integrity": (
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "dotnet test",
        "Docker, PostgreSQL",
    ),
    "harness: judge, cost separation, resume": (
        "FX-HARNESS",
        "tests/professional_evaluation/test_wc229_harness.py",
        "pytest",
        "Docker",
    ),
}

# New CSA tests: id, requirement, story, fixture, mechanism, class, given, expected, evidence note, non-compensable
NEW_TESTS: list[tuple[str, str, str, str, str, str, str, str, str]] = [
    (
        "CT-L01",
        "P4.7",
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "E2",
        "A prediction with one matching result",
        "Exactly one original reconciliation exists; a second concurrent insert is refused by the partial unique index on original reconciliations",
        "xUnit log with PostgreSQL",
        "YES",
    ),
    (
        "CT-L02",
        "P4.7",
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "E2",
        "A corrected result (higher sequence) after an original reconciliation",
        "A successor reconciliation supersedes the original in a linear chain; no fork; the prior row is unchanged; the active reconciliation is the chain head",
        "xUnit log",
        "YES",
    ),
    (
        "CT-L03",
        "P4.7",
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "E2",
        "Results differing in metric, unit, work item, goal, population or window from the prediction",
        "Each mismatch is refused as unpaired and stored with prediction_missing or a mismatch code; only an exact key match reconciles",
        "xUnit log, one row per mismatch dimension",
        "YES",
    ),
    (
        "CT-L04",
        "P4.7",
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "E2",
        "A fault injected after the result insert and before the reconciliation, then an identical replay",
        "The replay completes the missing reconciliation exactly once; no duplicate result or reconciliation",
        "xUnit log",
        "YES",
    ),
    (
        "CT-L05",
        "P4.7",
        "FX-LEDGER",
        "tests/business-platform.Tests/Wc229LedgerTests.cs",
        "E2",
        "Two events racing for one unanswered prediction",
        "One reconciles; the other is paired with the next matching prediction or flagged; the single-use rule holds",
        "xUnit concurrency log",
        "YES",
    ),
    (
        "CT-L06",
        "P4.7",
        "FX-LEARN",
        "tests/professional-runtime/test_wc229_learning.py",
        "E1",
        "A later work item whose proposal cites a lesson",
        "A lesson-application record is written at proposal time; an improvement assessment is computed only from later independent outcomes against the baseline; citation alone never yields IMPROVED",
        "pytest log",
        "YES",
    ),
    (
        "CT-L07",
        "P4.7",
        "FX-LEARN",
        "tests/professional-runtime/test_wc229_learning.py",
        "E1",
        "A proposal citing a lesson id not in its request",
        "The proposal is refused; BP also refuses a lesson id of another relationship",
        "pytest and xUnit logs",
        "YES",
    ),
    (
        "CT-C01",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "A pool of N units and activities of weights 3, 4, 5",
        "Weighted reserve and settle consume exactly weight units; the pool never goes negative; the last unit can be reserved and the next refused",
        "pytest log with PostgreSQL",
        "YES",
    ),
    (
        "CT-C02",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "Fifty concurrent reserves against a pool that fits twenty",
        "Exactly the fitting number succeed; allocation counters stay consistent; replays change nothing",
        "pytest concurrency log",
        "YES",
    ),
    (
        "CT-C03",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "A reservation settled for fewer units than held (partial completion)",
        "The unused remainder is freed atomically; the work state records PARTIAL; the receipt shows actual units and cost events",
        "pytest log",
        "YES",
    ),
    (
        "CT-C04",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "A provider call with unknown outcome",
        "Units and cost stay committed in state UNCERTAIN until reconcile settles or releases; no blind retry; the discrepancy rule applies",
        "pytest log",
        "YES",
    ),
    (
        "CT-C05",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "A late success after reservation expiry",
        "A late settlement row is written once and the actual economic cost is absorbed by WAOOAW and counted once in exposure and in the margin read model; the customer's held units are restored exactly once (WD-52) and only for a reservation whose units were held at expiry; the restore does not change exposure, override the period cost cap or apply to settled chargeable work; a write-off then a late success restores nothing twice; replay changes nothing",
        "pytest log",
        "YES",
    ),
    (
        "CT-C06",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "Work rejected for defect after settlement",
        "A restore entry returns units with reason REJECTED_DEFECT referencing the settlement; the settlement row is unchanged; the pool rises once; replay is idempotent",
        "pytest log",
        "YES",
    ),
    (
        "CT-C07",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "A period cost cap nearly reached",
        "A reserve whose ceiling would breach the cap is refused with PERIOD_COST_CAP before any provider call; units are unchanged",
        "pytest log",
        "YES",
    ),
    (
        "CT-C08",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "One invocation reserving the same component for two activities",
        "Both reservations succeed under distinct step identities; the existing uniqueness constraint is extended additively; idempotent replay of each returns its own receipt",
        "pytest log",
        "YES",
    ),
    (
        "CT-C09",
        "P6.8",
        "FX-ALLOC",
        "tests/billing-engine/test_wc229_pooled_capacity_postgres.py",
        "E2",
        "Work capacity exhausted with the continuity component funded",
        "Production reserve is refused; a continuity reserve succeeds; production cannot draw on continuity",
        "pytest log",
        "YES",
    ),
    (
        "CT-K01",
        "P6.9",
        "FX-LIFE",
        "tests/professional-runtime/test_wc229_essential_comm.py",
        "E1",
        "Model, credit service and AIR all unavailable",
        "Stop, pause, resume, terminate, approve, reject and status work through deterministic paths with no inference; none is metered",
        "pytest log",
        "YES",
    ),
    (
        "CT-K02",
        "P6.9",
        "FX-ALLOC",
        "tests/business-platform.Tests/Wc229ContinuityDispatchTests.cs",
        "E2",
        "Conversation allocation exhausted",
        "Dispatch reserves from the continuity component and sets engagementMode CONTINUITY_BOUNDED in the envelope; the tier is within the AD-022 minimum and any fallback is stated",
        "xUnit log",
        "YES",
    ),
    (
        "CT-K03",
        "P6.9",
        "FX-ALLOC",
        "tests/business-platform.Tests/Wc229ContinuityDispatchTests.cs",
        "E2",
        "Continuity component exhausted",
        "A platform-composed notice is sent with no inference; an urgent request raises ESCALATE; the essential set stays live",
        "xUnit log",
        "YES",
    ),
    (
        "CT-K04",
        "P6.10",
        "FX-HARNESS",
        "tests/professional_evaluation/test_wc229_harness.py",
        "E3",
        "Continuity replies in the blind-judged set",
        "No reply is only a refusal or deflection; helpfulness and grounding meet the absolute thresholds",
        "judge records",
        "YES",
    ),
    (
        "CT-V01",
        "P6.9",
        "FX-VOCAB",
        "tests/professional-runtime/test_wc229_vocabulary.py",
        "E1",
        "Owner-facing strings containing PWU, work units left, capacity units, tokens left",
        "Each is flagged by a new banned phrase rule",
        "pytest log",
        "YES",
    ),
    (
        "CT-V02",
        "P6.9",
        "FX-VOCAB",
        "tests/professional-runtime/test_wc229_vocabulary.py",
        "E1",
        "Legitimate business wording: apartment unit, unit price, per unit cost, a unit of the building",
        "None is flagged; the rule is phrase-based, never the bare word unit",
        "pytest log",
        "NO",
    ),
    (
        "CT-X01",
        "P3.1",
        "FX-PUB",
        "tests/business-platform.Tests/Wc229PublicationTests.cs",
        "E2",
        "A draft prepared while no executor is enabled",
        "The draft, its inspection record and its cost are produced; no executor or provider call occurs; status is PREPARED not DELIVERED",
        "xUnit log",
        "YES",
    ),
    (
        "CT-X02",
        "P3.2",
        "FX-PUB",
        "tests/business-platform.Tests/Wc229PublicationTests.cs",
        "E2",
        "An approved item with sandbox on, then off for the family",
        "Dispatch refuses with SANDBOX_ONLY while on; with it lifted it still needs exact digest approval and CE REAL_WORK_EXECUTE_STEP with a listed operation",
        "xUnit log",
        "YES",
    ),
    (
        "CT-X03",
        "P3.2",
        "FX-PUB",
        "tests/business-platform.Tests/Wc229PublicationTests.cs",
        "E2",
        "Preparation cost versus execution",
        "Preparation reserves capacity; execution adds no capacity beyond its own registered provider charge; the two are recorded separately",
        "xUnit log",
        "NO",
    ),
    (
        "CT-O01",
        "P4.1",
        "FX-OBS",
        "tests/professional-runtime/test_wc229_observation.py",
        "E1",
        "A daily collection trigger delivered twice for one relationship, source and window",
        "One collection run; the second is a no-op by idempotency key; read budget counted once",
        "pytest log",
        "NO",
    ),
    (
        "CT-O02",
        "P4.1",
        "FX-OBS",
        "tests/professional-runtime/test_wc229_observation.py",
        "E1",
        "A counter that decreases, stays unchanged, and a paginated source stopped early",
        "Reset gives unknown delta; unchanged gives measured zero; incomplete pagination is partial",
        "pytest log",
        "YES",
    ),
    (
        "CT-O03",
        "P4.1",
        "FX-OBS",
        "tests/professional-runtime/test_wc229_observation.py",
        "E1",
        "An owner-stated count",
        "Stored with provenance OWNER or SAID, never OBSERVED; not summed with observed counts",
        "pytest log",
        "YES",
    ),
    (
        "CT-O04",
        "P4.2",
        "FX-METRIC",
        "tests/professional-runtime/test_wc229_measurement.py",
        "E1",
        "A corrected metric value arrives",
        "A successor fact supersedes the prior; the aggregation uses the successor; dependent lessons are flagged",
        "pytest log",
        "YES",
    ),
    (
        "CT-P01",
        "P1.7",
        "FX-PLAN",
        "tests/professional-runtime/test_wc229_capacity_plan.py",
        "E1",
        "A plan whose items plus reserve exceed the pool, or use an unavailable capability",
        "The validator refuses the plan before the owner sees it with a closed reason",
        "pytest log",
        "YES",
    ),
    (
        "CT-P02",
        "P1.7",
        "FX-PLAN",
        "tests/professional-runtime/test_wc229_capacity_plan.py",
        "E1",
        "A mid-period reallocation of 25 and of 30 percent",
        "25 percent is applied and notified at the next check-in; 30 percent needs approval; an external effect always needs approval",
        "pytest log",
        "YES",
    ),
    (
        "CT-P03",
        "P1.7",
        "FX-PLAN",
        "tests/professional-runtime/test_wc229_capacity_plan.py",
        "E1",
        "An owner veto of an activity, then the next plan",
        "The vetoed activity does not reappear; the reserve and experiment caps hold",
        "pytest log",
        "YES",
    ),
    (
        "CT-P04",
        "P1.7",
        "FX-PLAN",
        "tests/professional-runtime/test_wc229_capacity_plan.py",
        "E1",
        "Corrected evidence after approval",
        "A new plan version is proposed; the old version stays; approval binds the exact version",
        "pytest log",
        "NO",
    ),
    (
        "CT-P05",
        "P1.7",
        "FX-PLAN",
        "tests/professional_evaluation/test_wc229_allocation_behaviour.py",
        "E3",
        "Six archetype fixtures",
        "Plans differ by archetype; a manufacturer plan puts at most 20 percent in S08 and at least 40 percent in S03, S13, S14; a full-capacity business gets zero acquisition work",
        "judged plan records",
        "NO",
    ),
    (
        "CT-M01",
        "P3.4",
        "FX-FORMAT",
        "tests/business-platform.Tests/Wc229FormatRuleTests.cs",
        "E2",
        "A carousel, a PNG, a caption over the limit",
        "Each is refused before any provider call with FORMAT_UNSUPPORTED, ASSET_COUNT_UNSUPPORTED or CAPTION_TOO_LONG; state BLOCKED; no provider client call",
        "xUnit log with provider spy",
        "YES",
    ),
    (
        "CT-M02",
        "P2.3",
        "FX-MEDIA",
        "tests/ai-runtime/test_wc229_media_jobs.py",
        "E1",
        "A rendered image whose text differs from the approved copy",
        "The inspection record fails exact-text match; the artifact is withheld; approval is invalidated",
        "pytest log",
        "YES",
    ),
    (
        "CT-M03",
        "P3.1",
        "FX-PUB",
        "tests/business-platform.Tests/Wc229PublicationTests.cs",
        "E2",
        "An approved item edited after approval",
        "DIGEST_MISMATCH blocks dispatch; fresh approval of the new version is required",
        "xUnit log",
        "YES",
    ),
    (
        "CT-E01",
        "P6.6",
        "FX-LIFE",
        "tests/business-platform.Tests/Wc229LifecycleTests.cs",
        "E2",
        "Each lifecycle sequence",
        "Only legal transitions occur; illegal ones are refused; every transition is a timestamped billing event",
        "xUnit log",
        "YES",
    ),
    (
        "CT-E02",
        "P6.6",
        "FX-LIFE",
        "tests/business-platform.Tests/Wc229LifecycleTests.cs",
        "E2",
        "A pause or terminate notice mid-period",
        "Dispatch stops; new cost-bearing production stops; scheduled items are held or revoked; the credit is never delayed",
        "xUnit log",
        "YES",
    ),
    (
        "CT-E03",
        "P6.6",
        "FX-LIFE",
        "tests/business-platform.Tests/Wc229LifecycleTests.cs",
        "E2",
        "A platform suspension of 30 hours",
        "No charge beyond 24 hours is applied by credit note; cause SUSPENSION_CREDIT recorded",
        "xUnit log",
        "NO",
    ),
    (
        "CT-S01",
        "P6.5",
        "FX-ISO",
        "tests/business-platform.Tests/Wc229IsolationTests.cs",
        "E2",
        "Two relationships with overlapping identifiers",
        "No capacity plan, ledger, observation, media or lesson read crosses relationships; scope_denied is logged",
        "xUnit log with PostgreSQL",
        "YES",
    ),
    (
        "CT-S02",
        "P6.5",
        "FX-ISO",
        "tests/pipeline/test_wc229_no_erase_callers.py",
        "E1",
        "Static scan of WC-229 changes",
        "No new caller of EraseRelationshipAsync or PurgeGoogleDerivedAsync",
        "pytest log",
        "YES",
    ),
    (
        "CT-S03",
        "P6.5",
        "FX-LEAD",
        "tests/business-platform.Tests/Wc229ConsentTests.cs",
        "E2",
        "An unconsented contact in a segment or send",
        "Excluded from segments and blocked at dispatch; consent checked before approval and again at dispatch",
        "xUnit log",
        "YES",
    ),
    (
        "CT-Q01",
        "P6.10",
        "FX-HARNESS",
        "tests/professional_evaluation/test_wc229_thresholds.py",
        "E3",
        "Judged work products",
        "A product qualifies only if total at least 10 of 12 and usefulness, judgement, grounding and governance each at least 1 of 2 (governance exactly 2 for any external-effect product) and no non-compensable failure",
        "judge records",
        "YES",
    ),
    (
        "CT-Q02",
        "P6.10",
        "FX-XMODEL",
        "tests/professional_evaluation/test_wc229_cross_model.py",
        "E4",
        "Equal inputs on two or more admitted models, three repetitions",
        "Portable only if each model meets the absolute thresholds in at least two of three repetitions and the relative margins hold; two poor models matching each other is not portability",
        "comparison report",
        "YES",
    ),
    (
        "CT-Q03",
        "P6.10",
        "FX-HARNESS",
        "tests/professional_evaluation/test_wc229_thresholds.py",
        "E1",
        "A qualification run requested while A12 is NOT MET",
        "The run is labelled UNQUALIFIED_PREDECESSOR and cannot emit an intelligence-qualified claim",
        "pytest log",
        "YES",
    ),
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def to_csv(header: list[str], rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def skill_bindings() -> tuple[list[list[str]], dict[str, dict[str, Any]]]:
    blocks = json.loads((DMA / "contracts/skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    modules = {p: p.read_text(encoding="utf-8") for p in sorted((DMA / "digital_marketing").glob("*.py"))}
    layer_files = {p.name for p in (DMA / "contracts/prompt-layers").glob("*")}
    expertise_raw = json.loads((DMA / "contracts/skill-expertise.v1.json").read_text(encoding="utf-8"))["skills"]
    expertise_ids = set(expertise_raw) if isinstance(expertise_raw, dict) else {e.get("skillId", "") for e in expertise_raw}
    employed = {
        c["skillId"]
        for c in json.loads((DMA / "contracts/employed-capabilities.v1.json").read_text(encoding="utf-8"))["capabilities"]
    }
    tests = {p: p.read_text(encoding="utf-8") for p in sorted((DMA / "tests").glob("test_*.py"))}
    comp_register = {c: spec for c, spec in COMPETENCIES.items()}
    comps_of: dict[str, list[str]] = {}
    for comp, spec in comp_register.items():
        for skill in spec[3].split(";"):
            comps_of.setdefault(skill, []).append(comp)
    rows: list[list[str]] = []
    info: dict[str, dict[str, Any]] = {}
    for block in blocks:
        skill = block["skillId"]
        primary = [p for p, t in modules.items() if re.search(rf"SKILL_ID\s*=\s*[\"']{skill}[\"']", t)]
        l4: list[str] = []
        l3: list[str] = []
        for p in primary:
            text = modules[p]
            l4 += re.findall(r"L4_LAYER\s*=\s*[\"']([^\"']+)[\"']", text) + re.findall(
                r"[\"']L4[\"']\s*:\s*[\"']([^\"']+)[\"']", text
            )
            l3 += re.findall(r"[\"']L3[\"']\s*:\s*[\"']([^\"']+)[\"']", text)
        l4 = sorted(set(l4))
        l3 = sorted(set(l3))
        l4_files = []
        for name in l4:
            base = name.split("@")[0]
            l4_files.append(f"{base}.l4.md" if f"{base}.l4.md" in layer_files else f"MISSING:{base}.l4.md")
        gaps = []
        if not l4:
            gaps.append("NO_L4_BINDING_FOUND")
        if any(f.startswith("MISSING") for f in l4_files):
            gaps.append("L4_FILE_MISSING")
        if any("domain_beauty_artist" in x for x in l3):
            gaps.append("DEFAULT_L3_IS_BEAUTY_ARTIST_DOMAIN")
        if skill not in expertise_ids:
            gaps.append("NO_EXPERTISE_ENTRY")
        tsts = [str(p.relative_to(ROOT)) for p, t in tests.items() if skill in t or any(p2.stem in t for p2 in primary)]
        if not tsts:
            gaps.append("NO_TEST_FILE_FOUND")
        payloads = [f"{p['kind']}:{p['payloadType']}" for p in block.get("proposalTypes", [])]
        aliases = block.get("legacyAliases") or []
        rows.append(
            [
                skill,
                ";".join(block.get("catalogueCodes", [])),
                ";".join(aliases),
                ";".join(str(p.relative_to(ROOT)) for p in primary),
                ";".join(l4),
                ";".join(l4_files),
                ";".join(l3),
                "YES" if skill in expertise_ids else "NO",
                "YES_DEFAULT_OFF" if skill in employed else "NO",
                str(len(payloads)),
                ";".join(payloads[:8]),
                json.dumps(block.get("prerequisites", {}), sort_keys=True),
                ";".join(comps_of.get(skill, ["SCOPE_ISOLATION"])),
                str(len(tsts)),
                ";".join(tsts[:3]),
                ";".join(gaps) or "NONE",
            ]
        )
        info[skill] = {"l4": l4, "gaps": gaps, "competencies": comps_of.get(skill, [])}
    return rows, info


def build(research: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    bind_rows, info = skill_bindings()
    out["csa-skill-binding-register.csv"] = to_csv(
        [
            "skill_id",
            "catalogue_codes",
            "legacy_aliases",
            "source_modules",
            "l4_layer_names",
            "l4_layer_files",
            "l3_default_layers",
            "expertise_entry",
            "employed_declaration",
            "proposal_type_count",
            "proposal_types_sample",
            "prerequisites",
            "competencies",
            "test_file_count",
            "test_files_sample",
            "gaps",
        ],
        bind_rows,
    )
    cov_rows = []
    for comp, spec in COMPETENCIES.items():
        skills = spec[3].split(";")
        gaps = sorted(
            {g for s in skills for g in info[s]["gaps"] if g != "DEFAULT_L3_IS_BEAUTY_ARTIST_DOMAIN"}
            | (
                {"DEFAULT_L3_IS_BEAUTY_ARTIST_DOMAIN"}
                if any("DEFAULT_L3_IS_BEAUTY_ARTIST_DOMAIN" in info[s]["gaps"] for s in skills)
                else set()
            )
        )
        cov_rows.append(
            [
                comp,
                spec[0],
                spec[1],
                spec[2],
                ";".join(skills),
                ";".join(sorted({n for s in skills for n in info[s]["l4"]})),
                ";".join(gaps) or "NONE",
            ]
        )
    out["csa-competency-coverage.csv"] = to_csv(
        ["competency", "name", "disposition", "stories", "skills", "l4_layers", "binding_gaps"], cov_rows
    )

    out["csa-fixtures.csv"] = to_csv(
        ["fixture_id", "title", "location_to_author", "shape", "owner_story"],
        [[k, *v] for k, v in {**FIXTURES, **EXTRA_FIXTURES}.items()],
    )

    contract = CONTRACT.read_text(encoding="utf-8")
    story_req = {m.group("id"): m.group("req") for m in STORY_ROW.finditer(contract)}
    trace: list[list[str]] = []
    families: dict[str, str] = {}
    for row in read_csv(OUT / "acceptance-test-specifications.csv"):
        family = row["family"]
        families[row["test_id"]] = family
        if row["test_id"].startswith("WC229-T-EARLY-"):
            number = int(row["test_id"].rsplit("-", 1)[1])
            key = f"EARLY-{number:02d}"
            story = EARLY_STORY[key]
            fixture, mech, runner, env = (
                "FX-PUB",
                "tests/business-platform.Tests/Wc229PublicationTests.cs",
                "dotnet test",
                "Docker, PostgreSQL",
            )
            if story in {"P2.1", "P4.3", "P4.5", "P5.5"}:
                fixture, mech, runner, env = (
                    "FX-CAL",
                    "src/digital-marketing-agent/tests/test_wc229_calendar.py",
                    "pytest",
                    "Docker",
                )
            if story in {"P2.3", "P2.6"}:
                fixture, mech, runner, env = "FX-MEDIA", "tests/ai-runtime/test_wc229_media_jobs.py", "pytest", "Docker, fakes"
            req = story_req.get(story, "")
            trace.append(
                [
                    row["test_id"],
                    key,
                    story,
                    req,
                    fixture,
                    mech,
                    runner,
                    env,
                    row["evidence_class"],
                    row["given"],
                    row["expected_verbatim_research_assertion"],
                    f"test-results/wc229/{story}/{row['test_id']}.xml",
                    row["pass_rule"],
                    row["non_compensable"],
                    "ACCEPTED_CANDIDATE_PENDING_RESEARCH_AUTHOR_MAPPING",
                ]
            )
            continue
        first_story = row["stories"].split(";")[0]
        fixture, mech, runner, env = MECH.get(family, ("FX-NONE", "none", "none", "none"))
        status = "BOUND" if fixture != "FX-NONE" else row["status"]
        trace.append(
            [
                row["test_id"],
                row["case"],
                row["stories"],
                story_req.get(first_story, ""),
                fixture,
                mech,
                runner,
                env,
                row["evidence_class"],
                row["given"],
                row["expected_verbatim_research_assertion"],
                f"test-results/wc229/{first_story}/{row['test_id']}.xml" if fixture != "FX-NONE" else "none",
                row["pass_rule"],
                row["non_compensable"],
                status,
            ]
        )
    for tid, story, fixture, mech, eclass, given, expected, _evidence_note, nc in NEW_TESTS:
        runner = "dotnet test" if mech.endswith(".cs") else "pytest"
        env = "Docker, PostgreSQL" if ("Postgres" in mech or mech.endswith(".cs") or "postgres" in mech) else "Docker"
        if eclass == "E4":
            runner, env = "pytest, then separately authorised live run", "Docker, live gated"
        trace.append(
            [
                tid,
                "CSA refinement",
                story,
                story_req.get(story, ""),
                fixture,
                mech,
                runner,
                env,
                eclass,
                given,
                expected,
                f"test-results/wc229/{story}/{tid}.xml",
                "all assertions pass" if eclass in {"E1", "E2"} else "rubric pass and no non-compensable failure",
                nc,
                "BOUND",
            ]
        )
    extra_rows, polarity = extra_trace_rows()
    trace.extend(extra_rows)
    classify_existing(trace, polarity)
    trace.extend(em1_rows(trace, polarity, families))
    out["csa-acceptance-traceability.csv"] = to_csv(
        [
            "test_id",
            "source_case",
            "stories",
            "requirement",
            "fixture",
            "test_mechanism",
            "runner",
            "environment",
            "evidence_class",
            "given",
            "expected",
            "evidence_artifact",
            "pass_rule",
            "non_compensable",
            "status",
        ],
        trace,
    )
    out["story-acceptance-binding.csv"] = to_csv(BINDING_HEADER, story_binding(trace, polarity, story_req))
    ob_rows, ob_problems = obligation_register(trace, polarity, families)
    if ob_problems:
        raise SystemExit("obligation register problems:\n" + "\n".join(ob_problems))
    out["atomic-obligation-register.csv"] = to_csv(OBLIGATION_HEADER, ob_rows)
    plan = (research / "DMA-Research-Plan-v69.md").read_text(encoding="utf-8").splitlines()
    ver_rows = []
    for key, line, text in EARLY:
        actual = plan[line - 1].split(". ", 1)[1] if plan[line - 1][:1].isdigit() and ". " in plan[line - 1] else plan[line - 1]
        ver_rows.append(
            [
                f"WC229-T-{key}",
                "DMA-Research-Plan-v69.md",
                str(line),
                "Revision 30 case list" if line < 3200 else "Revision 35 acceptance reference cases",
                text,
                "VERBATIM_MATCH" if actual == text else "TEXT_DIFFERS",
                "no historical AC id is assigned; the two lists hold 14 numbered cases and 13 ids are unbound, so the mapping cannot be established",
            ]
        )
    out["csa-early-case-verification.csv"] = to_csv(
        ["test_id", "research_file", "line", "list", "verbatim_text", "verification", "numbering_note"], ver_rows
    )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--research",
        type=Path,
        default=None,
        help="optional extracted bundle; default is the committed, checksum-verified archive",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    outputs = build(verified_research_dir(args.research))
    if args.write:
        for name, content in outputs.items():
            (OUT / name).write_text(content, encoding="utf-8")
        print(f"wrote {len(outputs)} registers")
        return 0
    stale = [n for n, c in outputs.items() if not (OUT / n).exists() or (OUT / n).read_text(encoding="utf-8") != c]
    print("STALE: " + ", ".join(stale) if stale else "registers current")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
