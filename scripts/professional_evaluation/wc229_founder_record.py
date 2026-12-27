# Implements: validation/evidence/wc229/registers/founder-decision-record.csv (Founder dispositions of the 44 canonical decisions)
# Constitutional basis: C-059 (Implementation Traceability)
"""The Founder's recorded dispositions (statement: 'I accept all 44 Founder decision dispositions as recommended, including the stated qualifications, deferrals
and coordinated implementation approach'), reproduced verbatim from the instruction that carried them. The record keeps apart: approved principles, provisional
parameters, deferred decisions, authorised investigations and future authorisations. It is a preparation record; the Founder's own decision-record mechanism
remains the authority, and no governance instrument is issued by this file.

Types: PRINCIPLE (principle approved, nothing pending), PRINCIPLE_PLACEHOLDER (principle approved; a named value, period or text stays open), SCOPE (scope approved,
execution subject to implementation authorisation), DEFERRED, INVESTIGATION (read-only authorisation), PREPARE (preparation approved; external step separate), RESERVED (confirmation that authority stays with the Founder).
"""

from __future__ import annotations

# id: (verbatim disposition, type, pending or provisional, instrument status)
RECORD: dict[str, tuple[str, str, str, str]] = {
    "WD-01": (
        "Approve immediate termination and minute-level pro-rata billing. Correct D2 and D4.",
        "PRINCIPLE",
        "Counsel-dependent text inside I-1 (refund period, processor fee, election lawfulness)",
        "I-1 DRAFT, not issued",
    ),
    "WD-02": (
        "Approve credit refunds and top-up carry-over, subject to counsel-dependent details.",
        "PRINCIPLE_PLACEHOLDER",
        "Credit claim period; processor-fee treatment (counsel)",
        "I-1 paragraphs 6 and 8 DRAFT, not issued",
    ),
    "WD-03": (
        "Approve failed-payment, grace and suspension rules.",
        "PRINCIPLE",
        "Grace length stays the billing policy's",
        "I-5 item 1 DRAFT, not recorded",
    ),
    "WD-04": (
        "Approve intelligent exposure-based capacity pacing. Determine financial ceilings after read-back.",
        "PRINCIPLE_PLACEHOLDER",
        "Early-use ceiling value and front-load allowance (after read-back and measurement)",
        "I-5 item 2 DRAFT, not recorded",
    ),
    "WD-05": (
        "Approve evidence-floor and selective-erasure interpretation.",
        "PRINCIPLE",
        "Digest-of-short-text personal-data status (counsel)",
        "I-3 DRAFT, not issued",
    ),
    "WD-06": (
        "Defer retention and erasure schedule confirmation to counsel.",
        "DEFERRED",
        "Whole schedule awaits counsel",
        "No instrument",
    ),
    "WD-07": (
        "Approve the economic definition and mandatory 60% minimum margin principle. Confirm cost-floor and markup treatment after read-back.",
        "PRINCIPLE_PLACEHOLDER",
        "Cost-floor and markup treatment confirmation; recording date; transition date",
        "I-2 DRAFT with placeholders, not issued",
    ),
    "WD-08": (
        "Approve existing live-price transition protections.",
        "PRINCIPLE",
        "Date after which the 60 percent floor applies; identification of live configurations",
        "I-2 clause 5 DRAFT, not issued",
    ),
    "WD-09": ("Approve coupon, promotion and trial floor controls.", "PRINCIPLE", "None", "I-2 clause 4 DRAFT, not issued"),
    "WD-10": (
        "Approve the provisional 80% sizing methodology. Defer final quantities and credit values.",
        "PRINCIPLE_PLACEHOLDER",
        "Final package quantities and credit values deferred; 81, 270, 678 PWU and INR 23, 22, 21 stay provisional",
        "I-5 DRAFT, not recorded",
    ),
    "WD-11": (
        "Approve D7 and two top-ups per period as a configurable policy.",
        "PRINCIPLE",
        "Limit is a configuration value; contents provisional",
        "I-5 item 3 DRAFT, not recorded",
    ),
    "WD-12": ("Approve capacity and top-up steering safeguards.", "PRINCIPLE", "None", "I-5 item 4 DRAFT, not recorded"),
    "WD-13": (
        "Approve D6 measurement and retry limits, subject to cost-variability and enforceable-ceiling validation.",
        "PRINCIPLE_PLACEHOLDER",
        "Cost-variability and enforceable-ceiling validation (measurement); minimum sample value",
        "I-5 item 5 DRAFT, not recorded",
    ),
    "WD-14": (
        "Approve absorbed-overrun policy and full actual-cost attribution.",
        "PRINCIPLE",
        "Alert threshold is a configuration value",
        "I-5 item 6 DRAFT, not recorded",
    ),
    "WD-15": (
        "Defer package fees and launch-set approval to read-back.",
        "DEFERRED",
        "Fees, launch set, quantities",
        "No instrument",
    ),
    "WD-16": (
        "Defer Winner capacity sizing. Do not permanently fix 641 PWU.",
        "DEFERRED",
        "Winner pool; the 641 figure is an illustration only",
        "No instrument",
    ),
    "WD-17": (
        "Defer GST classification and tax-dependent details to the tax adviser.",
        "DEFERRED",
        "SAC, classification, GST treatment of refunds",
        "No instrument",
    ),
    "WD-18": (
        "Approve reachability and funded continuity principles. Validate reserve quantities.",
        "PRINCIPLE_PLACEHOLDER",
        "Reserve quantities (15, 25, 40 call-equivalents provisional); per-tier cost schedule",
        "I-5 item 7 DRAFT, not recorded",
    ),
    "WD-19": (
        "Approve unmetered emergency advisory.",
        "PRINCIPLE",
        "Its platform cost is recorded and measured later",
        "I-5 item 8 DRAFT, not recorded",
    ),
    "WD-20": (
        "Approve configurable defaults: 25% delegated reallocation, 20% on-demand reserve and 15% experiment cap.",
        "PRINCIPLE",
        "Defaults, configurable",
        "I-5 item 9 DRAFT, not recorded",
    ),
    "WD-21": (
        "Approve owed-entitlement remedies without a margin-override path.",
        "PRINCIPLE",
        "None",
        "I-5 item 10 DRAFT, not recorded",
    ),
    "WD-22": (
        "Approve corrected ADR direction. Exact amended text requires review before formal acceptance.",
        "PRINCIPLE_PLACEHOLDER",
        "Exact text review before acceptance; no ADR is accepted",
        "I-6 DRAFT texts for review, not accepted",
    ),
    "WD-23": (
        "Approve typed hold-only estimate mechanism. Validate the provisional INR 5 assumption.",
        "PRINCIPLE_PLACEHOLDER",
        "INR 5.00 per work unit validated against measured cost",
        "I-4a DRAFT, not issued",
    ),
    "WD-24": (
        "Defer real Thread Catalog registrations to their respective gates.",
        "DEFERRED",
        "Each thread set at its gate",
        "I-4b not issued",
    ),
    "WD-25": (
        "Approve the Design Principles derivation and pillar-ratification route.",
        "PRINCIPLE",
        "Ratification itself is a later Founder act after the CBA refresh",
        "I-9 DRAFT, not issued",
    ),
    "WD-26": (
        "Approve the complete video, voice and avatar target. Defer vendor selection and expenditure.",
        "PRINCIPLE_PLACEHOLDER",
        "Vendor, vendor ADR, expenditure, consent and counsel",
        "No instrument",
    ),
    "WD-27": (
        "Approve the lesson-text storage corrective scope.",
        "SCOPE",
        "Execution needs implementation authorisation; contract number proposed",
        "I-10 DRAFT, not issued",
    ),
    "WD-28": (
        "Approve the complete expertise-authoring programme as implementation scope.",
        "SCOPE",
        "Counts are initial scope, not fixed architecture; sourcing deferred (WD-29)",
        "I-11 DRAFT, not issued",
    ),
    "WD-29": (
        "Defer domain-expert sourcing and expenditure, not expertise implementation planning.",
        "DEFERRED",
        "Sourcing route, expenditure and review cadence",
        "No instrument",
    ),
    "WD-30": (
        "Approve evidence-driven skill evolution without permanently freezing catalogue size.",
        "PRINCIPLE",
        "None",
        "I-5 item 11 DRAFT, not recorded",
    ),
    "WD-31": (
        "Approve absolute qualification thresholds, applied-learning assessment and LLM independence requirements.",
        "PRINCIPLE",
        "None; qualification runs need WD-32",
        "I-5 item 12 DRAFT, not recorded",
    ),
    "WD-32": (
        "Defer paid evaluation expenditure to the qualification gate.",
        "DEFERRED",
        "Ceilings, admitted models, spend",
        "No instrument",
    ),
    "WD-33": (
        "Defer independent reviewer appointments and sealed-set approval to evaluation scheduling.",
        "DEFERRED",
        "Reviewers and sealed set",
        "No instrument",
    ),
    "WD-34": (
        "Approve appointment services as the initial pilot archetype. Defer pilot-owner selection.",
        "PRINCIPLE_PLACEHOLDER",
        "Pilot owner",
        "I-5 DRAFT, not recorded",
    ),
    "WD-35": ("Defer owner-facing latency threshold to measurement.", "DEFERRED", "Threshold value", "No instrument"),
    "WD-36": (
        "Approve WC-228 predecessor ordering and preserve outstanding qualification gates.",
        "PRINCIPLE",
        "WC-228 gates A12, A3, B8, C7 and expertise review remain open",
        "I-5 item 13 DRAFT, not recorded",
    ),
    "WD-37": (
        "Approve WC-229 numbering and the required roadmap deviation.",
        "PRINCIPLE",
        "Numbers of the corrective contracts (WC-230, WC-231) are proposed, not approved",
        "I-12 DRAFT; roadmap and registry entries for WC-229 prepared under this approval",
    ),
    "WD-38": (
        "Approve the fourteen verified replacement acceptance cases. Preserve unresolved historical provenance.",
        "PRINCIPLE",
        "AC001 to AC013 stay unmapped",
        "I-5 item 14 DRAFT, not recorded",
    ),
    "WD-39": (
        "Authorise read-only commercial read-back.",
        "INVESTIGATION",
        "Completed in this integration as `wc229-commercial-readback-report.md`; no cost incurred",
        "I-7a",
    ),
    "WD-40": (
        "Authorise read-only technical investigation.",
        "INVESTIGATION",
        "Completed in this integration as `wc229-technical-investigation-report.md`",
        "I-7b",
    ),
    "WD-41": (
        "Approve lifecycle corrective scope.",
        "SCOPE",
        "Execution needs implementation authorisation; contract number proposed",
        "I-10 DRAFT, not issued",
    ),
    "WD-42": (
        "Approve inclusion of P6.8 Docker feasibility spike. Execution remains subject to implementation authorisation.",
        "SCOPE",
        "Execution not authorised",
        "I-11 DRAFT, not issued",
    ),
    "WD-43": (
        "Approve preparation of a consolidated counsel brief. External engagement and expenditure require separate authorisation.",
        "PREPARE",
        "Brief prepared; engagement and expenditure not authorised",
        "I-8 DRAFT brief",
    ),
    "WD-44": (
        "Confirm that deployment, publication, admission, pricing, sandbox lift and activation remain Founder-reserved.",
        "RESERVED",
        "None requested",
        "I-5 item 15 DRAFT, not recorded",
    ),
}
HEADER = ["id", "founder_disposition_verbatim", "type", "pending_or_provisional", "instrument_status"]


def record_rows() -> list[list[str]]:
    return [[k, *v] for k, v in RECORD.items()]
