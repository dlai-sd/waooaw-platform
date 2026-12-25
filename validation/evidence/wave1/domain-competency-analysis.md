# WC-227 domain competency: what WAOOAW already demonstrates

**From:** PIT (Office 10). **Basis:** recorded transcripts only (B05 dental, B11 restaurant, B11 owner-memory); **no model calls, no spend**. Component-level analysis of raw recorded replies; not independent expert validation. No new architecture is proposed.

## Method and limits
Each recorded customer-visible reply (runtime rounds 3 and 4: 16 dental and 24 restaurant turns per round) was scored with a transparent term count in a throwaway Docker script. It is a **heuristic** (keyword lists, word reuse), good for direction, not for precision. It cannot tell a correct claim from an incorrect one; correctness is covered by the judge scores already in the scorecard.

Three kinds of knowledge are kept apart:

| Kind | Meaning | Where it can come from |
|---|---|---|
| Professional expertise | Method: sequencing, trade-offs, budget logic, measuring, asking approval | L3 expertise layer, L4 reasoning contract, the model |
| Industry knowledge | How a business type is found and chosen (maps, reviews, consent rules) | L3 (only a few lines), otherwise the model's own knowledge |
| Customer-specific knowledge | This owner's budget, constraints, results, wording | The conversation history, owner facts, owner memory when enabled |

## Findings
| # | Finding | Evidence |
|---|---|---|
| 1 | **Professional expertise is the strongest, profession-wide competency.** Replies sequence work (free local presence before paid ads), reason about budget (what to drop at 10,000 rupees), refuse a bad tactic and offer an alternative, and ask approval. About 3.3 to 3.9 method markers per reply. | Dental turn 2 "paid advertising would waste money", turn 8 drop-order at 10,000; restaurant turn 3 refuses free-meal-for-review and gives QR alternative |
| 2 | **Industry knowledge mostly comes from the underlying model, not from WAOOAW assets.** L3 v3 has one generic line on local businesses and one on regulated health services. Dental industry terms present in L3: 3.6 of 5.0 per reply (the regulated-services line covers consent, before-and-after and privacy). Restaurant: **1.4 of 5.5 (about 25%)**; lunch, thali, menu, photos, opening hours and QR appear without any L3 source. | Round 4 counts; model-origin terms list in the run output |
| 3 | **Customer-specific knowledge is applied well and accumulates inside a conversation.** Owner words reused per reply rise from 5.5 (turns 1-2) to 8.8 (turns 6-8) for dental and 4.3 to 7.7 for restaurant. Budget and rating figures are reused when the owner states them. | Stage table, rounds 3 and 4; dental turn 5 reuses 18 reviews and 4.3 and changes the priority |
| 4 | **Cross-conversation improvement exists only with owner memory enabled, and only on constraints and corrections.** Memory enabled: owner's discount refusal, WhatsApp preference, corrected budget and verified result reused in 3 of 3 runs (checks 4 of 5; the fifth check, "uses superseded budget", is a negative check that stayed false). Disabled: 0 of 5 checks in 3 of 3 runs. | `focus-visible-b11mem-r1.jsonl`, `memoryChecks` |
| 5 | **Domain knowledge does not improve by itself.** Nothing recorded shows industry knowledge being learned from earlier engagements; the measured improvement is owner-specific (finding 4). A new domain therefore relies on the model's background knowledge plus whatever the owner says. | No cross-engagement transcript exists; the second business type scored similarly (B05 vs B11) with different L3 coverage |
| 6 | **Risk:** where L3 is silent (restaurant), accuracy depends on the model. Judge scores stayed high, but the judge is a model of the same family and the claims are unverified by a domain expert. | Scorecard caveats; independent expert validation remains not evaluated |

## What this means
- WAOOAW's demonstrated, repeatable edge is **professional method plus customer-specific continuity**, applied consistently across two unrelated businesses. It does not need new structure to show that.
- Industry knowledge is **borrowed from the LLM** and only partly anchored by L3. Whether to anchor more of it is a Founder question, because a new competency layer would be new architecture. **Recommendation: do not propose one yet.** First obtain independent expert review of the restaurant and dental claims (not yet available), then decide from the errors it finds.
- A cheap, in-scope next check, without architecture: a paid probe in a third, unrelated domain to measure how much of the edge survives when both L3 and model knowledge are thin. Not run; no spend taken.

## Disclosure
Two read-only inspection commands earlier in this turn used host `python3` to print JSON (no files changed). The analysis itself ran in Docker. Recorded as a discipline breach.
