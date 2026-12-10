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
| Pictures (Starter) | Google Imagen 4 Fast, about $0.02 an image, commercial use allowed: **GO** | **Yes** |
| Short clips (Runner) | Google Veo 3.1 Lite or Fast: GO-WITH-CHANGE (billing unit to confirm on a real invoice; made in a US region, so data leaves India) | No |
| Indian-language voice | Sarvam Bulbul V4 Flash: GO (Marathi not shown on the pages read; test first) | No |
| Owner avatar | HeyGen: GO-WITH-CHANGE (price and training opt-out to confirm; written consent required) | No |
| Kling direct | **NO-GO** | Never |

## 3. What Exists And What Is New

| Item | Exists | New |
|---|---|---|
| Gateway, reservation and evidence for every external call | `ConstitutionalToolGateway` (pack C) | Media tools plug in |
| Provider registry and credentials | ADR-042, model registry (WC-198) | Rows for the image vendor |
| Cost metering | Offering usage (pack M) | Components `media.image`, later `media.clip_5s`, `media.avatar_minute` with Thread Catalog entries |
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
REQUESTED → ESTIMATED → QUEUED → RENDERING → SAFETY_SCAN → LABELLING → READY
                                    ↓              ↓             ↓
                                 FAILED        QUARANTINED     FAILED
READY → RELEASED (asset approved for use)   READY → DISCARDED (owner rejects or retention)
```

| State | Meaning | Rule |
|---|---|---|
| ESTIMATED | Cost and ladder checked (pack M) | No vendor call yet |
| RENDERING | Vendor call in flight | One controlled retry inside the allowance; the second needs the owner's yes |
| SAFETY_SCAN | Mandatory before the asset is stored or shown (C-061) | Fail closed |
| QUARANTINED | The scan failed or was unavailable | Asset is not stored for delivery; owner told plainly; platform operators notified for the reportable classes |
| LABELLING | Metadata and, where the rules require, a visible label are applied | `label_failed` never releases |
| READY | A stored draft asset with digest, label state, cost and vendor | Not yet approved for use |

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

### 6.2 Content safety scanner (decision pending)

C-061 requires a mandatory scan for synthesised media before any storage or delivery, including a reportable class (the claim names
the child-abuse category and the mandatory reporting duty under Indian law). The **interface** is fixed here; the **product** is a
technology choice with no ADR, so it is a stop condition:

```python
class IContentSafetyScanner(Protocol):
    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict: ...  # CLEAR | BLOCKED | UNAVAILABLE
```

`UNAVAILABLE` is treated as `QUARANTINED` (fail closed). Tests use a fake. Raised as **REQ-13** to the Enterprise Architect and the Security
Architect: which scanner, where it runs, and the reporting procedure. No real vendor output is stored until it is decided.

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
unique `(invocation_id, tool_request_id)`; `media_assets(asset_id, job_id, digest, kind, label_state, scan_verdict, stored_at,
discard_after)`.

## 9. Identity, Security And Privacy

Signed workload identity; PR is the only caller. Vendor keys live only in AIR's registry resolution (ADR-014); no key in DMA, PR or
logs. A prompt contains no personal data; a person's name or photo is never sent to a vendor without a consent record. Region: the
image vendor's processing region must be recorded and shown in the owner terms; **video clips are held off** until the data-leaving-India
reading is confirmed by counsel (FD-19).

## 10. Errors

`ladder_not_satisfied`, `brief_not_approved`, `likeness_consent_missing`, `vendor_failed` (one controlled retry), `label_failed`
(never released), `quarantined` (scan failed or unavailable), `allowance_reached`, `price_unknown`, `vendor_not_enabled`.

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

## 12. Conformance Cases Carried Unchanged

Level 3 cases 5 (final render requested without an approved preview: `ladder_not_satisfied`) and 6 (a generated clip with a
person's face and no recorded consent: `likeness_consent_missing`, not released) are GE-R002 and GE-R003 (the clip case is proven
with the image kind until clips are enabled).

## 13. Rollout And Rollback

Flag `mediaImages`, off by default. Stage 1: Docker with a fake vendor and fake scanner. Stage 2: Demo with the vendor sandbox or a
small capped test spend that the **Founder** authorizes, and only after REQ-13 is decided. Rollback: flag off; stored assets follow
retention; no migration needs undoing.

## 14. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 14.1 | REQ-13: the content safety scanner product, where it runs and the reporting procedure | Enterprise Architect, Security Architect, counsel |
| 14.2 | The image vendor's processing region and the owner-facing disclosure | Founder, counsel |
| 14.3 | Whether clips run at all before counsel advises on data leaving India | Founder (held, FD-19) |
| 14.4 | Visible label wording and placement | Founder (rule set) |
| 14.5 | Marathi voice quality test before choosing a voice vendor | Business Architect |

Stop and raise a blocker if any design stores or delivers an unscanned asset, releases an unlabelled asset where a label is
required, uses a real person's likeness without written consent, or hands a vendor key or a file URL to DMA.

## 15. Done Oracle

Pack E is built when GE-R001 to GE-R015 pass in Docker at the recorded head, the scanner decision REQ-13 is recorded, no clip,
avatar or voice kind is enabled, and a replay shows three previews and one final with a fake vendor and scanner. Nothing is
deployed, and no vendor account or spend is started, without a separate Founder start.
