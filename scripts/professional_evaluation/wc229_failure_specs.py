# Implements: validation/evidence/wc229/registers/csa-acceptance-traceability.csv (rows EM1-*: EM-1a obligation-specific failure specifications for the 42 pending obligations)
# Constitutional basis: C-059 (Implementation Traceability)
"""Obligation-specific negative specifications. Each entry is the case that must FAIL, refuse or withhold for one atomic obligation; the mechanism, fixture and
requirement are inherited from the obligation's existing covering case. These are specifications, not executed tests."""

from __future__ import annotations

SPECS: dict[str, tuple[str, str]] = {
    "P1.1#1": (
        "Capacity is exhausted and the funnel shows an acquisition gap",
        "Diagnosis ranks capacity first and refuses to recommend acquisition work; a missing capacity figure yields an explicit unknown, never an invented ranking",
    ),
    "P1.2#1": (
        "A segment contains opted-out, unconsented or ineligible records",
        "They are excluded from the segment and the eligible count; a segment that would be empty is reported as empty, not padded",
    ),
    "P1.3#1": (
        "A competitor fact without a date, a source or a comparable unit",
        "The fact is rejected from the market view and listed as unsupported; nothing is invented to fill it",
    ),
    "P1.5#1": (
        "A presence audit asked to apply a correction directly",
        "No write is performed; only a proposal is produced and no completion is claimed without a receipt",
    ),
    "P1.6#1": (
        "A claim with weak, expired or missing evidence",
        "The claim is not accepted as supported; it is rejected or marked unsupported with the reason",
    ),
    "P1.8#1": (
        "An assignment needing a capability that is undeclared or unavailable",
        "Composition refuses the plan and states what is unavailable; nothing is silently substituted",
    ),
    "P1.9#2": (
        "An asset whose jurisdiction, business type or effective date does not match the relationship",
        "The asset is not applied; no mismatch is silently used",
    ),
    "P1.9#5": (
        "A reply with multiple questions in one turn or a tone breach of the T5 checks",
        "The T5 check fails the reply; the revision asks one question and keeps the owner's language",
    ),
    "P2.2#1": (
        "Copy or screenplay edited after its artifact digest was bound",
        "Approval is invalidated and the changed text needs a new digest and approval; no rendered-video claim is made",
    ),
    "P2.5#1": (
        "Identical creative output for two competing businesses, or output below the T8 rubric",
        "The uniqueness or rubric check fails the item and it is not offered for approval",
    ),
    "P2.6#1": (
        "A target media kind missing its lifecycle, formats, admission requirement or phase",
        "The media specification check fails; a kind with an incomplete row is not listed as supported",
    ),
    "P2.6#2": (
        "A media kind whose vendor or executor is missing is reported as implemented",
        "The report is refused; the kind is shown as dormant or unavailable with its gate",
    ),
    "P3.3#1": (
        "A promise made without tracking remaining entitlement, cost or contribution",
        "The campaign record is refused as incomplete; the missing field is named",
    ),
    "P3.4#3": (
        "An item that fails format preflight, or an item whose approval does not match the pinned version",
        "The item is blocked from dispatch with a closed reason code; the existing approval is not reused for a changed item",
    ),
    "P3.5#1": (
        "A campaign state transition with no owner, evidence or failure path, or an exception during dispatch",
        "The transition is refused; the exception stops dispatch and tells the owner",
    ),
    "P5.1#1": (
        "Two businesses with different facts receive near-identical search drafts",
        "The differentiation check fails and the draft is not offered; the unsupported execution is stated",
    ),
    "P5.1#2": (
        "A website brief receives a generic template not tied to the business's facts",
        "The differentiation check fails; the unsupported website execution is stated",
    ),
    "P5.1#3": (
        "A conversion brief diagnoses nothing about the business's own funnel",
        "The diagnosis is refused as undifferentiated; a change proposal needs the business's funnel facts",
    ),
    "P5.1#4": (
        "A lifecycle draft without consent state or with a send attempted",
        "Nothing is sent; the draft states consent and the check fails when consent is missing",
    ),
    "P5.3#1": (
        "An offer whose discount makes contribution negative",
        "The offer is judged unviable against contribution after discount and is not recommended",
    ),
    "P5.4#1": (
        "A paid-media test design without a cap or stop rule",
        "The design is rejected; unavailable components are never executed",
    ),
    "P6.1#6": (
        "A hire or renewal with no governed allowance grant, or a grant with no recorded basis",
        "No allocation exists without the governed path and its basis; a manual or missing grant is refused",
    ),
    "P6.7#3": (
        "A code path with a hard-coded tax rate, or a configuration with no rate in force",
        "The check fails; with no rate configured the dependent operation reports BLOCKED and invents no rate",
    ),
    "P6.8#2": (
        "Two concurrent reserves against one pool, and a replay of the same step identity",
        "Exactly one consistent outcome results; the replay changes nothing and a conflicting replay is detected and refused",
    ),
    "P6.8#3": (
        "A step that completes partly",
        "The unused remainder is released to the pool exactly once; completed cost is settled at actual and nothing is counted twice",
    ),
    "P6.8#8": (
        "Two activities of one component reserving under the same step identity",
        "The second is refused or treated as distinct only by a distinct step identity; no hold is overwritten",
    ),
    "P6.9#7": (
        "A prospect shown a capability that is dormant or unavailable without disclosure",
        "The prospect view check fails; the capability must be disclosed in plain words before hire with what exists today",
    ),
    "P6.11#10": (
        "An essential or urgent request when the allowance ceiling is reached",
        "The request is served and its actual cost attributed to the hire's period with a worst-case provision; no right is blocked by the ceiling",
    ),
    "WC230-S02#1": (
        "A termination command with no election field, and one with a preselected continuation",
        "The absent choice terminates immediately; a preselected or defaulted continuation is refused",
    ),
    "WC230-S03#1": (
        "Termination with unredeemed fee credit, and a suspension with earned credit",
        "The credit is refunded as money at termination; no earned credit lapses on suspension",
    ),
    "WC230-S04#1": (
        "Removal of a skill mid-period",
        "Billing for it stops at that instant with a pro-rata credit; a next-period-only change without the customer's choice is refused",
    ),
    "WC230-S05#1": (
        "A top-up lot at renewal while the hire lives, and one after termination",
        "The lot carries over while the hire lives; after termination no further consumption is allowed",
    ),
    "WC230-S05#2": (
        "Termination with a part-consumed lot, and a replayed refund",
        "Only the unused part is refunded in proportion, the consumed part is not, and the replay refunds nothing more",
    ),
    "WC230-S06#1": (
        "A hire in grace after a failed payment",
        "DMA stays reachable and continues approved items; any new cost-bearing production is refused",
    ),
    "WC230-S07#1": (
        "A refund credit above the original invoice, and a second credit note for one refund",
        "The excess credit is refused and exactly one credit note per refund exists, linked to the invoice, with tax reversed in proportion from configuration",
    ),
    "WC230-S07#3": (
        "A refund with a payment-processing fee",
        "The fee is recorded as a separate platform cost and is never deducted from refund principal",
    ),
    "WC230-S08#1": (
        "A termination pending under the old rule with no customer response",
        "The customer receives a notice; the default remedy applies from the original request instant unless the customer confirms continuing; none is left silently in the old state",
    ),
    "WC231-S01#1": (
        "A direct write of lesson text into the ledger row",
        "The write is refused by the database; text exists only in the payload store",
    ),
    "WC231-S03#1": (
        "Erasure of one lesson's text, and an erasure request naming another relationship",
        "The text is purged with an append-only erasure event and the proof row remains; the cross-relationship request is refused",
    ),
    "WC231-S05#1": (
        "An export for a relationship with erased text and another relationship's data present",
        "The export lists every learning item with erased text shown as erased and never includes another relationship's data",
    ),
    "WC231-S08#2": (
        "Results across goal revisions presented as a reconciliation",
        "A cross-revision comparison is refused as a reconciliation and is only allowed as an explicit governed comparison record",
    ),
    "WC231-S09#1": (
        "A successor reconciliation changing a figure the owner saw, and one for a figure never shown",
        "The owner is told the corrected figure with its reason in the first case; nothing is disclosed in the second",
    ),
}
