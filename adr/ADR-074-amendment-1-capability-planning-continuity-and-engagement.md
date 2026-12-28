# 3. ADR-074 Amendment 1: ACCEPTED

**Status: ACCEPTED by the Founder on 2026-12-27** (C-031). Parent: ADR-074. Acceptance statement: "I explicitly accept the four reviewed architectural amendments prepared under WC-229: ADR-066 Addendum 1, ADR-068 Amendment 1, ADR-069 Addendum 1 and ADR-074 Amendment 1. (Founder decision of 2026-12-27, recorded in the session; no unreviewed substantive change.)"

**Text provenance:** the exact reviewed text of `validation/evidence/wc229/wc229-adr-amendment-texts-for-review.md` (SHA-256 `cb356ccc0b29691b49fee79a5c332852a26891ee139ecddecd59b5f1ed3ed209`), merged by pull request #768. Extracted verbatim by `scripts/professional_evaluation/wc229_adr_acceptance.py`; no wording was changed. Acceptance of this text issues no price, package, instrument or admission, and authorises no deployment.

## Text: 3. ADR-074 Amendment 1: continuity mode, urgent advisory and plan validation (amends ADR-074 decisions 1 and 4)

**Authority:** C-051, C-049, C-048, C-001, AD-022, ADR-065, ADR-066 decision 6.
1. **Continuity mode.** BP selects the component at dispatch: the conversation envelope while funded; otherwise `CONTINUITY_RESERVE`; otherwise a platform-composed notice. BP sets `engagementMode` (`ACTIVE_BOUNDED`, `CONTINUITY_BOUNDED`, `ESSENTIAL_ONLY`) in the existing envelope and PR's `EngagementPolicy` honours it. Tier selection follows AD-022 for the prompt class and ADR-065 decision 4 (one tier down at most, stated in the result); brevity is a layer-6 limit; a plain disclosure line is shown to the owner.
2. **Essential set.** Stop, pause, resume, terminate, approve, reject, status and platform-composed notices are deterministic (a data-driven essential-intent table ahead of model classification) and are never metered or blocked.
3. **Unmetered urgent advisory.** Urgent, safety and escalation advice is never refused for allowance exhaustion; it follows a platform-composed unmetered path that routes to a human; its cost is a recorded platform cost.
4. **Exhaustion.** When the continuity component is exhausted the owner receives a platform-composed notice (no inference); an urgent request raises `ESCALATE`; the essential set remains live.
5. **Plan validation port.** The planner's `PLAN` output of type `CAPACITY_PLAN` is validated by a reusable port before the owner sees it: planned units plus reserve not above the pool; activities within admitted capability, consent and channel; bounds read from the professional's declaration (delegated reallocation 25 percent, on-demand reserve 20 percent, experiment cap 15 percent, configurable); every item cites objective and evidence; owner vetoes binding. The port contains no professional-specific identifier.
6. **Decision trace.** Plan versions, delegated reallocations and engagement modes are recorded in the replayable turn record.

### Review closure additions to this amendment (part of the reviewed text)

- **ADR-074 Amendment 1.** The customer owns the objective and DMA is accountable for pursuit and recommendations.
