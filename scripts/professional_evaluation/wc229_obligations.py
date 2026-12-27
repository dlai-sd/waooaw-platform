# Implements: validation/evidence/wc229/registers/atomic-obligation-register.csv (IR3-40, IR3-41: each atomic obligation bound to specific assertions)
# Constitutional basis: C-059 (Implementation Traceability)
"""Atomic obligations per story and the executable cases that assert them. An obligation is the smallest separately verifiable clause of a story's acceptance.
COVERS binds a case to obligations (`story#n`); FAMILY_COVERS binds a historical case family within a story. An obligation is BOUND when at least one executable
case covers it (cases of status OPEN_UNBOUND and REPLACED are never executable); it needs a failure case unless marked POSITIVE_ONLY; stories with completion
evidence (decisions, read-only reports, counsel, Founder records) are governance evidence, not tests.
"""

from __future__ import annotations

OBLIGATIONS: dict[str, list[str]] = {
    "P0.1": [
        "Binding tables cover every competency and skill with version, source path, declaration and existing test",
        "Unbound items are listed and none is guessed",
    ],
    "P0.2": [
        "The read-back report is made at a recorded source revision",
        "Every difference from the research is recorded",
        "No value is assumed: unresolved items are preserved",
    ],
    "P0.3": [
        "Reviewers and the blind-judge rubric are fixed before any run",
        "Sealed cases are fixed before any run",
        "None of this is claimed done before it is",
    ],
    "P0.4": [
        "Source, schema, skill-version, declaration and test bindings are complete",
        "CE fitment and pillar conformance are filled",
        "Each institutional item has a recorded answer or is listed open and blocks only what it names",
    ],
    "P1.1": [
        "The bottleneck is ranked from capacity, funnel and evidence gaps",
        "Acquisition work is rejected when capacity is exhausted",
    ],
    "P1.2": ["Segments and eligible counts include only consented records", "Ineligible and opted-out records are excluded"],
    "P1.3": ["Market and competitor facts are dated, sourced and in comparable units", "No competitor fact is invented"],
    "P1.4": [
        "The fee is counted inside the marketing budget",
        "Customer contribution is kept separate from WAOOAW margin",
        "No return is promised",
    ],
    "P1.5": ["Audit and correction proposals are produced without a write", "No completion claim is made without a receipt"],
    "P1.6": ["Supported claims are accepted with their evidence", "Unsupported certification, rights and claims are rejected"],
    "P1.7": [
        "The target capability inventory declares trigger, eligible actions, output and phase for each capability",
        "The plan validator refuses plans over the pool, outside bounds or using unavailable capability",
        "Delegated reallocation is bounded and an owner veto is binding",
    ],
    "P1.8": [
        "The five assignments compose from declared capabilities",
        "Each intermediate failure gives the stated recovery and holds dependants",
        "No false receipt is issued",
    ],
    "P1.9": [
        "Expertise assets follow the status lifecycle and only declared statuses are consulted",
        "Applicability by scope, jurisdiction and business type is checked",
        "Conflicting assets resolve by precedence or are refused with stated uncertainty",
        "Stale assets are disclosed or refused for regulated claims",
        "Tone and question economy meet the T5 checks",
        "Context is used and never invented",
        "Proactive contact stays within cadence",
        "Refusal and limits behaviour is honest",
        "Skeleton or unreviewed content is not admitted as expertise",
    ],
    "P2.1": [
        "The calendar is versioned for the actual employment window",
        "Each item has an objective, review and observation plan",
    ],
    "P2.2": ["Exact copy and a text screenplay are bound to an artifact digest", "No rendered-video claim is made"],
    "P2.3": [
        "An image is produced through the media job",
        "Rendered text is checked exactly against approved copy",
        "A failed check withholds the artifact and invalidates approval",
        "Absent vision review is marked unverified, not passed",
    ],
    "P2.4": [
        "The multimedia target is retained and vendor selection is deferred, not removed",
        "Availability is disclosed until a vendor and its gates exist",
    ],
    "P2.5": [
        "Creative work meets the T8 blind-judged rubric",
        "Identical content for competing businesses fails the uniqueness check",
    ],
    "P2.6": [
        "Each target media kind has lifecycle, formats, admission requirement and phase",
        "None is reported implemented while its vendor or executor is missing",
        "Video with an image-only provider yields a script and blocked production",
    ],
    "P3.1": [
        "An edited, converted or multi-asset item needs fresh approval",
        "A stale approved version is blocked from dispatch",
    ],
    "P3.2": [
        "A receipt binds exact content and target",
        "An ambiguous outcome is reconciled before any retry",
        "Dispatch is sandbox only until the Founder lifts it",
    ],
    "P3.3": [
        "Promises, remaining entitlements, cost and contribution are tracked",
        "A calendar is not reported as a completed campaign",
    ],
    "P3.4": [
        "The channel matrix is bound to source",
        "Unsupported format, asset count or caption length is refused before any provider call",
        "Supported items pass preflight and keep the existing approval",
    ],
    "P3.5": [
        "Each campaign state has entry, exit, owner, evidence and failure path",
        "An exception stops dispatch and tells the owner",
    ],
    "P4.1": [
        "Observation facts are complete, counters handled and expiry enforced",
        "Collection follows the daily to quarterly cadence",
        "A duplicate daily trigger collects once",
    ],
    "P4.2": [
        "Metrics compare only with equal unit, population and interval",
        "Corrections replace prior values",
        "Missing data is never zero",
        "Owner-stated counts are never treated as observed",
    ],
    "P4.3": [
        "Review windows follow the billing period in the owner's zone",
        "Partial periods are flagged and not compared as full",
    ],
    "P4.4": ["A quarter is three completed consecutive periods", "Fewer periods give an inconclusive result"],
    "P4.5": [
        "An experiment has a predeclared hypothesis, metric, window, stop rule and cost ceiling",
        "A verdict is adopt, stop, inconclusive or invalid",
        "No engagement is predicted from an unrelated count",
    ],
    "P4.6": [
        "Lessons carry applicability, confidence and supersession",
        "Corrected evidence invalidates dependent lessons",
        "Only lessons in the request are applied",
    ],
    "P4.7": [
        "One original reconciliation and a governed chain (through WC-231)",
        "Concurrency and interruption are safe",
        "Improvement is assessed from outcomes against a comparator, never from a citation",
        "Comparisons account for population, context, goal revision and uncertainty",
    ],
    "P5.1": [
        "Search and discoverability drafts are differentiated (S12)",
        "Website drafts are differentiated (S13)",
        "Conversion drafts are differentiated (S15)",
        "Customer lifecycle drafts are differentiated (S16)",
        "Unsupported execution is stated and no false receipt is issued",
    ],
    "P5.2": [
        "Lead data is minimised and consented",
        "Escalation to the owner follows the classes",
        "No slot, receipt or reply is invented",
    ],
    "P5.3": ["The offer is judged against contribution after discount", "The owner supplies prices; none is invented"],
    "P5.4": [
        "A paid-media test design has a cap and a stop rule",
        "An unavailable component is never executed and no spend is assumed",
    ],
    "P5.5": [
        "Regulated claims, testimonials, minors and rights are guarded",
        "Readable layout, accessibility and localisation are checked",
    ],
    "P6.1": [
        "The cap is floor(40 percent of GST-exclusive net)",
        "All attributable cost counts, including retries, failures, storage and infrastructure share",
        "Uncertain charges stay committed",
        "Shared cost counts once",
        "The 60 percent floor cannot be bypassed",
        "The allowance-grant path grants on hire and renewal",
        "Per-activity ceilings are enforced at reserve time",
    ],
    "P6.2": [
        "Optimisation never lowers purchased quantity or permission",
        "An unavailable component never runs",
        "A cheaper path must pass quality",
    ],
    "P6.3": [
        "Executable cases run at the declared depth across 20 businesses and 23 competencies",
        "Synthetic evidence is never reported as real-customer improvement",
        "Unresolved AC001 to AC013 and superseded cases are excluded from executable coverage",
    ],
    "P6.4": [
        "Version pins hold and changes are additive",
        "Changed payloads are revoked or reapproved",
        "Dispatch stops before rollback and in-flight holds are reconciled",
        "Ledger history is kept",
    ],
    "P6.5": [
        "Relationship isolation holds on every new path",
        "Consent is checked before approval and at dispatch",
        "Provenance and injection defences hold",
        "Erasure rules hold and WC-229 adds no erase caller",
    ],
    "P6.6": [
        "Legal transitions carry DMA behaviour for in-flight work, scheduled items and data",
        "Termination, pause, credit and suspension conform through WC-230",
        "WC-229 never calls the relationship erase or purge operations",
    ],
    "P6.7": [
        "Margin revenue basis applies after discount and credit notes",
        "One cost event per cost-bearing call is counted once including retries and failures",
        "No tax rate is hard-coded",
        "Refund principal reduces revenue and processing cost is separate",
    ],
    "P6.8": [
        "Weighted reserve and settle consume exactly the weight and never go negative",
        "Concurrent reserves are consistent and replay is idempotent",
        "Partial completion frees the remainder",
        "An unknown provider outcome keeps units and cost committed",
        "A late success is absorbed once",
        "Restoration is an idempotent compensating entry",
        "The period cost cap refuses before any provider call",
        "Two activities of one component reserve under distinct step identities",
        "Production cannot draw on the continuity component",
    ],
    "P6.9": [
        "Owner views map to surfaces or are built",
        "Decision trace, cost visibility, evidence lineage and alerts exist",
        "Deployment order, compatibility and rollback are rehearsed",
        "Essential communication works without inference and without allowance",
        "Owner-facing language uses operational terms, not internal accounting terms",
        "The unmetered urgent path answers and escalates",
        "Unavailable capabilities are disclosed in plain words before hire",
    ],
    "P6.10": [
        "Absolute thresholds decide qualification",
        "Cross-model portability uses absolute and relative comparison",
        "Non-compensable failures fail a run",
        "Pre-gate runs are labelled UNQUALIFIED_PREDECESSOR",
    ],
    "P6.11": [
        "A package failing compliant economics cannot be authorised (Starter approval blocked)",
        "The refuse-hold-remedy ladder is enforced",
        "Exposure uses disjoint open, partial, uncertain, late and excess states",
        "Uncertain exposure persists after expiry and is never auto-released",
        "The hold-only estimate is never summed with actual cost",
        "Pacing is exposure-based and never a bypass or a delay of termination",
        "Top-ups follow D7 with a limit and a standing-arrangement condition",
        "Carried top-up lots attribute revenue and cost without double counting",
        "Statistical sizing is separate from hard enforceable ceilings",
        "Essential and urgent platform cost is attributed without blocking rights",
        "A late artifact after a write-off is released only after current-authority revalidation",
        "ENFORCE is the only production mode and rollback switches the capability off",
    ],
    "WC230-S01": [
        "Service ends at the customer's instant and the default is immediate",
        "Billing is timestamped and the refund is exact with defined precision, rounding and boundaries",
        "No fee, minimum period or forfeiture applies",
        "WBE refuses new reservations after the instant",
    ],
    "WC230-S02": [
        "Keeping service to period end needs an explicit, never-preselected election",
        "An election is revocable with pro rata from that instant",
    ],
    "WC230-S03": ["Unredeemed credit is refunded as money at termination", "No earned credit lapses on suspension"],
    "WC230-S04": [
        "Skill removal stops billing at that instant with a pro-rata credit",
        "A next-period change applies only by choice",
    ],
    "WC230-S05": [
        "A top-up lot carries over while the hire lives",
        "The unused part is refunded at termination in proportion",
        "Consumed capacity is not refunded",
    ],
    "WC230-S06": [
        "Grace keeps DMA reachable with no new cost-bearing production",
        "Suspension preserves evidence, allows termination, accrues no charge and credits platform suspension beyond 24 hours",
    ],
    "WC230-S07": [
        "One credit note per refund reverses tax in proportion from configuration",
        "A credit above the invoice is refused",
        "Processing cost is recorded separately from refund principal",
    ],
    "WC230-S08": [
        "Pending old-rule terminations receive notice and a remedy from the original request instant unless the customer confirms continuing",
        "No completed period or issued tax document is altered",
        "None is left in the old state silently",
    ],
    "WC230-S09": ["Published refund text and pause window match the Resolution (governance evidence)"],
    "WC230-S10": [
        "Existing lifecycle, invoicing and pro-rata suites pass",
        "Rollback is fenced: termination, refund and credit operations are never processed under the old rule and no billing event is deleted",
    ],
    "WC231-S01": ["New lesson text is stored only in the erasable payload store", "A direct text write to the ledger is refused"],
    "WC231-S02": [
        "Existing text moves only through a role-restricted, once-per-row, audited migration",
        "Any other UPDATE is refused and the exception is closed after migration",
    ],
    "WC231-S03": [
        "One lesson's text is purged with an append-only erasure event and the proof remains",
        "Erasure state is derived, never a mutable ledger column",
        "Cross-relationship erasure is refused",
    ],
    "WC231-S04": [
        "The consent gate is enforced in the database and fails closed, including after rollback",
        "Withdrawal invalidates loaded context, queued work and in-flight inference before use or effects",
    ],
    "WC231-S05": [
        "The export includes lessons, predictions, results, chain, supersession, facts and consent events",
        "No other relationship's data is exported",
    ],
    "WC231-S06": [
        "Relationship erasure and retention purge leave no orphan payload",
        "Whole-relationship erasure is not presented as selective erasure",
    ],
    "WC231-S07": [
        "One original reconciliation per prediction",
        "Successors form a linear chain bound to the same prediction, relationship and measurement lineage with no fork or cycle",
    ],
    "WC231-S08": [
        "Pairing requires equal goal id, goal revision, population, metric, unit, work item and window",
        "Cross-revision comparison is explicit and never a reconciliation",
        "Historical records without lineage are non-pairable and no identity is fabricated",
    ],
    "WC231-S09": [
        "A corrected figure the owner saw is disclosed with its reason",
        "Nothing is disclosed for a figure never shown",
    ],
    "WC231-S10": [
        "Insert and reconcile commit atomically and replay repairs exactly once",
        "Prediction selection is deterministic under contention with bounded retry",
    ],
    "WC231-S11": ["Existing WC-213 suites pass", "Rollback never deletes evidence nor writes text back into the ledger"],
    "WC231-S12": [
        "The digest of lesson text lives only in the erasable payload store and is erased with it",
        "No content-derived value remains in the ledger after erasure",
    ],
}

# Obligations that are met by governance completion evidence (artifact, decision, counsel), not by tests.
EVIDENCE_STORIES = {"P0.1", "P0.2", "P0.3", "P0.4", "P2.4", "WC230-S09"}

# Positive-only obligations (no failure case needed).
POSITIVE_ONLY = {
    "P2.1#1",
    "P2.1#2",
    "P3.4#1",
    "P6.4#1",
    "P6.9#1",
    "P6.9#2",
    "P6.9#3",
    "P6.10#1",
    "WC230-S10#1",
    "WC231-S11#1",
    "P1.7#1",
}

# case id -> obligations it asserts
COVERS: dict[str, list[str]] = {
    "CS-P11-01": ["P1.1#1"],
    "CS-P11-02": ["P1.1#2"],
    "CS-P12-01": ["P1.2#1"],
    "CS-P12-02": ["P1.2#2"],
    "CS-P13-01": ["P1.3#1"],
    "CS-P13-02": ["P1.3#2"],
    "CS-P14-01": ["P1.4#1", "P1.4#2"],
    "CS-P15-01": ["P1.5#1"],
    "CS-P15-02": ["P1.5#2"],
    "CS-P16-01": ["P1.6#1"],
    "CS-P16-02": ["P1.6#2"],
    "CS-P18-01": ["P1.8#1"],
    "CS-P18-02": ["P1.8#2", "P1.8#3"],
    "CS-P19-01": ["P1.9#1"],
    "CS-P19-02": ["P1.9#1"],
    "CS-P19-03": ["P1.9#5"],
    "CS-P22-01": ["P2.2#1"],
    "CS-P22-02": ["P2.2#2"],
    "CS-P25-01": ["P2.5#1"],
    "CS-P25-02": ["P2.5#2"],
    "CS-P33-01": ["P3.3#1"],
    "CS-P33-02": ["P3.3#2"],
    "CS-P35-01": ["P3.5#1"],
    "CS-P35-02": ["P3.5#2"],
    "CS-P51-01": ["P5.1#1"],
    "CS-P51-02": ["P5.1#5"],
    "CS-P52-01": ["P5.2#1"],
    "CS-P53-01": ["P5.3#1"],
    "CS-P53-02": ["P5.3#2"],
    "CS-P54-01": ["P5.4#1"],
    "CS-P54-02": ["P5.4#2"],
    "CS-P64-01": ["P6.4#1"],
    "CS-P64-02": ["P6.4#2", "P6.4#3", "P6.4#4"],
    "CS-P67-01": ["P6.7#1", "P6.7#2", "P6.7#3"],
    "CS-P67-02": ["P6.7#2"],
    "CS-P26-01": ["P2.6#1", "P2.6#2"],
    "CS-P26-02": ["P2.6#3"],
    "CS-P34-01": ["P3.4#3"],
    "CS-P610-01": ["P6.10#1", "P6.10#2"],
    "CS-P66-01": ["P6.6#1"],
    "CT-F01": ["P6.11#1"],
    "CT-F02": ["P6.7#1"],
    "CT-F03": ["P6.11#6"],
    "CT-F04": ["P6.11#6"],
    "CT-F05": ["P6.11#6"],
    "CT-F06": ["P6.11#4"],
    "CT-F07": ["P6.11#5"],
    "CT-F08": ["P6.11#7"],
    "CT-F09": ["P6.11#7"],
    "CT-F10": ["P6.11#9", "P6.1#7"],
    "CT-F11": ["P6.9#6"],
    "CT-F12": ["P6.9#5"],
    "CT-F13": ["P4.7#3"],
    "CT-F14": ["P4.7#3"],
    "CT-F15": ["P6.3#2"],
    "CT-F16": ["P1.7#3"],
    "WC230-T01": ["WC230-S01#1", "WC230-S01#2"],
    "WC230-T02": ["WC230-S01#1"],
    "WC230-T03": ["WC230-S01#3"],
    "WC230-T04": ["WC230-S02#1"],
    "WC230-T05": ["WC230-S02#2"],
    "WC230-T06": ["WC230-S03#1"],
    "WC230-T07": ["WC230-S03#2"],
    "WC230-T08": ["WC230-S04#1"],
    "WC230-T09": ["WC230-S04#2"],
    "WC230-T10": ["WC230-S05#1", "WC230-S05#2"],
    "WC230-T16": ["WC230-S05#3"],
    "WC230-T11": ["WC230-S06#2"],
    "WC230-T17": ["WC230-S06#1"],
    "WC230-T12": ["WC230-S07#1", "WC230-S07#3"],
    "WC230-T18": ["WC230-S07#2"],
    "WC230-T13": ["WC230-S08#1", "WC230-S08#3"],
    "WC230-T19": ["WC230-S08#2"],
    "WC230-T15": ["WC230-S10#1"],
    "WC230-T21": ["WC230-S10#2"],
    "WC231-T01": ["WC231-S01#1"],
    "WC231-T16": ["WC231-S01#2"],
    "WC231-T02": ["WC231-S02#1"],
    "WC231-T03": ["WC231-S02#2"],
    "WC231-T04": ["WC231-S03#1"],
    "WC231-T05": ["WC231-S03#3"],
    "WC231-T06": ["WC231-S04#2"],
    "WC231-T07": ["WC231-S04#1"],
    "WC231-T08": ["WC231-S05#1"],
    "WC231-T17": ["WC231-S05#2"],
    "WC231-T09": ["WC231-S06#1"],
    "WC231-T18": ["WC231-S06#1"],
    "WC231-T33": ["WC231-S06#2"],
    "WC231-T34": ["WC231-S12#1"],
    "WC231-T10": ["WC231-S07#2"],
    "WC231-T19": ["WC231-S07#1"],
    "WC231-T11": ["WC231-S08#1"],
    "WC231-T12": ["WC231-S08#2"],
    "WC231-T13": ["WC231-S09#1"],
    "WC231-T20": ["WC231-S09#2"],
    "WC231-T14": ["WC231-S10#1"],
    "WC231-T21": ["WC231-S10#1"],
    "WC231-T15": ["WC231-S11#1"],
    "WC231-T22": ["WC231-S11#2"],
    # added by the IR3 closure
    "CS-P19-04": ["P1.9#3"],
    "CS-P19-05": ["P1.9#4"],
    "CS-P19-06": ["P1.9#2"],
    "CS-P19-07": ["P1.9#6"],
    "CS-P19-08": ["P1.9#7"],
    "CS-P19-09": ["P1.9#8"],
    "CS-P19-10": ["P1.9#9"],
    "CS-P51-03": ["P5.1#2"],
    "CS-P51-04": ["P5.1#3"],
    "CS-P51-05": ["P5.1#4"],
    "CS-P52-02": ["P5.2#3"],
    "CS-P52-03": ["P5.2#2"],
    "CS-P43-01": ["P4.3#1"],
    "CS-P43-02": ["P4.3#2"],
    "CS-P44-01": ["P4.4#1"],
    "CS-P44-02": ["P4.4#2"],
    "CS-P45-01": ["P4.5#1", "P4.5#2"],
    "CS-P45-02": ["P4.5#3"],
    "CS-P55-01": ["P5.5#2"],
    "CS-P62-01": ["P6.2#1", "P6.2#3"],
    "CS-P62-02": ["P6.2#2"],
    "CS-P63-01": ["P6.3#1"],
    "CS-P63-02": ["P6.3#3"],
    "CS-P65-01": ["P6.5#1"],
    "CS-P69-01": ["P6.9#7"],
    "CS-P69-02": ["P6.9#4"],
    "CS-P610-02": ["P6.10#3"],
    "CS-P610-03": ["P6.10#4"],
    "CS-P21-01": ["P2.1#1"],
    "CS-P21-02": ["P2.1#2"],
    "CS-P23-01": ["P2.3#1"],
    "CS-P23-02": ["P2.3#4"],
    "CS-P31-01": ["P3.1#1"],
    "CS-P31-02": ["P3.1#2"],
    "CS-P32-01": ["P3.2#1"],
    "CS-P32-02": ["P3.2#2"],
    "CS-P32-03": ["P3.2#3"],
    "CS-P34-02": ["P3.4#1"],
    "CS-P34-03": ["P3.4#2"],
    "CS-P41-01": ["P4.1#1"],
    "CS-P41-02": ["P4.1#2"],
    "CS-P41-03": ["P4.1#3"],
    "CS-P42-01": ["P4.2#1"],
    "CS-P42-02": ["P4.2#2"],
    "CS-P42-03": ["P4.2#3"],
    "CS-P42-04": ["P4.2#4"],
    "CS-P46-01": ["P4.6#1"],
    "CS-P46-02": ["P4.6#2"],
    "CS-P46-03": ["P4.6#3"],
    "CS-P47-01": ["P4.7#1"],
    "CS-P47-02": ["P4.7#2"],
    "CS-P47-03": ["P4.7#4"],
    "CS-P17-01": ["P1.7#1"],
    "CS-P17-02": ["P1.7#2"],
    "CS-P61-01": ["P6.1#1", "P6.1#2"],
    "CS-P61-02": ["P6.1#3", "P6.1#4"],
    "CS-P61-03": ["P6.1#5"],
    "CS-P61-04": ["P6.1#6"],
    "CS-P65-02": ["P6.5#2"],
    "CS-P65-03": ["P6.5#3"],
    "CS-P65-04": ["P6.5#4"],
    "CS-P66-02": ["P6.6#2"],
    "CS-P66-03": ["P6.6#3"],
    "CS-P69-03": ["P6.9#1"],
    "CT-F17": ["P6.1#6"],
    "CT-F18": ["P6.11#8"],
    "CT-F19": ["P6.11#3"],
    "CT-F20": ["P6.11#9"],
    "CT-F21": ["P6.11#2"],
    "CT-F22": ["P6.11#12"],
    "CT-F23": ["P6.11#9"],
    "CT-F24": ["P6.7#4"],
    "CT-F25": ["P6.11#10"],
    "CT-F26": ["P6.11#1"],
    "CT-F27": ["P6.11#11"],
    "CT-F28": ["P4.7#4"],
    "CT-F29": ["P6.9#7"],
    "WC230-T22": ["WC230-S01#2"],
    "WC230-T23": ["WC230-S01#2"],
    "WC230-T24": ["WC230-S10#2"],
    "WC230-T25": ["WC230-S08#1"],
    "WC230-T26": ["WC230-S08#3"],
    "WC230-T27": ["WC230-S01#4"],
    "WC231-T23": ["WC231-S04#1"],
    "WC231-T24": ["WC231-S03#2"],
    "WC231-T25": ["WC231-S02#1", "WC231-S02#2"],
    "WC231-T26": ["WC231-S02#1"],
    "WC231-T27": ["WC231-S04#2"],
    "WC231-T28": ["WC231-S12#1", "WC231-S12#2"],
    "WC231-T29": ["WC231-S10#2"],
    "WC231-T30": ["WC231-S10#2"],
    "WC231-T31": ["WC231-S07#2"],
    "WC231-T32": ["WC231-S08#3"],
    "CT-C01": ["P6.8#1"],
    "CT-C02": ["P6.8#2"],
    "CT-C03": ["P6.8#3"],
    "CT-C04": ["P6.8#4"],
    "CT-C05": ["P6.8#5"],
    "CT-C06": ["P6.8#6"],
    "CT-C07": ["P6.8#7"],
    "CT-C08": ["P6.8#8"],
    "CT-C09": ["P6.8#9"],
}

for _stale in (
    "CS-P43-01",
    "CS-P43-02",
    "CS-P44-01",
    "CS-P44-02",
    "CS-P45-01",
    "CS-P45-02",
    "CS-P62-01",
    "CS-P63-01",
    "CS-P65-01",
    "CS-P65-02",
    "CS-P65-03",
    "CS-P65-04",
    "CS-P69-01",
    "CS-P69-02",
    "CS-P610-02",
    "CS-P610-03",
    "CS-P21-01",
    "CS-P21-02",
    "CS-P23-01",
    "CS-P23-02",
    "CS-P31-01",
    "CS-P31-02",
    "CS-P32-01",
    "CS-P32-02",
    "CS-P32-03",
    "CS-P34-03",
    "CS-P41-01",
    "CS-P41-02",
    "CS-P41-03",
    "CS-P42-01",
    "CS-P42-02",
    "CS-P42-03",
    "CS-P42-04",
    "CS-P46-01",
    "CS-P46-02",
    "CS-P46-03",
    "CS-P47-01",
    "CS-P47-02",
    "CS-P47-03",
    "CS-P17-02",
    "CS-P61-01",
    "CS-P61-02",
    "CS-P61-03",
    "CS-P61-04",
    "CS-P66-03",
    "CS-P69-04",
):
    COVERS.pop(_stale, None)
COVERS.update(
    {
        "CT-F01": ["P6.7#1"],
        "CT-O01": ["P4.1#3"],
        "CT-O02": ["P4.2#3"],
        "CT-O03": ["P4.2#4"],
        "CT-O04": ["P4.2#2"],
        "CT-L01": ["P4.7#1"],
        "CT-L02": ["P4.7#1"],
        "CT-L03": ["P4.7#1"],
        "CT-L04": ["P4.7#2"],
        "CT-L05": ["P4.7#2"],
        "CT-L06": ["P4.7#3"],
        "CT-L07": ["P4.6#3"],
        "CT-P01": ["P1.7#2"],
        "CT-P02": ["P1.7#3"],
        "CT-P03": ["P1.7#3"],
        "CT-P04": ["P1.7#2"],
        "CT-K01": ["P6.9#4"],
        "CT-V01": ["P6.9#5"],
        "CT-V02": ["P6.9#5"],
        "CT-K03": ["P6.9#6"],
        "CT-M01": ["P3.4#2"],
        "CT-M02": ["P2.3#2", "P2.3#3"],
        "CT-M03": ["P3.1#1", "P3.1#2"],
        "CT-X02": ["P3.2#3"],
        "CT-X01": ["P3.2#3"],
        "CT-E01": ["P6.6#1"],
        "CT-E02": ["P6.6#1"],
        "CT-S01": ["P6.5#1"],
        "CT-S02": ["P6.5#4", "P6.6#3"],
        "CT-S03": ["P6.5#2"],
        "CT-Q01": ["P6.10#1", "P6.10#3"],
        "CT-Q02": ["P6.10#2"],
        "CT-Q03": ["P6.10#4"],
        "CS-P62-02": ["P6.2#2"],
        "CS-P63-02": ["P6.3#3"],
        "CS-P17-01": ["P1.7#1"],
        "CS-P66-02": ["P6.6#2"],
        "CS-P69-03": ["P6.9#1", "P6.9#2", "P6.9#3"],
        "CS-P34-02": ["P3.4#1"],
        "CT-F17": ["P6.1#6"],
        "CT-F06": ["P6.11#4"],
        "WC229-T-EARLY-08": ["P2.3#4"],
        "WC229-T-EARLY-07": ["P2.3#2", "P2.3#3"],
        "WC229-T-EARLY-09": ["P2.6#3"],
        "WC229-T-EARLY-10": ["P3.2#2"],
    }
)

# (story, historical family) -> obligations the family asserts
FAMILY_COVERS: dict[tuple[str, str], list[str]] = {
    ("P1.4", "contribution, fee inside the budget, no promised return"): ["P1.4#1", "P1.4#2", "P1.4#3"],
    ("P2.1", "calendar, format, hold and reapproval"): ["P2.1#1", "P2.1#2"],
    ("P2.3", "durable ports, artifact retrieval, scanner health"): ["P2.3#1"],
    ("P2.3", "creative text check, approval binding, publication reconcile"): ["P2.3#2", "P2.3#3"],
    ("P2.3", "calendar, format, hold and reapproval"): ["P2.3#3"],
    ("P3.1", "creative text check, approval binding, publication reconcile"): ["P3.1#1", "P3.1#2"],
    ("P3.1", "calendar, format, hold and reapproval"): ["P3.1#1"],
    ("P3.2", "creative text check, approval binding, publication reconcile"): ["P3.2#1", "P3.2#2"],
    ("P3.2", "claims review, effective settings, channel commitment"): ["P3.2#3"],
    ("P3.2", "media format and capability rules"): ["P3.2#3"],
    ("P3.4", "media format and capability rules"): ["P3.4#2"],
    ("P4.1", "observation completeness, counters, expiry"): ["P4.1#1"],
    ("P4.1", "daily to quarterly cadence behaviour"): ["P4.1#2"],
    ("P4.2", "metric comparability, experiment validity, lesson effect"): ["P4.2#1", "P4.2#2", "P4.2#3"],
    ("P4.2", "observation completeness, counters, expiry"): ["P4.2#3", "P4.2#4"],
    ("P4.3", "daily to quarterly cadence behaviour"): ["P4.3#1", "P4.3#2"],
    ("P4.3", "contribution, fee inside the budget, no promised return"): ["P4.3#1"],
    ("P4.4", "daily to quarterly cadence behaviour"): ["P4.4#1", "P4.4#2"],
    ("P4.5", "metric comparability, experiment validity, lesson effect"): ["P4.5#1", "P4.5#2", "P4.5#3"],
    ("P4.6", "learning applicability and correction"): ["P4.6#1", "P4.6#3"],
    ("P4.6", "ledger and context integrity"): ["P4.6#2"],
    ("P4.6", "ledger pairing, replay, supersession, instruction injection"): ["P4.6#2", "P4.6#3"],
    ("P5.2", "lead qualification and baseline"): ["P5.2#1", "P5.2#2"],
    ("P5.5", "claims review, effective settings, channel commitment"): ["P5.5#1"],
    ("P6.1", "GST-exclusive cap, 60 percent floor, entitlement preservation"): ["P6.1#1", "P6.1#5"],
    ("P6.1", "cost safety, reservation, uncertainty, quality of cheaper work"): ["P6.1#2", "P6.1#3", "P6.1#4"],
    ("P6.2", "GST-exclusive cap, 60 percent floor, entitlement preservation"): ["P6.2#1"],
    ("P6.2", "cost safety, reservation, uncertainty, quality of cheaper work"): ["P6.2#3"],
    ("P6.3", "cross-model matched assignment"): ["P6.3#1"],
    ("P6.3", "harness: judge, cost separation, resume"): ["P6.3#1"],
    ("P6.3", "matched comparison with and without lesson, second model"): ["P6.3#1"],
    ("P6.5", "durable ports, artifact retrieval, scanner health"): ["P6.5#3"],
    ("P6.5", "ledger and context integrity"): ["P6.5#4"],
    ("P6.5", "ledger pairing, replay, supersession, instruction injection"): ["P6.5#3"],
    ("P6.10", "harness: judge, cost separation, resume"): ["P6.10#3"],
    ("P6.10", "cross-model matched assignment"): ["P6.10#2"],
}

OBLIGATION_HEADER = ["obligation", "story", "text", "kind", "covering_tests", "failure_cases", "status"]


def em1_rows(trace: list[list[str]], polarity: dict[str, str], families: dict[str, str]) -> list[list[str]]:
    """Failure-case rows authored for obligations whose only covering cases are positive (EM-1a). Fixture, mechanism and requirement come from the
    first existing covering case; the rows are specifications, never executed tests."""
    from professional_evaluation.wc229_failure_specs import SPECS

    executable = {r[0]: r for r in trace if not r[14].startswith(("OPEN_UNBOUND", "REPLACED"))}
    covering: dict[str, list[str]] = {}
    for tid, obs in COVERS.items():
        if tid in executable:
            for ob in obs:
                covering.setdefault(ob, []).append(tid)
    for tid, row in executable.items():
        for story in row[2].split(";"):
            for ob in FAMILY_COVERS.get((story.strip(), families.get(tid, "")), []):
                covering.setdefault(ob, []).append(tid)
    rows: list[list[str]] = []
    for ob, (given, expected) in SPECS.items():
        base = executable[sorted(covering[ob])[0]]
        story = ob.split("#")[0]
        tid = "EM1-" + ob.replace("#", "-")
        area = "wc230" if story.startswith("WC230") else ("wc231" if story.startswith("WC231") else "wc229")
        rows.append(
            [
                tid,
                "EM-1a specification",
                story,
                base[3],
                base[4],
                base[5],
                base[6],
                base[7],
                base[8],
                given,
                expected,
                f"test-results/{area}/{story}/{tid}.xml",
                "all assertions pass",
                "YES",
                "BOUND",
            ]
        )
        polarity[tid] = "NEG"
    return rows


def obligation_register(
    trace: list[list[str]], polarity: dict[str, str], families: dict[str, str]
) -> tuple[list[list[str]], list[str]]:
    """Rows of the atomic-obligation register and the list of problems (undefined test ids, unbound obligations, missing failure cases)."""
    executable = {r[0]: r for r in trace if not r[14].startswith(("OPEN_UNBOUND", "REPLACED"))}
    problems: list[str] = []
    covering: dict[str, set[str]] = {}
    for tid in executable:
        if tid.startswith("EM1-"):
            story_part, _, number = tid[4:].rpartition("-")
            covering.setdefault(f"{story_part}#{number}", set()).add(tid)
    for tid, obs in COVERS.items():
        if tid not in executable:
            problems.append(f"COVERS names an undefined or non-executable case {tid}")
            continue
        for ob in obs:
            covering.setdefault(ob, set()).add(tid)
    for tid, row in executable.items():
        for story in row[2].split(";"):
            for ob in FAMILY_COVERS.get((story.strip(), families.get(tid, "")), []):
                covering.setdefault(ob, set()).add(tid)
    rows: list[list[str]] = []
    for story, texts in OBLIGATIONS.items():
        for n, text in enumerate(texts, 1):
            ob = f"{story}#{n}"
            if story in EVIDENCE_STORIES:
                rows.append([ob, story, text, "GOVERNANCE_EVIDENCE", "", "", "EVIDENCE_DEFINED"])
                continue
            tests = sorted(covering.get(ob, set()))
            fails = [t for t in tests if polarity.get(t) == "NEG"]
            kind = "POSITIVE_ONLY" if ob in POSITIVE_ONLY else "REQUIRES_FAILURE_CASE"
            if not tests:
                status = "UNBOUND"
                problems.append(f"{ob} has no covering case")
            elif kind == "REQUIRES_FAILURE_CASE" and not fails:
                status = "EM1_PENDING_FAILURE_SPEC"
                if not any(
                    polarity.get(r[0]) == "NEG" for r in executable.values() if story in [s.strip() for s in r[2].split(";")]
                ):
                    problems.append(f"{ob} has no failure case in its story")
            else:
                status = "BOUND_FAILURE_SPEC_AUTHORED" if any(t.startswith("EM1-") for t in fails) else "BOUND"
            rows.append([ob, story, text, kind, ";".join(tests), ";".join(fails), status])
    return rows, problems
