# Amendment Proposal: Rule F, Bounded Standing Confirmation (formerly "Bounded Delegated Authority")

**Revision 2 (2026-12-21):** the Constitutional Analyst's advisory review (`reviews/R-2026-12-21-constitutional-analyst-package-review.md`, Q4) was applied after the author checked each correction against the Constitution text, ADR-069 section 3 and C-001/C-048/C-060. Changes: the title (Article III says "Authority is not a setting", so the draft no longer calls the delegation "authority"); clause 3 (no expenditure at all); clause 4 (visibility); clause 6 (cessation halts queued actions, covers any holder of the stop right, fails closed); clause 7 (separate act, subject to review, C-048 anti-steering); clause 8 (no dependence on a changeable "governing standard", guards lifted only by the Founder, default-deny list). It is still a proposal.

**Status:** PROPOSED DRAFT. Not ratified. **Rule F is not usable at runtime, in any Work Contract, skill or configuration, until ratified.** It is excluded from the Founder Resolution ([01](01-founder-resolution-principles-1-8-rules-A-E.md)).
**Date:** 2026-12-21
**Prepared by:** Chief Enterprise Architect (Office 04), under the Founder's drafting authorisation of 2026-12-21
**Decision owner:** Founder. The Constitutional Analyst's role is advisory.
**Number:** to be assigned by the Founder (cite by file; see [04](04-amendments-001-002-status-reconciliation.md) section 3).

## 1. Why an amendment

Rule F lets a customer give the professional a standing, bounded authority so that it can act without per-act confirmation. The Constitutional Analyst found (review, Q2) that:

- authority today is "continuously licensed through constitutional evidence" and is not a setting (Articles III and IV);
- no professional may exceed its licensed authority "regardless of customer instruction" (Article XI, line 471);
- a customer-originated, standing grant of authority is a new mechanism the Constitution does not contain;
- a grant that survived an Emergency Stop would breach "complete cessation on human command" (line 477);
- a default, bundled or pre-selected grant would breach the rule that rights cannot be waived by contract, commercial agreement or platform configuration (line 385). A grant is lawful only as a voluntary suspension by the rights-holder alone (line 387).

## 2. Founder decision that now bounds this draft

On 2026-12-21 the Founder decided, in writing (calendar approval rule, "adopt the second version"):

> A customer-approved calendar item counts as per-item confirmation when the approval identifies the exact content and approved version, the channel and destination, and the publication timing. It applies only to that exact item and version. A replacement, a material creative change, a different destination, additional expenditure or an unrelated action requires its own applicable approval.

Consequences for this draft:

1. **That rule is not standing authority.** An approved calendar item is per-act confirmation of a named item. It does not relax confirmation; it satisfies it. It needs no constitutional amendment on its face. The Analyst should confirm that reading (see [00](00-package-index-and-decision-register.md)).
2. **Rule F stays separate.** A standing authority is a grant that suspends per-act confirmation for a class of actions. It cannot be inferred from a calendar approval.
3. **A standing authority never relaxes exact-item confirmation, and never overrides `PublishSandboxOnly`** (the sandbox guard `PublishSandboxOnly`, extended to other executors by ADR-069, which keeps publication in the sandbox until it is lifted). This restriction accompanied the version the Founder adopted. **Confirmed by the Founder, 2026-12-21:** it was part of the authority decision. It stays in this proposal, and Rule F remains unusable unless and until ratified.

## 3. Proposed text (draft for the Founder to amend)

> **Bounded Standing Confirmation (delegated confirmation).** An Authorized Representative or an individual Customer (Amendment 001, A001.2) may, by an explicit and knowing recorded act, delegate to a Digital Professional the customer's per-act confirmation for a bounded scope of actions and a stated period. It is not authority: it never raises the professional's licence, and the professional's authority remains continuously licensed through constitutional evidence (Article III: "Authority is not a setting").
>
> 1. **Inside the licence.** The delegation operates only inside the professional's currently licensed authority (Article XI) and never raises that licence (Articles III and IV).
> 2. **Defined scope.** It names the activities, channels, objects and limits it covers, and a validity period. Anything not named is not delegated.
> 3. **Limits.** It is bounded by the professional's licence, the hired package and applicable policy. It never authorises expenditure. Expenditure is authorised only by the customer's separate spending authorisation and, where required, exact-item confirmation.
> 4. **Record and visibility.** The grant, each exercise, any modification, revocation and suspension are recorded in the Constitutional Audit Ledger as authority events (Article VI). The active delegation, its scope and its remaining period are visible to the customer at any time, and each exercise is reported to the customer promptly.
> 5. **Revocation and expiry.** It is revocable at any time by the customer, expires, and requires renewal (Article III). For an Organizational Customer any Authorized Representative may revoke it.
> 6. **Suspension and cessation.** A human command to stop or override suspends the delegation at once. That covers an Emergency Stop by anyone holding that right (for an Organizational Customer, any employee with platform access, Amendment 001 A001.3; for a minor, the guardian), and an override by the customer. On such a command every action initiated under the delegation and not completed, including scheduled and queued actions, halts, and no action under it proceeds. If the stop state or the authority record cannot be read, the delegation is treated as suspended. It resumes only on a fresh explicit authorisation by the rights-holder given after the stop, never automatically and never by a rule agreed in advance.
> 7. **Voluntary and never a default.** It is a voluntary suspension of per-act confirmation by the rights-holder alone (Article IX), given in a separate act that is not part of any other agreement or prompt, and it remains subject to constitutional review. It is never a default, a pre-selected option, a bundled term or a commercial condition. No service level, price or availability may depend on it, and the professional may not present it as a default or steer the customer towards it (C-048).
> 8. **What a delegation never covers.** It never replaces an exact-item confirmation required, at the time of the act, by the Constitution, a governing standard or a Founder decision in force. It never lifts, and is never evidence to lift, a sandbox, publication or kill-switch guard (including `PublishSandboxOnly` and any `SandboxGuard`); only the Founder lifts a guard, by that guard's own recorded act. It never covers an irreversible act, expenditure, a financial transaction, communication to a minor, or any act in a minor's or an investor's engagement, unless the Founder lists that class of act in writing as eligible. It never overrides a Permission Engine or Constitutional Engine refusal.
> 9. **Recommendation is not authority.** A recommendation by the professional never creates execution authority.

## 4. Questions the Founder (and the Analyst) must settle

| # | Question |
|---|---|
| 1 | Does Rule F "reduce rights" or "expand platform commercial authority"? The Analyst advises treating it as triggering the A-001 procedure (disclosure, 90-day wait, prospective only, penalty-free termination window) unless shown otherwise. |
| 2 | Clause 8 now makes the default **deny**: no irreversible act, expenditure, financial transaction, communication to a minor, or minor's or investor's engagement is eligible unless the Founder lists that class in writing. Is that the intended reach? |
| 3 | Authorised Representatives: up to five may act independently (A001.2). The draft lets any one revoke and requires the granting party to renew. Is that the right rule? |
| 4 | Answered by clause 8's default-deny list (the Founder may add or remove classes). |
| 5 | A-001 requires a Constitutional Discovery, Precedent, Audit finding or Production Incident. The Analyst's review may be designated as the Audit finding. |

## 5. What this does not do

- It authorises no standing authority, delegation tooling, Work Contract or code.
- It does not change the calendar rule decided on 2026-12-21, which already works without it.
- It does not decide any act's eligibility.
