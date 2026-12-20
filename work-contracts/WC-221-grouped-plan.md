# WC-221 Grouped Plan: Recovery Of The AI-Native Trial

Companion to `WC-221-ai-native-trial-recovery.md` (the register of 86 rows). Authored by the Platform IT Expert on 2026-12-20. Founder authorization to implement: "You are authorized to make changes" (2026-12-20).

## Principle

Rows are grouped by the files they change, so each file is edited once, each test file is written once, each image is built once, and one Docker pass, one deployment and one synthetic run prove everything. Customer-blocking (S1) rows go first inside every group.

## Streams (each owns its files; no two streams edit the same file)

| Stream | Rows | Files owned | Stack |
|---|---|---|---|
| **A. Send path and platform** | C-01, C-02, C-03, C-04, C-05 (server side), R-01, R-02, P-07 (catalogue), A-10 (server 404 where it lives in the platform), G-20 and G-21 (platform wording) | `src/business-platform/Services/OperationalMandateResolver.cs`, `ConversationService.cs`, `ConversationRuntimeEventWorker.cs`, the Business Platform error mapping, `Catalog/Visitor/waooaw-demo.v1.json`, `src/professional-runtime/main.py` and `runtime_switches.py` (logging only); their tests, plus a new cross-language digest contract test | .NET, Python |
| **B. Agent reading and confirming** | G-02, G-25, G-05, G-18, W-02 (opening turn), the server side of J-06 | `src/digital-marketing-agent/**`, `src/professional-runtime/trial_induction.py` and the induction part of `routers/conversation_execution.py`; their tests | Python |
| **C. Shell, header and Founder pages** | S-01, S-03, S-04, S-05, S-07, F-01 to F-12, A-01, A-02, A-04 (shared select and disabled styles) | `web/lib/navigation-model.ts`, `web/components/shell/**`, a new page registry `web/lib/page-registry.ts`, `web/app/globals.css` (shell and token section only), `web/app/(application)/founder/**`, `web/app/(application)/admin/**`, `web/app/(application)/alerts/**`, `web/app/(application)/settings/**` (navigation only); their tests | Web |
| **D. Docking, composer, Guide, phone** | S-02, S-06, S-08, K-01, G-06, G-13, G-14, G-15, G-16, G-17, J-04, G-12 and C-06, A-08, C-05 (client side), C-03 (client wording) | `web/components/conversation/**` (the composer, dock and message list), the Guide components, `web/app/(application)/conversation-dock.css` (new) | Web |
| **E. Jigsaw, cards, stopped state, language** | J-01, J-02, J-03, J-06, J-07, J-08, G-03, G-04, G-07 to G-10, G-19, G-22, G-23, G-24, E-01, A-05, A-07, L-01, W-01 (card side) | `web/components/native-conversation/**`, `web/app/(application)/native-conversation.css`, `native-card.css`, `web/app/(application)/professionals/**`, `web/app/(application)/marketplace/**`, `web/app/(application)/relationships/**`, `web/lib/native-conversation/**` (including `copy.ts`) | Web |
| **F. Registration and public pages** | G-01, A-09, A-03, A-06, P-07 (web), A-10 (web), F-12 | `web/app/(public)/**`, `web/components/registration/**`, `web/components/public/**`, `web/config/site.ts`, `web/app/not-found*` | Web |
| **G. Synthetic pack** | H-01 to H-05 and one step for each fixed row | `tests/journey-acceptance/**`, `validation/acceptance/**` | TypeScript |

Streams A, B and G touch no web files except G's tests; C to F touch disjoint web folders. Where two streams need the same shared file (`copy.ts`, `globals.css`), E owns `copy.ts` and C owns the shell part of `globals.css`; others add their own new CSS file instead.

## Order and parallelism

1. **Wave 1 (parallel, all streams A to F start together).** Each stream builds its S1 rows first, then its S2 rows, then S3 and S4 rows as time allows. Streams do not run tests suites; they use the render harness only for pictures.
2. **Wave 2 (after wave 1).** Stream G writes the pack steps against the finished selectors and the described behaviour, then everything is merged on the branch.
3. **One integration pass (no per-row Docker runs).** One Docker run of: web (`tsc`, lint, biome, jest), Python trees (separately), .NET filtered tests plus the new digest test, the pipeline guards, and `scripts/preflight_changed.sh`. Fix what breaks, regenerate the engineering map.
4. **One forward-fix deployment** to Demo (web, business platform, professional runtime, adapter), deactivating old revisions.
5. **One extensive synthetic run** (customers and the synthetic Founder, desktop and phone, dark and light, English and Marathi) with log checks, then one retrospective pull request.

## Deferred, with reasons

| Row | Reason |
|---|---|
| W-03 model pass in Demo | Needs a spend decision by the Founder (WC-220 FR-14). |
| W-04 other runtime clients from the holder | Changes live Demo behaviour and spend; separate contract. |
| W-05 auth preview script | Local tooling only; no customer effect. |
| E-02 stale blocked messages | The Founder's operational action, not code. |
| F-04 "view as customer" | Needs a design decision on impersonation; recorded for the next contract. |
| Hindi copy for Founder-facing words | Founder pages stay English; only customer text is translated. |

## Risks and controls

| Risk | Control |
|---|---|
| The digest fix changes a signed contract between two services | Both sides change in one release; the new contract test computes the digest in .NET and Python on shared vectors and fails on any difference; the mandate stays valid for replays because the purpose becomes a fixed label. |
| Parallel streams collide on a file | The ownership table above; a stream that needs another's file asks the integrator instead of editing it. |
| A big web change breaks a delivered page | The single Docker pass runs the whole web test tree; the synthetic pack checks every customer and Founder page after deployment. |
| The synthetic Founder setting stays on Demo | It is in the ledger; removed at the end with the synthetic users. |

## Cost and time shape

One build, one test pass, one deployment, one synthetic run, one pull request, instead of one cycle per defect. The serial path (about 86 rows, each with its own test run and deployment) is replaced by six parallel build streams plus one integration pass.
