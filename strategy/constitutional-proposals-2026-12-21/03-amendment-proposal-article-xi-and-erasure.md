# Amendment Proposal: Reconciling Article XI (No Deletion) With Purge and Erasure

**Status:** PROPOSED DRAFT. Not ratified. Not governing. Nothing here changes `CONSTITUTION.md`, any Amendment, WC-213 or any runtime behaviour.
**Date:** 2026-12-21
**Prepared by:** Chief Enterprise Architect (Office 04), under the Founder's drafting authorisation of 2026-12-21 ("I authorise drafting, not ratification or implementation.")
**Decision owner:** Founder. The Constitutional Analyst's role is advisory.
**Number:** to be assigned by the Founder. Two series exist (see [04](04-amendments-001-002-status-reconciliation.md) section 3); this draft is cited by file.

## 1. The conflict

| Source | Text |
|---|---|
| `CONSTITUTION.md` Article XI, line 473 | "No evidence in any ledger may be retroactively modified or deleted." |
| `AMENDMENT-001` A001.4 | Retention by WAOOAW beyond the contractual retention period is prohibited; purge or transfer follows termination |
| `AMENDMENT-002` A002.3, A002.5 | Customer-scoped content is purged or transferred at the end of the retention period |
| `CONSTITUTION.md` Amendment A-004 | "Where law requires action inconsistent with a Constitutional Floor, the law prevails." |
| `CONSTITUTION.md` | contains no erasure provision |
| WC-213 and WC-174 requirements | R036 appends a deletion record on erasure; R045 removes context and ledger rows; R035 and R044 are part of the same dependency; WC174-R011 removes on the same basis |

The Floor, read plainly, forbids removing any ledger evidence. The purge and retention clauses require removal. A-004 settles only the case where law requires removal. A customer's own request, and a contractual purge not required by law, are not covered. The Analyst found this a conflict "on its face" (review, preliminary finding 5 and P5).

## 2. Two routes, and the recommendation

| Route | What it is | Strength | Weakness |
|---|---|---|---|
| **A. Amendment** (recommended) | Amend Article XI's floor and add a governed-removal rule | Resolves the conflict in the text itself; the only route that can authorise customer-requested erasure | Alters a Constitutional Floor, so the A-001 procedure applies: disclosure to all active customers, 90-day wait, prospective only, 90-day penalty-free termination window |
| **B. Written interpretation** under Article IX (Founder Rights, subject to the Right of Review) | The Founder reads "deleted" as not covering a governed purge | Faster, no waiting period | The word "deleted" is plain; an interpretation that reverses its plain meaning is easy to challenge and gives customers no notice |

**Recommendation: Route A** (confirmed by the Analyst's advisory review, Q2: the word "deleted" is plain, the Constitution itself and claim C-007 read it plainly, and only a new Constitution version changes a Floor), preceded by a legal review of the applicable data-protection obligations (not assessed here; I give no legal advice and have not verified any statute).

**Precedent to cite.** ADR-044 (Accepted 2026-08-06), Proof/Payload Decoupling, already holds this design for the audit sink: the sink keeps "zero PII, zero raw content" and a hash, is never updated or deleted, and the payload store is "erasable on Right-to-Erasure request". Claim C-060 (Minor Student Protection) already requires full deletion within 72 hours on a parent's request, so the tension is also between a ratified claim and C-007, not only between the amendments and Article XI.

*Revision 2 (2026-12-21):* the Analyst's advisory review (`reviews/R-2026-12-21-constitutional-analyst-package-review.md`, Q1 and Q2) was applied after checking ADR-044, C-060 and Article XI. The opening sentence now states a rule rather than a purpose test; "or permits" is gone (a platform-written contract cannot authorise removal of evidence that helps the platform); clauses 1, 4, 5, 6 and 7 are tightened; and the placement in a new Constitution version is stated.

## 3. Proposed text (draft for the Founder to amend)

> **Governed Removal.** Constitutional Floors protect the proof that something happened: who acted, what was done, when, under what authority and with what result. They do not forbid a governed removal of the *content* of customer-scoped evidence (the words, media, figures and identifiers a record holds) when the customer requests it, when the contractual retention period under Amendment 001 A001.4 or Amendment 002 A002.3 ends, or when applicable law requires it. The proof record always stays.
>
> A governed removal:
> 1. is made on the recorded request of the rights-holder (for an Organizational Customer, a verified Authorized Representative) or on a recorded contract or legal trigger, and is performed by the platform's recorded procedure, never by the professional concerned. The portable export is offered first (Article IX; Amendment 002 A002.5) unless the customer declines it;
> 2. removes content but never rewrites or reorders an earlier ledger entry; the chain of entries stays intact and verifiable;
> 3. appends, in the Constitutional Audit Ledger, a minimal non-content record that a removal occurred: when, the category of content, the scope, who requested it and on what basis, and who performed it. The record holds no removed content;
> 4. extends to every derived copy of the removed content that the platform holds (embeddings, indexes, caches, exports); backups and logs are removed when their own cycle ends; a copy WAOOAW cannot remove (for example a post already published on a third-party platform, or provider-side logs) is listed in the removal record and disclosed to the customer;
> 5. is deferred, and the deferral recorded, only while a legal hold, an open dispute (including a grievance or appeal under Amendment 001 A001.5) or an open Constitutional Review requires the evidence to be kept. A hold needs a named basis, a decision-maker other than the operator, a review date, and notice to the customer unless law forbids; when the basis ends, the removal proceeds. An open incident alone is not a basis;
> 6. never removes the proof record of: the grant, modification, revocation or suspension of an authority or delegation; an Emergency Stop or customer override; an approval, confirmation, rejection or consent (the act, who gave it, when, the item and version, and any digest that cannot reveal the content); an action the professional performed (what, when, under what authority, with what status); or an audit entry. It may remove the content those records refer to, unless clause 5 applies. A digest is kept only if it cannot reveal short or guessable content; otherwise the item identifier and version are kept;
> 7. never applies to the Professional Experience Ledger, whose export and transfer are governed by Amendment A-002 and Amendment 002; but an entry that contains raw customer data or can be traced to a customer is not derived knowledge under Amendment 002 A002.2, takes no protection from this clause, and is corrected by a recorded removal.
>
> A customer-requested removal is a voluntary suspension, by the rights-holder alone, of the right to audit the ledger completely (Article IX), subject to constitutional review. A correction to evidence is not a removal. It appends a superseding entry; the earlier entry is marked superseded and is kept.
>
> **Placement.** The Article XI line itself carries the exception, so no reader finds the old line alone: "No evidence in any ledger may be retroactively modified or deleted, except a governed removal of the content of customer-scoped evidence under Article XI.1, which never removes the proof record." Because only a new version of the Constitution changes a Floor (line 487), the Founder authorises this as a new Constitution version (the current text is Version 1.2). Until it takes effect, removal is by Amendment A-004 (law prevails) only.

## 4. Questions the Founder (and the Analyst) must settle

| # | Question |
|---|---|
| 1 | Is clause 6 now right (proof record kept, content removable, approvals kept as proof)? Which side does an approver's own free-text comment fall on? |
| 2 | A customer may request removal at any time under this draft (C-060 already requires it for a minor). Is that the intended reach for adults? |
| 3 | Is the minimal non-content record (clause 3) enough where the fact of the customer's engagement is itself sensitive? Whether any personal data in an audit entry must itself be minimised is a **legal** question. |
| 4 | Does the amendment "reduce rights", "alter a Floor" or "expand platform commercial authority"? It alters a Floor, so the A-001 procedure applies on the Analyst's reading. The Founder decides whether it also reduces rights. |
| 5 | A-001 requires the proposal to cite a Constitutional Discovery, Precedent, Audit finding or Production Incident. The Analyst's review (`reviews/R-2026-12-21-constitutional-analyst-article-vi-review.md`) records the conflict and may serve as the Audit finding, if the Founder so designates. |
| 6 | Customer-facing wording and the way existing customers are told (the 90-day disclosure) are the Business Architect's and the Founder's decisions, not drafted here. |

## 5. What this does not do

- It does not change WC-213. R035, R036, R044, R045 and WC174-R011 stay an **unresolved constitutional dependency**. WC-224 never invokes, implements, inherits or tests them, and its Milestone C reuses only append-only recording and replay. If that cannot be separated, Milestone C stops and returns to the Founder.
- It does not authorise any erasure, purge or deletion behaviour now.
- It does not decide the legal question. That review is separate.

## 6. If ratified

Existing WC-213 requirements would be reviewed against the final text in a separate Work Contract the Founder authorises; none is drafted here.
