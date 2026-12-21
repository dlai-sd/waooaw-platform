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

**Recommendation: Route A**, preceded by the Analyst's independent review and a legal review of the applicable data-protection obligations (not assessed here; I give no legal advice and have not verified any statute).

## 3. Proposed text (draft for the Founder to amend)

> **Governed Removal.** Constitutional Floors protect evidence from alteration or removal that conceals, falsifies or defeats accountability. They do not forbid a governed removal of the *content* of customer-scoped evidence that the Employment Contract, the customer's rights under Article IX, or applicable law requires or permits.
>
> A governed removal:
> 1. is performed only through a recorded procedure, never by the professional concerned or by the platform acting alone;
> 2. removes content but never rewrites or reorders an earlier ledger entry; the chain of entries stays intact and verifiable;
> 3. appends, in the Constitutional Audit Ledger, a minimal non-content record that a removal occurred: when, the category of content, the scope, the authority for it and who performed it. The record holds no removed content;
> 4. extends to every derived copy of the removed content that the platform holds (embeddings, indexes, caches, exports) except as a documented legal hold requires;
> 5. is deferred, and the deferral recorded, while a legal hold, an open dispute, an open Constitutional Review or an open incident requires the evidence to be kept;
> 6. is never used to remove evidence of an authority grant, an Emergency Stop, a customer override, an action the professional performed, or an audit entry. These are constitutional evidence, not customer content;
> 7. never applies to the Professional Experience Ledger, whose export and transfer are governed by Amendment A-002 and Amendment 002.
>
> A correction to evidence is not a removal. It appends a superseding entry; the earlier entry is marked superseded and is kept.

## 4. Questions the Founder (and the Analyst) must settle

| # | Question |
|---|---|
| 1 | Does clause 6 draw the line correctly: what is "customer content" (removable) against "constitutional evidence" (not removable)? Which side do the customer's own recorded words and an approval record fall on? |
| 2 | Should a customer be able to request erasure at any time, or only on termination and by law? The draft permits both and leaves the contract to set the rest. |
| 3 | Is the non-content record in clause 3 enough where the fact of the customer's engagement is itself sensitive? |
| 4 | Does the amendment "reduce rights", "alter a Floor" or "expand platform commercial authority"? It alters a Floor, so the A-001 procedure applies on the Analyst's reading. The Founder decides whether it also reduces rights. |
| 5 | A-001 requires the proposal to cite a Constitutional Discovery, Precedent, Audit finding or Production Incident. The Analyst's review (`reviews/R-2026-12-21-constitutional-analyst-article-vi-review.md`) records the conflict and may serve as the Audit finding, if the Founder so designates. |
| 6 | Customer-facing wording and the way existing customers are told (the 90-day disclosure) are the Business Architect's and the Founder's decisions, not drafted here. |

## 5. What this does not do

- It does not change WC-213. R035, R036, R044, R045 and WC174-R011 stay an **unresolved constitutional dependency**. WC-224 never invokes, implements, inherits or tests them, and its Milestone C reuses only append-only recording and replay. If that cannot be separated, Milestone C stops and returns to the Founder.
- It does not authorise any erasure, purge or deletion behaviour now.
- It does not decide the legal question. That review is separate.

## 6. If ratified

Existing WC-213 requirements would be reviewed against the final text in a separate Work Contract the Founder authorises; none is drafted here.
