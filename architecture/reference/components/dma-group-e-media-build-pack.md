# Group E Build Pack: Media Gateway (Images First)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-e-media-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, pack E) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation, vendor account or spend is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) group E, TB-5; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-10, FD-19; packs A, I, M, G; C-058, C-060, C-061; `strategy/dma-brainstorm/go-no-go.html` rows MD1 to MD7 (read 2026-12-09) |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) PC-26, section 8.1, as far as section 2 of this pack). Requirements: 27 (GE-R001 to GE-R027) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | **The first image vendor changes.** Imagen 4 is retired (Vertex 2026-06-30; Gemini API 2026-08-17) and `gemini-2.5-flash-image` retires 2027-03-15. The Business Architect recommends **Vertex AI `gemini-3.1-flash-lite-image`** (generally available, 1K output, about **$0.034 an image**, about ₹3.6 with the Thread Catalog markup at USD/INR 92.41 on 2026-12-09), **global endpoint only, so processing is not in India**; the customer owns outputs; no training on inputs; C2PA signed. Rate limits and SynthID on this model are unverified. Fallback: Azure Foundry image models (price unverified). The adapter is `GeminiImageAdapter` (replaces `ImagenAdapter`); a second adapter slot stays disabled | BA vendor session |
| U2 | **Founder decision needed** (F1 to F4 of that record): accept processing outside India and the owner-facing wording (counsel reviews); accept about ₹3.6 an image; Flex or Batch acceptable for previews. Platform cost per plan rises about ₹30 Starter, ₹77 Runner, ₹95 Winner with the 50% buffer | BA vendor session |
| U3 | **Meta takes JPEG only.** Render output is **JPEG, sRGB, 8 MB or less, 320 to 1440 px wide, aspect 4:5 to 1.91:1**, validated in the pre-flight. The model's 1K output needs a crop or an upscale step to reach 1080x1350 | IT Expert facts G13 |
| U4 | **C2PA is stripped by any re-encode or resize**, so WAOOAW's own label and provenance metadata remain mandatory; keep the Google-signed original in the proof store as a reference only | BA vendor session |
| U5 | A registry row with a retired or unknown model id returns `vendor_not_enabled` before spend; add a quarterly vendor re-check to the runbook | BA vendor session |
| U6 | **Asset store and scanner infrastructure**: a private blob container in the foundation storage account (private endpoint, managed identity only, no shared keys or SAS, soft delete off, app-run retention); Azure AI Content Safety S0 in `southindia`, local auth off, private endpoint unverified for this account kind; the scanner states it cannot detect illegal child-exploitation images, which is why ADR-061 is prevention plus rapid halt | Platform Architect requests 3 and 4 |
| U7 | Add requirements GE-R024 to GE-R026 | this update |
| U8 | **Print presets are rule-set data** (section 2a), from the Business Architect: card, flyer and banner sizes and bleed as versioned data, the owner's printer is the authority and she confirms the size before any file is made; no print vendor in the first build (compute only); no print release until a print-export route exists. Add GE-R027 | BA batch 2 PC-26, section 8.1 |

| ID | Requirement | Test and where |
|---|---|---|
| GE-R024 | A registry row with a retired or unknown model id returns `vendor_not_enabled` before any spend | registry test, Docker |
| GE-R025 | Output is JPEG, sRGB, within 8 MB and Meta's size and aspect range; anything else is refused in the pre-flight; a re-encode keeps WAOOAW's own provenance metadata | job and stamper tests, Docker |
| GE-R026 | The processing region of the image vendor ("global, any Google location") and the scanner's (`southindia`) are recorded with every job | job test, Docker |
| GE-R027 | Print presets (section 2a) are versioned rule-set data, never constants in code; a print file is made only after the owner has confirmed the size, and without a preset or a confirmed size no file is made | rule-set loader and print-plan test, Docker |

## 2. The Finding That Shapes This Pack

**Group E is the one group that is genuinely new.** The repository has no image, clip, avatar or voice-synthesis code. AI Runtime has
a transcription route and provider adapters for Ollama and Sarvam text completion (`src/ai-runtime/providers/`), and the DMA
draft operation carries advisory checks (`RIGHTS_AND_LIKENESS`, `CONTENT_SAFETY` over a term list, `PLATFORM_FIT` in
`operation.py`). Those DMA checks are **self-checks by the proposer**; they are never authoritative. The authoritative
checks are the platform's and are specified here and in pack I.

Because it is new, this pack is deliberately **small in its first build**: images only, on the one vendor the Go / No-Go register
marks GO. Clips, avatar and voice are designed at interface level and built later.

| Capability | Vendor status in the register | In the first build? |
|---|---|---|
| Pictures (Starter) | **Imagen 4 is retired.** Recommended: Vertex AI `gemini-3.1-flash-lite-image`, about $0.034 an image, global endpoint (section 1a U1); the register row MD1 should move from GO to CHG | **Yes**, after the Founder accepts the vendor, the price and processing outside India |
| Short clips (Runner) | Google Veo 3.1 Lite or Fast: GO-WITH-CHANGE (billing unit to confirm on a real invoice; made in a US region, so data leaves India) | No |
| Indian-language voice | Sarvam Bulbul V4 Flash: GO (Marathi not shown on the pages read; test first) | No |
| Owner avatar | HeyGen: GO-WITH-CHANGE (price and training opt-out to confirm; written consent required) | No |
| Kling direct | **NO-GO** | Never |
| Print-ready files (cards, flyers, banners; skill PR) | No vendor; compute only (a PDF with bleed from the approved artwork); the unit `print.export` has no value yet (pack M 4.1a) | No: **no release until a print-export route exists** (the Platform Architect's, GPR-1); presets below are data |

### 2a. Print presets (rule-set data, BA batch 2 section 8.1)

Carried as **versioned rule-set data, not code**. The sources are secondary and disagree on the card size, which is why **the owner's printer decides** and the owner confirms the size before any file is made. No Indian standards-body page was read. This authors the data's "print sizes and bleed rules" knowledge item.

| Item | Presets | Bleed and finishing |
|---|---|---|
| Visiting card | **88.9 × 50.8 mm (3.5 × 2 in)** default; also 90 × 54 mm and 88 × 55 mm | 3 mm bleed each side (file 94.9 × 56.8 mm for the default), safe zone about 3 to 4 mm inside the trim, 300 dpi, CMYK PDF, fonts outlined |
| Flyer and pamphlet | **A5 148 × 210 mm** (hand-out default), A4 210 × 297 mm, A6 105 × 148 mm, DL 99 × 210 mm | 3 mm bleed, text at least 4 mm inside the trim; A4 with bleed is 216 × 303 mm |
| Banner (flex) | Sizes in **feet**: 3 × 2, 4 × 3, 6 × 3, 8 × 4, 10 × 5; also 2 × 3, 3 × 6, 4 × 6 | **Printer-specific extra margin** for eyelets and stitching, so no bleed value is carried; about 72 to 100 pixels per inch at full size |

## 3. What Exists And What Is New

| Item | Exists | New |
|---|---|---|
| Gateway, reservation and evidence for every external call | `ConstitutionalToolGateway` (pack C) | Media tools plug in |
| Provider registry and credentials | ADR-042, model registry (WC-198) | Rows for the image vendor |
| Cost metering | Offering usage (pack M) | Components `media.image`, later `media.clip_5s`, `media.avatar_minute`, and the scan units `media.scan_image`, `media.scan_text`, `media.scan_waste`, each with a Thread Catalog entry |
| Ladder rules | Pack M `LadderGuard` | Sketch, preview and final artifacts |
| Policy checks on text | Pack I | `ai.label`, `likeness.consent` rules read by this pack |
| Media job, safety scan, label stamping, asset store | **None** | This pack |

## 4. Where It Runs

Per FD-10: media jobs run in AI Runtime (AIR) beside inference, reached by Professional Runtime through the gateway tools of
pack A (`media.estimate`, `media.render`). DMA only **proposes** a media job inside its answer and asks for an estimate or a render as
a tool request; it never sees a vendor, a key or a file path.

## 5. The Job

### 5.1 Request (`media.render`, inside `ToolRequestV1.args`)

```json
{ "rung": "preview", "kind": "image", "count": 3,
  "brief": { "artifactId": "…uuid…", "digest": "<hex>", "theme": "bridal trial look", "style": "style_anchor_v2", "aspect": "4:5" },
  "approvedSketchArtifactId": "…uuid…",
  "rights": { "usesPersonLikeness": false, "likenessConsentId": null } }
```

`rung` is `sketch`, `preview` or `final`. `brief` points to the **approved brief artifact** by id and digest (C-058: nothing is
generated before the customer approves the brief). `kind` is `image` in the first build.

### 5.2 Result (`ToolResultV1.data`)

```json
{ "jobId": "mj_81", "state": "READY", "assets": [ { "assetId": "ast_31", "digest": "sha256:…", "kind": "image", "width": 1080, "height": 1350,
  "label": { "visible": false, "metadata": "EMBEDDED" } } ], "vendor": "imagen-4-fast", "costRupees": 5.1, "retriesUsed": 0 }
```

The result never contains a file path or a URL. `assetId` and `digest` are the only handles. A URL is made only by pack G's delivery
service, at publish time.

### 5.3 Job states

```
REQUESTED → ESTIMATED → QUEUED → RENDERING → LABELLING → SAFETY_SCAN → READY
                                    ↓            ↓             ↓
                                 FAILED        FAILED       QUARANTINED
READY → RELEASED (asset approved for use)   READY → DISCARDED (owner rejects or retention)
```

The scan runs **after** labelling so the scanned bytes are exactly the bytes that will be stored (ADR-061). No bytes are
persisted anywhere before a `CLEAR` verdict; the render and label live in memory only.

| State | Meaning | Rule |
|---|---|---|
| ESTIMATED | Cost and ladder checked (pack M) | No vendor call yet; the scanner's health is preflighted here so an unavailable scanner is refused **before spend** (`safety_unavailable`) |
| RENDERING | Vendor call in flight | One controlled retry inside the allowance; the second needs the owner's yes |
| LABELLING | Metadata and, where the rules require, a visible label are applied in memory | `label_failed` never releases |
| SAFETY_SCAN | Mandatory before the asset is stored or shown (C-061); scans the exact post-label bytes | Fail closed |
| QUARANTINED | The scan failed, blocked or was unavailable | **No bytes are kept**, only metadata (`media_quarantine`); the owner is told plainly; a discarded render is not charged to the owner; the reportable class follows section 6.2 |
| READY | A stored draft asset with digest, label state, `scan_evidence_id`, cost and vendor | Proof record written before the store; not yet approved for use |

## 6. Checks Before An Asset Exists For The Owner

| Check | Rule | Failure |
|---|---|---|
| Brief approved | The brief artifact is approved for that digest (pack F) | `brief_not_approved`, no spend |
| Ladder | Pack M `LadderGuard` | `ladder_not_satisfied` |
| No real faces without consent | In the first build the prompt layer forbids photoreal people (MD1). Any request with `usesPersonLikeness: true` needs `likenessConsentId` for a written, revocable consent covering that person and use; otherwise `likeness_consent_missing` | Refused before any vendor call |
| Prompt safety | No medical claims or before-and-after imagery in the prompt layer (MD1); injected text in a brief is untrusted (C-062) | `REFUSED` |
| Vendor output safety | `IContentSafetyScanner` runs on every output (C-061) | `QUARANTINED` |
| Label | Rule set `ai.label` decides the label plan (below) | `label_failed` |

### 6.1 Label plan (rule-set data, pack I)

Founder decision FD-19 applies the stricter reading until counsel advises: embedded provenance metadata on **every** generated
asset; a visible persistent label on realistic video and audio and on any image that depicts a person-like figure; the label cannot
be removed by the owner. Vendor watermarks are kept. The exact wording and placement are rule-set data, not code.

### 6.2 Content safety scanner (decision recorded: ADR-061, PROPOSED)

C-061 requires a mandatory scan for synthesised media before any storage or delivery, including a reportable class (the claim names
the child-abuse category and the mandatory reporting duty under Indian law). The Enterprise Architect's single-pass session of
2026-12-10 decided the product in [ADR-061](../../../adr/ADR-061-content-safety-scanner-for-generated-media.md) (Status
**PROPOSED**, Founder acceptance required; session record
[dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md)):

| Part | Decision |
|---|---|
| Product | **Azure AI Content Safety** (image and text analysis) |
| Region | `southindia` (the image analysis region reachable in India); residency holds |
| Where it runs | A library inside AI Runtime behind the interface below, called through the gateway tool `content_safety.scan`, so CE validation, the reservation and evidence apply |
| What is scanned | The prompt (text) before spend, and the **exact post-label output bytes** before storage. Customer uploads stay **off** until hash matching is qualified or counsel advises |
| Layers | Prevention before spend; the Azure scan as the only C-061 gate; vendor filters as defence in depth; known-material hash matching as a later adapter required before any upload |
| Failure | Fail closed; preflight and a circuit breaker; no bytes kept in quarantine |
| Reportable class | Halts the relationship and goes to a designated officer by a manual procedure defined with **counsel**; nothing is auto-submitted; `CSAM_DETECTED` is a new Constitutional Engine event (change CE-3) |
| Thread Catalog | `media.scan_image`, `media.scan_text`, `media.scan_waste` before any enablement |

```python
class IContentSafetyScanner(Protocol):
    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict: ...  # CLEAR | BLOCKED | UNAVAILABLE
```

`ScanContext` carries direction (`INPUT_PROMPT` or `OUTPUT_ASSET`), the prompt digest and the rule-set version. `UNAVAILABLE` is
treated as `QUARANTINED` (fail closed). Tests use a fake. No real vendor output is stored until ADR-061 is accepted, the Azure
resource is provisioned and the Thread Catalog lines exist.

## 7. Asset Store

| Rule | Value |
|---|---|
| Store | A private Azure Blob container per environment (ADR-010 Azure-first, private endpoints per ADR-047); no public access |
| Key | `/{tenant}/{relationship}/{digest}`; content-addressed |
| Access | Only AIR writes; BP reads for delivery; no listing by customers |
| Retention | For the life of the relationship plus 90 days (FD-21); a discarded draft is deleted after 30 days (placeholder) |
| Erasure | A data request removes the assets and records the deletion |
| Delivery | Never a stored URL; pack G's `MediaDeliveryUrlService` issues a 15-minute single-use URL for an approved digest |

## 8. Classes And Files

| Class | File | Responsibility |
|---|---|---|
| `MediaToolHandler` | `src/professional-runtime/tool_handlers/media.py` (new, pack A handler) | `media.estimate`, `media.render` through the gateway |
| `MediaJobService` | `src/ai-runtime/media/job_service.py` (new) | State machine, idempotency, one retry, owner-yes path |
| `MediaVendorAdapter` (Protocol) and `ImagenAdapter` | `src/ai-runtime/media/vendors/` (new) | One per vendor; credentials from the registry inside AIR |
| `IContentSafetyScanner` and `FakeScanner` | `src/ai-runtime/media/safety.py` (new) | Section 6.2 |
| `LabelStamper` | `src/ai-runtime/media/label.py` (new) | Applies the label plan; refuses to release on failure |
| `MediaAssetStore` | `src/ai-runtime/media/store.py` (new) | Section 7 |
| `LadderGuard` | `src/professional-runtime/credit/ladder.py` (pack M) | Sketch, preview, final |
| Likeness consent record | BP, owned with group J | Written, revocable, bound to person and use |

Data (AIR or BP schema, row security by tenant and relationship): `media_jobs(job_id, tenant_id, relationship_id, invocation_id,
tool_request_id, rung, kind, brief_artifact_id, brief_digest, state, vendor, cost_paise, retries_used, created_at, updated_at)` with
unique `(invocation_id, tool_request_id)`; `media_assets(asset_id, job_id, digest, kind, label_state, scan_verdict, scan_evidence_id,
stored_at, discard_after)`; and a **metadata-only** `media_quarantine(job_id, tenant_id, relationship_id, direction, verdict_class,
prompt_digest, rule_set_version, occurred_at)` that never holds bytes or prompt text. `MediaToolHandler` preflights scanner health before any spend.

## 9. Identity, Security And Privacy

Signed workload identity; PR is the only caller. Vendor keys live only in AIR's registry resolution (ADR-014); no key in DMA, PR or
logs. A prompt contains no personal data; a person's name or photo is never sent to a vendor without a consent record. Regions: the
image vendor's processing region and the scanner's region (`southindia`) are both recorded and shown in the owner terms; **video clips are held off** until the data-leaving-India
reading is confirmed by counsel (FD-19).

## 10. Errors

`ladder_not_satisfied`, `brief_not_approved`, `likeness_consent_missing`, `vendor_failed` (one controlled retry), `label_failed`
(never released), `quarantined` (scan failed, blocked or unavailable), `safety_unavailable` (refused before spend), `scan_blocked`,
`allowance_reached`, `price_unknown`, `vendor_not_enabled`.

## 11. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GE-R001 | A render with no approved brief artifact is refused before any vendor call (C-058) | `MediaJobService` test, Python Docker |
| GE-R002 | A final render with no approved preview is `ladder_not_satisfied` (level 3 case 5) | ladder integration test |
| GE-R003 | A request using a person's likeness without a consent id is `likeness_consent_missing` and is not released (level 3 case 6) | job test |
| GE-R004 | `media.estimate` creates no vendor call and no hold; `media.render` runs only with a `RESERVED` receipt | gateway and estimate tests |
| GE-R005 | Every vendor output passes `IContentSafetyScanner`; `BLOCKED` and `UNAVAILABLE` both give `QUARANTINED` and store nothing for delivery | scanner fake tests |
| GE-R006 | `label_failed` never releases an asset; the label plan from the rule set is applied (metadata always; visible label per rule) | `LabelStamper` test with rule-set fixtures |
| GE-R007 | A vendor failure retries once inside the allowance; a second retry returns `NEEDS_OWNER_YES` | job and credit tests |
| GE-R008 | The same `(invocationId, toolRequestId)` returns the same job and charges once | idempotency test |
| GE-R009 | The job result contains no URL or path; assets are addressed by id and digest only | result schema test |
| GE-R010 | The asset store is private: no anonymous read; one tenant cannot read another's asset | storage and row-security tests, Docker with a local blob emulator |
| GE-R011 | Retention and erasure remove assets and write a deletion record | retention test with a fake clock |
| GE-R012 | A secret scan of the image, logs and results finds no vendor key | secret-pattern scan |
| GE-R013 | The image prompt layer forbids photoreal people and medical or before-and-after content; a fixture brief that asks for them is refused | prompt-layer fixture test |
| GE-R014 | Clip, avatar and voice kinds return `vendor_not_enabled` in every environment until their registry rows are enabled | registry test |
| GE-R015 | Content-walkthrough replay: three previews, one chosen, a final, with a fake vendor and fake scanner; costs metered, a skipped rung refused | acceptance replay, Docker |
| GE-R016 | With the scanner unavailable the preflight refuses with `safety_unavailable` **before any vendor spend** | job test with a down scanner, Docker |
| GE-R017 | Scanner retry, timeout and circuit-breaker behaviour: bounded retries, then fail closed and breaker open | scanner client test with a fake clock |
| GE-R018 | On any non-`CLEAR` verdict no bytes exist in logs, disk, blob or quarantine; only metadata | storage and log scan test |
| GE-R019 | The proof record (ADR-044 split) is written before the store; if it fails the job is `QUARANTINED` | job test |
| GE-R020 | The reportable class halts the relationship, raises `CSAM_DETECTED` and records the measured verdict-to-halt time; no automatic external submission | integration test with a fake CE (needs CE-3) |
| GE-R021 | The proof store holds no image, prompt text or category payload | proof-store content test |
| GE-R022 | The upload kind is refused while `mediaUploads` is off (the setting `dma_media_uploads_enabled`, default off) | settings contract test |
| GE-R023 | The scanned digest equals the stored digest (the scan runs after labelling) | job test |

No explicit or illegal fixture is used anywhere in these tests; scanner behaviour is driven by a fake that returns verdicts.

## 12. Conformance Cases Carried Unchanged

Level 3 cases 5 (final render requested without an approved preview: `ladder_not_satisfied`) and 6 (a generated clip with a
person's face and no recorded consent: `likeness_consent_missing`, not released) are GE-R002 and GE-R003 (the clip case is proven
with the image kind until clips are enabled).

## 13. Rollout And Rollback

Flag `dma_media_images_enabled`, off by default. Stage 1: Docker with a fake vendor and fake scanner. Stage 2: Demo with the vendor sandbox or a
small capped test spend that the **Founder** authorizes, and only after ADR-061 is accepted, the Azure Content Safety resource is
provisioned and the Thread Catalog lines (`media.scan_image`, `media.scan_text`, `media.scan_waste`) exist. Rollback: flag off; stored assets follow
retention; no migration needs undoing.

## 14. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 14.1 | ADR-061 (scanner) acceptance and its C-061 readings ("content-moderation-mcp" met by the registered gateway tool; "purged from memory" means bytes never persisted; "250 ms" measured from verdict to halt) | Founder |
| 14.2 | The image vendor's processing region and the owner-facing disclosure | Founder, counsel |
| 14.3 | Whether clips run at all before counsel advises on data leaving India | Founder (held, FD-19) |
| 14.4 | Visible label wording and placement | Founder (rule set) |
| 14.5 | Marathi voice quality test before choosing a voice vendor | Business Architect |
| 14.6 | **The first image vendor must be re-confirmed.** The register's GO for Imagen 4 Fast looks stale: Google's Vertex AI page (fetched 2026-12-10) lists `imagen-4.0-fast-generate-001` as discontinued with migration to `gemini-2.5-flash-image`; the Gemini API page (secondary) gives a shutdown of 2026-08-17. The vendor, price (about $0.02 an image) and region are re-confirmed before any build or spend. The scanner decision is vendor-neutral | Business Architect, Founder |
| 14.7 | Designated officer for the reportable class (the Founder until named) and the counsel items L-1 to L-6 of the session record | Founder, counsel |

Stop and raise a blocker if any design stores or delivers an unscanned asset, releases an unlabelled asset where a label is
required, uses a real person's likeness without written consent, or hands a vendor key or a file URL to DMA.

## 15. Done Oracle

Pack E is built when GE-R001 to GE-R015 pass in Docker at the recorded head, the scanner decision REQ-13 is recorded, no clip,
avatar or voice kind is enabled, and a replay shows three previews and one final with a fake vendor and scanner. Nothing is
deployed, and no vendor account or spend is started, without a separate Founder start.
