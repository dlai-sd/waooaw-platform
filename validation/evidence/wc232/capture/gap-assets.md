# WC-232 gap resolution: S09/S10 owner-facing asset read, S06 attachments

## Part A. Owner-facing asset read (M04-A04-01/02, BP04-10-a, ADD-13)

### What exists (reused)
- Private content-addressed store, key `{tenant}/{relationship}/{digest}`, written only by AIR, read by BP: `src/ai-runtime/media/store.py:99-150` (`MediaAssetStore`, `BP_READER`, `AssetNotFound`; no URL ever made).
- BP read port for that store: `IApprovedAssetBlobStore.ReadAsync(tenant, relationship, assetRef)` with `AssetRefs.IsSafe`, 16 MB cap: `src/business-platform/Services/Publication/ApprovedAssetDelivery.cs:10-45`; HTTP implementation with managed-identity token: `HttpApprovedAssetBlobStore.cs:128-172`; registered `Wc218BRegistration.cs:33-47`.
- Digest proof from stored bytes: `StoreBackedApprovedAssetSource.DigestOf` (`ApprovedAssetDelivery.cs:82`).
- Owner authorisation: `RealWorkController` (`[Authorize]`, `[CustomerIdentityRoute(requiresMembership: true)]`, `TenantAsync` = gate + tenant item + `IsActiveParticipantAsync`, one closed 404 `EMPLOYMENT_NOT_ACCESSIBLE`), `RealWorkController.cs:20-160`.
- Artifact media binding: artifact content `media[]` entries (`assetId`/`assetRef`, `digest`/`assetDigest`); approval canonicalises `{assetId, digest}` (`ApprovalArtifactService.cs:356-393`); producer `skill_visual_content.py:520,613`.
- Only prior media route: anonymous provider token fetch `PublicationMediaController.cs` (not owner usable, correctly not reused).

### Verdict
Reuse. No new storage, no new URL. A missing Web/BP endpoint is not a fundamental limitation; the read is a minimal compatible projection over existing store + authorisation.

### Implemented
- `src/business-platform/Services/RealWork/OwnerArtifactMediaReader.cs`: reads an asset only if the stored artifact (same tenant+relationship) lists it; expected digest comes from the artifact entry (`digest`, `assetDigest`, or an `assetRef` that is itself a 64-hex digest); bytes must hash to it; type must be png/jpeg/webp/gif. Everything else returns null.
- `RealWorkController.GetArtifactMediaAsync`: `GET api/v1/employment/relationships/{rid}/real-work/artifacts/{artifactId}/media/{assetId}`; membership/tenant via `TenantAsync`; foreign/absent/unlisted/digest-mismatch/not-renderable all -> 404 `EMPLOYMENT_NOT_ACCESSIBLE`; streamed with `Cache-Control: private, no-store`, `nosniff`; new optional ctor param `OwnerArtifactMediaReader? media` (existing tests unaffected). Registered in `Program.cs` (singleton).
- Web proxy `web/app/api/relationships/[relationshipId]/real-work/artifacts/[artifactId]/media/[assetId]/route.ts` (session required, id validation, only image types relayed, 404 otherwise).
- `ArtifactView.tsx`: `OwnerPicture` fetches the proxy and shows an `<img>` from a tab-local object URL only on success; otherwise the existing "Preview unavailable". `ArtifactView` takes optional `relationshipId` (wired from `CreativeWorkspace`). `model.ts` accepts `assetId` as the reference when `assetRef` is absent.

### Tests (written, not run)
- `tests/business-platform.Tests/OwnerArtifactMediaReaderTests.cs` (listed ok, unlisted, foreign tenant/relationship, digest mismatch, non-renderable type, digest-as-ref, unsafe id).
- `.../media/[assetId]/route.test.ts` (stream + headers, 404 relay, type refusal, unsafe id, 401).
- `web/components/experience/creative/ArtifactMedia.test.tsx` (renders only after authorised read; refused read keeps unavailable).

### Residual
- Controller-level 404 for non-member is covered by reuse of `TenantAsync` (not separately unit-tested for the new action; test harness passes null relationships service).
- Whether production artifacts carry `digest`/`assetDigest` or a digest-valued ref is by producer (`skill_visual_content.py` emits both `assetId` and `digest`); an artifact with neither shows "Preview unavailable". Real store configuration (`AssetStoreOptions.ContainerUri`) must be set, else `UnconfiguredApprovedAssetBlobStore` -> 404 -> unavailable (truthful).
- Motion (video/audio) still unavailable (types not admitted).

## Part B. Attachments (S06)

### What exists
- Governed ingestion only for owner VOICE audio: `VoiceContributionsController.cs:17-181` (session, audio upload, transcript, correction, send, erasure; membership required) and `WhatsAppMediaQuarantineService.cs:49-80` (allowlist `audio/ogg; codecs=opus`, `audio/mpeg`, declared/detected/signature type agreement, stop fence, quarantine record, scan verdict).
- No `IFormFile`/multipart/attachment handling in `src/business-platform`, `src/professional-runtime` or `src/ai-runtime` (grep: only WhatsApp journey/route files mention "attachment" textually). No owner document/image upload route, no size/type policy for documents, no scan or custody for them, no consent record for them, no linkage to the relationship workspace.
- Composer hooks are ready and inert: `Composer.tsx:45-47,72-73,176-194,255-258`, `composer-logic.ts:184-195` (`admittedAttachmentTypes` default empty -> truthful "not accepted" notice).

### Verdict: PARTIAL (demonstrated limitation, no web change)
The only governed ingestion is audio voice, which is a separate, already-delivered path (voice composer), not a general attachment. Pointing the composer uploader at it would mis-state what is admitted and would send non-audio files into an audio-only quarantine. No server endpoint publishes admitted types, so there is nothing for `admittedAttachmentTypes` to read. Therefore nothing was wired; the truthful limitation message stays.

### Missing (precise)
1. Owner upload route (relationship-scoped) with size/type allowlist and a server-published admitted-types read.
2. Quarantine + malware/content scan for documents/images (existing quarantine service is audio-only and WhatsApp-record shaped).
3. Custody: a private store location/retention/erasure rules for owner files (the media store is AIR-written, `AIR_WRITER` only; BP is read-only by design).
4. Consent/purpose policy for owner files and how the professional ingests them (ingestion into owner-memory/evidence).

### Impact
Owners cannot attach files in the composer; composer says attachments are not accepted. No fabricated capability.

### Recommended resolution
Escalate: items 3 and 4 need new storage, custody and consent policy (Founder/Enterprise Architect decision, ADR). Once decided, reuse `WhatsAppMediaQuarantineService` pattern for 1-2, then bind the composer uploader to the new route and feed `admittedAttachmentTypes` from its read.
