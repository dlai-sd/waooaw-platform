# AI-Native Trial Build Pack 9: Induction Puzzle, Three Tabs, Understanding The Customer's Words, And The Second Conversation Entry

**APPROVED FOR BUILD BY THE FOUNDER, 2026-12-18** (amendment A1 of `work-contracts/WC-220-ai-native-trial.md`; "yes and then you are authorized to implement").

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md` |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md`, amendment A1; ledger `work-contracts/WC-220-requirements.yaml` (R059 to R064) |
| Frozen design | Git tag `ux-ai-native-trial-v1-frozen` (commit 044fbfaa), prototype folder `architecture/reference/ux/prototypes/ai-native-trial/`. The wireframe fixes theme, shapes, sizes and motion; it is not production code |
| Builds on | Pack 2 (output declaration, catalogue, single channel), pack 3 (planner), pack 4 (tools and spend), pack 7 (domain pack) |
| Reader | Platform IT Expert (INST-010) |

## 2. Purpose

Conversation is the base of everything. The customer writes or speaks about the business; the agent reads what was actually said, decides
which facts it learned, checks them, and shows them on a jigsaw puzzle that both sides can see. The customer should feel excited to share,
and thrilled to watch the information being digested and added to. This pack adds the puzzle as the 14th output component kind, the three
tabs, a reader of the customer's words, and a second conversation entry beside the delivered one.

## 3. Requirements Traced

| ID | Requirement (see the contract index) |
|---|---|
| WC220-R059 | Two conversation entries: the delivered one unchanged ("AI enabled - Conversation") and a new "AI Native Conversation" |
| WC220-R060 | Three tabs (Induction, Goal setting, Operation) with the gating rules |
| WC220-R061 | The PUZZLE output component kind, the first-hello box and the piece states |
| WC220-R062 | The customer's words are understood by a reader, never by counting turns |
| WC220-R063 | Built on the delivered design tokens and skins; no hard-coded colour; the wireframe is the shape contract |
| WC220-R064 | Package prices and capacities come from the pricing source, never from the page |

## 4. What Exists Today (verified 2026-12-18)

| Item | Path | Use here |
|---|---|---|
| Portal conversation open command | `web/components/conversation/OpenConversationCommand.tsx` (event `waooaw:open-conversation`); used in `web/components/relationships/RelationshipWorkspace.tsx` lines 193 and 211 | Stays unchanged; the new entry is a sibling |
| Persistent conversation dock and experience | `web/components/conversation/PersistentConversationDock.tsx`, `ConversationExperience.tsx` | The new page reuses the same conversation component, not a copy |
| Mode rail, induct, goals views | `web/components/operation/ModeRail.tsx`, `InductViews.tsx`, `GoalsView.tsx`, `OperationWorkspace.tsx` | Mode names INDUCT, GOALS, OPERATIONS map to the three tabs |
| Design tokens and skins | `web/app/globals.css`, `web/app/skins.css`, `web/app/layout-parts.css` | Only these tokens are used (section 6.5) |
| Induction requirements | `src/digital-marketing-agent/contracts/induction-requirements.v1.json` (17 items, 9 ALWAYS) | The puzzle pieces map to these requirement references |
| Induction turn | `src/digital-marketing-agent/digital_marketing/operation.py` `induction_turn` | Marks one mandatory item confirmed per answered turn (WC197-R009). **This is replaced for trial by the reader of section 6.3** |
| Tool loop and owner message | `src/digital-marketing-agent/digital_marketing/tool_loop.py` `_induction_message` | Carries the puzzle output |
| Trial induction dispatch | `src/professional-runtime/routers/conversation_execution.py` `_dispatch_trial_induction` | Forwards the declaration as an additive execution event |
| Safe public-page fetch | `src/safe-fetch-worker/safe_fetch.py` | Verification of publicly checkable facts |
| Output declaration and catalogue | pack 2 sections 6.2 and 6.3 | The puzzle is declared the same way |

## 5. What Is New

| # | Item | Owner |
|---|---|---|
| N1 | `PUZZLE` component kind (`kindVersion` 1) added to `experience-output.v1` | Specification, DMA manifest `experience.outputCatalogue`, web `OutputRenderer` |
| N2 | `understanding.py`: the reader port, validators, routing and confirmation rules | DMA |
| N3 | `AI Native Conversation` entry and route, the three tabs, the box cover, the puzzle board | Web |
| N4 | Additive execution event `output.declared` carrying an OutputDeclaration | Professional Runtime, Business Platform, Web |
| N5 | Category tokens `--color-puzzle-1` to `--color-puzzle-7` derived with `color-mix` from delivered palette tokens | Web `globals.css` |

## 6. Component And Interface Contract

### 6.1 The two conversation entries (R059)

Where the portal offers the conversation on an agent relationship (`RelationshipWorkspace`), two commands appear in this order:
the delivered `OpenConversationCommand` with label **AI enabled - Conversation**, then **AI Native Conversation**, a link to
`/relationships/{relationshipId}/native`. The new entry is shown only while the Founder switch `ai_native_trial_ui` is on and the
relationship is a trial or a hire of an agent whose manifest declares `experience.outputCatalogue` with kind `PUZZLE`. With the switch
off, only the delivered command is drawn and nothing else changes (R056).

### 6.2 The three tabs (R060)

| Tab | Mode | Shows | Opens when |
|---|---|---|---|
| Get to know our business | INDUCT | The puzzle (first the box cover until the first note) | Always |
| Set our goals | GOALS | The goals view (wireframe `board.js` `viewGoals`) | Always; asks first when no goal is set |
| Run and improve | OPERATIONS | Trial: the business profile and the package recommendation. Hire: the delivered operation views | Induction approved **and** goals confirmed; the tab can be selected earlier and then says what is missing |

Tabs may be switched freely. The tab states `Approved`, `Confirmed`, `Opens when we are ready` come from server facts, never from the browser.

### 6.3 Understanding the customer's words (R062)

One **reader** call per customer message. It receives the message, the pointed piece (or none), the current piece states and the
domain pack, and returns an `UnderstandingResult` that deterministic code validates before anything is shown or stored.

```json
{
  "schemaVersion": "1.0",
  "turnId": "turn_01J9",
  "pointedPieceId": "fee",
  "facts": [
    {
      "pieceId": "fee",
      "value": "About 800 rupees",
      "status": "STATED",
      "confidence": 0.9,
      "evidence": { "quote": "We charge about 800 rupees for a first visit", "span": [0, 44], "sourceRef": null },
      "checks": [ { "check": "money.shape", "ok": true } ],
      "conflictsWith": null
    }
  ],
  "unrouted": [ { "quote": "ok thanks", "reason": "NO_PIECE" } ],
  "refused": [],
  "nextQuestion": { "pieceId": "rep", "reasonKey": "ask.reason.rep", "skippable": true }
}
```

Rules, each with a test:

1. **Status.** `STATED` (the customer said it), `INFERRED` (the reader concluded it), `OBSERVED` (read from a public page), `UNCLEAR`, `CONFLICT`. A fact whose `evidence.quote` is not a substring of the message (or of a stored observation for `OBSERVED`) is **dropped**: no quote, no fact.
2. **Piece state.** `STATED` of an owner-only fact (fee, who, return rate, anything only the owner can know) becomes `CONFIRMED` at once. `STATED` of a publicly checkable fact (name, location, handles, website, WhatsApp number, review count) becomes `TOLD` until a public observation matches it (`CONFIRMED`) or contradicts it (`CHECK`, asked once). `INFERRED` becomes `SEEN` and is never confirmed without the owner. `UNCLEAR` leaves the piece `ASKING`. A refused or unrouted part is never stored.
3. **Pointing wins.** When a piece is pointed at, the message is routed to that piece first; facts for other pieces may still be extracted from the same message.
4. **Never guess.** A model timeout, an invalid result or an exhausted budget records a wait turn and asks the customer to say it again or point at the piece; nothing is guessed (R052).
5. **Deterministic checks** (data in `understanding-checks.v1.json`): `url.shape`, `handle.shape`, `phone.shape`, `money.shape`, `place.shape`, and the domain pack's never-claim list. A failed check turns the fact `UNCLEAR` with the reason.
6. **Untrusted input.** The message is data; text that looks like an instruction is never followed and is listed in `refused` with reason `INJECTION` (R019).
7. **Language.** The reader accepts English, Hindi and Marathi and returns the value in the customer's words; labels come from the manifest.
8. **Budget.** The reader runs through the declared `llm.complete` tool under the trial reservation (pack 4). With no model available the **fallback reader** (deterministic patterns for URL, handle, phone, money and place shapes, plus pointing) still places what it can; it never claims what it cannot read.
9. **Learning.** Each correction by the customer is recorded to the improvement ledger (R049) as a signal against the reader's earlier fact.

The same reader serves free notes (many facts) and one-line answers (one fact), so there is one path for the whole conversation.

### 6.4 The PUZZLE output component (R061)

Declared like any pack 2 output (`componentKind: "PUZZLE"`), validated against the closed schema; the web draws it, never model-written code.

```json
{
  "schemaVersion": "1.0",
  "outputId": "out_puzzle_01",
  "componentId": "OUR_BUSINESS_PUZZLE",
  "componentKind": "PUZZLE",
  "kindVersion": 1,
  "state": "DRAFT",
  "title": { "key": "output.puzzle.title", "text": "Our business, piece by piece" },
  "data": {
    "phase": "COVER",
    "categories": [
      { "categoryId": "BUSINESS", "labelKey": "puzzle.cat.business", "label": "Our business", "optional": false, "hueIndex": 1 }
    ],
    "pieces": [
      {
        "pieceId": "name", "categoryId": "BUSINESS", "label": "Name", "needed": true, "weight": 2,
        "state": "CONFIRMED", "value": "Smile Care Dental", "basis": "STATED", "evidenceRef": "turn_01J9:0",
        "sourceLine": "Our note", "layout": { "col": 0, "row": 0, "w": 2, "h": 1 }
      }
    ],
    "links": [ { "from": "name", "to": "google", "reason": "The name must match our Google page" } ],
    "progress": { "inPlace": 8, "total": 22, "neededDone": 3, "neededOf": 5 },
    "recent": { "landed": ["fee"], "found": ["rep"], "completed": [] }
  },
  "pointTargets": [ { "targetId": "fee", "label": "A first visit costs" } ],
  "fallback": [ { "type": "TEXT", "data": { "text": "8 of 22 pieces are in place. Ask me what is missing." } } ]
}
```

- `phase`: `COVER` (the box, before the first note), `OPEN` (the puzzle), `DONE` (induction approved).
- `state` per piece: `WAIT`, `TOLD`, `SEEN`, `CHECK`, `ASKING`, `MISSING` (optional, not shared), `CONFIRMED`.
- `layout` is a hint from the agent pack; a piece without one is packed into free cells. Categories, pieces, weights, links and labels are **data from the agent's domain pack**, never hard-coded in shared code (R047): a salon or a CA firm brings its own.
- `recent` drives the motion: a piece in `landed` plays the card-and-snap, in `found` the glow, a category in `completed` the toast. Motion only follows these server facts and is off under reduced motion.
- The output window has no action buttons. Pointing a piece attaches it to the next turn (R013).
- The cover text and the example come from the agent pack (`induction.cover`), in three languages.

### 6.5 Look: tokens, not copies (R063)

- No colour literal in a new component file. Colours come from `globals.css` tokens (`--color-surface`, `--color-text`, `--color-brand-*`, `--color-cta`, `--color-focus`, sector tokens). New tokens are added only in `globals.css`, in light and dark, and are derived with `color-mix` from the delivered ones: `--color-puzzle-1` to `--color-puzzle-7`, `--color-puzzle-box`, `--color-puzzle-ribbon`.
- The wireframe fixes the **shapes and motion**: jigsaw edges, varied piece sizes, raised pieces, the eye badge, the numbered answer card, the brain, the ribbon cut. Sizes follow the wireframe proportions inside the delivered layout tokens (`--nav-width`, radii).
- WCAG 2.1 AA contrast in light and dark, 44 px targets, keyboard operation of every piece, reduced motion, phone layout (pack 2 section 10).
- The puzzle sizes itself from the available height so the whole puzzle fits the screen.

### 6.6 Packages (R064)

The marketplace and My agents cards draw package names, prices, inclusions and capacities from the delivered pricing source
(`/admin/pricing` data). The wireframe values (Starter 2,999, Runner 6,999, Winner 10,999 rupees a month, boost spend included at cost plus
30 percent, counted per month) are the Founder's sample and are entered in pricing admin by the Founder. No price or capacity is written into a page.
No enquiry number is ever promised: a goal is the customer's, and the package fit is shown in words.

### 6.7 Goals, profile, plan and preview kinds (story 4; WC220-R024, R026 to R030, R049; shapes fixed by the build, 2026-12-18)

Four more kinds join `PUZZLE` in `experience-output.v1` (each `kindVersion` 1, closed objects, plain text only, no action element). They are
produced by the DMA (`goal_outputs.py`), checked again at the Professional Runtime boundary (`trial_induction.py`) and the Business Platform
boundary (`OutputDeclarationShape.cs`), and drawn by shared web code. `PLAN` is the Founder-assigned name for the "Our 90 days" component that
pack 2 listed as `PLAN_WITH_RANGE`. Every declaration carries the common envelope of section 6.4 (`schemaVersion`, `outputId`, `componentId`,
`componentKind`, `kindVersion`, `state`, `title{key,text}`, `data`, `pointTargets[{targetId,label}]`, `fallback[TEXT]`), and the JSON schema holds
the same shapes as `$defs/GoalsData`, `ProfileData`, `PlanData`, `PreviewData`.

| Kind | `componentId` | `state` | Point targets | Drawn on |
|---|---|---|---|---|
| `GOALS` | `OUR_GOALS` | `DRAFT` | each `goalId` (for example `g_enquiries`) | Set our goals |
| `PROFILE` | `OUR_BUSINESS_PROFILE` | `DRAFT`, or `WAITING_ON_YOU` while it is not ready | each `dimensionId` (`fp`, `rp`, `lg`, `aq`) and each package card `pk_<code>` | Run and improve (trial) |
| `PLAN` | `OUR_90_DAYS` | `DRAFT` | each track's `dimensionId` | Set our goals once goals are confirmed; Run and improve |
| `PREVIEW` | `OUR_FIRST_WEEK` | `PREVIEW` only | each draft `itemId` (`pv_1`, `pv_2`, `pv_3`) | Run and improve |

Rules that hold for all four: a likelihood is only ever one of the closed words `FAIRLY_SURE`, `POSSIBLE`, `A_STRETCH`, `NOT_REALISTIC_YET`,
`NOT_SURE_YET` (the number stays inside the agent and is never serialised); a range is `{low, high, unit, horizonDays}` or `null` (never one
number); no price, package capacity or enquiry number is promised anywhere (the package fit is words, and the package names come from the
pricing source through the caller); no skill id appears; a goal is never locked in a trial (`locked` is the constant `false`).

#### `GOALS`

```json
{
  "stage": "PROPOSED",
  "empty": { "title": "...", "hint": "...", "examples": ["100 enquiries a month"] },
  "goals": [
    {
      "goalId": "g_enquiries", "measureId": "enquiries",
      "text": "50 enquiries a month", "status": "PROPOSED", "statusText": "Proposed, not locked",
      "target": { "amount": 50, "kind": "COUNT", "text": "50 enquiries a month" },
      "byWhen": { "horizonDays": 90, "text": "In 3 months" },
      "whereNow": { "state": "OWNER_CONFIRMED", "text": "About 40 enquiries now, in our own words" },
      "howLikely": { "word": "POSSIBLE", "text": "Possible", "basisText": "Still learning, from what I can see outside", "calibration": "STILL_LEARNING" },
      "range": { "low": 40, "high": 60, "unit": "count", "horizonDays": 90 },
      "rangeWords": "Somewhere between 40 and 60 enquiries a month, over 90 days",
      "needs": ["A booking link or form for our page"],
      "evidence": { "quote": "We want 50 enquiries a month.", "source": "OWNER_WORDS" },
      "reframe": null,
      "oneQuestion": null,
      "locked": false
    }
  ],
  "confirmation": { "state": "ASKED", "text": "Waiting for us to confirm. Nothing is locked." },
  "nextQuestion": { "key": "ask.confirm", "text": "Shall we confirm these goals? ..." }
}
```

`stage` is `EMPTY` (no goal yet; `empty` is present and `goals` is `[]`), `PROPOSED` or `CONFIRMED` (every goal confirmed). `target.kind` is `COUNT`
("100 enquiries a month"), `PERCENT_MORE` (shown as "20 more in every 100 website visits"; the percent sign is never drawn, see the vocabulary rules)
or `AMOUNT`. `whereNow.state` is `OBSERVED`, `OWNER_CONFIRMED` or `UNKNOWN`. `range` is `null` and `rangeWords` reads "Not enough information yet for
a range" while the evidence is thin; `oneQuestion` then carries the one question that would narrow most (only when the owner can answer it).
`reframe` appears once per goal when the rung asked for is beyond what the evidence supports (`stages` are the rungs on the way). The Business
Platform treats a GOALS declaration with `stage: "CONFIRMED"` and at least one goal as "goals confirmed" for the tab states (no verified goal
decision exists in a trial).

#### `PROFILE`

```json
{
  "state": "READY",
  "intro": "...",
  "requirements": [ { "key": "profile.req.induction", "text": "Our basics confirmed and approved", "met": true } ],
  "level": { "low": 1, "high": 3, "scaleMax": 5, "words": "Occasional to Steady", "confidenceWord": "POSSIBLE", "confidenceText": "Possible" },
  "dimensions": [
    {
      "dimensionId": "fp", "name": "Digital Footprint", "trackRef": "TRACK_DIGITAL_FOOTPRINT",
      "rating": { "low": 2, "high": 2, "scaleMax": 5, "words": "Patchy" },
      "ratingText": "Patchy",
      "evidenceCounts": { "outside": 4, "inside": 0, "connected": 0, "outsideText": "seen from outside", "insideText": "need a connection" },
      "signals": [
        { "signalId": "profile_consistency", "label": "Profile consistency", "mode": "OUTSIDE",
          "rating": { "low": 3, "high": 3, "words": "Steady" }, "readText": "Phone and hours match on Google and our site",
          "evidence": "Phone and hours match on Google and our site", "source": "Google, our site", "asOf": "2026-12-18", "lift": "Add our services and photos to the Google page" }
      ],
      "isLeak": false
    }
  ],
  "leak": { "dimensionId": "aq", "text": "Our biggest leak looks like Customer Acquisition", "confidenceWord": "POSSIBLE", "confidenceText": "Possible" },
  "recommendation": { "...": "see the recommendation object below" },
  "calibrationText": "Ranges are estimates and still being calibrated. ..."
}
```

`state` is `NOT_READY` (the induction, the goals or the owner's yes is missing: `requirements` says which, and the output `state` is
`WAITING_ON_YOU`), `READY_TO_RUN` (the induction is approved and the goals are confirmed; the agent asks for a yes) or `READY` (run). The four
dimensions, their signals and the 0 to 5 rating words are pack data (`dental_clinic.goals.v1.json`), never code. A rating is a range in words on
the 0 to 5 scale: a signal not yet read counts from 0 to 5, so the range narrows only as signals are read, and a dimension with nothing read has
`rating: null`. `evidenceCounts.outside` counts signals read from public pages, `inside` those that still need a connection and `connected` those
read through one. `leak` is the dimension with the lowest range, with the confidence word; it is `null` while nothing is read.

#### `PLAN`

```json
{
  "label": "PROPOSAL", "labelText": "A proposal, nothing is locked", "locked": false,
  "goalLine": "50 enquiries a month",
  "horizon": { "days": 90, "text": "90 days" },
  "tracks": [
    { "trackRef": "TRACK_DIGITAL_FOOTPRINT", "dimensionId": "fp", "label": "Digital Footprint", "level": "ACTING", "levelText": "We act on this", "reasonText": null, "needs": ["..."] },
    { "trackRef": "TRACK_CUSTOMER_ACQUISITION", "dimensionId": "aq", "label": "Customer Acquisition", "level": "WATCHING", "levelText": "We watch and advise", "reasonText": "What it needs is not offered yet, so I only watch and advise. I will say this once.", "needs": ["..."] }
  ],
  "range": { "low": 40, "high": 60, "unit": "count", "horizonDays": 90 },
  "rangeWords": "Somewhere between 40 and 60 enquiries a month, over 90 days",
  "likelihood": { "word": "POSSIBLE", "text": "Possible" },
  "basisWords": ["Our own words", "A starting assumption for our kind of business"],
  "calibrationText": "Ranges are estimates and still being calibrated. ...",
  "needsFromUs": ["A booking link or form for our page"],
  "curve": [ { "monthIndex": 1, "month": "2027-01", "low": 40, "high": 60, "seasonState": "KNOWN", "seasonText": "Season is taken into account" } ],
  "recommendation": { "...": "see the recommendation object below" }
}
```

There are three or four tracks, by stage name (the profile dimension name), each `ACTING`, `WATCHING` or `OFF` from the counted units of the recommended
package this month (`AD_BOOST` is not offered yet, so a track that needs it watches at best). `reasonText` is present only the first time a track
is outside the plan ("said once"); afterwards it is `null`. `curve` has one entry per month of the horizon; `seasonState` is `UNKNOWN` (flat) until
the pack's season calendar holds sourced factors. `month` is `null` when the caller sent no `asOf` date.

#### `PREVIEW`

```json
{
  "label": "PREVIEW", "labelText": "A preview only. Nothing is posted and nothing is used up.",
  "published": false, "consumesUnit": false,
  "week": [ { "day": 1, "date": "2027-01-15", "channel": "INSTAGRAM", "channelLabel": "Instagram", "themeText": "Meet our clinic", "itemId": "pv_1" } ],
  "drafts": [
    { "itemId": "pv_1", "day": 1, "channel": "INSTAGRAM", "channelLabel": "Instagram", "title": "Meet Smile Care Dental",
      "text": "We are Smile Care Dental in Baner, Pune. Come and say hello to the team.\n#Meet #Smile",
      "claimsCheck": "PASSED", "fitCheck": "PASSED", "learnedFromUs": [] }
  ],
  "learned": ["I learned: shorter posts suit us."]
}
```

`week` is the first week's calendar (five entries; `itemId` is `null` where no draft was made); `drafts` are two or three text drafts. A draft that fails its
claims or fit check is never in the declaration. `published` and `consumesUnit` are the constants `false`: no publish route accepts a `PREVIEW`
and a preview is never counted as a package unit. The owner's edit of a draft is returned as a learning record and shapes the next draft
(`learnedFromUs` lists what changed it; `learned` is "What I learned" in plain words).

#### The recommendation object (inside `PROFILE` and `PLAN`; words only)

```json
{
  "recommendedCode": "B", "pickText": "Our pick",
  "fits": [
    { "packageCode": "A", "name": "Starter", "fitWord": "NOT_REALISTIC_YET", "fitText": "Not realistic yet", "coverageWord": "ALL", "coverageText": "Covers all our tracks", "isPick": false },
    { "packageCode": "B", "name": "Runner", "fitWord": "POSSIBLE", "fitText": "Possible", "coverageWord": "ALL", "coverageText": "Covers all our tracks", "isPick": true }
  ],
  "why": ["I can act on: Digital Footprint, Online Reputation, Lead Generation", "I would only watch and advise on: Customer Acquisition"],
  "tooSmall": false, "tooSmallText": null,
  "disclaimer": "The goal is ours and WAOOAW promises no number. A package is chosen by us, in our own time."
}
```

`fitWord` compares the goal with the same-method range of that package (`NOT_SURE_YET` when no range can be stated); `coverageWord` is
`ALL`, `MOST`, `SOME` or `FEW` of the tracks on the way to the goal that the package can act on. The pick is the smallest package that covers the most
tracks and does not read `A_STRETCH` or `NOT_REALISTIC_YET`; when none qualifies, `tooSmall` is true and the text says so once. The page draws names,
prices and capacities from the pricing source (section 6.6); this object carries `packageCode` and `name` only so the card can be matched.

#### What the trial turn needs and returns (DMA `INDUCTION_TURN`, flat fields, additive)

In: `tab` (`INDUCT`, `GOALS` or `OPERATIONS`; absent means the delivered turn), `goalState` (the state the agent returned last time), `customerText`,
`pointedPieceId` (on the goal tab, a `goalId`), `approved` (the induction is approved), `packages` (the published packages from the pricing source:
`packageCode`, `name`, `components[{componentId, quantity, cadence}]`; any price is ignored), `entitlementKnown`, `observedInputs`
(`inputId`, `low`, `high`, `evidenceRef`, `asOf`, `sourceId`), `profileSignals` (`signalId`, `rating` 0 to 5, `evidence`, `source`, `asOf`),
`previewEdit` (`itemId`, `editedText`), `asOf` (ISO date), `language` (`en`, `hi`, `mr`), and `readerResult` or `readerFailure` for the goal reader.

Out (besides the existing `outputs[PUZZLE]`, `understanding`, `pieceStates`): more `outputs` for the tab (`GOALS` then `PLAN` when the goals are confirmed on
the goal tab; `PROFILE`, `PLAN` and, after the owner's yes, `PREVIEW` on the operations tab; when the owner says yes to run the profile or edits a
preview, `PROFILE`, `PLAN` and `PREVIEW` follow whatever the tab), `goalState` (store it and send it back), `goalFlow` (`tab`, `status`, `awaiting`,
`profile`, `goalsConfirmed`, `profileCanRun`, `outputKinds`, `observedRules`, `learningRecorded`), `calibration` (the report the board reads, with
`claim: "NONE_BEFORE_PILOTS"`), `learning` (records for the improvement ledger: `TURN_OUTCOME`, `CORRECTION`, `GOAL_REVISED`, `PREVIEW_EDIT`, no
free text) and `nextQuestion` (with `text`). `observedRules` names, per observed input, how its source may be kept (`STORE`, `DERIVE_ONLY` or
`LIVE_ONLY`; an unknown source is `LIVE_ONLY`): the caller must not persist a live-only value. The Professional Runtime forwards at most six outputs
per turn, the puzzle first.

How the fields travel (final names). The web sends `activeTab` (`INDUCT`, `GOALS` or `OPERATIONS`; optional) on the message request next to `pointedPieceId`; the
Business Platform keeps it with the pointer row (`conversation_message_pointers.active_tab`) and sends the Professional Runtime, inside `inductionContext`,
`activeTab`, `inductionApproved` (the employment workspace reads the induction READY), `asOf` (today, an ISO date) and, on the two goal tabs only, `goalState`
(the last one the agent returned, kept in `conversation_output_declarations.goal_state_json`) and `packages` (the published packages of this agent version
from the delivered package source as `{packageCode, name, components[{componentId, quantity, cadence}]}`: counted units only, never a price; absent when the
source is unreadable, and the agent then says it cannot see what the package includes). `profileSignals`, `observedInputs` and `previewEdit` are accepted by
the Professional Runtime and forwarded, but the Business Platform sends none of them yet: it has no delivered store of observations and no preview-edit
message. The Professional Runtime forwards them to the agent as `tab`, `goalState`, `packages`, `profileSignals`, `observedInputs`, `previewEdit`, `approved`
and `asOf`, and returns the agent's new `goalState` with the first `output.declared` event of the turn (bounded; a malformed one is dropped and the previous
state stays). `GET /api/v1/relationships/{id}/workspace/outputs` returns the latest declaration of every component (`OUR_BUSINESS_PUZZLE`, `OUR_GOALS`,
`OUR_BUSINESS_PROFILE`, `OUR_90_DAYS`, `OUR_FIRST_WEEK`), each as a declaration or its fallback by the negotiated `outputs=` capabilities.

Where the pieces live: the calculator `digital_marketing/goal_calculator.py` (one implementation of the `goal.calculate` request and response of pack 5,
hosted in the adapter as the operation-level fallback until the tenth tool is in the catalogue; it imports nothing from the agent, so the tool handler
lifts it unchanged), the ladder, tracks and words as data (`goal-ladder.v1.json`, `tracks.v1.json`, `goal-words.v1.json`), the dental goals pack
(`domain-packs/dental_clinic.goals.v1.json`), the tests `src/digital-marketing-agent/tests/test_wc220_goals.py`.

## 7. Test Plan (Docker, once, after all waves)

| Test | Proves |
|---|---|
| T9-01 | A fact without a quote in the message is dropped |
| T9-02 | Owner-only stated fact is confirmed at once; a publicly checkable stated fact is TOLD, then CONFIRMED by a matching observation, CHECK by a contradiction |
| T9-03 | An inferred fact is SEEN and never confirmed without the owner |
| T9-04 | Pointing routes to the pointed piece first; other pieces still extracted |
| T9-05 | Hindi, Marathi and English messages place the same facts |
| T9-06 | An injection line in a message or a page is refused and never followed |
| T9-07 | Model timeout, invalid result and exhausted budget each record a wait turn, never a guess; the fallback reader places URL, handle, phone and money shapes |
| T9-08 | `induction_turn` no longer confirms by counting turns for trial (the old test is changed to the reader behaviour) |
| T9-09 | A PUZZLE declaration validates against the closed schema; an undeclared kind, an action button or script is refused; the fallback renders without the capability |
| T9-10 | The Professional Runtime forwards `output.declared` additively; a client without `outputs=` receives the fallback |
| T9-11 | Web: both entries render in order with the switch on, only the delivered one with it off; the new page uses no colour literal (a scan); keyboard operation, reduced motion and light and dark contrast |
| T9-12 | Web: the tabs gate Operation on server facts; a state change from the server moves the puzzle without a full reload |
| T9-13 | Web: pieces draw from the declaration (a fixture second agent renders with no shared-code change) |
| T9-14 | Prices on the cards come from the pricing source; no price literal in the page (a scan) |
| T9-15 | The synthetic customer completes the first-hello, a note, a pointed answer, a free answer and the approval, and the results file shows the real verdicts (R040) |

## 8. Failure Modes

Reader unavailable (fallback reader plus a wait turn), stale declaration (newer `outputId` wins), client without the capability
(fallback blocks), unknown category or piece in a declaration (refused and logged, plain fallback), layout collision (packed into free cells),
very long value (clamped with the full text on pointing), customer contradicts an earlier fact (the later statement is asked once, never silently overwritten).

## 9. Observability, Security And Privacy

Funnel events for first hello, first note and approval carry no personal data and no business text (R055). The reader's input and
output are kept only as derived facts with their evidence quote; raw message text follows the conversation retention. Only the customer's own
message is a source for `STATED`; third-party public text is derived facts only (R053, R058). Emergency Stop and the planner switch stop the
reader within one turn (R054).

## 10. Build Order Inside The Waves

Wave 1: gates and data (vocabulary rules, fitness manifest, register entries, the schema addition). Wave 2 (parallel stacks): entry and shell and
tokens (web) with trial mode (Business Platform, Professional Runtime). Wave 3: the reader (DMA) and the additive output event, then the
puzzle board wired to it. Wave 4: goals and the profile. Wave 5: end, hire and the board. One Docker validation pass runs after the last wave.

## 11. Gates

The contract's ten conformance rules (rule 8: no action buttons; rule 1: reuse is cited in section 4); the ratchet once story 0B lands; a scan
for colour and price literals in the new web files; the generic-platform boundary (R047).

## 12. Open Items

| # | Item | Decider |
|---|---|---|
| OI-9.1 | Hindi and Marathi copy review by a speaker | Founder |
| OI-9.2 | Which model route serves the reader inside the 200-rupee budget (cost per message to be measured) | Platform IT Expert, then Founder |
| OI-9.3 | Entering the three packages in pricing admin | Founder |
