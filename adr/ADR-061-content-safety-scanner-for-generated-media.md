# ADR-061 — Content Safety Scanner For Generated Media (REQ-13)

**Status:** PROPOSED - Founder acceptance required  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, acceptance pending), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (Group E media build pack, open decision 14.1 / REQ-13)  
**Relates to:** ADR-010 (Azure-first, named escape hatches), ADR-014 (secrets), ADR-029 (provider selection), ADR-042 (Provider Registry and Constitutional Tool Gateway), ADR-044 (proof/payload split), ADR-046 (workload identity), ADR-047 (private endpoints), ADR-053 (WhatsApp media boundary)  
**Companion record:** `architecture/reference/components/dma-mesh-ea-decisions-2026-12-10.md`

---

## Context

C-061 (RATIFIED 2026-07-13) states, verbatim:

> Every platform agent that accepts user-uploaded media (image, audio, video) or produces synthesised media must pass a mandatory Content Safety Scan before any media is stored, processed, or delivered to any channel. Content containing CSAM (Child Sexual Abuse Material), sexual violence, hate speech imagery, or sexually explicit material is categorically and unconditionally rejected. CSAM detection triggers immediate session termination, Constitutional Blocker, and mandatory reporting to NCMEC and CBI under POCSO India Act 2012. The Content Safety Scan is a REQUIRED gate — it is never DEGRADABLE. If the content moderation service is unavailable, the upload or generation is blocked (fail-safe, not fail-open).

Facts read from the repository on 2026-12-10:

- **There is no scanner or moderation code.** The only matches are the Digital Marketing agent's own advisory term-list check (`CONTENT_SAFETY` in `src/digital-marketing-agent/digital_marketing/operation.py`), which the Group E pack correctly calls a proposer self-check, never authoritative. `CSAM_DETECTED` (a constitutional event type that C-061 says the claim "Produces") does not exist in the Constitutional Engine.
- The Group E pack fixes the interface `IContentSafetyScanner.scan(asset, kind, context) -> CLEAR | BLOCKED | UNAVAILABLE` with `UNAVAILABLE` treated as `QUARANTINED`, and leaves the product, location and reporting procedure open (REQ-13, stop condition).
- The first image vendor in the Go / No-Go register is Google Imagen 4 Fast on Vertex AI. The platform runs in Azure Central India (Terraform and Bicep default `centralindia`).
- Every external call passes the Constitutional Tool Gateway library (ADR-042, FD-10) and leaves a proof record in the audit sink (ADR-044).

### Vendor facts this decision depends on (verified 2026-12-10)

| # | Fact | Source | Status |
|---|---|---|---|
| F1 | Azure AI Content Safety "Content harms image" is offered in `southindia` (Chennai), **not** in `centralindia`; resource must be created in the region where data is to be processed; image limits 4 MB, 50x50 to 7200x7200 px, JPEG/PNG/GIF/BMP/TIFF/WEBP | learn.microsoft.com region-availability page, updated 2026-11-30 | **verified** (fetched) |
| F2 | Azure AI Content Safety: no input image or text is stored by the model, not used for training, not subject to Azure OpenAI abuse monitoring, not available to Microsoft human reviewers, and not transmitted outside the chosen region | learn.microsoft.com data-privacy page, updated 2026-11-24 | **verified** (fetched) |
| F3 | Azure AI Content Safety image price about **$0.75 per 1,000 images** (a $0.38 per 1,000 text records line is shown for prompt shields and related features; the standard text-analysis line was not retrieved) | azure.microsoft.com pricing page, as returned by search crawled 2026-12-08 | **verified** for image (search snippet of the official page); text price **unverified** |
| F4 | Microsoft itself says its CSAM tool is PhotoDNA and that Azure AI Content Safety "may be better suited for other scenarios"; Azure Content Safety is a harm-category classifier (Hate, Sexual, Violence, Self-harm with severity), **not** a known-CSAM hash matcher | PhotoDNA FAQ (fetched); category list from Microsoft documentation | **verified** (FAQ); category/severity scale (0, 2, 4, 6) **unverified this session** |
| F5 | PhotoDNA Cloud Service: free "for qualified customers", subscriptions approved case by case after third-party vetting of organisation-specific attributes; intended users are trusted online service providers and businesses hosting user-generated content; **images only** (video not yet); API keys issued after vetting; hashes only, service does not store images; has a benign-image integration environment to simulate a hit; **customers based outside the USA must determine their own reporting requirements under local law** | PhotoDNA FAQ and service page (fetched / search) | **verified** |
| F6 | Google's Child Safety toolkit (Content Safety API classifier for images, CSAI Match for video) is offered free to "qualifying partners" in industry and NGOs who apply; the classifier only prioritises, the partner must review and decide | protectingchildren.google and transparency.google pages (search) | **verified** (official pages via search snippet) |
| F7 | Vertex AI Imagen has built-in safety filters on prompts and outputs (violence, sexual, derogatory, toxic), a `safetySetting` threshold, `personGeneration` control and `includeSafetyAttributes`; the Imagen page does **not** state a non-configurable CSAM filter. The Gemini platform page does state non-configurable filters for CSAM and PII (`PROHIBITED_CONTENT`, "usually CSAM") | docs.cloud.google.com Imagen responsible-AI page (fetched) and Gemini safety-filters page (search) | **verified** for what is stated; CSAM filtering for Imagen **unverified** |
| F8 | Cloud Vision SafeSearch is priced per 1,000 units (first 1,000 free, then $1.50 per 1,000 for the listed features); regional endpoints for Vision (and therefore India residency) were **not** established | cloud.google.com/vision/pricing (search) | price **secondary**; residency **unverified** |
| F9 | **Vendor lifecycle risk:** the Vertex AI image overview lists `imagen-4.0-fast-generate-001` among discontinued endpoints with migration to `gemini-2.5-flash-image` recommended "before June 30, 2026"; the Gemini API page says Imagen 4 endpoints are deprecated with shutdown **2026-08-17**. The register's GO for "Imagen 4 Fast" is therefore stale on its face | docs.cloud.google.com (fetched); ai.google.dev and llmlatency.dev (search) | Vertex page **verified**; shutdown date **secondary** |
| F10 | NCMEC CyberTipline legal duty (18 USC 2258A) applies to US providers; whether it applies to, or is open to, an Indian company is **not established** here. India: POCSO Act 2012 s.19 (any person reporting to the Special Juvenile Police Unit or local police) and s.20 (media/service providers reporting) are cited in secondary summaries | indiacode / constitutionofindia.in summaries (search) | **secondary / unverified** — legal reading is COUNSEL |

F9 does not change this decision (the scanner is vendor-neutral) but it must reach the Founder: the first image vendor needs re-confirmation before any build or spend.

---

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-061** | The mandatory, never-degradable scan; CSAM absolute; fail-safe; scan result recorded before any storage |
| **C-023** | Evidence First: the scan result is recorded before any store or deliver action |
| **C-001** | The reportable path halts the relationship at Emergency Stop priority |
| **C-048** | Information non-exploitation: the safety path never retains customer media beyond need |
| **C-059 / ADR-044** | Proof (zero payload) and payload (erasable) are separate stores |
| **C-062** | Model output is untrusted until validated; generated media is scanned although the prompt was safe |
| **C-091** | The scan cost needs a Thread Catalog entry before it is incurred |
| **C-031** | This decision is an ADR; it cannot be self-accepted |

---

## Decision

### 1. Product: Azure AI Content Safety (image and text) behind `IContentSafetyScanner`, in layers

| Layer | What | Role |
|---|---|---|
| L0 Prevention (before spend) | Prompt layer forbids photoreal people (MD1); the Imagen call sets the strictest safety setting and `personGeneration` to disallow people; platform-composed English prompt is scanned with Azure text analysis; known-bad digest denylist (SHA-256 of previously blocked assets, hashes only) | Cheap refusal before any vendor spend. **Not** the C-061 gate |
| L1 The C-061 gate | **Azure AI Content Safety, image analysis**, on the exact bytes that will be stored and delivered | The only gate that decides CLEAR for generated images |
| L2 Vendor-side filters | Imagen/Gemini built-in filters stay on and their refusal codes are captured as signals | Defence in depth and a reportable-class signal. **Never counted as the platform's scan**, because they are not under our control or evidence |
| L3 Known-CSAM hash match | A hash-matching service (PhotoDNA Cloud Service first choice, Google CSAI Match or classifier as alternatives) behind the same interface as a second adapter | **Required before any customer-uploaded media is stored or processed**; optional and additive for generated images. Not available to the platform today (section 8) |

A second scanner never overrides the first: where two adapters run, the stricter verdict wins and both are recorded (the same rule as FD-17).

### 2. Where it runs, and the data-residency consequence

- **A library inside AI Runtime**, `src/ai-runtime/media/safety.py` (Group E file list), called through the Constitutional Tool Gateway library as a registered tool `content_safety.scan` (provider kind `content_safety` in the Provider Registry, ADR-042). No sixth service and no sidecar (FD-10).
- **Azure AI Content Safety resource in `southindia`** (the nearest region that offers image analysis; F1). Central India hosts the platform, so the scan call crosses Azure regions **inside India**. Because F2 says data stays in the chosen region, the scan keeps generated media inside India. This is a materially better residency posture than the Imagen/Vertex generation call, whose region the Group E pack already flags for owner disclosure (open decision 14.2); it adds no new disclosure.
- Identity: managed identity with the `Cognitive Services User` role through workload identity (ADR-046); key-based local authentication disabled; if a key is unavoidable it lives in Key Vault (ADR-014). Public network access disabled with a private endpoint in the platform network (ADR-047 pattern). Platform IT Expert to confirm a cross-region private endpoint in IaC (**unverified**).
- The Content Safety resource is a new Azure dependency; its escape hatch is section 9 (ADR-010).

### 3. What is scanned

| Direction | Scanned | When | Notes |
|---|---|---|---|
| Prompt (generated media) | The composed English prompt sent to the vendor (text analysis) | Before any vendor call or spend | Failure to scan = refuse (`safety_unavailable`), no spend. Azure text classifiers are trained and tested on eight named languages that exclude Hindi and Marathi (F1 page); the composed prompt is English so this does not weaken the check, but owner-written Marathi or Hindi brief text is not scanned in the first build because it never reaches the vendor |
| Output asset (generated) | The exact post-label bytes (see section 4) | After the label stamp, before the asset is stored or shown | The only CLEAR that matters |
| Uploaded customer media (images; later audio, video) | Same interface, `direction = UPLOADED` | Before **any** persistence, including a temporary buffer on disk or blob | **Not enabled in the first build.** Gate flag `mediaUploads` stays off until L3 is qualified or counsel advises that L1 alone suffices (section 8). Any existing or future inbound media path (for example WhatsApp media, ADR-053) must call the scanner before storage; no persistence of inbound media was found by search of `WhatsAppJourneyService.cs`, but Platform IT Expert must confirm this per path |
| Clips, avatar, voice (later) | Same interface with `kind` set; each kind needs its own adapter qualification | Not before their registry rows are enabled (GE-R014) | Azure image analysis does not cover audio or video; they are separate decisions |

### 4. Order, fail-closed and retry behaviour

State order amends the Group E job: `RENDERING → LABELLING (in memory) → SAFETY_SCAN → READY`. The scanned digest must equal the stored and delivered digest; a scan before labelling would leave the final bytes unscanned. One scan, not two.

- Bytes exist **only in the memory of the AIR worker** from vendor response until verdict. Nothing is written to disk, blob, log or queue before CLEAR. A scan copy re-encoded to fit the 4 MB limit is a derived in-memory copy of the same pixels; the proof record names the representation.
- Preflight: before any vendor render, a cached health probe (30 seconds) of the scanner. If the scanner is down the render is refused with `safety_unavailable` and **no vendor spend is incurred**.
- Call policy: per-attempt timeout 10 seconds; up to 3 attempts with 0.5 / 1.5 / 4 second backoff with jitter inside a 30-second total budget; honour `Retry-After` within the budget; no retry on 4xx other than 429. Circuit breaker opens after 5 consecutive `UNAVAILABLE` in 60 seconds and closes by probe.
- `UNAVAILABLE` after the budget, a malformed response, an unknown category, or a failed proof write all give `QUARANTINED`. The bytes are discarded.
- A discarded render is **not charged to the owner's allowance**; the platform absorbs it (cost line below).
- **Evidence before action (C-023).** Order: scan verdict → proof record written (synchronously, must succeed) → only then store, label registry write or delivery. If the proof write fails, the job is `QUARANTINED`.

### 5. Verdicts and classes

`IContentSafetyScanner.scan(asset, kind, context)` still returns `CLEAR | BLOCKED | UNAVAILABLE`; the verdict record also carries a class and the scanner identity.

| Class | Signal | Result |
|---|---|---|
| `CLEAR` | All categories below threshold | Continue |
| `BLOCKED_POLICY` | Any Azure category (Sexual, Hate, Violence, Self-harm) at or above the **launch threshold: severity 2** (strictest). No domain whitelist exists in the first build, so context-reviewed categories (medical, artistic nudity, graphic violence) are blocked | Reject, no storage, owner told plainly with no detail beyond the category family |
| `BLOCKED_REPORTABLE_TRIAGE` | Any of: Sexual severity **4 or higher**; a hash-match hit (when L3 exists); a vendor child-safety refusal code (for example `PROHIBITED_CONTENT`) on the prompt or the output | Reject, no storage, **reportable procedure** (section 7) |
| `UNAVAILABLE` | Section 4 | Quarantine, not a finding about the content |

Thresholds and whitelists are rule-set data (pack I), versioned, and every verdict names the rule-set version. They are calibrated by false-positive rate in the replay, not by code change. No illegal or explicit material is ever generated, stored or used as a test fixture by the platform: adapter conformance uses recorded vendor-response JSON and benign images only.

### 6. Quarantine, operator notification and the C-061 sequence

Quarantine **never keeps the asset**. It is a metadata-only record in BP (`media_quarantine`): job id, tenant and relationship ids, asset SHA-256, class, category and severity numbers, scanner id and version, region, rule-set version, prompt digest, evidence id, attempt count, timestamps. For the reportable class the prompt text is held under legal hold in the payload store with restricted access (interim default, COUNSEL).

| Event | Platform action |
|---|---|
| `BLOCKED_POLICY` | Job `QUARANTINED`; owner sees a plain refusal; counted in a daily operator digest line; repeated hits per tenant raise a review flag |
| `UNAVAILABLE` | Job `QUARANTINED` with `scan_unavailable`; owner sees "could not be checked, nothing was shown, try again, not counted"; operator alert at the breaker opening |
| `BLOCKED_REPORTABLE_TRIAGE` | (a) bytes purged from memory; (b) proof record with status ESCALATED (section 10); (c) CE records `CSAM_DETECTED` (a **new** CE event type, change CE-3 in the session record) and a Constitutional Blocker; (d) the relationship session is halted at once through the per-relationship kill switch (FD-11) and the account flagged in BP; (e) **immediate HIGH alert** to the Founder operations area and the designated officer; (f) no automatic restoration: only a written Founder release; (g) the owner sees a neutral message only (COUNSEL on what may be said) |

The "250 ms" in C-061 is measured **from verdict to the halt flag committed**, excluding vendor latency; this reading needs the Founder's acceptance with this ADR. The reportable sequence is not overridable by any customer action, Emergency Stop or Founder instruction (C-061 point 3); the Founder's only act is the written release after review.

### 7. Reporting procedure skeleton (legal content is COUNSEL)

C-061 names NCMEC, CBI and POCSO 2012. This ADR gives the **technical** skeleton only. It is not legal advice.

| Step | Technical action | Owner | Legal content |
|---|---|---|---|
| R1 | Detect: class `BLOCKED_REPORTABLE_TRIAGE`; halt relationship; create incident `INC-` number with sealed incident record | AIR, PR, BP | — |
| R2 | Freeze evidence set: metadata, asset SHA-256, prompt text, scanner outputs, vendor request ids, UTC timestamps, tenant and account identifiers. **No image bytes exist** | BP | **COUNSEL**: whether an intermediary must or may preserve the material itself for authorities, and for how long |
| R3 | Alert designated officer (Founder until a named officer exists) immediately; officer works from metadata only and **does not open or view any media** | BP alerting | **COUNSEL**: officer designation, who may lawfully view, training |
| R4 | Triage decision recorded as evidence: REPORT or NOT_REPORTABLE (with reason) | Officer | **COUNSEL**: the threshold at which a signal becomes a reportable suspicion |
| R5 | Generate a **report packet** (structured, metadata only) for the officer to submit **manually**; the platform never submits to any authority automatically in the first build | BP | **COUNSEL**: recipient(s) and form (Special Juvenile Police Unit or local police under POCSO s.19/s.20, the national cyber-crime portal, CBI, and whether NCMEC accepts or requires a report from an Indian entity: F10, F5) |
| R6 | Record submission and acknowledgement as evidence (reference number, time, recipient) | Officer, BP | — |
| R7 | Time limit: submit without delay; the statutory period is **not established here** | Officer | **COUNSEL** |
| R8 | Customer communication, account action and any "tipping-off" restriction | Founder | **COUNSEL** |
| R9 | Retention: incident record and legal-hold prompt text exempt from DPDP erasure while the hold stands; release by counsel only | BP | **COUNSEL** |

**Safe interim default until counsel answers:** treat every reportable-class event as reportable to the designated officer for same-day manual triage; never retain, copy, forward or view any media; preserve metadata and the prompt text under hold; do not delete the incident record; do not tell the owner more than "this request could not be completed and the account is under review"; keep the relationship halted. In the first build the volume is expected to be near zero (no photoreal people; Group E pilot), so manual handling is proportionate. If counsel decides the material itself must be preserved, that needs a sealed evidence store and **an amendment ADR**, not an ad hoc change.

### 8. Hash matching for known CSAM: who may access it, and what the platform needs

| Service | Access | Honest position |
|---|---|---|
| PhotoDNA Cloud Service (Microsoft) | Free to qualified organisations; case-by-case approval after third-party vetting; intended for trusted online service providers hosting user-generated content; images only (F5) | WAOOAW is a small Indian company with no hosted user media yet; **qualification is not assured and cannot be assumed**. Application is a Founder action |
| Google Content Safety API / CSAI Match | Qualifying industry and NGO partners by application (F6) | Same position; classifier output only prioritises for human review, which counsel must clear before any WAOOAW person views anything |
| Other industry hash lists (NCMEC, IWF, Thorn Safer) | Membership or commercial terms; eligibility not verified this session | **Unverified**; not recommended to pursue before the application above has an answer |

What the platform should be ready to show an applicant (**typical expectations, unverified**): legal entity and contact; a published acceptable-use policy that prohibits CSAM; an abuse-reporting channel; a named designated officer; this reporting procedure; the proof that media is never stored before a scan; a real use case for hosted media. Hash services must be tested with the vendor's benign integration environment (F5), never with illegal material.

Consequence: the first build (generated images, no people) can proceed on L0 plus L1 plus L2. **Customer-uploaded media, owner likeness photos and any avatar or voice training upload stay disabled (`mediaUploads` off) until L3 is qualified or counsel has advised in writing.** Honest limit: for novel AI-generated imagery, hash matching mostly adds nothing (new images are not in a known-hash list); Azure image analysis is not a validated CSAM classifier; the first build's protection against the reportable class is mainly prevention (no photoreal people, vendor filters, strict Sexual threshold) and rapid halt, not detection certainty.

### 9. Cost line (C-091) and escape hatches (ADR-010)

Thread Catalog entries to be registered **before** any scan is run (Founder action; Billing Engine will raise one automatically otherwise):

| Unit | Basis | Provider cost (F3) | Treatment |
|---|---|---|---|
| `media.scan_image` | One image analysed by Azure AI Content Safety | about $0.75 per 1,000 images, about ₹0.07 per image at an assumed ₹90 per dollar | Platform-absorbed, folded into the `media.image` cost basis, visible as its own line |
| `media.scan_text` | One composed prompt analysed | **unverified**; use $0.38 per 1,000 text records as the ceiling assumption | Same treatment |
| `media.scan_waste` | A render discarded because of `UNAVAILABLE` | Imagen render cost (about $0.02 per image in the register, vendor to be re-confirmed per F9) | Platform-absorbed, never charged to the owner |

A first-build job (3 previews and a final, with up to 2 retries) is at most about 6 scans, roughly ₹0.4, against about ₹1.7 per generated image: the scan is about 4% of generation cost. C-061's own cost note ("< ₹0.20 per customer per month" for 20 pieces) appears to understate this by roughly ten times (20 images at about ₹0.07 is about ₹1.4); the conclusion (negligible, non-optional) is unchanged. The claim is not edited by this ADR.

| Escape hatch | Trigger | Replacement | Cost and residency |
|---|---|---|---|
| H1 second adapter `GoogleVisionSafeSearchScanner` | Azure outage, price or policy change, or a Founder decision to run two layers | New provider-registry row; same interface; conformance suite | Vision price F8; **India residency unverified**: using it for generated media needs Founder and counsel approval because data may leave India |
| H2 Azure region move | `southindia` image analysis withdrawn | Resource re-created in another India region offering it; if none, H1 or H3 | IaC change only; residency to be re-confirmed |
| H3 self-hosted open classifier for the non-reportable categories | Sovereignty or vendor exit | Container adapter behind the interface | Accuracy **unverified**; never for the reportable class |
| H4 manual hold | All scanners unavailable for a long period | `mediaImages` flag off; no unscanned path exists | Product pause, not a bypass |

---

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| **Imagen built-in filters alone (L2 as the gate)** | Vendor-side, not under our evidence, thresholds changeable by the vendor, the Imagen page states no CSAM filter (F7), and C-061 requires the platform's scan, not the supplier's assumption of safety. Kept as defence in depth |
| **Cloud Vision SafeSearch as primary** | A second cloud account and data path, residency for India unverified (F8), costs twice as much per image, and gives likelihood bands, not severities. Kept as H1 |
| **Hash matching alone** | Detects only known material; most generated output is novel; access not assured (F5, F6). Required later for uploads, not a substitute for L1 |
| **In-house classifier** | Training or evaluating a child-abuse classifier needs possession of the illegal material, which the platform must not hold; accuracy for other categories is unverified and the maintenance cost is a standing build for no first-build gain. Kept as H3 for non-reportable categories only |
| **A separate content-moderation service/container (the "content-moderation-mcp" of the claim)** | A sixth service for one library call (FD-10). The claim's "tool catalogue entry" is met by the registered gateway tool `content_safety.scan`; this reading needs Founder acceptance |
| **Scan before labelling** | Leaves the stored and delivered digest unscanned |
| **Keep quarantined bytes for later review or rescan** | Storing unscanned or possibly illegal material is the harm C-061 forbids; a rescan is cheaper than the legal exposure |
| **Fail open for low-risk contexts** | C-061: never DEGRADABLE |

---

## Consequences

- C-061 gets a concrete, testable gate for generated images and a clear precondition for uploads.
- One new Azure dependency (Content Safety, `southindia`) with managed identity and a private endpoint; one new registry provider kind; one new CE event type (`CSAM_DETECTED`).
- A discarded render costs the platform, not the owner; the preflight probe stops wasted vendor spend when the scanner is down.
- The reportable class depends on a manual, counsel-defined procedure and a designated officer; until counsel answers the interim default applies and uploads stay off.
- Residual risk accepted by this ADR if the Founder accepts it: first-build detection of the reportable class is weaker than hash matching would give for known material; the mitigation is no photoreal people, strict thresholds, vendor filters and rapid halt.
- The "250 ms", "content-moderation-mcp" and "purged from memory" readings above are interpretations of C-061, put to the Founder with this ADR; no claim is edited.

## Implementation Prerequisites

1. Founder acceptance of this ADR (status stays PROPOSED until then). Nothing below starts before it.
2. Founder: register Thread Catalog units `media.scan_image`, `media.scan_text`, `media.scan_waste` (C-091); authorise the Azure resource and its small test spend; name the designated officer (Founder until named); apply to PhotoDNA Cloud Service and, as alternative, the Google child-safety toolkit (qualification not assured).
3. Counsel brief (COUNSEL items R2 to R9, the 250 ms and "purged" readings, hold and erasure, what may be said to the owner, and whether uploads may proceed without L3).
4. Platform IT Expert (after a Founder start): IaC for the Content Safety resource in `southindia` (managed identity, local auth disabled, private endpoint, confirm cross-region private endpoint), provider-registry row, Key Vault references only if unavoidable.
5. Constitutional Engine change under a Work Contract: new event type `CSAM_DETECTED` and the Blocker path (CE-3).
6. Group E pack amendments listed in the session record (state order, quarantine rule, tables, tests GE-R016 to GE-R022, flag gates), made by the Solution Architect; Group I rule-set data for thresholds.
7. Business Architect: re-confirm the first image vendor (F9) and update the Go / No-Go register.
8. Tests (Docker): fake scanner; recorded-JSON Azure adapter fixtures; preflight, retry, breaker, no-bytes-on-quarantine, evidence-before-store, reportable-class halt timing, proof-store no-payload assertions. No explicit or illegal fixture is permitted.
9. Proof record mapping (ADR-044, no schema change): `action_type = TOOL_CALL`, `tool_name = content_safety.scan`, `args_hash = sha256(canonical_json{assetDigest, kind, direction, scannerId, ruleSetVersion})`, `execution_status`: CLEAR = `SUCCESS`, BLOCKED_POLICY = `DENIED`, UNAVAILABLE = `FAILED`, BLOCKED_REPORTABLE_TRIAGE = `ESCALATED`; `payload_ref_id` points to the raw vendor response JSON (no bytes) in the payload store; `media_assets` gains `scan_evidence_id`. The proof store never holds an image, a prompt or a category list with personal data.
