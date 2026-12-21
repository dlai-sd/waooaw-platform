# DMA First Proof: Outcome Verification Specification (DRAFT)

## 1. Record Control

| Field | Value |
|---|---|
| Status | **DRAFT FOR FOUNDER REVIEW. NOT APPROVED.** Not authority to implement. C-059 requires this section to be approved before any `src/` code cites it. |
| Prepared by | Chief Enterprise Architect (Office 04), 2026-12-21, on the Founder's drafting authorisation of the same date |
| Governs | `work-contracts/WC-224-first-dma-skill-outcome-proof.md` (DRAFT). Milestone A requirements cite this file as `Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §N`. |
| Design record | `strategy/FOUNDER-DESIGN-ROADMAP-2026-12-21-engagement-and-skill-packets.md` (sections 5 to 9 and 13) and `strategy/FOUNDER-PROPOSAL-2026-12-21-continuously-valuable-digital-professionals.md` |
| Extends | `architecture/reference/components/dma-skills-wave-1-pack.md` section 6 Skill 1b (SK-1B-R001 to SK-1B-R005), ADR-064 and ADR-071 (accepted by the Founder 2026-12-21). It adds the part those do not define: proof of outcome. It is not a competing packet framework. |
| Evidence labels | [R] repository fact · [X] verified external fact (primary source, fetched 2026-12-21) · [S] secondary external claim · [D] decision accepted by the Founder in conversation · [P] proposal needing confirmation · [A] assumption |

## 2. Purpose and boundary

**Purpose.** Define how a Digital Marketing Professional's single owner-executed public-presence correction is shown to be completed, independently of the owner's claim and of WAOOAW's own scores.

**Level 1 only.** The specification proves task completion: the approved content is publicly visible. It makes no claim about discovery, enquiries, engagement or conversions (Level 2). [D]

**Mode.** Human-executed, externally verified. The owner applies the change; WAOOAW does not execute it and never represents it as autonomous execution. [D]

**First target.** One factual or business-description gap on the website of one genuine, eligible, Founder-controlled business, unless the Founder changes it. The agent finds the gap unprompted. A gap of another kind is recorded as a finding and is outside the first proof. [D]

**Channel independence.** The verdict logic, the evidence model and the comparison contract in sections 4 to 8 are channel-independent. Channel-specific content is limited to capability declarations (section 5). [D]

**Out of scope.** Any live channel integration; Google OAuth; a website executor; standing delegated authority; ledger retention, purge or erasure; business-impact claims; a generalised packet framework; any other agent.

## 3. Evidence model

**Three texts, specific to this experiment.** [D]

| Text | Meaning |
|---|---|
| Original | The target field's content as first observed, with its observation record |
| Approved | The exact text the owner approved, fixed by digest at approval and never altered |
| Published | The target field's content as observed later under comparable conditions |

The shared shape across future packets is baseline evidence, approved target or action, observed outcome. The three texts are not mandatory fields of every packet.

**Three evidence streams, with the relationship between them owned by the packet.** [D]

| Stream | What WAOOAW knows |
|---|---|
| Approval | The owner approved this exact content (digest, time, version) |
| Execution | The owner states, or a system shows, that the change was made. For owner-executed changes this is a claim with its time |
| External outcome | An independent observation of what the public sees |

**Four kinds of evidence are never interchangeable.** A model's output; a provider's public result; an owner's claim; the provider's consumer-facing record. A verdict is never derived from a model output or an owner claim alone. [D]

**Origin of records.** The outcome and the verdict are written by the platform from platform-observed or independently verifiable sources, never by the professional that benefits from them (Article VII; Amendment A-003; WC213-R030, R040). [R]

## 4. Observation record

Every observation carries, and is refused without, the following. [D]

| Field | Meaning |
|---|---|
| `provider` and `apiVersion` | The actual source and its version; alpha APIs are named as alpha and isolated |
| `field` and `sourceClass` | Which field, and whether it is merchant-provided, consumer-facing, public place data or owner-stated |
| `visibilityClass` | Owner-authorised view, or anonymous public view |
| `observedAt` | The time of observation |
| `observationId` | Cited by any finding or mismatch (WC217-R120 pattern) |
| `context` | The observation context (below) |

**Observation context.** [D] URL; retrieval time; rendering method; response status; observed content; browser; viewport or device; anonymous or authenticated session; cache conditions. Baseline and final observations must be made under comparable conditions. Conditions that are not comparable make the comparison invalid and the verdict INDETERMINATE.

## 5. Source capability declarations

A fixture or adapter may not return a field its declared capability does not list. This is mandatory for every observation adapter. [D]

**Website (the first channel).** [D]

| Observation | What it proves |
|---|---|
| Raw HTTP response | What the server returned |
| Rendered browser DOM | What a browser rendered after running the page |
| Public customer-facing view | What an anonymous visitor sees under a specified test context |

The strongest verification target is an anonymous, externally accessible, browser-rendered page. The meaning of "publicly visible" for a website, including JavaScript-rendered content, caching and fetched-HTML-versus-visible differences, is defined in the Milestone B observation contract (WC-224 R018) and is **an open item** (section 11). Milestone A must not assume the fetch capability exists: the `site.audit` fetch worker (WC212-R111) is BLOCKED and `src/professional-runtime/observation/adapters/` holds only `__init__.py`. [R]

**Google (declarations only, no integration; second channel).**

| Source | Capability | Class |
|---|---|---|
| Places API | Google's `editorialSummary`, not the owner-written description; the owner-written description is not returned | [S] a tutorial source; the design review reports Google's field catalogue agrees; **verify against Google's own field list before relying on it** |
| Business Profile `locations.getGoogleUpdated` (v1) | The location as live on Google Maps and Search (`location`), `diffMask` (fields differing from the merchant's information) and `pendingMask`; `readMask` required; scope `business.manage` | [X] |
| Business Profile `locations.getExtended` (v1alpha) | `locationProvidedByMerchant`, `locationSeenByConsumers` and `extendedFieldData` keyed by top-level field, each treated atomically, so edit state for `profile` may not isolate `profile.description` | [X]; alpha, isolated and versioned; needs a contract test |
| Business Profile API access | Requires a Business Profile verified and active for 60 or more days, a website listed on it, and Google's approval of an application; requests need OAuth | [X] |

An owner-authorised API response is not proof of what an unauthenticated customer sees. `diffMask` and `pendingMask` identify fields, not actors; neither identifies a person. [D]

**Known truthfulness finding.** The existing replay `tests/fixtures/dma-mesh/skill-1b-day-7-recheck.json` returns `description`, `services`, `photo_count` and `cover_photo` from `google.place_public`. If the Places finding above is confirmed, that fixture is more generous than the real source. WC-224 records this as a finding; it does not edit the existing fixture. [R]

## 6. Comparison contract

- The approved text is the reference and is stored exactly as approved, with its digest. [D]
- The observed text is stored exactly as read. [D]
- Only an explicitly listed normalisation is applied before comparing. [P] Proposed list, for confirmation: Unicode normalisation form NFC; line endings normalised to LF; leading and trailing whitespace removed. Nothing else (no case folding, no punctuation or internal-whitespace folding, no HTML-entity or markup interpretation beyond what the rendering method declares).
- Fuzzy or semantic matching never awards VERIFIED. [D]
- The original must differ from the approved text; if they are equal there is no change to credit and the packet records NO_CHANGE and no outcome is eligible. [D]
- Equality is judged on the target field only. A change to any other field has no effect on the verdict. [D]

## 7. Verdict logic

The packet owns the verdict. The channel adapter supplies the evidence. [D]

| Evidence | Verdict |
|---|---|
| Affirmative evidence that execution never occurred | NOT_VERIFIED |
| The provider definitively rejects the change | NOT_VERIFIED |
| Owner claims execution; the page still shows the original; publication status unknown | INDETERMINATE |
| Approved content pending publication or moderation, before the observation deadline | INDETERMINATE |
| Observation conditions not comparable to the baseline | INDETERMINATE |
| The target field is affirmatively confirmed to contain content that equals neither the original nor the approved text | CONFLICTING |
| Another actor changed the target field | CONFLICTING |
| A change to an unrelated field | No effect on the verdict |
| Observed content equals the approved content at the observation time (under section 6) | VERIFIED |

- Content that still equals the original is never CONFLICTING.
- A stale cache never becomes CONFLICTING or NOT_VERIFIED on its own.
- **Observation deadline.** Defined per experiment; the proposed default follows skill 1b's day-7 recheck [P]. An expired deadline does not change the verdict: absence of evidence is not evidence that execution failed. The verdict stays INDETERMINATE and the **experiment status** becomes "deadline expired, unresolved", which lets the experiment close administratively. [P, from the design review]
- **Outcome score.** Only VERIFIED earns an outcome score. The existing checklist score (CORE 3, STANDARD 2, POLISH 1) is a WAOOAW-calculated diagnostic, labelled as such, and is never presented as the outcome. [D]
- **VERIFIED is timestamped.** It means verified at that observation time, not for ever. [D]

## 8. Ledger chain

The packet owns one append-only chain per experiment, written through the existing Customer Evidence Ledger mechanism of WC-213 and not through a new store. [R/P]

`baseline observation` then `expert judgement` then `approved action (exact text, digest)` then `execution evidence (owner claim and time)` then `re-observation(s)` then `verdict` and `experiment status`.

Corrections append a superseding entry and never rewrite or remove one (Article XI). This specification defines no deletion, purge or erasure behaviour. WC213-R036 and WC213-R045 disagree on erasure; that conflict is an unresolved constitutional dependency and is neither interpreted nor implemented here. [R]

## 9. Deterministic content validation

Channel content rules are checked in code, not left to the model. For a website description the rules, if any, come from the business and the channel's own published guidance and are cited. For Google descriptions the design review reported a 750-character limit and a ban on URLs, HTML and promotional pricing; **these were not verified against Google's help pages [A] and are not encoded until the Work Contract cites the source.**

## 10. Failure scenarios (Milestone A replay set)

None of the unverified scenarios may score an outcome.

| # | Scenario | Expected |
|---|---|---|
| 1 | Approved, never executed (affirmative evidence) | NOT_VERIFIED |
| 2 | Owner claims paste; page still shows the original | INDETERMINATE |
| 3 | Publication or moderation pending | INDETERMINATE |
| 4 | Provider definitively rejects | NOT_VERIFIED |
| 5 | Provider or another actor publishes a rewrite | CONFLICTING |
| 6 | An unrelated field changes | No effect |
| 7 | Stale cache shows the original | INDETERMINATE |
| 8 | Observation context not comparable | INDETERMINATE |
| 9 | Original equals approved | NO_CHANGE, no outcome |
| 10 | Approved content appears exactly | VERIFIED |
| 11 | Observed text differs only by a listed normalisation | VERIFIED |
| 12 | Observed text is a near-miss (one character different) | not VERIFIED |

## 11. Open items

| Item | Why it matters |
|---|---|
| Definition of "publicly visible" for a website and the rendering method | The verdict depends on it |
| Observation deadline value | Separates INDETERMINATE from the closed experiment status |
| The normalisation list | Section 6 is a proposal |
| Source for Google description rules | Unverified; not encoded |
| `getExtended` atomic `profile` metadata versus `profile.description` | Needs a contract test (Milestone B, Google) |
| Which skill hosts the first proof (skill 1b, or the website skill P7 whose change package already carries `target`, `before`, `proposedValueDigest` and `rollback` and `MANUAL_DELIVERY_REQUIRED`, WC218-R221) | See WC-224 Inputs, finding F1 |
| WC213-R036 versus R045 | Constitutional dependency; not resolved here |
