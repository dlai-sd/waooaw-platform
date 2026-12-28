# 4. ADR-069 Addendum 1: ACCEPTED

**Status: ACCEPTED by the Founder on 2026-12-27** (C-031). Parent: ADR-069. Acceptance statement: "I explicitly accept the four reviewed architectural amendments prepared under WC-229: ADR-066 Addendum 1, ADR-068 Amendment 1, ADR-069 Addendum 1 and ADR-074 Amendment 1. (Founder decision of 2026-12-27, recorded in the session; no unreviewed substantive change.)"

**Text provenance:** the exact reviewed text of `validation/evidence/wc229/wc229-adr-amendment-texts-for-review.md` (SHA-256 `cb356ccc0b29691b49fee79a5c332852a26891ee139ecddecd59b5f1ed3ed209`), merged by pull request #768. Extracted verbatim by `scripts/professional_evaluation/wc229_adr_acceptance.py`; no wording was changed. Acceptance of this text issues no price, package, instrument or admission, and authorises no deployment.

## Text: 4. ADR-069 Addendum 1: capability admission procedure (extends ADR-069 and ADR-063 decision 4)

1. **Procedure for any new operation:** (a) if its effect class is `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST` or `RESERVATION`, or it is a deletion or a new executor, an ADR addendum by the Enterprise Architect; otherwise a publication-contract amendment by the Solution Architect; (b) the closed operation list and the `REAL_WORK_EXECUTE_STEP` binding; (c) a `SandboxGuard` family on by default, lifted only by the Founder per family, relationship and environment; (d) Thread Catalog entries before any cost (C-091); (e) skill block `operations[]` and `billingComponents`; (f) manifest digest admission (ADR-064); (g) Founder lift.
2. **Candidates, in dependency order (none admitted by this addendum):** Instagram carousel and reel formats and caption limits; Facebook media; website publish; audience upload and deletion; Google Ads execution. Website publish, audience upload and Google Ads each need their own addendum and, where named, counsel.
3. **Format validation** (admitted operations): unsupported media type, asset count or caption length is refused before any provider call with a disclosed reason, inside pre-flight.
