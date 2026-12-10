# DMA Media Gateway: First Image Vendor Re-Confirmation (Pack E)

**Model recommendation:** a mid-tier reasoning model is enough for this task; it is source checking and arithmetic, not design.

| Field | Value |
|---|---|
| Office | Chief Business Architect (Office 03), one session, read/write requested by the Founder on 2026-12-10 |
| Branch | `ib/210/dma-mesh-build-packs` (no commit, no push, no branch change) |
| Answers | Pack E section 14.6; Go / No-Go register row MD1 (strategy, Founder-served, not edited) |
| Status | **ADVISORY, FOR FOUNDER DECISION.** Documentation only. No code, no vendor account, no spend |
| Fetched | All web sources read on **2026-12-10**. Marks: **VERIFIED** (read on the vendor's own page), **SECONDARY** (third-party page or search excerpt only), **UNVERIFIED** (not found, not opened, or my inference) |
| Exchange rate used | **USD/INR 92.4109**, the FBIL reference rate for 2026-12-09 as published through RBI (read on a re-publisher, so SECONDARY; CEIC shows 92.932 for 2026-12-02). The Thread Catalog baseline of 87.00 (2026-07-30) is stale by about 6% |
| Legal | No legal advice. Points for counsel are marked **COUNSEL** |

## 1. Finding

The register's MD1 GO is **dead on its face**. Imagen 4 Fast is retired or shutting down on both Google surfaces, and today (2026-12-10) is after both dates.

- Vertex AI lifecycle page: `imagen-4.0-generate-001`, `imagen-4.0-ultra-generate-001`, every Imagen 3 and `imagegeneration@00x` retired **2026-06-30**, replacement `gemini-2.5-flash-image` (VERIFIED). The `imagen-4.0-fast-generate-001` row is not in the retired table I read, though the Enterprise Architect session of the same day reported it as discontinued; treat it as retired with its family (UNVERIFIED for that single row).
- Gemini API page: Imagen 4 standard, ultra and fast "deprecated and will be shut down on **August 17, 2026**; migrate to Gemini 3.1 Flash Image" (VERIFIED, official page via search excerpt).
- The Vertex pricing page **still lists** Imagen 4 Fast at $0.02 per image (VERIFIED). That is the stale row the register copied.
- The replacement named in June (`gemini-2.5-flash-image`) is itself **deprecated, retiring 2027-03-15**, replacement `gemini-3.1-flash-lite-image` (VERIFIED). Do not build on it.

## 2. Decision Table

| Item | Recommendation |
|---|---|
| **Vendor and model** | **Google, Vertex AI, `gemini-3.1-flash-lite-image` ("Nano Banana 2 Lite")**, generally available, 1K output, text prompt to image. Registry row, not code: model id, endpoint `global`, cost level Low, **disabled until the Founder starts** |
| **Price** | **$0.034 per 1K image** at Standard pay-as-you-go (output 1,120 tokens at $30 per 1M; VERIFIED). Prompt tokens add well under $0.001. Flex or Batch halves the output rate to $15 per 1M, about $0.017 (read from the same page; the tier heading was not captured, so confirm; Flex is latency-tolerant and not for live previews). At 92.41: about **₹3.14 raw per image**, **₹3.61** with the Thread Catalog's 15% markup. The register said $0.02 (₹1.85 raw) |
| **Region and residency consequence** | Standard, Priority and Provisioned Throughput are **`global` only** (VERIFIED). Google states global endpoints "process data anywhere globally" and "don't support data residency requirements" (VERIFIED). **There is no India processing for this model**; prompts leave India. Stored assets stay where WAOOAW stores them (Azure, ADR-010). The owner terms must say "processed in any Google location worldwide" (pack E 14.2). Prompts carry no personal data by pack rule, which keeps the exposure small. Cross-border position is **COUNSEL** |
| **Commercial use and output** | Google: customers "retain full ownership and control over prompts ... and generated outputs"; generative AI copyright indemnification is offered to enterprise customers (VERIFIED, AI Trust page). Exact scope of indemnity and any output restrictions: **COUNSEL** (not read in the Service Specific Terms) |
| **Training on inputs** | **No.** Google does not use Customer Data to train or fine-tune models without permission; Service Specific Terms section 18, on by default, no opt-out needed (VERIFIED). Limited retention applies; zero-data-retention settings exist (page not read; UNVERIFIED in detail) |
| **Watermark and provenance** | C2PA Content Credentials are signed automatically by Google for this model (VERIFIED). SynthID on this model's output is **UNVERIFIED** (the Trust page names SynthID as a Google capability; the model page does not state it). C2PA is stripped by any re-encode or resize, so pack E's own label and provenance metadata (MD6) remain mandatory |
| **Lifecycle** | GA 2026-06-23 (lifecycle page); retirement "June 28, 2027 or later"; at least 45 days notice (VERIFIED). Imagen 4 lived about 10 months, so plan for a swap inside a year |
| **Invoice** | Billing accounts with an India address are invoiced **in INR by Google Cloud India Private Limited**, GSTIN collected (VERIFIED, support page; older text). The price list is USD; INR SKU prices apply (VERIFIED), INR per-image SKU not read (UNVERIFIED). GST input credit: ask the CA |
| **Rate limits** | **UNVERIFIED** (the quotas page did not load). Check the global quota for this model in the console before any load plan |
| **Fallback vendor** | **Azure Foundry image model, first choice `gpt-image-2` family or `gpt-image-1-mini` while it lasts**, second **FLUX.2 [pro] on Foundry** ($0.03 for the first megapixel, Azure pricing page excerpt). Registry rows only, disabled; build one adapter at a time (first build stays single-vendor) |
| **Change in pack E** | See section 6 |
| **Change in Thread Catalog** | See section 6 |
| **Biggest risks** | (1) Every shortlisted route processes outside India. (2) Fast model churn: the register's GO went stale in about six months. (3) 1K only: pack E's 1080x1350 asset needs a crop or an upscale step. (4) Price is 1.7 times the register's figure |

Why Google over the Azure-first route: the evidence is complete only for Google (price, lifecycle, training, provenance, INR invoice all read on official pages), and Google was already the register's vendor so no new vendor relationship is added. Azure is the better fit for ADR-010 (one cloud, one bill, managed identity), but its image price and lifecycle are not verified (section 3), and it also has no India image region. If the Founder weighs single-cloud above evidence, the Azure route becomes primary once the Azure price is confirmed (section 7, item F2).

## 3. Alternatives Compared

| | **A. Google `gemini-3.1-flash-lite-image` (recommended)** | **B. Google `gemini-3.1-flash-image`** | **C. Azure OpenAI image (`gpt-image-1-mini`, `gpt-image-2` family)** | **D. FLUX.2 [pro] on Foundry** |
|---|---|---|---|---|
| Price per image | $0.034 at 1K (VERIFIED) | $0.067 at 1K; $0.045 at 512 px (VERIFIED) | Azure rates are per token and **not extracted** (UNVERIFIED). OpenAI list for mini, 1024 square: $0.005 low, $0.011 medium, $0.036 high (SECONDARY, 2026-03-27). OpenAI's own page now lists only `gpt-image-2.x` ($30 per 1M output tokens) and says earlier GPT Image models "have shut down" there (VERIFIED). A `gpt-image-2` figure per image is UNVERIFIED (about $0.008 low to $0.03 medium if token counts match the older table; my inference) | $0.03 first megapixel, $0.015 each further (Azure pricing page excerpt; BFL direct matches, SECONDARY) |
| India processing | No (global only) | No (global, `us`, `eu` multi-region) | **No**: `gpt-image` models appear in the Americas, Europe and Middle East and Africa tables and **not in the Asia Pacific table (which holds `southindia`)** (VERIFIED, reading of the table updated 2026-11-24; confirm in the portal for our subscription) | No: Global Standard, Data Zone EU (SECONDARY) |
| Commercial use | Customer owns outputs (VERIFIED); indemnity scope COUNSEL | Same | Output rights and Microsoft's copyright commitment not read: **COUNSEL** | Pro is commercial; the dev and klein 9B variants are non-commercial (SECONDARY) |
| Training on inputs | No (VERIFIED) | No (VERIFIED) | No: prompts and completions are not used to train base models; automated and sampled abuse review applies (VERIFIED, Learn excerpt) | Hosted by Azure under the same Foundry data terms (UNVERIFIED for partner-model nuance) |
| Rate limits | UNVERIFIED | UNVERIFIED | UNVERIFIED (Azure quota per deployment) | UNVERIFIED |
| Invoice | INR via Google Cloud India (VERIFIED) | Same | Azure bill; INR option for our tenant UNVERIFIED | Azure bill, same |
| Azure-first and governance fit | Second cloud account and key in Key Vault; fits ADR-042 gateway and WC-198 row (provider, model, endpoint, cost level) equally | Same | **Best**: one cloud, one identity, one bill, same Key Vault custody | Same as C |
| Lifecycle | GA, retire June 2027 or later (VERIFIED) | GA, May 2027 or later (VERIFIED) | `gpt-image-1-mini` Azure deprecation 2027-04-07 (SECONDARY); `gpt-image-2` family listed in region table (VERIFIED) | Current per BFL (SECONDARY) |
| Verdict | **Primary** | Quality upgrade tier, not Starter | **Fallback, and primary candidate if price confirms** | Second fallback |

Not assessed: Stability AI direct, Ideogram, Adobe Firefly. None was fetched, so no claim is made for them.

## 4. Cost Model Effect (u_i)

Basis: Founder cost-model run, P50 images per month **Starter 15, Runner 39, Winner 48**. `cost-model.js` charges `P50 x (1 + buffer 50%) + infra + boost`, with `u_i = 2.3` (this equals the Thread Catalog's marked-up 230 paise: raw ₹2.00 plus 15%). FX 92.4109 as stated above. Unit rupees = USD x 92.4109 x 1.15.

| Scenario | USD per image | u_i (₹, marked up) | Change in u_i vs 2.30 |
|---|---|---|---|
| Register's figure (stale) | 0.020 | 2.13 | -0.17 |
| **A: Standard (recommended)** | **0.034** | **3.61** | **+1.31** |
| A at Flex or Batch | 0.0168 | 1.79 | -0.51 |
| B: 3.1 Flash Image at 1K | 0.067 | 7.12 | +4.82 |
| C: `gpt-image-1-mini` medium (SECONDARY price) | 0.011 | 1.17 | -1.13 |

Change in platform cost per plan per month, in rupees (image line only, then with the model's 50% buffer):

| Plan | Images (P50) | **A Standard: direct** | **A: with buffer** | A at Flex: direct | A at Flex: with buffer | C mini medium: with buffer (UNVERIFIED price) |
|---|---|---|---|---|---|---|
| Starter | 15 | **+19.70** | **+29.55** | -7.72 | -11.58 | -25.45 |
| Runner | 39 | **+51.22** | **+76.83** | -20.07 | -30.10 | -66.17 |
| Winner | 48 | **+63.04** | **+94.56** | -24.70 | -37.06 | -81.43 |

Reading: on the recommended route the image line rises from about ₹34.50 to about ₹54.20 for Starter (15 x 2.30 to 15 x 3.61). Fit-price arithmetic from the model's own formula (`cost / (1 - 55% floor) x 1.18 GST`), with nothing else changed: about **+₹78 Starter, +₹202 Runner, +₹248 Winner** against the current fits. This is arithmetic for the Founder's run, not a price proposal. Sensitivity: at the old 87.00 rate, A is ₹3.40 per image; every ₹1 of USD/INR moves it by about 0.039. Runner and Winner image counts include skills beyond the first build's Starter pictures; the pack E first build is images only.

## 5. What Remains Open on the Facts

1. Rate limits and quota for `gemini-3.1-flash-lite-image` on the global endpoint (UNVERIFIED).
2. SynthID presence on this model's output (UNVERIFIED); C2PA is VERIFIED.
3. Exact pixel size for the 1K 4:5 output against the 1080x1350 asset in pack E (UNVERIFIED; the model page lists 1K only and the 4:5 ratio).
4. Azure per-image price for `gpt-image-1-mini` and the `gpt-image-2` family from the Azure Retail Prices API or portal, and whether our tenant can be billed in INR (UNVERIFIED).
5. Whether Flex pricing fits the preview rung's latency (UNVERIFIED).
6. `imagen-4.0-fast-generate-001` itself on the Vertex lifecycle table (UNVERIFIED; family is retired).

## 6. Proposed Changes (Not Made)

**Pack E (`dma-group-e-media-build-pack.md`)**
- Section 2 table row "Pictures (Starter)": replace the Imagen text with `gemini-3.1-flash-lite-image` on Vertex AI global endpoint, about $0.034 an image; keep "after re-confirmation" until the Founder decides.
- Section 5 sample result: `"vendor": "imagen-4-fast"` becomes `"gemini-3.1-flash-lite-image"`; `costRupees: 5.1` for three previews becomes about 10.8 at ₹3.61 each (marked up).
- Section 8 (`ImagenAdapter`): rename `GeminiImageAdapter`, with a second adapter slot for Azure Foundry images (disabled, not built).
- Section 9 (identity, security and privacy): record the processing region as "global, any Google location" next to the scanner's `southindia` (section 6).
- Section 11: add the tests listed below as new GE cases.
- Section 14.2: write the disclosure in the owner terms; **COUNSEL** reviews. Section 14.6: close with a pointer to this record once the Founder decides.
- Add a gate: asset step re-encodes lose C2PA, so label stamping adds WAOOAW's own metadata (MD6) and keeps the Google-signed original in the proof store reference only.
- Add a GE test: a registry row with a retired or unknown model id returns `vendor_not_enabled` before spend (model churn).
- Add a quarterly vendor re-check line (lifecycle page, price page) to the runbook.

**Thread Catalog (`architecture/reference/billing/thread-catalog.md`)** (Founder action required under C-091)
- No `media.image` entry exists. Add `media_image_gemini_flash_lite`, provider Google Vertex AI, unit per 1K image, raw about 314 paise at 92.41, markup 15% to about 361 paise, mapped to pack E component `media.image`.
- The existing `image_gen_per_image` row (Kling or Stable Diffusion, 230 paise) names a vendor the register marks NO-GO (MD3); mark it superseded for DMA.
- Re-baseline FX from 87.00 to the current rate at the same Founder action (every INR line is affected, not only images).

**Cost model (`strategy/dma-brainstorm/cost-model.js`)**: `u_i` 2.3 to about 3.6 for the recommended route; the Founder's run owns this edit.

## 7. Proposed Edit List for Go / No-Go Row MD1 (Not Made)

Current row: `MD1 | Media | Pictures for Starter | GO | Google Imagen 4 Fast about $0.02 per image on Vertex (pricing page, 2026-12-09); commercial use allowed under the Preview terms. | Use it; add a no-real-faces and no-medical-claims check in the prompt layer.`

1. **Verdict GO to CHG.** The model the row names is retired; the row's source (the pricing page) still carries the old price row.
2. **Evidence cell:** Imagen 4 retired on Vertex 2026-06-30 and shut down on the Gemini API 2026-08-17; `gemini-2.5-flash-image` retires 2027-03-15. Current Google model `gemini-3.1-flash-lite-image`, GA, $0.034 per 1K image (Standard; about half at Flex or Batch), **global endpoint only**, so processing is not in India. Customer owns outputs, no training on inputs, C2PA signed; SynthID, rate limit and exact pixel size not confirmed. Replace "Preview terms" (no longer the basis).
3. **Action cell:** Use it after the Founder accepts global processing and about ₹3.6 per image; keep the no-real-faces and no-medical-claims check; add an Azure Foundry image model as the registry fallback; re-check each quarter.
4. **Add an open-question row** (new ID, for example MD8): Azure Foundry image price per image and INR billing, and rate limits, to be read in the portal.
5. **Add to MD2's action:** "India processing is also not offered for images," so the data-leaving-India point covers pictures too, not only clips.
6. Strategy cost note: `u_i` placeholder 2.3 to about 3.6 (section 4).

## 8. What Remains For The Founder And For COUNSEL

**Founder**
- F1. Choose: Google primary on the evidence (recommended) or Azure primary on single-cloud fit once priced.
- F2. If Azure leans primary, authorize reading the Azure price in the portal, then re-run section 4 row C.
- F3. Accept or refuse images processed outside India (pack E 14.2), and the owner-facing wording.
- F4. Decide the rupee price effect (the section 4 arithmetic) and whether Flex or Batch is acceptable for previews.
- F5. Approve the Thread Catalog entry and FX re-baseline (C-091); apply the register and cost-model edits (strategy is Founder-served).
- F6. Authorize a Google Cloud billing account (India entity, GSTIN) only at a separate start; nothing is created here.

**COUNSEL**
- L1. Cross-border transfer of prompts (no personal data by design) to a global endpoint under the Digital Personal Data Protection Act and any sector rule.
- L2. Output ownership and the scope of Google's copyright indemnification for Starter pictures; same question for Microsoft's commitment on the fallback.
- L3. Whether a C2PA-stripped, WAOOAW-labelled image meets the MeitY labelling requirement (MD6) and ASCI (MD7).
- L4. GST treatment of the Google Cloud India invoice and input credit (this is for the CA as well).

## 9. Sources (all fetched 2026-12-10 unless stated)

| # | Source | Used for | Mark |
|---|---|---|---|
| 1 | cloud.google.com/model-garden/pricing (redirect of the Vertex pricing page) | Imagen 4 Fast $0.02 row still present; Flash-Lite Image $0.034, Flash Image $0.067, 2.5 Flash Image $30 per 1M output; Flex or Batch $15; INR SKU note | VERIFIED |
| 2 | docs.cloud.google.com/gemini/platform/models/model-versions | Imagen 4 generate and ultra retired 2026-06-30; 2.5 Flash Image retires 2027-03-15; 3.1 Flash-Lite Image GA, retire 2027-06-28 or later; 45-day notice | VERIFIED |
| 3 | ai.google.dev/gemini-api/docs/models/imagen (search excerpt, page dated 2026-06-15) | Imagen 4 standard, ultra, fast shut down 2026-08-17 | VERIFIED (excerpt) |
| 4 | docs.cloud.google.com/gemini/platform/models/gemini/3-1-flash-lite-image | Model facts: global only; 1K; 4:5; C2PA; person generation supported | VERIFIED |
| 5 | docs.cloud.google.com/gemini/platform/models/gemini/3-1-flash-image and 2-5-flash-image | Region lists (`global`, `us`, `eu`; US and EU ML processing only) | VERIFIED |
| 6 | docs.cloud.google.com/gemini/platform/resources/locations and data-residency | Global endpoints process anywhere; no residency guarantee | VERIFIED |
| 7 | cloud.google.com/security/compliance/ai-trust-and-transparency | No training (SST section 18), output ownership, indemnification, SynthID and C2PA mention | VERIFIED |
| 8 | docs.cloud.google.com/gemini/platform/models/safety/content-credentials | C2PA signed by Google; model list | VERIFIED |
| 9 | support.google.com/cloud/answer/7523059 (search excerpt) | India billing accounts invoiced in INR by Google Cloud India | VERIFIED (excerpt, older text) |
| 10 | learn.microsoft.com Foundry models sold by Azure, region availability (page updated 2026-11-24) | `gpt-image` models absent from the Asia Pacific table | VERIFIED (own reading) |
| 11 | azure.microsoft.com/pricing/details/azure-openai | GPT-Image series priced per token; figures not extracted | UNVERIFIED for price |
| 12 | learn.microsoft.com Foundry data privacy (search excerpt) | No training on prompts and completions; abuse review | VERIFIED (excerpt) |
| 13 | developers.openai.com/api/docs/pricing and image-generation guide | `gpt-image-2.x` token rates; earlier GPT Image models shut down on OpenAI | VERIFIED |
| 14 | aifreeapi.com GPT Image 1 Mini pricing (2026-03-27) | Mini per-image list prices | SECONDARY |
| 15 | holori calculator (Azure `gpt-image-1-mini`, 2026-10-09) | Azure deprecation 2027-04-07 | SECONDARY |
| 16 | azure.microsoft.com/pricing/details/ai-foundry-models/black-forest-labs (search excerpt); innfactory.ai FLUX page (2026-11-30) | FLUX.2 pro price; Foundry regions; licence notes | VERIFIED (excerpt) and SECONDARY |
| 17 | lawnut.com and ceicdata.com USD/INR pages (2026-12-09 and 2026-12-02) | FBIL reference 92.4109; 92.932 | SECONDARY |
| 18 | kie.ai and VentureBeat Nano Banana 2 Lite articles | Launch and price cross-check ($0.034); launch dated 2026-06-30 there versus 2026-06-23 on Google's table | SECONDARY |
| 19 | Repository: pack E, `go-no-go.html` rows MD1 to MD7, `cost-model.js`, `thread-catalog.md`, ADR-010, ADR-042, WC-198 | Assumptions, `u_i`, FX baseline 87.00, no `media.image` entry, registry shape | Read in repo |

Execution note: no code was run for this record; the cost figures are hand arithmetic from the stated rate and counts. Cross-check them in the Founder's Docker cost-model run before use.
