# AI-Native Trial Build Pack 2: Workspace Shell And Declarative Output Renderer

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval and current-session authorization |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Stories served | 0B (vocabulary linter, R014), 2 (shell and renderer) |

## 2. Purpose

Specify the **two-window workspace** (a conversation window and an output window), the **declarative output renderer** with its
closed **catalogue of 13 output components**, the **single channel of intent**, and the **vocabulary linter**. The shared platform
stays generic (ROADMAP section 10, R047): every name an owner sees, every component an agent uses, the track names and the domain
look arrive as **data from the agent's manifest** and are drawn by shared code. A model never writes code or layout; it fills a
closed, validated declaration, and anything outside the catalogue becomes a plain fallback card.

**The finding that shapes this pack.** The platform already has this mechanism, built for the workbench: a closed set of
"experience blocks" with versions and fallbacks (`architecture/reference/api-specs/schemas/experience-blocks.v2.schema.json`),
capability negotiation (`X-Experience-Capabilities` in `architecture/reference/api-specs/agent-experience-workbench.openapi.yaml`),
the web renderer `web/components/workbench/BlockRenderer.tsx` and `DeclaredSurface.tsx` (whose own comment says it "contains no
agent-specific branch"), and an agent `experience` section in the employment interface manifest with `domainBlocks`, `modes` and
`views`. **The output renderer extends this; it does not replace it.** A second agent already exists as a declaration-only
fixture (`src/agent-adapters/fixture_orchard`, agent type `FIXTURE_ORCHARD_ADVISOR`), which is the proof target for R047.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R010 (card transforms into the workspace) | section 6.1 |
| WC220-R012 (vetted catalogue, no model code, fallback) | sections 6.2 to 6.5 |
| WC220-R013 (single channel of intent, no action buttons) | section 6.6 |
| WC220-R014 (vocabulary linter) | section 6.7 |
| WC220-R047 (generic platform, fixture agent) | section 6.8 |
| WC220-R006 (look, accessibility, languages for the workspace) | sections 6.1 and 10 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Reuse |
|---|---|---|
| Closed block set, versions, fallback, `DOMAIN` block | `architecture/reference/api-specs/schemas/experience-blocks.v2.schema.json` (types `TEXT, CHOICES, LIST, LINK, STATUS, METRIC, PLAN, DECISION, FORM, EVIDENCE, DOMAIN`; "the server sends content, never layout"; no block carries authority) | The envelope, the fallback rule and the no-authority rule |
| Capability negotiation | `X-Experience-Capabilities` parameter pattern in `agent-experience-workbench.openapi.yaml`; web `web/lib/api/workbench-capabilities.ts` | Extended with an `outputs=` key |
| Block renderer | `web/components/workbench/BlockRenderer.tsx` (renders every v1 kernel type; `DOMAIN` arrives as fallback) | Pattern: a type set, `supportedVersion`, only `workbench:<uuid>` destinations |
| Declared surface | `web/components/workbench/DeclaredSurface.tsx`, `web/lib/navigation-model.ts` | Pattern: agent names what to open, never markup |
| Agent experience section | `src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json` `experience` (`domainBlocks`, `components`, `modes`, `views`, `channelSupport`); counted units in `src/digital-marketing-agent/contracts/experience-components.v1.json` | Where the output catalogue and the workspace look are declared |
| Workspace and views | `web/components/operation/OperationWorkspace.tsx`, `ModeRail.tsx`, `InductViews.tsx`, `GoalsView.tsx`, `CalendarBlock.tsx`, `PlanTreeBlock.tsx`, `ItemCard.tsx`, `OperationsViews.tsx`; state types in `web/lib/agent-operation.ts` | Presentational parts reused by the output components |
| Conversation window | `web/components/operation/ConversationDock.tsx` (a next-step guide with buttons and a counted chat allowance); the real conversation is in the shell (`web/components/conversation/`) | The conversation window is the shell conversation; the dock's counted allowance is lifted for DMA-started turns (pack 3) |
| Skins | `web/app/skins.css`, `web/lib/skin.ts` (`data-skin` of `classic`, `pulse`, `sunrise`; light and dark) | The domain look selects a skin and a motif; no new colours |
| Voice linter | `src/professional-runtime/conversation_layer/voice_conduct.py` `VoiceConductLinter` (reply caps, one question, no rupee amount in a reply); `composer.py`, `language.py` (`en-IN`, `hi-IN`, `mr-IN`) | The new vocabulary linter is a sibling that shares its result type |
| Domain vocabulary | `src/digital-marketing-agent/contracts/domain-vocabulary.v1.json` (13 domains plus `default`) and `src/professional-runtime/domain_vocabulary.py` | The "owner's trade words" source |
| Boundary test precedent | `tests/contract/test_wc174_modes_and_boundaries.py` (platform code must not name an agent) | Extended by the generic-platform boundary test (R047) |
| Public UX standard | `architecture/reference/ux/public-home-theme-amendment.md` (WCAG 2.1 AA, 44 px targets, reduced motion, no layout shift above 0.10, locale catalogue text, 360 px) | The accessibility baseline for the card and workspace |

## 5. What Is New

| # | Item | Owner service | Why nothing delivered fits |
|---|---|---|---|
| N1 | `experience-output.v1` schema: the 13 generic **output component kinds** and their closed data shapes | Specification, then `architecture/reference/api-specs/schemas/` | The v2 blocks are chat-sized (at most 6 blocks, short fields); the output window needs richer closed shapes |
| N2 | `outputs=` capability token and the `OutputRenderer` (web) | Web | `BlockRenderer` renders v1 kernel blocks only |
| N3 | Agent manifest `experience.outputCatalogue` and `experience.workspace` (data) | Agent files (DMA: `src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json`, minor version) | The manifest has `components` (counted units) but no declaration of what the output window draws |
| N4 | Pointing and direct-move events as conversation turns | Web, Business Platform conversation | No attach-to-turn concept exists |
| N5 | `VocabularyLinter` (generic engine, agent data) | Professional Runtime and a web build check | `VoiceConductLinter` checks length and shape, not words |

## 6. Component And Interface Contract

### 6.1 The workspace shell: the card unfolds (R010, R006)

The shell is one generic layout. Its data comes from `experience.workspace` in the agent manifest and the trial relationship:

```json
{
  "experience": {
    "workspace": {
      "contractVersion": "1.0.0",
      "orb": { "label": "BUSINESS_NAME", "emblem": "BUSINESS_EMBLEM_IF_ANY" },
      "stages": [
        { "stageId": "FOUND", "labelKey": "stage.found", "label": "Getting Us Found", "trackRef": "TRACK_FOUND" },
        { "stageId": "TRUST", "labelKey": "stage.trust", "label": "Building Our Trust", "trackRef": "TRACK_TRUST" },
        { "stageId": "CALLS", "labelKey": "stage.calls", "label": "Bringing Us Calls", "trackRef": "TRACK_CALLS" },
        { "stageId": "BUSINESS", "labelKey": "stage.business", "label": "Winning Us Business", "trackRef": "TRACK_BUSINESS" }
      ],
      "look": { "source": "DOMAIN_PACK", "fallback": { "skin": "pulse", "motif": "GENERAL" } },
      "windows": { "conversation": "SHELL_CONVERSATION", "output": "OUTPUT_RENDERER" }
    }
  }
}
```

- **Transformation.** Starting the trial (pack 1) navigates to the same card route. The shell draws the card's orb and stage tiles
  in place (no route change, no layout shift above 0.10) and swaps the promise copy for the owner's business name. The stage
  names, tile words and look come from the manifest and the domain pack (pack 7). When the domain is unknown the **general look**
  (`skin: pulse`, motif `GENERAL`) is used and the workspace says so in one plain line (R010).
- **Look is data, not CSS.** A pack's `look` names a delivered skin and a motif token (`HEARTS`, `FLOWERS`, `STEAM`, `GENERAL`);
  the linter of 6.7 and the contrast tests of section 10 apply to every combination, so a pack cannot choose a low-contrast look.
- **Two windows.** Wide screens show them side by side; a phone stacks them (output above, conversation below) with one control to
  switch focus; keyboard order is conversation first; each window is a labelled landmark.
- **Live strip.** One line under the orb shows what DMA is doing (`looking`, `asking`, `waiting`, `preparing`), fed by the planner's
  current turn action (pack 3), never by free text.

### 6.2 The output declaration (R012)

The planner never emits layout. It emits one **OutputDeclaration** per output, validated by deterministic code against
`experience-output.v1.schema.json` before anything is stored or sent. The server sends it inside the existing projection, and a
client that did not negotiate `outputs=` receives the `fallback` blocks instead.

```json
{
  "schemaVersion": "1.0",
  "outputId": "out_01J8Z3K9",
  "componentId": "OUR_BUSINESS_AT_A_GLANCE",
  "componentKind": "PICTURE",
  "kindVersion": 1,
  "state": "DRAFT",
  "title": { "key": "output.picture.title", "text": "Our business at a glance" },
  "data": {
    "knowing": { "meter": "SOME", "wordKey": "meter.knowing.some" },
    "philosophyLine": { "text": "Painless, honest dentistry.", "status": "PROVISIONAL" },
    "groups": [
      { "groupId": "WORKING", "labelKey": "picture.working", "items": [
        { "itemId": "i1", "text": "62 patients have reviewed you and many say 'painless'.", "evidenceRef": "obs_g1" } ] },
      { "groupId": "HOLDING_BACK", "labelKey": "picture.holding_back", "items": [] },
      { "groupId": "CAN_GRAB", "labelKey": "picture.can_grab", "items": [] },
      { "groupId": "WATCH", "labelKey": "picture.watch", "items": [] }
    ]
  },
  "sources": [ { "label": "Google reviews", "asOf": "2026-12-17", "evidenceRef": "obs_g1" } ],
  "whyFits": { "text": "It uses the word your patients use.", "fit": "FITS" },
  "pointTargets": [ { "targetId": "i1", "label": "the review count" } ],
  "fallback": [ { "type": "TEXT", "data": { "text": "I found 62 reviews; many say 'painless'. Ask me what else I see." } } ]
}
```

Rules enforced by the validator (each has a failing fixture, section 7):

1. `componentId` must be listed in the agent's `experience.outputCatalogue` **and** its `componentKind` must be one of the 13 kinds;
   otherwise the output is refused and the **fallback card** is drawn.
2. `additionalProperties: false` at every level; every string is a bounded plain-text value (no markup, no HTML, no Markdown
   links, no URL); `maxLength` per field; arrays bounded.
3. Every output has `sources` with a label and an `asOf` date, and a `whyFits.text`; a missing source on a claim item refuses the
   output (Evidence First). An `evidenceRef` must resolve to a stored observation or owner fact.
4. `state` is one of `PREVIEW`, `DRAFT`, `WAITING_ON_YOU`, `APPROVED`, `LIVE`, `MEASURED` (effort is never shown as outcome). In
   trial only `PREVIEW`, `DRAFT` and `WAITING_ON_YOU` exist.
5. Images are references to platform assets (`asset:<uuid>`), never arbitrary URLs. Destinations are only `workbench:<uuid>`
   references, as in `BlockRenderer.tsx`.
6. **No model-written code, markup, style or script is ever rendered.** The model's text is a *value* inside a schema field; the
   renderer displays it as escaped text. A test feeds `<script>`, `javascript:`, event-handler attributes, Markdown links and
   CSS in every string field and asserts it is shown as inert text or refused.
7. An output the catalogue cannot draw, an unknown `kindVersion`, or an invalid declaration is replaced by the **fallback card**:
   a `TEXT` or `LIST` block (v1 kernel types) giving the same facts in plain words, labelled "I could not draw this one, here it is
   in words". The planner is told (a turn record `outputFallback: true`) and may retry once.

### 6.3 The catalogue of 13 output component kinds (R012)

The kinds are **neutral**. The owner-facing names below are DMA's labels, declared in its manifest as data (`label`, `labelKey`);
a second agent declares its own labels over the same kinds or declares a `DOMAIN` block with a v1 fallback.

| # | Kind (shared code) | Owner-facing name (DMA manifest data) | Closed `data` fields (summary) | Reuse today |
|---|---|---|---|---|
| 1 | `PICTURE` | Our business at a glance | `knowing{meter,wordKey}`, `philosophyLine{text,status}`, `groups[4]{items[]{text,evidenceRef}}` | `web/components/operation/InductViews.tsx` |
| 2 | `COMPARISON` | Us and the ones nearby | `subjects[]{name,confirmedByOwner}`, `rows[]{labelKey,values[]{subjectIndex,text,evidenceRef}}` | new (uses `ItemCard` styling) |
| 3 | `PLAN_WITH_RANGE` | Our 90 days | `goalLine`, `rangeWords`, `basis`, `horizon`, `tracks[]{trackRef,level}`, `curve[]{month,seasonFactorRef}`, `needsFromYou[]`, `levers[]` | `web/components/operation/GoalsView.tsx`, `InductGoalsPlan.test.tsx` |
| 4 | `SCHEDULE` | Our weeks | `entries[]{date,labelKey,itemRef,state}`, `occasions[]{date,name,sourceRef}` | `CalendarBlock.tsx`, `PlanTreeBlock.tsx` |
| 5 | `ITEM_PREVIEW` | Here is the post | `channelKey`, `captionText`, `assetRef`, `timing`, `checks{claims,fit}` (read-only) | `ItemCard.tsx` (read-only variant) |
| 6 | `BEFORE_AFTER` | How we look on Google and the web | `surfaceKey`, `before[]`, `after[]`, `gaps[]` | `PlatformsView` in `OperationsViews.tsx` |
| 7 | `REPLY_QUEUE` | Replies waiting | `items[]{from,excerpt,suggestedReply}` (no contact detail) | `ItemCard.tsx` |
| 8 | `PROPOSAL` | Our boost | `what`, `where`, `duration`, `capWords`, `expectedWords`, `safetyStopWords` | new (post-trial; empty in trial) |
| 9 | `PIPELINE` | Who asked | `rows[]{ref,stateKey,sinceDate}` | new (post-trial) |
| 10 | `STORY` | What happened | `lines[]{text,evidenceRef}`, `picture{kind,series[]}` | `OperationsViews.tsx` |
| 11 | `OFFER` | Our offer | `offerText`, `forWhom`, `variants[]` | new |
| 12 | `TODO` | What is left to do | `steps[]{labelKey,ownerOnly,reasonKey}` | quest map in `InductViews.tsx` |
| 13 | `LEARNED` | What I learned | `lessons[]{text,evidenceRef,from}` | new (reads the improvement ledger, R049) |

Kinds 8 and 9 are declared but have no trial content (no spend, no publishing); in trial they render only as the
"in your plan from the first month" explanation, never with a figure the owner could take as a promise. A **moment layer**
(celebration or noticing, R025) is an optional overlay (`moment{kind,evidenceRefs}`) that any component can carry; the renderer
draws it only when `evidenceRefs` resolve.

### 6.4 Capability negotiation

`X-Experience-Capabilities` gains an optional key: `outputs=PICTURE:1,PLAN_WITH_RANGE:1,...`. The pattern in
`agent-experience-workbench.openapi.yaml` (`^channel=...(;blocks=...)?$`) is extended additively with `(;outputs=[A-Z_]+:[0-9]+(,[A-Z_]+:[0-9]+)*)?`.
A client that omits it (WhatsApp, an older web build) receives each output's `fallback` blocks. Blocks above the stated version
fall back exactly as in the delivered v2 rule.

### 6.5 The fallback card and the unknown-agent rule

The fallback card is a v1 `TEXT` block (and optional `LIST`) built **by the planner's deterministic fallback builder** from the
facts of the failed declaration, so a hostile or malformed model output can never leave the window empty or unsafe. It passes the
vocabulary linter like any owner-facing text.

### 6.6 The single channel of intent (R013)

All owner intent is a **turn** in the conversation. The output window shows, highlights and accepts pointing.

| Owner action | Mechanism | Recorded as |
|---|---|---|
| Touch or select an output or part of it | `point` event attaches `{outputId, targetId}` to the next turn ("this post", "the review count") | turn attachment |
| Ask "why" on an output | the same attach plus the turn text (the `why` affordance is a pointing target, not a command) | turn |
| Slider or calendar drag | **direct move**: the client sends `{kind:"DIRECT_MOVE", outputId, targetId, from, to}`; the server turns it into a turn with a fixed sentence ("I moved the target to 30") and runs it through the planner like typed text | turn with `kind: DIRECT_MOVE` |
| Quick answer | **chips** offered in the conversation by the planner (`Approve this`, `Warmer`, `Why?`, `Approve all 8`) | turn; batch chips cover repeated approvals |
| Publish, boost, send (not in trial) | an explicit confirmation turn that names the exact item, highlighted in the output; a casual "ok" never suffices | turn with `confirmationFor{outputId, itemId, digest}` |

Allowed interactive elements in an output component: only a **pointing target** (`data-point-target`, keyboard focusable, labelled
for screen readers, 44 px) and, for kinds 3 and 4, a **direct-move control** (slider or drag handle with a keyboard equivalent).
Forbidden in an output component: any command button (approve, edit, send, publish, buy), any form, any link except a
`workbench:` reference, and any handler other than point and direct-move. A static scan and a render test enforce this (T2-06).
Voice follows the same rule: point, then speak.

### 6.7 The vocabulary linter (R014)

A deterministic `VocabularyLinter` runs in two places: **(a)** at build time over every owner-facing string catalogue and
agent-declared copy file (web locale catalogues, the agent's copy files, fixtures); **(b)** at run time on every DMA turn and every
`OutputDeclaration` string before it is stored or sent. A failure at run time asks the composer to rewrite once, then falls back to
a neutral phrase; it never sends the banned text.

Rules are **data** in the agent's contracts (`vocabulary-rules.v1.json`, digest-bound by the manifest), with a small generic
base list in shared code:

```json
{
  "schemaVersion": "1.0",
  "rulesVersion": "1.0.0",
  "banned": [
    { "term": "SWOT", "match": "WORD", "hintKey": "vocab.hint.what_is_working_for_us" },
    { "term": "CTR", "match": "WORD", "hintKey": "vocab.hint.how_many_tapped" },
    { "term": "CPV", "match": "WORD" },
    { "term": "ROAS", "match": "WORD" },
    { "term": "impressions", "match": "WORD" },
    { "term": "regression", "match": "WORD" },
    { "term": "negative keywords", "match": "PHRASE" },
    { "term": "OAuth", "match": "WORD" },
    { "term": "scope", "match": "WORD", "exceptWhen": ["OWNER_USED_TERM"] }
  ],
  "likelihoodNumbers": { "match": "NUMBER_WITH_LIKELIHOOD_WORD", "applies": "ALL_OWNER_TEXT" },
  "ownerUsedTermRule": "A term the owner has used themselves in their own words may be echoed back",
  "languages": ["en-IN", "hi-IN", "mr-IN"]
}
```

- Matching is case-insensitive, whole-word or whole-phrase, so "scope" inside another word and the ordinary word in an owner
  quote are handled by `exceptWhen`. A banned term inside a quoted **owner** sentence is allowed (rule 4: the owner's own
  language); inside DMA's own words it is not.
- **Likelihood numbers.** A number with a likelihood word (percent, chance, probability, likely, sure) in owner text fails; the
  likelihood field of `PLAN_WITH_RANGE` is a closed word enum (`NOT_SURE_YET`, `POSSIBLE`, `FAIRLY_SURE`, `VERY_SURE`) and the
  number is never serialised to the client (R024).
- **Adapting to domain and language.** The `domain-vocabulary.v1.json` token for the domain (for example `CUSTOMER_PLURAL` is
  "patients" for a dental clinic) is substituted by the composer, and the linter rejects the neutral generic word when a domain
  word exists. Hindi and Marathi jargon lists are unknown until native review (OI-2.2); until then the linter applies the English
  rules to transliterated and Latin-script terms inside Indic text and marks the Indic list "not reviewed".
- The linter returns `LintResult{ok, violations[{ruleId, term, span}]}`, sharing the result shape of `VoiceConductLinter`.

### 6.8 The generic platform and the declaration-only fixture agent (R047)

Shared code (Web, Business Platform, Professional Runtime, `runtime_contract`) names no agent, adds no agent-only endpoint, table
or screen. Everything agent-specific is a declared file: `experience.workspace`, `experience.outputCatalogue`, `vocabulary-rules`,
the planner declaration (pack 3), the goal ladder (pack 5), the domain pack (pack 7) and the trial tools (pack 4).

**Fixture agent proof.** `src/agent-adapters/fixture_orchard` already supplies a manifest and requirement set with no code of its
own beyond the declarative semantics (`src/agent-adapters/runtime_contract/declarative.py`). R047 is proved by adding to that
fixture only data files: a minimal `experience.workspace`, a two-entry `outputCatalogue` (`PICTURE`, `TODO`) and its
`vocabulary-rules.v1.json`, and showing in a web test that the same two-window workspace renders with **no change to shared
code** (T2-09). A boundary test, an extension of `tests/contract/test_wc174_modes_and_boundaries.py`, scans shared roots for agent
names and DMA-only routes, tables and screens (T2-10).

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T2-01 undeclared `componentId` refused, fallback card drawn | R012 | web renderer test beside `web/components/workbench/BlockRenderer.test.tsx` | `output-undeclared-component` |
| T2-02 every one of the 13 kinds validates with a good fixture and fails with one bad fixture each (extra field, over-length, missing source, missing `whyFits`) | R012 | schema test, Python validator in `tests/professional-runtime` and web | `output-<kind>-good`, `output-<kind>-bad-*` |
| T2-03 `<script>`, `javascript:`, event attributes, Markdown links, CSS in every string field are inert or refused | R012, no model code | web test | `output-hostile-strings` |
| T2-04 no `asset:` or `workbench:` escape: arbitrary URL refused | R012 | validator test | `output-url-refused` |
| T2-05 each output shows source, date and why-fits and exposes a pointing target for "why" | R012 | web test | `output-picture-good` |
| T2-06 no command button, form, link or handler other than point and direct-move in any output component | R013 | static scan plus render test | `output-all-kinds-render` |
| T2-07 a slider move and a calendar drag become turns with the fixed echo sentence; a point attaches to the next turn | R013 | web and BP conversation tests | `direct-move-slider`, `point-attach` |
| T2-08 a client without `outputs=` receives only fallback blocks | R012 | BP projection test | `capabilities-v2-only` |
| T2-09 the fixture agent renders the same workspace with data files only | R047 | web test, fixture agent manifest | `fixture-orchard-workspace` |
| T2-10 boundary scan finds no agent name or agent-only route, table or screen in shared roots | R047 | contract test | existing scan extended |
| T2-11 each banned term has a failing fixture; owner-quoted use passes; likelihood numbers fail; domain word substituted | R014 | linter unit tests (Python) and a web catalogue scan | `vocab-ban-swot` ... `vocab-ban-scope`, `vocab-owner-quote`, `vocab-likelihood-number` |
| T2-12 the card unfolds into the workspace with no layout shift above 0.10, in the general look for an unknown domain and says so | R010 | web test | `workspace-unknown-domain` |
| T2-13 reduced motion, keyboard order, landmarks, contrast of every skin-and-motif combination, 360 px | R006 | web accessibility tests | `workspace-a11y` |

Fixture names are test file stems. Declaration fixtures for the fixture agent live beside `src/agent-adapters/fixture_orchard/contracts/`.

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Script, markup or unknown component sent by the model | Refused by the validator; fallback card; turn record `outputFallback`; counted in observability |
| Invalid agent manifest (`workspace` or `outputCatalogue` missing or malformed) | The agent is not admitted for the trial experience (`ExperienceNotDeclared` already refuses at acquisition); an in-flight session uses the general look and v1 blocks |
| Capability mismatch (older client) | `fallback` blocks, so the owner still sees the facts in words |
| Domain pack missing or look invalid | General look, said once |
| Linter rejects a model turn twice | A neutral deterministic phrase is sent; the turn record notes `linterFallback` |
| Output references evidence that no longer resolves | The component is withdrawn with "I am checking this again" and a re-observe turn is queued |
| Slow or offline client | The fallback text is cached; outputs are static data, so a reconnect redraws; no output depends on a live script |

## 9. Observability

Counters: `output.drawn{kind}`, `output.refused{reason}`, `output.fallback{kind}`, `vocab.violation{ruleId,stage}`,
`point.attached{kind}`, `direct_move{kind}`. Each refusal carries the declaration digest, never the text. The scorecard (pack 8)
reads `output.refused` and `vocab.violation` as quality signals.

## 10. Security And Privacy

Closed schemas, escaped text, no model-written code (OWASP agentic: no code execution from model output), no authority field in
any output (authority is decided at command time, as in the delivered blocks), evidence references only to the owner's own
relationship, no contact detail or customer message text in `REPLY_QUEUE` beyond a short excerpt the owner can already see, no
pooled data. Accessibility: WCAG 2.1 AA contrast and focus, 44 px targets, reduced motion, status never by colour alone, locale
catalogue text (no business copy in components), per `architecture/reference/ux/public-home-theme-amendment.md`. Languages: component
labels and fixed words in English, Hindi and Marathi (FR-11); an unreviewed language falls back to English and says so.

## 11. Build Order Inside The Stories

Story 0B: the vocabulary linter engine and rules file (6.7) with the web catalogue scan, because the ratchet (R042) needs it.
Story 2: (1) `experience-output.v1` schema and validator; (2) manifest declarations and the fixture agent data; (3) `OutputRenderer`
for kinds 1, 3, 4, 5, 10, 12, 13 first (the kinds trial uses), then 2, 6, 7, 11, and the declared-but-empty 8, 9; (4) capability
token and fallback; (5) pointing, direct moves and chips in the conversation turn contract; (6) the shell transformation (6.1);
(7) the boundary and fixture-agent tests.

## 12. Gates

Leave story 2 when T2-01 to T2-13 pass in Docker at the recorded head, the delivered workbench renderer tests are unchanged, the
fixture-agent render passes with no shared-code edit, and the ratchet passes. Flag: the shell transformation and the output
renderer sit behind `trial_ai_native_enabled` (pack 1 section 12).

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-2.1 | Whether the `outputs=` key bumps the experience-block schema to v3 or ships as a sibling schema | Enterprise Architect (listed request ER-4) | Sibling schema `experience-output.v1`, so v2 clients are untouched (the delivered test `test_the_experience_block_gains_only_the_five_additive_optional_fields` in `tests/contract/test_wc174_modes_and_boundaries.py` locks the experience block) |
| OI-2.2 | Native review of Hindi and Marathi jargon and copy | Founder (FR-11) | Native reviewers before launch; English rules apply meanwhile |
| OI-2.3 | The 13 owner-facing names and stage names as final copy | Founder | Keep the contract's wording; the linter passes them |
| OI-2.4 | Whether a `moment` overlay may use motion beyond a still glow when reduced motion is off | Founder | Still glow by default, motion only on larger wins |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against rules 4 and 8 and R047. Choices recorded: the output window **extends**
the delivered closed block mechanism through a sibling schema (a delivered test locks the experience block); component kinds are neutral and
the owner-facing names are manifest data; the model fills a validated declaration and never writes layout or code; the fixture agent
`fixture_orchard` is the R047 proof. Verified in code: block types, fallback and no-authority rule, `DeclaredSurface` comment, skins,
`VoiceConductLinter` (it rejects rupee amounts and markup in replies, which supports FR-14). Residual: Hindi and Marathi jargon lists are
unknown; the `outputs=` header extension must keep the delivered header tests passing; the 13 owner-facing names are the Founder's copy.
No PASS is claimed.
