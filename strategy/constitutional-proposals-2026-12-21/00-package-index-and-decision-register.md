# Constitutional Proposal Package: Index, Analyst Review Recommendation and Decision Register

**Status:** PROPOSED DRAFTS. Nothing in this package is ratified, issued or governing. The package changes no constitutional file, no Work Contract, no ADR and no runtime behaviour.
**Date:** 2026-12-21
**Prepared by:** Chief Enterprise Architect (Office 04)
**Authority to draft:** the Founder, 2026-12-21: "Go. Prepare the constitutional proposal package. I authorise drafting, not ratification or implementation." and "Keep the Analyst's role advisory. Do not represent the drafts as ratified, and do not activate Rule F or change WC-213 erasure behaviour."

## 1. What is in the package

| # | Item | File | State |
|---|---|---|---|
| 1 | Founder Resolution: principles 1 to 8 and rules A to E | [01](01-founder-resolution-principles-1-8-rules-A-E.md) | Draft for the Founder |
| 2 | Amendment: Rule F, bounded delegated authority | [02](02-amendment-proposal-rule-f-delegated-authority.md) | Draft; not usable until ratified |
| 3 | Amendment: Article XI against purge and erasure | [03](03-amendment-proposal-article-xi-and-erasure.md) | Draft; needs the Analyst's and a legal review |
| 4 | Status of Amendments 001 and 002 against the evidence | [04](04-amendments-001-002-status-reconciliation.md) | Finding; closed by the Founder on 2026-12-21 |
| 5 | Independent Analyst review | `reviews/R-2026-12-21-constitutional-analyst-package-review.md` | Done 2026-12-21 (advisory); corrections applied to 01, 02, 03 (revision 2) |
| 6 | Decision register for ADR-069 decision 6 and ADR-070 | section 4 below | Register |
| 7 | A-001 test of Amendments 001 and 002; check of WIOM, GEOM and AVD-001 | [05](05-a001-procedure-test-and-wiom-geom-avd001-check.md) | Finding; the Founder closed it on 2026-12-21 |
| 8 | Prospective scope for Amendment 002's derivation permission | [06](06-amendment-002-prospective-scope-proposal.md) | Proposal; **approved by the Founder as Decision B (2026-12-21)**; changes no constitutional text; the header edit and notice await separate authorisation |

Order I recommend the Founder reads them: 04 first (it decides whether everything else rests on ratified text), then 01, then 03 and 02.

## 2. Decisions the Founder made on 2026-12-21 and how they are recorded

| Decision | State | Recorded in |
|---|---|---|
| Calendar approval rule (second version) | **Decided** | Proposal section 8 row 7; design roadmap section 13; [01](01-founder-resolution-principles-1-8-rules-A-E.md) section 4; [02](02-amendment-proposal-rule-f-delegated-authority.md) section 2 |
| Hybrid package model | **Decided** as a product architecture rule; kept out of the Resolution (principle 7 unchanged) | Proposal section 8 row 5; design roadmap section 13; [01](01-founder-resolution-principles-1-8-rules-A-E.md) section 4 |
| `PublishSandboxOnly` restriction in Rule F | **Confirmed** as part of the authority decision; Rule F stays unusable until ratified | [02](02-amendment-proposal-rule-f-delegated-authority.md) section 2 |
| Status of Amendments 001 and 002, WIOM, GEOM (base text), AVD-001 | **Decided (Founder, 2026-12-21):** all five ratified now; the July 2026 records are superseded; Amendment 002 effective on ratification (A-001 90-day rule not treated as triggered) | [04](04-amendments-001-002-status-reconciliation.md), [05](05-a001-procedure-test-and-wiom-geom-avd001-check.md); record in PR #741 (open, not merged) |
| Constitutional package | **Drafting authorised** (not ratification, not implementation) | This package |
| Milestone B | Not authorised; the test business is the one input needed | `strategy/FOUNDER-PROPOSAL-2026-12-21-wc224-milestone-b-proposed-decisions.md` (PR #740) |

The hybrid package decision does not approve prices, Starter quantities, advertising budgets or spending permissions. `architecture/reference/` commercial documents (for example the bundle definitions) were not edited; aligning them is a separate step the Founder has not authorised.

## 3. Recommendation: independent Constitutional Analyst review (advisory)

The Analyst advises. It does not ratify, and the Founder's decision and the constitutional record stay separate.

| Point | Recommendation |
|---|---|
| Whether | Yes, once, after the Founder reads 04. A first review (`reviews/R-2026-12-21-constitutional-analyst-article-vi-review.md`) checked the earlier proposal; this one reviews the drafted instruments |
| Questions | (1) Does draft [03](03-amendment-proposal-article-xi-and-erasure.md) preserve the Floor's purpose, and is its line between customer content and constitutional evidence right? (2) Is Route A (amendment) better than Route B (interpretation)? (3) Does the Resolution [01](01-founder-resolution-principles-1-8-rules-A-E.md) stay a restatement, or does any sentence change an obligation, particularly rules B and E? (4) Does [02](02-amendment-proposal-rule-f-delegated-authority.md) meet the Floors on override, cessation and non-waiver? (5) Does the Founder's calendar rule need an amendment, or is it per-act confirmation of a named item? (6) Does either amendment trigger the A-001 procedure? |
| Not asked | Whether to ratify; any ruling on applicable law (a legal review is separate) |
| Open items the Analyst could not verify last time | C-001, C-048 and C-060 are not in `CONSTITUTION.md`. They must be located, or the references corrected, before any reliance |
| Form | One written review file, advisory; the Founder authorises the run, as before |

## 4. Decision register: ADR-069 decision 6 and ADR-070

Both remain unaccepted. This register accepts neither.

| Item | Current state | What accepting it means | What declining it means | Founder's choice |
|---|---|---|---|---|
| **ADR-069 decision 6** (safe-direction pauses: a durable journal and one named exception to "no provider call without a CE decision id", for pauses only) | PROPOSED. Severable; the rest of ADR-069 is ACCEPTED (2026-12-21). The ADR itself says: "If the Founder does not accept this decision, the stricter rule stands" | A pause (never an activation or change) can be sent while the Constitutional Engine is down, citing the approved action that carried the stop rules; evidence is journaled first and submitted on recovery | No provider call without a CE decision, including a pause; the provider-side spend cap and an alert bound the exposure | **Open.** Not decided in this package |
| **ADR-070** (the conversation layer: router, owner message, voice composer, journey planner, language; extends ADR-043 and TB-11; amends ADR-029 as Amendment 4) | PROPOSED, "Founder acceptance required". Constitutional claims it cites: C-049, C-062, C-078, C-069, C-001, C-091, C-051, C-031 | The platform's conversation layer composes every owner message in one voice; a skill returns structure, not prose | The conversation layer stays as today | **Open.** Not decided in this package |

Both bear on the persistent-professional design but neither blocks WC-224's first proof. A decision on ADR-070 would be easier after the Analyst's review of the Resolution, because principle 5 and the conversation layer meet at continuity of context.

## 5. What is deliberately not in the package

Ratification wording for customers; the 90-day disclosure text; any Work Contract for erasure or standing authority; any change to WC-213; any edit to `CONSTITUTION.md`, `GENESIS.md`, `ROADMAP.md`, either Amendment file, any ADR or any commercial document.

## 6. Open Founder decisions after this package

1. ~~Whether 04's outcome is A or B~~ Closed 2026-12-21: ratified now (see section 2).
2. Adopt, amend or decline the Resolution draft [01]; confirm its number.
3. ~~Whether to run the Analyst review~~ Done 2026-12-21; its advice is applied to drafts 01, 02 and 03.
4. Route A or B for Article XI (the Analyst advises Route A), and whether to commission the legal review.
5. Whether Rule F proceeds now or waits until standing authority has a first customer need.
6. ADR-069 decision 6 and ADR-070.
7. ~~Decision B~~ Approved 2026-12-21 as a proposal ([06](06-amendment-002-prospective-scope-proposal.md)). Still open: authorise the Amendment 002 header edit, the customer notice and the engineering controls.
