# DMA First Proof: Outcome Verification Specification (DRAFT, revision 2)

## 1. Record Control

| Field | Value |
|---|---|
| Status | **APPROVED BY THE FOUNDER FOR MILESTONE A, 2026-12-21** ("Milestone A authorisation - approved"; C-059 satisfied for Milestone A code). Sections that serve Milestones B and C (the live website observation contract, ledger integration) are approved as design direction only and need their own authorisation before any code cites them. |
| Revision | 3, 2026-12-21: revision 2 incorporated the Founder's review decision of the same date (milestone boundary, target field identity, observation version fields, `CONFLICTING` wording, evidence distinctions, normalisation, observation deadline, host skill, definition of "publicly visible"); revision 3 separates the reusable ledger mechanics from the erasure operations of WC-213 (section 9) |
| Prepared by | Chief Enterprise Architect (Office 04) |
| Governs | `work-contracts/WC-224-first-dma-skill-outcome-proof.md` (DRAFT). Milestone A requirements cite this file as `Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §N`. |
| Host skill | **P7 `WEBSITE_DEVELOPMENT`** hosts the website-first correction workflow [D]. Skill 1b is not the host for this proof. The outcome-verification logic is owned by the packet, is reusable, and must not be hard-wired into P7. |
| Design record | `strategy/FOUNDER-DESIGN-ROADMAP-2026-12-21-engagement-and-skill-packets.md`; `strategy/FOUNDER-PROPOSAL-2026-12-21-continuously-valuable-digital-professionals.md` (PROPOSED, not ratified, not reviewed as part of this specification) |
| Extends | `architecture/reference/components/dma-skills-wave-5-pack.md` section 6 Skill P7; ADR-064 and ADR-071 (accepted by the Founder 2026-12-21). It adds the part they do not define: proof of outcome. It is not a competing packet framework. |
| Evidence labels | [R] repository fact · [X] verified external fact · [S] secondary external claim · [D] decision of the Founder (conversation of 2026-12-21) · [P] proposal needing confirmation · [A] assumption |

## 2. Purpose and boundary

**Purpose.** Define how a Digital Marketing Professional's single owner-executed public-presence correction is shown to be completed, independently of the owner's claim and of WAOOAW's own scores.

**Level 1 only.** The specification proves task completion: the approved content is publicly visible. It makes no claim about discovery, enquiries, engagement or conversions. [D]

**Mode.** Human-executed, externally verified. The owner (or the owner's editor) applies the change. WAOOAW does not execute it and never represents it as autonomous execution. [D]

**First target.** One factual or business-description gap on the website of one genuine, eligible, Founder-controlled business, unless the Founder changes it. The agent finds the gap unprompted. A gap of another kind is recorded as a finding and is outside the first proof. [D]

**Channel independence.** The evidence model, the verdict logic and the comparison contract (sections 3 and 7 to 9) are channel-independent and are not specific to P7. P7 supplies the website-first proposal and change package. [D]

**Out of scope.** Any live channel integration; Google OAuth; a website executor; standing delegated authority; ledger retention, purge or erasure; business-impact claims; a generalised packet framework; any other agent; the use of P7's `PREDICTION` output (WC218-R223) as outcome evidence.

## 3. Evidence model

**Three texts, specific to this experiment.** [D]

| Text | Meaning |
|---|---|
| Original | The target field's content as first observed, with its observation record |
| Approved | The exact text the owner approved, fixed by digest at approval and never altered |
| Published | The target field's content as observed later under comparable conditions |

The shared shape across future packets is baseline evidence, approved target or action, observed outcome. The three texts are not mandatory fields of every packet.

**Three evidence streams; the packet owns the relationship between them.** [D]

| Stream | What WAOOAW knows |
|---|---|
| Approval | The owner approved this exact content (digest, time, version) |
| Execution | The owner states the change was made. For an owner-executed change this is a claim with its recorded time |
| External outcome | An independent observation of what the public sees |

**Four kinds of evidence never interchange, and each maps to a concrete item in the website-first experiment.** [D]

| Kind | In the website-first experiment | May support |
|---|---|---|
| Model output | The professional's **proposed content** (the draft description or change package) | The approval request only. **Never observation evidence, never evidence of execution, never evidence of an outcome.** |
| Owner claim | The owner's statement that the approved text was applied | The execution stream only, as a claim with its time. Starts the deadline. |
| Provider public result | The **server response** (raw HTTP response) for the public URL | Weaker observation evidence of what the server returned. Not sufficient for VERIFIED. |
| Consumer-facing record | The **rendered, anonymous, customer-facing view** of the public URL | The only evidence that can support VERIFIED. |

**Origin of records.** The outcome and the verdict are written by the platform from platform-observed or independently verifiable sources, never by the professional that benefits from them (Article VII; Amendment A-003; WC213-R030, R040). [R]

## 4. Target field identity

Before a baseline is accepted, the record identifies the exact target field. [D]

| Element | Meaning |
|---|---|
| `pageUrl` | The ordinary public URL |
| `locator` | A stable element locator or selector for the field |
| `fieldMeaning` | What the field is (for example, the business description paragraph on the About page) |
| `extractionMethod` | How the text is taken from the rendered page, with its version |

The same target identity and the same extraction method are used for the later observation. If the target cannot be identified consistently, or the extraction method differs, the comparison is **INDETERMINATE**, never an approximate match. [D]

*Open [A]:* whether the P7 change package's `target` (WC218-R221) can carry the locator and extraction method, or the packet keeps a separate target-identity record. See section 13.

## 5. Observation record

Every observation carries, and is refused without, the following. [D]

| Field | Meaning |
|---|---|
| `provider` | The actual source of the observation (for a website, the observation adapter's declared source) |
| `adapterVersion` | The observation adapter's version |
| `renderer` | The browser or rendering engine and its version, where the observation is rendered |
| `apiVersion` | **Only when the source really is an API.** A website observation does not invent one. |
| `field`, `sourceClass` | Which field, and its class (merchant-provided, consumer-facing, public place data, owner-stated) |
| `visibilityClass` | Owner-authorised view, or anonymous public view |
| `observedAt`, `observationId` | The time, and an id cited by any finding or mismatch (WC217-R120 pattern) |
| `targetIdentity` | Section 4 |
| `context` | The observation context (below) |

The observation contract states which version fields apply to which source, explicitly. An alpha API, where one is ever used, is named as alpha, versioned and isolated.

**Observation context.** [D] URL; retrieval time; rendering method; response status; observed content; browser; viewport or device; anonymous or authenticated session; relevant cache conditions. Baseline and verification observations are made under comparable conditions. Do not force a cache-bypass condition that would show something an ordinary visitor would not see; record the relevant cache conditions, and treat non-comparable observations as INDETERMINATE.

## 6. Website observation and "publicly visible"

**Three distinct website observations.** [D]

| Observation | What it proves |
|---|---|
| Raw HTTP response | What the server returned |
| Rendered browser DOM | What a browser rendered after running the page |
| Public customer-facing view | What an anonymous visitor sees under a specified test context |

**Approved definition (Founder, 2026-12-21).**

> Publicly visible means that the approved target content can be observed on the ordinary public URL in a clean, anonymous browser session, without authentication, owner credentials, an editor session or a private preview. The content must be present in the browser-rendered customer-facing page, not merely in a model response, owner-authorised API result or raw server response. The baseline and verification observations must use the same defined extraction method and comparable browser, viewport and session conditions. If this cannot be established, the verdict is INDETERMINATE.

**Readiness.** Milestone A must not assume the fetch capability exists. The `site.audit` fetch worker (WC212-R111) is BLOCKED, `src/professional-runtime/observation/adapters/` holds only `__init__.py`, and `site_audit` is declared at `termsChecked: false`. [R]

## 7. Comparison contract

- The approved text is the reference, stored exactly as approved with its digest. [D]
- The observed text is stored exactly as read. [D]
- **Normalisation applied before comparing (Founder-approved, 2026-12-21).** Unicode NFC; CRLF and CR line endings converted to LF; leading and trailing Unicode `White_Space` characters removed at the boundaries of the target field. **Nothing else is changed:** internal whitespace, line breaks, case, punctuation and all other characters are preserved. **Not permitted:** NFKC, case folding, internal-whitespace collapsing, fuzzy matching, semantic matching. [D]
- Fuzzy or semantic matching never awards VERIFIED. [D]
- The original must differ from the approved text. If they are equal there is no change to credit; the packet records NO_CHANGE and no outcome is eligible. [D]
- Equality is judged on the target field only, identified as in section 4. A change to another field has no effect on the verdict. [D]

## 8. Verdict logic

The packet owns the verdict. The channel adapter supplies the evidence. [D]

| Evidence | Verdict |
|---|---|
| Affirmative evidence that execution never occurred | NOT_VERIFIED |
| The provider or deployment system definitively rejects the change | NOT_VERIFIED |
| The owner claims execution; the page still shows the original; publication status unknown | INDETERMINATE |
| Approved content pending publication or moderation, deadline not yet expired | INDETERMINATE |
| Observation conditions not comparable to the baseline | INDETERMINATE |
| Target identity or extraction method not consistent between baseline and verification | INDETERMINATE |
| A valid, comparable observation shows the target field containing text equal to neither the original nor the approved text | CONFLICTING |
| A change to an unrelated field | No effect on the verdict |
| A valid, comparable observation meeting the definition of "publicly visible" shows content equal to the approved text (after section 7) | VERIFIED |

- **Mismatch and attribution are separate facts.** CONFLICTING records that the target field shows other content. It does **not** say who changed it. The record carries an `attribution` field that is `UNATTRIBUTED` by default and names an actor only when evidence identifies that actor (for example a deployment log or provider edit metadata naming the source). Attribution is never inferred from a mismatch. [D]
- Content that still equals the original is never CONFLICTING.
- A stale cache never becomes CONFLICTING or NOT_VERIFIED on its own.
- **Observation deadline.** Seven calendar days from the owner's recorded execution claim. No execution claim means the deadline has not started. [D]
- **Expiry does not change the verdict.** Absence of evidence is not evidence that execution failed. An unresolved result stays INDETERMINATE and the **experiment status** becomes "deadline expired, unresolved", which lets the experiment close administratively. It can never become VERIFIED or earn an outcome score. [D]
- **Outcome score.** Only VERIFIED earns an outcome score. The checklist and site-health scores (for example WC218-R232) are WAOOAW-calculated diagnostics, labelled as such, and are never presented as the outcome. [D]
- **VERIFIED is timestamped.** It means verified at that observation time, not for ever. [D]

## 9. Evidence chain, by milestone

The chain per experiment is: `baseline observation`, `proposed content (model output)`, `approved action (exact text, digest)`, `execution claim and its time`, `re-observation(s)`, `verdict (with attribution)`, `experiment status`.

| Milestone | What this specification requires |
|---|---|
| **A** | Define and validate the **evidence model, the event shapes, the deterministic verdict logic and synthetic replay scenarios**, in memory. **No live WC-213 ledger write is required, and none is made.** The unverified WC-213 runtime is not pulled into Milestone A. |
| **C** | Integrate with the existing WC-213 Customer Evidence Ledger mechanism **limited to append-only event recording and replay** (the reusable mechanics, including the applicable parts of WC213-R043), subject to the runtime and constitutional dependency checks below. |

Corrections append a superseding entry and never rewrite or remove one (Article XI). This specification defines no deletion, purge or erasure behaviour.

**Constitutional dependency (not resolved here).** WC213-R036 appends a deletion record on erasure and WC213-R045 removes context and ledger rows; R045 conflicts with Article XI, and the erasure semantics of R036 are part of the same unresolved dependency. Other removal behaviours exist in merged work: WC213-R035 and R044 (purges) and WC174-R011 (the customer can correct or remove a fact). All are assessed under the same dependency. **Milestone C reuses only the append-only recording and replay mechanics. It does not invoke, implement, inherit or test the deletion-record operation of R036, or any of R035, R044, R045 or WC174-R011's removal.** A correction appends a superseding evidence entry and never erases or rewrites earlier evidence. If the existing WC-213 implementation cannot provide append-only recording without invoking unresolved removal behaviour, Milestone C stops and returns to the Founder. This is a boundary clarification, not a resolution of the constitutional question. [R]

## 10. Deterministic content validation

Channel content rules are checked in code, not left to the model, and cite their source. No Google description rule is encoded unless the contract's ledger cites Google's own page for it (the 750-character, no-URL, no-HTML and no-promotional-pricing rules were reported by the design review and are **unverified**). [A]

## 11. Failure scenarios (Milestone A replay set)

None of the unverified scenarios may score an outcome.

| # | Scenario | Expected |
|---|---|---|
| 1 | Approved, never executed (affirmative evidence) | NOT_VERIFIED |
| 2 | Owner claims paste; page still shows the original | INDETERMINATE |
| 3 | Publication or moderation pending, deadline running | INDETERMINATE |
| 4 | Provider or deployment system definitively rejects | NOT_VERIFIED |
| 5 | The target field shows text equal to neither original nor approved (actor unknown) | CONFLICTING, `UNATTRIBUTED` |
| 6 | The same, with evidence that identifies the actor | CONFLICTING, attributed |
| 7 | An unrelated field changes | No effect |
| 8 | Stale cache shows the original | INDETERMINATE |
| 9 | Observation context not comparable | INDETERMINATE |
| 10 | Target identity or extraction method differs between observations | INDETERMINATE |
| 11 | Original equals approved | NO_CHANGE, no outcome |
| 12 | Approved content appears exactly in the rendered anonymous view | VERIFIED |
| 13 | Content is present only in the raw server response, not the rendered view | not VERIFIED (INDETERMINATE) |
| 14 | Observed text differs only by a section 7 normalisation | VERIFIED |
| 15 | Observed text differs by one character, or only by case, internal whitespace or punctuation | not VERIFIED |
| 16 | A model-proposed text is offered as observation evidence | refused |
| 17 | No execution claim recorded | Deadline not started |
| 18 | Deadline expires with the original still shown | INDETERMINATE, status "deadline expired, unresolved" |

## 12. Google and other channel capability notes (non-operative research; Google is out of scope)

These notes are not part of this proof and may not be used to design or implement a Google channel. **Before any use, attach Google's primary documentation and verify the exact fields and access conditions.** [D]

| Source | Note | Class |
|---|---|---|
| Places API | Reported to return Google's `editorialSummary`, not the owner-written description | [S] |
| Business Profile `locations.getGoogleUpdated` (v1) | Returns `location`, `diffMask`, `pendingMask`; `readMask` required; scope `business.manage` | [X] (start of the `pendingMask` description only was read) |
| Business Profile `locations.getExtended` (v1alpha) | `locationProvidedByMerchant`, `locationSeenByConsumers`, `extendedFieldData` keyed by top-level field and atomic | [X]; alpha |
| Business Profile API access | A profile verified and active for 60+ days, a website listed on it, Google's approval, OAuth | [X] |

`diffMask` and `pendingMask` identify fields, not actors. An owner-authorised API result is not proof of what an anonymous visitor sees.

**Known truthfulness finding (a finding, not an edit).** `tests/fixtures/dma-mesh/skill-1b-day-7-recheck.json` returns `description`, `services`, `photo_count` and `cover_photo` from `google.place_public`. If the Places note above is confirmed, that fixture is more generous than the real source. WC-224 records this and does not edit the existing fixture. [R]

## 13. Open items

| Item | Why it matters |
|---|---|
| Whether the P7 change package `target` (WC218-R221) can carry the locator and extraction method | Decides whether a separate target-identity record is needed |
| The P7 readiness gate (WC218-R229): `PREPARE_SITE_CHANGES` returns NOT_READY without a domain and hosting control fact or a brand kit | The test business must satisfy it |
| P7's `PREDICTION` output (WC218-R223) | Must not be used or reported as outcome evidence |
| Terms-of-use check for `site.audit` (`termsChecked: false`) and the fetch worker (WC212-R111) | Milestone B cannot run live until the Founder decides |
| Constitutional dependency on removal behaviours (WC213-R035, R036, R044, R045; WC174-R011) | Section 9 |
| Full-text confirmation of every cited requirement | Done once in the preliminary comparison; repeated as the ledger is bound |
| Approval of this specification | Withheld pending the Founder's final decision |
