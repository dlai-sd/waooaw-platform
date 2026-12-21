# Test of the A-001 Procedure for Amendments 001 and 002, and a Check of WIOM, GEOM and AVD-001

**Status:** FINDING, now acted on. The Founder's closure is in section 5. It ratifies nothing by itself; the ratification record is PR #741.
**Date:** 2026-12-21
**Prepared by:** Chief Enterprise Architect (Office 04), at the Founder's request ("yes please") of 2026-12-21
**Decision owner:** Founder
**Limits:** I am not the Constitutional Analyst and this is not legal advice. I have not checked how many real (non-synthetic) active customers exist, which decides how heavy disclosure would be.

## 1. What is being tested

`CONSTITUTION.md` Amendment A-001 (Amendment Governance, lines 735 to 757) requires disclosure to all active customers, a 90-day wait, prospective-only effect and a 90-day penalty-free termination window for an amendment that **reduces rights**, **alters a Constitutional Floor**, or **expands platform commercial authority**. It also says an amendment must cite a Constitutional Discovery, Precedent, Audit finding or Production Incident.

## 2. Result

| Test | Amendment 001 (organisation customers) | Amendment 002 (derived knowledge) |
|---|---|---|
| Cites a Constitutional Discovery | Yes: "Constitutional Discovery That Triggered This Amendment" (RepoNav, tension T-01) | Yes: the same section (tension T-03) |
| Reduces a right | **No.** It extends Article IX to organisations; A001.6 says it reduces no right and prefers the reading that protects the individual; it gives employees an Emergency Stop right | **Arguably yes, in a narrow way.** A002.1 and A002.2 let a professional keep anonymised knowledge derived from a customer's data, and A002.4 requires a customer's consent only for *customer-specific* derived knowledge. The customer gains no say over *general* knowledge learned from their work. Before the amendment the Constitution said nothing either way |
| Alters a Floor | **Possibly, through A001.4.** It requires WAOOAW not to keep the Customer Evidence Ledger beyond the retention period, while Article XI says "No evidence in any ledger may be retroactively modified or deleted." This is the conflict in [03](03-amendment-proposal-article-xi-and-erasure.md), not a new one | **Same point, through A002.3** (purge of raw customer data and customer-scoped twins on contract end) |
| Expands platform commercial authority | No | **Arguably yes.** The platform's professionals may accumulate and reuse knowledge from customers' engagements. The text limits this (no raw data, no reconstruction, no traceability), but it is a new permission that benefits the platform |
| Reading of the text itself | "Extends, does not modify" Article IX | "Extends, does not modify" Article VI; "Customer Evidence Ledger ownership and immutability are unchanged" |

**Conclusion.** Amendment 001: **not triggered on its own text**, subject to the Article XI point, which the erasure amendment already carries. Amendment 002: **not clearly outside** the procedure. The amendment says it extends only, but two of the three triggers can be argued. The Analyst advised the same caution for Rule F ("treat it as triggering unless shown otherwise"), so I recommend the same here. Neither the Analyst nor I have ruled on it; the Founder decides.

## 3. Recommended closure

Ratify both today, as decided. For Amendment 002 apply the cautious reading:

| Step | Detail |
|---|---|
| Amendment 001 | Ratified 2026-12-21, effective on ratification (not treated as triggering) |
| Amendment 002 | Ratified 2026-12-21; **effective 2027-03-21** (90 days later); prospective only (no effect on an Employment Contract made earlier); disclosed to all active customers; a 90-day penalty-free termination window |
| Meanwhile | No production feature that relies on Amendment 002 (knowledge derivation into a Professional Experience Ledger) goes live before 2027-03-21. WC-213's flags default off and WC-224 Milestone A uses only synthetic evidence, so nothing planned is held up |
| If there are no real active customers | Disclosure is met trivially; the date and the rule still stand |
| If the Founder prefers the other reading | Both effective today; the record says "not triggered" and why |

## 4. WIOM, GEOM and AVD-001

| Document | Header says | What the repository shows | Reading |
|---|---|---|---|
| `constitution/WIOM.md` | RATIFIED, Founder, 2026-07-27 | Only AI-office commits touch it (`f659952d`, `967bed27`). No Founder-identity commit. The registry's own row records Founder ratification "GOAL-001 Phase 1" | **Same weakness as the two amendments**: no primary record found |
| `constitution/GEOM.md` | RATIFIED, Founder, 2026-07-27, with later amendment lines (2026-08-08, 2026-08-12) | The original arrived in the same AI commit. Later changes were committed under the Founder's own git identity (`Deep Learning AI Satellite Data`), cite reviews R-095 and R-100 (both exist in `reviews/`) and say "Founder ratified" | **Partly supported.** The Founder's own later acts build on GEOM, but they do not prove the July ratification of the base text |
| `avd/AVD-001-RepoNav-v0.1.md` | "v1.0 RATIFIED", "Founder approved 2026-07-27" | Only the same AI commit. The file is still named v0.1 and still holds the section "What Must Happen Before v1.0 Ratification", which lists the two amendments as prerequisites, so it contradicts its own header. GOAL-001 names a file `AVD-001-RepoNav-v1.0.md` that does not exist | **Weak and internally inconsistent.** RepoNav's charter (INST-014) rests on it |

I checked git history, headers, the registry and GOAL-001. I did not check whether a Founder record exists outside the repository, and a git identity shows which account committed, not who typed.

Recommended closure, in the same spirit: the Founder either confirms in writing that he ratified each on 2026-07-27, or ratifies each now as he did the two amendments. The cleanest single act is one Founder statement covering WIOM, GEOM (base text) and AVD-001, recorded in the same way (header, footer or stale text corrected, one registry row). Ratifying AVD-001 now should follow a refresh of its stale "before v1.0" section, which is a small edit the Founder authorises.

## 5. Founder's decisions on 2026-12-21 and what was done

| Question | Founder's answer | Done |
|---|---|---|
| Amendment 002 and the A-001 90-day rule | "Effective today (not treated as triggering the 90-day rule)" | Recorded in the Amendment 002 header (PR #741). The Analyst has not ruled on that reading, and the arguments in section 2 stay on file |
| WIOM, GEOM (base text) and AVD-001 | "Ratify all three now, same way as the amendments" | Headers corrected, AVD-001's "before v1.0" section marked historical, one registry row (PR #741, open, not merged) |

No text of any amendment, chapter or AVD changed.
