# WC-229 review requests to the Enterprise Architect and the Chief Solution Architect

> **Revision 2 note.** This file is the original request. The evidence-backed, item-by-item decision packages (including EA-8 and EA-9, which are new, and the Chief Business Architect and Founder items) are in `wc229-institutional-decision-packages.md`, which supersedes it for answering. EA-2 and EA-6 are answered by repository evidence (ADR-071 section A.1; R034 rewritten) and now only need confirmation; CSA-1 bindings were produced by the author and need confirmation. **No office has answered.**

**Requested by:** the Founder (direction of 2026-12-27: "engage EA and CSA ... one single pass ... clear and loud specific review requests").
**Prepared by:** Platform IT Expert (Office 10), as author. This file asks; it does not answer for either office and records no decision of theirs.
**Contract under review:** `work-contracts/WC-229-dma-professional-competency-upgrade.md` (proposed number) with its specification, registers and simulation. Baseline `origin/main` `eef75e34d`.
**Status:** Preparation only. These reviews do not authorise implementation, paid evaluation, deployment, admission or activation.

## Why these two offices

The contract touches architecture boundaries it must not decide itself: reusable-versus-professional ownership of new mechanisms (R033), the closed proposal vocabulary (ADR-071), the improvement ledger (ADR-068), the media and cost paths (ADR-061, 063, 066), and a six-slice implementation plan that a Solution Architect must make implementable without invention. The Enterprise Architect owns the first set; the Chief Solution Architect owns the second.

## One pass, one reply

Each office answers **once**, per item, in this form: **(1) decision or answer; (2) evidence read; (3) the exact contract or specification section that must change; (4) residual risk; (5) whether it blocks implementation.** Do not redesign the six cores. If an item cannot be answered from the repository, say what is missing; do not guess. Unanswered items stay open and the Founder sees them as open.

## A. Enterprise Architect: DECISIONS NEEDED

| # | Question (loud) | Why it cannot be decided by the author | Contract hook |
|---|---|---|---|
| **EA-1** | **Who owns daily observation collection and metric identity and aggregation: a reusable PR or BP mechanism, or DMA?** Research puts collection, unit/population/interval comparability, corrected-value replacement and cumulative-versus-incremental handling in one list. The author classes them as reusable (R) with a DMA-owned metric dictionary | Placing them wrongly breaks R033, the non-compensable separation rule | P4.1, P4.2, R017, R018, R033 |
| **EA-2** | **Do the economics envelope (P1.4), experiment brief and verdict (P4.5), and review and diagnosis reports (P4.3, P4.4) need new proposal kinds or payload types under ADR-071, or do they fit existing kinds?** | ADR-071 closes the vocabulary; extending it is an architectural act | P1.4, P4.3, P4.5, R007, R019, R021 |
| **EA-3** | **Do lesson applicability, confidence, measurement scope and supersession fit the ADR-068 improvement ledger as it is, or is a minimal compatible extension needed?** The research asks for the minimum compatible extension if the schema is insufficient | The ledger is a BP aggregate; a field change crosses cores | P4.6, R022 |
| **EA-4** | **Where does the 60 percent margin cap sit?** Existing `margin_watch` checks recipe cost floors against price; `employed_spend` holds and settles inside a turn allowance; ADR-066 owns the credit guard. Measured monthly delivery cost per hire is not tracked. Is the cap a WBE responsibility (report-only first, then enforce), and how does it relate to C-043 and CE | Margin policy is Founder-set (C-089); enforcement placement is architecture | P6.1, P6.2, R028, R029 |
| **EA-5** | **Video, avatar and voice.** AIR media has one real vendor (`gemini_image`). Bundle text promises reels, avatar and voice. Does an additional media vendor class need an ADR amendment (ADR-061, 063), and may the contract defer it as written | A new provider class is architectural; the promise is a Founder matter (FD-5, FD-6) | P2.4, R013, D-07 |
| **EA-6** | **Confirm the competency lens is not a manifest entity**: 23 competencies are acceptance lenses over the 41 skills (ADR-064), no skill added, removed or renamed, no catalogue size target. Confirm no ADR change | Prevents a competency catalogue from becoming a parallel registry | R034, registers |
| **EA-7** | **Mandate routing.** Recording the 60 percent floor (C-089) and reconciling Starter, Runner, Winner entitlements and fees are Founder and commercial matters. Does either need the Chief Business Architect before the Founder decides | The author must not route a pricing decision around its owner | FD-3, FD-5, P0.2 |

## B. Chief Solution Architect: SPECIFICATION AND READINESS NEEDED

| # | Request (loud) | Contract hook |
|---|---|---|
| **CSA-1** | **Bind P0.1.** For each of 23 competencies and 41 skills: exact skill version, source path, declaration, existing test. Map every field of the shared contract (specification section 4) to the existing planner, proposal, ledger and spend schemas. **No new envelope** | P0.1, R001 |
| **CSA-2** | **States, failures, idempotency, retry** for P3.2 (uncertain publication, no blind retry), P4.1 (schedule idempotency, replays, interruptions) and P4.2 (late corrections replacing values). Map draft, approved, executing, confirmed, failed, uncertain to existing lifecycle states | P3.2, P4.1, P4.2 |
| **CSA-3** | **Data contracts** for metric identity (metric, unit, population, numerator, denominator, interval, timezone, source, freshness, revision, aggregation type), missing-data representation (unavailable is not zero) and evidence provenance classes | P4.2, R018 |
| **CSA-4** | **Experiment feasibility.** What is "controlled assignment" under current audience, entitlement and approval tooling, and what must be labelled exploratory | P4.5, R021 |
| **CSA-5** | **Migration and rollback per story class**, with the command, owner and gate for each; version pin and compatibility rules; in-flight work items, scheduled items and cost holds | P6.4, R031, spec section 8 |
| **CSA-6** | **Cost attribution path.** Where reservation, settlement and uncertain-exposure references flow from a costed tool step to the cap, counted once, with infrastructure share and payment fees | P6.1, R028 |
| **CSA-7** | **Implementation-readiness test.** Can the Platform IT Expert start P1.1 and P6.1 without inventing a foundation, path, API, identity or authorisation boundary, state transition, retry rule, ownership, observability, test, rollout or rollback? List every gap | all |
| **CSA-8** | **Security and consent data flow** for audience segments, lead data minimisation, external-text injection and erasure on every new path | P1.2, P5.2, P6.5, R032 |

## C. What the author already decided (challenge any of it)

Dispositions in `validation/evidence/wc229/registers/competency-register.csv`; sequence P0 to P6; reuse of existing PR, BP, DMA, AIR, WBE owners; deferral of video and paid media; replacement of the gross-fee cases; no new service, store or engine.

## D. What neither office is asked to do

Approve or merge the contract; authorise spend, publication or activation; change a package, price or policy; close any WC-228 obligation; review the research itself (the research author reviews that separately against revision 69).

## E. Return

Each office replies in the pull request or a committed response file that cites this file's item numbers. The author incorporates the replies in one repair pass and returns the revised commit and the delta to the Founder.
